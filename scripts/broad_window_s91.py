"""Fixed 120-job S90 prefix: single-use human admission, serial dispatch/replay.

No approval generator. Synthetic consent is accepted ONLY by the built-in mock
transport. The live entry point requires separately recorded owner consent.
"""
import argparse
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import threading
import time
from uuid import UUID, uuid4

from scripts import broad_recovery_s90 as base

old = base.old
read, write, require, sha = base.read, base.write, base.require, base.sha
VERSION = "s91-fixed120-single-use-v1"
FREEZE = "config/broad_window_s91_frozen_v1.json"
READINESS = "data/audit/s91_dispatch_rehearsal.json"
FILES = ("scripts/broad_window_s91.py", "scripts/broad_launch_s91.py", "tests/test_broad_window_s91.py",
         "data/audit/s90_offline_verification.json")
FLAGS = old.FLAGS | {"accept_unresolved_470_charge_exposure", "accept_one_hour_between_requests",
                    "accept_executor_interruption_risk", "accept_no_automatic_next_window"}
SCALAR = {"authority_kind", "approval_id", "run_id", "protocol_sha256", "scope_sha256", "source_tree_sha256",
          "approved_at", "expires_at", "approved_by", "authorization_evidence", "maximum_new_attempts",
          "maximum_cumulative_attempts", "starting_monitoring_usd", "stop_threshold_usd", "maximum_elapsed_seconds"}


def snapshot(root):
    root = Path(root); parent = base.checked_freeze(root)
    paths = set(parent["files"]) | {base.FREEZE, *FILES}
    return {"version": VERSION, "s90_protocol_sha256": sha(parent), "source": parent["plan"]["source"],
        "window": parent["plan"]["window_options"]["120"], "source_bank": parent["plan"]["source_bank"],
        "price_evidence": parent["plan"]["price_evidence"], "excluded_uncertain_job": parent["plan"]["excluded_uncertain_job"],
        "dependency_skips": parent["plan"]["dependency_skips"],
        "policy": {"maximum_new_attempts":120,"maximum_cumulative_attempts":1706,"maximum_elapsed_seconds":3600,
            "starting_monitoring_usd":"20.040325","stop_threshold_usd":"35","max_in_flight":1,
            "unknown_reserve_usd":"1","reserve_bounds_charge":False,"hard_cap":False,"final_request_overrun":True,
            "retries":0,"preflight_calls":0,"automatic_resume":False,"automatic_next_window":False,
            "consent_maximum_hours":24,"evidence_maximum_hours":24,"survival_beyond_executor_proven":False},
        "files": {p:old.digest((root/p).read_bytes()) for p in sorted(paths)},
        "live_authorized":False,"live_allowance":0}


def checked_freeze(root):
    value=read(Path(root)/FREEZE)
    require(sha(snapshot(root))==sha(value),"S91 frozen dependencies/source changed")
    return value


def validate(frozen, approval, mode, at):
    require(mode in {"live","offline_fixture"},"Explicit execution mode required")
    require(isinstance(approval,dict) and set(approval)==FLAGS|SCALAR,"Exact fresh consent required")
    kind="owner_attestation" if mode=="live" else "synthetic_offline_only"
    require(approval["authority_kind"]==kind,"Synthetic consent cannot authorize live dispatch")
    try:
        verified=old.stamp(frozen["price_evidence"]["verified_at"]); current=old.stamp(at)
        approved=old.stamp(approval["approved_at"]); expires=old.stamp(approval["expires_at"])
        valid=(all(approval[k] is True for k in FLAGS)
            and approval["protocol_sha256"]==sha(frozen)
            and approval["scope_sha256"]==frozen["window"]["scope_sha256"]
            and approval["source_tree_sha256"]==frozen["source"]["journal_tree_sha256"]
            and all(type(approval[k]) is int and approval[k]==v for k,v in
                (("maximum_new_attempts",120),("maximum_cumulative_attempts",1706),("maximum_elapsed_seconds",3600)))
            and approval["starting_monitoring_usd"]=="20.040325" and approval["stop_threshold_usd"]=="35"
            and all(str(UUID(approval[k]))==approval[k] for k in ("approval_id","run_id"))
            and all(isinstance(approval[k],str) and approval[k].strip() for k in ("approved_by","authorization_evidence"))
            and verified<=approved<=current<expires<=min(approved+timedelta(hours=24),verified+timedelta(hours=24)))
    except (ValueError,TypeError,AttributeError,OverflowError): valid=False
    require(valid,"Consent scope, flags, expiry or public evidence invalid")
    if mode=="live":
        require(not any(w in (approval["approved_by"]+approval["authorization_evidence"]).lower()
            for w in ("synthetic","fixture","example","placeholder")),"Test consent is not owner approval")
    return True


