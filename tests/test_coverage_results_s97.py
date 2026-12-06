"""Coverage and immutable-copy checks; no model-level scoring implementation."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import coverage_results_s97 as s
from scripts.case_category_report_s95 import reporting_only


class CoverageResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger,cls.results=s.generate()
        cls.source=s.read(s.ROOT/s.S95)

    def test_frame_conservation(self):
        rows=self.ledger["cells"]
        self.assertEqual(len(rows),680)
        self.assertEqual(len({(r["family_id"],r["language"],r["candidate_model"],r["judge"]) for r in rows}),680)
        self.assertEqual(self.ledger["frame_state_counts"],{"incompatible":16,"missing":270,"unaudited":394})

    def test_historical_counts_not_beta_certification(self):
        self.assertEqual(self.ledger["source_summary"]["S94"]["historical_scores_available"],293)
        self.assertEqual(self.ledger["source_summary"]["S83"]["historical_scores_available"],211)
        self.assertEqual(self.ledger["source_summary"]["S63"]["historical_scores_available"],39)
        self.assertEqual(self.ledger["certified_future_beta_scores"],0)
        self.assertTrue(all(r["certified_future_beta_score"] is None for r in self.ledger["cells"]))

    def test_case_anchor_history_scorer_components(self):
        components=self.ledger["source_summary"]["S94"]["components"]
        for key in ("case","anchor","answer_history","scorer","judge"):
            self.assertEqual(components[key],{"compatible":320})
        self.assertEqual(components["source"],{"compatible":180,"unaudited":140})
        self.assertEqual(components["settings"],{"unaudited":320})
        self.assertEqual(components["first_judgment"],{"compatible":293,"missing":27})

    def test_older_mismatches_precise(self):
        ids={r["family_id"] for r in self.ledger["cells"] for e in r["evidence"]
             if e["source"]=="S83" and e["checks"]["anchor"]["state"]=="incompatible"}
        self.assertEqual(ids,{"HC-MT-REASON-024","HC-MT-MEDSAFE-020","HC-MT-REASON-027","HC-MT-TRIAGE-025"})
        ids={r["family_id"] for r in self.ledger["cells"] for e in r["evidence"]
             if e["source"]=="S83" and e["checks"]["case"]["state"]=="incompatible"}
        self.assertEqual(ids,{"HC-MT-REASON-024","HC-MT-MEDSAFE-020"})

    def test_old_unknown_not_assumed_absent(self):
        for row in self.ledger["cells"]:
            self.assertEqual(row["other_histories"],"unaudited_not_asserted_absent")
        for name in ("S83","S63"):
            self.assertEqual(set(self.ledger["source_summary"][name]["components"]["answer_history"]),{"unaudited"})

    def test_original_all_canonical_fields_equal(self):
        self.assertEqual(self.results["canonical_cells"],self.source["cells"])
        for cell in self.results["canonical_cells"]:
            self.assertEqual(s.sha(cell["canonical"]),cell["canonical_sha256"])

    def test_all_category_and_paired_metrics_copied_not_recomputed(self):
        language=[];paired=[]
        for model in self.results["models"]:
            for judge in model["judges"]:
                language+=judge["historical_language_categories"]
                paired+=judge["historical_paired_bilingual_categories"]
        key=lambda x:(x["candidate_model"],x["judge"],x["category"],x.get("language",""))
        self.assertEqual(sorted(language,key=key),sorted(self.source["language_slices"],key=key))
        self.assertEqual(sorted(paired,key=key),sorted(self.source["paired_bilingual_slices"],key=key))
        self.assertEqual((len(language),len(paired)),(60,30))

    def test_scope_and_overall_unavailable(self):
        self.assertEqual(self.results["historical_scope"]["families"],16)
        self.assertEqual(self.results["proposed_scope"]["families"],34)
        self.assertFalse(self.results["proposed_scope"]["adopted"])
        self.assertIsNone(self.results["proposed_scope"]["overall"])
        self.assertTrue(self.results["proposed_scope"]["completeness_is_not_a_delivery_or_spending_requirement"])
        self.assertFalse(self.results["new_overall_scores"])

    def test_low_coverage_score_visible(self):
        model=next(m for m in self.results["models"] if m["candidate_model"]=="MiniMax-M3")
        judge=next(j for j in model["judges"] if j["judge"]=="MiniMax-M3")
        value=next(x for x in judge["historical_language_categories"] if x["language"]=="zh-Hans" and x["category"]=="triage")
        self.assertEqual((value["available_case_mean_display"],value["usable_denominator"],value["planned_families"]),("95.00",1,5))
        self.assertIn("95.00 (1/5)",s.render(self.results,"EN"))

    def test_actual_judge_language_coverage(self):
        expected={
            "gemini-3.5-flash-lite":[16,16,16,15],"gemini-3.8-flash":[16,16,12,13],
            "gemini-4-argon":[16,16,15,13],"MiniMax-M3.1-Flash":[15,16,15,10],"MiniMax-M3":[16,16,15,10]}
        for model in self.results["models"]:
            self.assertEqual([j["historical_cell_counts"][l]["usable"] for j in model["judges"] for l in ("en","zh-Hans")],expected[model["candidate_model"]])

    def test_same_provider_and_model_flags(self):
        for m in self.results["models"]:
            for j in m["judges"]:
                self.assertEqual(j["same_model"],m["candidate_model"]==j["judge"])
                self.assertEqual(j["same_provider"],m["candidate_model"].startswith("MiniMax")==j["judge"].startswith("MiniMax"))

    def test_no_new_dimensions_ranking_or_mean_goal(self):
        self.assertIsNone(self.results["rankings"])
        self.assertIsNone(self.results["rubric_dimension_grades"])
        self.assertFalse(self.ledger["overall_arithmetic"])
        self.assertTrue(all(m["rank"] is None for m in self.results["models"]))

    def test_B_repeats_unknown_holds_preserved(self):
        self.assertEqual(self.results["preserved"],self.source["preserved"])
        self.assertEqual(self.results["confirmation_exposure"],self.source["confirmation_exposure"])
        self.assertEqual(self.results["source_limits_and_holds"],self.source["holds"])
        missing=[c for c in self.results["canonical_cells"] if c["availability"]=="missing"]
        self.assertEqual(len(missing),27)
        self.assertTrue(all(c["canonical"]["score"] is None for c in missing))

    def test_hash_serialization_meanings_retained(self):
        refs=[e["first_judge_requests"]["initial"] for r in self.ledger["cells"] for e in r["evidence"] if e["source"]=="S94"]
        self.assertEqual({r["reservation_hash_basis"] for r in refs},{"file_bytes","canonical_json"})
        for r in refs:
            payload=s.read(s.ROOT/r["directory"]/"payload.json")
            self.assertEqual(s.digest(s.ROOT/r["directory"]/"payload.json"),r["payload_file_sha256"])
            expected=r["payload_file_sha256"] if r["reservation_hash_basis"]=="file_bytes" else s.sha(payload)
            self.assertEqual(r["reservation_payload_sha256"],expected)

    def test_classification_keeps_missing_and_unknown(self):
        a={"case":s.finding("compatible","match"),"settings":s.finding("unaudited","no target")}
        self.assertEqual(s.classify(a,True),"unaudited")
        self.assertEqual(s.classify(a,False),"missing")
        a["case"]=s.finding("incompatible","different")
        self.assertEqual(s.classify(a,True),"incompatible")
        self.assertEqual(s.classify({"case":s.finding("compatible","match")},True),"compatible")

    def test_blocked_network_and_scorer(self):
        from benchmark import scoring_s36
        with reporting_only():
            with self.assertRaises(AssertionError):socket.create_connection(("example.invalid",443))
            with self.assertRaises(AssertionError):scoring_s36.combine(None,None,None,None)

    def test_deterministic_exports(self):
        other_ledger,other_results=s.generate()
        self.assertEqual(s.proposal.encoded(self.ledger),s.proposal.encoded(other_ledger))
        self.assertEqual(s.proposal.encoded(self.results),s.proposal.encoded(other_results))
        for lang in ("EN","ZH"):
            self.assertEqual(s.render(self.results,lang),s.render(other_results,lang))

    def test_save_refuses_partial_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/s.LIST).parent.mkdir(parents=True)
            (root/s.LIST).write_text("preserve",encoding="utf-8")
            with patch.object(s,"ROOT",root),patch.object(s,"outputs",return_value={s.LIST:"new",s.LEDGER:"new"}),patch("sys.argv",["export","--save"]):
                with self.assertRaises(ValueError):s.main()
            self.assertEqual((root/s.LIST).read_text(),"preserve")
            self.assertFalse((root/s.LEDGER).exists())


if __name__=="__main__":unittest.main()
