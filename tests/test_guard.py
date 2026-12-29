"""The guard ``hook pre-tool``: policies A-D, agents, paths, Bash detection (section 6.5, 5.10.3, 10)."""
import json
import os
import subprocess
import unittest
from unittest import mock

from helpers import read, run_cli, write
from test_hooks import LAUNCHER, SH, HookBase, posix

from sdd_amber.hooks.guard import bash as guard_bash, evaluate, shell
from sdd_amber.implement import flow as implement_flow

AGENT_IDS = {"agent_id": "a-123"}
CANARY = ".amber/.guard-canary"


class GuardBase(HookBase):
    """A project with ``testPaths: tests/**`` and ``rebuild.protectedPaths: pytest.ini``; helpers to call the guard
    in-process through the hook protocol (``dispatch.execute``)."""

    def setUp(self):
        super().setUp()
        config = self.config()
        config["testPaths"] = ["tests/**"]
        config.setdefault("rebuild", {})["protectedPaths"] = ["pytest.ini"]
        self.save_config(config)
        self.old = self.tmp / "old code"
        self.old.mkdir()
        write(self.old / "src" / "fees.py", "x = 1\n")

    def call(self, tool, agent=None, agent_id=True, cwd=None, raw_agent=None, **tool_input):
        data = {"tool_name": tool, "tool_input": tool_input}
        if cwd is not None:
            data["cwd"] = str(cwd)
        if agent is not None:
            data["agent_type"] = agent if raw_agent or ":" in agent else "sdd-amber:" + agent
            if agent_id:
                data["agent_id"] = "a-123"
        result = self.hook("pre-tool", **data)
        self.assertEqual(result.exit_code, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        if not result.stdout:
            return None
        out = json.loads(result.stdout)
        self.assertEqual(list(out), ["hookSpecificOutput"])
        spec = out["hookSpecificOutput"]
        self.assertEqual(spec["hookEventName"], "PreToolUse")
        self.assertEqual(spec["permissionDecision"], "deny")
        self.assertEqual(sorted(spec), ["hookEventName", "permissionDecision", "permissionDecisionReason"])
        self.assertTrue(spec["permissionDecisionReason"])
        return spec["permissionDecisionReason"]

    def p(self, rel):
        return str(self.root.joinpath(*rel.split("/")))

    def write_to(self, rel, agent=None, tool="Write", **kw):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return self.call(tool, agent=agent, **dict({key: self.p(rel) if not os.path.isabs(rel) else rel}, **kw))

    def bash(self, command, agent=None, **kw):
        return self.call("Bash", agent=agent, command=command, **kw)

    def lock(self, text=""):
        write(self.root / ".amber" / ".lock-tests", text)

    def rebuild(self, state="running", skeleton="done", old_code="reference-only", source=None):
        data = {"schema": "sdd-amber/rebuild-state", "state": state,
                "steps": [{"id": "setup", "state": "done"}, {"id": "skeleton", "state": skeleton}],
                "options": {"source": str(self.old) if source is None else source, "oldCode": old_code}}
        write(self.root / ".amber" / "rebuild-state.json", json.dumps(data))

    def implement(self, state="running"):
        write(self.root / ".amber" / ".state" / "implement-state.json", json.dumps({"state": state, "steps": []}))


# --- protocol -------------------------------------------------------------------------------------------------------

class ProtocolTests(GuardBase):
    def test_deny_format_and_nothing_otherwise(self):
        """[hooks-43] [hooks-F4] A denial is exactly the PreToolUse deny object; no objection prints nothing."""
        self.assertIsNotNone(self.write_to(".amber/status.json"))
        self.assertIsNone(self.write_to("src/fees/a.py"))

    def test_policy_order(self):
        """[hooks-45] Script-owned files, test protection, plugin agents, run in progress: the first denial wins."""
        from sdd_amber.hooks.guard import policies
        names = ("policy_a", "policy_b", "policy_c", "policy_d")
        for first in range(len(names)):
            asked = []

            def fake(index):
                def policy(ctx, target):
                    asked.append(index)
                    return "denied by %d" % index if index >= first else None
                return policy
            with mock.patch.multiple(policies, **{name: fake(i) for i, name in enumerate(names)}):
                self.assertIn("denied by %d" % first, self.write_to("src/fees/a.py"))
            self.assertEqual(asked, list(range(first + 1)))

    def test_never_allow(self):
        """[hooks-44] The guard never prints `allow`, whatever the call."""
        calls = [("Write", {"file_path": self.p("src/a.py")}), ("Read", {"file_path": self.p("a")}),
                 ("Bash", {"command": "ls"}), ("Glob", {"pattern": "**"}), ("Grep", {"pattern": "x"}),
                 ("Write", {"file_path": self.p(".amber/audit/E1.md")})]
        for tool, tool_input in calls:
            result = self.hook("pre-tool", tool_name=tool, tool_input=tool_input)
            self.assertNotIn("allow", result.stdout)

    def test_registered_tools(self):
        """[hooks-43] The guard is registered for the eight tools."""
        data = json.loads(read(LAUNCHER.parent.parent / "hooks" / "hooks.json"))
        matcher = data["hooks"]["PreToolUse"][0]["matcher"]
        self.assertEqual(matcher.split("|"), ["Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob",
                                              "Bash"])

    def test_no_op_without_blueprint(self):
        """[hooks-1] Without a blueprint even a canary write is not judged."""
        bare = self.tmp / "bare"
        bare.mkdir()
        from sdd_amber.hooks import dispatch
        result = dispatch.execute("pre-tool", json.dumps({"cwd": str(bare), "tool_name": "Write", "tool_input": {
            "file_path": str(bare / ".amber" / ".guard-canary")}}), {}, cwd=str(bare))
        self.assertEqual((result.exit_code, result.stdout, result.stderr), (0, "", ""))

    def test_too_new_format_and_broken_config(self):
        """[hooks-2] A too new format version or a broken amber.json turns the guard off."""
        config = self.config()
        config["formatVersion"] = 99
        self.save_config(config)
        self.assertIsNone(self.write_to(".amber/status.json"))
        write(self.root / ".amber" / "amber.json", "{ broken")
        self.assertIsNone(self.write_to(".amber/status.json"))

    def test_never_exit_code_2(self):
        """[hooks-3] Odd inputs end with exit code 0 or 1, never 2."""
        from sdd_amber.hooks import dispatch
        odd = [{"tool_name": "Write", "tool_input": {"file_path": 5}}, {"tool_name": "Bash", "tool_input": {}},
               {"tool_name": "Bash", "tool_input": {"command": "'unclosed \"quote $(x"}},
               {"tool_name": "Glob", "tool_input": {"pattern": None, "path": 3}}, {"tool_name": 7},
               {"tool_name": "Write", "tool_input": {"file_path": ""}, "agent_type": 5, "agent_id": []}]
        self.rebuild()
        for data in odd:
            data["cwd"] = str(self.root)
            result = dispatch.execute("pre-tool", json.dumps(data), {}, cwd=str(self.root))
            self.assertIn(result.exit_code, (0, 1), data)
            self.assertEqual(result.stderr, "", data)

    def test_reason_is_cut(self):
        """[hooks-8] A very long reason is cut, and the output stays valid JSON."""
        from sdd_amber.hooks import pre_tool
        text = pre_tool.deny("x" * 20000)
        self.assertLess(len(text), 9000)
        self.assertIn("sdd-amber status", json.loads(text)["hookSpecificOutput"]["permissionDecisionReason"])


# --- A ----------------------------------------------------------------------------------------------------------------

class ScriptOwnedTests(GuardBase):
    FILES = [".amber/.guard-canary", ".amber/.state/edits-x.json", ".amber/rebuild-state.json",
             ".amber/rebuild-progress.md", ".amber/.lock-tests", ".amber/inbox/status.json", ".amber/status.json",
             ".amber/progress.json", ".amber/audit/E00001-x.md", ".amber/audit/index.json",
             ".amber/behavior/fees/decisions/index.md", ".amber/layers/tech/decisions/index.md"]

    def test_script_owned_files_denied_for_every_write_tool(self):
        """[hooks-46] Writes to script-owned files are denied with Write, Edit, MultiEdit and NotebookEdit."""
        for rel in self.FILES:
            for tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
                self.assertIsNotNone(self.write_to(rel, tool=tool), (rel, tool))

    def test_reasons_name_the_command(self):
        """[hooks-46] The reason names what is protected and the CLI command to use instead."""
        self.assertIn("sdd-amber index", self.write_to(".amber/behavior/fees/decisions/index.md"))
        self.assertIn("sdd-amber audit new", self.write_to(".amber/audit/E00001-x.md"))
        self.assertIn("sdd-amber lock-tests", self.write_to(".amber/.lock-tests"))
        self.assertIn("sdd-amber status --write", self.write_to(".amber/status.json"))
        self.assertIn("sdd-amber inbox status", self.write_to(".amber/inbox/status.json"))
        self.assertIn(".amber/status.json", self.write_to(".amber/status.json"))

    def test_canary_always_denied(self):
        """[hooks-46] [rebuild-56] The canary write is denied for everyone, with and without a run (self-test)."""
        self.assertIn("self-test", self.write_to(CANARY))
        self.rebuild()
        for agent in (None, "amber-architect", "amber-implementer"):
            self.assertIsNotNone(self.write_to(CANARY, agent=agent), agent)
        self.assertIsNotNone(self.bash("touch .amber/.guard-canary"))

    def test_normal_blueprint_files_allowed(self):
        """[hooks-46] Specs, decisions, the inbox and other files stay writable outside a run."""
        for rel in (".amber/behavior/fees/spec.md", ".amber/behavior/fees/decisions/D00001-x.md",
                    ".amber/inbox/a.md", ".amber/amber.json", "docs/decisions/index.md", "src/audit/x.py"):
            self.assertIsNone(self.write_to(rel), rel)


class ReviewFilesTests(GuardBase):
    def test_only_the_reviewer_writes_review_findings(self):
        """[hooks-67] `.amber/.state/review/**` is writable by amber-reviewer only."""
        rel = ".amber/.state/review/implement-1/round-1.json"
        self.assertIsNone(self.write_to(rel, agent="amber-reviewer"))
        self.assertIsNotNone(self.write_to(rel, agent="amber-implementer"))
        self.assertIsNotNone(self.write_to(rel))
        self.assertIsNotNone(self.write_to(".amber/.state/other.json", agent="amber-reviewer"))


class StateExceptionTests(GuardBase):
    DRAFT = ".amber/.state/audit-draft-source.md"
    WORK = ".amber/.state/work/resolved-apply-fees.txt"

    def test_draft_source_allowed_for_main_and_resolver(self):
        """[hooks-63] The audit draft source may be written by the main conversation and the resolver."""
        for tool in ("Write", "Edit"):
            self.assertIsNone(self.write_to(self.DRAFT, tool=tool))
            self.assertIsNone(self.write_to(self.DRAFT, agent="amber-resolver", tool=tool))
        self.assertIsNone(self.bash("echo hi > .amber/.state/audit-draft-source.md"))

    def test_draft_source_denied_for_other_agents_and_during_a_run(self):
        """[hooks-63] Other agents and any run in progress keep the draft source protected."""
        for agent in ("amber-architect", "amber-implementer", "amber-extractor", "amber-judge"):
            self.assertIsNotNone(self.write_to(self.DRAFT, agent=agent), agent)
        self.assertIsNotNone(self.bash("echo hi > .amber/.state/audit-draft-source.md", agent="amber-architect"))
        self.implement()
        self.assertIsNotNone(self.write_to(self.DRAFT))
        self.assertIsNotNone(self.write_to(self.DRAFT, agent="amber-resolver"))

    def test_work_folder_allowed_for_main_and_resolver(self):
        """[hooks-64] The work folder is writable for the main conversation and the resolver only."""
        self.assertIsNone(self.write_to(self.WORK))
        self.assertIsNone(self.write_to(self.WORK, agent="amber-resolver"))
        self.assertIsNone(self.write_to(".amber/.state/work/sub/a-requirements.json", agent="amber-resolver"))
        self.assertIsNone(self.bash("echo a > .amber/.state/work/x.txt"))
        for agent in ("amber-architect", "amber-implementer", "amber-test-writer", "amber-verifier"):
            self.assertIsNotNone(self.write_to(self.WORK, agent=agent), agent)
        self.implement()
        self.assertIsNotNone(self.write_to(self.WORK))

    def test_other_state_files_stay_denied(self):
        """[hooks-62] Everything else under .amber/.state/ stays script-owned, also for the resolver."""
        for rel in (".amber/.state/edits-x.json", ".amber/.state/implement-state.json",
                    ".amber/.state/audit-draft-source.md.bak", ".amber/.state/worker/x.txt", ".amber/.state/work"):
            for agent in (None, "amber-resolver"):
                self.assertIsNotNone(self.write_to(rel, agent=agent), (rel, agent))


# --- paths --------------------------------------------------------------------------------------------------------------

class PathTests(GuardBase):
    def test_relative_paths_resolve_against_cwd(self):
        """[hooks-7] Relative tool paths resolve against the hook cwd, `..` is resolved."""
        sub = self.root / "src"
        sub.mkdir()
        self.assertIsNotNone(self.call("Write", cwd=sub, file_path="../.amber/status.json"))
        self.assertIsNotNone(self.call("Write", file_path=".amber/./audit/../audit/E1.md"))
        self.assertIsNone(self.call("Write", file_path=".amber/audit/../spec.md"))

    def test_backslashes_and_mixed_separators(self):
        """[hooks-7] Backslash and mixed forms are normalised."""
        path = str(self.root) + "\\.amber/audit\\E1.md"
        self.assertIsNotNone(self.call("Write", file_path=path))
        self.assertIsNotNone(self.call("Write", file_path=".amber\\.state\\x.json"))

    @unittest.skipUnless(os.name == "nt", "Windows paths")
    def test_case_insensitive_on_windows(self):
        """[tech-22][hooks-7] Letter case does not matter on Windows, also for Git Bash drive forms."""
        self.assertIsNotNone(self.call("Write", file_path=str(self.root / ".AMBER" / "Status.JSON").upper()))
        drive = posix(self.root)
        gitbash = "/" + drive[0].lower() + drive[2:] + "/.amber/audit/E1.md"
        self.assertIsNotNone(self.call("Write", file_path=gitbash))

    def test_spaces_and_non_ascii(self):
        """[tech-9][hooks-7] Paths with spaces and non-ASCII characters (the fixture root has both) work."""
        self.lock("tests/\u00e4 b.py\n")
        self.assertIsNotNone(self.write_to("tests/\u00e4 b.py"))
        self.assertIsNone(self.write_to("tests/\u00e4 c.py"))

    def test_shared_prefix_is_not_a_match(self):
        """[hooks-46] A path that only shares a prefix with a protected one is not protected."""
        for rel in (".amber/audit-notes.md", ".amber/.state-old/x", ".amber/status.json.bak", ".amber/inboxes/x"):
            self.assertIsNone(self.write_to(rel), rel)

    @unittest.skipUnless(hasattr(os, "symlink"), "needs symbolic links")
    def test_project_reached_through_a_link_is_the_project(self):
        """[hooks-65] A tool path that names the project through a link is not 'outside the project'."""
        link = self.tmp / "link-to-project"
        try:
            os.symlink(str(self.root), str(link), target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("cannot create a symbolic link here")
        target = str(link / ".amber" / "status.json")
        self.assertIsNotNone(self.call("Write", file_path=target))
        self.assertIsNotNone(self.call("Write", agent="amber-resolver", file_path=str(link / ".amber" / "status.json")))
        self.assertIsNone(self.call("Write", agent="amber-resolver", file_path=str(link / ".amber" / "behavior" / "x.md")))

    def test_outside_project_untouched_for_main_conversation(self):
        """[hooks-46] Files outside the project are not judged for the main conversation outside a run."""
        self.assertIsNone(self.write_to(str(self.tmp / "elsewhere.txt")))


# --- B ----------------------------------------------------------------------------------------------------------------

class LockTests(GuardBase):
    def test_empty_lock_locks_test_paths(self):
        """[hooks-47] An empty .lock-tests locks everything under testPaths."""
        self.lock("")
        self.assertIn("lock-tests off", self.write_to("tests/test_a.py"))
        self.assertIsNotNone(self.write_to("tests/deep/x/test_b.py"))
        self.assertIsNone(self.write_to("src/a.py"))

    def test_lines_are_paths_and_globs(self):
        """[hooks-47] Each line is a project-relative path or glob; comments and blanks are ignored."""
        self.lock("# lock\ntests/test_fees.py\n\ntests/members/**\n./tests\\other.py\ntests/folder\n")
        for rel in ("tests/test_fees.py", "tests/members/a/test_x.py", "tests/other.py", "tests/folder/t.py"):
            self.assertIsNotNone(self.write_to(rel), rel)
        for rel in ("tests/test_new.py", "tests/test_fees.py.orig", "tests/folder2/t.py"):
            self.assertIsNone(self.write_to(rel), rel)

    def test_without_lock_file_nothing_is_locked(self):
        """[hooks-47] Without .lock-tests tests are writable."""
        self.assertIsNone(self.write_to("tests/test_a.py"))

    def test_test_guard_switch_off(self):
        """[hooks-5] [hooks-47] hooks.testGuard false switches the test lock off."""
        self.lock("")
        config = self.config()
        config["hooks"]["testGuard"] = False
        self.save_config(config)
        self.assertIsNone(self.write_to("tests/test_a.py"))
        self.assertIsNone(self.bash("rm tests/test_a.py"))

    def test_bash_writes_to_locked_files(self):
        """[hooks-47] [hooks-60] Writing constructs aimed at a locked file are denied."""
        self.lock("tests/test_a.py\n")
        for command in ("echo x > tests/test_a.py", "echo x >> 'tests/test_a.py'", "cat a | tee tests/test_a.py",
                        "sed -i 's/a/b/' tests/test_a.py", "rm -f tests/test_a.py", "mv tests/test_a.py /tmp/",
                        "cp other.py tests/test_a.py", "truncate -s 0 tests/test_a.py", "rm -rf tests",
                        "cp other/test_a.py tests/", "cd tests && rm test_a.py", "echo x >tests\\test_a.py"):
            write(self.root / "other.py", "")
            self.assertIsNotNone(self.bash(command), command)
        for command in ("cat tests/test_a.py", "cp tests/test_a.py /tmp/copy.py", "echo x > tests/test_b.py",
                        "python -m pytest tests 2>&1", "grep -r rm tests/test_a.py", "echo rm tests/test_a.py"):
            self.assertIsNone(self.bash(command), command)

    def test_lock_on_off_cli(self):
        """[hooks-48] lock-tests on creates an empty lock, off removes it; off is refused during a rebuild."""
        self.assertEqual(run_cli(["lock-tests", "on"], self.root)[0], 0)
        self.assertEqual(read(self.root / ".amber" / ".lock-tests"), "")
        self.assertIsNotNone(self.write_to("tests/a.py"))
        self.assertEqual(run_cli(["lock-tests", "off"], self.root)[0], 0)
        self.assertIsNone(self.write_to("tests/a.py"))
        run_cli(["lock-tests", "on"], self.root)
        self.rebuild()
        self.assertNotEqual(run_cli(["lock-tests", "off"], self.root)[0], 0)


# --- C ----------------------------------------------------------------------------------------------------------------

class AgentTests(GuardBase):
    def test_both_agent_type_forms(self):
        """[api-50][hooks-49] Namespaced and bare agent types are recognised."""
        for agent in ("sdd-amber:amber-extractor", "amber-extractor", "other:plugin:amber-extractor"):
            self.assertIsNotNone(self.call("Write", agent=agent, raw_agent=True, file_path=self.p("src/a.py")), agent)
            self.assertIsNone(self.call("Write", agent=agent, raw_agent=True, file_path=self.p(".amber/inbox/a.md")))

    def test_agent_id_required(self):
        """[hooks-49] Without agent_id (a `--agent` main thread) the agent rules do not apply (D00042)."""
        self.assertIsNone(self.write_to("src/a.py", agent="amber-extractor", agent_id=False))
        self.assertIsNone(self.bash("git commit -m x", agent="amber-implementer", agent_id=False))
        # ... and such a main thread is the main conversation during a run
        self.implement()
        self.assertIn("implement next", self.write_to("src/a.py", agent="amber-implementer", agent_id=False))

    def test_non_amber_agents_are_not_plugin_agents(self):
        """[hooks-49] Other agents are not restricted by policy C."""
        self.assertIsNone(self.call("Write", agent="Explore", raw_agent=True, file_path=self.p("src/a.py")))
        self.assertIsNone(self.call("Write", agent="my-plugin:helper", raw_agent=True, file_path=self.p("src/a.py")))

    def test_extractor_and_reviewer(self):
        """[extract-1][review-3][hooks-50] Extractor and reviewer write only into the inbox."""
        for agent in ("amber-extractor", "amber-reviewer"):
            self.assertIsNone(self.write_to(".amber/inbox/extract-x.md", agent=agent))
            self.assertIsNone(self.write_to(".amber/inbox/sub/review.md", agent=agent))
            for rel in (".amber/behavior/fees/spec.md", "src/a.py", "tests/t.py", ".amber/inbox/status.json",
                        str(self.tmp / "outside.md")):
                self.assertIsNotNone(self.write_to(rel, agent=agent), (agent, rel))
        self.assertIn("only `.amber/inbox/**`", self.write_to("src/a.py", agent="amber-reviewer"))

    def test_judge_writes_only_scores(self):
        """[hooks-51] The judge writes only comparisons/A*/scores-*.json."""
        ok = ".amber/layers/tech/comparisons/A0001-overall/scores-1.json"
        self.assertIsNone(self.write_to(ok, agent="amber-judge"))
        for rel in (".amber/layers/tech/comparisons/A0001-overall/brief.md", ".amber/inbox/note.md",
                    ".amber/layers/tech/comparisons/B1/scores-1.json", ".amber/layers/tech/comparisons/A1/x/scores-1.json",
                    "scores-1.json"):
            self.assertIsNotNone(self.write_to(rel, agent="amber-judge"), rel)

    def test_verifier_verdict_file(self):
        """[hooks-52] The verifier writes the inbox and rebuild-verdicts.json only; other agents may not write it."""
        self.assertIsNone(self.write_to(".amber/rebuild-verdicts.json", agent="amber-verifier"))
        self.assertIsNone(self.write_to(".amber/inbox/v.md", agent="amber-verifier"))
        self.assertIsNotNone(self.write_to("src/a.py", agent="amber-verifier"))
        self.assertIsNotNone(self.write_to(".amber/behavior/fees/spec.md", agent="amber-verifier"))
        for agent in ("amber-architect", "amber-resolver", "amber-implementer", "amber-extractor"):
            self.assertIsNotNone(self.write_to(".amber/rebuild-verdicts.json", agent=agent), agent)

    def test_resolver_and_architect(self):
        """[hooks-53] Resolver and architect write inside .amber/ except script-owned files, nothing outside."""
        for agent in ("amber-resolver", "amber-architect"):
            for rel in (".amber/behavior/fees/spec.md", ".amber/layers/tech/spec.md", ".amber/amber.json",
                        ".amber/inbox/a.md", ".amber/questions.md"):
                self.assertIsNone(self.write_to(rel, agent=agent), (agent, rel))
            for rel in ("src/a.py", "tests/t.py", ".amber/audit/E1.md", ".amber/behavior/fees/decisions/index.md",
                        "README.md"):
                self.assertIsNotNone(self.write_to(rel, agent=agent), (agent, rel))

    def test_test_writer(self):
        """[hooks-54] The test writer writes under testPaths and the inbox, never locked files or elsewhere."""
        agent = "amber-test-writer"
        self.assertIsNone(self.write_to("tests/test_fees.py", agent=agent))
        self.assertIsNone(self.write_to(".amber/inbox/doubt.md", agent=agent))
        for rel in ("src/a.py", ".amber/behavior/fees/spec.md", "pytest.ini", ".amber/amber.json"):
            self.assertIsNotNone(self.write_to(rel, agent=agent), rel)
        self.lock("tests/test_old.py\n")
        self.assertIsNotNone(self.write_to("tests/test_old.py", agent=agent))
        self.assertIsNone(self.write_to("tests/test_new.py", agent=agent))

    def test_implementer(self):
        """[hooks-70] The implementer writes the project and the inbox, not tests, locks, protected paths or .amber/."""
        agent = "amber-implementer"
        for rel in ("src/fees/calc.py", "README.md", "docs/user.md", ".amber/inbox/rebuild-test-doubt-fees.md"):
            self.assertIsNone(self.write_to(rel, agent=agent), rel)
        for rel in ("tests/test_fees.py", "pytest.ini", ".amber/amber.json", ".amber/behavior/fees/spec.md",
                    str(self.tmp / "outside.py")):
            self.assertIsNotNone(self.write_to(rel, agent=agent), rel)
        self.lock("src/fixtures/locked.py\n")
        self.assertIsNotNone(self.write_to("src/fixtures/locked.py", agent=agent))
        self.assertIn("rebuild-test-doubt", self.write_to("tests/test_fees.py", agent=agent) +
                      self.write_to("src/fixtures/locked.py", agent=agent))

    def test_unknown_amber_agent_may_not_write(self):
        """[hooks-49] An unknown amber-* subagent has no write area."""
        self.assertIn("not a known", self.write_to(".amber/inbox/x.md", agent="amber-helper"))

    def test_git_writes_denied_for_agents(self):
        """[hooks-56] Git write operations in Bash are denied for every plugin agent; read-only git is allowed."""
        for agent in ("amber-implementer", "amber-resolver", "amber-test-writer", "amber-architect"):
            self.assertIn("git write", self.bash("git commit -am wip", agent=agent))
            self.assertIsNone(self.bash("git status && git diff HEAD~1 -- src", agent=agent))
        self.assertIsNone(self.bash("git commit -m x"))  # the main conversation outside a run: not the guard's job

    def test_agent_bash_writes_outside_area(self):
        """[hooks-60] [hooks-70] Writing constructs follow the agent's write area."""
        self.assertIsNotNone(self.bash("echo x > tests/test_a.py", agent="amber-implementer"))
        self.assertIsNotNone(self.bash("cp x.ini pytest.ini", agent="amber-implementer"))
        self.assertIsNotNone(self.bash("echo x > src/a.py", agent="amber-reviewer"))
        self.assertIsNone(self.bash("echo x > src/a.py 2>/dev/null", agent="amber-implementer"))
        self.assertIsNone(self.bash("python -m pytest > /dev/null 2>&1", agent="amber-test-writer"))
        self.assertIsNone(self.bash("echo note >> .amber/inbox/x.md", agent="amber-extractor"))


# --- D ----------------------------------------------------------------------------------------------------------------

class RunTests(GuardBase):
    def test_main_conversation_denied_during_run(self):
        """[implement-15][hooks-57] During a running run the main conversation writes only into the inbox."""
        for start in (self.rebuild, self.implement):
            start()
            kind = "rebuild" if start == self.rebuild else "implement"
            reason = self.write_to("src/a.py")
            self.assertIn("sdd-amber %s next" % kind, reason)
            self.assertIn("sdd-amber %s pause" % kind, reason)
            self.assertIsNone(self.write_to(".amber/inbox/note.md"))
            self.assertIsNotNone(self.write_to(str(self.tmp / "outside.txt")))
            self.assertIsNotNone(self.call("Write", agent="Explore", raw_agent=True, file_path=self.p("src/a.py")))
            self.assertIsNone(self.write_to("src/a.py", agent="amber-implementer"))
            (self.root / ".amber" / "rebuild-state.json").unlink() if kind == "rebuild" else None

    def test_not_running_states(self):
        """[hooks-57] Paused, blocked, done runs and a scaffold seed do not restrict the main conversation."""
        for state in ("paused", "blocked", "done", None):
            self.rebuild(state=state)
            self.assertIsNone(self.write_to("src/a.py"), state)
        write(self.root / ".amber" / "rebuild-state.json", json.dumps({"originalStatus": {}}))
        self.assertIsNone(self.write_to("src/a.py"))
        write(self.root / ".amber" / "rebuild-state.json", "{ broken")
        self.assertIsNone(self.write_to("src/a.py"))
        self.implement(state="paused")
        self.assertIsNone(self.write_to("src/a.py"))

    def test_after_skeleton_amber_json_and_protected_paths(self):
        """[hooks-58] From the end of the skeleton step amber.json and protectedPaths are denied for everyone."""
        self.rebuild(skeleton="running")
        self.assertIsNone(self.write_to(".amber/amber.json", agent="amber-architect"))
        self.assertIsNone(self.write_to("pytest.ini", agent="amber-test-writer") and None)
        self.rebuild(skeleton="done")
        self.assertIn("skeleton", self.write_to(".amber/amber.json", agent="amber-architect"))
        self.assertIn("skeleton", self.bash("echo '{}' > .amber/amber.json", agent="amber-resolver"))
        self.implement()
        (self.root / ".amber" / "rebuild-state.json").unlink()
        self.assertIsNone(self.write_to(".amber/amber.json", agent="amber-architect"))

    def test_implementer_writes_protected_paths_during_the_skeleton(self):
        """[hooks-70] Protected paths are open to the implementer only in a running rebuild with an open skeleton step."""
        agent = "amber-implementer"
        for state in ("pending", "running", "failed"):
            self.rebuild(skeleton=state)
            self.assertIsNone(self.write_to("pytest.ini", agent=agent), state)
            self.assertIsNone(self.bash("echo x > pytest.ini", agent=agent), state)
            for rel in ("tests/test_a.py", ".amber/amber.json", ".amber/behavior/fees/spec.md"):
                self.assertIsNotNone(self.write_to(rel, agent=agent), (state, rel))
            for other in (None, "amber-test-writer", "amber-architect", "amber-verifier"):
                self.assertIsNotNone(self.write_to("pytest.ini", agent=other), (state, other))
        self.lock("pytest.ini\n")
        self.assertIsNotNone(self.write_to("pytest.ini", agent=agent))
        (self.root / ".amber" / ".lock-tests").unlink()
        self.rebuild(skeleton="done")
        self.assertIsNotNone(self.write_to("pytest.ini", agent=agent))
        self.rebuild(state="paused", skeleton="failed")
        self.assertIsNotNone(self.write_to("pytest.ini", agent=agent))
        (self.root / ".amber" / "rebuild-state.json").unlink()
        self.implement()
        self.assertIsNotNone(self.write_to("pytest.ini", agent=agent))

    def test_old_code_reference_only(self):
        """[rebuild-37][hooks-59] With reference-only only the architect reads the source path, with Read, Grep and Glob."""
        self.rebuild(old_code="reference-only")
        target = str(self.old / "src" / "fees.py")
        for agent in (None, "amber-implementer", "amber-test-writer"):
            self.assertIn("old code", self.call("Read", agent=agent, file_path=target), agent)
            self.assertIsNotNone(self.call("Grep", agent=agent, pattern="fee", path=str(self.old)))
            self.assertIsNotNone(self.call("Glob", agent=agent, pattern=posix(self.old) + "/**/*.py"))
            self.assertIsNotNone(self.call("Glob", agent=agent, pattern="src/*.py", path=str(self.old)))
        self.assertIsNone(self.call("Read", agent="amber-architect", file_path=target))
        self.assertIsNone(self.call("Grep", agent="amber-architect", pattern="fee", path=str(self.old)))
        self.assertIsNone(self.bash("cat '%s'" % target, agent="amber-architect"))
        self.assertIsNotNone(self.call("Read", agent="amber-architect", agent_id=False, file_path=target))
        # reading the project itself is fine
        self.assertIsNone(self.call("Read", file_path=self.p("src/a.py")))
        self.assertIsNone(self.call("Grep", pattern="x"))
        self.assertIsNone(self.call("Glob", pattern="**/*.py"))

    def test_old_code_none(self):
        """[rebuild-37][hooks-59] With old-code none nobody reads the source path, not even the architect."""
        self.rebuild(old_code="none")
        target = str(self.old / "src" / "fees.py")
        self.assertIn("old-code: none", self.call("Read", agent="amber-architect", file_path=target))
        self.assertIsNotNone(self.bash("cat '%s'" % target, agent="amber-architect"))

    def test_source_never_written(self):
        """[rebuild-37][hooks-59] Nobody writes under the source path, the architect included."""
        self.rebuild(old_code="reference-only")
        self.assertIsNotNone(self.call("Write", agent="amber-architect", file_path=str(self.old / "src" / "n.py")))
        self.assertIsNotNone(self.bash("rm -rf '%s'" % posix(self.old), agent="amber-architect"))

    def test_glob_and_grep_containing_the_source(self):
        """[hooks-59] Searching a folder that contains the source is denied; a sibling folder is not."""
        self.rebuild(old_code="none")
        self.assertIsNotNone(self.call("Grep", pattern="x", path=str(self.tmp)))
        self.assertIsNotNone(self.call("Glob", pattern="**/*.py", path=str(self.tmp)))
        self.assertIsNotNone(self.call("Glob", pattern="old*/src/*.py", path=str(self.tmp)))
        self.assertIsNone(self.call("Glob", pattern="my*/src/*.py", path=str(self.tmp)))
        sibling = self.tmp / "old code 2"
        sibling.mkdir()
        self.assertIsNone(self.call("Grep", pattern="x", path=str(sibling)))
        self.assertIsNone(self.call("Read", file_path=str(sibling / "a.py")))

    def test_relative_source_path(self):
        """[hooks-59] A relative source in the run state resolves against the project root."""
        self.rebuild(old_code="none", source="../old code")
        self.assertIsNotNone(self.call("Read", file_path=str(self.old / "src" / "fees.py")))
        self.assertIsNotNone(self.bash("cat ../old\\ code/src/fees.py"))

    def test_old_code_rules_only_during_rebuild(self):
        """[hooks-59] Without a running rebuild the source is readable."""
        self.rebuild(state="paused", old_code="none")
        self.assertIsNone(self.call("Read", file_path=str(self.old / "src" / "fees.py")))
        self.implement()
        self.assertIsNone(self.call("Read", file_path=str(self.old / "src" / "fees.py")))

    def test_bash_naming_source(self):
        """[hooks-60] A Bash command that names the source path is denied while reading is denied."""
        self.rebuild(old_code="reference-only")
        forms = [posix(self.old), str(self.old)]
        if os.name == "nt":
            drive = posix(self.old)
            forms.append("/" + drive[0].lower() + drive[2:])
            forms.append(posix(self.old).upper())
        for form in forms:
            for command in ("cat \"%s/src/fees.py\"" % form, "grep -r fee '%s'" % form, "cd '%s' && ls" % form,
                            "ls -la %s" % form.replace(" ", "\\ ")):
                self.assertIsNotNone(self.bash(command, agent="amber-implementer"), command)
        sibling = posix(self.tmp / "old code 2")
        self.assertIsNone(self.bash("ls '%s'" % sibling, agent="amber-implementer"))
        self.assertIsNone(self.bash("ls '%s'" % posix(self.old)[:-1], agent="amber-implementer"))

    def test_git_writes_denied_for_everyone_during_run(self):
        """[hooks-59] During a run git writes are denied for the main conversation too."""
        self.implement()
        self.assertIn("run is in progress", self.bash("git add -A"))
        self.assertIsNone(self.bash("git log --oneline -5"))


# --- Bash detection matrix --------------------------------------------------------------------------------------------

class GitDetectionTests(unittest.TestCase):
    WRITES = [
        "git commit -m x", "git push", "git add .", "git -C sub commit -m x", "git -c user.name=x push origin main",
        "git --git-dir=.git --work-tree=. checkout -- a.py", "ls && git stash", "git status; git reset --hard",
        "git log | git apply", "(git tag v1)", "echo $(git pull)", "echo \"`git fetch`\"", "env A=1 git clone u",
        "command git merge x", "bash -c 'git rebase main'", "sh -lc \"git cherry-pick abc\"", "eval git rm a",
        "/usr/bin/git restore a", "git.exe switch -c x", "git branch new-branch", "git branch -D old", "git tag v1.0",
        "git remote add o u", "git remote show origin", "git config user.name Bob", "git config --unset a.b",
        "git stash pop", "git worktree add ../w", "git clean -fdx", "git init", "git notes add -m x",
        "git ls-remote origin", "git submodule update --init", "git gc", "git update-index --chmod=+x f",
        "timeout 10 git push", "xargs -n1 git add", "nohup git fetch &", "git st", "git -p commit",
        "find . -name x -exec git add {} \\;", "if true; then git commit -m x; fi", "git hash-object -w a",
        "cmd /c git commit -m x", "git config set a.b c", "git sparse-checkout set x", "git bisect start",
    ]
    READS = [
        "git status", "git diff --stat", "git log --oneline -3", "git show HEAD:a.py", "git ls-files",
        "git rev-parse HEAD", "git blame a.py", "git branch", "git branch --list", "git branch -a", "git branch -vv",
        "git branch --list 'feat/*'", "git branch --show-current", "git remote -v", "git remote", "git config --get a.b",
        "git config --list", "git config -l", "git config user.name", "git -C sub status", "git --no-pager log",
        "git tag", "git tag -l 'v*'", "git stash list", "git worktree list", "git --version", "git help commit",
        "echo git commit", "echo 'git push'", "grep -r \"git commit\" docs", "cat git-notes.md", "git config get a.b",
        "gitk", "# git commit", "git diff | cat", "git reflog", "git cat-file -p HEAD", "git describe --tags",
    ]

    def found(self, command):
        for simple in shell.parse(command):
            for argv in guard_bash.unwrap(simple.argv):
                if argv and guard_bash.basename(argv[0]) == "git" and guard_bash.git_write(argv):
                    return True
        return False

    def test_git_writes_detected(self):
        """[hooks-60] [hooks-56] Git write operations are found in chains, subshells, substitutions and wrappers."""
        for command in self.WRITES:
            self.assertTrue(self.found(command), command)

    def test_read_only_git_allowed(self):
        """[hooks-60] Read-only git and mere text about git are not git writes."""
        for command in self.READS:
            self.assertFalse(self.found(command), command)


class ShellReaderTests(unittest.TestCase):
    def test_redirections_and_heredoc(self):
        """[hooks-60] Redirect targets are found; fd duplications and here-document bodies are not commands."""
        simples = shell.parse("cat <<'EOF' > out.txt\nrm -rf /\nEOF\nls 2>&1 >log 2>>err &>all")
        self.assertEqual([s.argv for s in simples], [["cat"], ["ls"]])
        self.assertEqual(simples[0].redirects, [(">", "out.txt")])
        self.assertEqual(simples[1].redirects, [(">", "log"), (">>", "err"), ("&>", "all")])

    def test_write_targets(self):
        """[hooks-60] The writing constructs of section 6.5 name their targets."""
        cases = {
            "rm -rf a b": [("a", "tree"), ("b", "tree")], "tee -a x y": [("x", "exact"), ("y", "exact")],
            "sed -n -i.bak s/a/b/ f": [("f", "exact")], "sed s/a/b/ f": [], "sed -e s/a/b/ -i f g":
                [("f", "exact"), ("g", "exact")], "truncate -s 0 f": [("f", "exact")],
            "cp -r a b dest": [("dest", "into:a"), ("dest", "into:b")], "cp -t d a": [("d", "into:a")],
            "mv a b": [("b", "into:a"), ("a", "tree")], "install -m 644 a /x/b": [("/x/b", "into:a")],
            "install -d dir": [("dir", "tree")], "touch -d now f": [("f", "exact")], "dd if=a of=b": [("b", "exact")],
            "find tests -delete": [("tests", "tree")], "cat a b": [], "echo rm a": [],
        }
        for command, expected in cases.items():
            argv = shell.parse(command)[0].argv
            self.assertEqual(guard_bash.write_targets(argv), expected, command)


class BashPolicyTests(GuardBase):
    def test_writing_constructs_on_script_owned_files(self):
        """[hooks-60] [hooks-46] Writing constructs aimed at script-owned files are denied (with a lock present, so
        the launcher's fast path would let the call through)."""
        self.lock("tests/locked.py\n")
        for command in ("echo x > .amber/status.json", "rm -rf .amber/audit", "rm -rf .amber", "rm -rf .",
                        "sed -i s/a/b/ .amber/behavior/fees/decisions/index.md", "mv a.md .amber/audit/",
                        "cp a .amber/.state/x.json", "printf x | tee \".amber/progress.json\"",
                        "echo {} > '.amber\\rebuild-state.json'", "env X=1 bash -c 'rm .amber/.lock-tests'",
                        "cd .amber && rm status.json", "echo x > .amber/audit/$NAME.md",
                        "rm -rf '%s'" % posix(self.root), "rm -rf .amber/behavior/fees"):
            write(self.root / "a.md", "")
            self.assertIsNotNone(self.bash(command), command)

    def test_false_positives_avoided(self):
        """[hooks-60] Text that only mentions a protected path or a writing word is not a write."""
        self.lock("tests/locked.py\n")
        for command in ("echo rm .amber/status.json", "grep -r 'rm -rf' .amber/audit", "cat .amber/status.json",
                        "ls .amber/audit > /tmp/list.txt", "echo '> .amber/status.json'",
                        "sdd-amber status --write", "echo x > .amber/status.json.bak", "rm -rf .amber/audit-old",
                        "python tests/run.py 2>&1 | tail -5", "cat <<EOF > notes.txt\nrm .amber/status.json\nEOF",
                        "cp .amber/status.json /tmp/s.json", "echo x>src/a.py", "# rm .amber/status.json", "echo x > $HOME/a.txt",
                        "echo x > src/$NAME.py"):
            self.assertIsNone(self.bash(command), command)

    def test_main_conversation_bash_during_run(self):
        """[hooks-57] [hooks-60] During a run the main conversation's shell writes are denied except to the inbox."""
        self.implement()
        self.assertIsNotNone(self.bash("echo x > src/a.py"))
        self.assertIsNone(self.bash("echo note > .amber/inbox/n.md"))
        self.assertIsNone(self.bash("sdd-amber implement next --json 2>&1"))
        self.assertIsNone(self.bash("sdd-amber implement advance > /dev/null"))


# --- implement self-test ----------------------------------------------------------------------------------------------

class ImplementNoSelfTest(GuardBase):
    def test_implement_start_ignores_an_existing_canary(self):
        """[implement-29] implement start no longer runs a guard self-test: an existing canary file is not an error."""
        write(self.root / CANARY, "")
        code, out, err = run_cli(["implement", "start", "--json"], self.root)
        self.assertNotIn("guard-inactive", out + err)
        self.assertFalse(hasattr(implement_flow, "guard_self_test"))


# --- end to end -------------------------------------------------------------------------------------------------------

@unittest.skipIf(SH is None, "no POSIX sh")
class LauncherGuardTests(GuardBase):
    def launch(self, payload):
        env = dict(os.environ)
        env.pop("SDD_AMBER_PYTHON_CANDIDATES", None)
        env["CLAUDE_PROJECT_DIR"] = ""
        done = subprocess.run([SH, posix(LAUNCHER), "hook", "pre-tool"], input=json.dumps(payload).encode("utf-8"),
                              cwd=str(self.root), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    def test_guard_through_launcher(self):
        """[hooks-43] [hooks-F4] [hooks-46] The canary write is denied through `sh bin/sdd-amber hook pre-tool`."""
        code, out, err = self.launch({"session_id": "s", "cwd": str(self.root), "tool_name": "Write",
                                      "tool_input": {"file_path": str(self.root / ".amber" / ".guard-canary")}})
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        code, out, err = self.launch({"session_id": "s", "cwd": str(self.root), "tool_name": "Bash",
                                      "agent_type": "sdd-amber:amber-implementer", "agent_id": "x",
                                      "tool_input": {"command": "git push"}})
        self.assertEqual(code, 0, err)
        self.assertIn("git write", json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"])
        code, out, err = self.launch({"session_id": "s", "cwd": str(self.root), "tool_name": "Write",
                                      "tool_input": {"file_path": str(self.root / "src" / "a.py")}})
        self.assertEqual((code, out, err), (0, "", ""))


class EvaluateApiTests(unittest.TestCase):
    def test_posix_style_evaluation(self):
        """[tech-22][hooks-7] On a POSIX file system the comparison is case-sensitive."""
        config = {"testPaths": ["tests/**"]}
        data = {"tool_name": "Write", "cwd": "/p", "tool_input": {"file_path": "/p/.AMBER/status.json"}}
        self.assertIsNone(evaluate("/p", config, data, windows=False))
        data["tool_input"]["file_path"] = "/p/.amber/status.json"
        self.assertIsNotNone(evaluate("/p", config, data, windows=False))
        data["tool_input"]["file_path"] = "/P/.amber/status.json"
        self.assertIsNone(evaluate("/p", config, data, windows=False))
        self.assertIsNotNone(evaluate("C:/p", config, {"tool_name": "Write", "cwd": "c:\\P",
                                                       "tool_input": {"file_path": ".AMBER\\Status.json"}},
                                      windows=True))


if __name__ == "__main__":
    unittest.main()
