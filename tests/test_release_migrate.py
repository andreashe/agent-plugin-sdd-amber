"""``changelog`` (collection and ``--apply``) and ``migrate`` (framework, backup, managed block, version-0 fixture)."""
import json
import unittest
from unittest import mock

from helpers import DASH, ROOT, ProjectTestCase, read, rule, run_cli, write

from sdd_amber import SUPPORTED_FORMAT_VERSION
from sdd_amber.blueprint import rulebook
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator
from sdd_amber.migrate import run as migrate_run, steps


class ChangelogBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.write_specs()
        self.set_version("1.2.0")

    def write_specs(self, api_removed=True):
        self.set_spec("fees", rules=[
            rule("fees-1", "A child pays 30 EUR per year.", status="implemented", since="1.0.0"),
            rule("fees-2", "Members joining from July pay half.", status="implemented", since="unreleased"),
            rule("fees-3", "Families get 20% off.", status="planned"),
            rule("fees-4", "Fees are billed monthly.", status="removed", since="1.0.0", decision="D00001"),
            rule("fees-5", "A rule built and dropped before any release.", status="removed", since="unreleased",
                 decision="D00001"),
            rule("fees-6", "Reminders are sent.", status="implemented", since="unreleased")])
        self.write_decision("fees", "D00001", title="Billing becomes yearly", version="unreleased", rules="fees-4, fees-5")
        self.write_decision("fees", "D00002", title="Old choice", version="1.0.0")
        self.set_spec("api", rules=[
            rule("api-1", "GET /members lists members.", status="implemented", since="1.0.0"),
            rule("api-2", "GET /fees lists fees.", status="removed" if api_removed else "implemented", since="1.0.0",
                 decision="D00003" if api_removed else DASH)])
        if api_removed:
            self.write_decision("api", "D00003", title="Drop the fees list", version="unreleased", rules="api-2")
        self.reindex()

    def set_version(self, version):
        data = self.config()
        data["projectVersion"] = version
        self.save_config(data)
        self.reindex()

    def changelog(self, *args, expect=0):
        code, out, err = run_cli(["changelog", "--json"] + list(args), self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out)


