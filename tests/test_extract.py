"""``inventory`` (chunking, exclusions, incremental runs) and ``history-extract`` (fixture transcripts)."""
import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

from helpers import ROOT, ProjectTestCase, read, run_cli, write

from sdd_amber.extract import history, inventory
from sdd_amber.machine import validator

FIXTURES = ROOT / "tests" / "fixtures"


class InventoryBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"), blocks=False)
        self.plan = self.root / ".amber" / "inbox" / "extract-plan.md"

    def inv(self, *args, expect=0):
        code, out, err = run_cli(["inventory", "--json"] + list(args), self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out)

    def set_extract(self, **values):
        data = self.config()
        data["extract"] = dict(data["extract"], **values)
        self.save_config(data)

    def files_of(self, doc):
        return sorted(f["path"] for chunk in doc["chunks"] for f in chunk["files"])


class ExclusionTests(InventoryBase):
    def test_walk_exclusions(self):
        """[integrations-3][extract-17][extract-16] Binary, large, lock, dependency, build, .amber and configured files are not inventoried."""
        write(self.root / "src" / "fees" / "calc.py", "print('x')\n")
        write(self.root / "README.md", "# x\n")
        write(self.root / "node_modules" / "dep" / "index.js", "x\n")
        write(self.root / "dist" / "out.js", "x\n")
        write(self.root / "vendor" / "lib.go", "x\n")
        write(self.root / "package-lock.json", "{}\n")
        write(self.root / "Cargo.lock", "x\n")
        write(self.root / "docs" / "generated.md", "x\n")
        write(self.root / "big.txt", "a" * (1024 * 1024 + 1))
        with open(str(self.root / "logo.png"), "wb") as handle:
            handle.write(b"\x89PNG\r\n")
        with open(str(self.root / "data.unknown"), "wb") as handle:
            handle.write(b"abc\0def")
        self.set_extract(exclude=["docs/**"])
        doc = self.inv()
        self.assertEqual(doc["source"], "walk")
        self.assertEqual(self.files_of(doc), ["README.md", "src/fees/calc.py"])
        excluded = doc["excluded"]
        self.assertEqual((excluded["tooLarge"], excluded["patterns"], excluded["lockFiles"]), (1, 1, 2))
        self.assertGreaterEqual(excluded["binary"], 2)
        self.assertEqual(validator.validate_named(doc, "inventory"), [])

    def test_git_tracked_files(self):
        """[extract-16] In a git repository the tracked files are used, so ignored and untracked files are skipped."""
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        write(self.root / "src" / "tracked.py", "a = 1\n")
        write(self.root / "src" / "untracked.py", "b = 2\n")
        write(self.root / ".gitignore", "ignored.txt\n")
        write(self.root / "ignored.txt", "x\n")
        subprocess.run(["git", "init", "-q"], cwd=str(self.root), check=True)
        subprocess.run(["git", "add", "src/tracked.py", ".gitignore"], cwd=str(self.root), check=True)
        doc = self.inv()
        self.assertEqual(doc["source"], "git")
        self.assertEqual(self.files_of(doc), [".gitignore", "src/tracked.py"])


class ChunkTests(InventoryBase):
    def test_chunks_by_area_and_size(self):
        """[extract-18][extract-19] Files are grouped by likely area into chunks of at most the chunk size; the plan is a table."""
        self.set_extract(chunkTokens=100)       # 400 bytes
        for index in range(6):
            write(self.root / "src" / "fees" / ("f%d.py" % index), "x" * 150 + "\n")
        write(self.root / "src" / "members" / "m.py", "y = 1\n")
        write(self.root / "misc.txt", "hello\n")
        doc = self.inv()
        for chunk in doc["chunks"]:
            self.assertLessEqual(chunk["tokens"], 100)
            self.assertTrue(chunk["id"].startswith(chunk["area"] if chunk["area"] != "-" else "misc"))
        areas = {c["area"] for c in doc["chunks"]}
        self.assertEqual(areas, {"fees", "members", "-"})
        self.assertGreaterEqual(len([c for c in doc["chunks"] if c["area"] == "fees"]), 3)
        self.assertEqual(sorted(c["id"] for c in doc["chunks"] if c["area"] == "fees")[0], "fees-01")
        text = read(self.plan)
        self.assertIn("| Chunk | Files | Tokens | Area | Status | Hash |", text)
        self.assertIn("source: extract", text.split("---")[1])
        self.assertIn("### fees-01", text)
        self.assertEqual(validator.validate_named(doc, "inventory"), [])

    def test_large_file_is_split_by_line_ranges(self):
        """[extract-18] A single file larger than the chunk size becomes several chunks by line range."""
        self.set_extract(chunkTokens=100)
        write(self.root / "big.py", "".join("line %03d %s\n" % (i, "z" * 40) for i in range(40)))
        doc = self.inv()
        parts = [f for c in doc["chunks"] for f in c["files"] if f["path"] == "big.py"]
        self.assertGreater(len(parts), 2)
        self.assertEqual(parts[0]["lines"][0], 1)
        self.assertEqual(parts[-1]["lines"][1], 40)
        for before, after in zip(parts, parts[1:]):
            self.assertEqual(before["lines"][1] + 1, after["lines"][0])
        self.assertTrue(all(c["tokens"] <= 100 for c in doc["chunks"]))

    def test_area_filter(self):
        """[extract-25] --area shows only the chunks of that area (the plan stays complete)."""
        write(self.root / "src" / "fees" / "a.py", "a\n")
        write(self.root / "src" / "members" / "b.py", "b\n")
        doc = self.inv("--area", "fees")
        self.assertEqual({c["area"] for c in doc["chunks"]}, {"fees"})
        self.assertIn("members-01", read(self.plan))

    def test_summary_writes_nothing(self):
        """[extract-18] --summary prints languages, size and structure and writes no plan."""
        write(self.root / "src" / "a.py", "a = 1\n")
        write(self.root / "web" / "b.js", "b = 2\n")
        doc = self.inv("--summary")
        self.assertTrue(doc["summaryOnly"])
        self.assertEqual({l["name"] for l in doc["languages"]}, {"Python", "JavaScript"})
        self.assertEqual({s["path"] for s in doc["structure"]}, {"src/", "web/"})
        self.assertFalse(self.plan.exists())
        self.assertEqual(validator.validate_named(doc, "inventory"), [])


