"""Window9-only admission over the frozen eight-journal mixed-protocol chain.

Reuse the S94 request step, transport, scoring, claims, lifecycle and raw replay.
No historical file is changed. Offline preparation grants zero paid authority.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import threading
import time

from scripts import broad_envelope_s94r4 as previous

s = previous.s

VERSION = "s94-window9-deadline-renewal-v1"
FREEZE = "config/broad_envelope_s94r5_frozen_v1.json"
PRICES = "config/broad_price_check_s94r5_2026-11-03.json"
PACKET = "data/audit/s94_window9_decision_packet.json"
READY = "data/audit/s94_window9_renewal_dispatch_readiness_v1.json"
DEADLINE = "2026-11-03T23:00:00Z"
FILES = ("scripts/broad_envelope_s94r5.py", "scripts/broad_launch_s94r5.py",
         "tests/test_broad_envelope_s94r5.py", PRICES, previous.FREEZE, previous.READY,
         "data/audit/s94_window9_ready_decision_packet_v1.json",
         "data/audit/s94_window9_offline_readiness_verification_v1.json",
         "docs/S94_WINDOW9_DEADLINE_RENEWAL_ENDED1800_EN.md",
         "docs/S94_WINDOW9_DEADLINE_RENEWAL_ENDED1800_ZH.md")
read, write, require, sha, now = s.read, s.write, s.require, s.sha, s.now


def snapshot(root):
    root = Path(root)
    parent = previous.checked_freeze(root)
    prices = read(root/PRICES)
    require(prices["verified_at"] == "2026-11-03T21:14:52Z"
            and prices["freshness_hours"] == 24 and prices["deadline"] == DEADLINE
            and prices["authenticated_requests"] == 0, "Exact renewed public evidence required")
    require(prices["models"] == parent["plan"]["price_evidence"]["models"],
            "Renewal cannot change rates, roster or monitoring policy")
    require(parent["admission"]["latest_expiry"] == previous.DEADLINE
            and parent["admission"]["window_number"] == 9,
            "Exact original W9 v1 admission required")
    plan = deepcopy(parent["plan"])
    plan["price_evidence"] = prices
    admission = deepcopy(parent["admission"])
    admission.update(latest_expiry=DEADLINE, price_evidence_extended=True,
                     original_absolute_expiry=previous.DEADLINE,
                     renewal_scope="deadline_and_public_evidence_only")
    return {"version": VERSION, "window9_v1_protocol_sha256": sha(parent),
            "window8_protocol_sha256": parent["window8_protocol_sha256"],
            "s94_protocol_sha256": parent["s94_protocol_sha256"],
            "plan": plan, "admission": admission,
            "files": {p: s.old.digest((root/p).read_bytes())
                      for p in sorted(set(parent["files"]) | set(FILES))}}


def checked_freeze(root):
    f = read(Path(root)/FREEZE)
    require(f["version"] == VERSION and sha(f) == sha(snapshot(root)),
            "Window9 admission binding changed")
    return f


def validate(f, approval, mode, at):
    s.validate(f, approval, mode, at)
    admission = f["admission"]
    require(approval["window_number"] == 9
            and approval["previous"] == admission["previous"]
            and approval["starting_state_sha256"] == admission["starting_state_sha256"]
            and approval["starting_monitoring_usd"] == admission["starting_monitoring_usd"]
            and approval["scope_sha256"] == admission["original_scope_sha256"]
            and s.old.stamp(approval["expires_at"]) <= s.old.stamp(DEADLINE),
            "Only original window9 with exact deadline and mixed-source starting state")


def seed(root, f):
    # Replay all historical records against their own original bindings/times.
    parent = previous.checked_freeze(root)
    require(f["admission"]["previous"] == parent["admission"]["previous"]
            and f["admission"]["starting_state_sha256"] == parent["admission"]["starting_state_sha256"],
            "Exact mixed-protocol predecessor chain required")
    source = previous.seed(root, parent)
    require(s.state_hash(source) == f["admission"]["starting_state_sha256"]
            and s.usd(source.monitored) == "28.353910" and s.usd(source.known) == "23.353910"
            and s.usd(source.reserve) == "5.000000" and 1116+source.attempts == 2300
            and source.pending is None, "Exact W8 ending bank required")
    return source


def payload_bindings(root, f, source, checked_core):
    """Separate byte-identical repeats from the already-frozen B sensitivity arm."""
    rows = {row["id"]: row for row in source.rows}
    bindings = {}
    for rid in f["admission"]["eligible_job_ids"]:
        row = rows[rid]
        require(row["kind"] in {"judge_repeat", "sensitivity_B"}, "Unexpected W9 request kind")
        context = s.old.package.context(root, source.bundle, source.cells, row, source.answers_for(row))
        body = s.old.guard._json_bytes(context["payload"])
        require(checked_core.first_payloads[rid] == body
                and sha(checked_core.contexts[rid]["packet"]) == sha(context["packet"]),
                "Frozen W9 payload/packet differs")
        item = {"kind":row["kind"], "payload_sha256":s.old.digest(body),
                "packet_sha256":sha(context["packet"]),
                "saved_answer_hashes":[sha(t["content"]) for t in context["packet"]["transcript"] if t["role"] == "assistant"]}
        if row["kind"] == "judge_repeat":
            require(body == source.first_payloads[row["repeat_of"]], "Repeat differs from saved first request")
            item.update(same_as_first_request=True, repeat_of=row["repeat_of"])
        else:
            original = s.old.package.context(root, source.bundle, source.cells,
                dict(row, kind="judge_first"), source.answers_for(row))
            require(context["packet"]["transcript"] == original["packet"]["transcript"]
                    and body != s.old.guard._json_bytes(original["payload"]),
                    "Sensitivity must retain answers and use the distinct frozen B packet")
            item.update(same_as_first_request=False, same_saved_answers_as_A=True,
                        frozen_B_sha256=sha(source.bundle["alternative_B"]), no_new_anchor_edit=True)
        bindings[rid] = item
    require(sum(x["kind"] == "judge_repeat" for x in bindings.values()) == 21
            and sum(x["kind"] == "sensitivity_B" for x in bindings.values()) == 20,
            "Expected 21 repeat and 20 frozen sensitivity requests")
    return bindings


def require_readiness(root, f, source=None):
    root = Path(root)
    # Keep the full existing dispatcher/transport/lifecycle evidence gate.
    s.require_readiness(root, s.checked_freeze(root))
    evidence = read(root/READY)
    require(evidence["version"] == VERSION and evidence["protocol_sha256"] == sha(f)
            and evidence["simulation_only"] is True and evidence["live_calls"] == 0
            and evidence["paid_authority"] is False
            and evidence["original_scope_preserved"] is True
            and evidence["eligible_order_preserved"] is True,
            "Window9 rehearsal evidence required")
    directory = s.old.prior.previous.safe_directory(root, Path(evidence["directory"]))
    require(directory.is_relative_to(root/"work/s94r5-rehearsals"),
            "Retained window9 rehearsal required")
    source = source if source is not None else seed(root, f)
    value, checked_core = s._replay_one(root, directory, source, f["admission"]["previous"], f)
    validate(f, read(directory/"manifest.json")["approval"], "offline_fixture",
             read(directory/"manifest.json")["started_at"])
    summary = s.summary(value)
    require(value["report_verified"] and value["incomplete_tail"] is None
            and summary["terminal"] == "declared_window_complete"
            and summary["new_reserved_attempts"] == summary["new_settled_attempts"] == 41
            and summary["cumulative_reserved_attempts"] == 2341
            and value["report"]["ordered_new_job_ids"] == f["admission"]["eligible_job_ids"]
            and summary["live_calls"] == 0 and sha(summary) == evidence["summary_sha256"]
            and evidence["known_no_call_skips_verified"] is True
            and evidence["all21_repeat_payloads_match_source"] is True
            and evidence["all20_sensitivity_payloads_match_frozen_B"] is True,
            "Exact window9 rehearsal verification failed")
    expected = set(f["admission"]["known_no_call_skip_ids"])
    require({rid for rid, x in value["report"]["new_outcomes"].items() if x["status"] == "skipped"} == expected
            and len(expected) == 1, "Known logical skip differs")
    require(payload_bindings(root, f, source, checked_core) == evidence["payload_bindings"],
            "Rehearsal repeat/sensitivity bindings differ")
    require(evidence["source_state_sha256"] == s.state_hash(source), "Rehearsal source state differs")


class Session(s.Session):
    """Only initialization changes; request step, transport and stop logic reuse S94."""
    def __init__(self, root, directory, *, mode, approval, source=None, at=None):
        require(mode in {"live", "offline_fixture"}, "Explicit mode required")
        require(mode != "live" or (source is None and at is None), "No injected live seed/time")
        self.root, self.mode = Path(root).resolve(), mode
        self.freeze = checked_freeze(self.root)
        self.protocol = sha(self.freeze)
        validate(self.freeze, approval, mode, at or now())
        self.directory = s.old.prior.previous.safe_directory(self.root, directory)
        require(not self.directory.exists(), "Fresh output only; no resume")
        if mode == "live":
            require(self.directory == self.root/"work/s94-runs"/approval["run_id"],
                    "Wrong live run path")
        if source is None:
            source = seed(self.root, self.freeze)
        s.bind_start(approval, source, approval["previous"])
        if mode == "live":
            require_readiness(self.root, self.freeze, source)
        self.core = s.Core(source, self.freeze["plan"]["windows"][8])
        self.approval = deepcopy(approval)
        start = at or now()
        validate(self.freeze, approval, mode, start)
        # Same source-scope claim identity as S94, so switching adapters cannot
        # duplicate original window9 even with a fresh run/approval/protocol ID.
        s.consume(self.root, self.directory, approval, mode)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=False)
        s.old.guard._sync_dir(self.directory.parent)
        (self.directory/"events").mkdir(mode=0o700)
        self.started_at, self.started_mono, self.last_at = start, time.monotonic(), start
        write(self.directory/"manifest.json", {
            "version": s.VERSION, "protocol_sha256": self.protocol, "mode": mode,
            "approval": approval, "started_at": start,
            "sources": self.freeze["plan"]["sources"], "resume_allowed": False})
        self.pins = {**self.freeze["files"], FREEZE: s.old.digest((self.root/FREEZE).read_bytes())}
        self.pulse = s.Pulse(self.directory/"lifecycle", self.core, mode)
        self.pulse.emit("admitted_before_credentials")
        self.lock = threading.Lock()
        self.closed = self.poisoned = False


def replay(root, directory):
    root = Path(root).resolve()
    directory = s.old.prior.previous.safe_directory(root, Path(directory))
    f = checked_freeze(root)
    manifest = read(directory/"manifest.json")
    validate(f, manifest["approval"], manifest["mode"], manifest["started_at"])
    value, _ = s._replay_one(root, directory, seed(root, f), f["admission"]["previous"], f)
    return value


def rehearse(root, directory):
    root = Path(root).resolve()
    directory = s.old.prior.previous.safe_directory(root, Path(directory))
    require(directory.is_relative_to(root/"work/s94r5-rehearsals"), "Private rehearsal path required")
    with s.base.fixture_only():
        f = checked_freeze(root)
        source = seed(root, f)
        approval = s.fixture_consent(f, 9, source, f["admission"]["previous"])
        approval["expires_at"] = DEADLINE
        session = Session(root, directory, mode="offline_fixture", approval=approval, source=source)
        while session.step(s.base.fixture_for(session.core)) is not None:
            pass
        value, _ = s._replay_one(root, directory, source, f["admission"]["previous"], f)
        summary = s.summary(value)
        require(summary["report_verified"] and summary["new_settled_attempts"] == 41
                and summary["terminal"] == "declared_window_complete", "Complete mock window required")
        expected = set(f["admission"]["known_no_call_skip_ids"])
        skipped = {rid for rid, outcome in value["report"]["new_outcomes"].items()
                   if outcome["status"] == "skipped"}
        require(skipped == expected and len(skipped) == 1
                and sum(x["status"] == "accepted" for x in value["report"]["new_outcomes"].values()) == 41,
                "Exact no-call skip and logical conservation required")
        bindings = payload_bindings(root, f, source, session.core)
        session.core.preserved()
        s.old.prior.read_setting.assert_not_called()
        s.old.prior.tls.assert_not_called()
        return {"version": VERSION, "protocol_sha256": sha(f), "directory": str(directory),
                "simulation_only": True, "live_calls": 0, "paid_authority": False,
                "original_scope_preserved": session.core.allowed == f["plan"]["windows"][8]["job_ids"],
                "eligible_order_preserved": value["report"]["ordered_new_job_ids"] == f["admission"]["eligible_job_ids"],
                "summary": summary, "summary_sha256": sha(summary),
                "credentials_and_live_transport_blocked": True,
                "known_no_call_skips_verified": True, "skipped_ids": sorted(skipped),
                "all21_repeat_payloads_match_source": True,
                "all20_sensitivity_payloads_match_frozen_B": True,
                "payload_bindings": bindings,
                "source_state_sha256": s.state_hash(source),
                "prior_results_and_missingness_preserved": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["snapshot", "rehearse", "replay", "status"])
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--save", action="store_true", help="Create a new offline freeze/readiness artifact; never overwrite")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    require(not args.save or args.command in {"snapshot", "rehearse"}, "Only offline preparation may save")
    output = root/(READY if args.command == "rehearse" else FREEZE)
    if args.save:
        require(not output.exists(), "New offline artifact only; no overwrite")
    if args.command == "rehearse":
        require(args.directory is not None, "Explicit saved directory required")
        value = rehearse(root, args.directory)
        if args.save:
            write(output, value)
            print(json.dumps({"saved":str(output),"protocol_sha256":value["protocol_sha256"],"summary":value["summary"]}))
        else:print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
        return
    with s.base.prior.offline_only():
        if args.command == "snapshot":
            value = snapshot(root)
        else:
            require(args.directory is not None, "Explicit saved directory required")
            if args.command == "status":
                value = s.status(root, args.directory)
            else:
                value = s.summary(replay(root, args.directory))
    if args.save:
        write(output, value)
        print(json.dumps({"saved":str(output),"protocol_sha256":sha(value),"files":len(value["files"])}))
    else:print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