class CollectTests(ChangelogBase):
    def test_collects_added_removed_and_decisions(self):
        """[release-1][release-2][release-3][release-4] Unreleased rules, removed rules and decisions; planned rules are left out."""
        doc = self.changelog()
        self.assertEqual(validator.validate_named(doc, "changelog"), [])
        self.assertEqual(sorted(r["id"] for r in doc["added"]), ["fees-2", "fees-6"])
        self.assertEqual(sorted(r["id"] for r in doc["removed"]), ["api-2", "fees-4"])
        self.assertEqual(doc["removedBeforeRelease"], ["fees-5"])
        self.assertEqual([d["id"] for d in doc["decisions"]], ["D00001", "D00003"])
        self.assertEqual(doc["plannedRules"], 1)
        self.assertNotIn("fees-3", [r["id"] for r in doc["added"] + doc["removed"]])
        self.assertEqual(doc["removed"][0]["removedBy"] in (["D00001"], ["D00003"]), True)

    def test_major_for_removed_api_rules(self):
        """[release-6] A released api rule that was removed proposes a major bump."""
        doc = self.changelog()
        self.assertEqual((doc["proposed"]["bump"], doc["proposed"]["version"]), ("major", "2.0.0"))
        self.assertEqual([b["rule"] for b in doc["breaking"]], ["api-2"])

    def test_minor_for_new_rules(self):
        """[release-7] New implemented rules propose a minor bump."""
        self.write_specs(api_removed=False)
        doc = self.changelog()
        self.assertEqual((doc["proposed"]["bump"], doc["proposed"]["version"]), ("minor", "1.3.0"))
        self.assertEqual(doc["breaking"], [])

    def test_patch_when_nothing_is_unreleased(self):
        """[release-8] Nothing unreleased proposes a patch release."""
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year.", status="implemented", since="1.0.0")])
        self.set_spec("api", rules=[rule("api-1", "GET /members lists members.", status="implemented", since="1.0.0")])
        self.write_decision("fees", "D00001", version="1.0.0")
        for name in ("D00003",):
            for path in (self.root / ".amber" / "behavior" / "api" / "decisions").glob(name + "-*.md"):
                path.unlink()
        self.reindex()
        doc = self.changelog()
        self.assertEqual((doc["proposed"]["bump"], doc["proposed"]["version"]), ("patch", "1.2.1"))
        self.assertEqual((doc["added"], doc["removed"], doc["decisions"]), ([], [], []))

    def test_before_one_zero_breaking_raises_the_minor_version(self):
        """[release-9] Below 1.0.0 breaking changes raise the minor version."""
        self.set_version("0.4.1")
        doc = self.changelog()
        self.assertEqual((doc["proposed"]["bump"], doc["proposed"]["version"]), ("minor", "0.5.0"))
        self.assertTrue(any("below 1.0.0" in reason for reason in doc["proposed"]["reasons"]))

    def test_first_release_is_zero_one_zero(self):
        """[release-9] The first release is proposed as 0.1.0."""
        self.set_version("0.0.0")
        doc = self.changelog()
        self.assertEqual((doc["firstRelease"], doc["proposed"]["version"]), (True, "0.1.0"))

    def test_validation_errors_stop_the_release(self):
        """[release-5] A blueprint with validation errors stops the release, also for --apply."""
        self.set_spec("fees", rules=[rule("fees-1", "A.", status="implemented", since="1.0.0"),
                                     rule("fees-1", "B.", status="implemented", since="1.0.0")])
        doc = self.changelog(expect=1)
        self.assertTrue(doc["blocked"])
        self.assertGreater(doc["validationErrors"], 0)
        code, out, err = run_cli(["changelog", "--apply", "1.3.0", "--json"], self.root)
        self.assertEqual((code, json.loads(out)["error"]["code"]), (1, "validation-errors"))

    def test_rules_are_grouped_by_feature(self):
        """[release-12] Rules that belong to a feature event are grouped under the feature's title."""
        text = ("# E00001 \u2013 Half fee for late joiners\n\n- Kind: feature\n- Date: 2026-12-21\n- Source: prompt\n"
                "- Areas: fees\n- Rules: fees-2\n- Decisions: %s\n- Comparison: %s\n- Relates to: %s\n\n## Summary\nx\n\n"
                "## Business reason\nx\n\n## Requirements\n| ID | Requirement | Reason | From source | Rules |\n"
                "|---|---|---|---|---|\n\n## Readiness\nx\n\n## Derived rules\n| Rule | Text when recorded |\n|---|---|\n\n"
                "## Assumptions\nNone.\n" % (DASH, DASH, DASH))
        write(self.root / ".amber" / "audit" / "E00001-feature-half-fee.md", text)
        code, out, err = run_cli(["changelog", "--json"], self.root)
        data = json.loads(out)
        self.assertEqual([(f["event"], f["title"], f["added"]) for f in data["features"]],
                         [("E00001", "Half fee for late joiners", ["fees-2"])])
        self.assertIn("fees-6", data["ungrouped"])