class IncrementalTests(InventoryBase):
    def row(self, chunk_id):
        for line in read(self.plan).split("\n"):
            if line.startswith("| %s |" % chunk_id):
                return [cell.strip() for cell in line.strip("|").split("|")]
        return None

    def test_mark_and_incremental_rerun(self):
        """[extract-23][extract-26] Done chunks with an unchanged hash stay done; changed and new chunks are todo."""
        write(self.root / "src" / "fees" / "a.py", "a = 1\n")
        write(self.root / "src" / "members" / "b.py", "b = 1\n")
        self.inv()
        code, out, err = run_cli(["inventory", "--mark", "fees-01", "done", "--json"], self.root)
        self.assertEqual(code, 0, err)
        run_cli(["inventory", "--mark", "members-01", "failed"], self.root)
        self.assertEqual(self.row("fees-01")[4], "done")
        self.assertEqual(self.row("members-01")[4], "failed")
        again = self.inv()
        self.assertEqual({c["id"]: c["status"] for c in again["chunks"]}, {"fees-01": "done", "members-01": "failed"})
        write(self.root / "src" / "members" / "b.py", "b = 2  # changed\n")
        write(self.root / "src" / "fees" / "new.py", "n = 1\n")
        third = self.inv()
        by_id = {c["id"]: c for c in third["chunks"]}
        self.assertEqual(sorted(by_id), ["fees-02", "members-02"])      # new hashes, new numbers: IDs are never reused
        self.assertEqual({c["status"] for c in third["chunks"]}, {"todo"})
        self.assertEqual(third["counts"]["todo"], 2)

    def test_unchanged_done_chunk_keeps_its_id_beside_new_files(self):
        """[extract-26] A done chunk whose files did not change is kept although other chunks changed."""
        write(self.root / "src" / "fees" / "a.py", "a = 1\n")
        write(self.root / "src" / "members" / "b.py", "b = 1\n")
        self.inv()
        run_cli(["inventory", "--mark", "fees-01", "done"], self.root)
        write(self.root / "src" / "members" / "b.py", "b = 2\n")
        doc = self.inv()
        self.assertEqual([c["status"] for c in doc["chunks"] if c["area"] == "fees"], ["done"])
        self.assertEqual([c["status"] for c in doc["chunks"] if c["area"] == "members"], ["todo"])

    def test_mark_errors(self):
        """[extract-23] An unknown chunk or status is an error."""
        write(self.root / "a.py", "a\n")
        self.inv()
        code, out, err = run_cli(["inventory", "--mark", "nope-01", "done", "--json"], self.root)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["error"]["code"], "unknown-chunk")
        code, out, err = run_cli(["inventory", "--mark", "misc-01", "bogus", "--json"], self.root)
        self.assertEqual(code, 2)


class HistoryBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.config_dir = self.tmp / "claude config \u00e4"
        patcher = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config_dir)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_history(self, *args, expect=0):
        code, out, err = run_cli(["history-extract", "--json"] + list(args), self.root)
        self.assertEqual(code, expect, err or out)
        return json.loads(out)

    def output(self):
        folder = self.root / ".amber" / ".state" / "history"
        return "".join(read(p) for p in sorted(folder.glob("history-*.md")))


