"""Hooks except the guard: session-start, post-edit, stop, the hook protocol and the launchers (section 6, 4.4)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from helpers import ROOT, ProjectTestCase, read, rule, run_cli, write
from test_inbox import Q1
from test_runs import synthetic

from sdd_amber.hooks import common, dispatch, post_edit, stop as stop_hook
from sdd_amber.platform import trust as trust_mod
from sdd_amber.runs import engine, live, state as run_state

LAUNCHER = ROOT / "bin" / "sdd-amber"
LAUNCHER_CMD = ROOT / "bin" / "sdd-amber.cmd"
NO_PYTHON_LINE = "sdd-amber needs Python 3.9 or newer on PATH"


def find_sh():
    """A POSIX ``sh`` (Git Bash on Windows). ``None`` when there is none."""
    candidates = [shutil.which("sh"), r"C:\Program Files\Git\usr\bin\sh.exe", r"C:\Program Files\Git\bin\sh.exe",
                  "/bin/sh"]
    for candidate in candidates:
        if not candidate or not os.path.exists(candidate):
            continue
        try:
            done = subprocess.run([candidate, "-c", "echo ok"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  timeout=60)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.stdout.strip() == b"ok":
            return candidate
    return None


SH = find_sh()


def posix(path):
    return str(path).replace("\\", "/")


class HookBase(ProjectTestCase):
    """A project with the areas ``fees`` and ``members``; ``hook()`` runs a hook in-process."""

    session = "sess-1"

    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.reindex()

    def payload(self, **extra):
        data = {"session_id": self.session, "cwd": str(self.root), "hook_event_name": "x"}
        data.update(extra)
        return data

    def hook(self, name, env=None, raw=None, **extra):
        text = raw if raw is not None else json.dumps(self.payload(**extra))
        result = dispatch.execute(name, text, env if env is not None else {}, cwd=str(self.tmp))
        self.assertIn(result.exit_code, (0, 1))
        return result

    def edit(self, rel, tool="Write", **extra):
        path = self.root.joinpath(*rel.split("/"))
        return self.hook("post-edit", tool_name=tool, tool_input={"file_path": str(path)}, **extra)

    def log(self):
        return common.read_edit_log(self.root, self.session)

    def blocked(self, result):
        self.assertEqual(result.exit_code, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["decision"], "block")
        return data["reason"]


# --- registration and protocol ------------------------------------------------------------------------------------

class RegistrationTests(unittest.TestCase):
    def test_hooks_json_is_section_6_7(self):
        """[hooks-F1][hooks-F2] Exactly four hooks with matchers, shell form, quoted launcher path and timeouts."""
        data = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(list(data), ["description", "hooks"])
        self.assertEqual(data["description"], "sdd-amber: keeps the blueprint in step with the code and protects "
                                              "tests during a rebuild.")
        self.assertEqual(list(data["hooks"]), ["SessionStart", "PreToolUse", "PostToolUse", "Stop"])
        expected = {"SessionStart": (None, "session-start", 10),
                    "PreToolUse": ("Write|Edit|MultiEdit|NotebookEdit|Read|Grep|Glob|Bash", "pre-tool", 10),
                    "PostToolUse": ("Write|Edit|MultiEdit|NotebookEdit", "post-edit", 150),
                    "Stop": (None, "stop", 10)}
        for event, (matcher, name, timeout) in expected.items():
            groups = data["hooks"][event]
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0].get("matcher"), matcher)
            self.assertEqual(len(groups[0]["hooks"]), 1)
            entry = groups[0]["hooks"][0]
            self.assertEqual(entry, {"type": "command", "timeout": timeout,
                                     "command": '"${CLAUDE_PLUGIN_ROOT}/bin/sdd-amber" hook ' + name})

    def test_no_hooks_in_agent_or_skill_frontmatter(self):
        """[hooks-F2] No hook is added to agent or skill frontmatter."""
        for pattern in ("agents/*.md", "skills/*/SKILL.md"):
            for path in ROOT.glob(pattern):
                text = path.read_text(encoding="utf-8")
                if text.startswith("---"):
                    front = text.split("---", 2)[1]
                    self.assertNotIn("\nhooks:", "\n" + front, str(path))

    def test_launcher_has_shebang_and_lf(self):
        """[hooks-17] The shell launcher starts with a shebang line and has LF line endings."""
        raw = LAUNCHER.read_bytes()
        self.assertTrue(raw.startswith(b"#!/bin/sh\n"))
        self.assertNotIn(b"\r", raw)

    def test_cmd_launcher_has_crlf(self):
        """[hooks-16] The launcher for cmd.exe exists and uses CRLF line endings."""
        raw = LAUNCHER_CMD.read_bytes()
        self.assertIn(b"\r\n", raw)
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))

    def test_output_limit_suffix(self):
        """[hooks-8] Text is cut to 9,000 characters with a suffix that points to sdd-amber status."""
        text = "x" * 20000
        cut = common.clip(text)
        self.assertEqual(len(cut), 9000)
        self.assertTrue(cut.endswith("run `sdd-amber status` for the full picture]"))
        self.assertEqual(common.clip("short"), "short")


class ProtocolTests(HookBase):
    def test_no_op_without_blueprint(self):
        """[hooks-1] Every hook is silent with exit code 0 without a blueprint."""
        bare = self.tmp / "bare"
        bare.mkdir()
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            result = dispatch.execute(name, json.dumps({"session_id": "s", "cwd": str(bare), "tool_name": "Write",
                                                        "tool_input": {"file_path": str(bare / "a.py")}}),
                                      {}, cwd=str(bare))
            self.assertEqual((result.exit_code, result.stdout, result.stderr), (0, "", ""), name)

    def test_no_op_with_too_new_format(self):
        """[hooks-2] A blueprint with a higher format version makes every hook do nothing."""
        config = self.config()
        config["formatVersion"] = 99
        self.save_config(config)
        write(self.root / "src" / "fees" / "a.py", "x = 1\n")
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            result = self.hook(name, tool_name="Write", tool_input={"file_path": str(self.root / "src" / "fees" / "a.py")})
            self.assertEqual((result.exit_code, result.stdout, result.stderr), (0, "", ""), name)
        self.assertFalse(common.edit_log_path(self.root, self.session).exists())

    def test_no_op_with_broken_amber_json(self):
        """[hooks-2] A malformed amber.json makes every hook do nothing."""
        write(self.root / ".amber" / "amber.json", "{ not json")
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            result = self.hook(name, tool_name="Write", tool_input={"file_path": str(self.root / "a.py")})
            self.assertEqual((result.exit_code, result.stdout, result.stderr), (0, "", ""), name)

    def test_never_exit_code_2(self):
        """[hooks-3] Garbage input, an unknown hook and an internal error end with 0 or 1, never 2."""
        for name in ("session-start", "pre-tool", "post-edit", "stop", "nonsense"):
            for text in ("", "not json", "[]", "null", '{"tool_input": 5, "cwd": 7, "session_id": []}'):
                result = dispatch.execute(name, text, {"CLAUDE_PROJECT_DIR": str(self.root)}, cwd=str(self.root))
                self.assertIn(result.exit_code, (0, 1), (name, text))
        original = common.load_config
        common.load_config = lambda root: 1 / 0
        try:
            result = self.hook("stop")
        finally:
            common.load_config = original
        self.assertEqual(result.exit_code, 1)
        self.assertIn("internal error", result.stderr)

    def test_hook_via_python_module_exits_0_or_1(self):
        """[hooks-3] python -m sdd_amber hook <name> returns 0 for a blank project and prints nothing."""
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            done = subprocess.run([sys.executable, "-m", "sdd_amber", "hook", name], input=b"{}", cwd=str(self.tmp),
                                  env=dict(os.environ, PYTHONPATH=str(ROOT / "scripts"), CLAUDE_PROJECT_DIR=""),
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual((done.returncode, done.stdout), (0, b""), name)

    def test_blueprint_found_from_input_cwd_then_project_dir(self):
        """[hooks-6] The blueprint is searched from the cwd of the hook input, then from the project directory."""
        sub = self.root / "src" / "deep folder"
        sub.mkdir(parents=True)
        found = common.find_root(common.HookInput(json.dumps({"cwd": str(sub)})), {}, str(self.tmp))
        self.assertEqual(found, self.root)
        found = common.find_root(common.HookInput("{}"), {"CLAUDE_PROJECT_DIR": str(sub)}, str(self.tmp))
        self.assertEqual(found, self.root)
        found = common.find_root(common.HookInput("{}"), {}, str(self.tmp))
        self.assertIsNone(found)

    def test_hook_registered_in_cli(self):
        """[hooks-F1] sdd-amber hook <name> is also reachable through the command registry."""
        code, out, err = run_cli(["hook", "pre-tool"], self.root)
        self.assertEqual((code, out), (0, ""))

    @unittest.skipUnless(os.name == "nt", "Windows paths")
    def test_windows_paths_normalised_and_case_insensitive(self):
        """[hooks-7] Backslashes and a different letter case still map to the project-relative path."""
        path = str(self.root / "src" / "fees" / "a.py")
        result = self.hook("post-edit", tool_name="Write", tool_input={"file_path": path.upper()})
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.log(), ["SRC/FEES/A.PY"])
        self.assertIn("\\", path)


# --- session-start -----------------------------------------------------------------------------------------------------

class SessionStartTests(HookBase):
    def start(self):
        result = self.hook("session-start")
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_nothing_to_report_prints_nothing(self):
        """[hooks-18] Nothing to report: no output at all."""
        self.assertEqual(self.start(), "")

    def test_one_line_with_the_parts_that_apply(self):
        """[hooks-18][hooks-69] One line: inbox items with unanswered questions, planned rules, format, trust."""
        write(self.root / ".amber" / "inbox" / "questions.md", Q1)
        write(self.root / ".amber" / "inbox" / "note.md", "# a note\n")
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2"), rule("fees-3", status="implemented")])
        config = self.config()
        config["formatVersion"] = 0
        config["testCommand"] = [sys.executable, "-c", "pass"]
        self.save_config(config)
        text = self.start()
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(text.count("\n"), 1)
        self.assertEqual(text, "sdd-amber: 4 open inbox items (3 unanswered questions) \u00b7 2 planned rules \u00b7 "
                               "blueprint format outdated, run /sdd-amber:migrate \u00b7 project commands not trusted, "
                               'run "sdd-amber trust"\n')

    def test_trusted_commands_and_singular(self):
        """[hooks-69] Trusted commands are not mentioned; counts use the singular."""
        self.set_spec("fees", rules=[rule("fees-1")])
        config = self.config()
        config["testCommand"] = [sys.executable, "-c", "pass"]
        self.save_config(config)
        trust_mod.store_trust(self.root, config)
        self.assertEqual(self.start(), "sdd-amber: 1 planned rule\n")

    def test_run_parts(self):
        """[hooks-69] A run in progress or paused is part of the line, with its progress."""
        self.set_spec("fees", rules=[rule("fees-1", status="implemented")])
        state = synthetic("rebuild")
        run_state.save(self.root, state)
        self.assertIn("rebuild in progress:", self.start())
        state = synthetic("implement")
        engine.pause(state, "user")
        (self.root / ".amber" / "rebuild-state.json").unlink()
        run_state.save(self.root, state)
        self.assertEqual(self.start(), "sdd-amber: implement paused: run /sdd-amber:implement to resume\n")

    def test_old_edit_logs_deleted_and_status_files_written(self):
        """[hooks-20] Edit logs older than 7 days go; inbox/status.json and .amber/status.json are regenerated."""
        old = common.edit_log_path(self.root, "old")
        new = common.edit_log_path(self.root, "new")
        write(old, "{}")
        write(new, "{}")
        past = time.time() - 8 * 24 * 3600
        os.utime(str(old), (past, past))
        self.start()
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())
        self.assertTrue((self.root / ".amber" / "status.json").is_file())
        self.assertTrue((self.root / ".amber" / "inbox" / "status.json").is_file())
        self.assertEqual(json.loads(read(self.root / ".amber" / "status.json"))["schema"], "sdd-amber/status")

    def test_switch_off(self):
        """[hooks-5] hooks.sessionStart = false silences the hook and leaves the files alone."""
        self.set_spec("fees", rules=[rule("fees-1")])
        config = self.config()
        config["hooks"] = {"sessionStart": False}
        self.save_config(config)
        self.assertEqual(self.start(), "")
        self.assertFalse((self.root / ".amber" / "status.json").exists())

    def test_line_is_cut(self):
        """[hooks-8] The session line is cut to 9,000 characters."""
        self.set_spec("fees", rules=[rule("fees-1")])
        original = common.MAX_OUTPUT
        self.assertEqual(original, 9000)
        self.assertLessEqual(len(self.start()), 9001)


# --- post-edit --------------------------------------------------------------------------------------------------------

class EditLogTests(HookBase):
    def test_edit_log_records_relative_paths(self):
        """[hooks-21] Each edited file's project-relative path is appended once to the session's edit log."""
        for tool in ("Write", "Edit", "MultiEdit"):
            self.assertEqual(self.edit("src/fees/a b.py", tool).stdout, "")
        self.edit("src/\u00e4/c.py")
        self.assertEqual(self.log(), ["src/fees/a b.py", "src/\u00e4/c.py"])
        raw = json.loads(read(common.edit_log_path(self.root, self.session)))
        self.assertEqual(raw["files"], self.log())

    def test_notebook_edit_uses_notebook_path(self):
        """[hooks-21] NotebookEdit carries notebook_path."""
        path = str(self.root / "nb" / "x.ipynb")
        self.hook("post-edit", tool_name="NotebookEdit", tool_input={"notebook_path": path})
        self.assertEqual(self.log(), ["nb/x.ipynb"])

    def test_outside_project_and_other_tools_ignored(self):
        """[hooks-21] Files outside the project root and other tools are ignored."""
        self.hook("post-edit", tool_name="Write", tool_input={"file_path": str(self.tmp / "elsewhere.py")})
        self.hook("post-edit", tool_name="Read", tool_input={"file_path": str(self.root / "a.py")})
        self.hook("post-edit", tool_name="Write", tool_input={})
        self.assertEqual(self.log(), [])

    def test_logs_are_per_session(self):
        """[hooks-21] Each session has its own log."""
        self.edit("a.py")
        self.hook("post-edit", session_id="other", tool_name="Write", tool_input={"file_path": str(self.root / "b.py")})
        self.assertEqual(self.log(), ["a.py"])
        self.assertEqual(common.read_edit_log(self.root, "other"), ["b.py"])

    def test_inbox_edit_regenerates_status(self):
        """[hooks-22] An edit under .amber/inbox/ regenerates inbox/status.json; other edits do not."""
        status = self.root / ".amber" / "inbox" / "status.json"
        self.assertFalse(status.exists())
        self.edit("src/fees/a.py")
        self.assertFalse(status.exists())
        write(self.root / ".amber" / "inbox" / "questions.md", Q1)
        self.edit(".amber/inbox/questions.md")
        doc = json.loads(read(status))
        self.assertEqual(doc["counts"]["questionsUnanswered"], 3)

    def test_session_id_in_file_name_is_sanitised(self):
        """[hooks-21] A strange session ID cannot leave the state folder."""
        self.hook("post-edit", session_id="../../x y", tool_name="Write",
                  tool_input={"file_path": str(self.root / "a.py")})
        names = [p.name for p in (self.root / ".amber" / ".state").iterdir()]
        self.assertEqual(names, ["edits-______x_y.json"])


PRINT_PY = "import sys; sys.stdout.write(%r * %d); sys.exit(%d)"


class LintTests(HookBase):
    """Linter and formatter are small Python one-liners; ``{file}`` is the absolute path of the edited file."""

    def setUp(self):
        super().setUp()
        self.file = self.root / "src" / "my pkg" / "m\u00f6dule.py"
        write(self.file, "x=1\n")
        self.marker = self.root / "lint-ran.txt"

    def configure(self, lint=None, fmt=None, trusted=True, on=True, glob="**/*.py", extra_rules=()):
        rule_entry = {"glob": glob}
        if fmt is not None:
            rule_entry["format"] = fmt
        if lint is not None:
            rule_entry["lint"] = lint
        config = self.config()
        config["lintOnEdit"] = on
        config["lintRules"] = list(extra_rules) + [rule_entry]
        self.save_config(config)
        if trusted:
            trust_mod.store_trust(self.root, config)

    def py(self, code, *args):
        return [sys.executable, "-c", code] + list(args) + ["{file}"]

    def touch_marker(self):
        return "open(%r, 'a').write('x')" % str(self.marker)

    def lint_edit(self):
        return self.edit("src/my pkg/m\u00f6dule.py")

    def test_untrusted_commands_not_run(self):
        """[hooks-23] Untrusted commands are never run."""
        self.configure(lint=self.py(self.touch_marker() + "; import sys; sys.exit(1)"), trusted=False)
        result = self.lint_edit()
        self.assertEqual(result.stdout, "")
        self.assertFalse(self.marker.exists())

    def test_command_change_after_trust_not_run(self):
        """[hooks-23] A changed command hash (edited amber.json) is untrusted again."""
        self.configure(lint=self.py("pass"))
        config = self.config()
        config["lintRules"][0]["lint"] = self.py(self.touch_marker())
        self.save_config(config)
        self.lint_edit()
        self.assertFalse(self.marker.exists())

    def test_switch_off_and_scope(self):
        """[hooks-23] Not run when lintOnEdit is off, for files under .amber/, and without a matching rule."""
        self.configure(lint=self.py(self.touch_marker()), on=False)
        self.lint_edit()
        self.assertFalse(self.marker.exists())
        self.configure(lint=self.py(self.touch_marker()))
        write(self.root / ".amber" / "behavior" / "x.py", "pass\n")
        self.edit(".amber/behavior/x.py")
        write(self.root / "notes.txt", "n\n")
        self.edit("notes.txt")
        self.hook("post-edit", tool_name="Write", tool_input={"file_path": str(self.tmp / "out.py")})
        self.assertFalse(self.marker.exists())
        self.lint_edit()
        self.assertTrue(self.marker.exists())

    def test_first_matching_rule_wins(self):
        """[hooks-23] The first lintRules entry that matches is used, only that one."""
        first = {"glob": "src/**/*.py", "lint": self.py(self.touch_marker() + "; import sys; sys.exit(1)")}
        self.configure(lint=self.py("pass"), extra_rules=[first])
        result = self.lint_edit()
        self.assertEqual(json.loads(result.stdout)["decision"], "block")
        self.assertTrue(self.marker.exists())

    def test_lint_failure_blocks_with_output(self):
        """[hooks-24][hooks-25] Format runs before lint without a shell; a failing linter blocks with its output."""
        order = self.root / "order.txt"
        fmt = self.py("open(%r, 'a').write('F')" % str(order))
        lint = self.py("import sys; open(%r, 'a').write('L'); sys.stdout.buffer.write(('E501 line too long: ' + sys.argv[1]).encode('utf-8')); sys.exit(1)"
                       % str(order))
        self.configure(lint=lint, fmt=fmt)
        reason = self.blocked(self.lint_edit())
        self.assertEqual(read(order), "FL")
        self.assertIn("E501 line too long: " + str(self.file), reason)

    def test_arguments_are_not_interpreted_by_a_shell(self):
        """[hooks-24] No shell: metacharacters in the file name stay literal."""
        odd = self.root / "src" / "a & b ; c.py"
        write(odd, "x\n")
        self.configure(lint=self.py("import sys; sys.stdout.buffer.write(sys.argv[1].encode('utf-8')); sys.exit(1)"))
        result = self.edit("src/a & b ; c.py")
        self.assertIn(str(odd), self.blocked(result))

    def test_output_cut_to_4000_keeping_the_beginning(self):
        """[hooks-25] Linter output is cut to 4,000 characters; the beginning stays."""
        self.configure(lint=self.py("import sys; sys.stdout.write('A' * 10); sys.stdout.write('b' * 9000); sys.exit(1)"))
        reason = self.blocked(self.lint_edit())
        body = reason.split("\n", 1)[1]
        self.assertTrue(body.startswith("A" * 10 + "b" * 100))
        self.assertEqual(body.count("b"), 3990)
        self.assertIn("[output cut to 4000 characters]", reason)
        self.assertLess(len(reason), 9000)

    def test_success_prints_nothing(self):
        """[hooks-25] A clean lint prints nothing."""
        self.configure(lint=self.py("pass"))
        result = self.lint_edit()
        self.assertEqual((result.exit_code, result.stdout), (0, ""))

    def test_reformat_note(self):
        """[hooks-26] A changed file is reported: as context when lint passes, inside the block when it fails."""
        fmt = self.py("import sys, pathlib; p = pathlib.Path(sys.argv[1]); p.write_text(p.read_text().replace('x=1', 'x = 1'))")
        self.configure(fmt=fmt, lint=self.py("pass"))
        result = self.lint_edit()
        data = json.loads(result.stdout)
        self.assertEqual(data["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("The file was reformatted; read it again before the next edit.",
                      data["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(read(self.file), "x = 1\n")
        # formatted already: no note
        self.assertEqual(self.lint_edit().stdout, "")
        write(self.file, "x=1\n")
        self.configure(fmt=fmt, lint=self.py("import sys; print('bad'); sys.exit(1)"))
        reason = self.blocked(self.lint_edit())
        self.assertIn("bad", reason)
        self.assertIn("The file was reformatted; read it again before the next edit.", reason)

    def test_fourth_consecutive_failure_stops_blocking(self):
        """[hooks-27] From the fourth failure on the same file: a note, no block. A success resets the counter."""
        failing = self.py("import sys; print('bad'); sys.exit(1)")
        self.configure(lint=failing)
        for _ in range(3):
            self.blocked(self.lint_edit())
        data = json.loads(self.lint_edit().stdout)
        self.assertNotIn("decision", data)
        note = data["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Linting still fails for `src/my pkg/m\u00f6dule.py`. Stop retrying, record the problem in "
                      "`.amber/inbox/` and continue.", note)
        self.assertIn("additionalContext", self.lint_edit().stdout)
        self.configure(lint=self.py("pass"))
        self.assertEqual(self.lint_edit().stdout, "")
        self.configure(lint=failing)
        self.blocked(self.lint_edit())

    def test_failures_are_counted_per_file(self):
        """[hooks-27] The counter is per file."""
        write(self.root / "src" / "other.py", "y\n")
        self.configure(lint=self.py("import sys; sys.exit(1)"))
        for _ in range(3):
            self.blocked(self.lint_edit())
        self.blocked(self.edit("src/other.py"))

    def test_missing_tool_reported_once_per_session(self):
        """[hooks-28] A missing tool is a note, once per session, not a lint failure."""
        self.configure(lint=["no-such-linter-xyz", "{file}"])
        first = json.loads(self.lint_edit().stdout)
        self.assertNotIn("decision", first)
        self.assertIn("`no-such-linter-xyz` was not found", first["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.lint_edit().stdout, "")
        other = self.hook("post-edit", session_id="second", tool_name="Write", tool_input={"file_path": str(self.file)})
        self.assertIn("was not found", other.stdout)

    def test_timeout_is_a_note(self):
        """[hooks-24] A command that exceeds its limit is killed and reported, not treated as a lint failure."""
        self.configure(lint=self.py("import time; time.sleep(30)"))
        original = post_edit.LINT_TIMEOUT
        post_edit.LINT_TIMEOUT = 1
        try:
            data = json.loads(self.lint_edit().stdout)
        finally:
            post_edit.LINT_TIMEOUT = original
        self.assertNotIn("decision", data)
        self.assertIn("timed out", data["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(original, 60)


# --- stop -------------------------------------------------------------------------------------------------------------

class StopTests(HookBase):
    def stop(self, **extra):
        return self.hook("stop", **extra)

    def code_edit(self, rel="src/fees/calc.py"):
        self.edit(rel)

    def test_allows_without_log(self):
        """[hooks-34] An empty edit log allows the stop."""
        self.assertEqual(self.stop().stdout, "")

    def test_switched_off(self):
        """[hooks-29][hooks-5] hooks.stopCheck = false allows the stop."""
        config = self.config()
        config["hooks"] = {"stopCheck": False}
        self.save_config(config)
        self.code_edit()
        self.assertEqual(self.stop().stdout, "")

    def test_edited_code_without_blueprint_blocks_once(self):
        """[hooks-40][hooks-39] Source edits without a blueprint change block with the first feedback text, once."""
        self.code_edit()
        reason = self.blocked(self.stop())
        self.assertEqual(reason, "You changed code in `fees` but not the blueprint. Check whether "
                                 "`.amber/behavior/fees/spec.md` or its decisions need an update. If behavior did not "
                                 "change (pure refactoring), end your answer with 'Blueprint unchanged: <reason>'.")
        self.assertEqual(self.log(), [])
        self.assertEqual(self.stop().stdout, "")

    def test_no_second_reminder_for_the_same_edits(self):
        """[hooks-39] The log is cleared at each evaluation: a new reminder needs new edits."""
        self.code_edit()
        self.blocked(self.stop())
        self.assertEqual(self.stop().stdout, "")
        self.code_edit()
        self.blocked(self.stop())

    def test_loop_prevention(self):
        """[hooks-33] stop_hook_active allows the stop, and the edits stay in the log."""
        self.code_edit()
        self.assertEqual(self.stop(stop_hook_active=True).stdout, "")
        self.assertEqual(self.log(), ["src/fees/calc.py"])
        self.blocked(self.stop(stop_hook_active=False))

    def test_blueprint_unchanged_phrase(self):
        """[hooks-35][hooks-F3] 'Blueprint unchanged:' clears the log and allows."""
        self.code_edit()
        result = self.stop(last_assistant_message="Renamed a helper.\nBlueprint unchanged: pure refactoring")
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.log(), [])
        self.code_edit()
        self.blocked(self.stop(last_assistant_message="Blueprint changed: yes"))

    def test_mapping_ignores_tests_docs_and_unmapped_files(self):
        """[hooks-36] Test files, docs/ and files that belong to no area never trigger a reminder."""
        config = self.config()
        config["testPaths"] = ["tests/**"]
        self.save_config(config)
        for rel in ("tests/fees/test_x.py", "docs/fees/guide.md", "tools/build.py", "README.md"):
            self.edit(rel)
        self.assertEqual(self.stop().stdout, "")

    def test_area_paths_override_folder_names(self):
        """[hooks-36] areaPaths decide the area; a folder named like another area does not matter."""
        config = self.config()
        config["areaPaths"] = {"members": ["src/fees/**"]}
        self.save_config(config)
        self.code_edit()
        reason = self.blocked(self.stop())
        self.assertIn("`members`", reason)
        self.assertNotIn("`fees`", reason)

    def test_file_name_without_extension_maps_to_area(self):
        """[hooks-36] Without areaPaths a file name (without extension) equal to the area ID counts."""
        self.edit("lib/members.py")
        self.assertIn("`members`", self.blocked(self.stop()))

    def test_covered_by_behavior_path(self):
        """[hooks-37] A path under .amber/behavior/<area>/ covers that area, and only that area."""
        self.code_edit()
        self.edit(".amber/behavior/fees/decisions/D00001-x.md")
        self.assertEqual(self.stop().stdout, "")
        self.code_edit("src/members/m.py")
        self.edit(".amber/behavior/fees/decisions/D00001-x.md")
        self.assertIn("in `members` but not", self.blocked(self.stop()))

    def test_covered_by_inbox(self):
        """[hooks-37] Any path under the inbox covers every edited area."""
        self.code_edit()
        self.code_edit("src/members/m.py")
        write(self.root / ".amber" / "inbox" / "note.md", "# n\n")
        self.edit(".amber/inbox/note.md")
        self.assertEqual(self.stop().stdout, "")

    def test_uncovered_area_is_named(self):
        """[hooks-40] Only the uncovered area is named."""
        self.code_edit()
        self.code_edit("src/members/m.py")
        self.edit(".amber/behavior/fees/spec.md")
        reason = self.blocked(self.stop())
        self.assertIn("in `members` but not", reason)
        self.assertNotIn("`fees`", reason.split("\n\n")[0])

    def test_planned_rules_of_edited_areas(self):
        """[hooks-66][hooks-40] Planned rules of an area whose code was edited are listed with the promote command."""
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2"), rule("fees-3", status="implemented")])
        self.set_spec("members", rules=[rule("members-1")])
        self.code_edit()
        self.edit(".amber/behavior/fees/spec.md")
        reason = self.blocked(self.stop())
        self.assertIn("These rules are still `planned`: `fees-1, fees-2`. If their tests are green, run "
                      "`sdd-amber rules promote fees-1 fees-2`. If the feature is deliberately unfinished, say so.",
                      reason)
        self.assertNotIn("members-1", reason)
        self.assertNotIn("You changed code", reason)

    def test_planned_rules_after_a_spec_edit_alone_are_not_reported(self):
        """[hooks-66] A spec edited without code (the result of resolve) causes no planned-rule reminder."""
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2")])
        self.edit(".amber/behavior/fees/spec.md")
        self.assertNotIn("still `planned`", self.stop().stdout)

    def test_rules_without_audit_event(self):
        """[hooks-66][hooks-40] Non-removed rules that no audit event mentions are listed."""
        self.set_spec("fees", rules=[rule("fees-1", status="implemented"), rule("fees-2", status="removed",
                                                                             decision="D00001")])
        self.edit(".amber/behavior/fees/spec.md")
        reason = self.blocked(self.stop())
        self.assertEqual(reason, "These rules have no audit event: `fees-1`. Record the request they came from with "
                                 "`sdd-amber audit new --kind feature` (summary and atomic requirements, not the "
                                 "user's wording).")

    def test_all_three_parts_combine(self):
        """[hooks-40] The parts that apply are combined."""
        self.set_spec("fees", rules=[rule("fees-1")])
        self.code_edit()
        reason = self.blocked(self.stop())
        self.assertEqual(len(reason.split("\n\n")), 3)

    def test_edited_area_with_clean_rules_passes(self):
        """[hooks-66] Nothing planned and everything with an origin: the stop is allowed."""
        self.edit(".amber/behavior/members/spec.md")
        self.assertEqual(self.stop().stdout, "")

    def test_neither_tests_nor_git(self):
        """[hooks-41] The stop check starts no process."""
        import subprocess as sp
        original = sp.Popen
        sp.Popen = lambda *a, **k: self.fail("a process was started")
        try:
            self.set_spec("fees", rules=[rule("fees-1")])
            self.code_edit()
            self.blocked(self.stop())
        finally:
            sp.Popen = original

    def test_long_feedback_is_cut(self):
        """[hooks-8][hooks-40] A very long list of rules stays below 9,000 characters."""
        self.set_spec("fees", rules=[rule("fees-%d" % n, text="Rule %d." % n) for n in range(1, 400)])
        self.edit(".amber/behavior/fees/spec.md")
        result = self.stop()
        self.assertLessEqual(len(json.loads(result.stdout)["reason"]), 9000)


class StopRunTests(HookBase):
    """A rebuild or implement run is in progress."""

    def setUp(self):
        super().setUp()
        self.state = synthetic("implement")
        run_state.save(self.root, self.state)

    def advance(self):
        state = run_state.load(self.root, "implement")
        engine.start_current(state)
        engine.pass_current(state, self.root)
        run_state.save(self.root, state)

    def run_state_name(self):
        return run_state.load_view(self.root, "implement")["state"]

    def test_blocks_at_the_first_stop_of_a_turn(self):
        """[hooks-30] A running run blocks the stop with the continue message."""
        marker = live.progress_marker(self.root)
        reason = self.blocked(self.hook("stop"))
        self.assertEqual(reason, "A `implement` run is in progress (step `%s`). Continue the loop with `sdd-amber "
                                 "implement next`. If an agent is still working on the step in the background, wait "
                                 "for its notification and stop. If you cannot continue, say exactly why and stop."
                                 % marker["label"])
        self.assertEqual(self.run_state_name(), "running")

    def test_keeps_blocking_while_progress_is_made_also_when_active(self):
        """[hooks-30] With progress since the previous block the stop stays blocked, also with stop_hook_active."""
        self.blocked(self.hook("stop"))
        for _ in range(3):
            self.advance()
            self.blocked(self.hook("stop", stop_hook_active=True))
        self.assertEqual(self.run_state_name(), "running")

    def test_pauses_without_progress(self):
        """[hooks-68] No progress since the previous block and no step handed out: the stop is allowed and the run
        paused."""
        self.blocked(self.hook("stop"))
        result = self.hook("stop", stop_hook_active=True)
        self.assertEqual((result.exit_code, result.stdout), (0, ""))
        state = run_state.load_view(self.root, "implement")
        self.assertEqual((state["state"], state["reason"]), ("paused", "stopped without progress"))
        self.assertEqual(self.hook("stop", stop_hook_active=True).stdout, "")

    def test_waiting_for_a_working_agent_does_not_pause(self):
        """[hooks-68] A handed-out step that is not stalled: the second stop is allowed and the run keeps running."""
        state = run_state.load(self.root, "implement")
        engine.start_current(state)
        run_state.save(self.root, state)
        self.blocked(self.hook("stop"))
        result = self.hook("stop", stop_hook_active=True)
        self.assertEqual((result.exit_code, result.stdout), (0, ""))
        self.assertEqual(self.run_state_name(), "running")

    def test_new_turn_blocks_again_even_without_progress(self):
        """[hooks-30] A new user turn (stop_hook_active false) has no previous block: it blocks again."""
        self.blocked(self.hook("stop"))
        self.blocked(self.hook("stop", stop_hook_active=False))
        self.assertEqual(self.run_state_name(), "running")

    def test_progress_marker_is_per_session(self):
        """[hooks-68] A marker stored by another session does not count as a previous block."""
        self.blocked(self.hook("stop", session_id="a"))
        self.blocked(self.hook("stop", session_id="b", stop_hook_active=True))
        self.assertEqual(self.run_state_name(), "running")

    def test_blueprint_check_skipped_while_running(self):
        """[hooks-32] While a run runs, edits of source files cause no blueprint reminder."""
        self.edit("src/fees/calc.py")
        reason = self.blocked(self.hook("stop"))
        self.assertIn("run is in progress", reason)
        self.assertNotIn("blueprint", reason.split(".")[0])
        self.assertEqual(self.log(), [])

    def test_other_run_status_continues_with_the_blueprint_check(self):
        """[hooks-32] A paused run does not block; the blueprint check applies."""
        state = run_state.load(self.root, "implement")
        engine.pause(state, "user")
        run_state.save(self.root, state)
        self.assertEqual(self.hook("stop").stdout, "")
        self.edit("src/fees/calc.py")
        self.assertIn("You changed code in `fees`", self.blocked(self.hook("stop")))

    def test_rebuild_run_also_blocks(self):
        """[hooks-30] A rebuild run is handled like an implement run."""
        run_state.save(self.root, synthetic("rebuild"))
        state = run_state.load(self.root, "implement")
        engine.pause(state, "user")
        run_state.save(self.root, state)
        reason = self.blocked(self.hook("stop"))
        self.assertIn("A `rebuild` run is in progress", reason)
        self.assertIn("`sdd-amber rebuild next`", reason)

    def test_no_run_removes_stale_marker(self):
        """[hooks-30] The stored marker disappears when no run is running."""
        self.blocked(self.hook("stop"))
        self.assertTrue(stop_hook.progress_path(self.root).exists())
        state = run_state.load(self.root, "implement")
        engine.pause(state, "user")
        run_state.save(self.root, state)
        self.hook("stop")
        self.assertFalse(stop_hook.progress_path(self.root).exists())


# --- launchers --------------------------------------------------------------------------------------------------------

FAKE_PYTHON = """#!/bin/sh
if [ "$1" = "-c" ]; then
  exit %(probe)d