class ApplyTests(ChangelogBase):
    def test_apply_stamps_everything(self):
        """[release-13] Applying a version replaces unreleased in rules and decisions, updates the indexes and projectVersion."""
        code, out, err = run_cli(["changelog", "--apply", "2.0.0", "--json"], self.root)
        self.assertEqual(code, 0, err or out)
        self.assertEqual(validator.validate_named(json.loads(out), "command-result"), [])
        fees = read(self.root / ".amber" / "behavior" / "fees" / "spec.md")
        self.assertIn("| fees-2 | Members joining from July pay half. | implemented | 2.0.0 |", fees)
        self.assertIn("| fees-3 | Families get 20% off. | planned | \u2014 |", fees)
        self.assertIn("| fees-1 | A child pays 30 EUR per year. | implemented | 1.0.0 |", fees)
        self.assertNotIn("unreleased", fees)
        decision = next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00001-*.md"))
        self.assertIn("- Version: 2.0.0\n", read(decision))
        old = next((self.root / ".amber" / "behavior" / "fees" / "decisions").glob("D00002-*.md"))
        self.assertIn("- Version: 1.0.0\n", read(old))
        self.assertIn("| D00001 | Billing becomes yearly | accepted | 2.0.0 |",
                      read(self.root / ".amber" / "behavior" / "fees" / "decisions" / "index.md"))
        self.assertEqual(self.config()["projectVersion"], "2.0.0")
        self.assertEqual(self.validate_codes()[1], [])
        self.assertEqual(self.changelog()["added"], [])

    def test_apply_refuses_bad_versions(self):
        """[release-13] The version must look like 1.2.3 and be greater than the current one."""
        for version, code in (("2.0", "invalid-version"), ("1.2.0", "version-not-greater"), ("1.1.9", "version-not-greater")):
            result, out, err = run_cli(["changelog", "--apply", version, "--json"], self.root)
            self.assertEqual((result, json.loads(out)["error"]["code"]), (1, code), version)
        self.assertEqual(self.config()["projectVersion"], "1.2.0")

    def test_changelog_file_is_never_touched(self):
        """[release-F2][release-14] The command never writes CHANGELOG.md or any project file outside .amber/."""
        write(self.root / "CHANGELOG.md", "# Changelog\n")
        write(self.root / "package.json", '{"version": "1.2.0"}\n')
        run_cli(["changelog", "--apply", "2.0.0"], self.root)
        self.assertEqual(read(self.root / "CHANGELOG.md"), "# Changelog\n")
        self.assertEqual(read(self.root / "package.json"), '{"version": "1.2.0"}\n')


class MigrateBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.addCleanup(steps.unregister_step, 1)
        self.addCleanup(steps.unregister_step, 2)

    def set_format(self, version):
        data = self.config()
        data["formatVersion"] = version
        self.save_config(data)

    def migrate(self, *args, expect=0):
        code, out, err = run_cli(["migrate", "--json"] + list(args), self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out)

    def tree(self):
        found = {}
        for path in (self.root / ".amber").rglob("*"):
            if path.is_file() and ".state" not in path.parts:
                found[path.relative_to(self.root).as_posix()] = path.read_bytes()
        return found