class HistoryTests(HistoryBase):
    def test_only_human_messages_are_kept(self):
        """[extract-8][extract-12][extract-14] Tool results, subagents and injected content are skipped and counted."""
        doc = self.run_history("--transcript", str(FIXTURES / "transcript-mixed.jsonl"))
        counts = doc["counts"]
        self.assertEqual(counts["kept"], 4)
        self.assertEqual((counts["toolResult"], counts["subagent"], counts["injected"]), (1, 1, 3))
        self.assertEqual(counts["notUser"], 2)
        self.assertEqual(counts["unreadable"], 2)
        self.assertEqual(validator.validate_named(doc, "history-extract"), [])
        text = self.output()
        self.assertIn("## 2026-03-10", text)
        self.assertIn("## 2026-03-11", text)
        self.assertIn("The yearly fee for adults is 60 EUR", text)
        self.assertIn("Second block", text)
        for skipped in ("Subagent prompt", "injected reminder", "/clear", "file text", "Caveat"):
            self.assertNotIn(skipped, text)

    def test_credentials_are_masked(self):
        """[extract-10][extract-11] Assignments, tokens, private keys and long random strings are masked."""
        self.run_history("--transcript", str(FIXTURES / "transcript-mixed.jsonl"))
        text = self.output()
        for secret in ("abcd1234", "hunter2", "ghp_abcdefgh", "MIIEabc", "sk-ABCDEFGHIJ", "QWxhZGRpbjpvcGVuIHNlc2FtZTEy"):
            self.assertNotIn(secret, text)
        self.assertIn("[MASKED]", text)
        self.assertIn("[MASKED private key]", text)
        self.assertIn("then continue", text)
        self.assertEqual(history.mask_credentials("see src/fees/calc.py and the monthly-fee rule"),
                         "see src/fees/calc.py and the monthly-fee rule")

    def test_long_messages_are_cut(self):
        """[extract-12] A message longer than 4,000 characters is cut."""
        self.run_history("--transcript", str(FIXTURES / "transcript-mixed.jsonl"))
        text = self.output()
        self.assertIn("x" * 4000 + history.CUT_MARK, text)
        self.assertNotIn("x" * 4001, text)

    def test_chunk_files_stay_within_the_chunk_size(self):
        """[extract-9] Extracted messages are written to .amber/.state/history/ in files of at most chunkTokens."""
        data = self.config()
        data["extract"]["chunkTokens"] = 500          # 2,000 bytes
        self.save_config(data)
        doc = self.run_history("--transcript", str(FIXTURES / "transcript-mixed.jsonl"))
        self.assertGreater(len(doc["files"]), 1)
        for name in doc["files"]:
            self.assertTrue(name.startswith(".amber/.state/history/"))
            self.assertLessEqual((self.root / name).stat().st_size, 2000)
        self.assertFalse(list((self.root / ".amber" / "inbox").glob("history*")))

    def test_unknown_format_exits_with_three(self):
        """[extract-14] When nothing can be interpreted the command reports an unknown format with exit code 3."""
        doc = self.run_history("--transcript", str(FIXTURES / "transcript-unknown-format.jsonl"), expect=3)
        self.assertEqual(doc["result"], "unverified")
        self.assertIn("unknown transcript format", doc["reason"])
        self.assertEqual(validator.validate_named(doc, "history-extract"), [])
        code, out, err = run_cli(["history-extract", "--transcript", str(FIXTURES / "transcript-unknown-format.jsonl")],
                                 self.root)
        self.assertEqual(code, 3)
        self.assertIn("continues without this source", out)

    def test_nothing_found_exits_with_three(self):
        """[extract-14] No transcript at all is also unverified (exit 3)."""
        doc = self.run_history(expect=3)
        self.assertEqual(doc["files"], [])

    def test_location_order(self):
        """[extract-13] Explicit path first, then the session ID, then the encoded folder, then a search by working directory."""
        projects = self.config_dir / "projects"
        source = (FIXTURES / "transcript-mixed.jsonl").read_text(encoding="utf-8")
        encoded = history.encode_project_path(str(self.root))
        self.assertNotIn(os.sep, encoded)
        write(projects / encoded / "encoded-session.jsonl", source)
        write(projects / "other-folder" / "wanted-id.jsonl", source)
        cwd_line = json.dumps({"type": "user", "cwd": str(self.root), "timestamp": "2026-04-01T10:00:00Z",
                               "message": {"role": "user", "content": "found by working directory"}})
        explicit = write(self.tmp / "explicit.jsonl", source)
        self.assertEqual(self.run_history("--transcript", str(explicit))["foundBy"], "explicit")
        self.assertEqual(self.run_history("--session", "wanted-id")["foundBy"], "session")
        doc = self.run_history()
        self.assertEqual((doc["foundBy"], len(doc["transcripts"])), ("encoded-folder", 1))
        shutil.rmtree(str(projects / encoded))
        write(projects / "unrelated" / "x.jsonl", cwd_line + "\n")
        write(projects / "elsewhere" / "y.jsonl", json.dumps({"type": "user", "cwd": "/not/this/project", "message": {
            "role": "user", "content": "other project"}}) + "\n")
        doc = self.run_history()
        self.assertEqual(doc["foundBy"], "search-by-cwd")
        self.assertEqual(len(doc["transcripts"]), 1)
        self.assertIn("found by working directory", self.output())


if __name__ == "__main__":
    unittest.main()
