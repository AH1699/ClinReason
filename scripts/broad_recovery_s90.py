"""Offline-only remaining S86 preparation: real saved seed, synthetic new replies.

There is deliberately NO live/credential/provider path or automatic successor.
One 762-job scope and its first 120-job window can be rehearsed and replayed.
Original S86 approval, journal, score arithmetic and 421 frozen files stay intact.
"""
import argparse
from contextlib import contextmanager, ExitStack
from copy import copy, deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import threading
import socket
from unittest.mock import patch

from scripts import broad_partial_s89 as prior

old = prior.run
sha, require, read, write = prior.sha, prior.require, old.read, old.write
VERSION = "s90-offline-remaining-rehearsal-v1"
FREEZE = "config/broad_recovery_s90_frozen_v1.json"
PRICES = "config/broad_price_check_s90_2026-10-31.json"
FILES = ("scripts/broad_recovery_s90.py", "scripts/broad_lifecycle_s90.py", "tests/test_broad_recovery_s90.py", PRICES,
         "scripts/broad_partial_s89.py", "tests/test_broad_partial_s89.py", "data/audit/s89_interrupted_partial_readout.json",
         "data/audit/s89_offline_verification.json")
WINDOWS = (120, 762)


@contextmanager
def fixture_only():
    """Permit the built-in mock exchange, never real sockets, TLS or keys."""
    with ExitStack() as stack:
        for obj, name in ((socket, "socket"), (socket, "create_connection"),
                          (old.prior, "read_setting"), (old.prior, "tls"),
                          (old, "Session")):
            stack.enter_context(patch.object(obj, name, side_effect=AssertionError("S90 synthetic transport only")))
        yield


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def seed(root, *, historical=False):
    root = Path(root).resolve()
    with prior.offline_only():
        before = prior.binding(root)
        require(before["journal_tree_sha256"] == prior.TREE, "Source interrupted journal changed")
        saved = read(root / "data/audit/s89_interrupted_partial_readout.json")
        require(saved["verification"]["before_after_binding"] == before, "S89 source binding differs")
        if historical:
            require(sha(prior.audit(root)) == sha(saved), "Full historical/partial replay differs")
        original, cores = old.engine.Engine, []
        def make(*args, **kwargs):
            core = original(*args, **kwargs); cores.append(core); return core
        with patch.object(old.engine, "Engine", side_effect=make):
            checked = old.replay(root, root / prior.DIRECTORY)
        require(len(cores) == 1 and checked["incomplete_tail"] == "before_complete_capture" and
            not checked["report_verified"] and checked["events"] == 470 and checked["report"]["settled_attempts"] == 469,
            "Exact unsettled source prefix required")
        require(before == prior.binding(root), "Source changed during replay")
        core = cores[0]
        census = prior.remaining_plan(core.rows, core.outcomes, core.pending["id"], core.bundle, "20.040325")
        require(sha(census) == sha(saved["remaining_only_proposal"]), "Remaining census changed")
        return core, saved


