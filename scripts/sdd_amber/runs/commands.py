"""``phase step``: report the step a skill is in, for ``.amber/progress.json`` (skills without a run state)."""
from __future__ import annotations

import argparse

from sdd_amber.cli.registry import CommandError, Outcome, command, result_document
from sdd_amber.runs import skill_progress


def _step_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("step", help="the step ID the skill starts now, e.g. apply")
    parser.add_argument("--skill", default=None,
                        help="begin the progress of this skill first when none is open (normally preflight does it)")


@command("phase step", help="mark the step a skill starts now in .amber/progress.json (no-op while a run is open)",
         configure=_step_args)
def progress_step(ctx, args) -> Outcome:
    root = ctx.blueprint.root
    if args.skill is not None and args.skill not in skill_progress.SKILLS:
        raise CommandError("usage", "unknown skill %r (one of %s)" % (args.skill, ", ".join(skill_progress.SKILLS)))
    try:
        document = skill_progress.step(root, args.step)
        if document is None and args.skill:
            document = skill_progress.begin(root, args.skill, first=args.step)
    except (OSError, ValueError) as exc:
        raise CommandError("internal-error", str(exc), exit_code=2)
    if document is None:
        return Outcome(0, "progress unchanged (no skill progress open, or a run owns progress.json)",
                       result_document("phase step", [], result="unchanged"))
    return Outcome(0, "progress: %s step %s" % (document["run"]["kind"], args.step),
                   result_document("phase step", [], result="ok"))
