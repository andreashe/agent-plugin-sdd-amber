"""Offline tests of the AgentCore reference integration: no AWS, no model, no network, no installed SDK."""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
AGENTCORE = HERE.parent
REPO = AGENTCORE.parents[1]
sys.path.insert(0, str(AGENTCORE))
sys.path.insert(0, str(REPO / "scripts"))

import actions  # noqa: E402
import agent  # noqa: E402
import client  # noqa: E402
import contract  # noqa: E402
import workspace  # noqa: E402

ENV = {"SDD_AMBER_PLUGIN": str(REPO),
       "PYTHONPATH": str(REPO / "scripts") + os.pathsep + os.environ.get("PYTHONPATH", "")}
CLI = json.dumps([sys.executable, "-m", "sdd_amber"])
HAS_GIT = shutil.which("git") is not None


def request(action, args=None, **extra):
    doc = {"schema": "sdd-amber/agentcore-request", "schemaVersion": 1, "action": action, "args": args or {}}
    doc.update(extra)
    return doc


class FakeSdk:
    """Stands in for claude_agent_sdk: records the options, writes the last-run file through the real CLI."""

    class ClaudeAgentOptions:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    def __init__(self, plugins=("sdd-amber",), fail=False, gate=None):
        self.plugins, self.fail, self.gate, self.calls = list(plugins), fail, gate, []

    async def query(self, prompt, options):
        self.calls.append((prompt, options))
        if prompt.split()[1:2] == ["--answers"]:
            self.calls[-1] += (json.loads(Path(prompt.split()[2]).read_text(encoding="utf-8")),)

        class SystemMessage:
            subtype = "init"
            data = {"plugins": [{"name": n} for n in self.plugins], "plugin_errors": []}

        class ResultMessage:
            subtype, is_error, num_turns, total_cost_usd = "success", False, 3, 0.01

        yield SystemMessage()
        if self.gate:
            await asyncio.get_running_loop().run_in_executor(None, self.gate.wait)
        if self.fail:
            raise RuntimeError("model unreachable")
        skill = prompt.split()[0].split(":")[1]
        subprocess.run([sys.executable, "-m", "sdd_amber", "last-run", "--skill", skill, "--result", "ok",
                        "--summary", "done by the fake"], cwd=options.cwd, check=True, capture_output=True)
        yield ResultMessage()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "club"
        shutil.copytree(REPO / "examples" / "club-manager", self.root)
        patch = mock.patch.dict(os.environ, ENV)
        patch.start()
        self.addCleanup(patch.stop)
        cli = mock.patch.object(agent, "_CLI", CLI)
        cli.start()
        self.addCleanup(cli.stop)
        self.env = {"SDD_AMBER_WORKSPACE": "volume", "SDD_AMBER_VOLUME": str(self.root)}
        self.busy = actions.Busy()

    def call(self, action, args=None, sdk=None, **extra):
        sdk = sdk or FakeSdk()
        return agent.handle(request(action, args, **extra), "s" * 36, self.busy, lambda: sdk, self.env)


