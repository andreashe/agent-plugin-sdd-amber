"""One function per action. Deterministic actions call the sdd-amber CLI with an argument list and ``--json``;
skill actions run ``/sdd-amber:<skill>`` through the Claude Agent SDK. Nothing here uses a shell string.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace

import contract
import exchange

log = logging.getLogger("sdd-amber")
SKILLS = ("resolve", "implement", "review", "release", "extract", "rebuild-export", "rebuild-import",
          "rebuild")
LONG = ("implement", "rebuild", "extract")                      # background runs, registered busy
WITH_ANSWERS = ("resolve", "release", "extract", "rebuild-import")   # skills that have an --answers schema
MAX_TURNS = {"resolve": 80, "implement": 400, "review": 80, "release": 40, "extract": 300,
             "rebuild-export": 40, "rebuild-import": 40, "rebuild": 600}
TOKEN = re.compile(r"^[\w.:,/=@#-]{1,200}$")                     # one skill argument: no spaces, no quotes
REF = re.compile(r"^[a-z][a-z0-9-]*:[\w./#:-]+$|^[A-Z]\d+$")
BASE_TOOLS = ["Read", "Glob", "Grep", "Edit", "Write", "Task", "TodoWrite", "Bash(sdd-amber *)",
              "Bash(/opt/sdd-amber/bin/sdd-amber *)"]
DENIED_TOOLS = ["WebFetch", "WebSearch", "Bash(curl *)", "Bash(wget *)", "Bash(git add *)", "Bash(git commit *)",
                "Bash(git push *)", "Bash(git checkout *)", "Bash(git switch *)", "Bash(git reset *)",
                "Bash(git rebase *)", "Bash(git merge *)", "Bash(git tag *)", "Bash(git stash *)"]


class ActionError(Exception):
    def __init__(self, code, message, ref=None):
        super().__init__(message)
        self.code, self.message, self.ref = code, message, ref


class Cli:
    """The sdd-amber command line. ``prefix`` is the launcher, e.g. ``["/opt/sdd-amber/bin/sdd-amber"]``."""

    def __init__(self, prefix, cwd, env=None):
        import subprocess
        self._run, self.prefix, self.cwd, self.env = subprocess.run, list(prefix), str(cwd), env

    def __call__(self, *args):
        proc = self._run(self.prefix + [str(a) for a in args], cwd=self.cwd, capture_output=True, text=True,
                         encoding="utf-8", env=self.env, timeout=int(os.environ.get("SDD_AMBER_CLI_TIMEOUT", "300")))
        try:
            doc = json.loads(proc.stdout)
        except ValueError:
            doc = None
        return SimpleNamespace(code=proc.returncode, doc=doc, stdout=proc.stdout, stderr=proc.stderr)


class Busy:
    """One skill run at a time. Registers with the platform (``add_async_task``) so ``/ping`` says HealthyBusy."""

    def __init__(self, register=None, release=None):
        self._register, self._release, self._lock = register, release, threading.Lock()
        self.current, self.token, self.thread, self.last = None, None, None, None

    def acquire(self, name):
        with self._lock:
            if self.current:
                raise ActionError("busy", "skill %s is still running; follow it with the progress action"
                                  % self.current)
            self.current = name
            self.token = self._register(name) if self._register else None

    def release(self, outcome):
        with self._lock:
            if self._release and self.token is not None:
                self._release(self.token)
            self.last = dict(outcome, skill=self.current)
            self.current = self.token = None

    def describe(self):
        return {"running": self.current, "last": self.last}

    def join(self, timeout=30):
        if self.thread:
            self.thread.join(timeout)


def load_sdk():
    """Import the Claude Agent SDK lazily, so tests and the other actions work without it."""
    try:
        import claude_agent_sdk
    except ImportError as exc:
        raise ActionError("sdk-missing", "claude-agent-sdk is not installed: %s" % exc)
    return claude_agent_sdk


class Dispatcher:
    def __init__(self, cli, root, busy=None, sdk_loader=load_sdk, publisher=None, plugin_path=None):
        self.cli, self.root, self.busy = cli, Path(root), busy or Busy()
        self.sdk_loader, self.publisher = sdk_loader, publisher
        self.plugin_path = plugin_path or os.environ.get("SDD_AMBER_PLUGIN", "/opt/sdd-amber")

    # ---- entry -----------------------------------------------------------------------------------------
    def dispatch(self, action, args, answers=None, model=None):
        """Returns the action's result (a dict); raises ActionError for a refused or failed action."""
        if action in SKILLS:
            return self.skill(action, args, answers, model)
        if answers:
            raise ActionError("bad-request", "answers belong to skill actions; use args.answers for 'answer'")
        return getattr(self, "do_" + action.replace("-", "_"))(args)

    # ---- deterministic actions ----------------------------------------------------------------------------
    def _doc(self, *argv, ok_codes=(0,)):
        out = self.cli(*argv, "--json")
        if out.doc is None:
            raise ActionError("cli-output", "no JSON from `sdd-amber %s`: %s" % (argv[0], out.stderr.strip()[:300]))
        if out.doc.get("schema") == "sdd-amber/error":
            raise ActionError(out.doc["error"]["code"], out.doc["error"]["message"], out.doc["error"].get("ref"))
        if out.code not in ok_codes:
            raise ActionError("cli-failed", "sdd-amber %s exited with %d" % (argv[0], out.code))
        return out.doc

    def do_status(self, args):
        return self._doc("status", "--write")

    def do_progress(self, args):
        run = None
        for kind in ("implement", "rebuild"):                    # stalled detection comes from the run status
            out = self.cli(kind, "status", "--json")
            if out.doc and out.doc.get("schema") != "sdd-amber/error":
                run = out.doc
                break
        last = None
        if self.busy.last:
            last = contract.read_json(self.root / ".amber" / ".state" / "last-run" / (self.busy.last["skill"] + ".json"))
        return {"run": run, "agentcore": self.busy.describe(), "lastRun": last}

    def do_questions(self, args):
        doc = self._doc("inbox", "status", ok_codes=(0, 10, 11))
        return {"state": doc.get("state"), "nextAction": doc.get("nextAction"), "questions": doc.get("questions", [])}

    def do_answer(self, args):
        argv = ["inbox", "answer"]
        for item in args.get("answers") or []:
            if not isinstance(item, dict) or not re.fullmatch(r"Q\d+", str(item.get("question", ""))):
                raise ActionError("bad-request", "each answer needs a question ID such as Q1")
            argv.append(item["question"])
            if item.get("keys"):
                argv += ["--select", ",".join(str(k) for k in item["keys"])]
            elif item.get("text") is not None:
                argv += ["--text", str(item["text"])]
            elif item.get("other") is not None:
                argv += ["--other", str(item["other"])]
            else:
                flag = next((f for f in ("none", "skip", "drop", "clear") if item.get(f)), None)
                if not flag:
                    raise ActionError("bad-request", "answer for %s has no keys, text, other, none, skip, drop or clear"
                                      % item["question"])
                argv.append("--" + flag)
        if len(argv) == 2:
            raise ActionError("bad-request", "args.answers is empty")
        return self._doc(*argv)

    def do_request(self, args):
        self._doc("inbox", "status", ok_codes=(0, 10, 11))         # rewrites request.json when it is switched on
        return self._exchange(exchange.load, self.root)

    def do_respond(self, args):
        answers, requests = args.get("answers") or {}, args.get("requests") or []
        if not isinstance(answers, dict) or not isinstance(requests, list) or not (answers or requests):
            raise ActionError("bad-request", "args needs answers (an object by question ID) and/or requests (a list)")
        self._doc("inbox", "status", ok_codes=(0, 10, 11))
        self._exchange(exchange.fill, self.root, answers, requests)     # 1. write the answers into the file
        taken = self._doc("inbox", "take-requests")["requestJson"]      # 2. check them and take them over
        return dict(taken, request=self._exchange(exchange.load, self.root))

    @staticmethod
    def _exchange(function, *arguments):
        try:
            return function(*arguments)
        except exchange.ExchangeError as exc:
            raise ActionError(exc.code, exc.message)

    def do_submit(self, args):
        text = args.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ActionError("bad-request", "args.text is required")
        fd, name = tempfile.mkstemp(suffix=".md")                  # the wish travels as file content, not as an argument
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            argv = ["inbox", "add", "--file", name, "--source", "agentcore", "--kind", args.get("kind") or "note"]
            if args.get("areas"):
                argv += ["--areas", ",".join(str(a) for a in args["areas"])]
            return self._doc(*argv)
        finally:
            os.unlink(name)

    def do_audit(self, args):
        argv = ["audit", "status"] + (["--feature", str(args["feature"])] if args.get("feature") else [])
        return self._doc(*(argv + (["--open"] if args.get("open") else [])))

    def do_get(self, args):
        ref = args.get("ref")
        if not isinstance(ref, str) or not REF.match(ref):
            raise ActionError("bad-request", "args.ref must be a reference such as rule:fees-7")
        return self._doc("get", ref)

    def do_export(self, args):
        return self._doc("export")

    def do_validate(self, args):
        return self._doc("validate", ok_codes=(0, 1))

    def _control(self, verb, args):
        kind = args.get("run")
        if kind not in ("implement", "rebuild") or (verb == "abort" and kind != "implement"):
            raise ActionError("bad-request", "args.run must be implement or rebuild (abort: implement only)")
        return self._doc(kind, verb)

    def do_pause(self, args):
        return self._control("pause", args)

    def do_resume(self, args):
        return self._control("resume", args)

    def do_abort(self, args):
        return self._control("abort", args)

    # ---- skill actions ----------------------------------------------------------------------------------------
    def skill(self, skill, args, answers, model):
        tokens = [str(t) for t in (args.get("arguments") or [])]
        if not all(TOKEN.match(t) for t in tokens):
            raise ActionError("bad-request", "args.arguments: single words of letters, digits and . : , / = @ # - only")
        if answers is not None and skill not in WITH_ANSWERS:
            raise ActionError("bad-request", "skill %s takes no answers" % skill)
        if answers is not None:
            problems = contract.validate_answers(skill, answers)
            if problems:
                raise ActionError("bad-answers", "; ".join(problems[:5]))
        self.busy.acquire(skill)
        try:
            if skill in LONG:
                self.busy.thread = threading.Thread(target=self._background, daemon=True,
                                                    args=(skill, tokens, answers, model))
                self.busy.thread.start()
                progress = contract.read_json(self.root / ".amber" / "progress.json") or {}
                return {"accepted": True, "skill": skill, "run": progress.get("run")}
        except BaseException:
            self.busy.release({"ok": False})
            raise
        try:
            return self._run_and_read(skill, tokens, answers, model)
        finally:
            self.busy.release({"ok": True})

    def _background(self, skill, tokens, answers, model):
        outcome = {"ok": True}
        try:
            self._run_and_read(skill, tokens, answers, model)
        except BaseException as exc:                              # the caller finds this through `progress`
            log.exception("background run %s failed", skill)
            outcome = {"ok": False, "error": str(exc)}
        self.busy.release(outcome)

    def _run_and_read(self, skill, tokens, answers, model):
        answers_file = None
        if answers is not None:
            fd, answers_file = tempfile.mkstemp(suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(answers, handle)
        last = self.root / ".amber" / ".state" / "last-run" / (skill + ".json")
        if last.exists():
            last.unlink()                                         # a stale file must not pass for this run's result
        try:
            prompt = " ".join(["/sdd-amber:" + skill] + (["--answers", answers_file] if answers_file else []) + tokens)
            summary = asyncio.run(self._query(skill, prompt, model))
        finally:
            if answers_file:
                os.unlink(answers_file)
        if self.publisher:
            self.publisher(skill)
        document = contract.read_json(last)
        if document is None:
            raise ActionError("no-last-run", "skill %s ended without a last-run file (%s)" % (skill, summary))
        return {"lastRun": document, "sdk": summary}

    def options(self, sdk, skill, model):
        config = contract.read_json(self.root / ".amber" / "amber.json") or {}
        command = config.get("testCommand")
        tools = BASE_TOOLS + (["Bash(%s *)" % " ".join(command)] if isinstance(command, list) and command else [])
        return sdk.ClaudeAgentOptions(
            plugins=[{"type": "local", "path": self.plugin_path}], cwd=str(self.root), setting_sources=["project"],
            permission_mode="dontAsk", allowed_tools=tools, disallowed_tools=DENIED_TOOLS,
            max_turns=MAX_TURNS[skill], model=model or os.environ.get("SDD_AMBER_MODEL", "sonnet"),
            env={"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})

    async def _query(self, skill, prompt, model):
        sdk = self.sdk_loader()
        summary = {"turns": None, "costUsd": None, "subtype": None}
        async for message in sdk.query(prompt=prompt, options=self.options(sdk, skill, model)):
            kind = type(message).__name__
            log.info("%s: %s", kind, str(message)[:300])         # streamed messages are logged, not returned
            if kind == "SystemMessage" and getattr(message, "subtype", "") == "init":
                names = [p.get("name") for p in (message.data.get("plugins") or [])]
                if "sdd-amber" not in names:                      # a wrong plugin path is skipped silently otherwise
                    raise ActionError("plugin-not-loaded", "init message lists plugins %s, errors %s"
                                      % (names, message.data.get("plugin_errors")))
            elif kind == "ResultMessage":
                summary = {"turns": message.num_turns, "costUsd": message.total_cost_usd, "subtype": message.subtype}
                if message.is_error:
                    raise ActionError("skill-failed", "run ended with %s" % message.subtype)
        return summary
