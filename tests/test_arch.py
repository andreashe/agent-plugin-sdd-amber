"""Architecture comparison: ``arch new|metrics|score|record|status`` (sections 5.11, 6.2.2)."""
import copy
import json
import unittest

from helpers import ProjectTestCase, read, rule, run_cli, write

from sdd_amber.arch import flow, metrics as metrics_mod, scoring, state as st
from sdd_amber.arch.variants import Variant
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.machine import validator

DASH = "\u2014"
CRITERIA = ("K2", "K3", "K4", "K5", "K6", "K7", "K8")

BRIEF = """# {id} \u2013 Fee storage

- Areas: fees, members
- Trigger: T2
- Date: 2026-12-21

## Problem
Fees must be stored for several clubs.

## Rules in scope
Every non-removed rule and fixed requirement that a variant must cover.
- fees-1 \u2013 A child pays 30 EUR per year.
- fees-2 \u2013 Families get 20% off.
- members-1 \u2013 A family shares a billing address.

## Constraints
None.

## Change scenarios
| ID | Scenario |
|---|---|
| S1 | A new fee type. |
| S2 | A new family rule. |
| S3 | A new export format. |
"""


def component(name, layer, rules=(), new=True):
    return {"name": name, "responsibility": "Does %s things." % name, "rules": list(rules), "layer": layer, "new": new}


def variant_a():
    """Clean layered variant: 3 components, 2 interfaces, no cycles, no violations."""
    return {
        "id": "a", "title": "Layered services", "summary": "Plain layers.",
        "components": [component("BillingExport", "application", new=False),
                       component("FeeCalculator", "domain", ["fees-1", "fees-2"]),
                       component("MemberStore", "infrastructure", ["members-1"])],
        "interfaces": [{"name": "FeeQuery", "provider": "FeeCalculator", "kind": "call", "new": True},
                       {"name": "MemberQuery", "provider": "MemberStore", "kind": "call", "new": False}],
        "dependencies": [{"from": "BillingExport", "to": "FeeCalculator", "via": "FeeQuery", "kind": "sync"},
                         {"from": "FeeCalculator", "to": "MemberStore", "via": "MemberQuery", "kind": "sync"}],
        "layers": ["ui", "application", "domain", "infrastructure"],
        "externalDependencies": [{"name": "PostgreSQL", "purpose": "storage", "new": True}],
        "dataChanges": "None.",
        "scenarios": [{"id": "S1", "touches": ["FeeCalculator"]},
                      {"id": "S2", "touches": ["FeeCalculator", "MemberStore"]},
                      {"id": "S3", "touches": ["BillingExport"]}],
        "testStrategy": "Each component through its interface.", "risks": ["None."]}


def variant_b():
    """Events variant with a cycle (FeeHub <-> MemberHub) and one upward dependency."""
    return {
        "id": "b", "title": "Event hubs", "summary": "Hubs talk through events.",
        "components": [component("FeeHub", "domain", ["fees-1", "fees-2"]),
                       component("MemberHub", "domain", ["members-1"]),
                       component("ExportJob", "infrastructure")],
        "interfaces": [{"name": "FeeEvents", "provider": "FeeHub", "kind": "event", "new": True}],
        "dependencies": [{"from": "FeeHub", "to": "MemberHub", "kind": "async"},
                         {"from": "MemberHub", "to": "FeeHub", "via": "FeeEvents", "kind": "async"},
                         {"from": "FeeHub", "to": "ExportJob", "kind": "sync"}],
        "layers": ["domain", "infrastructure"],
        "scenarios": [{"id": "S1", "touches": ["FeeHub", "MemberHub"]},
                      {"id": "S2", "touches": ["FeeHub", "MemberHub", "ExportJob"]},
                      {"id": "S3", "touches": ["ExportJob"]}],
        "testStrategy": "Hubs with fake events.", "risks": ["Event ordering."]}


def variant_c():
    return {
        "id": "c", "title": "One module", "summary": "Everything in one module.",
        "components": [component("ClubCore", "domain", ["fees-1", "fees-2", "members-1"])],
        "interfaces": [], "dependencies": [], "layers": ["domain"],
        "scenarios": [{"id": "S1", "touches": ["ClubCore"]}, {"id": "S2", "touches": ["ClubCore"]},
                      {"id": "S3", "touches": ["ClubCore"]}],
        "testStrategy": "Module tests.", "risks": ["Grows large."]}


def first_name(data):
    return data["components"][0]["name"]


