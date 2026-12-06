"""Finite nine-window S86+S91 continuation; no automatic successor or consent.

New version of the S91 single-use adapter. Historical files are imported only.
Each live invocation requires separate exact owner consent; fixtures cannot
authorize live dispatch. Public planning/replay paths never read credentials.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import threading
import time
from unittest.mock import patch
from uuid import UUID, uuid4

from scripts import broad_window_s91 as prev
from scripts import broad_tail_s93 as source93
from scripts import broad_readout_s93 as audit93

old, base = prev.old, prev.base
read, write, require, sha, now = prev.read, prev.write, prev.require, prev.sha, base.now
VERSION = "s94-finite-nine-window-v1"
FREEZE = "config/broad_envelope_s94_frozen_v1.json"
PRICES = "config/broad_price_check_s94_2026-11-01.json"
READY = "data/audit/s94_dispatch_rehearsal.json"
FILES = ("scripts/broad_envelope_s94.py", "scripts/broad_launch_s94.py", "scripts/broad_rehearse_s94.py",
    "tests/test_broad_envelope_s94.py", PRICES, "scripts/broad_readout_s93.py", "tests/test_broad_readout_s93.py",
    "data/audit/s93_closed_readout.json", "data/audit/s93_closed_verification.json")
FLAGS = prev.FLAGS | {"accept_dependency_skips_without_refill", "accept_finite_envelope_limit", "accept_no_confirmation_tuning"}
SCALAR = {"authority_kind", "approval_id", "run_id", "protocol_sha256", "scope_sha256", "source_binding_sha256",
    "window_number", "previous", "starting_state_sha256", "approved_at", "expires_at", "approved_by",
    "authorization_evidence", "maximum_new_attempts", "maximum_cumulative_attempts", "starting_monitoring_usd",
    "stop_threshold_usd", "maximum_elapsed_seconds"}


def usd(ticks): return format(Decimal(ticks)/old.engine.TICKS, ".6f")


SOURCE_TREE = "066fbe1beaf2b4a1db5e32d67c8768beb74d8a3ce57ae12df495b414a1a222ef"
SOURCE_PROTOCOL = "e1700c071a0a7325f26e7aa22f8f5c47f72603f925d2879ba05ba1237b594ac0"


def source_binding(root):
    root = Path(root)
    previous = source93.audit92.closed_binding(root)
    directory = root/audit93.DIRECTORY
    tree = base.prior.tree_hash(root,directory)
    require(tree == SOURCE_TREE, "Expected S93 journal changed")
    exit_record = read(root/"work/s93-launches"/audit93.RUN/"exit_observation.json")
    require(exit_record["exit_code"] == 0 and exit_record["report_present"] and exit_record["mode"] == "live"
        and not exit_record["automatic_restart"] and not exit_record["automatic_next_window"], "Closed S93 launcher required")
    stop = read(directory/"stop.json")
    require(stop["reason"] == "declared_window_complete" and stop["elapsed_seconds"] < 3600, "Unexpected S93 boundary")
    parent = source93.checked_freeze(root)
    require(sha(parent) == SOURCE_PROTOCOL and len(parent["files"]) == 452, "Expected S93 frozen bindings required")
    return {"previous":previous,"s93_tree_sha256":tree,
        "s93_file_count":sum(p.is_file() for p in directory.rglob("*")),
        "s93_protocol_sha256":sha(parent),"exit_observation":exit_record,"stop":stop}


def initial_seed(root):
    with base.prior.offline_only():
        source_binding(Path(root))
        value, core = source93._replay_one(Path(root),Path(root)/audit93.DIRECTORY,
            source93.initial_seed(root),[],source93.checked_freeze(root))
        require(value["report_verified"] and value["tree_sha256"] == SOURCE_TREE
            and not value["journal_open_or_incomplete"] and value["incomplete_tail"] is None
            and value["report"]["terminal"] == "declared_window_complete"
            and value["report"]["declared_window_traversed"], "Verified closed S93 seed required")
        require(core.attempts == 710 and len(core.accounts) == 709 and core.pending is None
            and usd(core.monitored) == "22.591073" and usd(core.known) == "17.591073"
            and state_hash(core) == "ab509d982e838b0bb8a32a043526071993490dea39ebbaedd148616acec684a3",
            "Source accounting or state differs")
        return core


def eligible(rows, outcomes):
    available = {k for k,v in outcomes.items() if v["status"] == "accepted"}
    selected, skipped = [], []
    for row in rows:
        if row["id"] in outcomes: continue
        missing = [d for d in row["dependencies"] if d not in available]
        if missing: skipped.append({"id": row["id"], "missing": missing})
        else: selected.append(row); available.add(row["id"])
    return selected, skipped, available


def plan(root):
    root = Path(root); binding = source_binding(root)
    bundle = old.package.load(root); cells, rows = old.package.schedule(bundle)
    require(sha(rows) == read(root/old.FREEZE)["schedule_sha256"], "Original schedule changed")
    outcomes = read(root/audit93.DIRECTORY/"report.json")["outcomes"]
    selected, skipped, available = eligible(rows, outcomes)
    require(len(rows) == 1236 and len(selected) == 522 and len(skipped) == 4 and len(outcomes) == 710,
        "Remaining census differs")
    require(sha(selected) == "1e8d3bac0eca5c9d5441c4ac7462b1c869b9a27e8a2982e364b882b8b7b83ef9", "Remaining scope changed")
    prices = read(root/PRICES)
    rates = {m["model"]: m for m in read(root/"config/broad_pricing_s85_2026-10-31.json")["models"]}
    require(set(rates) == {m["model"] for m in prices["models"]}, "Price roster changed")
    require(all(Decimal(m["input_usd_per_million"]) == Decimal(rates[m["model"]]["input_per_million"])
        and Decimal(m["output_usd_per_million"]) == Decimal(rates[m["model"]]["output_per_million"])
        for m in prices["models"]), "New rates require separate accounting design")
    def cost(chosen):
        result = old.package.budget(bundle, chosen)
        for x in result.values():
            x["cumulative_monitored_scenario_usd"] = str(Decimal("22.591073")+Decimal(x["incremental_estimated_usd"]))
        return result
    windows = []
    for i in range(9):
        chosen = selected[i*60:(i+1)*60]
        windows.append({"number": i+1, "maximum_new_attempts": len(chosen), "maximum_cumulative_attempts": 1826+min((i+1)*60,522),
            "scope_sha256": sha(chosen), "job_ids": [r["id"] for r in chosen],
            "by_kind": dict(Counter(r["kind"] for r in chosen)),
            "incremental_cost_scenarios_usd": {k:v["incremental_estimated_usd"] for k,v in cost(chosen).items()},
            "maximum_elapsed_seconds": 3600, "independent_fresh_approval_required": True})
    confirmation = set(bundle["split"]["confirmation_family_ids"])
    splits = Counter()
    for row in selected:
        fid = cells[row["cell_id"]]["family_id"] if "cell_id" in row else bundle["records"][row["control_key"]]["family_id"]
        splits["confirmation" if fid in confirmation else "development"] += 1
    optimistic = {}
    for judge in bundle["plan"]["judges"]:
        for kind in ("judge_first", "judge_repeat"):
            pairs = {r["cell_id"] for r in rows if r["kind"] == kind and r["model"] == judge}
            optimistic[kind+":"+judge] = sum(all(r["id"] in available for r in rows if r["kind"] == kind
                and r["model"] == judge and r["cell_id"] == cid) for cid in pairs)
    return {"sources": binding, "schedule_sha256": sha(rows), "scope_sha256": sha(selected),
        "starting_physical_reservations": 1826, "maximum_new_attempts": 522, "maximum_cumulative_attempts": 2348,
        "source_accepted": 692, "source_rejected": 17, "excluded_unknown": 1,
        "source_monitoring_usd": "22.591073", "source_known_estimate_usd": "17.591073", "source_reserves_usd": "5",
        "cumulative_stop_usd": "35", "monitoring_headroom_usd": "12.408927", "hard_ceiling": False,
        "dependency_skips": skipped, "by_kind": dict(Counter(r["kind"] for r in selected)), "by_split": dict(splits),
        "cost_scenarios": cost(selected), "optimistic_full_scores": optimistic, "windows": windows,
        "candidates": bundle["plan"]["candidates"], "judges": bundle["plan"]["judges"], "price_evidence": prices,
        "early_stop_policy": "Halt envelope for reconciliation and a genuine owner decision. No resume, refill, replacement or tenth window.",
        "next_window_policy": "Only after previous fixed range is completely traversed, raw replay verifies closure, and separate exact fresh approval is obtained. Never automatic.",
        "dispositions": {"pass": "Eligible-window execution and integrity only; all manifest jobs accepted, known cost and verified closure.",
            "fail": "Integrity, privacy or enforcement violation; stop and preserve.",
            "inconclusive": "Any rejected/missing/unknown required evidence, early stop, unresolved anchor, weak confirmation or judge disagreement. Original missingness persists even after optimistic completion."},
        "stress_caveat": "20k input sensitivity exceeds retained16k reported-input guard; not an executable completion prediction or cost bound.",
        "paid_authority": False, "live_allowance": 0, "automatic_next_window": False}


def snapshot(root):
    root = Path(root); parent = source93.checked_freeze(root)
    paths = set(parent["files"]) | {source93.FREEZE, *FILES}
    return {"version": VERSION, "s93_protocol_sha256": sha(parent), "plan": plan(root),
        "files": {p:old.digest((root/p).read_bytes()) for p in sorted(paths)}}


def checked_freeze(root):
    f = read(Path(root)/FREEZE)
    require(f["version"] == VERSION and sha(snapshot(root)) == sha(f), "S94 frozen source/scope/code changed")
    return f


def state_hash(core):
    return sha({"attempts": core.attempts, "index": core.index, "known": core.known, "reserve": core.reserve,
        "monitored":core.monitored,"threshold":core.threshold,"unknown":core.unknown,"pending":core.pending,
        "outcomes": core.outcomes, "answers": [[list(k),v] for k,v in sorted(core.answers.items())], "judgments": core.judgments,
        "context_hashes": {k:sha(v) for k,v in core.contexts.items()},
        "payload_hashes": {k:old.digest(v) for k,v in core.first_payloads.items()}})


def validate(f, a, mode, at):
    require(mode in {"live", "offline_fixture"}, "Explicit mode required")
    require(isinstance(a,dict) and set(a) == FLAGS|SCALAR, "Exact per-window consent required")
    require(a["authority_kind"] == ("owner_attestation" if mode == "live" else "synthetic_offline_only"), "Synthetic consent cannot authorize live")
    try:
        n = a["window_number"]; require(type(n) is int and 1 <= n <= 9, "Finite window number required")
        spec = f["plan"]["windows"][n-1]
        verified, approved, current, expires = [old.stamp(x) for x in (f["plan"]["price_evidence"]["verified_at"],a["approved_at"],at,a["expires_at"])]
        valid = (all(a[k] is True for k in FLAGS) and a["protocol_sha256"] == sha(f)
            and a["scope_sha256"] == spec["scope_sha256"] and a["source_binding_sha256"] == sha(f["plan"]["sources"])
            and all(type(a[k]) is int and a[k] == v for k,v in (("maximum_new_attempts",spec["maximum_new_attempts"]),
                ("maximum_cumulative_attempts",spec["maximum_cumulative_attempts"]),("maximum_elapsed_seconds",3600)))
            and a["stop_threshold_usd"] == "35" and Decimal(a["starting_monitoring_usd"]).is_finite()
            and Decimal("22.591073") <= Decimal(a["starting_monitoring_usd"]) < Decimal(35)
            and isinstance(a["previous"],list) and len(a["previous"]) == n-1
            and all(isinstance(a[k],str) and a[k].strip() for k in ("approved_by","authorization_evidence"))
            and all(str(UUID(a[k])) == a[k] for k in ("approval_id","run_id"))
            and isinstance(a["starting_state_sha256"],str) and len(a["starting_state_sha256"]) == 64
            and verified <= approved <= current < expires <= min(approved+timedelta(hours=24),verified+timedelta(hours=24))
            and all(not m["valid_through"] or current.date().isoformat() <= m["valid_through"] for m in f["plan"]["price_evidence"]["models"]))
    except (KeyError,ValueError,TypeError,AttributeError,OverflowError,ArithmeticError): valid = False
    require(valid, "Consent scope, limit, chain, expiry or public evidence invalid")
    if mode == "live": require(not any(x in (a["approved_by"]+a["authorization_evidence"]).lower()
        for x in ("synthetic","fixture","example","placeholder")), "Test consent is not owner approval")


def fixture_consent(f, number, source, previous, at=None):
    spec = f["plan"]["windows"][number-1]; at = at or now()
    return {**{k:True for k in FLAGS}, "authority_kind":"synthetic_offline_only", "approval_id":str(uuid4()), "run_id":str(uuid4()),
        "protocol_sha256":sha(f), "scope_sha256":spec["scope_sha256"], "source_binding_sha256":sha(f["plan"]["sources"]),
        "window_number":number, "previous":deepcopy(previous), "starting_state_sha256":state_hash(source),
        "approved_at":at, "expires_at":(old.stamp(f["plan"]["price_evidence"]["verified_at"])+timedelta(hours=24)).isoformat().replace("+00:00","Z"),
        "approved_by":"SYNTHETIC OFFLINE ONLY", "authorization_evidence":"NOT HUMAN CONSENT; NO LIVE AUTHORITY",
        "maximum_new_attempts":spec["maximum_new_attempts"], "maximum_cumulative_attempts":spec["maximum_cumulative_attempts"],
        "starting_monitoring_usd":usd(source.monitored), "stop_threshold_usd":"35", "maximum_elapsed_seconds":3600}


class Core(old.engine.Engine):
    def __init__(self, source, spec):
        require(source.pending is None, "Pending source cannot continue")
        self.__dict__ = deepcopy(source.__dict__)
        self.origin_attempts, self.origin_accounts, self.origin_unknown = source.attempts, len(source.accounts), source.unknown
        self.spec = deepcopy(spec); self.allowed = spec["job_ids"]
        require(not any(x in self.outcomes for x in self.allowed), "Window jobs already visited")
        self.stop_index = next(i+1 for i,r in enumerate(self.rows) if r["id"] == self.allowed[-1])
        self.source_outcomes, self.source_answers = deepcopy(self.outcomes), deepcopy(self.answers)
        self.source_judgments, self.source_payloads = deepcopy(self.judgments), deepcopy(self.first_payloads)
        self.sent, self.terminal = [], None

    @property
    def new_attempts(self): return self.attempts-self.origin_attempts

    def preserved(self):
        for old_values, current in ((self.source_outcomes,self.outcomes),(self.source_answers,self.answers),
            (self.source_judgments,self.judgments),(self.source_payloads,self.first_payloads)):
            require(all(current.get(k) == v for k,v in old_values.items()), "Prior outcomes/answers/judgments/payloads changed")

    def prepare(self):
        require(self.pending is None, "One outstanding request; no retry")
        if self.terminal: return None
        if self.monitored >= self.threshold: self.terminal="cumulative_monitoring_stop"; return None
        if self.index >= self.stop_index: self.terminal="declared_window_complete"; return None
        require(self.new_attempts < self.spec["maximum_new_attempts"] and 1116+self.attempts < self.spec["maximum_cumulative_attempts"], "Finite request limit reached")
        rows = self.rows
        try:
            self.rows = rows[:self.stop_index]; request = super().prepare()
        finally: self.rows = rows
        if request is None:
            if self.terminal == "schedule_exhausted": self.terminal="declared_window_complete"
            return None
        rid = request["row"]["id"]
        require(rid in self.allowed and rid not in self.sent and rid not in self.source_outcomes, "Duplicate or out-of-window request")
        require(not self.sent or self.allowed.index(rid) > self.allowed.index(self.sent[-1]), "Changed original order")
        self.sent.append(rid); return request

    def report(self, mode):
        self.preserved(); r = super().report(mode)
        r.update(version=VERSION, window_number=self.spec["number"], new_reserved_attempts=self.new_attempts,
            new_settled_attempts=len(self.accounts)-self.origin_accounts, live_calls=self.new_attempts if mode=="live" else 0,
            maximum_new_attempts=self.spec["maximum_new_attempts"], maximum_cumulative_attempts=self.spec["maximum_cumulative_attempts"],
            new_unknown_charge_attempts=self.unknown-self.origin_unknown, declared_window_traversed=self.index>=self.stop_index and self.pending is None,
            ordered_new_job_ids=self.sent.copy(), new_outcomes={k:v for k,v in self.outcomes.items() if k not in self.source_outcomes},
            prior_source_records_unchanged=True, original_source_accepted=692, original_source_rejected=17,
            original_unknown_470_excluded=True, automatic_next_window=False, resume_allowed=False,
            original_missingness_erased=False, separate_fresh_successor_approval_required=True)
        return r


def claim_paths(root, directory, a, mode):
    home = Path(root)/"work/s94-claims" if mode=="live" else directory.parent/"synthetic-claims"
    home = old.prior.previous.safe_directory(Path(root),home)
    scope = sha({"sources":a["source_binding_sha256"],"scope":a["scope_sha256"]})
    return [home/(prefix+value+".json") for prefix,value in (("source-scope-",scope),
        ("protocol-window-",a["protocol_sha256"]+"-"+str(a["window_number"])),("approval-",a["approval_id"]),("run-",a["run_id"]))]


def receipt(a,mode):
    return {"version":VERSION,"mode":mode,"approval":a,"consumed_before_credentials_or_transport":True,"resume_allowed":False}


def verify_claims(root,directory,a,mode):
    for p in claim_paths(root,directory,a,mode):
        require(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and sha(read(p))==sha(receipt(a,mode)), "Claim changed or missing")


def consume(root,directory,a,mode):
    paths=claim_paths(root,directory,a,mode)
    require(not any(p.exists() for p in paths),"Source/window/approval/run already claimed; no duplicate writer")
    paths[0].parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if mode=="live": require(all(subprocess.run(["git","check-ignore","-q","--",str(p)],cwd=root,capture_output=True).returncode==0 for p in paths),"Private ignored claims required")
    for p in paths: write(p,receipt(a,mode))


class Pulse(base.Pulse):
    def __init__(self,directory,core,mode): self.mode=mode; super().__init__(directory,core)
    def emit(self,phase):
        with self.lock:
            self.sequence+=1
            write(self.directory/f"{self.sequence:06d}.json",{"sequence":self.sequence,"at":now(),"phase":phase,
                "mode":self.mode,"simulation_only":self.mode=="offline_fixture","new_reserved":self.core.new_attempts,
                "new_settled":len(self.core.accounts)-self.core.origin_accounts,
                "pending_job":self.core.pending["id"] if self.core.pending else None})


def chain_entry(root,directory,value):
    m=read(directory/"manifest.json")
    return {"directory":str(directory.resolve()),"tree_sha256":value["tree_sha256"],"run_id":m["approval"]["run_id"],"window_number":m["approval"]["window_number"]}


def seed_chain(root,previous,mode,frozen):
    require(isinstance(previous,list) and len(previous)<=8,"Finite predecessor chain required")
    source=initial_seed(root); seen=[]
    for i,entry in enumerate(previous,1):
        require(isinstance(entry,dict) and set(entry)=={"directory","tree_sha256","run_id","window_number"} and entry["window_number"]==i,"Ordered predecessor binding required")
        directory=old.prior.previous.safe_directory(Path(root),Path(entry["directory"]))
        if mode=="live":require(directory==Path(root)/"work/s94-runs"/entry["run_id"],"Live predecessor path required")
        value,source=_replay_one(root,directory,source,seen,frozen)
        require(value["mode"]==mode and chain_entry(root,directory,value)==entry,"Predecessor mode/tree differs")
        require(value["report_verified"] and value["incomplete_tail"] is None and
            value["report"]["terminal"]=="declared_window_complete" and value["report"]["declared_window_traversed"],"Early/incomplete predecessor halts envelope")
        require(source.monitored<source.threshold,"Prior budget stop halts envelope")
        seen.append(entry)
    return source


def bind_start(a,source,previous):
    require(a["previous"]==previous and a["starting_state_sha256"]==state_hash(source)
        and Decimal(a["starting_monitoring_usd"])==Decimal(usd(source.monitored)),"Approval seed/chain/accounting differs")


def reservation(core,before,request,mode,at,elapsed):
    r=base.reservation(core,before,request,at)
    r.update(mode=mode,simulation_only=mode=="offline_fixture",elapsed_seconds=elapsed,window_number=core.spec["number"])
    return r


class Session:
    def __init__(self,root,directory,*,mode,approval,source=None,at=None):
        require(mode in {"live","offline_fixture"},"Explicit mode required")
        require(mode!="live" or (source is None and at is None),"No injected live seed/time")
        self.root,self.mode=Path(root).resolve(),mode
        self.freeze=checked_freeze(self.root);self.protocol=sha(self.freeze)
        validate(self.freeze,approval,mode,at or now())
        self.directory=old.prior.previous.safe_directory(self.root,directory)
        require(not self.directory.exists(),"Fresh output only; no resume")
        if mode=="live":
            require(self.directory==self.root/"work/s94-runs"/approval["run_id"],"Wrong live run path")
            require_readiness(self.root,self.freeze)
        if source is None:source=seed_chain(self.root,approval["previous"],mode,self.freeze)
        bind_start(approval,source,approval["previous"])
        self.core=Core(source,self.freeze["plan"]["windows"][approval["window_number"]-1])
        self.approval=deepcopy(approval);start=at or now()
        validate(self.freeze,approval,mode,start);consume(self.root,self.directory,approval,mode)
        self.directory.mkdir(mode=0o700,parents=True,exist_ok=False);old.guard._sync_dir(self.directory.parent)
        (self.directory/"events").mkdir(mode=0o700)
        self.started_at,self.started_mono,self.last_at=start,time.monotonic(),start
        write(self.directory/"manifest.json",{"version":VERSION,"protocol_sha256":self.protocol,"mode":mode,
            "approval":approval,"started_at":start,"sources":self.freeze["plan"]["sources"],"resume_allowed":False})
        self.pins={**self.freeze["files"],FREEZE:old.digest((self.root/FREEZE).read_bytes())}
        self.pulse=Pulse(self.directory/"lifecycle",self.core,mode);self.pulse.emit("admitted_before_credentials")
        self.lock=threading.Lock();self.closed=self.poisoned=False

    def finish(self,reason,at,elapsed):
        require(self.core.pending is None,"Cannot close unsettled request")
        self.core.terminal=reason
        write(self.directory/"stop.json",{"reason":reason,"at":at,"elapsed_seconds":elapsed})
        write(self.directory/"report.json",self.core.report(self.mode));self.pulse.emit("closed_no_successor")
        self.closed=True;self.poisoned=False

    def step(self,fixture=None,*,at=None,elapsed=None,checkpoint=None):
        with self.lock:
            require(not self.poisoned,"Interrupted writer; no retry/resume")
            if self.closed:return None
            if self.mode=="live":require(fixture is None and at is None and elapsed is None and checkpoint is None,"No injected live fixture/time/hook")
            else:require(type(fixture) is old.Fixture,"Built-in synthetic fixture required");fixture.check()
            self.poisoned=True
            require(all(old.digest((self.root/p).read_bytes())==h for p,h in self.pins.items()),"Frozen files changed before dispatch")
            verify_claims(self.root,self.directory,self.approval,self.mode)
            current=at or now();duration=time.monotonic()-self.started_mono if elapsed is None else elapsed
            require(type(duration) in (int,float) and duration>=0 and old.stamp(current)>=old.stamp(self.last_at),"Invalid clock")
            self.last_at=current
            if old.stamp(current)>=old.stamp(self.approval["expires_at"]):self.finish("authority_or_evidence_expired",current,duration);return None
            validate(self.freeze,self.approval,self.mode,current)
            if duration>=3600 or old.stamp(current)-old.stamp(self.started_at)>=timedelta(hours=1):
                self.finish("one_hour_between_request_boundary",current,duration);return None
            before=self.core.index;request=self.core.prepare()
            if request is None:self.finish(self.core.terminal,current,duration);return None
            event=self.directory/"events"/f"{self.core.new_attempts:04d}";event.mkdir(mode=0o700);old.guard._sync_dir(event.parent)
            write(event/"reservation.json",reservation(self.core,before,request,self.mode,current,duration))
            context=request["context"];write(event/"payload.json",context["payload"]);self.pulse.emit("reserved_before_credentials_or_transport")
            journal=old.capture.CaptureJournal(self.root,event/"transport",1,self.protocol,self.mode);journal.specs=deepcopy(self.core.model_specs)
            def stage(name):
                if checkpoint:checkpoint(name)
            def factory(host,*,timeout):
                require(host==old.capture.ENDPOINTS[context["provider"]][0] and timeout==journal.policy["socket_timeout_seconds"],"Unexpected endpoint")
                stage("reserved_before_connection")
                if fixture.fault=="connect_timeout":raise TimeoutError("Synthetic timeout")
                connection=old.prior.previous.fake._Connection(fixture)
                request_fn,read_fn=connection.request,connection.response.read
                def sent(*a,**kw):request_fn(*a,**kw);stage("after_send_no_response")
                def chunk(n):
                    if connection.response.offset:stage("partial_capture")
                    return read_fn(min(n,64) if checkpoint else n)
                connection.request,connection.response.read=sent,chunk;return connection
            credential=None
            try:
                credential="S94-SYNTHETIC-NOT-A-KEY" if self.mode=="offline_fixture" else old.prior.read_setting(
                    self.root/".env.local",{"gemini":"GEMINI_API_KEY","minimax":"MINIMAX_API_KEY"}[context["provider"]],secret=True)
                result=journal.exchange(context["provider"],context["payload"],self.core.decode,credential=credential,
                    connection_factory=factory if self.mode=="offline_fixture" else old.prior.tls)
            finally:credential=None
            stage("after_capture")
            raw=event/"transport/0001.raw.bin";meta=read(event/"transport/0001.capture.json")
            outcome=self.core.consume(result,raw.read_bytes() if raw.exists() else b"",http_status=meta["status"])
            write(event/"result.json",base.settlement(self.core,result,outcome,event/"transport"));self.pulse.emit("settled")
            stage("after_settlement")
            if self.core.terminal:self.finish(self.core.terminal,current,duration)
            self.poisoned=False;return {"new_event":self.core.new_attempts,"terminal":self.core.terminal,"mode":self.mode}


def _replay_one(root,directory,source,previous,f):
    root=Path(root);directory=old.prior.previous.safe_directory(root,directory)
    before=base.prior.tree_hash(root,directory);m=read(directory/"manifest.json");mode=m["mode"];a=m["approval"]
    require(m=={"version":VERSION,"protocol_sha256":sha(f),"mode":mode,"approval":a,"started_at":m["started_at"],"sources":f["plan"]["sources"],"resume_allowed":False},"Manifest differs")
    validate(f,a,mode,m["started_at"]);bind_start(a,source,previous);verify_claims(root,directory,a,mode)
    require(a["window_number"]==len(previous)+1,"Wrong chain position")
    if mode=="live":require(directory==root/"work/s94-runs"/a["run_id"],"Wrong live journal path")
    require({p.name for p in directory.iterdir()}<={"manifest.json","events","lifecycle","stop.json","report.json","abnormal.json"},"Unexpected journal root")
    core=Core(source,f["plan"]["windows"][a["window_number"]-1]);events=sorted((directory/"events").iterdir())
    require(len(events)<=core.spec["maximum_new_attempts"] and all(p.is_dir() and not p.is_symlink() and p.name==f"{i:04d}" for i,p in enumerate(events,1)),"Invalid event order/count")
    partial=None;last_at=m["started_at"];last_elapsed=0
    for event in events:
        require(partial is None and core.terminal is None,"Event after stop/interruption")
        names={p.name for p in event.iterdir()};order=["reservation.json","payload.json","transport","result.json"]
        require(names in [set(order[:i]) for i in range(5)],"Orphan artifact")
        before_index=core.index;request=core.prepare();require(request is not None,"Out-of-scope reservation")
        partial="before_reservation"
        if "reservation.json" not in names:continue
        r=read(event/"reservation.json");at=r["reserved_at"];elapsed=r["elapsed_seconds"]
        validate(f,a,mode,at)
        require(old.stamp(at)>=old.stamp(last_at) and 0<=last_elapsed<=elapsed<3600 and old.stamp(at)-old.stamp(m["started_at"])<timedelta(hours=1),"Reservation outside time boundary")
        last_at,last_elapsed=at,elapsed
        require(sha(r)==sha(reservation(core,before_index,request,mode,at,elapsed)),"Reservation differs")
        partial="before_payload"
        if "payload.json" not in names:continue
        require((event/"payload.json").read_bytes()==old.guard._json_bytes(request["context"]["payload"]),"Payload differs")
        partial="before_complete_capture"
        if "transport" not in names:continue
        captured=old.prior.reconstruct_capture(core,event/"transport",sha(f),mode)
        if captured is None:require("result.json" not in names,"Settlement without capture");continue
        result,raw=captured;outcome=core.consume(result,raw,http_status=read(event/"transport/0001.capture.json")["status"])
        partial="capture_replayed_without_settlement"
        if "result.json" not in names:continue
        require(sha(read(event/"result.json"))==sha(base.settlement(core,result,outcome,event/"transport")),"Settlement differs from raw capture")
        partial=None
    terminal=(directory/"report.json").exists()
    if terminal:
        require(partial is None,"Incomplete tail cannot certify closure")
        stop=read(directory/"stop.json");reason=stop["reason"]
        require(set(stop)=={"reason","at","elapsed_seconds"} and old.stamp(stop["at"])>=old.stamp(last_at) and stop["elapsed_seconds"]>=last_elapsed,"Invalid stop metadata")
        if reason=="authority_or_evidence_expired":require(old.stamp(stop["at"])>=old.stamp(a["expires_at"]),"Premature expiry stop");core.terminal=reason
        elif reason=="one_hour_between_request_boundary":
            require(stop["elapsed_seconds"]>=3600 or old.stamp(stop["at"])-old.stamp(m["started_at"])>=timedelta(hours=1),"Premature time stop");core.terminal=reason
        else:require(core.terminal is not None or core.prepare() is None,"Premature report")
        require(core.terminal==reason and sha(read(directory/"report.json"))==sha(core.report(mode)),"Report differs")
    pulses=sorted((directory/"lifecycle").iterdir())
    require(all(p.name==f"{i:06d}.json" and read(p)["sequence"]==i and read(p)["mode"]==mode and read(p)["simulation_only"]==(mode=="offline_fixture") for i,p in enumerate(pulses,1)),"Observer metadata differs")
    require(before==base.prior.tree_hash(root,directory),"Journal changed during replay")
    return {"version":VERSION,"protocol_sha256":sha(f),"mode":mode,"read_only":True,"report_verified":terminal,
        "incomplete_tail":partial,"journal_open_or_incomplete":not terminal,"tree_sha256":before,
        "additional_pending_reserve_usd":"1" if core.pending else "0",
        "monitoring_including_pending_usd":usd(core.monitored+(old.engine.TICKS if core.pending else 0)),
        "restart_resume_or_successor_authorized":False,"report":core.report(mode)},core


def replay(root,directory):
    root=Path(root).resolve();f=checked_freeze(root);m=read(Path(directory)/"manifest.json")
    source=seed_chain(root,m["approval"]["previous"],m["mode"],f)
    value,_=_replay_one(root,directory,source,m["approval"]["previous"],f);return value


def summary(value):
    return {k:v for k,v in value.items() if k!="report"}|{k:value["report"][k] for k in (
        "terminal","window_number","live_calls","simulation_only","new_reserved_attempts","new_settled_attempts",
        "cumulative_reserved_attempts","declared_window_traversed","known_estimated_usd","unknown_charge_reserves_usd",
        "monitoring_usd","new_unknown_charge_attempts","complete_judge_conversations","prior_source_records_unchanged")}


def require_readiness(root,f):
    evidence=read(Path(root)/READY)
    require(evidence["version"]==VERSION and evidence["protocol_sha256"]==sha(f) and len(evidence["windows"])==9
        and evidence["simulation_only"] is True and evidence["live_calls"]==0 and evidence["paid_authority"] is False
        and evidence["total_simulated_requests"]==522,"Final nine-window rehearsal required")
    source=initial_seed(root);previous=[];total=0
    for i,record in enumerate(evidence["windows"],1):
        directory=old.prior.previous.safe_directory(Path(root),Path(record["directory"]))
        require(directory.is_relative_to(Path(root)/"work/s94-rehearsals"),"Retained rehearsal path required")
        observed=read(directory.parent/"exit_observation.json")
        require(observed==record["exit_observation"] and observed["mode"]=="offline_fixture" and observed["exit_code"]==0
            and observed["report_present"] and not observed["automatic_restart"] and not observed["automatic_next_window"],
            "Normal finite rehearsal exit required")
        value,source=_replay_one(root,directory,source,previous,f);s=summary(value)
        require(s["mode"]=="offline_fixture" and s["report_verified"] and s["terminal"]=="declared_window_complete" and
            s["new_settled_attempts"]==s["new_reserved_attempts"]==f["plan"]["windows"][i-1]["maximum_new_attempts"] and
            s["live_calls"]==0 and sha(s)==record["summary_sha256"],"Rehearsal gate failed")
        previous.append(chain_entry(root,directory,value));total+=s["new_settled_attempts"]
    require(total==522,"Full finite rehearsal required")


def approval_file(root,path):
    path=old.prior._private_path(root,str(Path(path).absolute().relative_to(root)))
    require(path.parent==root/"work/s94-approvals" and path.stat().st_nlink==1 and path.stat().st_size<=32768,"Private bounded S94 owner approval required")
    return read(path)


def status(root,directory):
    root=Path(root);directory=old.prior.previous.safe_directory(root,directory);partial=[]
    def metadata(p):
        require(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=65536,"Unsafe metadata")
        try:return read(p)
        except json.JSONDecodeError:partial.append(p.name);return None
    m=metadata(directory/"manifest.json");events=sorted((directory/"events").iterdir())
    require(all(e.is_dir() and not e.is_symlink() for e in events),"Unsafe event directory")
    settled=[e for e in events if (e/"result.json").exists()];last=metadata(settled[-1]/"result.json") if settled else None
    pulses=sorted((directory/"lifecycle").iterdir());observation=metadata(pulses[-1]) if pulses else None
    launch=root/"work/s94-launches"/m["approval"]["run_id"] if m and m["mode"]=="live" else directory.parent
    return {"version":VERSION,"mode":m["mode"] if m else None,"observed_event_directories":len(events),"settlement_records":len(settled),
        "unsettled_tail_possible":len(events)>len(settled),"terminal_report_present":(directory/"report.json").exists(),
        "abnormal_record_present":(directory/"abnormal.json").exists(),"last_observation":observation,
        "supervisor_exit_observation":metadata(launch/"exit_observation.json") if (launch/"exit_observation.json").exists() else None,
        "monitoring_at_last_settlement_usd":usd(last["monitored_ticks"]) if last else m["approval"]["starting_monitoring_usd"] if m else None,
        "metadata_write_in_progress_possible":bool(partial),"final_verification":False,"process_liveness":"not_proven_by_saved_metadata","read_only":True}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["plan","snapshot","replay","status"]);p.add_argument("--directory",type=Path)
    a=p.parse_args();root=Path(__file__).resolve().parents[1]
    with base.prior.offline_only():
        if a.command=="plan":v=plan(root)
        elif a.command=="snapshot":v=snapshot(root)
        else:
            if a.directory is None:p.error("Saved directory required")
            v=status(root,a.directory) if a.command=="status" else summary(replay(root,a.directory))
    print(json.dumps(v,ensure_ascii=False,separators=(",",":")))


if __name__=="__main__":main()
