"""Fixed S85 scope: serial two-judge state machine, no network or secrets."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

from scripts import prospective_package_s85 as package
from benchmark.spending_s40 import monitoring_delta, TICKS_PER_USD

TICKS = TICKS_PER_USD
guard, score = package.guard, package.old.score


class Engine:
    def __init__(self, root):
        self.root = Path(root)
        self.bundle = package.load(self.root)
        self.cells, self.rows = package.schedule(self.bundle)
        self.index = self.attempts = self.unknown = 0
        self.pending = self.terminal = None
        self.known = int(Decimal("10.269913") * TICKS)
        self.reserve = 4 * TICKS
        self.monitored = self.known + self.reserve
        self.threshold = 35 * TICKS
        self.outcomes, self.answers, self.judgments, self.contexts, self.first_payloads = {}, {}, {}, {}, {}
        self.accounts = []
        self.model_specs = {(m["provider"], m["model"]): deepcopy(m) for m in self.bundle["models"].values()}

    def answers_for(self, row):
        if "cell_id" not in row:
            return {}
        result = {}
        for stage in ("initial", "update"):
            key = (row["cell_id"], stage)
            if key in self.answers:
                record = self.answers[key]
                request = self.contexts[record["job_id"]]
                cell = self.cells[row["cell_id"]]
                family = self.bundle["catalog"][cell["family_id"]]["family"]
                expected = {"cell_id": row["cell_id"], "stage": stage, "model": cell["candidate_model"],
                    "case_hash": package.old.pilot.variant_hash(family, cell["language"]),
                    "answer_sha256": package.sha(record["text"]), "payload_sha256": package.sha(request["payload"])}
                package.require(record["binding"] == expected and self.outcomes[record["job_id"]]["status"] == "accepted",
                                "Candidate answer binding changed")
                result[stage] = record["text"]
        return result

    def prepare(self):
        package.require(self.pending is None, "One request outstanding; no duplicate reservation")
        if self.terminal: return None
        if self.monitored >= self.threshold:
            self.terminal = "cumulative_monitoring_stop"; return None
        if self.attempts >= 1236:
            self.terminal = "new_request_cap"; return None
        self.terminal = "local_preparation_failure"
        while self.index < len(self.rows):
            row = self.rows[self.index]
            if any(self.outcomes.get(dep, {}).get("status") != "accepted" for dep in row["dependencies"]):
                self.outcomes[row["id"]] = {"status": "skipped", "reason": "accepted_dependency_missing"}
                self.index += 1
                continue
            try:
                context = package.context(self.root, self.bundle, self.cells, row, self.answers_for(row))
            except ValueError as exc:
                if str(exc) != "Payload exceeds preserved byte guard; no dispatch": raise
                self.outcomes[row["id"]] = {"status": "skipped", "reason": "request_byte_guard"}
                self.index += 1
                continue
            body = guard._json_bytes(context["payload"])
            if "repeat_of" in row:
                package.require(self.first_payloads[row["repeat_of"]] == body, "Repeat request differs")
            self.first_payloads[row["id"]] = body
            self.contexts[row["id"]] = context
            self.pending = deepcopy(row)
            self.attempts += 1  # Reserved attempt counts even if delivery becomes uncertain.
            self.terminal = None
            return {"row": deepcopy(row), "context": deepcopy(context)}
        self.terminal = "schedule_exhausted"
        return None

    def decode(self, raw):
        row = self.pending
        context = self.contexts[row["id"]]
        if row["kind"] == "candidate":
            return package.workflow.decode_candidate(raw, context["provider"], context["model"])
        return package.decode_judge(raw, context["provider"], context["model"], context["packet"])

    def consume(self, result, raw, *, http_status=None):
        from scripts.transport_s46 import strict_json
        package.require(self.pending is not None and self.terminal is None, "No active settlement")
        self.terminal = "local_settlement_failure"
        row, context = self.pending, self.contexts[self.pending["id"]]
        delta = monitoring_delta(result["accounting"], context["provider"])["delta_ticks"]
        self.accounts.append(deepcopy(result["accounting"]))
        stop = None
        if delta is None:
            self.unknown += 1
            self.reserve += TICKS  # Bookkeeping only, never a charge bound.
            stop = "unknown_delivery_or_cost"
        else:
            self.known += delta
        self.monitored = self.known + self.reserve
        if http_status in {401, 402, 403, 429}:
            stop = "authentication_funding_permission_or_rate_limit"
        if result["category"] == "model_identity": stop = "unexpected_model_identity"
        if result["category"] == "usage_accounting": stop = "unrecognized_usage_accounting"
        if result["accepted"]:
            parsed = self.decode(strict_json(raw))
            package.require(delta is not None and package.sha(parsed) == package.sha(result["result"]),
                            "Settlement/captured result mismatch")
            if row["kind"] == "candidate":
                cell = self.cells[row["cell_id"]]
                family = self.bundle["catalog"][cell["family_id"]]["family"]
                self.answers[row["cell_id"], row["stage"]] = {"job_id": row["id"], "text": parsed["text"],
                    "binding": {"cell_id": row["cell_id"], "stage": row["stage"], "model": row["model"],
                    "case_hash": package.old.pilot.variant_hash(family, cell["language"]),
                    "answer_sha256": package.sha(parsed["text"]), "payload_sha256": package.sha(context["payload"])}}
            else:
                self.judgments[row["id"]] = parsed
            outcome = {"status": "accepted", "category": result["category"]}
        else:
            outcome = {"status": "rejected", "category": result["category"], "numeric_score": None}
        self.outcomes[row["id"]] = outcome
        self.index += 1
        self.pending = None
        self.terminal = stop or ("cumulative_monitoring_stop" if self.monitored >= self.threshold else
                                 "new_request_cap" if self.attempts >= 1236 else None)
        return deepcopy(outcome)

    def report(self, mode):
        rows = {r["id"]: r for r in self.rows}
        pair_counts, pairs = {}, []
        for judge in self.bundle["plan"]["judges"]:
            for kind in ("judge_first", "judge_repeat"):
                complete = 0
                for cid, cell in self.cells.items():
                    relevant = [r for r in self.rows if r["kind"] == kind and r.get("cell_id") == cid and r["model"] == judge]
                    if not relevant: continue
                    available = {r["stage"]: self.judgments[r["id"]] for r in relevant if r["id"] in self.judgments}
                    value = None
                    if set(available) == {"initial", "update"}:
                        entry = self.bundle["catalog"][cell["family_id"]]
                        answers = self.answers_for(relevant[0])
                        full = package.workflow.full_packet(entry["family"], entry["anchors"], cell["language"],
                                                            answers["initial"], answers["update"])
                        value = score.combine(available["initial"], available["update"], full,
                                              {"version": score.VERSION, **score.ARITHMETIC})
                        complete += 1
                    pairs.append({"cell_id": cid, "judge": judge, "kind": kind, "complete": value is not None,
                        "score": value if mode == "live" else None,
                        "simulation_only": mode != "live", "clinical_review_pending": True})
                pair_counts[kind + ":" + judge] = complete
        return {"version": "s86-durable-two-judge-v1", "mode": mode, "live_calls": self.attempts if mode == "live" else 0,
            "measured_model_scores": mode == "live", "simulation_only": mode != "live", "clinical_validation": False,
            "terminal": self.terminal, "new_reserved_attempts": self.attempts,
            "cumulative_reserved_attempts": 1116 + self.attempts, "maximum_new_attempts": 1236,
            "maximum_cumulative_attempts": 2352, "pending_attempt": self.pending["id"] if self.pending else None,
            "settled_attempts": len(self.accounts), "logical_outcomes": dict(Counter(v["status"] for v in self.outcomes.values())),
            "accepted_by_kind": dict(Counter(rows[k]["kind"] for k, v in self.outcomes.items() if v["status"] == "accepted")),
            "unreached_jobs": len(self.rows) - len(self.outcomes), "complete_judge_conversations": pair_counts,
            "known_estimated_usd": str(Decimal(self.known) / TICKS), "unknown_charge_reserves_usd": str(Decimal(self.reserve) / TICKS),
            "monitoring_usd": str(Decimal(self.monitored) / TICKS), "new_unknown_charge_attempts": self.unknown,
            "historical_unknown_charge_attempts": 4, "hard_ceiling": False, "final_request_overrun_possible": True,
            "historical_hold_instances": 348, "new_unreviewed_language_requirements": 56,
            "pairs": pairs, "outcomes": deepcopy(self.outcomes), "score_rescaling": False}