class DeterministicActions(Base):
    def test_status(self):
        """[api-54][api-53] status returns the CLI document and a response that matches the schema, nextAction included"""
        response = self.call("status")
        self.assertTrue(response["ok"], response["error"])
        self.assertEqual(response["result"]["schema"], "sdd-amber/status")
        self.assertEqual(response["status"]["nextAction"]["what"], "answer-questions")
        self.assertEqual(contract._check(response, "agentcore-response.schema.json"), [])
        self.assertEqual(response["workspace"]["strategy"], "volume")

    def test_progress_without_run(self):
        """[api-53] progress without a run answers ok with run null"""
        response = self.call("progress")
        self.assertTrue(response["ok"])
        self.assertIsNone(response["result"]["run"])
        self.assertIsNone(response["progress"])

    def test_questions_and_answer(self):
        """[api-53] questions lists the open ones, answer writes them through inbox answer, including multi-select"""
        before = self.call("questions")
        ids = [q["id"] for q in before["result"]["questions"] if q.get("answerState") == "unanswered"]
        self.assertEqual(before["result"]["state"], "needs-user")
        self.assertIn("Q1", ids)
        done = self.call("answer", {"answers": [{"question": "Q1", "keys": ["b"]}, {"question": "Q3", "text": "separate"}]})
        self.assertTrue(done["ok"], done["error"])
        after = self.call("questions")
        self.assertNotIn("Q1", [q["id"] for q in after["result"]["questions"] if q.get("answerState") == "unanswered"])

    def test_answer_invalid_is_an_error_document(self):
        """[api-53] a refused answer comes back as the CLI's error document"""
        response = self.call("answer", {"answers": [{"question": "Q1", "keys": ["z"]}]})
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["error"]["code"], "answer-invalid")

    def switch_on(self, **settings):
        path = self.root / ".amber" / "amber.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config.update({"inbox": {"requestJson": True}}, **settings)
        path.write_text(json.dumps(config), encoding="utf-8")

    def test_request_and_respond(self):
        """[api-73] request returns request.json; respond writes answers and wishes into it and takes them over"""
        self.assertEqual(self.call("request")["error"]["error"]["code"], "request-json-off")
        self.switch_on()
        document = self.call("request")["result"]
        self.assertEqual(document["schema"], "sdd-amber/request")
        done = self.call("respond", {"answers": {"Q1": {"keys": ["b"]}, "Q3": {"keys": ["a"]}},
                                     "requests": [{"text": "Members may pause."}]})
        self.assertTrue(done["ok"], done["error"])
        self.assertEqual((done["result"]["answered"], len(done["result"]["notes"])), (["Q1"], 1))
        states = {q["id"]: q["answerState"] for q in done["result"]["request"]["questions"]}
        self.assertEqual((states["Q1"], states["Q3"]), ("answered", "invalid"))
        self.assertEqual(contract._check(done, "agentcore-response.schema.json"), [])
        for args, code in (({}, "bad-request"), ({"answers": {"Q99": {"skip": True}}}, "unknown-question")):
            self.assertEqual(self.call("respond", args)["error"]["error"]["code"], code)

    def test_session_is_recorded_first(self):
        """[api-72] the runtime session is in its file before anything else happens, and git ignores it"""
        seen = []
        with mock.patch.object(workspace, "prepare_project", side_effect=lambda *a: seen.append(
                (self.root / ".amber" / "runtime-session-id").read_text(encoding="utf-8").strip())):
            self.assertTrue(self.call("status")["ok"])
        self.assertEqual(seen, ["s" * 36])
        self.assertIn("runtime-session-id", (self.root / ".amber" / ".gitignore").read_text(encoding="utf-8").split())

    def test_submit_uses_source_agentcore(self):
        """[api-59][api-53] submit creates an inbox note named after agentcore; the header source becomes external (D00063)"""
        response = self.call("submit", {"text": "--evil $(rm -rf /) \"quoted\"\nMembers may pause."})
        self.assertTrue(response["ok"], response["error"])
        path = self.root / response["result"]["note"]["path"]
        self.assertTrue(path.name.startswith("agentcore-"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("source: external", text)
        self.assertIn("$(rm -rf /)", text)                       # the text is content, never interpreted

    def test_audit_get_export_validate(self):
        """[api-55][api-53] audit, get, export and validate return the CLI documents"""
        self.assertEqual(self.call("audit")["result"]["schema"], "sdd-amber/audit-index")
        self.assertEqual(self.call("audit", {"open": True})["result"]["schema"], "sdd-amber/audit-index")
        self.assertEqual(self.call("get", {"ref": "decision:D00003"})["result"]["kind"], "decision")
        self.assertEqual(self.call("export")["result"]["schema"], "sdd-amber/export")
        validated = self.call("validate")
        self.assertTrue(validated["ok"])
        self.assertEqual(validated["result"]["result"], "pass")

    def test_bad_arguments(self):
        """[api-53] bad references and unknown runs are errors, not crashes"""
        self.assertEqual(self.call("get", {"ref": "--help"})["error"]["error"]["code"], "bad-request")
        self.assertEqual(self.call("pause", {"run": "implement"})["error"]["error"]["code"], "no-run")
        self.assertEqual(self.call("abort", {"run": "rebuild"})["error"]["error"]["code"], "bad-request")


class Contract(Base):
    def test_setup_skills_are_not_offered(self):
        """[api-56] init and presets are no actions"""
        for action in ("init", "presets"):
            self.assertFalse(self.call(action)["ok"], action)
            self.assertNotIn(action, actions.SKILLS)

    def test_request_schema(self):
        """[api-53] the request schema needs schema, schemaVersion and action and rejects unknown fields"""
        self.assertEqual(contract.validate_request(request("status", model=None, project=None, answers=None)), [])
        self.assertTrue(contract.validate_request(request("rm-rf")))
        self.assertTrue(contract.validate_request(request("status", extra=1)))
        self.assertTrue(contract.validate_request({"action": "status"}))
        self.assertTrue(contract.validate_request("status"))
        self.assertEqual(contract.validate_request(request("status", project={"repo": "x", "ref": None})), [])

    def test_bad_request_gets_a_valid_error_response(self):
        """[api-53] an invalid request is answered with ok false and an error document that matches the schema"""
        response = agent.handle({"schema": "nope", "action": 5}, "s" * 36, self.busy, env=self.env)
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["error"]["code"], "bad-request")
        self.assertEqual(contract._check(response, "agentcore-response.schema.json"), [])

    def test_model_aliases_only(self):
        """[integrations-23] only the aliases sonnet, opus and haiku are accepted in a request"""
        for alias in ("sonnet", "opus", "haiku", None):
            self.assertEqual(contract.validate_request(request("resolve", model=alias)), [])
        self.assertTrue(contract.validate_request(request("resolve", model="us.anthropic.claude-opus-5-5")))

    def test_dockerfile_conventions(self):
        """[integrations-20] the image is Python 3.10+, ARM64, non-root, installs no Claude Code and holds no credentials"""
        text = (AGENTCORE / "Dockerfile").read_text(encoding="utf-8")
        self.assertRegex(text, r"FROM --platform=linux/arm64 python:3\.(1[0-9])")
        self.assertIn("USER agent", text)
        self.assertNotIn("claude-code", text.lower().replace("claude code itself", ""))
        self.assertNotRegex(text, r"(?im)^\s*(ENV|ARG)\s+\S*(SECRET|TOKEN|PASSWORD|ACCESS_KEY)")
        self.assertIn("ANTHROPIC_DEFAULT_SONNET_MODEL", text)

    def test_entrypoint_is_short(self):
        """[api-53] agent.py stays under 100 lines and imports neither SDK at module level"""
        source = (AGENTCORE / "agent.py").read_text(encoding="utf-8")
        self.assertLess(len(source.splitlines()), 100)
        top = [line for line in source.splitlines() if line.startswith(("import ", "from "))]
        self.assertFalse([line for line in top if "bedrock_agentcore" in line or "claude_agent_sdk" in line])

    def test_missing_sdk_is_a_clean_error(self):
        """[integrations-19] without the SDK a skill action is refused with sdk-missing and the busy flag is freed"""
        if "claude_agent_sdk" in sys.modules or shutil.which("pip") is None and False:
            self.skipTest("SDK present")
        try:
            import claude_agent_sdk  # noqa: F401
            self.skipTest("SDK installed")
        except ImportError:
            pass
        response = agent.handle(request("review"), "s" * 36, self.busy, env=self.env)
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["error"]["code"], "sdk-missing")
        self.assertIsNone(self.busy.current)


