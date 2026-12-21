"""Audit trail logic of the ``resolve`` area (decision D00057).

* :mod:`.wording`  the "no user wording" checks (section 3.14.1, rule 3) and source line numbering
* :mod:`.events`   :func:`~sdd_amber.audit.events.create_event`: the one function that writes an event file
* :mod:`.status`   computed status of rules, requirements and features (section 3.14.1)
* :mod:`.index`    ``audit/index.json`` and ``audit/index.md`` (registered as index step ``audit``)
* :mod:`.commands` the subcommands ``audit new|show|status``
"""