def synthetic_consent(frozen, at=None):
    at=at or base.now(); deadline=old.stamp(frozen["price_evidence"]["verified_at"])+timedelta(hours=24)
    return {**{k:True for k in FLAGS},"authority_kind":"synthetic_offline_only",
        "approval_id":str(uuid4()),"run_id":str(uuid4()),"protocol_sha256":sha(frozen),
        "scope_sha256":frozen["window"]["scope_sha256"],"source_tree_sha256":frozen["source"]["journal_tree_sha256"],
        "approved_at":at,"expires_at":deadline.isoformat().replace("+00:00","Z"),
        "approved_by":"SYNTHETIC OFFLINE FIXTURE","authorization_evidence":"NOT HUMAN CONSENT; CANNOT ENABLE LIVE DISPATCH",
        "maximum_new_attempts":120,"maximum_cumulative_attempts":1706,"maximum_elapsed_seconds":3600,
        "starting_monitoring_usd":"20.040325","stop_threshold_usd":"35"}


def claim_paths(root, directory, approval, mode):
    home=Path(root)/"work/s91-claims" if mode=="live" else directory.parent/"synthetic-claims"
    home=old.prior.previous.safe_directory(Path(root),home)
    source_scope=sha({"source":approval["source_tree_sha256"],"scope":approval["scope_sha256"]})
    return [home/(prefix+value+".json") for prefix,value in
        (("source-scope-",source_scope),("protocol-",approval["protocol_sha256"]),
         ("approval-",approval["approval_id"]),("run-",approval["run_id"]))]


def receipt(approval,mode):
    return {"version":VERSION,"mode":mode,"approval":approval,"consumed_before_credentials_or_transport":True,
            "operator_attestation_not_cryptographic_human_authentication":True,"resume_allowed":False}


def consume(root,directory,approval,mode,frozen,at):
    validate(frozen,approval,mode,at)
    paths=claim_paths(root,directory,approval,mode)
    require(not any(p.exists() for p in paths),"Source/scope, protocol, approval or run already claimed; no second writer")
    paths[0].parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if mode=="live":
        require(all(subprocess.run(["git","check-ignore","-q","--",str(p)],cwd=root,capture_output=True).returncode==0
                    for p in paths),"Live claims must be ignored/private")
    for p in paths: write(p,receipt(approval,mode)) # Exclusive, durable; partial claims are never rolled back.


def verify_claims(root,directory,approval,mode):
    for p in claim_paths(root,directory,approval,mode):
        require(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and
            sha(read(p))==sha(receipt(approval,mode)),"Single-use claim missing/changed")