def plan(root):
    core, saved = seed(root)
    wanted = saved["remaining_only_proposal"]["remaining_job_ids_in_original_order"]
    selected = [r for r in core.rows if r["id"] in set(wanted)]
    require([r["id"] for r in selected] == wanted and len(wanted) == 762, "Remaining order differs")
    windows = {}
    for limit in WINDOWS:
        chosen = selected[:limit]
        costs = old.package.budget(core.bundle, chosen)
        for value in costs.values():
            value["cumulative_monitored_scenario_usd"] = str(Decimal("20.040325") + Decimal(value["incremental_estimated_usd"]))
        windows[str(limit)] = {"scope_sha256": sha(chosen), "maximum_new_attempts": limit,
            "maximum_cumulative_attempts": 1586 + limit, "job_ids": [r["id"] for r in chosen],
            "first_job": chosen[0]["id"], "last_job": chosen[-1]["id"],
            "cost_scenarios": costs, "requires_independent_fresh_approval": True,
            "automatic_next_window": False}
    return {"version": VERSION, "source": prior.binding(Path(root)), "source_readout_sha256": sha(saved),
        "excluded_uncertain_job": core.pending["id"], "source_reused": 457, "source_rejected_preserved": 12,
        "source_reserved": 470, "historical_prior_reserved": 1116, "dependency_skips": saved["remaining_only_proposal"]["dependency_skips"],
        "source_bank": {"known_estimated_usd": "15.040325", "historical_reserves_usd": "4", "pending_470_reserve_usd": "1", "monitoring_usd": "20.040325"},
        "stop_threshold_usd": "35", "reserves_are_charge_bounds": False,
        "window_options": windows, "recommended_window": 120, "selected_window": None,
        "output_limit": 32768, "input_usage_limit": 16000, "request_byte_limit": 65536,
        "price_evidence": read(Path(root) / PRICES), "live_authorized": False, "live_calls_allowed": 0,
        "paid_adapter_implemented": False, "runtime_persistence_beyond_executor_proven": False}


def snapshot(root):
    root = Path(root)
    original = old.checked_freeze(root)
    paths = set(original["files"]) | {old.FREEZE, *FILES}
    return {"version": VERSION, "source_s86_protocol_sha256": sha(original), "plan": plan(root),
            "files": {p: old.digest((root / p).read_bytes()) for p in sorted(paths)}}


def checked_freeze(root):
    value = read(Path(root) / FREEZE)
    require(value["version"] == VERSION and all(old.digest((Path(root) / p).read_bytes()) == h for p, h in value["files"].items()), "S90 frozen dependency changed")
    require(value["plan"]["source"] == prior.binding(Path(root)), "Frozen source changed")
    return value


def check_admission(evidence, admission, at):
    """Synthetic admission guards only; this shape is NOT human paid consent."""
    require(isinstance(admission, dict) and set(admission) == {"simulation_only", "scope_limit", "started_at", "expires_at", "maximum_elapsed_seconds"}, "Invalid fixture admission")
    require(admission["simulation_only"] is True and type(admission["scope_limit"]) is int and admission["scope_limit"] in WINDOWS and
        admission["maximum_elapsed_seconds"] == (3600 if admission["scope_limit"] == 120 else 28800), "Fixture scope differs")
    current, verified = old.stamp(at), old.stamp(evidence["verified_at"])
    require(verified <= current < verified + timedelta(hours=24), "Public evidence stale")
    require(verified <= old.stamp(admission["started_at"]) <= current < old.stamp(admission["expires_at"]) <= verified + timedelta(hours=24), "Fixture expiry invalid")