class ArchBase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint(areas=("fees", "members"))
        self.set_spec("fees", rules=[rule("fees-1", "A child pays 30 EUR per year."),
                                     rule("fees-2", "Families get 20% off."),
                                     rule("fees-3", "Old rule.", status="removed", decision="D00001")])
        self.set_spec("members", rules=[rule("members-1", "A family shares a billing address.")])
        self.write_decision("tech", "D00001", "old-storage", title="Store fees in files")
        self.reindex()

    # -- helpers -----------------------------------------------------------------------------------------
    def cli(self, *args):
        code, out, err = run_cli(list(args) + ["--json"], self.root)
        return code, json.loads(out) if out.strip() else None, err

    def new(self, *extra, topic="Fee storage"):
        code, doc, err = self.cli("arch", "new", "--topic", topic, "--areas", "fees,members",
                                  "--rules", "fees-1,members-1", "--trigger", "T2", *extra)
        self.assertEqual(code, 0, (doc, err))
        return doc

    def folder(self, cid="A00001"):
        return self.root / ".amber" / "layers" / "tech" / "comparisons" / cid

    def design(self, variants, cid="A00001", brief=None):
        write(self.folder(cid) / "brief.md", (brief or BRIEF).replace("{id}", cid))
        for data in variants:
            write(self.folder(cid) / ("variant-%s.json" % data["id"]), json.dumps(data, indent=2))

    def state(self, cid="A00001"):
        return json.loads(read(self.folder(cid) / "state.json"))

    def metrics(self, cid="A00001"):
        return self.cli("arch", "metrics", cid)

    def scores(self, number, order, values=None, evidence=None, cid="A00001", violations=None):
        """Write scores-<number>.json. ``values``: {letter: score of K2/K3/K4/K7 or {criterion: score}}; the
        K5/K6/K8 scores default to the metric anchors."""
        metrics = json.loads(read(self.folder(cid) / "metrics.json"))
        doc = {"pass": number, "order": list(order), "variants": {}}
        for letter in order:
            data = json.loads(read(self.folder(cid) / ("variant-%s.json" % letter)))
            anchors = metrics["variants"][letter]["anchors"]
            given = (values or {}).get(letter, 3)
            entry = {}
            for criterion in CRITERIA:
                if isinstance(given, dict):
                    score = given.get(criterion)
                else:
                    score = None if criterion in ("K5", "K6", "K8") else given
                if score is None:
                    score = anchors.get(criterion, 3)
                text = (evidence or {}).get((letter, criterion)) or "`%s` has one clear job." % first_name(data)
                entry[criterion] = {"score": score, "evidence": text}
            doc["variants"][letter] = entry
        if violations:
            doc["constraintViolations"] = violations
        write(self.folder(cid) / ("scores-%d.json" % number), json.dumps(doc, indent=2))
        return doc

    def to_judging(self, variants=None):
        self.new()
        self.design(variants or [variant_a(), variant_b(), variant_c()])
        code, doc, _ = self.metrics()
        self.assertEqual(code, 0, doc)
        return doc


class NewTests(ArchBase):
    def test_new_allocates_folder_and_prints_models(self):
        """[architect-10] [architect-28] arch new: next A<nnnnn>, brief.md + state.json, models architect/judge."""
        doc = self.new()
        self.assertEqual(doc["comparison"], "A00001")
        self.assertEqual(doc["models"], {"architect": "opus", "judge": "sonnet", "source": "amber.json"})
        self.assertTrue((self.folder() / "brief.md").is_file())
        brief = read(self.folder() / "brief.md")
        self.assertIn("- fees-1 \u2013 A child pays 30 EUR per year.", brief)
        state = self.state()
        self.assertEqual(state["step"], "design")
        self.assertEqual(validator.validate_named(state, "arch-state"), [])
        self.assertEqual(doc["next"]["agent"], "sdd-amber:amber-architect")
        self.assertEqual(doc["next"]["model"], "opus")
        doc2 = self.new(topic="Second topic")
        self.assertEqual(doc2["comparison"], "A00002")

    def test_new_rebuild_models_and_inherit(self):
        """[architect-28] In a rebuild target the models of rebuild.md win; inherit means no model parameter."""
        write(self.root / ".amber" / "rebuild.md", "# Rebuild\n\n## Models\narchitect: fable\njudge:     inherit\n\n"
                                                    "## Layers\n")
        doc = self.new()
        self.assertEqual(doc["models"]["source"], "rebuild.md")
        self.assertEqual(doc["models"]["architect"], "fable")
        code, status, _ = self.cli("arch", "status", "A00001")
        self.assertEqual(status["comparisons"][0]["next"]["model"], "fable")
        self.design([variant_a(), variant_c()])
        self.metrics()
        code, status, _ = self.cli("arch", "status", "A00001")
        self.assertEqual([p["model"] for p in status["comparisons"][0]["next"]["pending"]], [None, None])

    def test_new_resumes_open_comparison_of_same_topic(self):
        """[architect-33] A second start on the same open topic continues the existing comparison."""
        self.new()
        doc = self.new()
        self.assertTrue(doc["resumed"])
        self.assertEqual(doc["comparison"], "A00001")
        self.assertFalse(self.folder("A00002").exists())

    def test_new_refuses_unknown_and_removed_rules(self):
        """[architect-10] Unknown areas, unknown or removed rules and unknown tech decisions are refused."""
        for extra, code in ((["--areas", "nope"], "unknown-area"), (["--rules", "fees-9"], "unknown-rule"),
                            (["--rules", "fees-3"], "removed-rule"), (["--supersedes", "D00099"], "unknown-decision")):
            args = ["arch", "new", "--topic", "x", "--areas", "fees"] + extra
            rc, doc, _ = self.cli(*args)
            self.assertEqual((rc, doc["error"]["code"]), (1, code), extra)
        self.assertFalse(self.folder().exists())

    def test_recent_comparison_blocks_new_one(self):
        """[architect-7] A finished comparison of the same topic younger than 30 days is followed, not repeated."""
        self.new()
        self.design([variant_a()])
        self.metrics()
        self.cli("arch", "record", "A00001")
        rc, doc, _ = self.cli("arch", "new", "--topic", "fee storage", "--areas", "fees")
        self.assertEqual((rc, doc["error"]["code"]), (1, "recent-comparison"))
        rc, doc, _ = self.cli("arch", "new", "--topic", "fee storage", "--areas", "fees", "--force")
        self.assertEqual((rc, doc["comparison"]), (0, "A00002"))


