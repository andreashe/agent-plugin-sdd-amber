"""Answers of a front end: write them into ``.amber/inbox/request.json``, then let the CLI take them over.

The file keeps questions and answers together, so a front end needs only this one document. ``sdd-amber inbox
take-requests`` checks every answer, moves the valid ones to ``questions.md`` and leaves the others with an error text.
"""
from __future__ import annotations

import json
import os
from pathlib import Path


class ExchangeError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def path_of(root) -> Path:
    return Path(root) / ".amber" / "inbox" / "request.json"


def load(root) -> dict:
    try:
        return json.loads(path_of(root).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ExchangeError("request-json-off", "there is no request.json: set inbox.requestJson to true in amber.json")
    except ValueError:
        raise ExchangeError("request-json-invalid", "request.json is not valid JSON")


def fill(root, answers: dict, requests: list) -> None:
    """Put ``{"Q1": {"keys": ["a"]}, ...}`` and new wishes ``[{"text": ..., "areas": [...]}]`` into the file."""
    document = load(root)
    questions = {q["id"]: q for q in document["questions"]}
    unknown = sorted(set(answers) - set(questions))
    if unknown:
        raise ExchangeError("unknown-question", "no such question: %s" % ", ".join(unknown))
    for question_id, answer in answers.items():
        questions[question_id]["answer"] = answer
    document["requests"] += requests
    temporary = path_of(root).with_name(".request.json.tmp")     # replace at once: nobody reads half a file
    temporary.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(str(temporary), str(path_of(root)))
