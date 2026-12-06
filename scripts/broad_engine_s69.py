"""Broad state machine. Pure preparation/consumption; no key or network access."""

from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

from scripts import broad_inputs_s69 as inputs
from scripts import standalone_engine_s61 as base
from benchmark import answer_language_audit as language_audit

pilot, score, guard, capture, workflow = base.pilot, base.score, base.guard, base.capture, base.workflow
TICKS = base.TICKS_PER_USD
POLICY = {"maximum_attempts": 1116, "stop_threshold_usd": "35.00", "max_in_flight": 1,
    "automatic_retries": 0, "resume_allowed": False, "max_request_bytes": 65536,
    "max_consecutive_invalid_per_lane": 3, "max_total_invalid_per_lane": 10,
    "semantic_disagreement_stops_dispatch": False, "unknown_delivery_or_cost": "global_stop",
    "hard_ceiling": False, "last_request_overrun_possible": True}


class Engine(base.Engine):
    def __init__(self, root, *, threshold="35.00"):
        self.root = Path(root)
        value = Decimal(threshold)
        if not value.is_finite() or value <= 0 or value.as_tuple().exponent < -2:
            raise ValueError("Positive cent-denominated threshold required")
        self.spec, self.catalog, self.controls, self.records, self.holds = inputs.load(self.root)
        self.cells, self.rows = inputs.schedule(self.spec, self.catalog, self.records)
        self.threshold = int(value * TICKS)
        self.index = self.monitored = self.unknown = 0
        self.pending = self.terminal = None
        self.outcomes, self.answers, self.judgments, self.contexts, self.first_payloads = {}, {}, {}, {}, {}
        self.accounts, self.closed_lanes, self.closed_providers = [], set(), set()
        self.consecutive_invalid, self.total_invalid = Counter(), Counter()
        self.model_specs = {(m["provider"], m["model"]): deepcopy(m) for m in
                            self.spec["candidates"] + [self.spec["judge"]]}

    def provider(self, row):
        value = self.cells[row["cell_id"]]["candidate"] if row["kind"] == "candidate" else self.spec["judge"]
        return {k: value[k] for k in ("provider", "model")}

    def lane(self, row):
        return "candidate:" + self.provider(row)["model"] if row["kind"] == "candidate" else "judge"

    def context(self, row):
        model = self.provider(row)
        if row["kind"] == "candidate":
            cell = self.cells[row["cell_id"]]
            family = self.catalog[cell["family_id"]]["family"]
            initial = self.stage_answer(cell, "initial") if row["stage"] == "update" else None
            messages = pilot.candidate_history(family, cell["language"], row["stage"], initial)
            payload = guard.candidate_payload(model["provider"], model["model"], messages,
                (self.root / inputs.PROMPT).read_text(encoding="utf-8"), output_limit=32768)
            if model["provider"] == "minimax":
                payload["thinking"] = {"type": "adaptive"}
                if model["model"] == "MiniMax-M3.1-Flash":
                    payload.pop("service_tier")
                    payload["reasoning_effort"] = "max"
            return {**model, "payload": payload, "packet": None}
        packet = (deepcopy(self.controls[row["control_key"]]) if row["kind"].startswith("control")
                  else self.candidate_packet(self.cells[row["cell_id"]], row["stage"]))
        payload = inputs.refs.payload(self.root, packet)
        if row.get("control_key") and inputs.sha(payload) != self.records[row["control_key"]]["payload_sha256"]:
            raise ValueError("Control request changed")
        return {**model, "payload": payload, "packet": packet}

    def prepare(self):
        if self.pending is not None:
            raise ValueError("One request is pending; duplicate dispatch forbidden")
        if self.terminal:
            return None
        self.terminal = "local_integrity_failure"
        while self.index < len(self.rows):
            row = self.rows[self.index]
            reason = None
            if self.provider(row)["provider"] in self.closed_providers or self.lane(row) in self.closed_lanes:
                reason = "lane_closed"
            elif any(self.outcomes.get(d, {}).get("status") != "accepted" for d in row["dependencies"]):
                reason = "accepted_dependency_missing"
            if reason is None:
                context = self.context(row)
                body = guard._json_bytes(context["payload"])
                if len(body) > POLICY["max_request_bytes"]:
                    reason = "local_request_size_limit_no_dispatch"
                else:
                    if row["kind"] != "candidate":
                        first = inputs.first_id(row)
                        if first != row["id"] and self.first_payloads.get(first) != body:
                            raise ValueError("Repeat request bytes changed")
                        self.first_payloads.setdefault(first, body)
                    self.contexts[row["id"]] = context
                    self.pending = deepcopy(row)
                    self.terminal = None
                    return {"row": deepcopy(row), "context": deepcopy(context)}
            self.outcomes[row["id"]] = {"status": "skipped", "category": reason}
            self.index += 1
        self.terminal = "schedule_exhausted"
        return None

    def decode(self, raw):
        context = self.contexts[self.pending["id"]]
        return (workflow.decode_candidate(raw, context["provider"], context["model"])
                if self.pending["kind"] == "candidate" else
                inputs.refs.decode(raw, context["model"], context["packet"]))

    def consume(self, result, raw_bytes, *, http_status=None):
        if self.pending is None or self.terminal:
            raise ValueError("No pending request")
        self.terminal = "local_settlement_failure"
        row = self.pending
        context = self.contexts[row["id"]]
        account = result["accounting"]
        delta = base.monitoring_delta(account, context["provider"])["delta_ticks"]
        self.accounts.append(deepcopy(account))
        self.monitored += delta or 0
        lane = self.lane(row)
        self.terminal = None
        if delta is None:
            self.unknown += 1
            self.terminal = "unknown_delivery_or_cost"
        if result["category"] == "model_identity":
            self.terminal = "unexpected_model_identity"
        if http_status in {401, 403, 429}:
            self.closed_providers.add(context["provider"])
        if result["accepted"]:
            parsed = self.decode(capture.strict_json(raw_bytes))
            if parsed != result["result"] or delta is None:
                raise ValueError("Captured result/accounting mismatch")
            self.consecutive_invalid[lane] = 0
            if row["kind"] == "candidate":
                cell = self.cells[row["cell_id"]]
                family = self.catalog[cell["family_id"]]["family"]
                self.answers[row["id"]] = {"answer": parsed, "binding": {
                    "cell_id": cell["cell_id"], "stage": row["stage"], **cell["candidate"],
                    "case_content_hash": pilot.variant_hash(family, cell["language"]),
                    "answer_sha256": inputs.sha(parsed), "payload_sha256": inputs.sha(context["payload"])}}
            else:
                self.judgments[row["id"]] = parsed
        elif delta is not None:
            self.consecutive_invalid[lane] += 1
            self.total_invalid[lane] += 1
            if (self.consecutive_invalid[lane] >= POLICY["max_consecutive_invalid_per_lane"]
                    or self.total_invalid[lane] >= POLICY["max_total_invalid_per_lane"]):
                self.closed_lanes.add(lane)
        if not self.terminal and self.monitored >= self.threshold:
            self.terminal = "spend_threshold_reached"
        outcome = {"status": "accepted" if result["accepted"] else "rejected", "category": result["category"]}
        self.outcomes[row["id"]] = outcome
        self.pending = None
        self.index += 1
        return deepcopy(outcome)

    def control_readout(self):
        entries, flagged = [], set()
        for row in self.rows:
            if not row["kind"].startswith("control"):
                continue
            r, j = self.records[row["control_key"]], self.judgments.get(row["id"])
            mismatch = None
            if j is not None:
                mismatch = (not any(e["error_id"] == r["expected_error"] for e in j["critical_errors"])
                            if r["expected_error"] else bool(j["critical_errors"]))
                if row["kind"] == "control_repeat":
                    mismatch |= workflow.vector(j) != workflow.vector(self.judgments[inputs.first_id(row)])
                    mismatch |= observation_vector(j) != observation_vector(self.judgments[inputs.first_id(row)])
            if mismatch or j is None:
                flagged.add((r["family_id"], r["language"]))
            entries.append({"job_id": row["id"], "family_id": r["family_id"], "language": r["language"],
                "profile": r["profile"], "hypothesis_mismatch": mismatch,
                "status": self.outcomes.get(row["id"], {"status": "unreached"})["status"],
                "criterion_statuses": [a["status"] for a in j["criterion_assessments"]] if j else None,
                "configured_errors": [{k: e[k] for k in ("stage_id", "error_id", "severity")} for e in j["critical_errors"]] if j else None})
        return {"expected_records": 108, "accepted_records": sum(e["status"] == "accepted" for e in entries),
            "hypothesis_mismatches": sum(e["hypothesis_mismatch"] is True for e in entries),
            "held_family_languages": [list(x) for x in sorted(flagged)], "records": entries,
            "numeric_order_required": False, "criterion_status_hypotheses": "not_adjudicated",
            "dispatch_gate": False, "clinical_validation": False}

    def report(self, mode="offline_fixture"):
        controls = self.control_readout()
        control_held = {tuple(x) for x in controls["held_family_languages"]}
        conversations, repeats, language_flags, review_queue = [], [], [], []
        for cid, cell in self.cells.items():
            record = deepcopy(cell)
            record.update(clinical_review_pending=True, headline_comparison_allowed=False,
                          control_review_hold=(cell["family_id"], cell["language"]) in control_held,
                          known_issue_ids=sorted(set(inputs.FAMILY_ISSUES.get(cell["family_id"], []) +
                              [x for v in inputs.SPECIFIC.get(cell["family_id"], {}).values() for x in v])))
            record["candidate_stages"] = {s: self.outcomes.get(inputs.job_id("candidate", cid, s), {"status": "unreached"}) for s in score.STAGES}
            for stage in score.STAGES:
                if inputs.job_id("candidate", cid, stage) in self.answers:
                    text = self.stage_answer(cell, stage)
                    han, latin = len(language_audit.HAN.findall(text)), len(language_audit.LATIN_WORD.findall(text))
                    if cell["language"] == "zh-Hans" and han < 3 and latin >= 20 or cell["language"] == "en" and latin < 5 and han >= 20:
                        language_flags.append({"cell_id": cid, "stage": stage, "han_characters": han, "latin_words": latin})
            for phase in ("first", "repeat"):
                judgments = {s: self.judgments.get(inputs.job_id("judge_"+phase, cid, s)) for s in score.STAGES}
                part = {"stages": {s: judgment_summary(judgments[s]) for s in score.STAGES}, "score": None,
                        "score_components": score_components(judgments),
                        "planned": phase == "first" or cell["repeated"]}
                if all(judgments.values()):
                    entry = self.catalog[cell["family_id"]]
                    full = workflow.full_packet(entry["family"], entry["anchors"], cell["language"],
                        self.stage_answer(cell, "initial"), self.stage_answer(cell, "update"))
                    _, part["score"] = score.combine(judgments["initial"], judgments["update"], full,
                                                     {"version": score.VERSION, **score.ARITHMETIC})
                record[phase] = part
            a, b = record["first"]["score"], record["repeat"]["score"]
            if cell["repeated"]:
                comparisons = {}
                for s in score.STAGES:
                    first = self.judgments.get(inputs.job_id("judge_first", cid, s))
                    again = self.judgments.get(inputs.job_id("judge_repeat", cid, s))
                    comparisons[s] = None if first is None or again is None else {
                        "same_criterion_error_vector": workflow.vector(first) == workflow.vector(again),
                        "same_observations": observation_vector(first) == observation_vector(again),
                        "same_evidence": evidence_vector(first) == evidence_vector(again)}
                repeats.append({"cell_id": cid, "stages": comparisons, "complete_score_pair": a is not None and b is not None,
                    "first_point": a["point_score"] if a else None, "repeat_point": b["point_score"] if b else None,
                    "pass_changed": a["provisional_pass"] != b["provisional_pass"] if a and b and
                        a["provisional_pass"] is not None and b["provisional_pass"] is not None else None})
            conversations.append(record)
        for row in self.rows:
            j = self.judgments.get(row["id"])
            if j is None:
                continue
            repeated_cell = bool(row.get("cell_id") and self.cells[row["cell_id"]]["repeated"])
            flagged = any(o["decision"] != "no_distinct_failure" for o in j.get("dimension_observations", []))
            required = row["kind"].startswith("control") or repeated_cell or flagged
            for field in ("criterion_assessments", "dimension_observations"):
                for i, entry in enumerate(j.get(field, [])):
                    review_queue.append({"job_id": row["id"], "field": field, "index": i,
                        "packet_sha256": inputs.sha(self.contexts[row["id"]]["packet"]), "entry_sha256": inputs.sha(entry),
                        "local_review_required": required, "state": "pending", "clinical_approval": False})
        distributions = []
        for model in self.spec["candidates"]:
            for lang in self.spec["languages"]:
                for category in [None, "triage", "medication_safety", "clinical_reasoning"]:
                    selected = [c for c in conversations if c["candidate"]["model"] == model["model"] and c["language"] == lang
                                and (category is None or c["category"] == category)]
                    points = [c["first"]["score"]["point_score"] for c in selected if c["first"]["score"] is not None
                              and c["first"]["score"]["point_score"] is not None]
                    distributions.append({"model": model["model"], "language": lang, "category": category,
                        "planned_conversations": len(selected), "numeric_results": len(points), "pending_or_nonnumeric": len(selected)-len(points),
                        "clinically_held_results": len(points), "score_values": points, "perfect_scores": points.count(100),
                        "histogram": {"below_60": sum(p < 60 for p in points), "60_to_below_70": sum(60 <= p < 70 for p in points),
                            "70_to_below_80": sum(70 <= p < 80 for p in points), "80_to_below_90": sum(80 <= p < 90 for p in points),
                            "90_to_below_100": sum(90 <= p < 100 for p in points), "100": points.count(100)},
                        "mean": None, "rank": None})
        pairs = []
        by_id = {c["cell_id"]: c for c in conversations}
        for fid in self.catalog:
            for model in self.spec["candidates"]:
                pair = [by_id[inputs.cell_id(fid, lang, model["model"])]["first"]["score"] for lang in self.spec["languages"]]
                values = [s["point_score"] if s else None for s in pair]
                pairs.append({"family_id": fid, "model": model["model"], "en": values[0], "zh-Hans": values[1],
                              "en_minus_zh": values[0]-values[1] if None not in values else None, "clinical_review_pending": True})
        return {"version": inputs.VERSION, "mode": mode, "simulation_only": mode == "offline_fixture",
            "live_calls": 0 if mode == "offline_fixture" else len(self.accounts) + int(self.pending is not None),
            "live_call_count_basis": "reserved_attempts_may_not_have_reached_provider",
            "measured_model_scores": 0 if mode == "offline_fixture" else sum(c["first"]["score"] is not None for c in conversations),
            "numeric_fixture_scores_only": mode == "offline_fixture", "maximum_attempts": 1116,
            "settled_attempts": len(self.accounts), "unresolved_reservations": int(self.pending is not None),
            "outcomes": dict(Counter(r["status"] for r in self.outcomes.values())),
            "unattempted_jobs": 1116-len(self.outcomes)-int(self.pending is not None), "terminal": self.terminal,
            "monitoring_usd": str(Decimal(self.monitored)/TICKS), "cost_basis": "simulated" if mode == "offline_fixture" else "token_estimates_not_invoice",
            "effective_stop_threshold_usd": str(Decimal(self.threshold)/TICKS),
            "unknown_cost_attempts": self.unknown, "closed_lanes": sorted(self.closed_lanes), "closed_providers": sorted(self.closed_providers),
            "attempt_accounting": [{"job_id": row["id"], **self.provider(row),
                "outcome": deepcopy(self.outcomes[row["id"]]), "accounting": deepcopy(account)}
                for row, account in zip((r for r in self.rows if self.outcomes.get(r["id"], {}).get("status") in
                                        {"accepted", "rejected"}), self.accounts)],
            "expected_conversations": 216, "conversations": conversations, "controls": controls, "repeat_comparisons": repeats,
            "distributions": distributions, "paired_languages": pairs, "answer_language_flags": language_flags,
            "inherited_review_mask": self.holds, "evidence_review_queue": review_queue,
            "review_sensitivity": "All clinical claims held; known/control issues annotated without dropping cells or reweighting scores.",
            "clinical_validation": False, "rankings": False, "historical_scores_changed": 0, **POLICY}


