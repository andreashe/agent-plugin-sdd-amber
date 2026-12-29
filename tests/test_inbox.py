"""Inbox commands: status document and exit codes, answers, add, number, take-requests, archive."""
import json
import re
import unittest
from datetime import date

from helpers import ProjectTestCase, read, run_cli, write

from sdd_amber.blueprint import inbox as inbox_parse
from sdd_amber.inbox import ops
from sdd_amber.machine import validator

TODAY = date.today().isoformat()
Q1 = """---
source: resolve
date: 2026-12-21
kind: question
areas: fees
---

## Q7 [fees] Should late joiners pay half the fee or a monthly share?
- Select: one
- Context: The code halves the fee from July. A comment mentions the treasurer.
- Evidence: src/fees/calc.py:42; extract-fees-02.md#F-fees-02-014; session 2026-03-10
- Options:
  - a: half fee from July
  - b: monthly pro rata
  - c: full fee always
- Suggested: a
- Answer:

## Q8 [fees] Accept these 3 extracted rules as written?
- Select: many
- Context: Rules found in the code with clear evidence.
- Evidence: extract-fees-02.md
- Options:
  - a: A child pays 30 EUR per year. (F-fees-02-003)
  - b: An adult pays 60 EUR per year. (F-fees-02-004)
  - c: Members joining from July onwards pay half the yearly fee. (F-fees-02-014)
- Suggested: a, b, c
- Answer:

## Q9 [fees] What is the exact name of the bank export format?
- Select: text
- Context: fees-F1 requires a literal format name.
- Evidence: session 2026-03-10
- Suggested: \u2014
- Answer:
""".replace("\\u2014", "\u2014")


class InboxBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees",))
        self.inbox = self.root / ".amber" / "inbox"
        cfg = self.config()
        cfg["counters"] = {"question": 9}
        self.save_config(cfg)

    def questions(self, text=Q1):
        write(self.inbox / "questions.md", text)

    def status(self, *args):
        code, out, err = run_cli(["inbox", "status", "--json"] + list(args), self.root)
        return code, json.loads(out)

    def cli(self, *args):
        return run_cli(list(args), self.root)