class Core(old.engine.Engine):
    def __init__(self, source, saved, limit):
        require(type(limit) is int and limit in WINDOWS, "Choose exact fixture scope")
        self.__dict__ = deepcopy(source.__dict__)
        require(self.attempts == 470 and len(self.accounts) == 469 and self.pending is not None, "Wrong seed")
        self.excluded = deepcopy(self.pending)
        self.outcomes[self.excluded["id"]] = {"status": "excluded", "reason": "source_470_unresolved_never_resend"}
        self.pending = None
        self.index += 1
        self.reserve += old.engine.TICKS
        self.monitored = self.known + self.reserve
        self.limit, self.terminal = limit, None
        self.allowed = saved["remaining_only_proposal"]["remaining_job_ids_in_original_order"][:limit]
        self.stop_index = next(i + 1 for i, r in enumerate(self.rows) if r["id"] == self.allowed[-1])
        self.source_outcomes = deepcopy(self.outcomes)
        self.source_answers = deepcopy(self.answers)
        self.source_judgments = deepcopy(self.judgments)
        self.source_payloads = deepcopy(self.first_payloads)
        self.sent = []

    @property
    def new_attempts(self): return self.attempts - 470

    def preserved(self):
        require(all(self.outcomes.get(k) == v for k, v in self.source_outcomes.items()), "Source outcomes changed")
        require(all(self.answers.get(k) == v for k, v in self.source_answers.items()), "Source answers changed")
        require(all(self.judgments.get(k) == v for k, v in self.source_judgments.items()), "Source judgments changed")
        require(all(self.first_payloads.get(k) == v for k, v in self.source_payloads.items()), "Source payloads changed")

    def prepare(self):
        require(self.pending is None, "Outstanding reservation; no duplicate")
        if self.terminal: return None
        if self.new_attempts >= self.limit:
            self.terminal = "window_request_cap"; return None
        all_rows = self.rows
        try:
            self.rows = all_rows[:self.stop_index]
            request = super().prepare()
        finally:
            self.rows = all_rows
        if request is None:
            if self.terminal == "schedule_exhausted": self.terminal = "window_exhausted"
            return None
        rid = request["row"]["id"]
        require(rid in self.allowed and rid not in self.sent and rid not in self.source_outcomes and rid != self.excluded["id"], "Out-of-scope or duplicate request")
        require(not self.sent or self.allowed.index(rid) > self.allowed.index(self.sent[-1]), "Reordered request")
        self.sent.append(rid)
        return request

    def report(self, mode="offline_fixture"):
        require(mode == "offline_fixture", "S90 has no live reporting")
        self.preserved()
        value = super().report(mode)
        source_keys = set(self.source_outcomes)
        value.update(version=VERSION, source_physical_reservations=1586, source_settled=469,
            source_accepted_reused=457, source_rejections_preserved=12, excluded_source_470=self.excluded["id"],
            new_reserved_attempts=self.new_attempts, new_settled_attempts=len(self.accounts)-469,
            cumulative_reserved_attempts=1116+self.attempts, maximum_new_attempts=self.limit,
            maximum_cumulative_attempts=1586+self.limit, source_pending_reserve_usd="1",
            new_unknown_charge_attempts=self.unknown,
            simulated_new_estimate_usd=str(Decimal(self.known)/old.engine.TICKS-Decimal("15.040325")),
            accounting_is_mixed_historical_bank_and_simulated_new_usage=True, live_calls=0,
            source_scores_unchanged=True, full_remaining_scope_complete=self.limit == 762 and self.index == len(self.rows) and self.pending is None,
            new_outcomes={k: v for k, v in self.outcomes.items() if k not in source_keys},
            ordered_new_job_ids=list(self.sent), automatic_next_window=False, paid_authority=False)
        return value


class Pulse:
    """Append-only non-secret observer records; never used as completion proof."""
    def __init__(self, directory, core):
        self.directory, self.core = directory, core
        directory.mkdir(mode=0o700)
        self.lock, self.stop, self.sequence = threading.Lock(), threading.Event(), 0
        self.thread = None

    def emit(self, phase):
        with self.lock:
            self.sequence += 1
            write(self.directory / f"{self.sequence:06d}.json", {"sequence": self.sequence, "at": now(), "phase": phase,
                "new_reserved": self.core.new_attempts, "new_settled": len(self.core.accounts)-469,
                "pending_job": self.core.pending["id"] if self.core.pending else None, "simulation_only": True})

    def start(self, interval=30):
        require(self.thread is None, "Observer already running")
        def loop():
            while not self.stop.wait(interval): self.emit("heartbeat_observation_not_completion")
        self.thread = threading.Thread(target=loop, name="s90-in-process-observer")
        self.thread.start()

    def close(self):
        self.stop.set()
        if self.thread: self.thread.join(timeout=5)


def reservation(core, before, request, at):
    return {"reserved_at": at, "row": request["row"], "index_before": before,
        "new_attempt": core.new_attempts, "cumulative_attempt": 1116+core.attempts,
        "monitoring_ticks_before": core.monitored, "payload_sha256": sha(request["context"]["payload"]),
        "context_sha256": sha(request["context"]), "delivery": "reserved_before_transport", "simulation_only": True}


