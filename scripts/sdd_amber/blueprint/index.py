"""``sdd-amber index``: regenerates every ``decisions/index.md`` and the generated block of ``.amber/README.md``.

Generators are *steps*: ``fn(bp) -> {path relative to the project root: new content}``. The built-in steps are
``decisions`` and ``readme``; ``sdd_amber.audit.index`` adds the step ``audit`` (``audit/index.json``,
``audit/index.md``).
"""
from __future__ import annotations

from sdd_amber.platform import locking

from typing import Callable, Dict, List, Tuple

from sdd_amber.blueprint import decisions, rulebook, spec
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf

Step = Callable[[Blueprint], Dict[str, str]]
_STEPS = []  # type: List[Tuple[str, Step]]


def register_step(name: str, function: Step) -> None:
    """Register (or replace) a generator step."""
    for position, (existing, _) in enumerate(_STEPS):
        if existing == name:
            _STEPS[position] = (name, function)
            return
    _STEPS.append((name, function))


def step_decisions(bp: Blueprint) -> Dict[str, str]:
    outputs = {}  # type: Dict[str, str]
    for kind, base, names in (("area", bp.behavior_dir, bp.area_folders), ("layer", bp.layers_dir, bp.layer_folders)):
        for name in names:
            if not (base / name / "decisions").is_dir():
                continue
            records = [d for d in bp.decisions if d.owner == name and d.owner_kind == kind]
            outputs[bp.rel(base / name / "decisions" / "index.md")] = decisions.render_index(records)
    return outputs


def areas_and_layers(bp: Blueprint) -> str:
    """Rendered generated block: areas from ``overview.md``, layers from ``amber.json``."""
    folders = bp.area_folders
    areas = [(row.area, row.description) for row in bp.overview.rows if row.area in folders]
    listed = {name for name, _ in areas}
    areas += [(name, spec.DASH) for name in folders if name not in listed]
    layers = []
    for name in bp.layer_ids:
        item = bp.specs.get(name)
        layers.append((name, spec.purpose_sentence(item) if item and item.purpose else spec.DASH))
    return rulebook.render_generated(areas, layers)


def step_readme(bp: Blueprint) -> Dict[str, str]:
    path = bp.amber / "README.md"
    if not path.is_file():
        return {}
    text = read_text_lf(path)
    if rulebook.generated_block(text) is None:
        return {}
    return {".amber/README.md": rulebook.replace_generated(text, areas_and_layers(bp))}


register_step("decisions", step_decisions)
register_step("readme", step_readme)


def compute_outputs(bp: Blueprint) -> Dict[str, str]:
    """Expected content of every generated file, keyed by path relative to the project root."""
    from sdd_amber.audit import index as _audit_index  # noqa: F401  (registers the step ``audit``)
    outputs = {}  # type: Dict[str, str]
    for _, function in _STEPS:
        outputs.update(function(bp))
    return outputs


def stale_files(bp: Blueprint) -> List[str]:
    """Generated files whose content differs from what ``index`` would write (or that are missing)."""
    stale = []
    for target, expected in compute_outputs(bp).items():
        path = bp.root / target
        if not path.is_file() or read_text_lf(path) != expected:
            stale.append(target)
    return sorted(stale)


def _regenerate_unlocked(bp: Blueprint, dry_run: bool = False) -> List[str]:
    """Write every stale generated file (nothing else). Returns the paths that changed (or would change)."""
    outputs = compute_outputs(bp)
    changed = []
    for target in sorted(outputs):
        path = bp.root / target
        if path.is_file() and read_text_lf(path) == outputs[target]:
            continue
        changed.append(target)
        if not dry_run:
            atomic_write_text(path, outputs[target])
    return changed


def regenerate(bp: Blueprint, dry_run: bool = False) -> List[str]:
    """Write every stale generated file under the blueprint write lock (D00119). Returns the changed paths."""
    if dry_run:
        return _regenerate_unlocked(bp, dry_run)
    with locking.hold(bp.root):
        return _regenerate_unlocked(bp, dry_run)
