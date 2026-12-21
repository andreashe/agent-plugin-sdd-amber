"""Architecture comparison (sections 5.11 and 6.2.2): ``arch new|metrics|score|record|status``.

Modules:

* :mod:`.state`    comparison folders, IDs, ``state.json``, models, the next action for the skill;
* :mod:`.brief`    parsing ``brief.md`` (rules in scope, constraints, change scenarios);
* :mod:`.variants` loading and validating ``variant-<x>.json`` (schema + semantic checks);
* :mod:`.metrics`  structural metrics, knock-out K1, metric anchors for K5/K6/K8;
* :mod:`.scoring`  score-file validation (cited names, anchors), weighted scores, agreement, tie-breaks;
* :mod:`.record`   ``result.md``, the decision record and the ``architecture`` audit event;
* :mod:`.flow`     the steps as library functions (used by the CLI and by the rebuild's phase 1).
"""