class SkillActions(Base):
    def test_resolve_options_and_last_run(self):
        """[api-55][integrations-17][integrations-19] a skill action runs /sdd-amber:resolve with the plugin, project settings only, a deny list"""
        sdk = FakeSdk()
        response = self.call("resolve", {"arguments": ["--area", "fees"]}, sdk=sdk, model="opus")
        self.assertTrue(response["ok"], response["error"])
        prompt, options = sdk.calls[0]
        self.assertEqual(prompt, "/sdd-amber:resolve --area fees")
        self.assertEqual(options.plugins, [{"type": "local", "path": str(REPO)}])
        self.assertEqual(options.setting_sources, ["project"])
        self.assertEqual(options.cwd, str(self.root))
        self.assertEqual(options.model, "opus")
        self.assertNotIn(options.permission_mode, ("default", "bypassPermissions"))
        self.assertIn("WebFetch", options.disallowed_tools)
        self.assertIn("Bash(git push *)", options.disallowed_tools)
        self.assertIn("Bash(python tests/run.py *)", options.allowed_tools)       # from amber.json testCommand
        self.assertIsInstance(options.max_turns, int)
        self.assertEqual(options.env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], "1")
        self.assertEqual(response["result"]["lastRun"]["skill"], "resolve")      # [integrations-17] from the file
        self.assertEqual(response["result"]["lastRun"]["summary"], "done by the fake")
        self.assertIsNone(self.busy.current)

    def test_wrong_plugin_path_fails_the_request(self):
        """[integrations-19] the request fails when sdd-amber is missing from the SDK's init message"""
        response = self.call("review", sdk=FakeSdk(plugins=[]))
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["error"]["code"], "plugin-not-loaded")
        self.assertIsNone(self.busy.current)

    def test_answers_travel_as_a_file(self):
        """[api-59][api-55][api-53] request answers are written to a temp file and passed as --answers <file>, then removed"""
        answers = {"schema": "sdd-amber/answers-resolve", "schemaVersion": 1,
                   "answers": [{"question": "Q1", "keys": ["b"]}]}
        sdk = FakeSdk()
        response = self.call("resolve", sdk=sdk, answers=answers)
        self.assertTrue(response["ok"], response["error"])
        prompt, _, seen = sdk.calls[0]
        self.assertEqual(seen, answers)
        self.assertFalse(Path(prompt.split()[2]).exists())
        bad = self.call("resolve", sdk=sdk, answers={"schema": "sdd-amber/answers-resolve"})
        self.assertEqual(bad["error"]["error"]["code"], "bad-answers")
        self.assertEqual(self.call("review", sdk=sdk, answers=answers)["error"]["error"]["code"], "bad-request")

    def test_arguments_are_single_words(self):
        """[api-59][api-53] skill arguments with spaces, quotes or newlines are refused, never put into the prompt"""
        for bad in ("fees; rm -rf /", "a\nb", "$(x)", "'q'"):
            response = self.call("resolve", {"arguments": [bad]})
            self.assertEqual(response["error"]["error"]["code"], "bad-request", bad)

    def test_long_run_is_background_and_busy(self):
        """[api-57][integrations-21] implement returns at once as busy; a second skill action is refused, not queued"""
        gate, events = threading.Event(), []
        self.busy = actions.Busy(lambda name: events.append(("busy", name)) or "t1", lambda t: events.append(("done", t)))
        sdk = FakeSdk(gate=gate)
        response = self.call("implement", sdk=sdk)
        self.assertTrue(response["ok"], response["error"])
        self.assertTrue(response["result"]["accepted"])
        self.assertEqual(events, [("busy", "implement")])
        refused = self.call("resolve", sdk=sdk)
        self.assertFalse(refused["ok"])
        self.assertEqual(refused["error"]["error"]["code"], "busy")
        self.assertEqual(self.call("progress", sdk=sdk)["result"]["agentcore"]["running"], "implement")
        self.assertTrue(self.call("status")["ok"])                               # deterministic actions still work
        gate.set()
        self.busy.join()
        self.assertEqual(events[-1], ("done", "t1"))
        progress = self.call("progress", sdk=sdk)
        self.assertIsNone(progress["result"]["agentcore"]["running"])
        self.assertEqual(progress["result"]["lastRun"]["skill"], "implement")

    def test_failed_background_run_can_be_started_again(self):
        """[integrations-24] a failed long run frees the runtime, reports why, and the skill can be started again"""
        with self.assertLogs("sdd-amber", level="ERROR"):
            response = self.call("rebuild", sdk=FakeSdk(fail=True))
            self.assertTrue(response["result"]["accepted"])
            self.busy.join()
        progress = self.call("progress")
        self.assertFalse(progress["result"]["agentcore"]["last"]["ok"])
        self.assertIn("model unreachable", progress["result"]["agentcore"]["last"]["error"])
        again = self.call("rebuild", sdk=FakeSdk())
        self.assertTrue(again["ok"], again["error"])
        self.busy.join()
        self.assertTrue(self.busy.last["ok"])