def settlement(core, result, outcome, directory):
    return {"outcome": outcome, "category": result["category"], "accounting": result["accounting"],
        "capture_hashes": old.prior.previous.capture_hashes(directory), "terminal": core.terminal,
        "known_ticks": core.known, "reserve_ticks": core.reserve, "monitored_ticks": core.monitored,
        "new_attempts": core.new_attempts, "new_unknown_attempts": core.unknown}


class Session:
    def __init__(self, root, directory, *, mode, limit=762, source=None, saved=None, at=None):
        require(mode == "offline_fixture", "S90 offline only; paid execution adapter is not implemented")
        self.root = Path(root).resolve()
        self.directory = old.prior.previous.safe_directory(self.root, directory)
        require(not self.directory.exists(), "Fresh fixture directory; no restart/resume")
        self.freeze = checked_freeze(self.root)
        self.protocol = sha(self.freeze)
        if source is None: source, saved = seed(self.root)
        self.core = Core(source, saved, limit)
        start = at or now()
        deadline = old.stamp(self.freeze["plan"]["price_evidence"]["verified_at"]) + timedelta(hours=24)
        self.admission = {"simulation_only": True, "scope_limit": limit, "started_at": start,
            "expires_at": deadline.isoformat().replace("+00:00", "Z"), "maximum_elapsed_seconds": 3600 if limit == 120 else 28800}
        check_admission(self.freeze["plan"]["price_evidence"], self.admission, start)
        self.directory.mkdir(mode=0o700)
        (self.directory / "events").mkdir(mode=0o700)
        self.pulse = Pulse(self.directory / "lifecycle", self.core)
        self.pulse.emit("constructed_offline_only")
        self.closed = self.poisoned = False
        self.lock = threading.Lock()
        write(self.directory / "manifest.json", {"version": VERSION, "protocol_sha256": self.protocol,
            "mode": mode, "admission": self.admission, "source": self.freeze["plan"]["source"], "resume_allowed": False})

    def step(self, fixture, *, at=None, checkpoint=None):
        with self.lock:
            require(not self.poisoned, "Interrupted writer; no retry/resume")
            if self.closed: return None
            require(type(fixture) is old.Fixture, "Only built-in synthetic transport")
            fixture.check()
            self.poisoned = True
            require(all(old.digest((self.root/p).read_bytes()) == h for p, h in self.freeze["files"].items()), "Frozen file changed before fixture dispatch")
            current = at or now()
            check_admission(self.freeze["plan"]["price_evidence"], self.admission, current)
            if (old.stamp(current)-old.stamp(self.admission["started_at"])).total_seconds() >= self.admission["maximum_elapsed_seconds"]:
                self.core.terminal = "wall_window_boundary"
            before = self.core.index
            request = self.core.prepare()
            if request is None:
                if self.core.terminal == "wall_window_boundary":
                    write(self.directory / "window_stop.json", {"at": current, "reason": "wall_window_boundary", "pending": None, "simulation_only": True})
                write(self.directory / "report.json", self.core.report())
                self.pulse.emit("window_closed_not_authority_for_successor")
                self.closed, self.poisoned = True, False
                return None
            event = self.directory / "events" / f"{self.core.new_attempts:04d}"
            event.mkdir(mode=0o700)
            write(event / "reservation.json", reservation(self.core, before, request, current))
            context = request["context"]
            write(event / "payload.json", context["payload"])
            self.pulse.emit("reserved_before_transport")
            journal = old.capture.CaptureJournal(self.root, event / "transport", 1, self.protocol, "offline_fixture")
            journal.specs = deepcopy(self.core.model_specs)
            def stage(name):
                if checkpoint: checkpoint(name)
            def factory(host, *, timeout):
                require(host == old.capture.ENDPOINTS[context["provider"]][0] and timeout == journal.policy["socket_timeout_seconds"], "Unexpected endpoint")
                stage("reserved_before_connection")
                if fixture.fault == "connect_timeout": raise TimeoutError("Synthetic timeout")
                connection = old.prior.previous.fake._Connection(fixture)
                original_request, original_read = connection.request, connection.response.read
                def request_hook(*args, **kwargs):
                    original_request(*args, **kwargs); stage("after_send_no_response")
                def read_hook(size):
                    if connection.response.offset: stage("partial_capture")
                    return original_read(min(size, 64) if checkpoint else size)
                connection.request, connection.response.read = request_hook, read_hook
                return connection
            result = journal.exchange(context["provider"], context["payload"], self.core.decode,
                credential="S90-SYNTHETIC-NOT-A-KEY", connection_factory=factory)
            stage("after_capture")
            raw_path = event / "transport/0001.raw.bin"
            capture = read(event / "transport/0001.capture.json")
            outcome = self.core.consume(result, raw_path.read_bytes() if raw_path.exists() else b"", http_status=capture["status"])
            write(event / "result.json", settlement(self.core, result, outcome, event / "transport"))
            self.pulse.emit("settled")
            stage("after_settlement")
            if self.core.terminal:
                write(self.directory / "report.json", self.core.report())
                self.closed = True
            self.poisoned = False
            return {"new_event": self.core.new_attempts, "terminal": self.core.terminal, "simulation_only": True}


