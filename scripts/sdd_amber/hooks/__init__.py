"""The four hooks of the plugin (section 6) and their shared helpers.

* ``dispatch``       entry point of ``sdd-amber hook <name>``: reads the hook input, finds the blueprint, runs a hook
* ``common``         input, blueprint discovery, switches, output limit, edit-log file
* ``session_start``  one-line context at session start (6.6)
* ``post_edit``      edit log, inbox status, lint on edit (6.4)
* ``stop``           "did the blueprint keep up?" (6.3)
* ``pre_tool``       the guard (6.5); a stub that prints nothing until the guard block replaces it

Rules for every hook (6.1): never exit with code 2, never call a model or the network, no git write operation,
write only below ``.amber/.state/`` (the formatter of the lint step changes the edited file). Keep imports light:
a hook runs on every tool call.
"""
