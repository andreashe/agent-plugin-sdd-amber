"""The rebuild state machine (section 5.10) on the shared run engine (:mod:`sdd_amber.runs`).

* :mod:`.steps`    the step list from ``rebuild.md`` (labels, phases, agents, model keys, instruction files)
* :mod:`.testing`  test runs and their evaluation for the gates (tags, per-area cases, regressions)
* :mod:`.hashes`   fingerprints (mirrored into ``rebuild-state.json``), ``.lock-tests``
* :mod:`.restore`  restoring the original rule status when a rule is ticked
* :mod:`.gates`    the gate of every step
* :mod:`.verify`   the hard checks of phase 5 and ``inbox/rebuild-report-<date>.md``
* :mod:`.flow`     ``next``, ``advance``, ``status``, ``pause``, ``resume``, ``clean``
* :mod:`.commands` the CLI
"""