class Core(base.Core):
    def __init__(self,source,saved): super().__init__(source,saved,120)

    def report(self,mode="offline_fixture"):
        self.preserved(); value=old.engine.Engine.report(self,mode)
        value.update(version=VERSION,source_reserved=470,source_settled=469,source_accepted_reused=457,
            source_rejections_preserved=12,excluded_source_470=self.excluded["id"],source_scores_unchanged=True,
            new_reserved_attempts=self.new_attempts,new_settled_attempts=len(self.accounts)-469,
            cumulative_reserved_attempts=1116+self.attempts,maximum_new_attempts=120,maximum_cumulative_attempts=1706,
            live_calls=self.new_attempts if mode=="live" else 0,ordered_new_job_ids=self.sent.copy(),
            new_outcomes={k:v for k,v in self.outcomes.items() if k not in self.source_outcomes},
            new_unknown_charge_attempts=self.unknown,full_remaining_scope_complete=False,automatic_next_window=False)
        return value


def reservation(core,before,request,mode,at,elapsed):
    r=base.reservation(core,before,request,at); r.update(mode=mode,simulation_only=mode=="offline_fixture",elapsed_seconds=elapsed)
    return r


def require_rehearsal(root,frozen):
    evidence=read(Path(root)/READINESS); rel=Path(evidence["directory"])
    require(not rel.is_absolute() and ".." not in rel.parts and rel.parts[:2]==("work","s91-rehearsals"),"Invalid retained rehearsal path")
    actual=summary(replay(root,Path(root)/rel))
    require(actual["protocol_sha256"]==sha(frozen) and actual["mode"]=="offline_fixture" and actual["live_calls"]==0
        and actual["report_verified"] and actual["new_reserved_attempts"]==actual["new_settled_attempts"]==120
        and actual["terminal"]=="window_request_cap" and sha(actual)==evidence["summary_sha256"],"Retained full dispatch rehearsal required")
    return actual