class ClientTests(unittest.TestCase):
    class Api:
        def __init__(self):
            self.calls = []

        def invoke_agent_runtime(self, **kwargs):
            self.calls.append(kwargs)
            body = json.dumps({"ok": True}).encode()

            class Body:
                def read(self_inner):
                    return b"data: " + body + b"\n\n"
            return {"contentType": "text/event-stream", "response": Body()}

    def test_session_ids_have_at_least_33_characters(self):
        """[integrations-22] the client's default session ID is a UUID and short IDs are refused"""
        api = self.Api()
        c = client.Client("arn:x", boto_client=api)
        self.assertGreaterEqual(len(c.session_id), 33)
        with self.assertRaises(AssertionError):
            client.Client("arn:x", session_id="short", boto_client=api)
        self.assertEqual(c.invoke("status"), {"ok": True})
        sent = json.loads(api.calls[0]["payload"])
        self.assertEqual(contract_check(sent), [])
        self.assertEqual(api.calls[0]["runtimeSessionId"], c.session_id)

    def test_stop_ends_the_session(self):
        """[api-72] stop needs the ARN and the session and calls stop_runtime_session with them"""
        api = mock.Mock()
        client.Client("arn:x", session_id="s" * 36, boto_client=api).stop()
        api.stop_runtime_session.assert_called_once_with(agentRuntimeArn="arn:x", runtimeSessionId="s" * 36)

    def test_poll_stops_when_the_run_ends(self):
        """[integrations-22] poll prints phase and percentage until the run is no longer running"""
        states = iter(["running", "running", "done"])

        class Fake:
            def invoke(self, action):
                state = next(states)
                return {"progress": {"run": {"state": state}, "percent": {"steps": 50}}, "result": {}}
        lines = []
        done = client.poll(Fake(), interval=0, out=lines.append, sleep=lambda s: None)
        self.assertEqual(len(lines), 3)
        self.assertEqual(done["progress"]["run"]["state"], "done")


