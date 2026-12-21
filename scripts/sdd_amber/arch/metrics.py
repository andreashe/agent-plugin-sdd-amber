"""Structural metrics, knock-out K1 and the metric anchors for K5, K6 and K8 (section 6.2.2).

The anchors (D00069) turn the metrics into the score a judge is expected to give (the judge may deviate by one point):

* K5 dependency structure: a cycle or three or more layer violations -> 1; one or two violations -> 3; none -> 5.
* K6 change effort (average touched components per scenario): <= 1 -> 5, <= 1.5 -> 4, <= 3 -> 3, <= 4 -> 2,
  more -> 1.
* K8 build effort (new components + new interfaces): <= 2 -> 5, <= 4 -> 4, <= 7 -> 3, <= 10 -> 2, more -> 1.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sdd_amber.arch.variants import Variant


def find_cycles(nodes: List[str], edges: List[Any]) -> List[List[str]]:
    """Dependency cycles as the sorted component lists of the strongly connected components (Tarjan); a
    component that depends on itself is a cycle of one. Deterministic order."""
    graph = {node: [] for node in nodes}  # type: Dict[str, List[str]]
    loops = set()
    for start, end in edges:
        if start in graph and end in graph:
            if end not in graph[start]:
                graph[start].append(end)
            if start == end:
                loops.add(start)
    index_of, low, stack, on_stack = {}, {}, [], set()  # type: ignore[var-annotated]
    found = []  # type: List[List[str]]
    counter = [0]

    def visit(node: str) -> None:
        # iterative Tarjan to stay safe for larger graphs
        work = [(node, 0)]
        index_of[node] = low[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        while work:
            current, position = work[-1]
            targets = sorted(graph[current])
            if position < len(targets):
                work[-1] = (current, position + 1)
                target = targets[position]
                if target not in index_of:
                    index_of[target] = low[target] = counter[0]
                    counter[0] += 1
                    stack.append(target)
                    on_stack.add(target)
                    work.append((target, 0))
                elif target in on_stack:
                    low[current] = min(low[current], index_of[target])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[current])
            if low[current] == index_of[current]:
                group = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    group.append(member)
                    if member == current:
                        break
                if len(group) > 1 or current in loops:
                    found.append(sorted(group))

    for node in sorted(graph):
        if node not in index_of:
            visit(node)
    return sorted(found)


def layer_violations(variant: Variant) -> List[Dict[str, str]]:
    """Dependencies that point upward (layers are ordered from top to bottom)."""
    layers = [str(layer) for layer in variant.data.get("layers") or []]
    position = {name: index for index, name in enumerate(layers)}
    layer_of = {c["name"]: c["layer"] for c in variant.components}
    found = []
    for dependency in variant.dependencies:
        source = position.get(layer_of.get(dependency["from"], ""))
        target = position.get(layer_of.get(dependency["to"], ""))
        if source is not None and target is not None and target < source:
            found.append({"from": dependency["from"], "to": dependency["to"],
                          "fromLayer": layer_of[dependency["from"]], "toLayer": layer_of[dependency["to"]]})
    return found


def uncovered(variant: Variant, rules_in_scope: List[str]) -> List[str]:
    """K1: rules and fixed requirements in scope that no component is assigned to."""
    covered = set()
    for component in variant.components:
        covered.update(component["rules"])
    return [rule_id for rule_id in rules_in_scope if rule_id not in covered]


def anchor_k5(cycles: List[List[str]], violations: List[Any]) -> int:
    if cycles or len(violations) >= 3:
        return 1
    return 3 if violations else 5


def anchor_k6(average: Optional[float]) -> int:
    if average is None:
        return 3
    for limit, score in ((1.0, 5), (1.5, 4), (3.0, 3), (4.0, 2)):
        if average <= limit:
            return score
    return 1


def anchor_k8(new_items: int) -> int:
    for limit, score in ((2, 5), (4, 4), (7, 3), (10, 2)):
        if new_items <= limit:
            return score
    return 1


def measure(variant: Variant, rules_in_scope: List[str]) -> Dict[str, Any]:
    """The metrics of one valid variant (the ``metrics.json`` entry without ``excluded``)."""
    names = variant.component_names()
    fan_in = {name: 0 for name in names}
    fan_out = {name: 0 for name in names}
    for dependency in variant.dependencies:
        fan_out[dependency["from"]] = fan_out.get(dependency["from"], 0) + 1
        fan_in[dependency["to"]] = fan_in.get(dependency["to"], 0) + 1
    cycles = find_cycles(names, [(d["from"], d["to"]) for d in variant.dependencies])
    violations = layer_violations(variant)
    scenarios = {}  # type: Dict[str, int]
    for scenario in variant.data.get("scenarios") or []:
        scenarios[scenario["id"]] = len(set(scenario["touches"]))
    average = round(sum(scenarios.values()) / float(len(scenarios)), 4) if scenarios else None
    new_components = len([c for c in variant.components if c.get("new")])
    new_interfaces = len([i for i in variant.interfaces if i.get("new")])
    ratio = round(len(names) / float(len(rules_in_scope)), 4) if rules_in_scope else None
    return {
        "title": variant.title, "components": len(names), "interfaces": len(variant.interfaces),
        "dependencies": len(variant.dependencies), "fanIn": fan_in, "fanOut": fan_out,
        "maxFanIn": max(fan_in.values() or [0]), "maxFanOut": max(fan_out.values() or [0]),
        "newComponents": new_components, "newInterfaces": new_interfaces,
        "buildEffort": new_components + new_interfaces, "cycles": cycles, "layerViolations": violations,
        "scenarios": scenarios, "scenarioAverage": average, "componentsPerRule": ratio,
        "anchors": {"K5": anchor_k5(cycles, violations), "K6": anchor_k6(average),
                    "K8": anchor_k8(new_components + new_interfaces)}}


def empty_entry(variant: Variant) -> Dict[str, Any]:
    """The metrics entry of an invalid variant (all counts 0)."""
    return {"title": variant.title, "components": 0, "interfaces": 0, "dependencies": 0, "fanIn": {}, "fanOut": {},
            "maxFanIn": 0, "maxFanOut": 0, "newComponents": 0, "newInterfaces": 0, "buildEffort": 0, "cycles": [],
            "layerViolations": [], "scenarios": {}, "scenarioAverage": None, "componentsPerRule": None,
            "anchors": None}