class Session:
    def __init__(self,root,directory,*,mode,approval,source=None,saved=None,at=None):
        require(mode in {"live","offline_fixture"},"Explicit mode required")
        require(mode!="live" or (at is None and source is None and saved is None),"Live seed/time cannot be injected")
        self.root,self.mode=Path(root).resolve(),mode
        self.freeze=checked_freeze(self.root); self.protocol=sha(self.freeze)
        start=at or base.now(); validate(self.freeze,approval,mode,start)
        self.directory=old.prior.previous.safe_directory(self.root,directory)
        require(not self.directory.exists(),"Fresh output only; no resume")
        self.approval=deepcopy(approval)
        if mode=="live":
            require(self.directory==self.root/"work/s91-runs"/approval["run_id"],"Wrong approved run path")
            require_rehearsal(self.root,self.freeze)
        if source is None: source,saved=base.seed(self.root)
        self.core=Core(source,saved)
        if mode=="live": start=base.now()
        validate(self.freeze,approval,mode,start)
        consume(self.root,self.directory,approval,mode,self.freeze,start)
        self.directory.mkdir(mode=0o700,parents=True,exist_ok=False); old.guard._sync_dir(self.directory.parent)
        (self.directory/"events").mkdir(mode=0o700)
        self.started_at,self.started_mono,self.last_at=start,time.monotonic(),start
        write(self.directory/"manifest.json",{"version":VERSION,"protocol_sha256":self.protocol,"mode":mode,
            "approval":approval,"started_at":start,"source":self.freeze["source"],"resume_allowed":False})
        self.pins={**self.freeze["files"],FREEZE:old.digest((self.root/FREEZE).read_bytes())}
        self.pulse=base.Pulse(self.directory/"lifecycle",self.core); self.pulse.emit("admitted_before_credentials")
        self.lock=threading.Lock(); self.closed=self.poisoned=False

    def finish(self,reason,at,elapsed):
        require(self.core.pending is None,"Cannot close an unsettled request")
        self.core.terminal=reason
        write(self.directory/"stop.json",{"reason":reason,"at":at,"elapsed_seconds":elapsed})
        write(self.directory/"report.json",self.core.report(self.mode))
        self.pulse.emit("closed_no_successor"); self.closed=True; self.poisoned=False

    def step(self,fixture=None,*,at=None,elapsed=None,checkpoint=None):
        with self.lock:
            require(not self.poisoned,"Interrupted writer; no retry/resume")
            if self.closed:return None
            if self.mode=="live": require(fixture is None and at is None and elapsed is None and checkpoint is None,"Live dispatch cannot inject fixtures/time/hooks")
            else: require(type(fixture) is old.Fixture,"Built-in synthetic transport required"); fixture.check()
            self.poisoned=True
            require(all(old.digest((self.root/p).read_bytes())==h for p,h in self.pins.items()),"Frozen bytes changed before dispatch")
            verify_claims(self.root,self.directory,self.approval,self.mode)
            current=at or base.now(); duration=time.monotonic()-self.started_mono if elapsed is None else elapsed
            require(type(duration) in (int,float) and duration>=0 and old.stamp(current)>=old.stamp(self.last_at),"Invalid clock evidence")
            self.last_at=current
            deadline=min(old.stamp(self.approval["expires_at"]),old.stamp(self.freeze["price_evidence"]["verified_at"])+timedelta(hours=24))
            if old.stamp(current)>=deadline: self.finish("authority_or_evidence_expired",current,duration);return None
            validate(self.freeze,self.approval,self.mode,current)
            if duration>=3600 or old.stamp(current)-old.stamp(self.started_at)>=timedelta(hours=1):
                self.finish("one_hour_between_request_boundary",current,duration);return None
            before=self.core.index; request=self.core.prepare()
            if request is None:self.finish(self.core.terminal,current,duration);return None
            event=self.directory/"events"/f"{self.core.new_attempts:04d}"
            event.mkdir(mode=0o700);old.guard._sync_dir(event.parent)
            write(event/"reservation.json",reservation(self.core,before,request,self.mode,current,duration))
            context=request["context"];write(event/"payload.json",context["payload"])
            self.pulse.emit("reserved_before_credentials_or_transport")
            journal=old.capture.CaptureJournal(self.root,event/"transport",1,self.protocol,self.mode)
            journal.specs=deepcopy(self.core.model_specs)
            def stage(name):
                if checkpoint:checkpoint(name)
            def factory(host,*,timeout):
                require(host==old.capture.ENDPOINTS[context["provider"]][0] and timeout==journal.policy["socket_timeout_seconds"],"Unexpected endpoint")
                stage("reserved_before_connection")
                if fixture.fault=="connect_timeout":raise TimeoutError("Synthetic timeout")
                connection=old.prior.previous.fake._Connection(fixture)
                original_request,original_read=connection.request,connection.response.read
                def sent(*a,**kw):original_request(*a,**kw);stage("after_send_no_response")
                def read_chunk(n):
                    if connection.response.offset:stage("partial_capture")
                    return original_read(min(n,64) if checkpoint else n)
                connection.request,connection.response.read=sent,read_chunk
                return connection
            credential=None
            try:
                credential="S91-SYNTHETIC-NOT-A-KEY" if self.mode=="offline_fixture" else old.prior.read_setting(
                    self.root/".env.local",{"gemini":"GEMINI_API_KEY","minimax":"MINIMAX_API_KEY"}[context["provider"]],secret=True)
                result=journal.exchange(context["provider"],context["payload"],self.core.decode,credential=credential,
                    connection_factory=factory if self.mode=="offline_fixture" else old.prior.tls)
            finally:credential=None
            stage("after_capture")
            raw=event/"transport/0001.raw.bin"; meta=read(event/"transport/0001.capture.json")
            outcome=self.core.consume(result,raw.read_bytes() if raw.exists() else b"",http_status=meta["status"])
            write(event/"result.json",base.settlement(self.core,result,outcome,event/"transport"));self.pulse.emit("settled")
            stage("after_settlement")
            if self.core.terminal:self.finish(self.core.terminal,current,duration)
            self.poisoned=False
            return {"new_event":self.core.new_attempts,"terminal":self.core.terminal,"mode":self.mode}