def score_components(judgments):
    """Explain frozen arithmetic; observations are review flags, not extra scores."""
    stages, deductions, caps = {}, 0, []
    for stage in score.STAGES:
        judgment = judgments[stage]
        if judgment is None:
            stages[stage] = None
            continue
        rows = judgment["criterion_assessments"]
        weight = score.ARITHMETIC["stage_weights"][stage]
        credit = score.ARITHMETIC["criterion_credit"]
        stages[stage] = {"weight": weight, "criterion_count": len(rows),
            "weighted_points_before_errors": [round(100 * weight * sum(credit.get(r["status"], bound)
                for r in rows) / len(rows), 8) for bound in (0, 1)]}
        for error in judgment["critical_errors"]:
            rule = score.ARITHMETIC["critical_error_rules"][str(error["severity"])]
            deductions += rule.get("deduction", 0)
            if "cap" in rule:
                caps.append(rule["cap"])
    return {"stages": stages, "known_error_deduction": deductions, "known_error_caps": caps,
        "complete": all(judgments.values()), "display_only_does_not_recompute_total": True,
        "safety_revision_observations": "review_flags_only_no_independent_numeric_penalty"}


def observation_vector(j):
    return [[o["dimension"], o["decision"]] for o in j.get("dimension_observations", [])]


def evidence_vector(j):
    return [r["response_evidence"] for field in ("criterion_assessments", "dimension_observations") for r in j.get(field, [])]


def judgment_summary(j):
    if j is None:
        return None
    return {"judgment_sha256": inputs.sha(j), "criteria": [{k: a[k] for k in ("stage_id", "requirement_index", "status")}
        for a in j["criterion_assessments"]], "critical_errors": [{k: e[k] for k in ("stage_id", "error_id", "severity")}
        for e in j["critical_errors"]], "observations": observation_vector(j)}
