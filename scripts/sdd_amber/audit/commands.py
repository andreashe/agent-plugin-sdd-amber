"""Subcommands ``audit new|show|status`` (section 8.4)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

from sdd_amber.audit import events, index as audit_index, lines as wish_lines, status as audit_status, wording
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.machine import get as get_mod, refs
from sdd_amber.platform.fsio import read_text_lf


def _split(value: Optional[str]) -> List[str]:
    return [part for part in (value or "").replace(" ", ",").split(",") if part]


def _new_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--kind", choices=["feature", "feature-change", "baseline", "architecture"], default=None)
    parser.add_argument("--title", default=None)
    parser.add_argument("--rules", default="", help="rule IDs the event adds or changes, comma-separated")
    parser.add_argument("--areas", default="", help="area or layer IDs (default: the owners of the rules)")
    parser.add_argument("--decisions", default="")
    parser.add_argument("--relates", default="", help="event IDs a feature-change relates to")
    parser.add_argument("--comparison", default=None, help="comparison ID (architecture events)")
    parser.add_argument("--source", default="prompt", help="prompt | inbox:<path>[,inbox:<path>...] | extract")
    parser.add_argument("--source-file", action="append", default=[],
                        help="source note(s) for line checks, in the order of the inbox: sources; comma-separated")
    parser.add_argument("--summary", default="")
    parser.add_argument("--reason", default=None)
    parser.add_argument("--reason-basis", default="not-stated", choices=["stated", "derived", "not-stated"])
    parser.add_argument("--requirements-file", default=None)
    parser.add_argument("--readiness-file", default=None)
    parser.add_argument("--assumptions-file", default=None)
    parser.add_argument("--print-lines", action="store_true", help="print the numbered source and exit")


def _path(ctx, name: str) -> Path:
    path = Path(name)
    return path if path.is_absolute() else Path(ctx.cwd) / path


def _read_optional(ctx, name: Optional[str]) -> Optional[str]:
    if name is None:
        return None
    path = _path(ctx, name)
    if not path.is_file():
        raise CommandError("usage", "no such file: %s" % name)
    return read_text_lf(path).strip()


def _load_sources(ctx, tokens: List[str], files: List[str]) -> List[wording.Source]:
    bp = ctx.blueprint
    given = [part for item in files for part in item.split(",") if part.strip()]
    inbox_tokens = [t for t in tokens if t.startswith("inbox:")]
    if given:
        if inbox_tokens and len(given) != len(inbox_tokens):
            raise CommandError("audit-source", "%d inbox source(s) but %d --source-file(s)" % (
                len(inbox_tokens), len(given)), exit_code=1)
        if not inbox_tokens and len(given) > 1:
            raise CommandError("audit-source", "give one --source-file for this source", exit_code=1)
        found = []
        for name in given:
            path = _path(ctx, name.strip())
            if not path.is_file():
                raise CommandError("audit-source", "no such source file: %s" % name, exit_code=1)
            found.append(wording.Source.from_file(path))
        if tokens == ["prompt"]:
            found[0].label = "prompt"
        return found
    if tokens == ["prompt"]:
        draft = bp.root / events.DRAFT_SOURCE
        return [wording.Source.from_file(draft, "prompt")] if draft.is_file() else []
    found = []
    for token in inbox_tokens:
        name = token[6:]
        path = bp.inbox_dir / name
        if name.startswith("archive/") or not path.is_file():
            raise CommandError("audit-source", "give --source-file for %s (the inbox archive is never read by "
                               "scripts)" % token, exit_code=1)
        found.append(wording.Source.from_file(path))
    return found


def _record_lines(bp, sources: List[wording.Source], requirements) -> List[int]:
    """Remember which lines of an inbox note the new requirements name (resolve-62). For a prompt: the content lines
    no requirement names."""
    left = []  # type: List[int]
    for index, source in enumerate(sources):
        named = {req_id: item.origin["lines"] for req_id, item in requirements
                 if item.origin is not None and item.origin["source"] == index}
        if source.label == "prompt":
            covered = {number for numbers in named.values() for number in numbers}
            left = [n for n in wish_lines.content_lines("\n".join(source.lines)) if n not in covered] if covered else []
        elif source.path is not None and source.path.is_file() and \
                source.path.resolve().parent == bp.inbox_dir.resolve() and named:
            wish_lines.record_requirement(bp.root, source.path, named)
    return left


@command("audit new", help="create an audit event: allocates the ID, checks the requirements, writes the index",
         configure=_new_args, changes=True)
def audit_new(ctx, args) -> Outcome:
    bp = ctx.blueprint
    try:
        tokens = events.parse_source(args.source)
        sources = _load_sources(ctx, tokens, args.source_file)
        if args.print_lines:
            if not sources:
                raise CommandError("audit-source", "there is no source to print: write the request to %s or give "
                                   "--source-file" % events.DRAFT_SOURCE, exit_code=1)
            parts = [("== %s ==\n" % s.label if len(sources) > 1 else "") + s.numbered() for s in sources]
            return Outcome(0, "\n".join(parts).rstrip("\n"), result_document(
                "audit new", [], "printed", sources=[{"label": s.label, "lines": len(s.lines)} for s in sources]))
        if not args.kind or not args.title:
            raise CommandError("usage", "--kind and --title are required")
        requirements = None
        if args.requirements_file:
            path = _path(ctx, args.requirements_file)
            if not path.is_file():
                raise CommandError("usage", "no such file: %s" % args.requirements_file)
            try:
                requirements = events.parse_requirements(json.loads(read_text_lf(path)))
            except ValueError as exc:
                if isinstance(exc, events.AuditError):
                    raise
                raise CommandError("audit-requirements", "the requirements file is not valid JSON: %s" % exc,
                                   exit_code=1)
        result = events.create_event(
            bp, args.kind, args.title, source=args.source, areas=_split(args.areas) or None,
            rules=_split(args.rules), decisions=_split(args.decisions), relates=_split(args.relates),
            comparison=args.comparison, summary=args.summary, reason=args.reason, reason_basis=args.reason_basis,
            requirements=requirements, readiness=_read_optional(ctx, args.readiness_file),
            assumptions=_read_optional(ctx, args.assumptions_file), sources=sources)
    except events.AuditError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=2 if exc.code == "usage" else 1)
    ids = ", ".join(result.requirement_ids)
    text = "created %s (%s)" % (result.id, result.rel) + ("\nrequirements: " + ids if ids else "")
    left = _record_lines(bp, sources, list(zip(result.requirement_ids, requirements or [])))
    if left:
        text += "\nlines of the request without a requirement: %s" % ", ".join(map(str, left))
    data = result_document("audit new", result.changed, event=refs.ref_object("event:" + result.id, result.rel),
                           requirements=result.requirement_ids, uncoveredLines=left)
    return Outcome(0, text, data, result.changed)


def _show_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("event", help="event ID, e.g. E00002")


@command("audit show", help="print an event and its computed status", configure=_show_args)
def audit_show(ctx, args) -> Outcome:
    bp = ctx.blueprint
    try:
        item = get_mod.event_item(bp, args.event.upper())
    except get_mod.GetError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
    event = next(e for e in bp.events if e.effective_id == item.data["id"])
    lines = [read_text_lf(event.path).rstrip("\n"), "", "---"]
    if item.data["status"]:
        lines.append("status: " + item.data["status"])
    entries, decision_map = bp.entry_map(), bp.decision_map()
    for requirement in event.reqs:
        lines.append("%s: %s" % (requirement.id, audit_status.requirement_status(entries, decision_map, requirement)))
    return Outcome(0, "\n".join(lines), item.document())


def _status_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--feature", default=None, help="only this feature event")
    parser.add_argument("--open", action="store_true", help="only features that are not done")


@command("audit status", help="features with their computed status and the architecture decisions",
         configure=_status_args)
def audit_status_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    feature = args.feature.upper() if args.feature else None
    document = audit_index.build_index(bp, feature, args.open)
    if feature and not document["features"] and not any(e.effective_id == feature for e in bp.events):
        raise CommandError("unknown-ref", "no event %s" % feature, "event:" + feature, exit_code=1)
    lines = []
    for item in document["features"]:
        done = len([r for r in item["requirements"] if r["status"] in ("done", "covered")])
        lines.append("%s %s [%s] %d/%d requirements done, %d rules" % (
            item["event"], item["title"], item["status"], done, len(item["requirements"]), len(item["rules"])))
    if not feature and not args.open:
        for item in document["architecture"]:
            lines.append("%s %s [architecture %s, winner %s]" % (item["event"], item["title"], item["trigger"],
                                                                 item["winner"] or "-"))
        lines.append("rules without origin: %d" % len(document["rulesWithoutOrigin"]))
    summary = document["summary"]
    lines.append("features: %d (%d done, %d partial, %d planned, %d dropped)" % (
        summary["features"], summary["done"], summary["partial"], summary["planned"], summary["dropped"]))
    return Outcome(0, "\n".join(lines), document)