def replay(root,directory,*,source=None,saved=None):
    root=Path(root).resolve();directory=old.prior.previous.safe_directory(root,directory)
    before_tree=base.prior.tree_hash(root,directory);frozen=checked_freeze(root);protocol=sha(frozen)
    m=read(directory/"manifest.json");mode=m["mode"];approval=m["approval"]
    require(m=={"version":VERSION,"protocol_sha256":protocol,"mode":mode,"approval":approval,
        "started_at":m["started_at"],"source":frozen["source"],"resume_allowed":False},"Manifest differs")
    validate(frozen,approval,mode,m["started_at"]);verify_claims(root,directory,approval,mode)
    if mode=="live":require(directory==root/"work/s91-runs"/approval["run_id"],"Live path differs")
    require({p.name for p in directory.iterdir()} <= {"manifest.json","events","lifecycle","report.json","stop.json","abnormal.json"},"Unexpected journal root")
    if source is None:source,saved=base.seed(root)
    core=Core(source,saved);events=sorted((directory/"events").iterdir())
    require(len(events)<=120 and all(p.is_dir() and p.name==f"{i:04d}" for i,p in enumerate(events,1)),"Invalid event order/cap")
    partial=None;last_at=m["started_at"];last_elapsed=0
    for event in events:
        require(partial is None and core.terminal is None,"Event after stop/interruption")
        names={p.name for p in event.iterdir()};order=["reservation.json","payload.json","transport","result.json"]
        require(names in [set(order[:i]) for i in range(5)],"Orphan artifact")
        before=core.index;request=core.prepare();require(request is not None,"Request outside prefix")
        partial="before_reservation"
        if "reservation.json" not in names:continue
        r=read(event/"reservation.json");at=r["reserved_at"];elapsed=r["elapsed_seconds"]
        validate(frozen,approval,mode,at)
        require(old.stamp(at)>=old.stamp(last_at) and 0<=last_elapsed<=elapsed<3600
            and old.stamp(at)-old.stamp(m["started_at"])<timedelta(hours=1),"Reservation beyond time boundary")
        last_at,last_elapsed=at,elapsed
        require(sha(r)==sha(reservation(core,before,request,mode,at,elapsed)),"Reservation binding changed")
        partial="before_payload"
        if "payload.json" not in names:continue
        require((event/"payload.json").read_bytes()==old.guard._json_bytes(request["context"]["payload"]),"Payload changed")
        partial="before_complete_capture"
        if "transport" not in names:continue
        captured=old.prior.reconstruct_capture(core,event/"transport",protocol,mode)
        if captured is None:require("result.json" not in names,"Settlement without capture");continue
        result,raw=captured;outcome=core.consume(result,raw,http_status=read(event/"transport/0001.capture.json")["status"])
        partial="capture_replayed_without_settlement"
        if "result.json" not in names:continue
        require(sha(read(event/"result.json"))==sha(base.settlement(core,result,outcome,event/"transport")),"Raw settlement differs")
        partial=None
    terminal=directory/"report.json"
    if terminal.exists():
        require(partial is None,"Incomplete tail cannot be completed")
        stop=read(directory/"stop.json");reason=stop["reason"]
        require(set(stop)=={"reason","at","elapsed_seconds"} and old.stamp(stop["at"])>=old.stamp(last_at)
            and stop["elapsed_seconds"]>=last_elapsed,"Invalid terminal time")
        if reason=="authority_or_evidence_expired":
            require(old.stamp(stop["at"])>=old.stamp(approval["expires_at"]),"Premature expiry stop")
            core.terminal=reason
        elif reason=="one_hour_between_request_boundary":
            require(stop["elapsed_seconds"]>=3600 or old.stamp(stop["at"])-old.stamp(m["started_at"])>=timedelta(hours=1),"Premature hour stop")
            core.terminal=reason
        else:require(core.terminal is not None or core.prepare() is None,"Premature report")
        require(reason==core.terminal and sha(read(terminal))==sha(core.report(mode)),"Terminal report differs")
    pulses=sorted((directory/"lifecycle").iterdir())
    require(all(p.name==f"{i:06d}.json" and read(p)["sequence"]==i for i,p in enumerate(pulses,1)),"Observer sequence changed")
    report=core.report(mode)
    require(before_tree==base.prior.tree_hash(root,directory),"Journal changed during read-only replay")
    return {"version":VERSION,"protocol_sha256":protocol,"mode":mode,"read_only":True,"report_verified":terminal.exists(),
        "incomplete_tail":partial,"journal_open_or_incomplete":not terminal.exists(),"tree_sha256":before_tree,
        "additional_pending_reserve_usd":"1" if core.pending else "0",
        "monitoring_including_pending_usd":str(Decimal(core.monitored+(old.engine.TICKS if core.pending else 0))/old.engine.TICKS),
        "reserve_bounds_charge":False,"restart_resume_or_successor_allowed":False,"report":report}