def replay(root, directory, *, source=None, saved=None):
    root = Path(root).resolve(); directory = old.prior.previous.safe_directory(root, directory)
    before_tree = prior.tree_hash(root, directory)
    freeze = checked_freeze(root); protocol = sha(freeze)
    m = read(directory / "manifest.json")
    require(m == {"version": VERSION, "protocol_sha256": protocol, "mode": "offline_fixture", "admission": m["admission"],
        "source": freeze["plan"]["source"], "resume_allowed": False}, "Manifest mismatch")
    require({"manifest.json", "events", "lifecycle"} <= {p.name for p in directory.iterdir()} <= {"manifest.json", "events", "lifecycle", "report.json", "window_stop.json"}, "Unexpected journal root")
    check_admission(freeze["plan"]["price_evidence"], m["admission"], m["admission"]["started_at"])
    if source is None: source, saved = seed(root)
    core = Core(source, saved, m["admission"]["scope_limit"])
    events = sorted((directory / "events").iterdir())
    require(len(events) <= core.limit and all(e.name == f"{i:04d}" and e.is_dir() for i, e in enumerate(events, 1)), "Invalid event order")
    partial, last_at = None, m["admission"]["started_at"]
    for event in events:
        require(partial is None and core.terminal is None, "Event after interruption or stop")
        names = {p.name for p in event.iterdir()}; order = ["reservation.json", "payload.json", "transport", "result.json"]
        require(names in [set(order[:i]) for i in range(5)], "Orphan artifact")
        before = core.index; request = core.prepare()
        require(request is not None, "Reservation beyond scope")
        partial = "before_reservation"
        if "reservation.json" not in names: continue
        record = read(event / "reservation.json"); at = record["reserved_at"]
        require(old.stamp(at) >= old.stamp(last_at), "Reversed journal time")
        require((old.stamp(at)-old.stamp(m["admission"]["started_at"])).total_seconds() < m["admission"]["maximum_elapsed_seconds"], "Reservation after time window")
        check_admission(freeze["plan"]["price_evidence"], m["admission"], at); last_at = at
        require(sha(record) == sha(reservation(core, before, request, at)), "Reservation binding mismatch")
        partial = "before_payload"
        if "payload.json" not in names: continue
        require((event / "payload.json").read_bytes() == old.guard._json_bytes(request["context"]["payload"]), "Payload differs")
        partial = "before_complete_capture"
        if "transport" not in names: continue
        captured = old.prior.reconstruct_capture(core, event / "transport", protocol, "offline_fixture")
        if captured is None:
            require("result.json" not in names, "Settlement without capture"); continue
        result, raw = captured
        outcome = core.consume(result, raw, http_status=read(event / "transport/0001.capture.json")["status"])
        partial = "capture_replayed_without_settlement"
        if "result.json" not in names: continue
        require(sha(read(event / "result.json")) == sha(settlement(core, result, outcome, event / "transport")), "Raw settlement mismatch")
        partial = None
    terminal = directory / "report.json"
    if terminal.exists():
        require(partial is None, "Terminal report with incomplete tail")
        expected = read(terminal)
        if expected["terminal"] == "wall_window_boundary":
            stop = read(directory / "window_stop.json")
            require(stop == {"at": stop["at"], "reason": "wall_window_boundary", "pending": None, "simulation_only": True}, "Invalid window stop")
            require((old.stamp(stop["at"])-old.stamp(m["admission"]["started_at"])).total_seconds() >= m["admission"]["maximum_elapsed_seconds"], "Premature wall stop")
            core.terminal = "wall_window_boundary"
        else:
            require(not (directory / "window_stop.json").exists(), "Unexpected window stop")
            require(core.terminal is not None or core.prepare() is None, "Premature report")
        require(sha(expected) == sha(core.report()), "Terminal report differs")
    pulses = sorted((directory / "lifecycle").iterdir())
    require(all(p.name == f"{i:06d}.json" and read(p)["sequence"] == i for i,p in enumerate(pulses,1)), "Invalid observer sequence")
    report = core.report()
    require(before_tree == prior.tree_hash(root, directory), "Journal changed during read-only replay")
    return {"version": VERSION, "protocol_sha256": protocol, "source_reused_verified": True, "read_only": True,
        "report_verified": terminal.exists(), "incomplete_tail": partial, "journal_open_or_incomplete": not terminal.exists(),
        "additional_pending_reserve_usd": "1" if core.pending else "0",
        "monitoring_including_new_pending_usd": str(Decimal(core.monitored + (old.engine.TICKS if core.pending else 0))/old.engine.TICKS),
        "live_calls": 0, "simulation_only": True, "report": report, "tree_sha256": before_tree,
        "reserves_are_charge_bounds": False, "restart_or_resume_allowed": False}


