"""Subcommands ``fingerprint``, ``progress``, ``api-diff``, ``golden`` and ``lock-tests`` (section 8.4)."""
from __future__ import annotations

import argparse

from sdd_amber.checks import apidiff, fingerprint, golden, locktests, progress
from sdd_amber.checks.result import CheckResult
from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.machine import jsonio


def _check_outcome(result: CheckResult, changed=None) -> Outcome:
    return Outcome(result.exit_code, result.text(), result.document(), changed=changed)


# --- fingerprint ----------------------------------------------------------------------------------------------

def _fingerprint_args(parser: argparse.ArgumentParser) -> None:
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--store", metavar="AREA", help="store the hashes of the test files of this area")
    mode.add_argument("--store-protected", action="store_true",
                      help="store the hashes of rebuild.protectedPaths and of the test-related amber.json keys")
    mode.add_argument("--verify", action="store_true", help="compare everything stored with the files now")
    parser.add_argument("--area", default=None, help="with --verify: only this area")


@command("fingerprint", help="store (--store <area>) and verify (--verify) hashes of test and protected files",
         configure=_fingerprint_args)
def fingerprint_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    state = ".amber/.state/fingerprints.json"
    try:
        if args.store:
            info = fingerprint.store(bp, args.store)
            doc = result_document("fingerprint", [state], area=info["area"], files=info["files"])
            return Outcome(0, "stored %d test file hashes for %s" % (len(info["files"]), args.store), doc, changed=[state])
        if args.store_protected:
            info = fingerprint.store_protected(bp)
            doc = result_document("fingerprint", [state], files=info["files"])
            return Outcome(0, "stored hashes of %d protected files and the test settings" % len(info["files"]), doc,
                           changed=[state])
    except fingerprint.FingerprintError as exc:
        raise CommandError(exc.code, exc.message, exc.ref, exit_code=1)
    return _check_outcome(fingerprint.verify(bp, args.area))


# --- progress -------------------------------------------------------------------------------------------------

def _progress_args(parser: argparse.ArgumentParser) -> None:
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--generate", action="store_true", help="only (re)generate the checklist, keeping ticks")
    mode.add_argument("--verify", action="store_true", help="fail when a test item is unticked (runs no tests)")


@command("progress", help="generate, update and verify .amber/rebuild-progress.md (ticks only on passing tagged tests)",
         configure=_progress_args)
def progress_command(ctx, args) -> Outcome:
    bp = ctx.blueprint
    path = ".amber/rebuild-progress.md"
    if args.verify:
        return _check_outcome(progress.verify(bp))
    info = {}
    changed = []
    rebuild = progress.read_rebuild_md(bp.root)
    if args.generate or not progress.progress_path(bp.root).is_file():
        info = progress.generate(bp, rebuild["buildOrder"] if rebuild["found"] else None,
                                 rebuild["keepLayers"] if rebuild["found"] else None)
        changed.append(path)
    if args.generate:
        doc = result_document("progress", changed, items=info["items"], ticked=info["ticked"])
        return Outcome(0, "wrote %s: %d items, %d ticked" % (path, info["items"], info["ticked"]), doc, changed=changed)
    update = progress.tick(bp)
    if update["ticked"] or update["unticked"]:
        changed.append(path)
    if update["unverified"]:
        result = CheckResult("progress")
        result.reason = update["unverified"]
    else:
        result = progress.verify(bp)
    result.extra.update({"newlyTicked": update["ticked"], "unticked": update["unticked"]})
    return _check_outcome(result, sorted(set(changed)))


# --- api-diff and golden --------------------------------------------------------------------------------------

@command("api-diff", help="compare behavior/api/openapi.json with the document printed by apiExportCommand")
def api_diff_command(ctx, args) -> Outcome:
    return _check_outcome(apidiff.run(ctx.blueprint))


def _golden_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--area", default=None, help="only the cases of this area")
    parser.add_argument("--case", default=None, help="only the case with this name")


@command("golden", help="run every golden case through goldenCommand and compare with the expected file",
         configure=_golden_args)
def golden_command(ctx, args) -> Outcome:
    return _check_outcome(golden.run(ctx.blueprint, args.area, args.case))


# --- lock-tests -----------------------------------------------------------------------------------------------

def _lock_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("state", choices=["on", "off"])


@command("lock-tests", help="on|off: create or remove .amber/.lock-tests (manual test protection)",
         configure=_lock_args)
def lock_tests_command(ctx, args) -> Outcome:
    path = ".amber/.lock-tests"
    try:
        info = locktests.lock_on(ctx.root) if args.state == "on" else locktests.lock_off(ctx.root)
    except locktests.LockError as exc:
        raise CommandError(exc.code, exc.message, exit_code=1)
    changed = [path] if info.get("created") or info.get("removed") else []
    text = "test protection is %s" % info["state"] + ("" if changed else " (unchanged)")
    return Outcome(0, text, result_document("lock-tests", changed, state=info["state"]), changed=changed)
