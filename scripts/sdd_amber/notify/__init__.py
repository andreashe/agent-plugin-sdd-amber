"""``notify``: deliver the generated documents to other systems when they change (area ``notify``, D00132).

* :mod:`.config`     the targets of ``amber.json``: checks, conditions, ``${NAME}`` values
* :mod:`.session`    ``.amber/runtime-session-id``
* :mod:`.documents`  the document kinds and what changed since the last delivery
* :mod:`.publish`    who gets what, retries, the local delivery record
* :mod:`.sqs`, :mod:`.kinesis`, :mod:`.mq`, :mod:`.rest`  one sender per kind of target
* :mod:`.aws`        access and request signatures; :mod:`.web` one HTTP call

This is the only package that may open a network connection (tech-20). It uses the standard library only (tech-F1).
"""