def contract_check(doc):
    with mock.patch.dict(os.environ, ENV):
        return contract.validate_request(doc)


@unittest.skipUnless(HAS_GIT, "git not installed")
class GitWorkspace(unittest.TestCase):
    def git(self, cwd, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=str(cwd),
                              check=True, capture_output=True, text=True).stdout.strip()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.bare = self.tmp / "origin.git"
        seed = self.tmp / "seed"
        seed.mkdir()
        self.git(self.tmp, "init", "--bare", "-b", "main", str(self.bare))
        self.git(seed, "init", "-b", "main")
        (seed / "README.md").write_text("hello\n", encoding="utf-8")
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-m", "first")
        self.git(seed, "push", str(self.bare), "main")
        self.env = {"SDD_AMBER_WORKSPACE": "git", "SDD_AMBER_REPO": str(self.bare),
                    "SDD_AMBER_WORK_ROOT": str(self.tmp / "work")}

    def test_clone_per_session_and_reuse(self):
        """[integrations-24] the repository is cloned once per session and reused on the next request"""
        ws = workspace.prepare("session-one", None, self.env)
        self.assertEqual(ws.strategy, "git")
        self.assertTrue((ws.path / "README.md").is_file())
        self.assertEqual(ws.describe()["commit"], self.git(self.bare, "rev-parse", "main"))
        (ws.path / "kept.txt").write_text("x", encoding="utf-8")
        again = workspace.prepare("session-one", None, self.env)
        self.assertTrue((again.path / "kept.txt").exists())
        self.assertNotEqual(workspace.prepare("session-two", None, self.env).path, ws.path)

    def test_no_push_without_the_switch(self):
        """[api-58][integrations-24] nothing is committed or pushed unless SDD_AMBER_PUSH=1"""
        ws = workspace.prepare("s1", None, self.env)
        (ws.path / "new.txt").write_text("x", encoding="utf-8")
        self.assertIsNone(ws.publish("resolve", self.env))
        self.assertEqual(self.git(self.bare, "branch", "--list"), "* main")

    def test_push_goes_to_a_run_branch(self):
        """[api-58][integrations-24] with SDD_AMBER_PUSH=1 the result goes to a run branch and never to the default branch"""
        env = dict(self.env, SDD_AMBER_PUSH="1")
        main_before = self.git(self.bare, "rev-parse", "main")
        ws = workspace.prepare("s2", None, env)
        self.assertEqual(ws.publish("resolve", env)["pushed"], False)            # nothing changed yet
        (ws.path / "new.txt").write_text("x", encoding="utf-8")
        pushed = ws.publish("resolve", env)
        self.assertTrue(pushed["pushed"])
        self.assertTrue(pushed["branch"].startswith("sdd-amber/resolve-"))
        self.assertEqual(self.git(self.bare, "rev-parse", "main"), main_before)
        self.assertEqual(self.git(self.bare, "rev-parse", pushed["branch"]), pushed["commit"])
        self.assertEqual(ws.describe()["pushed"]["branch"], pushed["branch"])

    def test_repository_from_a_request_needs_the_allow_list(self):
        """[integrations-24] project.repo from a request is only cloned when it matches SDD_AMBER_ALLOWED_REPOS"""
        other = {"repo": str(self.bare) + "/", "ref": None}
        with self.assertRaises(workspace.WorkspaceError) as caught:
            workspace.prepare("s3", other, self.env)
        self.assertEqual(caught.exception.code, "repo-not-allowed")
        ws = workspace.prepare("s3", other, dict(self.env, SDD_AMBER_ALLOWED_REPOS=str(self.tmp)))
        self.assertTrue((ws.path / "README.md").is_file())
        with self.assertRaises(workspace.WorkspaceError):
            workspace.prepare("s4", {"repo": "--upload-pack=x", "ref": None}, self.env)

    def test_response_reports_strategy_and_commit(self):
        """[api-53] every response names the workspace strategy and commit"""
        with mock.patch.dict(os.environ, ENV), mock.patch.object(agent, "_CLI", CLI):
            response = agent.handle(request("status"), "s5" + "x" * 34, actions.Busy(), env=self.env)
        self.assertFalse(response["ok"])                                         # the seed repository has no .amber/
        self.assertEqual(response["workspace"]["strategy"], "git")
        self.assertEqual(response["workspace"]["commit"], self.git(self.bare, "rev-parse", "main"))


if __name__ == "__main__":
    unittest.main()