fi
{
  echo "who: $0"
  echo "args: $*"
  echo "PYTHONPATH=$PYTHONPATH"
  echo "PYTHONDONTWRITEBYTECODE=$PYTHONDONTWRITEBYTECODE"
  echo "PYTHONUTF8=$PYTHONUTF8"
  echo "stdin: $(cat)"
} >> "$FAKE_LOG"
echo "fake-output"
exit %(exit)d
"""


@unittest.skipIf(SH is None, "no POSIX sh found")
class LauncherTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.fakebin = self.tmp / "fake bin \u00e4"
        self.fakebin.mkdir()
        self.log_file = self.tmp / "fake.log"
        self.bare = self.tmp / "no blueprint"
        self.bare.mkdir()

    def fake(self, name, probe=0, exit_code=0):
        path = self.fakebin / name
        path.write_bytes((FAKE_PYTHON % {"probe": probe, "exit": exit_code}).encode("utf-8"))
        return path

    def logged(self):
        return self.log_file.read_text(encoding="utf-8") if self.log_file.exists() else ""

    def launch(self, args, stdin="", cwd=None, candidates=None, project=None, path_extra=True, extra_env=None):
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        env["FAKE_LOG"] = posix(self.log_file)
        if path_extra:
            env["PATH"] = str(self.fakebin) + os.pathsep + env.get("PATH", "")
        if candidates is not None:
            env["SDD_AMBER_PYTHON_CANDIDATES"] = candidates
        env["CLAUDE_PROJECT_DIR"] = str(project) if project is not None else ""
        env.update(extra_env or {})
        done = subprocess.run([SH, posix(LAUNCHER)] + list(args), input=stdin.encode("utf-8"),
                              cwd=str(cwd or self.root), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=120)
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    def test_no_interpreter_normal_subcommand(self):
        """[hooks-12] Without an interpreter a normal subcommand prints one line to stderr and exits 2."""
        code, out, err = self.launch(["status"], candidates="no-such-python-xyz")
        self.assertEqual((code, out, err.strip()), (2, "", NO_PYTHON_LINE))

    def test_no_interpreter_hooks_are_silent(self):
        """[hooks-13] Without an interpreter hooks exit 0 silently; session-start prints the line to stdout."""
        for name in ("stop", "pre-tool", "post-edit"):
            self.assertEqual(self.launch(["hook", name], "{}", candidates="no-such-python-xyz"), (0, "", ""), name)
        code, out, err = self.launch(["hook", "session-start"], "{}", candidates="no-such-python-xyz")
        self.assertEqual((code, out.strip(), err), (0, NO_PYTHON_LINE, ""))

    def test_no_python_on_a_path_without_python(self):
        """[hooks-12][hooks-13] A PATH with only the shell's own folder has no Python: the same results."""
        env_path = os.path.dirname(SH)
        code, out, err = self.launch(["status"], path_extra=False, extra_env={"PATH": env_path})
        if code != 2:
            self.skipTest("a Python interpreter is reachable from the shell folder")
        self.assertEqual(err.strip(), NO_PYTHON_LINE)
        self.assertEqual(self.launch(["hook", "stop"], "{}", path_extra=False, extra_env={"PATH": env_path}),
                         (0, "", ""))
        self.assertEqual(self.launch(["hook", "session-start"], "{}", path_extra=False,
                                     extra_env={"PATH": env_path})[1].strip(), NO_PYTHON_LINE)

    def test_without_blueprint_python_is_not_started(self):
        """[hooks-14] Hooks exit 0 at once without a blueprint; no interpreter is started, not even for the probe."""
        self.fake("fakepy")
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            self.assertEqual(self.launch(["hook", name], "{}", cwd=self.bare, candidates="fakepy"), (0, "", ""), name)
        self.assertEqual(self.logged(), "")
        # session-start without a blueprint prints nothing even when there is no interpreter at all
        self.assertEqual(self.launch(["hook", "session-start"], "{}", cwd=self.bare, candidates="nope"), (0, "", ""))

    def test_blueprint_found_from_project_dir_and_parent_folders(self):
        """[hooks-14] The walk starts at CLAUDE_PROJECT_DIR or the current directory and goes up."""
        self.fake("fakepy")
        sub = self.root / "src" / "a b" / "\u00fc"
        sub.mkdir(parents=True)
        self.launch(["hook", "stop"], "{}", cwd=sub, candidates="fakepy")
        self.assertIn("args: -m sdd_amber hook stop", self.logged())
        self.log_file.unlink()
        self.launch(["hook", "stop"], "{}", cwd=self.bare, candidates="fakepy", project=sub)
        self.assertIn("args: -m sdd_amber hook stop", self.logged())

    def test_interpreter_order_and_version_probe(self):
        """[hooks-10] The first interpreter that reports 3.9 or newer is used; others are skipped."""
        self.fake("oldpy", probe=1)
        self.fake("newpy")
        self.fake("laterpy")
        self.launch(["status"], candidates="missing-one|oldpy|newpy|laterpy")
        text = self.logged()
        self.assertIn("newpy", text)
        self.assertNotIn("oldpy", text.replace("laterpy", ""))
        self.assertNotIn("laterpy", text)

    def test_py_dash_3_form(self):
        """[hooks-10] A candidate with arguments such as `py -3` works."""
        self.fake("pylauncher")
        self.launch(["status"], candidates="nothing|pylauncher -3")
        self.assertIn("args: -3 -m sdd_amber status", self.logged())

    def test_python_environment(self):
        """[hooks-11] PYTHONPATH is the plugin's scripts folder; no bytecode; UTF-8; arguments pass through."""
        self.fake("fakepy")
        code, out, _ = self.launch(["decision", "show", "D00001", "--json", "\u00e4 b"], candidates="fakepy")
        self.assertEqual((code, out.strip()), (0, "fake-output"))
        text = self.logged()
        self.assertIn("args: -m sdd_amber decision show D00001 --json \u00e4 b", text)
        scripts = [line for line in text.splitlines() if line.startswith("PYTHONPATH=")][0][len("PYTHONPATH="):]
        self.assertEqual(os.path.normcase(os.path.realpath(scripts.replace("\\", "/"))),
                         os.path.normcase(os.path.realpath(str(ROOT / "scripts"))))
        self.assertIn("PYTHONDONTWRITEBYTECODE=1", text)
        self.assertIn("PYTHONUTF8=1", text)

    def test_exit_code_of_the_program_is_passed_on(self):
        """[hooks-11] The exit code of the program is the exit code of the launcher."""
        self.fake("fakepy", exit_code=3)
        self.assertEqual(self.launch(["status"], candidates="fakepy")[0], 3)

    def test_launcher_works_through_a_symbolic_link(self):
        """[hooks-11] The scripts folder is found relative to the real script location when started via a link."""
        link = self.tmp / "linked launcher"
        try:
            os.symlink(str(LAUNCHER), str(link))
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links are not available")
        self.fake("fakepy")
        env = dict(os.environ, FAKE_LOG=posix(self.log_file), SDD_AMBER_PYTHON_CANDIDATES="fakepy",
                   PATH=str(self.fakebin) + os.pathsep + os.environ.get("PATH", ""))
        done = subprocess.run([SH, posix(link), "status"], cwd=str(self.root), env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, input=b"")
        if b"fake-output" not in done.stdout:
            self.skipTest("this shell does not follow symbolic links created by Python")
        scripts = [line for line in self.logged().splitlines() if line.startswith("PYTHONPATH=")][0]
        self.assertTrue(scripts.replace("\\", "/").rstrip("/").endswith("scripts"))

    # -- pre-tool fast path ---------------------------------------------------------------------------------------
    def pre_tool(self, tool_json, stdin=None):
        self.log_file.write_text("", encoding="utf-8") if False else None
        if self.log_file.exists():
            self.log_file.unlink()
        text = stdin if stdin is not None else '{"session_id":"s","tool_name":%s,"tool_input":{"file_path":"x"}}' % tool_json
        code, out, err = self.launch(["hook", "pre-tool"], text, candidates="fakepy")
        self.assertEqual(code, 0, err)
        return "args: -m sdd_amber hook pre-tool" in self.logged()

    def test_pre_tool_fast_exit_for_read_tools(self):
        """[hooks-15] Read, Grep, Glob and Bash exit at once when no run, no lock and no 'amber-' text exist."""
        self.fake("fakepy")
        for tool in ("Read", "Grep", "Glob", "Bash"):
            self.assertFalse(self.pre_tool('"%s"' % tool), tool)
        for tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            self.assertTrue(self.pre_tool('"%s"' % tool), tool)

    def test_pre_tool_fast_exit_tolerates_whitespace(self):
        """[hooks-15] The tool name is found with spaces, tabs and line breaks around the colon."""
        self.fake("fakepy")
        for text in ('{"tool_name" : "Read", "tool_input": {}}', '{"tool_name":\t"Bash"}',
                     '{\n  "session_id": "s",\n  "tool_name"\n  :\n  "Glob",\n  "cwd": "c"\n}'):
            self.assertFalse(self.pre_tool(None, stdin=text), text)
        self.assertTrue(self.pre_tool(None, stdin='{"tool_name" : "Write"}'))
        self.assertTrue(self.pre_tool(None, stdin='{"nothing": 1}'))
        self.assertTrue(self.pre_tool(None, stdin=""))

    def test_pre_tool_conditions_start_python(self):
        """[hooks-15] A run state, a test lock or the text 'amber-' in the input keep the guard running."""
        self.fake("fakepy")
        self.assertFalse(self.pre_tool('"Read"'))
        self.assertTrue(self.pre_tool(None, stdin='{"tool_name":"Bash","tool_input":{"command":"cat .amber-x"}}'))
        self.assertTrue(self.pre_tool(None, stdin='{"tool_name":"Read","tool_input":{"agent_type":"sdd-amber:amber-x"}}'))
        lock = self.root / ".amber" / ".lock-tests"
        write(lock, "")
        self.assertTrue(self.pre_tool('"Read"'))
        lock.unlink()
        state = self.root / ".amber" / "rebuild-state.json"
        write(state, "{}")
        self.assertTrue(self.pre_tool('"Grep"'))
        state.unlink()
        implement = self.root / ".amber" / ".state" / "implement-state.json"
        write(implement, "{}")
        self.assertTrue(self.pre_tool('"Bash"'))
        implement.unlink()
        self.assertFalse(self.pre_tool('"Bash"'))

    def test_pre_tool_hands_on_the_same_input(self):
        """[hooks-15] The input read for the fast path reaches the program unchanged."""
        self.fake("fakepy")
        text = '{"tool_name":"Write","tool_input":{"file_path":"C:\\\\a\\\\\\u00e4 b.py","content":"line1\\nline2"}}'
        self.pre_tool(None, stdin=text)
        self.assertIn("stdin: " + text, self.logged())

    # -- real program ---------------------------------------------------------------------------------------------
    def real(self, args, stdin="", cwd=None, project=None):
        return self.launch(args, stdin, cwd=cwd, project=project, path_extra=False)

    def test_real_hook_through_launcher(self):
        """[hooks-11][hooks-18] The launcher starts the real program: session-start prints the line."""
        self.set_spec("fees", rules=[rule("fees-1"), rule("fees-2")])
        code, out, err = self.real(["hook", "session-start"], '{"session_id": "s"}')
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "sdd-amber: 2 planned rules\n")

    def test_real_stop_hook_through_launcher(self):
        """[hooks-F4] The stop hook blocks with the JSON format through the launcher, with spaces and umlauts in paths."""
        payload = json.dumps({"session_id": "s", "cwd": str(self.root), "tool_name": "Write",
                              "tool_input": {"file_path": str(self.root / "src" / "fees" / "\u00e4 x.py")}})
        self.assertEqual(self.real(["hook", "post-edit"], payload)[0:2], (0, ""))
        code, out, err = self.real(["hook", "stop"], json.dumps({"session_id": "s", "cwd": str(self.root)}))
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_real_hook_pre_tool_without_objection(self):
        """[hooks-43] The pre-tool hook runs through the launcher and prints nothing when it has no objection."""
        payload = json.dumps({"session_id": "s", "tool_name": "Write", "tool_input": {"file_path": "x"},
                              "cwd": str(self.root)})
        self.assertEqual(self.real(["hook", "pre-tool"], payload), (0, "", ""))

    def test_real_normal_subcommand(self):
        """[hooks-11] A normal subcommand runs and returns its output."""
        code, out, err = self.real(["status", "--json"])
        self.assertIn(code, (0, 1), err)
        self.assertEqual(json.loads(out)["schema"], "sdd-amber/status")

    def test_garbage_input_never_exit_2(self):
        """[hooks-3] Broken input through the launcher ends with exit code 0."""
        for name in ("session-start", "pre-tool", "post-edit", "stop"):
            code, _, _ = self.real(["hook", name], "this is not json")
            self.assertEqual(code, 0, name)