class BriefAndVariantTests(ArchBase):
    def test_brief_checks(self):
        """[architect-11] The brief needs rules in scope (incl. those given to arch new), 3-5 scenarios, no TODO."""
        self.new()
        rc, doc, _ = self.metrics()  # untouched template
        self.assertEqual(rc, 1)
        self.assertTrue(any("TODO" in p for p in doc["problems"]))
        brief = BRIEF.replace("- members-1 \u2013 A family shares a billing address.\n", "- fees-9 \u2013 x\n")
        brief = brief.replace("| S3 | A new export format. |\n", "")
        self.design([variant_a()], brief=brief)
        rc, doc, _ = self.metrics()
        problems = "\n".join(doc["problems"])
        self.assertIn("unknown rule fees-9", problems)
        self.assertIn("members-1 (given to arch new) is missing", problems)
        self.assertIn("3 to 5 change scenarios, found 2", problems)

    def test_variant_semantic_checks(self):
        """[architect-12] [architect-16] Schema, IDs, unique names, providers, endpoints, layers, scenarios."""
        self.new()
        bad = variant_a()
        bad["id"] = "c"
        bad["components"].append(component("FeeCalculator", "nowhere"))
        bad["interfaces"].append({"name": "Ghost", "provider": "Nobody", "kind": "call"})
        bad["dependencies"].append({"from": "BillingExport", "to": "Missing", "kind": "sync"})
        bad["dependencies"].append({"from": "BillingExport", "to": "MemberStore", "via": "FeeQuery", "kind": "sync"})
        bad["scenarios"] = [{"id": "S1", "touches": ["Nobody"]}, {"id": "S9", "touches": []}]
        broken = {"id": "b", "title": "No schema"}
        self.design([dict(bad, id="c"), broken])
        write(self.folder() / "variant-a.json", json.dumps(bad))
        rc, doc, _ = self.metrics()
        problems = "\n".join(doc["problems"])
        for expected in ("id 'c' does not match the file name variant-a.json", "component name FeeCalculator is used "
                         "twice", "layer nowhere, which is not in layers", "provider Nobody, which is not a component",
                         "to Missing is not a component", "interface FeeQuery is provided by FeeCalculator, not by "
                         "MemberStore", "S9 is not a change scenario", "scenario S2 of brief.md is missing",
                         "touches Nobody", "variant b: schema:"):
            self.assertIn(expected, problems)
        self.assertEqual(doc["excluded"], {"a": "invalid", "b": "invalid", "c": "invalid"})

    def test_max_variants_and_size_warning(self):
        """[architect-12] [architect-17] Variants above maxVariants are invalid; long files get a warning."""
        config = self.config()
        config["architecture"]["maxVariants"] = 2
        self.save_config(config)
        self.new()
        long_a = variant_a()
        long_a["risks"] = ["Risk %d." % n for n in range(200)]
        self.design([long_a, variant_b(), variant_c()])
        rc, doc, _ = self.metrics()
        self.assertEqual(doc["excluded"].get("c"), "invalid")
        self.assertTrue(any("exceeds architecture.maxVariants" in p for p in doc["problems"]))
        self.assertTrue(any("lines of content" in w for w in doc["warnings"]))

    def test_near_duplicate_warning(self):
        """[architect-12] Two variants with the same components and dependencies are flagged as near-duplicates."""
        self.new()
        twin = variant_a()
        twin["id"] = "b"
        twin["title"] = "Same again"
        self.design([variant_a(), twin])
        rc, doc, _ = self.metrics()
        self.assertTrue(any("near-duplicate" in w for w in doc["warnings"]))