def summary(value):
    r=value["report"]
    return {k:v for k,v in value.items() if k!="report"}|{k:r[k] for k in
        ("terminal","live_calls","simulation_only","new_reserved_attempts","new_settled_attempts","cumulative_reserved_attempts",
         "source_accepted_reused","source_rejections_preserved","source_scores_unchanged","known_estimated_usd",
         "unknown_charge_reserves_usd","monitoring_usd","new_unknown_charge_attempts","complete_judge_conversations")}


def status(root,directory):
    """Saved metadata only: an absent/stale heartbeat is not a death certificate."""
    directory=old.prior.previous.safe_directory(Path(root),directory)
    partial=[]
    def metadata(path):
        require(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1
            and path.stat().st_size<=65536,"Unsafe status metadata")
        try:return read(path)
        except json.JSONDecodeError:partial.append(path.name);return None
    m=metadata(directory/"manifest.json");events=sorted((directory/"events").iterdir())
    require(all(p.is_dir() and not p.is_symlink() for p in events),"Unsafe status metadata")
    settled=[e for e in events if (e/"result.json").exists()]
    last=metadata(settled[-1]/"result.json") if settled else None
    pulses=sorted((directory/"lifecycle").iterdir())
    observation=metadata(pulses[-1]) if pulses else None
    launch=(Path(root)/"work/s91-launches"/m["approval"]["run_id"]) if m and m["mode"]=="live" else directory.parent
    exit_record=metadata(launch/"exit_observation.json") if (launch/"exit_observation.json").exists() else None
    return {"version":VERSION,"mode":m["mode"] if m else None,"observed_event_directories":len(events),"settlement_records":len(settled),
        "unsettled_tail_possible":len(events)>len(settled),"terminal_report_present":(directory/"report.json").exists(),
        "abnormal_record_present":(directory/"abnormal.json").exists(),"last_observation":observation,
        "supervisor_exit_observation":exit_record,"metadata_write_in_progress_possible":bool(partial),
        "monitoring_at_last_settlement_usd":str(Decimal(last["monitored_ticks"])/old.engine.TICKS) if last else "20.040325",
        "final_verification":False,"process_liveness":"not_established_by_saved_metadata","read_only":True}


def approval_file(root,path):
    path=old.prior._private_path(root,str(Path(path).absolute().relative_to(root)))
    require(path.parent==root/"work/s91-approvals" and path.stat().st_nlink==1 and path.stat().st_size<=16384,"Private bounded S91 approval required")
    return read(path)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["snapshot","proposal","replay","status"])
    p.add_argument("--directory",type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1]
    with base.prior.offline_only():
        if a.command=="snapshot":value=snapshot(root)
        elif a.command=="proposal":value=checked_freeze(root)
        else:
            if a.directory is None:p.error("Saved directory required")
            value=status(root,a.directory) if a.command=="status" else summary(replay(root,a.directory))
    print(json.dumps(value,ensure_ascii=False,separators=(",",":")))


if __name__=="__main__":main()
