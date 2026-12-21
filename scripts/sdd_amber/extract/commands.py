"""Subcommands ``inventory`` and ``history-extract`` (section 8.4, Extract)."""
from __future__ import annotations

import argparse
from typing import Any, Dict, List

from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.extract import history, inventory
from sdd_amber.machine import jsonio

PLAN_REL = ".amber/inbox/extract-plan.md"


def _inventory_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--summary", action="store_true", help="only languages, size and top-level structure; writes nothing")
    parser.add_argument("--mark", nargs=2, metavar=("CHUNK", "STATUS"), default=None,
                        help="set the status of a chunk in the plan: todo, done or failed")
    parser.add_argument("--area", default=None, help="show only the chunks whose likely area is this area")


def _chunk_view(chunk: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": chunk["id"], "area": chunk["area"], "tokens": chunk["tokens"], "status": chunk["status"],
            "hash": chunk["hash"],
            "files": [{"path": m["path"], "lines": m["lines"], "tokens": m["tokens"]} for m in chunk["members"]]}


@command("inventory", help="inventory the repository and write the chunk plan inbox/extract-plan.md",
         configure=_inventory_args, changes=True)
def inventory_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    if args.mark:
        chunk_id, status = args.mark
        if status not in inventory.STATUSES:
            raise CommandError("usage", "the status must be todo, done or failed", exit_code=2)
        try:
            inventory.mark(bp, chunk_id, status)
        except LookupError as exc:
            raise CommandError("unknown-chunk", str(exc), exit_code=1)
        doc = result_document("inventory", [PLAN_REL], chunk=chunk_id, status=status)
        return Outcome(0, "chunk %s is %s" % (chunk_id, status), doc, changed=[PLAN_REL])
    if args.summary:
        info = inventory.summary(bp)
        lines = ["%d files, %d bytes (about %d tokens), chunk size %d tokens; files from %s" % (
            info["files"], info["bytes"], info["tokens"], info["chunkTokens"], info["source"]), "languages:"]
        lines += ["  %s: %d files, %d bytes" % (i["name"], i["files"], i["bytes"]) for i in info["languages"]]
        lines.append("top level:")
        lines += ["  %s: %d files, %d bytes" % (i["path"], i["files"], i["bytes"]) for i in info["structure"]]
        left_out = ", ".join("%s %d" % (k, v) for k, v in info["excluded"].items() if v)
        lines.append("excluded: " + (left_out or "none"))
        return Outcome(0, "\n".join(lines), jsonio.document("inventory", dict(info, summaryOnly=True, chunks=[],
                                                                           plan=None)))
    made = inventory.make_plan(bp)
    chunks = made["chunks"]
    if args.area:
        chunks = [c for c in chunks if c["area"] == args.area]
    counts = {status: sum(1 for c in made["chunks"] if c["status"] == status) for status in inventory.STATUSES}
    body = dict(made["info"])
    body.update({"summaryOnly": False, "excluded": made["excluded"], "plan": PLAN_REL, "counts": counts,
                 "filter": args.area, "chunks": [_chunk_view(c) for c in chunks]})
    lines = ["%d files in %d chunks (%d todo, %d done, %d failed), about %d tokens; plan: %s" % (
        body["files"], len(made["chunks"]), counts["todo"], counts["done"], counts["failed"], body["tokens"], PLAN_REL)]
    for chunk in chunks:
        lines.append("  %s  %s  %d tokens  %s" % (chunk["id"], chunk["status"], chunk["tokens"],
                                                  ", ".join(inventory.member_name(m) for m in chunk["members"][:3])
                                                  + (" ..." if len(chunk["members"]) > 3 else "")))
    return Outcome(0, "\n".join(lines), jsonio.document("inventory", body), changed=[PLAN_REL])


def _history_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--transcript", default=None, help="path of one transcript file (found first)")
    parser.add_argument("--session", default=None, help="session ID: searches */<session-id>.jsonl")


@command("history-extract", help="extract the user's own messages from the session transcripts into .amber/.state/history/",
         configure=_history_args)
def history_extract_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    body = history.extract(bp, args.transcript, args.session)
    doc = jsonio.document("history-extract", body)
    counts = body["counts"]
    skipped = ", ".join("%s %d" % (key, counts[key]) for key in history.SKIP_COUNTERS if counts.get(key)) or "none"
    if body["result"] != "ok":
        return Outcome(3, "history-extract: unverified: %s; extraction continues without this source" % body["reason"], doc)
    text = ("%d user messages from %d transcript(s) (%d records; skipped: %s; unreadable: %d)\n" % (
        body["messages"], len(body["transcripts"]), counts["records"], skipped, counts["unreadable"]))
    text += "\n".join("  " + name for name in body["files"])
    return Outcome(0, text.rstrip("\n"), doc, changed=list(body["files"]))
