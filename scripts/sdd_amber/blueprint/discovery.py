"""Finding the blueprint (section 3.0): the nearest directory that contains ``.amber/amber.json``."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Union

AMBER_DIR = ".amber"
CONFIG_NAME = "amber.json"


def _walk_up(start: Union[str, Path]):
    current = Path(os.path.abspath(str(start)))
    while True:
        yield current
        if current.parent == current:
            return
        current = current.parent


def find_root(start: Union[str, Path]) -> Optional[Path]:
    """Nearest directory (``start`` and its parents) containing ``.amber/amber.json``, else ``None``."""
    for directory in _walk_up(start):
        if (directory / AMBER_DIR / CONFIG_NAME).is_file():
            return directory
    return None


def find_amber_folder_root(start: Union[str, Path]) -> Optional[Path]:
    """Like :func:`find_root`, but a bare ``.amber/`` folder (broken: no ``amber.json``) also counts.

    Used by ``validate`` and ``init-blueprint --repair`` so that a missing ``amber.json`` can be reported.
    """
    root = find_root(start)
    if root is not None:
        return root
    for directory in _walk_up(start):
        if (directory / AMBER_DIR).is_dir():
            return directory
    return None