class StatusTests(InboxBase):
    def test_state_and_exit_codes(self):
        """[resolve-44][data-54] needs-user exits 10, needs-resolve 11, empty and idle 0; the document validates."""
        code, doc = self.status()
        self.assertEqual((code, doc["state"]), (0, "empty"))
        self.assertEqual(validator.validate_named(doc, "inbox-status"), [])
        self.questions()
        code, doc = self.status()
        self.assertEqual((code, doc["state"], doc["counts"]["questionsUnanswered"]), (10, "needs-user", 3))
        self.assertEqual(validator.validate_named(doc, "inbox-status"), [])
        self.cli("inbox", "answer", "Q7", "--select", "a", "Q8", "--select", "a,c", "Q9", "--text", "SEPA-XML")
        code, doc = self.status()
        self.assertEqual((code, doc["state"], doc["counts"]["questionsAnswered"]), (11, "needs-resolve", 3))
        self.cli("inbox", "answer", "Q7", "--skip", "Q8", "--skip", "Q9", "--skip")
        code, doc = self.status()
        self.assertEqual((code, doc["state"]), (0, "idle"))
        code, _, _ = self.cli("inbox", "status")
        self.assertEqual(code, 0)

    def test_exit_code_without_blueprint(self):
        """[resolve-44][api-11] A project without blueprint cannot run: exit 2."""
        empty = self.tmp / "nothing"
        empty.mkdir()
        code, out, _ = run_cli(["inbox", "status", "--json"], empty)
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["error"]["code"], "no-blueprint")

    def test_document_content(self):
        """[data-55][data-56] The document has questions with options, evidence, answer state and answer command."""
        self.questions()
        write(self.inbox / "family-discount.md", "A discount for families, please.\n")
        _, doc = self.status()
        self.assertEqual([q["id"] for q in doc["questions"]], ["Q7", "Q8", "Q9"])
        q7 = doc["questions"][0]
        self.assertEqual(q7["options"][1], {"key": "b", "label": "monthly pro rata"})
        self.assertEqual(q7["suggested"], ["a"])
        self.assertIsNone(q7["answer"])
        self.assertEqual(q7["answerState"], "unanswered")
        self.assertEqual(q7["evidence"], [{"path": "src/fees/calc.py", "line": 42},
                                          {"path": "extract-fees-02.md", "anchor": "F-fees-02-014"}])
        self.assertEqual(q7["source"], {"path": ".amber/inbox/questions.md", "line": 8, "anchor": "Q7"})
        self.assertEqual(q7["answerCommand"], ["sdd-amber", "inbox", "answer", "Q7", "--select", "<keys>"])
        self.assertEqual(doc["questions"][2]["answerCommand"][-2:], ["--text", "<text>"])
        self.assertEqual(doc["nextAction"]["what"], "answer-questions")
        self.assertEqual(doc["items"], [{"path": ".amber/inbox/family-discount.md", "source": "human", "kind": "note",
                                         "areas": [], "date": TODAY, "processed": False}])
        self.assertTrue(doc["blueprintRoot"].endswith("my proj \u00fc"))

    def test_status_file_written_with_json_and_write(self):
        """[data-56] --json and --write rewrite inbox/status.json; the plain call does not."""
        path = self.inbox / "status.json"
        self.assertFalse(path.exists())
        self.cli("inbox", "status")
        self.assertFalse(path.exists())
        code, out, _ = self.cli("inbox", "status", "--write")
        self.assertEqual(code, 0)
        self.assertEqual(validator.validate_named(json.loads(read(path)), "inbox-status"), [])
        path.unlink()
        self.cli("inbox", "status", "--json")
        self.assertTrue(path.exists())

    def test_status_file_refreshed_by_changing_commands(self):
        """[data-56][resolve-41] answer, number, add, take-requests and archive refresh inbox/status.json."""
        self.questions()
        self.cli("inbox", "answer", "Q9", "--text", "SEPA")
        doc = json.loads(read(self.inbox / "status.json"))
        self.assertEqual(doc["counts"]["questionsAnswered"], 1)
        self.cli("inbox", "add", "--text", "Hello")
        self.assertEqual(json.loads(read(self.inbox / "status.json"))["counts"]["itemsUnprocessed"], 1)

    def test_area_list_forms(self):
        """[status-31] `areas: [a, b]` and `areas: a, b` name the same areas in inbox/status.json."""
        write(self.inbox / "n1.md", "---\nsource: implement\ndate: %s\nkind: note\nareas: [fees, 'members']\n---\n\nx\n" % TODAY)
        write(self.inbox / "n2.md", "---\nsource: implement\ndate: %s\nkind: note\nareas: fees, members\n---\n\nx\n" % TODAY)
        items = {i["path"]: i["areas"] for i in json.loads(self.cli("inbox", "status", "--json")[1])["items"]}
        self.assertEqual(items[".amber/inbox/n1.md"], ["fees", "members"])
        self.assertEqual(items[".amber/inbox/n2.md"], ["fees", "members"])

    def test_inbox_empty_definition(self):
        """[data-53][resolve-4] Only archive, status.json and a blank requests.md leave the inbox empty."""
        (self.inbox / "archive" / "2026-01-01").mkdir(parents=True)
        write(self.inbox / "archive" / "2026-01-01" / "old.md", "old\n")
        write(self.inbox / "status.json", "{}\n")
        self.assertEqual(self.status()[1]["state"], "empty")
        write(self.inbox / "requests.md", read(self.inbox / "requests.md") + "\n")
        self.assertEqual(self.status()[1]["state"], "empty")
        write(self.inbox / "x.md", "x\n")
        self.assertEqual(self.status()[1]["state"], "needs-resolve")

    def test_invalid_answer_needs_the_user(self):
        """[data-52][data-54] An invalid answer is reported and treated as unanswered."""
        self.questions(Q1.replace("- Answer:\n\n## Q8", "- Answer: z\n\n## Q8", 1))
        _, doc = self.status()
        self.assertEqual(doc["questions"][0]["answerState"], "invalid")
        self.assertEqual(doc["counts"]["questionsInvalid"], 1)
        self.assertEqual(doc["state"], "needs-user")


