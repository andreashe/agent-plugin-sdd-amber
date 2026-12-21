"""Shared test helpers: temporary projects with unusual paths, spec writers, CLI runner."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdd_amber.blueprint import config as cfg  # noqa: E402
from sdd_amber.cli import main as cli_main  # noqa: E402
from sdd_amber.init import create, refblocks  # noqa: E402

DASH = "\u2014"
RULE_HEADER = "| ID | Rule | Status | Since | Verify | Decision |\n|---|---|---|---|---|---|\n"
FIXED_HEADER = "| ID | Requirement | Status | Since | Verify | Source |\n|---|---|---|---|---|---|\n"
RATIONALE_HEADER = "| Rules | Reason | Basis | Origin |\n|---|---|---|---|\n"


def rule(rule_id, text="A rule.", status="planned", since=None, verify="test", decision=DASH):
    """One rule row as a dict."""
    if since is None:
        since = DASH if status == "planned" else "unreleased"
    return {"id": rule_id, "text": text, "status": status, "since": since, "verify": verify, "decision": decision}


def spec_text(spec_id, rules=(), fixed=(), rationale=(), kind="area", purpose="Test purpose.", extra_lines=0,
              marker=True, title=None):
    """Render a complete spec.md. ``rationale`` rows are ``(rules, reason, basis, origin)``."""
    out = ["# %s" % (title or spec_id.capitalize()), ""]
    if marker:
        out += ["<!-- amber:%s id=%s -->" % (kind, spec_id), ""]
    out += ["## Purpose", purpose, "", "## Rules"]
    rows = RULE_HEADER
    for item in rules:
        text = item["text"].replace("|", "\\|")
        if item["status"] == "removed":
            text = "~~%s~~" % text
        rows += "| %s | %s | %s | %s | %s | %s |\n" % (item["id"], text, item["status"], item["since"], item["verify"],
                                                       item["decision"])
    out += rows.rstrip("\n").split("\n") + [""]
    if kind == "layer":
        out += ["## Current tools (replaceable)", "None.", ""]
    out += ["## Fixed requirements", "Explicitly demanded by the user. A rebuild must keep these EXACTLY.", ""]
    rows = FIXED_HEADER
    for item in fixed:
        rows += "| %s | %s | %s | %s | %s | %s |\n" % (item["id"], item["text"], item["status"], item["since"],
                                                       item["verify"], item.get("source", "test source"))
    out += rows.rstrip("\n").split("\n") + [""]
    out += ["## Rationale", "Why the rules exist.", ""]
    rows = RATIONALE_HEADER
    for rules_cell, reason, basis, origin in rationale:
        rows += "| %s | %s | %s | %s |\n" % (rules_cell, reason, basis, origin)
    out += rows.rstrip("\n").split("\n") + ["", "## Out of scope", "None.", "", "## Open points", "None."]
    out += ["filler"] * extra_lines
    return "\n".join(out) + "\n"


def decision_text(decision_id, title="A choice", status="accepted", version="unreleased", origin="ai",
                  supersedes=DASH, rules=DASH, date="2026-12-21", sections=True):
    body = ("\n## Context\nWhy.\n\n## Decision\nWhat.\n\n## Consequences\nSo.\n\n## Alternatives considered\n- None.\n"
            if sections else "\n")
    return ("# %s \u2013 %s\n\n- Status: %s\n- Date: %s\n- Version: %s\n- Origin: %s\n- Supersedes: %s\n- Rules: %s\n%s"
            % (decision_id, title, status, date, version, origin, supersedes, rules, body))


def write(path, text, newline="\n"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path), "wb") as handle:
        handle.write(text.replace("\n", newline).encode("utf-8"))
    return path


def read(path):
    with open(str(path), "rb") as handle:
        return handle.read().decode("utf-8").replace("\r\n", "\n")


def run_cli(args, cwd):
    """Run the CLI in-process. Returns ``(exit code, stdout, stderr)``."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli_main(list(args), cwd=Path(cwd))
    return code, out.getvalue(), err.getvalue()


class ProjectTestCase(unittest.TestCase):
    """Each test gets ``self.tmp`` (path with spaces and non-ASCII characters) and ``self.root`` (a project)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sdd amber \u00e4\u00f6 test "))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.root = self.tmp / "my proj \u00fc"
        self.root.mkdir()

    def make_blueprint(self, areas=("fees",), blocks=True, name="Test project"):
        create.init_blueprint(self.root, name, "Test project for the unit tests.")
        for area in areas:
            create.add_area(__import__("sdd_amber.blueprint.model", fromlist=["Blueprint"]).Blueprint(self.root), area,
                            "%s things." % area, "%s, test" % area)
        if blocks:
            refblocks.write_reference_blocks(self.root)
        return self.root

    def spec_path(self, area):
        base = "behavior" if (self.root / ".amber" / "behavior" / area).is_dir() else "layers"
        return self.root / ".amber" / base / area / "spec.md"

    def set_spec(self, area, **kwargs):
        path = self.spec_path(area)
        kind = "layer" if "layers" in path.parts else "area"
        write(path, spec_text(area, kind=kind, **kwargs))
        return path

    def write_decision(self, area, decision_id, slug="a-choice", **kwargs):
        base = "behavior" if (self.root / ".amber" / "behavior" / area).is_dir() else "layers"
        path = self.root / ".amber" / base / area / "decisions" / ("%s-%s.md" % (decision_id, slug))
        write(path, decision_text(decision_id, **kwargs))
        return path

    def reindex(self):
        code, _, _ = run_cli(["index"], self.root)
        return code

    def config(self):
        data, error = cfg.read_config(self.root)
        self.assertIsNone(error)
        return data

    def save_config(self, data):
        cfg.write_config(self.root, data)

    def validate_codes(self):
        code, out, _ = run_cli(["validate", "--json"], self.root)
        import json
        doc = json.loads(out)
        return code, [i["code"] for i in doc["errors"]], [i["code"] for i in doc["warnings"]], doc