def summary(value):
    r = value["report"]
    return {k:v for k,v in value.items() if k != "report"} | {k:r[k] for k in ("terminal", "maximum_new_attempts", "new_reserved_attempts", "new_settled_attempts", "cumulative_reserved_attempts", "source_accepted_reused", "source_rejections_preserved", "source_scores_unchanged", "full_remaining_scope_complete", "simulated_new_estimate_usd", "complete_judge_conversations", "new_unknown_charge_attempts")}


def fixture_for(core):
    clone = copy(core)
    clone.outcomes, clone.contexts, clone.first_payloads = core.outcomes.copy(), core.contexts.copy(), core.first_payloads.copy()
    clone.sent = core.sent.copy()
    if clone.prepare() is None: return old.Fixture()
    return old.Fixture(old.guard._json_bytes(old.fixture_raw(clone)))


def rehearse(root, directory, limit=762):
    with fixture_only():
        source, saved = seed(root, historical=True)
        session = Session(root, directory, mode="offline_fixture", limit=limit, source=source, saved=saved)
        session.pulse.start()
        try:
            while session.step(fixture_for(session.core)) is not None: pass
        finally: session.pulse.close()
        return summary(replay(root, directory, source=source, saved=saved))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["snapshot", "plan", "rehearse", "replay"])
    p.add_argument("--directory", type=Path); p.add_argument("--limit", type=int, choices=WINDOWS, default=762)
    args = p.parse_args(); root = Path(__file__).resolve().parents[1]
    with fixture_only():
        if args.command == "snapshot": value = snapshot(root)
        elif args.command == "plan": value = plan(root)
        elif args.command == "rehearse":
            if args.directory is None: p.error("Fresh directory required")
            value = rehearse(root, args.directory, args.limit)
        else:
            if args.directory is None: p.error("Saved directory required")
            value = summary(replay(root, args.directory))
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__": main()
