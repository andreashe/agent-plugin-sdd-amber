"""Score files, weighted scores, agreement and tie-breaks (section 6.2.2, "Decision, computed by the CLI").

**Cited names** (D00070). Evidence must name concrete parts of the variant it scores. The CLI checks:

1. every backticked token (`` `FeeCalculator` ``, also `` `BillingExport -> FeeCalculator` `` split at arrows,
   commas, slashes and "and") must be a component, interface, external dependency or layer of that variant
   (rule, decision, scenario and criterion IDs are allowed too);
2. every identifier written in PascalCase (``FeeCalculator``, ``MemberStore``) that is a name of *any* variant of
   the comparison must be a name of the scored variant (a judge mixing up variants is the error this catches;
   ordinary capitalised words are not names and are ignored);
3. the evidence must name at least one component, interface, external dependency or layer of the variant.

A file that breaks one of these, the schema, the expected order or the metric rule (K5, K6, K8 more than one
point away from the anchor in ``metrics.json``) is rejected as a whole.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sdd_amber.arch.state import CRITERIA
from sdd_amber.arch.variants import Variant
from sdd_amber.blueprint.spec import RULE_ID_RE
from sdd_amber.machine.validator import validate_named

METRIC_CRITERIA = ("K5", "K6", "K8")
_BACKTICK = re.compile(r"`([^`]+)`")
_PASCAL = re.compile(r"(?<![A-Za-z0-9_])[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+(?![A-Za-z0-9_])")
_SPLIT = re.compile(r"\s*(?:->|\u2192|<-|=>|,|/|\+|\band\b|\bvia\b)\s*")
_ALLOWED_TOKEN = re.compile(r"^(D\d{5,}|S\d+|K[1-8]|A\d{5,})$")
_PUNCT = "()[]{}.:;!?\"' "


def _mentions(text: str, name: str) -> bool:
    return re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(name), text) is not None


def cited_name_problems(evidence: str, variant: Variant, all_names: Sequence[str]) -> List[str]:
    """Problems of one evidence text (empty list: fine)."""
    known = set(variant.known_names())
    problems = []
    for token in _BACKTICK.findall(evidence):
        token = token.strip()
        if token in known:
            continue
        pieces = [p.strip(_PUNCT) for p in _SPLIT.split(token) if p.strip(_PUNCT)]
        for piece in pieces:
            if piece in known or RULE_ID_RE.fullmatch(piece) or _ALLOWED_TOKEN.match(piece):
                continue
            problems.append("cites `%s`, which is not a name in variant %s" % (piece, variant.id))
    foreign = set(all_names) - known
    for word in sorted(set(_PASCAL.findall(evidence))):
        if word in foreign:
            problems.append("cites %s, which is a name of another variant, not of variant %s" % (word, variant.id))
    if not any(_mentions(evidence, name) for name in known):
        problems.append("names no component, interface or dependency of variant %s" % variant.id)
    return problems


def validate_file(data: Any, number: int, expected_order: List[str], variants: Dict[str, Variant],
                  metrics: Dict[str, Any]) -> List[str]:
    """All problems of ``scores-<number>.json`` (empty list: accepted)."""
    problems = ["schema: " + issue for issue in validate_named(data, "scores")]
    if problems:
        return problems
    if data["pass"] != number:
        problems.append("pass is %s, expected %d" % (data["pass"], number))
    if list(data["order"]) != list(expected_order):
        problems.append("order is %s, expected %s" % (", ".join(data["order"]), ", ".join(expected_order)))
    scored = sorted(data["variants"])
    if scored != sorted(variants):
        problems.append("scores variants %s, expected exactly %s" % (", ".join(scored) or "none",
                                                                     ", ".join(sorted(variants))))
    all_names = []  # type: List[str]
    for variant in variants.values():
        all_names.extend(variant.known_names())
    for letter in sorted(data["variants"]):
        variant = variants.get(letter)
        if variant is None:
            continue
        anchors = (metrics.get(letter) or {}).get("anchors") or {}
        for criterion, _, title in CRITERIA:
            item = data["variants"][letter][criterion]
            evidence = item["evidence"].strip()
            where = "%s %s" % (letter, criterion)
            if not evidence:
                problems.append("%s: evidence is empty" % where)
                continue
            problems.extend("%s: %s" % (where, p) for p in cited_name_problems(evidence, variant, all_names))
            anchor = anchors.get(criterion)
            if criterion in METRIC_CRITERIA and anchor is not None and abs(item["score"] - anchor) > 1:
                problems.append("%s: score %d is more than one point away from the metric anchor %d (%s follows "
                                "metrics.json)" % (where, item["score"], anchor, title))
    violations = data.get("constraintViolations") or {}
    for letter, evidence in sorted(violations.items()):
        if letter not in variants:
            problems.append("constraintViolations names %s, which is not a judged variant" % letter)
        elif not str(evidence).strip():
            problems.append("constraintViolations %s: evidence is empty" % letter)
    return problems


# --- computation ----------------------------------------------------------------------------------------------

def weighted(scores: Dict[str, Any], weights: Dict[str, int]) -> float:
    """Σ(weight × score) ÷ Σ(weights), rounded to four decimals."""
    total = sum(weights.values())
    value = sum(weights[c] * scores[c]["score"] for c, _, _ in CRITERIA) / float(total)
    return round(value, 4)


def _clean(entry: Dict[str, Any]) -> bool:
    return not entry.get("cycles") and not entry.get("layerViolations")


def tie_break(candidates: Sequence[str], metrics: Dict[str, Any]) -> Tuple[str, str]:
    """Pick one of several tied variants (D00071). Returns ``(winner, rule)``; the rules in order: ``structure`` (no
    cycles and no layer violations), ``build-effort`` (fewer new components and interfaces),
    ``scenario-average`` (lower average scenario count), ``variant-a`` (variant a, else the first letter)."""
    remaining = sorted(candidates)
    if len(remaining) == 1:
        return remaining[0], "none"
    steps = (
        ("structure", lambda v: 0 if _clean(metrics[v]) else 1),
        ("build-effort", lambda v: metrics[v].get("newComponents", 0) + metrics[v].get("newInterfaces", 0)),
        ("scenario-average", lambda v: metrics[v].get("scenarioAverage")
         if metrics[v].get("scenarioAverage") is not None else float("inf")),
    )
    for rule, key in steps:
        best = min(key(v) for v in remaining)
        narrowed = [v for v in remaining if key(v) == best]
        if len(narrowed) < len(remaining):
            remaining = narrowed
            if len(remaining) == 1:
                return remaining[0], rule
    return ("a" if "a" in remaining else remaining[0]), "variant-a"


def pass_winner(values: Dict[str, float], metrics: Dict[str, Any]) -> str:
    best = max(values.values())
    return tie_break([v for v, score in values.items() if score == best], metrics)[0]


def decide(pass_scores: Dict[int, Dict[str, Any]], weights: Dict[str, int], metrics: Dict[str, Any],
           margin: float, violations: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """The decision from the accepted score files.

    ``pass_scores``: pass number -> the ``variants`` object of its score file. Returns the ``scoring`` object of
    the state (``thirdPassNeeded`` true: passes 1 and 2 disagree and there is no pass 3 yet).
    """
    violations = dict(violations or {})
    letters = sorted(next(iter(pass_scores.values())).keys()) if pass_scores else []
    eligible = [v for v in letters if v not in violations]
    passes = {}  # type: Dict[str, Any]
    for number in sorted(pass_scores):
        values = {v: weighted(pass_scores[number][v], weights) for v in letters}
        winner = pass_winner({v: values[v] for v in eligible}, metrics) if eligible else None
        passes[str(number)] = {"weighted": values, "winner": winner}
    winners = [passes[str(n)]["winner"] for n in (1, 2) if str(n) in passes]
    agreed = len(winners) == 2 and winners[0] == winners[1]
    result = {"weights": dict(weights), "tieMargin": margin, "passes": passes, "agreed": agreed,
              "thirdPassNeeded": False, "final": {}, "ranking": [], "winner": None,
              "tieBreak": {"rule": "none", "candidates": []},
              "constraintViolations": violations}  # type: Dict[str, Any]
    if not agreed and "3" not in passes and eligible:
        result["thirdPassNeeded"] = True
        return result
    for v in letters:
        values = [pass_scores[n][v] for n in sorted(pass_scores)]
        raw = sum(sum(weights[c] * s[c]["score"] for c, _, _ in CRITERIA) / float(sum(weights.values()))
                  for s in values) / float(len(values))
        result["final"][v] = round(raw, 4)
    result["ranking"] = sorted(letters, key=lambda v: (-result["final"][v], v))
    if not eligible:
        return result
    best = max(result["final"][v] for v in eligible)
    tied = [v for v in eligible if result["final"][v] == best or round(best - result["final"][v], 4) < margin]
    winner, rule = tie_break(tied, metrics)
    result["winner"] = winner
    result["tieBreak"] = {"rule": rule, "candidates": sorted(tied) if len(tied) > 1 else []}
    return result