class MetricsTests(ArchBase):
    def test_metrics_values(self):
        """[architect-16] Counts, fan-in/out, new items, cycles, layer violations, scenario counts, ratio."""
        doc = self.to_judging()
        metrics = json.loads(read(self.folder() / "metrics.json"))
        self.assertEqual(validator.validate_named(metrics, "metrics"), [])
        a, b, c = (metrics["variants"][x] for x in "abc")
        self.assertEqual((a["components"], a["interfaces"], a["dependencies"]), (3, 2, 2))
        self.assertEqual(a["fanOut"], {"BillingExport": 1, "FeeCalculator": 1, "MemberStore": 0})
        self.assertEqual(a["fanIn"], {"BillingExport": 0, "FeeCalculator": 1, "MemberStore": 1})
        self.assertEqual((a["newComponents"], a["newInterfaces"]), (2, 1))
        self.assertEqual((a["cycles"], a["layerViolations"]), ([], []))
        self.assertEqual(a["scenarios"], {"S1": 1, "S2": 2, "S3": 1})
        self.assertAlmostEqual(a["scenarioAverage"], 1.3333)
        self.assertEqual(a["componentsPerRule"], 1.0)
        self.assertEqual(a["anchors"], {"K5": 5, "K6": 4, "K8": 4})
        self.assertEqual(b["cycles"], [["FeeHub", "MemberHub"]])
        self.assertEqual(b["layerViolations"], [])
        self.assertEqual(b["anchors"]["K5"], 1)
        self.assertEqual(c["anchors"], {"K5": 5, "K6": 5, "K8": 5})
        self.assertEqual(doc["viable"], ["a", "b", "c"])
        self.assertEqual(self.state()["step"], "judge")

    def test_layer_violations_and_cycles_unit(self):
        """[architect-16] Upward dependencies are layer violations; strongly connected components are cycles."""
        data = variant_a()
        data["dependencies"].append({"from": "MemberStore", "to": "BillingExport", "kind": "data"})
        variant = Variant("a", None)
        variant.data = data
        found = metrics_mod.measure(variant, ["fees-1"])
        self.assertEqual(found["cycles"], [["BillingExport", "FeeCalculator", "MemberStore"]])
        self.assertEqual([(v["from"], v["to"]) for v in found["layerViolations"]], [("MemberStore", "BillingExport")])
        self.assertEqual(metrics_mod.find_cycles(["X", "Y"], [("X", "X"), ("X", "Y")]), [["X"]])
        self.assertEqual(metrics_mod.anchor_k5([], [1, 2]), 3)
        self.assertEqual(metrics_mod.anchor_k5([], [1, 2, 3]), 1)
        self.assertEqual([metrics_mod.anchor_k6(x) for x in (1.0, 1.5, 2.5, 4.0, 4.1, None)], [5, 4, 3, 2, 1, 3])
        self.assertEqual([metrics_mod.anchor_k8(x) for x in (2, 3, 6, 9, 11)], [5, 4, 3, 2, 1])

    def test_knock_out_excludes_uncovered_variant(self):
        """[architect-14] [architect-F2] A variant with an uncovered rule in scope is excluded before judging."""
        self.new()
        b = variant_b()
        b["components"][1]["rules"] = []
        self.design([variant_a(), b, variant_c()])
        rc, doc, _ = self.metrics()
        self.assertEqual(rc, 0)
        self.assertEqual(doc["excluded"], {"b": "knock-out"})
        metrics = json.loads(read(self.folder() / "metrics.json"))
        self.assertEqual(metrics["variants"]["b"]["uncoveredRules"], ["members-1"])
        self.assertEqual(self.state()["viable"], ["a", "c"])
        self.assertEqual([p["order"] for p in doc["next"]["pending"]], [["a", "c"], ["c", "a"]])

    def test_all_fail_repair_then_blocked(self):
        """[architect-15] All variants failing: one repair attempt, then blocked with an inbox item."""
        self.new()
        a = variant_a()
        a["components"][1]["rules"] = ["fees-1"]
        self.design([a])
        rc, doc, _ = self.metrics()
        self.assertEqual((rc, doc["step"]), (1, "repair"))
        self.assertIn("variant a: uncovered rules fees-2", doc["next"]["problems"])
        rc, doc, _ = self.metrics()
        self.assertEqual((rc, doc["step"]), (1, "blocked"))
        state = self.state()
        self.assertTrue(state["inbox"].startswith(".amber/inbox/architect-"))
        self.assertIn("A00001", read(self.root / state["inbox"]))
        rc, doc, _ = self.metrics()
        self.assertEqual(doc["error"]["code"], "wrong-step")

    def test_one_viable_skips_judging(self):
        """[architect-13] One viable variant: no judging, the decision records 'no real alternative'."""
        self.new()
        self.design([variant_a()])
        rc, doc, _ = self.metrics()
        self.assertEqual((rc, doc["step"]), (0, "record"))
        rc, doc, _ = self.cli("arch", "record", "A00001")
        self.assertEqual(rc, 0, doc)
        decision = read(self.root / doc["record"]["decisionPath"])
        self.assertIn("No real alternative", decision)
        result = read(self.folder() / "result.md")
        self.assertIn("- Passes agreed: not judged", result)