class VersionZeroTests(MigrateBase):
    def register_test_step(self):
        def to_one(ctx):
            text = ctx.read(".amber/behavior/overview.md")
            ctx.write(".amber/behavior/overview.md", text.replace("# ", "# Migrated: ", 1), "mark the overview title")
            ctx.note("The file inbox/old-notes.md has no header; kept as it is.")
        steps.register_step(1, to_one)

    def test_framework_migrates_a_version_zero_fixture(self):
        """[migrate-8][migrate-3] A synthetic version-0 blueprint is migrated by a registered step, in order, with a report."""
        self.set_format(0)
        self.register_test_step()
        doc = self.migrate()
        self.assertEqual(validator.validate_named(doc, "migrate"), [])
        self.assertEqual((doc["from"], doc["to"], doc["result"]), (0, SUPPORTED_FORMAT_VERSION, "migrated"))
        self.assertEqual([(s["version"], s["status"]) for s in doc["steps"]], [(1, "applied")])
        self.assertEqual(self.config()["formatVersion"], SUPPORTED_FORMAT_VERSION)
        self.assertIn("# Migrated: ", read(self.root / ".amber" / "behavior" / "overview.md"))
        self.assertEqual(self.migrate()["result"], "current")

    def test_backup_excludes_state_and_archive(self):
        """[migrate-1] Before changing anything .amber/ is copied (without .state/ and inbox/archive/) to .amber/.state/backup-<timestamp>/."""
        self.set_format(0)
        self.register_test_step()
        write(self.root / ".amber" / "inbox" / "archive" / "2026-01-01" / "old.md", "archived\n")
        write(self.root / ".amber" / ".state" / "secret.txt", "state\n")
        original = read(self.root / ".amber" / "behavior" / "overview.md")
        doc = self.migrate()
        backup = self.root / doc["backup"]
        self.assertTrue(backup.name.startswith("backup-"))
        self.assertEqual(backup.parent, self.root / ".amber" / ".state")
        self.assertEqual(read(backup / "behavior" / "overview.md"), original)
        self.assertTrue((backup / "amber.json").is_file())
        self.assertFalse((backup / ".state").exists())
        self.assertFalse((backup / "inbox" / "archive").exists())
        code, out, err = run_cli(["migrate"], self.root)
        self.assertIn("current", out)

    def test_dry_run_writes_nothing(self):
        """[migrate-2] A dry run prints the planned changes and writes nothing, not even a backup."""
        self.set_format(0)
        self.register_test_step()
        before = self.tree()
        doc = self.migrate("--dry-run")
        self.assertEqual((doc["result"], doc["dryRun"], doc["backup"]), ("planned", True, None))
        self.assertEqual(doc["steps"][0]["changes"], ["mark the overview title"])
        self.assertEqual(self.tree(), before)
        self.assertEqual(list((self.root / ".amber" / ".state").glob("backup-*")), [])
        self.assertEqual(self.config()["formatVersion"], 0)

    def test_ambiguity_goes_to_the_inbox(self):
        """[migrate-4] Anything ambiguous is written to inbox/migrate-<date>.md instead of being guessed."""
        self.set_format(0)
        self.register_test_step()
        doc = self.migrate()
        note = read(self.root / doc["noteFile"])
        self.assertRegex(doc["noteFile"], r"\.amber/inbox/migrate-\d{4}-\d{2}-\d{2}\.md$")
        self.assertIn("source: migrate", note)
        self.assertIn("has no header", note)

    def test_missing_step_blocks_the_migration(self):
        """[migrate-3][migrate-8] A version without a step cannot be migrated: nothing changes, a note explains."""
        self.set_format(0)
        doc = self.migrate(expect=1)
        self.assertEqual(doc["result"], "blocked")
        self.assertEqual(self.config()["formatVersion"], 0)
        self.assertIsNone(doc["backup"])
        self.assertIn("no migration step", read(self.root / doc["noteFile"]))

    def test_too_new_stops(self):
        """[migrate-5] A blueprint newer than the plugin stops the command: the plugin must be updated."""
        self.set_format(SUPPORTED_FORMAT_VERSION + 1)
        before = self.tree()
        code, out, err = run_cli(["migrate", "--json"], self.root)
        doc = json.loads(out)
        self.assertEqual((code, doc["error"]["code"]), (2, "format-too-new"))
        self.assertIn("update the plugin", doc["error"]["message"])
        self.assertEqual(self.tree(), before)

    def test_steps_run_in_order(self):
        """[migrate-3] With several steps they run one version at a time in order."""
        order = []
        steps.register_step(1, lambda ctx: order.append(1))
        steps.register_step(2, lambda ctx: order.append(2))
        self.set_format(0)
        with mock.patch.object(migrate_run, "SUPPORTED_FORMAT_VERSION", 2):
            doc = migrate_run.run(Blueprint(self.root))
        self.assertEqual(order, [1, 2])
        self.assertEqual([s["version"] for s in doc["steps"]], [1, 2])
        self.assertEqual(self.config()["formatVersion"], 2)


class ManagedBlockTests(MigrateBase):
    def shipped(self):
        return rulebook.managed_block(read(ROOT / "templates" / "blueprint" / "README.md"))

    def test_outdated_managed_block_is_replaced_at_the_same_version(self):
        """[migrate-7] The managed block is replaced when the plugin ships a newer rulebook; the rest stays untouched."""
        path = self.root / ".amber" / "README.md"
        text = read(path)
        shipped = self.shipped()
        old = text.replace(shipped, shipped.replace("<!-- amber:managed:start version=1 -->",
                                                    "<!-- amber:managed:start version=1 -->\nOLD LINE"))
        old = old.replace("## Project-specific rules\n", "## Project-specific rules\nMy own rule.\n")
        write(path, old)
        doc = self.migrate()
        self.assertEqual((doc["from"], doc["readme"], doc["result"]), (1, "outdated", "migrated"))
        new = read(path)
        self.assertNotIn("OLD LINE", new)
        self.assertEqual(rulebook.managed_block(new), shipped)
        self.assertIn("My own rule.", new)
        self.assertEqual(rulebook.generated_block(new), rulebook.generated_block(old))
        self.assertTrue(doc["backup"])
        self.assertEqual(self.migrate()["result"], "current")

    def test_current_rulebook_changes_nothing(self):
        """[migrate-7] With an up-to-date rulebook and format nothing is changed and no backup is made."""
        before = self.tree()
        doc = self.migrate()
        self.assertEqual((doc["result"], doc["readme"], doc["backup"], doc["changed"]), ("current", "current", None, []))
        self.assertEqual(self.tree(), before)

    def test_damaged_markers_are_reported_not_guessed(self):
        """[migrate-4][migrate-7] A rulebook without a managed block is left alone and reported in the inbox."""
        path = self.root / ".amber" / "README.md"
        write(path, "# My own rulebook without markers\n")
        doc = self.migrate()
        self.assertEqual(doc["readme"], "missing-block")
        self.assertEqual(read(path), "# My own rulebook without markers\n")
        self.assertIn("no managed block", read(self.root / doc["noteFile"]))