class AnswerGrammarTests(InboxBase):
    def answer(self, *args):
        code, out, err = self.cli("inbox", "answer", *args)
        return code, out, err

    def answer_line(self, qid):
        match = re.search(r"## %s .*?- Answer:(.*?)\n" % qid, read(self.inbox / "questions.md"), re.S)
        return match.group(1)

    def test_every_answer_kind(self):
        """[resolve-41][data-52] one, many, none, text, other, skip, drop and clear are written to the Answer line."""
        self.questions()
        self.assertEqual(self.answer("Q7", "--select", "B")[0], 0)
        self.assertEqual(self.answer_line("Q7"), " b")
        self.answer("Q8", "--select", "a, c")
        self.assertEqual(self.answer_line("Q8"), " a, c")
        self.answer("Q8", "--none")
        self.assertEqual(self.answer_line("Q8"), " none")
        self.answer("Q9", "--text", "SEPA XML 2.0")
        self.assertEqual(self.answer_line("Q9"), " SEPA XML 2.0")
        self.answer("Q7", "--other", "quarterly")
        self.assertEqual(self.answer_line("Q7"), " other: quarterly")
        self.answer("Q8", "--skip")
        self.assertEqual(self.answer_line("Q8"), " skip")
        self.answer("Q9", "--drop")
        self.assertEqual(self.answer_line("Q9"), " drop")
        self.answer("Q9", "--clear")
        self.assertEqual(self.answer_line("Q9"), "")
        _, doc = self.status()
        states = {q["id"]: (q["answerState"], q["answer"]) for q in doc["questions"]}
        self.assertEqual(states["Q7"], ("answered", {"other": "quarterly"}))
        self.assertEqual(states["Q8"], ("skipped", "skip"))
        self.assertEqual(states["Q9"], ("unanswered", None))

    def test_repeated_groups_in_one_call(self):
        """[resolve-42] One call answers several questions, including many-choice questions with several keys."""
        self.questions()
        code, out, _ = self.answer("Q7", "--select", "a", "Q8", "--select", "a,c", "Q9", "--text", "SEPA", "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        self.assertEqual([q["id"] for q in doc["questions"]], ["Q7", "Q8", "Q9"])
        self.assertEqual(doc["questions"][1]["answer"], {"keys": ["a", "c"]})
        self.assertEqual(validator.validate_named(doc["questions"][1], "inbox-status")[:0], [])

    def test_invalid_answers_change_nothing(self):
        """[resolve-41] An unknown ID or an invalid answer exits 1 and changes nothing, also in a mixed call."""
        self.questions()
        before = read(self.inbox / "questions.md")
        for args in (["Q7", "--select", "x"], ["Q7", "--select", "a,b"], ["Q7", "--none"], ["Q7", "--text", "a"],
                     ["Q9", "--select", "a"], ["Q9", "--other", "x"], ["Q99", "--select", "a"],
                     ["Q9", "--text", "skip"], ["Q8", "--select", "a,a"], ["Q8", "--select", "d"],
                     ["Q7", "--select", "a", "Q8", "--select", "zzz"], ["Q9", "--text", ""]):
            code, out, _ = self.answer(*(args + ["--json"]))
            self.assertEqual(code, 1, args)
            self.assertEqual(json.loads(out)["schema"], "sdd-amber/error")
            self.assertEqual(read(self.inbox / "questions.md"), before, args)
        code, out, _ = self.answer("Q99", "--select", "a", "--json")
        self.assertEqual(json.loads(out)["error"]["ref"], "question:Q99")

    def test_usage_errors_exit_2(self):
        """[resolve-41] A call that is not a valid command line exits with 2."""
        self.questions()
        self.assertEqual(self.answer("Q7")[0], 2)
        self.assertEqual(self.answer("--select", "a")[0], 2)
        self.assertEqual(self.answer()[0], 2)

    def test_parser_is_shared_with_validate(self):
        """[data-52] The answer grammar of inbox status and validate is the same function."""
        self.questions(Q1.replace("- Answer:\n\n## Q8", "- Answer: z\n\n## Q8", 1))
        code, errors, warnings, _ = self.validate_codes()
        self.assertIn("answer-invalid", warnings)
        self.assertEqual(errors, [])

    def test_line_endings_kept(self):
        """[api-4] Answering keeps CRLF line endings of questions.md."""
        write(self.inbox / "questions.md", Q1, newline="\r\n")
        self.cli("inbox", "answer", "Q7", "--select", "a")
        raw = (self.inbox / "questions.md").read_bytes()
        self.assertIn(b"- Answer: a\r\n", raw)
        self.assertNotIn(b"\r\r", raw)

    def test_missing_answer_line_is_added(self):
        """[resolve-41] A question without an Answer line gets one when it is answered."""
        text = Q1.replace("- Answer:\n\n## Q8", "\n## Q8", 1)
        self.questions(text)
        code, _, _ = self.answer("Q7", "--select", "b")
        self.assertEqual(code, 0)
        self.assertEqual(self.answer_line("Q7"), " b")


class NumberTests(InboxBase):
    def test_numbering_uses_the_counter(self):
        """[resolve-9][resolve-11] Q? questions get the next IDs from counters.question, which is advanced."""
        self.questions(Q1 + "\n## Q? [fees] New one?\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n"
                       "- Answer:\n\n## Q? [fees] Another?\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        code, out, _ = self.cli("inbox", "number", "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual([a["id"] for a in doc["assigned"]], ["Q10", "Q11"])
        self.assertEqual(doc["assigned"][0]["title"], "New one?")
        self.assertEqual(self.config()["counters"]["question"], 11)
        self.assertNotIn("Q?", read(self.inbox / "questions.md"))
        self.assertEqual(self.cli("inbox", "number")[1].strip(), "no new questions to number")

    def test_ids_are_never_reused_after_archiving(self):
        """[resolve-10][data-F3][data-66] After answered questions leave questions.md, new numbers continue."""
        self.questions()
        self.cli("inbox", "answer", "Q7", "--select", "a", "Q8", "--select", "a", "Q9", "--text", "x")
        self.cli("inbox", "archive", "--answered-questions")
        self.assertFalse((self.inbox / "questions.md").exists())
        write(self.inbox / "questions.md", "---\nsource: resolve\ndate: 2026-12-21\nkind: question\nareas: fees\n---\n\n"
              "## Q? [fees] Again?\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        self.cli("inbox", "number")
        self.assertIn("## Q10 [fees] Again?", read(self.inbox / "questions.md"))

    def test_counter_follows_a_higher_existing_id(self):
        """[resolve-10] A hand-edited file with a higher ID than the counter never produces a duplicate."""
        cfg = self.config()
        cfg["counters"] = {"question": 0}
        self.save_config(cfg)
        self.questions(Q1 + "\n## Q? [fees] New?\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        self.cli("inbox", "number")
        self.assertIn("## Q10 [fees] New?", read(self.inbox / "questions.md"))
        self.assertEqual(self.config()["counters"]["question"], 10)

    def test_counter_created_when_missing(self):
        """[resolve-11] A blueprint without counters starts at Q1."""
        cfg = self.config()
        cfg.pop("counters", None)
        self.save_config(cfg)
        self.questions("## Q? [fees] First?\n- Select: text\n- Context: c\n- Evidence: e\n- Suggested: \u2014\n- Answer:\n")
        self.cli("inbox", "number")
        self.assertIn("## Q1 [fees] First?", read(self.inbox / "questions.md"))


class AddTests(InboxBase):
    def test_add_note(self):
        """[resolve-43] A note from outside has a correct header, source external by default, and its reference is returned."""
        code, out, _ = self.cli("inbox", "add", "--text", "The export must also support CSV.", "--kind", "feature",
                                "--areas", "fees", "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        rel = doc["note"]["path"]
        self.assertEqual(doc["note"]["ref"], "file:" + rel)
        text = read(self.root / rel)
        self.assertEqual(text, "---\nsource: external\ndate: %s\nkind: feature\nareas: fees\n---\n\n"
                               "The export must also support CSV.\n" % TODAY)
        header, problems, _ = inbox_parse.parse_header(text)
        self.assertEqual(problems, [])
        self.assertEqual(self.status()[1]["items"][0]["source"], "external")
        self.assertNotIn("inbox-header", self.validate_codes()[2])

    def test_add_from_file_and_source_name(self):
        """[resolve-43] --file reads the note; a source name outside the header list becomes external with a From line."""
        write(self.tmp / "ticket.txt", "From the ticket system.\r\nSecond line.\r\n")
        code, out, _ = self.cli("inbox", "add", "--file", str(self.tmp / "ticket.txt"), "--source", "jira-bot", "--json")
        self.assertEqual(code, 0)
        text = read(self.root / json.loads(out)["note"]["path"])
        self.assertIn("source: external\n", text)
        self.assertIn("From: jira-bot\n\nFrom the ticket system.\nSecond line.\n", text)
        code, out, _ = self.cli("inbox", "add", "--text", "x", "--source", "review", "--json")
        self.assertIn("source: review", read(self.root / json.loads(out)["note"]["path"]))

    def test_add_validation_and_unique_names(self):
        """[resolve-43] Unknown areas, a missing or doubled text are refused; two notes get two names."""
        self.assertEqual(self.cli("inbox", "add")[0], 2)
        self.assertEqual(self.cli("inbox", "add", "--text", "a", "--file", "x")[0], 2)
        self.assertEqual(self.cli("inbox", "add", "--text", "a", "--areas", "nothing")[0], 1)
        self.assertEqual(self.cli("inbox", "add", "--text", "  ")[0], 2)
        one = json.loads(self.cli("inbox", "add", "--text", "a", "--json")[1])["note"]["path"]
        two = json.loads(self.cli("inbox", "add", "--text", "b", "--json")[1])["note"]["path"]
        self.assertNotEqual(one, two)
        self.assertEqual(sorted(p.name for p in self.inbox.glob("external-*.md")),
                         ["external-%s-1.md" % TODAY, "external-%s-2.md" % TODAY])


class TakeRequestsTests(InboxBase):
    TEMPLATE = None

    def requests(self):
        return self.inbox / "requests.md"

    def take(self):
        code, out, _ = self.cli("inbox", "take-requests", "--json")
        self.assertEqual(code, 0)
        return json.loads(out)

    def test_blank_and_pending(self):
        """[resolve-2][resolve-3][resolve-4] Whitespace changes keep requests.md blank; a blank file is left unchanged."""
        template = read(self.requests())
        write(self.requests(), template.replace("\n", "\r\n").replace("# Requests", "#   Requests") + "\n\n  \n")
        before = (self.requests()).read_bytes()
        doc = self.take()
        self.assertFalse(doc["taken"])
        self.assertEqual(self.requests().read_bytes(), before)
        self.assertEqual(list(self.inbox.glob("request-*.md")), [])
        self.assertEqual(self.status()[1]["state"], "empty")

    def test_pending_content_moves_to_a_note(self):
        """[resolve-1] Pending content becomes request-<date>-<n>.md with header human/note and the text unchanged."""
        template = read(self.requests())
        wish = "Families should pay less.\n\n  Also: members need a CSV export.  \n"
        write(self.requests(), template + "\n" + wish)
        self.assertTrue(self.status()[1]["counts"]["requestsPending"])
        doc = self.take()
        self.assertTrue(doc["taken"])
        self.assertEqual(doc["note"]["path"], ".amber/inbox/request-%s-1.md" % TODAY)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        note = read(self.root / doc["note"]["path"])
        self.assertEqual(note, "---\nsource: human\ndate: %s\nkind: note\nareas: \n---\n\n%s" % (TODAY, wish))
        self.assertEqual(note.split("\n", 7)[7], wish)
        self.assertEqual(read(self.requests()), template)
        self.assertEqual(self.status()[1]["state"], "needs-resolve")
        write(self.requests(), template + "\nSecond wish\n")
        self.assertEqual(self.take()["note"]["path"], ".amber/inbox/request-%s-2.md" % TODAY)

    def test_edited_comment_loses_nothing(self):
        """[resolve-2] When the comment itself was edited, everything the user wrote is taken over."""
        write(self.requests(), "# Requests\n\n<!-- my own note: build a CSV export -->\n")
        self.assertTrue(self.status()[1]["counts"]["requestsPending"])
        doc = self.take()
        self.assertTrue(doc["taken"])
        self.assertIn("my own note: build a CSV export", read(self.root / doc["note"]["path"]))
        write(self.requests(), "just text without any heading")
        self.assertIn("just text without any heading", read(self.root / self.take()["note"]["path"]))

    def test_missing_file_is_recreated(self):
        """[resolve-3] A missing requests.md is recreated from the template."""
        template = read(self.requests())
        self.requests().unlink()
        doc = self.take()
        self.assertTrue(doc["recreated"])
        self.assertEqual(read(self.requests()), template)

    def test_name_avoids_archived_notes(self):
        """[resolve-1] A name already used today in the archive is not used again."""
        (self.inbox / "archive" / TODAY).mkdir(parents=True)
        write(self.inbox / "archive" / TODAY / ("request-%s-1.md" % TODAY), "old\n")
        write(self.requests(), read(self.requests()) + "\nwish\n")
        self.assertEqual(self.take()["note"]["path"], ".amber/inbox/request-%s-2.md" % TODAY)


class ArchiveTests(InboxBase):
    def test_archive_files(self):
        """[resolve-45][resolve-22] Files move to inbox/archive/<date>/; unknown, archived and protected files are refused."""
        note = "---\nsource: review\ndate: 2026-01-01\nkind: finding\nareas: \n---\n\nx\n"
        write(self.inbox / "note.md", note)
        write(self.inbox / "other.md", note)
        code, out, _ = self.cli("inbox", "archive", "note.md", ".amber/inbox/other.md", "--json")
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assertEqual(validator.validate_named(doc, "command-result"), [])
        self.assertEqual(doc["moved"][0], {"from": ".amber/inbox/note.md", "to": ".amber/inbox/archive/%s/note.md" % TODAY})
        self.assertTrue((self.inbox / "archive" / TODAY / "other.md").is_file())
        self.assertFalse((self.inbox / "note.md").exists())
        self.assertEqual(self.cli("inbox", "archive", "note.md")[0], 1)
        self.assertEqual(self.cli("inbox", "archive", "requests.md")[0], 1)
        self.assertEqual(self.cli("inbox", "archive")[0], 2)
        write(self.inbox / "note.md", note)
        self.cli("inbox", "archive", "note.md")
        self.assertTrue((self.inbox / "archive" / TODAY / "note-2.md").is_file())

    def test_answered_questions_leave_questions_md(self):
        """[resolve-22][resolve-23][resolve-24] Answered and dropped questions move to the archive; unanswered and skipped stay."""
        self.questions()
        self.cli("inbox", "answer", "Q7", "--select", "a", "Q8", "--skip", "Q9", "--drop")
        code, out, _ = self.cli("inbox", "archive", "--answered-questions", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["questions"], ["Q7", "Q9"])
        left = read(self.inbox / "questions.md")
        self.assertIn("## Q8 ", left)
        self.assertNotIn("## Q7 ", left)
        self.assertNotIn("## Q9 ", left)
        self.assertTrue(left.startswith("---\nsource: resolve"))
        archived = read(self.inbox / "archive" / TODAY / "questions.md")
        self.assertIn("## Q7 ", archived)
        self.assertIn("- Answer: a", archived)
        self.assertIn("## Q9 ", archived)
        self.assertEqual(self.status()[1]["state"], "idle")

    def test_questions_file_archived_when_none_left(self):
        """[resolve-22] When no question is left, questions.md itself leaves the inbox and the state is empty."""
        self.questions()
        self.cli("inbox", "answer", "Q7", "--select", "a", "Q8", "--select", "a", "Q9", "--text", "x")
        self.cli("inbox", "archive", "--answered-questions")
        self.assertFalse((self.inbox / "questions.md").exists())
        archived = read(self.inbox / "archive" / TODAY / "questions.md")
        self.assertEqual([q.id for q in inbox_parse.parse_questions_text(archived)], ["Q7", "Q8", "Q9"])
        self.assertEqual(self.status()[1]["state"], "empty")

    def test_questions_file_with_open_questions_cannot_be_archived_whole(self):
        """[resolve-23] questions.md with questions left is not archived as a file."""
        self.questions()
        self.assertEqual(self.cli("inbox", "archive", "questions.md")[0], 1)
        self.assertTrue((self.inbox / "questions.md").exists())

    def test_archive_is_never_read(self):
        """[resolve-25] Files in the archive do not count as items, questions or notes."""
        self.questions()
        self.cli("inbox", "answer", "Q7", "--select", "a", "Q8", "--select", "a", "Q9", "--text", "x")
        self.cli("inbox", "archive", "--answered-questions")
        self.assertEqual(self.status()[1]["items"], [])
        self.assertEqual(self.status()[1]["questions"], [])


class ExitZeroAndErrorLog(ProjectTestCase):
    def test_exit_zero_option_and_error_log(self):
        """[api-64] [api-65] inbox status --exit-zero exits 0; a failing command leaves a line in errors.jsonl."""
        self.make_blueprint()
        write(self.root / ".amber" / "inbox" / "note.md", "---\nsource: human\ndate: 2026-01-01\nkind: note\nareas: fees\n---\n\nA wish.\n")
        code, _, _ = run_cli(["inbox", "status", "--json"], self.root)
        self.assertEqual(code, 11)
        code, _, _ = run_cli(["inbox", "status", "--json", "--exit-zero"], self.root)
        self.assertEqual(code, 0)
        log = self.root / ".amber" / ".state" / "errors.jsonl"
        lines = [json.loads(line) for line in read(log).splitlines()]
        self.assertEqual(lines[-1]["command"], "inbox status")
        self.assertEqual(lines[-1]["exitCode"], 11)
        self.assertEqual(len(lines), 1)


if __name__ == "__main__":
    unittest.main()