class ScoreFileTests(ArchBase):
    def test_unknown_cited_name_rejects_file_then_rerun_once(self):
        """[architect-22] [architect-21] An unknown cited name rejects the file; the judge is re-run once, then
        blocked."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"], evidence={("a", "K2"): "`Ghost` calls `FeeCalculator`."})
        self.scores(2, ["c", "b", "a"])
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 1)
        self.assertTrue(any("cites `Ghost`" in p for p in doc["rejected"]["1"]))
        self.assertFalse((self.folder() / "scores-1.json").exists())
        self.assertTrue((self.folder() / "scores-1.rejected-1.json").exists())
        self.assertEqual([p["pass"] for p in doc["next"]["pending"]], [1])
        self.assertTrue(doc["next"]["pending"][0]["rerun"])
        self.scores(1, ["a", "b", "c"], evidence={("b", "K3"): "MemberStore and FeeHub share data."})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual((rc, doc["step"]), (1, "blocked"))
        self.assertIn("rejected twice", self.state()["reason"])

    def test_cited_name_rules(self):
        """[architect-21] Backticked tokens, names of other variants and evidence without any name."""
        a = Variant("a", None)
        a.data = variant_a()
        names = a.known_names() + ["FeeHub", "MemberHub"]
        self.assertEqual(scoring.cited_name_problems("`BillingExport -> FeeCalculator` via `FeeQuery` (fees-1).",
                                                     a, names), [])
        self.assertEqual(scoring.cited_name_problems("`FeeCalculator` covers `fees-1` and `D00001`.", a, names), [])
        self.assertTrue(scoring.cited_name_problems("FeeHub is coupled to FeeCalculator.", a, names))
        self.assertTrue(scoring.cited_name_problems("Clean and simple design.", a, names))
        self.assertEqual(scoring.cited_name_problems("JavaScript friendly, MemberStore is small.", a, names), [])

    def test_metric_criteria_follow_anchor(self):
        """[architect-23] K5/K6/K8 more than one point from the metric anchor are rejected; one point is fine."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"], values={"b": {"K5": 3}})  # anchor 1, deviation 2
        self.scores(2, ["c", "b", "a"], values={"b": {"K5": 2}})  # deviation 1
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 1)
        self.assertEqual(list(doc["rejected"]), ["1"])
        self.assertIn("more than one point away from the metric anchor 1", doc["rejected"]["1"][0])

    def test_order_and_variant_set_are_checked(self):
        """[architect-25] Pass 2 must have the reverse order and exactly the surviving variants."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"])
        self.scores(2, ["a", "b", "c"])
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(list(doc["rejected"]), ["2"])
        self.assertIn("order is a, b, c, expected c, b, a", doc["rejected"]["2"][0])


class DecisionTests(ArchBase):
    def test_weighted_score_and_agreement(self):
        """[architect-24] [architect-26] Weighted score per pass, final = average; same winner = agreement."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"], values={"a": 4, "b": {"K2": 2, "K3": 2, "K4": 2, "K7": 2}, "c": 3})
        self.scores(2, ["c", "b", "a"], values={"a": {"K2": 5, "K3": 4, "K4": 4, "K7": 4}, "b": 2, "c": 3})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 0, doc)
        scoring_doc = doc["scoring"]
        # pass 1, a: K2-K4,K7 = 4 (60), K5 5 (10), K6 4 (20), K8 4 (10) -> (240+50+80+40)/100 = 4.10
        self.assertEqual(scoring_doc["passes"]["1"]["weighted"]["a"], 4.1)
        self.assertEqual(scoring_doc["passes"]["2"]["weighted"]["a"], 4.25)
        self.assertEqual(scoring_doc["final"]["a"], 4.175)
        self.assertTrue(scoring_doc["agreed"])
        self.assertEqual((scoring_doc["winner"], scoring_doc["tieBreak"]["rule"]), ("a", "none"))
        self.assertEqual(self.state()["step"], "record")

    def test_custom_weights(self):
        """[architect-20] Weights come from amber.json (non-negative integers); a zero weight drops a criterion."""
        config = self.config()
        config["architecture"]["weights"] = {"coupling": 1, "cohesion": 0, "complexity": 0, "dependencies": 0,
                                             "changeEffort": 0, "testability": 0, "buildEffort": 0}
        self.save_config(config)
        weights = st.settings(Blueprint(self.root))["weights"]
        self.assertEqual(scoring.weighted({c: {"score": 2 if c == "K2" else 5} for c in CRITERIA}, weights), 2.0)
        config["architecture"]["weights"]["coupling"] = -1
        self.save_config(config)
        with self.assertRaises(st.ArchError):
            st.settings(Blueprint(self.root))

    def test_disagreement_runs_third_pass(self):
        """[architect-26] [architect-F3] [architect-28] Disagreeing passes need a third pass (architect model,
        order b, c, a); the final score averages all three."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"], values={"a": 4, "b": 2, "c": 3})
        self.scores(2, ["c", "b", "a"], values={"a": 2, "b": 2, "c": 4})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 0, doc)
        self.assertTrue(doc["thirdPassNeeded"])
        pending = doc["next"]["pending"]
        self.assertEqual([(p["pass"], p["order"], p["model"]) for p in pending], [(3, ["b", "c", "a"], "opus")])
        self.scores(3, ["b", "c", "a"], values={"a": 4, "b": 2, "c": 3})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 0, doc)
        self.assertFalse(doc["scoring"]["agreed"])
        self.assertEqual(sorted(doc["scoring"]["passes"]), ["1", "2", "3"])
        finals = doc["scoring"]["final"]
        passes = doc["scoring"]["passes"]
        self.assertAlmostEqual(finals["a"], round(sum(passes[n]["weighted"]["a"] for n in "123") / 3, 4))
        self.assertEqual((passes["1"]["winner"], passes["2"]["winner"], passes["3"]["winner"]), ("a", "c", "a"))
        self.assertEqual((finals["a"], finals["c"]), (3.7, 4.0))
        self.assertEqual(doc["scoring"]["winner"], "c")

    def test_third_pass_order_two_variants(self):
        """[architect-26] With two variants the third pass uses the order b, a."""
        self.assertEqual(st.pass_order(["a", "b"], 3), ["b", "a"])
        self.assertEqual(st.pass_order(["a", "b", "c"], 3), ["b", "c", "a"])
        self.assertEqual(st.pass_order(["a", "b", "c"], 2), ["c", "b", "a"])

    def metrics_of(self, **entries):
        base = {"cycles": [], "layerViolations": [], "newComponents": 1, "newInterfaces": 1, "scenarioAverage": 2.0}
        return {k: dict(base, **v) for k, v in entries.items()}

    def test_tie_break_rules(self):
        """[architect-27] Within the tie margin: clean structure, then build effort, then scenario average, then a."""
        m = self.metrics_of(a={"cycles": [["X", "Y"]]}, b={})
        self.assertEqual(scoring.tie_break(["a", "b"], m), ("b", "structure"))
        m = self.metrics_of(a={"newComponents": 3}, b={"layerViolations": [{"from": "x", "to": "y"}]}, c={})
        self.assertEqual(scoring.tie_break(["a", "b", "c"], m), ("c", "build-effort"))
        m = self.metrics_of(a={"scenarioAverage": 2.5}, b={"scenarioAverage": 1.5})
        self.assertEqual(scoring.tie_break(["a", "b"], m), ("b", "scenario-average"))
        m = self.metrics_of(a={}, b={})
        self.assertEqual(scoring.tie_break(["b", "a"], m), ("a", "variant-a"))
        m = self.metrics_of(b={}, c={})
        self.assertEqual(scoring.tie_break(["c", "b"], m), ("b", "variant-a"))

    def test_tie_margin_applies_to_final_scores(self):
        """[architect-27] A lead smaller than tieMargin goes to the tie-break; a larger lead decides directly."""
        def files(a, b):
            return {1: {"a": {c: {"score": a} for c in CRITERIA}, "b": {c: {"score": b} for c in CRITERIA}}}
        weights = {c: 1 for c in CRITERIA}
        m = self.metrics_of(a={"newComponents": 5}, b={})
        close = scoring.decide({1: files(4, 4)[1], 2: files(4, 4)[1]}, weights, m, 0.25)
        self.assertEqual((close["winner"], close["tieBreak"]["rule"]), ("b", "build-effort"))
        clear = scoring.decide({1: files(5, 4)[1], 2: files(5, 4)[1]}, weights, m, 0.25)
        self.assertEqual((clear["winner"], clear["tieBreak"]["rule"]), ("a", "none"))
        zero = scoring.decide({1: files(4, 4)[1], 2: files(4, 4)[1]}, weights, m, 0.0)
        self.assertEqual(zero["winner"], "b")

    def test_constraint_violation_excludes_variant(self):
        """[architect-14] A variant the judge finds contradicting a constraint is knocked out before deciding."""
        self.to_judging()
        self.scores(1, ["a", "b", "c"], values={"a": 4, "b": 2, "c": 3}, violations={"a": "contradicts D00001"})
        self.scores(2, ["c", "b", "a"], values={"a": 4, "b": 2, "c": 3})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 0, doc)
        self.assertEqual(doc["scoring"]["winner"], "c")
        self.assertIn("a", doc["scoring"]["constraintViolations"])


class RecordTests(ArchBase):
    def decided(self, extra_new=(), variants=None, values=None):
        self.new(*extra_new)
        self.design(variants or [variant_a(), variant_b(), variant_c()])
        self.metrics()
        self.scores(1, ["a", "b", "c"], values=values or {"a": 4, "b": 2, "c": 3})
        self.scores(2, ["c", "b", "a"], values=values or {"a": 4, "b": 2, "c": 3})
        rc, doc, _ = self.cli("arch", "score", "A00001")
        self.assertEqual(rc, 0, doc)

    def record(self):
        rc, doc, err = self.cli("arch", "record", "A00001")
        self.assertEqual(rc, 0, (doc, err))
        return doc

    def test_result_md(self):
        """[architect-29] result.md: all scores per criterion and pass, evidence, metrics, agreement, tie-break."""
        self.decided()
        self.record()
        text = read(self.folder() / "result.md")
        for expected in ("- Winner: a", "- Decision: D00002", "- Passes agreed: yes", "- Tie-break: none",
                         "### Pass 1 (order a, b, c; model sonnet)", "### Pass 2 (order c, b, a; model sonnet)",
                         "| K6 Change effort | 20 |", "- a K2 (4): `BillingExport` has one clear job.",
                         "| Cycles | none | FeeHub > MemberHub | none |", "## Metrics", "| a (winner) | Layered"):
            self.assertIn(expected, text)
        bp = Blueprint(self.root)
        self.assertEqual((bp.comparisons[0].winner, bp.comparisons[0].decision), ("a", "D00002"))

    def test_decision_record(self):
        """[architect-30] Decision in layers/tech: Origin ai, winner, scores, alternatives, link to the folder."""
        self.decided()
        doc = self.record()
        path = self.root / doc["record"]["decisionPath"]
        self.assertTrue(doc["record"]["decisionPath"].startswith(".amber/layers/tech/decisions/D00002-"))
        text = read(path)
        self.assertIn("- Origin: ai", text)
        self.assertIn("Variant a \u2013 Layered services", text)
        self.assertIn("Final score 4.", text)
        self.assertIn("- Variant b \u2013 Event hubs: final score", text)
        self.assertIn(".amber/layers/tech/comparisons/A00001/", text)
        self.assertIn("External dependency PostgreSQL (storage), new.", text)
        self.assertEqual(self.state()["step"], "done")
        rc, again, _ = self.cli("arch", "record", "A00001")
        self.assertEqual((rc, again["changed"]), (0, []))

    def test_origin_user_with_matching_preference(self):
        """[architect-30] Started by the user with a preference the winner matches: Origin user."""
        self.decided(extra_new=("--started-by", "user", "--preference", "postgresql"))
        doc = self.record()
        self.assertEqual(doc["record"]["origin"], "user")
        self.assertIn("- Origin: user", read(self.root / doc["record"]["decisionPath"]))

    def test_origin_stays_ai_without_match(self):
        """[architect-30] A preference the winner does not match keeps Origin ai."""
        self.decided(extra_new=("--started-by", "user", "--preference", "MongoDB"))
        self.assertEqual(self.record()["record"]["origin"], "ai")

    def test_supersede_links(self):
        """[architect-31] A winner that supersedes a tech decision sets both supersede links; validate stays clean."""
        a = variant_a()
        a["supersedes"] = ["D00001"]
        self.decided(extra_new=("--supersedes", "D00001"), variants=[a, variant_b(), variant_c()])
        doc = self.record()
        self.assertEqual(doc["record"]["supersedes"], ["D00001"])
        new_text = read(self.root / doc["record"]["decisionPath"])
        self.assertIn("- Supersedes: D00001", new_text)
        old = read(self.root / ".amber" / "layers" / "tech" / "decisions" / "D00001-old-storage.md")
        self.assertIn("- Status: superseded by D00002", old)
        code, errors, _, _ = self.validate_codes()
        self.assertEqual(errors, [], errors)

    def test_supersedes_must_name_open_tech_decision(self):
        """[architect-31] A variant may only supersede a non-superseded layers/tech decision."""
        self.new()
        a = variant_a()
        a["supersedes"] = ["D00077"]
        self.design([a])
        rc, doc, _ = self.metrics()
        self.assertTrue(any("not a decision of layers/tech" in p for p in doc["problems"]))

    def test_audit_event_and_index(self):
        """[architect-32] The architecture event (question, result, why) and its audit index entry."""
        self.decided()
        doc = self.record()
        event_path = self.root / doc["record"]["eventPath"]
        text = read(event_path)
        for expected in ("- Kind: architecture", "- Source: comparison:A00001", "- Comparison: A00001",
                         "- Decisions: D00002",
                         "Fee storage. Trigger T2 (new external dependency of architectural weight).",
                         "| a (winner) | Layered services | 4.",
                         "Passes agreed: yes.", "Comparison: .amber/layers/tech/comparisons/A00001/result.md"):
            self.assertIn(expected, text)
        index = json.loads(read(self.root / ".amber" / "audit" / "index.json"))
        entry = index["architecture"][0]
        self.assertEqual((entry["trigger"], entry["winner"], entry["decision"], entry["passesAgreed"]),
                         ("T2", "a", "D00002", True))
        self.assertEqual([(v["id"], v["excluded"]) for v in entry["variants"]],
                         [("a", False), ("b", False), ("c", False)])
        self.assertIsInstance(entry["variants"][0]["score"], float)
        self.assertEqual(validator.validate_named(index, "audit-index"), [])
        code, errors, _, _ = self.validate_codes()
        self.assertEqual(errors, [], errors)

    def test_excluded_variant_in_event(self):
        """[architect-32] An excluded variant appears with no score and excluded: yes."""
        b = variant_b()
        b["components"][1]["rules"] = []
        self.new()
        self.design([variant_a(), b, variant_c()])
        self.metrics()
        self.scores(1, ["a", "c"], values={"a": 4, "c": 3})
        self.scores(2, ["c", "a"], values={"a": 4, "c": 3})
        self.cli("arch", "score", "A00001")
        self.record()
        index = json.loads(read(self.root / ".amber" / "audit" / "index.json"))
        variant = [v for v in index["architecture"][0]["variants"] if v["id"] == "b"][0]
        self.assertEqual((variant["score"], variant["excluded"]), (None, True))
        self.assertIn("knock-out K1, uncovered: members-1", read(self.folder() / "result.md"))

    def test_resume_after_interruption(self):
        """[architect-33] The state holds the step: an interrupted record continues without a second decision."""
        self.decided()
        state = self.state()
        self.assertEqual(state["step"], "record")
        bp = Blueprint(self.root)
        from sdd_amber.audit import events as audit_events
        real = audit_events.create_event

        def crash(*args, **kwargs):
            raise KeyboardInterrupt("simulated crash")
        audit_events.create_event = crash
        try:
            with self.assertRaises(KeyboardInterrupt):
                flow.run_record(bp, "A00001")
        finally:
            audit_events.create_event = real
        state = self.state()
        self.assertEqual((state["step"], state["record"]["decision"]), ("record", "D00002"))
        code, status, _ = self.cli("arch", "status")
        self.assertEqual(status["open"], ["A00001"])
        self.assertEqual(status["comparisons"][0]["next"]["action"], "record")
        doc = self.record()
        self.assertEqual(doc["record"]["decision"], "D00002")
        decisions = sorted(p.name[:6] for p in (self.root / ".amber" / "layers" / "tech" / "decisions").glob("D*.md"))
        self.assertEqual(decisions, ["D00001", "D00002"])
        self.assertEqual(len(list((self.root / ".amber" / "audit").glob("E*-architecture-*.md"))), 1)

    def test_status_lists_comparisons(self):
        """[architect-33] arch status prints the state of one or all comparisons with the next action."""
        self.new()
        self.new(topic="Other")
        rc, out, _ = run_cli(["arch", "status"], self.root)
        self.assertIn("A00001  design  Fee storage", out)
        self.assertIn("A00002  design  Other", out)
        rc, doc, _ = self.cli("arch", "status", "A00009")
        self.assertEqual((rc, doc["error"]["code"]), (2, "unknown-comparison"))


class ValidateTests(ArchBase):
    def test_open_comparison_needs_no_event(self):
        """[data-87] A comparison still in progress (no result.md) is not an error; a recorded one needs its event."""
        self.new()
        code, errors, _, _ = self.validate_codes()
        self.assertNotIn("comparison-no-event", errors)
        write(self.folder() / "result.md", "# A00001\n\n- Winner: a\n- Decision: D00001\n")
        code, errors, _, _ = self.validate_codes()
        self.assertIn("comparison-no-event", errors)

    def test_winner_without_decision_and_missing_comparison_link(self):
        """[data-87] result.md naming a winner without a decision record; a decision linking a missing comparison."""
        self.decided_record()
        result = self.folder() / "result.md"
        write(result, read(result).replace("- Decision: D00002", "- Decision: D00042"))
        code, errors, _, _ = self.validate_codes()
        self.assertIn("comparison-winner-decision", errors)
        path = self.root / ".amber" / "layers" / "tech" / "decisions" / "D00001-old-storage.md"
        write(path, read(path) + "\nSee .amber/layers/tech/comparisons/A00005/result.md\n")
        code, errors, _, _ = self.validate_codes()
        self.assertIn("decision-comparison-missing", errors)

    def decided_record(self):
        self.new()
        self.design([variant_a()])
        self.metrics()
        rc, doc, _ = self.cli("arch", "record", "A00001")
        self.assertEqual(rc, 0, doc)


if __name__ == "__main__":
    unittest.main()
