"""Nonpaid admission verification or a temporary-store rehearsal only."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json

from benchmark.partner_beta import atomic_admission_v1 as a
from benchmark.partner_beta import gated_policy_v1 as old_gate, gated_controller_v3 as old_controller
from scripts.prospective_contract_liability_verify_v1 import verify as prior_verify


def verify():
    root=a.p.ROOT
    a.require(a.p.digest(root/a.PRIOR)==a.PRIOR_SHA,'Prior correction receipt changed')
    previous=a.p.read(root/a.PRIOR)
    for rel,h in previous['artifact_sha256'].items():a.require(a.p.digest(root/rel)==h,'Prior correction artifact changed: '+rel)
    preserved=prior_verify()
    a.require(preserved==previous['preservation'],'Previous preservation proof changed')
    a.require(not a.PRODUCTION_ENABLED and not a.PRODUCTION_INTENTS and not a.SECURE_CREDENTIAL_PROVIDERS,
              'Prospective production gate not empty/disabled')
    a.require(not old_gate.PRODUCTION_INTENTS and not old_controller.SECURE_CREDENTIAL_PROVIDERS
              and not old_gate.PRODUCTION_LEDGER.exists(),'Frozen production gate changed')
    a.require(a.p.digest(root/a.EXCLUDED)==a.EXCLUDED_SHA,'Unknown470 exclusion changed')
    return {'prior_receipt_sha256':a.PRIOR_SHA,'prior_artifact_bindings':len(previous['artifact_sha256']),
            'historical_preservation':preserved,'real_budget':preserved['liabilities'],
            'original_production_gate_empty':True,'prospective_activation_disabled':True,
            'new_real_reservations_usd':'0.000000','new_estimated_cost_usd':'0.000000','provider_calls':0}


class CachedFixtureEvidence:
    """Saved-byte fixture; not a replacement for a production evidence reader."""
    def __init__(self):
        disk=a.liability.DiskEvidence()
        policy=json.loads(disk.read(a.liability.POLICY)[0]);previous=json.loads(disk.read(a.PRIOR)[0])
        paths=set(policy['evidence_sha256'])|set(previous['artifact_sha256'])|{a.liability.POLICY,a.PRIOR,a.EXCLUDED}
        self.data={rel:disk.read(rel) for rel in paths};self.inventory=disk.ledgers()
    def read(self,rel):return self.data[rel]
    def ledgers(self):return self.inventory


def rehearsal():
    before=verify();reader=CachedFixtureEvidence()
    instant=datetime(2026,11,7,2,33,tzinfo=timezone.utc)  # Frozen fixture clock, not live consent.
    binding=a.liability.inspect(reader,instant)
    first={'unit_id':'rehearsal-one','request_id':'rehearsal-one-request','logical_id':'rehearsal-one-logical',
           'payload_sha256':a.p.sha({'fixture_payload':1}),'reserve_usd':'0.250000'}
    second={'unit_id':'rehearsal-two','request_id':'rehearsal-two-request','logical_id':'rehearsal-two-logical',
            'payload_sha256':a.p.sha({'fixture_payload':2}),'reserve_usd':'0.100000'}
    phases=[]
    def trace(phase,db):phases.append({'phase':phase,'sqlite_transaction_active':db.in_transaction if db else False})
    with a.temporary_store() as store:
        temporary_path=store.directory
        runtime=a.FixtureRuntime(store,reader,lambda:instant);writer=runtime.resolve()
        admitted=a.admit_unit(binding,first,runtime=runtime,fault=trace)
        good=a.FixtureCallbacks()
        result=a.exercise_callbacks(binding,first['unit_id'],good,runtime=runtime,fault=trace)
        duplicate_refused=False
        try:a.admit_unit(binding,first,runtime=runtime)
        except a.AdmissionError:duplicate_refused=True
        a.require(duplicate_refused,'Duplicate fixture admission unexpectedly succeeded')
        a.admit_unit(binding,second,runtime=runtime)
        uncertain=a.FixtureCallbacks('dispatch')
        try:a.exercise_callbacks(binding,second['unit_id'],uncertain,runtime=runtime)
        except RuntimeError:pass
        else:raise AssertionError('Uncertainty fixture did not stop')
        saved=writer.recover(second['unit_id']);callbacks_before=deepcopy(uncertain.events)
        replay_refused=False
        try:a.exercise_callbacks(binding,second['unit_id'],uncertain,runtime=runtime)
        except a.AdmissionError:replay_refused=True
        a.require(replay_refused and callbacks_before==uncertain.events,'Uncertain callback repeated')
    after=verify();a.require(before==after,'Real evidence changed during temporary rehearsal')
    return {'version':a.VERSION,'role':'temporary_fixture_rehearsal_not_a_live_run','fixture_clock':instant.isoformat(),'same_core':
            'admit_unit -> FixtureRuntime.resolve -> AdmissionWriter.admit -> liability.verify_binding + SQLite transaction',
            'phase_trace':phases,'fixture_admission_state':admitted['state'],'fixture_callback_result':result,
            'fixture_callback_events':good.events,'duplicate_unit_refused':duplicate_refused,
            'uncertain_callback_replay_refused':replay_refused,'uncertain_fixture_recovery':saved,
            'temporary_store_removed':not temporary_path.exists(),'real_evidence_before_after_equal':True,
            'real_preservation':after,'production_compatibility_verified':False,'production_enabled':False,
            'power_loss_durability_tested':False,'uncooperative_external_writer_control':False,
            'real_reservations_or_releases':0,'provider_calls':0,'scoring_changes':0,'automatic_successor':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('verify','rehearse'))
    command=parser.parse_args().command
    print(json.dumps(verify() if command=='verify' else rehearsal(),ensure_ascii=False,indent=2,sort_keys=True))


if __name__=='__main__':main()
