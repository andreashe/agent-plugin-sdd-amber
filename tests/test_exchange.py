"""``inbox/request.json``: questions, answers and wishes for a front end (resolve-57 to resolve-61)."""
import json
import unittest

from helpers import ProjectTestCase, read, run_cli, write

from sdd_amber.machine import validator

QUESTIONS = """# Questions

## Q1 [fees] Which discount?
- Context: Families pay less.
- Evidence: none
- Select: one
- Options:
  - a: ten percent
  - b: twenty percent
- Suggested: a
- Answer:

## Q2 [fees] Which months?
- Context: none
- Evidence: none
- Select: many
- Options:
  - a: June
  - b: July
- Suggested: b
- Answer:

## Q3 [fees] What is the club called?
- Context: none
- Evidence: none
- Select: text
- Answer:
"""


class ExchangeTests(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint()
        self.file = self.root / ".amber" / "inbox" / "request.json"
        self.questions = self.root / ".amber" / "inbox" / "questions.md"
        write(self.questions, QUESTIONS)
        self.switch(True)

    def switch(self, value):
        data = self.config()
        data["inbox"] = {"requestJson": value}
        self.save_config(data)

    def refresh(self):
        run_cli(["inbox", "status", "--write"], self.root)
        return self.load()

    def load(self):
        return json.loads(read(self.file))

    def fill(self, answers=None, requests=()):
        document = self.load()
        for question in document["questions"]:
            question["answer"] = (answers or {}).get(question["id"], question["answer"])
        document["requests"] = list(requests)
        write(self.file, json.dumps(document))

    def take(self):
        code, out, _ = run_cli(["inbox", "take-requests", "--json"], self.root)
        self.assertEqual(code, 0)
        self.assertEqual(validator.validate_named(json.loads(out), "command-result"), [])
        return json.loads(out)["requestJson"]

    def test_only_when_switched_on(self):
        """[resolve-57][resolve-F4] The file exists only with the switch in amber.json, which is off by default."""
        self.switch(False)
        run_cli(["inbox", "status", "--write"], self.root)
        self.assertFalse(self.file.exists())
        self.switch(True)
        self.refresh()
        self.assertTrue(self.file.is_file())

    def test_fixed_form(self):
        """[resolve-58][data-96] Three types, options with label and suggestion, the accepted answers; git ignores it."""
        write(self.root / ".amber" / ".gitignore", ".state/\n")
        document = self.refresh()
        self.assertEqual(validator.validate_named(document, "request"), [])
        first, second, third = document["questions"]
        self.assertEqual([q["type"] for q in document["questions"]], ["single-choice", "multiple-choice", "text"])
        self.assertEqual(first["options"][0], {"key": "a", "label": "ten percent", "suggested": True})
        self.assertIn("other", first["accepts"])
        self.assertIn("none", second["accepts"])
        self.assertEqual((third["options"], third["accepts"]), ([], ["text", "skip", "drop"]))
        self.assertEqual((first["answer"], first["answerState"], first["error"]), (None, "unanswered", None))
        self.assertIn("inbox/request.json", read(self.root / ".amber" / ".gitignore").split())

    def test_take_over(self):
        """[resolve-59] Answers go to questions.md, wishes become notes, and requests.md is still taken over."""
        self.refresh()
        self.fill({"Q1": {"other": "15 percent"}, "Q2": {"none": True}, "Q3": {"text": "Blue Club"}},
                  [{"text": "Export as PDF", "areas": ["fees"]}])
        requests = self.root / ".amber" / "inbox" / "requests.md"
        write(requests, read(requests) + "\nA wish in Markdown\n")
        result = self.take()
        self.assertEqual((result["answered"], len(result["notes"]), result["problems"]), (["Q1", "Q2", "Q3"], 1, []))
        text = read(self.questions)
        for line in ("- Answer: other: 15 percent", "- Answer: none", "- Answer: Blue Club"):
            self.assertIn(line, text)
        self.assertIn("Export as PDF", read(self.root / result["notes"][0]))
        self.assertIn("source: human", read(self.root / result["notes"][0]))
        self.assertTrue(any("Markdown" in read(p) for p in requests.parent.glob("request-*.md")))
        document = self.load()
        self.assertEqual(document["requests"], [])
        self.assertEqual({q["answerState"] for q in document["questions"]}, {"answered"})
        self.assertEqual(self.take(), {"answered": [], "notes": [], "problems": []})

    def test_invalid_answers_stay_with_an_error(self):
        """[resolve-60] A wrong answer or wish is reported and kept; the others are taken over."""
        self.refresh()
        self.fill({"Q1": {"keys": ["z"]}, "Q2": {"keys": ["a", "b"]}, "Q3": "Blue Club"},
                  [{"text": "x", "areas": ["nowhere"]}, {"text": "Fine"}])
        result = self.take()
        self.assertEqual(result["answered"], ["Q2"])
        self.assertEqual([p["ref"] for p in result["problems"]], ["question:Q1", "question:Q3", "request:1"])
        document = self.load()
        first = document["questions"][0]
        self.assertEqual((first["answer"], first["answerState"]), ({"keys": ["z"]}, "invalid"))
        self.assertIn("unknown option key", first["error"])
        self.assertEqual(len(document["requests"]), 1)
        self.assertIn("nowhere", document["requests"][0]["error"])
        self.fill({"Q1": {"keys": ["a"]}, "Q3": {"text": "Blue Club"}})
        self.assertEqual(self.take()["answered"], ["Q1", "Q3"])
        self.assertIsNone(self.load()["questions"][0]["error"])

    def test_rewrite_keeps_what_was_not_taken_over(self):
        """[resolve-61] A rewrite keeps new answers and wishes; an answer in questions.md wins; a skip can be changed."""
        self.refresh()
        self.fill({"Q1": {"keys": ["b"]}}, [{"text": "Later"}])
        run_cli(["inbox", "add", "--text", "A note"], self.root)
        document = self.refresh()
        self.assertEqual((document["questions"][0]["answer"], document["questions"][0]["answerState"]),
                         ({"keys": ["b"]}, "submitted"))
        self.assertEqual(document["requests"], [{"text": "Later"}])
        run_cli(["inbox", "answer", "Q1", "--select", "a", "Q3", "--skip"], self.root)
        self.fill({"Q1": {"keys": ["b"]}, "Q3": {"text": "Blue Club"}})
        self.assertEqual(self.take()["answered"], ["Q3"])
        self.assertEqual(self.load()["questions"][0]["answer"], {"keys": ["a"]})

    def test_broken_file_is_not_overwritten(self):
        """[resolve-61] A file that is no valid JSON is reported and left alone, because it may hold answers."""
        self.refresh()
        write(self.file, '{"questions": [')
        self.assertIn("not valid JSON", self.take()["problems"][0]["message"])
        run_cli(["inbox", "status", "--write"], self.root)
        self.assertEqual(read(self.file), '{"questions": [')

    def test_it_is_no_inbox_item(self):
        """[resolve-57] The file is neither counted as a note nor archived."""
        self.refresh()
        code, out, _ = run_cli(["inbox", "status", "--json"], self.root)
        self.assertEqual(json.loads(out)["items"], [])
        self.assertEqual(run_cli(["inbox", "archive", "request.json"], self.root)[0], 1)


if __name__ == "__main__":
    unittest.main()