class AutomaticMigrationTests(MigrateBase):
    def outdate_rulebook(self):
        path = self.root / ".amber" / "README.md"
        write(path, read(path).replace("## Hard rules", "## Hard rules\nOLD LINE", 1))
        return path

    def preflight(self, skill="resolve"):
        code, out, err = run_cli(["preflight", "--skill", skill, "--json"], self.root)
        self.assertEqual(code, 0, err or out)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "preflight"), [])
        return doc

    def session_line(self):
        from sdd_amber.hooks import dispatch
        text = json.dumps({"session_id": "s", "cwd": str(self.root), "hook_event_name": "SessionStart"})
        result = dispatch.execute("session-start", text, {}, cwd=str(self.root))
        self.assertEqual((result.exit_code, result.stderr), (0, ""))
        return result.stdout

    def test_skill_start_migrates_the_format(self):
        """[migrate-10] [migrate-11] [api-67] The start check of a skill migrates an older format, reports it once with
        the backup, and the skill may go on."""
        self.set_format(0)
        steps.register_step(1, lambda ctx: ctx.write(".amber/behavior/marker.md", "x\n", "marker"))
        doc = self.preflight()
        self.assertEqual((doc["migrated"]["from"], doc["migrated"]["to"]), (0, 1))
        self.assertTrue((self.root / doc["migrated"]["backup"] / "amber.json").is_file())
        self.assertEqual((doc["blueprint"]["formatCheck"], doc["proceed"]["allowed"]), ("ok", True))
        self.assertIsNone(self.preflight()["migrated"])

    def test_session_start_refreshes_the_rulebook(self):
        """[migrate-10] [migrate-11] [hooks-69] A session start replaces an outdated rulebook and says so once."""
        path = self.outdate_rulebook()
        line = self.session_line()
        self.assertNotIn("OLD LINE", read(path))
        self.assertIn("blueprint updated to the installed plugin (backup .amber/.state/backup-", line)
        self.assertEqual(line.count("\n"), 1)
        self.assertEqual(self.session_line(), "")

    def test_impossible_migration_changes_nothing(self):
        """[migrate-12] Without a migration step nothing changes, not even a note; skills stop, the session line says it."""
        self.set_format(0)
        before = self.tree()
        doc = self.preflight()
        self.assertIsNone(doc["migrated"])
        self.assertEqual((doc["proceed"]["allowed"], doc["proceed"]["action"]), (False, "migrate"))
        self.assertTrue(self.preflight("migrate")["proceed"]["allowed"])
        self.assertTrue(self.preflight("status")["proceed"]["allowed"])
        self.assertIn("/sdd-amber:migrate", self.session_line())
        ignored = (".amber/status.json", ".amber/progress.json", ".amber/inbox/status.json")
        self.assertEqual({k: v for k, v in self.tree().items() if k not in ignored},
                         {k: v for k, v in before.items() if k not in ignored})

    def test_migrate_skill_leaves_the_work_to_the_command(self):
        """[migrate-10] The start check of `migrate` itself does not migrate, so the skill can show what it does."""
        path = self.outdate_rulebook()
        self.assertIsNone(self.preflight("migrate")["migrated"])
        self.assertIn("OLD LINE", read(path))

    def test_skill_does_not_ask(self):
        """[migrate-13] The migrate skill has no confirmation."""
        text = read(ROOT / "skills" / "migrate" / "SKILL.md")
        self.assertIn("Do not ask for a confirmation", text)
        self.assertNotIn("question tool", text)


if __name__ == "__main__":
    unittest.main()
