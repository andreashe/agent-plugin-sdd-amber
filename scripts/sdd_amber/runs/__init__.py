"""The shared run engine of ``rebuild`` and ``implement`` (sections 5.10.1, 5.12, 8.6, 8.6.1; D00057: area rebuild).

A *run* is a list of steps that the CLI moves through; the model never decides which step is next. The engine
knows nothing about what a step does: the kind-specific packages (:mod:`sdd_amber.rebuild`, later
``sdd_amber.implement``) build the step list and run the gates, and use these modules for everything shared:

* :mod:`.clock`     the current time (replaceable in tests), ISO strings, durations
* :mod:`.phases`    the fixed phase IDs of ``progress.json``
* :mod:`.state`     state file paths, load, save (schema check, ``progress.json`` written on every save)
* :mod:`.engine`    step objects and transitions: start, pass, fail with attempts, block, skip, pause, resume,
                    repair steps, the Stop-hook progress marker
* :mod:`.progress`  the ``progress.json`` document (phases, steps, rules, percent, counts, estimate)
* :mod:`.history`   ``.amber/.state/progress-history.jsonl`` (finished steps of earlier runs)
* :mod:`.live`      read-only views for other blocks: ``status.json`` runs, the SessionStart text, the Stop-hook
                    marker, stalled detection, and :func:`.live.pause_without_progress` for the Stop hook
"""
