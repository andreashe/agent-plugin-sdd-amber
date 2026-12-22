"""Carry a blueprint into a new project and prepare a rebuild there (area ``rebuild-config``).

* :mod:`.model`          parse and render ``rebuild.md``; JSON form (``rebuild-config.schema.json``)
* :mod:`.aspects`        what a rebuild may change: language, framework, layers; ``choices.md``
* :mod:`.preconditions`  build order, shortcuts, rules that cannot be verified mechanically
* :mod:`.export`         ``rebuild export``: the folder ``.amber/rebuild/export/``
* :mod:`.importer`       ``rebuild import``: the folder ``.amber/rebuild/import/`` -> a prepared project
* :mod:`.commands`       the subcommands ``rebuild config``, ``rebuild export``, ``rebuild import``
"""