@unittest.skipUnless(os.name == "nt", "cmd.exe launcher")
class CmdLauncherTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.bare = self.tmp / "no blueprint"
        self.bare.mkdir()

    def launch(self, args, stdin="", cwd=None, candidates=None):
        env = dict(os.environ)
        env.pop("SDD_AMBER_PYTHON_CANDIDATES", None)
        env["CLAUDE_PROJECT_DIR"] = ""
        if candidates:
            env["SDD_AMBER_PYTHON_CANDIDATES"] = candidates
        done = subprocess.run(["cmd.exe", "/c", str(LAUNCHER_CMD)] + list(args), input=stdin.encode("utf-8"),
                              cwd=str(cwd or self.root), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=120)
        return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

    def test_no_interpreter(self):
        """[hooks-16][hooks-12][hooks-13] Same behavior without an interpreter as the shell launcher."""
        code, out, err = self.launch(["status"], candidates="no-such-python-xyz")
        self.assertEqual((code, out, err.strip()), (2, "", NO_PYTHON_LINE))
        self.assertEqual(self.launch(["hook", "stop"], "{}", candidates="no-such-python-xyz"), (0, "", ""))
        code, out, err = self.launch(["hook", "session-start"], "{}", candidates="no-such-python-xyz")
        self.assertEqual((code, out.strip(), err), (0, NO_PYTHON_LINE, ""))

    def test_hook_without_blueprint_exits_at_once(self):
        """[hooks-16][hooks-14] No blueprint: exit 0 without starting an interpreter."""
        self.assertEqual(self.launch(["hook", "session-start"], "{}", cwd=self.bare, candidates="no-such-python-xyz"),
                         (0, "", ""))

    def test_real_program(self):
        """[hooks-16][hooks-11] The real program runs through cmd.exe, hooks included."""
        code, out, err = self.launch(["status", "--json"])
        self.assertIn(code, (0, 1), err)
        self.assertEqual(json.loads(out)["schema"], "sdd-amber/status")
        self.set_spec("fees", rules=[rule("fees-1")])
        code, out, err = self.launch(["hook", "session-start"], "{}")
        self.assertEqual((code, out.strip()), (0, "sdd-amber: 1 planned rule"))


if __name__ == "__main__":
    unittest.main()
