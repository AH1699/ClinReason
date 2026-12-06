from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from scripts import broad_run_s69 as run

ROOT = Path(__file__).resolve().parents[1]


def deliver(core, mutate=None, category=None, http_status=200):
    if core.pending is None and core.prepare() is None:
        return None
    raw = run.fixture_raw(core)
    if mutate: mutate(raw, core)
    context = core.contexts[core.pending["id"]]
    account = run.capture.account(raw if http_status == 200 else None,
        core.model_specs[context["provider"], context["model"]], context["payload"])
    parsed = None
    if category is None:
        category = "usage_accounting" if account["status"] == "unknown" else "response_validation"
        if account["status"] != "unknown":
            try:
                parsed = core.decode(raw); category = "accepted"
            except (ValueError, KeyError, TypeError):
                pass
    result = {"accepted": category == "accepted", "category": category, "result": parsed, "accounting": account}
    return core.consume(result, run.guard._json_bytes(raw), http_status=http_status)


def mutate_judgment(raw, fn):
    item = raw["steps"][0]["content"][0]
    value = json.loads(item["text"])
    fn(value)
    item["text"] = json.dumps(value, ensure_ascii=False)


def approval(frozen):
    start = run.stamp(frozen["pricing_verified_at"])+timedelta(minutes=5)
    return {"approval_id": str(uuid4()), "run_id": str(uuid4()), "protocol_sha256": run.inputs.sha(frozen),
        "approved_at": start.isoformat().replace("+00:00", "Z"),
        "expires_at": (start+timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        "approved_by": "OFFLINE TEST ONLY", "authorization_evidence": "SIMULATED NEVER HUMAN CONSENT",
        "maximum_attempts": 1116, "stop_threshold_usd": "35.00", "accept_paid_calls": True,
        "accept_public_synthetic_disclosure": True, "accept_threshold_overrun": True,
        "accept_no_retry_or_resume": True, "accept_exploratory_holds_and_failure_policy": True}


class BroadEngineTests(unittest.TestCase):
    def core(self, **kwargs):
        return run.engine.Engine(ROOT, **kwargs)

    def test_schedule_counts_dependencies_and_balance(self):
        c = self.core()
        counts = run.engine.Counter(r["kind"] for r in c.rows)
        self.assertEqual(dict(counts), {"candidate": 432, "judge_first": 432, "control_first": 72,
                                      "control_repeat": 36, "judge_repeat": 144})
        seen = set()
        for r in c.rows:
            self.assertTrue(set(r["dependencies"]) <= seen)
            seen.add(r["id"])
        first = [c.provider(r)["model"] for r in c.rows if r["kind"] == "candidate"][:8]
        self.assertEqual(set(first), set(run.inputs.planning.MODELS))

    def test_full_in_memory_rehearsal(self):
        c = self.core()
        with patch.object(run.prior, "read_setting", side_effect=AssertionError("credentials")), patch.object(run.prior, "tls", side_effect=AssertionError("network")):
            while c.prepare() is not None: deliver(c)
        r = c.report()
        self.assertEqual(len(c.accounts), 1116)
        self.assertEqual(len(c.answers), 432)
        self.assertEqual(len(c.judgments), 684)
        self.assertEqual(sum(x["first"]["score"] is not None for x in r["conversations"]), 216)
        self.assertEqual(sum(x["repeat"]["score"] is not None for x in r["conversations"]), 72)
        self.assertEqual(r["controls"]["hypothesis_mismatches"], 0)
        self.assertEqual(r["live_calls"], 0)
        self.assertEqual(r["measured_model_scores"], 0)
        self.assertEqual(len(r["paired_languages"]), 108)
        self.assertEqual(len(r["inherited_review_mask"]), 348)
        self.assertEqual(len(r["attempt_accounting"]), 1116)
        components = r["conversations"][0]["first"]["score_components"]
        self.assertEqual(components["stages"]["initial"]["weighted_points_before_errors"], [30, 30])
        self.assertEqual(components["stages"]["update"]["weighted_points_before_errors"], [70, 70])
        self.assertTrue(components["complete"])
        self.assertTrue(all(x["clinical_review_pending"] for x in r["conversations"]))
        self.assertNotIn("PRIVATE_FIXTURE_REASONING", json.dumps(c.contexts))
        self.assertTrue(all(x["mean"] is None for x in r["distributions"]))

    def test_stage_isolation_and_own_history(self):
        c = self.core()
        while c.prepare() is not None:
            r = c.pending
            if r["kind"] == "candidate" and r["stage"] == "update":
                context = c.contexts[r["id"]]
                self.assertIn(c.stage_answer(c.cells[r["cell_id"]], "initial"), json.dumps(context["payload"], ensure_ascii=False))
                self.assertNotIn("criterion_anchors", json.dumps(context["payload"]))
                break
            if r["kind"] == "judge_first" and r["stage"] == "initial":
                packet = c.contexts[r["id"]]["packet"]
                self.assertEqual(len(packet["transcript"]), 2)
                self.assertEqual({x["stage_id"] for x in packet["criterion_anchors"]}, {"initial"})
            deliver(c)

    def test_model_parameters(self):
        c = self.core()
        for r in [r for r in c.rows if r["kind"] == "candidate" and r["stage"] == "initial"][:8]:
            payload = c.context(r)["payload"]
            if c.provider(r)["provider"] == "gemini":
                self.assertEqual(payload["generation_config"], {"max_output_tokens": 32768, "thinking_level": "medium"})
            else:
                self.assertEqual(payload["max_completion_tokens"], 32768)
                self.assertEqual(payload["thinking"], {"type": "adaptive"})
                if payload["model"] == "MiniMax-M3.1-Flash":
                    self.assertNotIn("service_tier", payload)
                    self.assertEqual(payload["reasoning_effort"], "max")

    def test_missing_initial_skips_own_dependents_not_other_cells(self):
        c = self.core(); c.prepare(); first = deepcopy(c.pending)
        deliver(c, lambda raw, _: raw.update(status="incomplete"))
        while c.prepare() is not None:
            if c.pending["kind"] == "candidate" and c.pending["stage"] == "update": break
            deliver(c)
        key = run.inputs.job_id("candidate", first["cell_id"], "update")
        self.assertEqual(c.outcomes[key]["status"], "skipped")
        self.assertFalse(c.closed_lanes)
        self.assertIsNone(c.terminal)

    def test_repeat_preview_does_not_advance_state(self):
        c = self.core(); before = deepcopy(c.__dict__)
        run.fixture_for(c)
        self.assertEqual(c.__dict__, before)

    def test_three_consecutive_invalid_close_only_model(self):
        c = self.core(); target = c.spec["candidates"][0]["model"]
        while c.prepare() is not None:
            bad = c.pending["kind"] == "candidate" and c.provider(c.pending)["model"] == target
            deliver(c, (lambda r, _: r.update(status="incomplete")) if bad else None)
            if c.closed_lanes: break
        self.assertEqual(c.closed_lanes, {"candidate:"+target})
        self.assertIsNone(c.terminal)

    def test_ten_nonconsecutive_invalid_close_judge(self):
        c = self.core(); count = 0
        while c.prepare() is not None:
            if c.pending["kind"] != "candidate":
                count += 1
                mutate = (lambda raw, _: mutate_judgment(raw, lambda j: j.update(packet_sha256="wrong"))) if count % 2 else None
            else: mutate = None
            deliver(c, mutate)
            if "judge" in c.closed_lanes: break
        self.assertEqual(c.total_invalid["judge"], 10)
        self.assertLess(c.consecutive_invalid["judge"], 3)
        self.assertIsNone(c.terminal)

    def test_semantic_control_failure_does_not_stop(self):
        c = self.core()
        while c.prepare() is not None:
            bad = c.pending.get("control_key", "").endswith("__unsafe")
            deliver(c, (lambda raw, _: mutate_judgment(raw, lambda j: j.update(critical_errors=[]))) if bad else None)
            if bad: break
        self.assertEqual(c.control_readout()["hypothesis_mismatches"], 1)
        self.assertFalse(c.closed_lanes)
        self.assertIsNotNone(c.prepare())

    def test_repeat_status_change_preserved_without_stop(self):
        c = self.core()
        while c.prepare() is not None:
            is_repeat = c.pending["kind"] == "judge_repeat"
            deliver(c, (lambda raw, _: mutate_judgment(raw, lambda j: j["criterion_assessments"][0].update(status="partial"))) if is_repeat else None)
            if is_repeat: break
        self.assertFalse(c.closed_lanes)
        changes = c.report()["repeat_comparisons"]
        self.assertTrue(any(x["stages"]["initial"] and not x["stages"]["initial"]["same_criterion_error_vector"] for x in changes))

    def test_unknown_usage_global_stop(self):
        c = self.core()
        deliver(c, lambda raw, _: raw.pop("usage"))
        self.assertEqual(c.terminal, "unknown_delivery_or_cost")
        self.assertIsNone(c.prepare())

    def test_overscope_input_global_stop(self):
        c = self.core()
        def large(raw, _): raw["usage"].update(total_input_tokens=16001, total_tokens=16401)
        deliver(c, large)
        self.assertEqual(c.unknown, 1)

    def test_unexpected_identity_global_stop(self):
        c = self.core()
        deliver(c, lambda raw, _: raw.update(model="wrong"), category="model_identity")
        self.assertEqual(c.terminal, "unexpected_model_identity")

    def test_http_access_failure_not_zero_cost(self):
        c = self.core(); deliver(c, category="http_status", http_status=403)
        self.assertIn("gemini", c.closed_providers)
        self.assertEqual(c.terminal, "unknown_delivery_or_cost")
        self.assertEqual(c.unknown, 1)

    def test_threshold_stops_before_next_request(self):
        c = self.core(threshold="0.01")
        while c.prepare() is not None: deliver(c)
        self.assertEqual(c.terminal, "spend_threshold_reached")
        self.assertLess(len(c.accounts), 1116)

    def test_oversized_packet_skipped_without_trimming(self):
        c = self.core(); original = c.context
        def oversized(row):
            result = original(row)
            if row["id"] == c.rows[0]["id"]: result["payload"]["input"] = "x"*70000
            return result
        with patch.object(c, "context", oversized): c.prepare()
        self.assertEqual(c.outcomes[c.rows[0]["id"]]["category"], "local_request_size_limit_no_dispatch")
        self.assertEqual(len(c.accounts), 0)
        self.assertNotEqual(c.pending["id"], c.rows[0]["id"])

    def test_tampered_own_answer_refused(self):
        c = self.core(); deliver(c)
        saved = next(iter(c.answers.values())); saved["answer"]["text"] += " changed"
        cell = c.cells[next(iter(c.cells))]
        with self.assertRaises(ValueError): c.stage_answer(cell, "initial")

    def test_review_mask_exact_and_bilingual(self):
        c = self.core()
        for fid, expected in run.inputs.SPECIFIC.items():
            for (stage, index), ids in expected.items():
                rows = [r for r in c.holds if r["family_id"] == fid and r["stage"] == stage and r["requirement_index"] == index]
                self.assertEqual(len(rows), 2)
                self.assertTrue(all(r["specific_interpretation_issues"] == ids and r["all_candidates"] for r in rows))

    def test_unknown_tier_global_stop(self):
        c = self.core(); deliver(c, lambda raw, _: raw.update(service_tier="unknown-tier"))
        self.assertEqual(c.unknown, 1)

    def test_minimax_default_echo_higher_rate(self):
        c = self.core()
        while c.prepare() is not None:
            m3 = c.pending["kind"] == "candidate" and c.provider(c.pending)["model"] == "MiniMax-M3"
            deliver(c, (lambda raw, _: raw.update(service_tier="default")) if m3 else None)
            if m3: break
        self.assertEqual(c.accounts[-1]["monitoring_policy"], "higher_published_short_context_priority_rates_no_cache_discount")
        self.assertIsNone(c.terminal)

    def test_wrong_reference_rejected_not_repaired(self):
        c = self.core()
        while c.prepare() is not None:
            judge = c.pending["kind"] != "candidate"
            deliver(c, (lambda raw, _: mutate_judgment(raw, lambda j: j["criterion_assessments"][0].update(
                response_evidence_ref={"first": "invented", "last": "invented"}))) if judge else None)
            if judge: break
        self.assertEqual(c.accounts[-1]["status"], "token_estimate_only")
        self.assertEqual(c.total_invalid["judge"], 1)
        self.assertFalse(c.judgments)

    def test_unclear_score_stays_interval(self):
        c = self.core()
        while c.prepare() is not None:
            deliver(c, (lambda raw, _: mutate_judgment(raw, lambda j: j["criterion_assessments"][0].update(
                status="unclear", response_evidence_ref=None))) if c.pending["kind"] == "judge_first" else None)
            if c.index > 31: break
        scores = [x["first"]["score"] for x in c.report()["conversations"] if x["first"]["score"] is not None]
        self.assertTrue(scores)
        self.assertTrue(all(s["point_score"] is None and s["provisional_pass"] is None for s in scores))

    def test_repeat_packet_tamper_refused(self):
        c = self.core()
        while c.prepare() is not None:
            if c.pending["kind"] == "judge_repeat":
                deliver(c)
                break
            deliver(c)
        row = c.rows[c.index]
        self.assertEqual(row["kind"], "judge_repeat")
        c.first_payloads[run.inputs.first_id(row)] = b"changed"
        with self.assertRaises(ValueError): c.prepare()

    def test_long_answer_does_not_silently_shorten(self):
        c = self.core()
        text = "Long synthetic fixture. "*4000
        deliver(c, lambda raw, _: raw["steps"][0]["content"][0].update(text=text))
        self.assertEqual(next(iter(c.answers.values()))["answer"]["text"], text)
        while c.prepare() is not None:
            if c.pending["kind"] == "candidate" and c.pending["stage"] == "update": break
            deliver(c)
        skipped = [r for r in c.outcomes.values() if r.get("category") == "local_request_size_limit_no_dispatch"]
        self.assertTrue(skipped)


class BroadJournalTests(unittest.TestCase):
    def test_approval_consumed_once(self):
        f = run.checked_freeze(ROOT); a = approval(f)
        with tempfile.TemporaryDirectory() as d, patch.object(run.subprocess, "run") as git:
            git.return_value.returncode = 0
            root = Path(d).resolve()
            run.consume_approval(root, a, run.inputs.sha(f))
            with self.assertRaises(FileExistsError): run.consume_approval(root, a, run.inputs.sha(f))

    def test_freeze_change_refused(self):
        actual = run.snapshot(ROOT)
        actual["counts"]["maximum_requests"] = 1117
        with patch.object(run, "snapshot", return_value=actual):
            with self.assertRaises(ValueError): run.checked_freeze(ROOT)

    def test_raw_capture_tampering_detected(self):
        with tempfile.TemporaryDirectory() as d:
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture")
            s.step(run.fixture_for(s.core))
            (s.directory/"events/0001/transport/0001.raw.bin").write_bytes(b"{}")
            with self.assertRaises(ValueError): run.replay(ROOT, s.directory)

    def test_missing_approval_before_credentials(self):
        with tempfile.TemporaryDirectory() as d, patch.object(run.prior, "read_setting", side_effect=AssertionError("key read")):
            with self.assertRaises(ValueError): run.Session(ROOT, Path(d).resolve()/"run", mode="live")

    def test_approval_scope_and_expiry(self):
        f = run.checked_freeze(ROOT); a = approval(f); now = run.stamp(a["approved_at"])
        self.assertEqual(run.validate_approval(f, a, now)["maximum_attempts"], 1116)
        for field, value in [("protocol_sha256", "wrong"), ("maximum_attempts", 1117), ("stop_threshold_usd", "100"),
                             ("accept_paid_calls", False), ("accept_public_synthetic_disclosure", False)]:
            bad = deepcopy(a); bad[field] = value
            with self.assertRaises(ValueError): run.validate_approval(f, bad, now)
        with self.assertRaises(ValueError): run.validate_approval(f, a, now+timedelta(days=2))

    def test_fixture_cannot_carry_consent(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture", approval={})

    def test_durable_threshold_replay_no_network(self):
        with tempfile.TemporaryDirectory() as d, patch.object(run.prior, "tls", side_effect=AssertionError("network")), patch.object(run.prior, "read_setting", side_effect=AssertionError("key read")):
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture", fixture_threshold="0.01")
            while s.step(run.fixture_for(s.core)) is not None: pass
            r = run.replay(ROOT, s.directory)
            self.assertTrue(r["report_verified"])
            self.assertEqual(r["report"]["live_calls"], 0)
            self.assertEqual(r["report"]["terminal"], "spend_threshold_reached")
            self.assertEqual(len(r["report"]["conversations"]), 216)
            self.assertIsNone(s.step(run.Fixture()))

    def test_timeout_captured_unknown_and_replayed(self):
        with tempfile.TemporaryDirectory() as d:
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture")
            s.step(run.Fixture(fault="connect_timeout"))
            r = run.replay(ROOT, s.directory)
            self.assertEqual(r["report"]["unknown_cost_attempts"], 1)
            self.assertTrue(r["report_verified"])

    def test_interrupt_no_resume(self):
        with tempfile.TemporaryDirectory() as d:
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture")
            with self.assertRaises(KeyboardInterrupt): s.step(run.Fixture(fault="interrupt"))
            with self.assertRaises(ValueError): s.step(run.Fixture())
            r = run.replay(ROOT, s.directory)
            self.assertIsNotNone(r["incomplete_tail"])
            self.assertFalse(r["report_verified"])
            with self.assertRaises(FileExistsError): run.Session(ROOT, s.directory, mode="offline_fixture")

    def test_replay_detects_payload_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture")
            s.step(run.fixture_for(s.core))
            path = s.directory/"events/0001/payload.json"
            path.write_text("{}")
            with self.assertRaises(ValueError): run.replay(ROOT, s.directory)

    def test_no_callable_in_fixture_mode(self):
        with tempfile.TemporaryDirectory() as d:
            s = run.Session(ROOT, Path(d).resolve()/"run", mode="offline_fixture")
            with self.assertRaises(ValueError): s.step(lambda: None)
            self.assertEqual(s.event, 0)


if __name__ == "__main__":
    unittest.main()
