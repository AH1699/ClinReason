"""Nonpaid rehearsal/verification; production run resolves to pre-I/O denial."""
import argparse
import base64
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import http.client
import json
from pathlib import Path
import re
import socket
import sqlite3
import tempfile
from unittest.mock import patch
from urllib.parse import unquote, urlparse

from benchmark.partner_beta import finer_atomic_v3 as f
from scripts.atomic_admission_v1 import CachedFixtureEvidence
from scripts.atomic_operator_v1 import preservation

PRIOR='data/audit/full_panel_tracks_v1_verified.json'
PRIOR_SHA='5d3e0f1577ef27eb163a43178239c97661ff45a6aed0028d3ed0f52814d4e198'
REPORT='data/audit/finer_atomic_v3_rehearsal_v1.json'
RECEIPT='data/audit/finer_atomic_v3_verified_v1.json'
LOG='data/audit/finer_atomic_v3_tests_v1.txt'
ARTIFACTS=(f.EVIDENCE,'benchmark/partner_beta/finer_atomic_v3.py','scripts/finer_atomic_v3.py',
           'tests/test_finer_atomic_v3.py',REPORT,LOG,'docs/FINER_V3_READINESS_V1_EN.md',
           'docs/FINER_V3_READINESS_V1_ZH.md','CURRENT_STATUS_FINER_V3_READINESS_V1.md')


def preserved():
    f.p.require(f.p.digest(f.p.ROOT/PRIOR)==PRIOR_SHA,'Prior seal changed')
    receipt=f.p.read(f.p.ROOT/PRIOR)
    for group in ('artifact_sha256','unchanged_ledger_sha256'):
        for rel,want in receipt[group].items():f.p.require(f.p.digest(f.p.ROOT/rel)==want,'Prior artifact/history changed: '+rel)
    proof=preservation()
    f.p.require(f.p.sha(proof)==receipt['preservation_sha256'],'Prior preservation changed')
    return receipt,proof


def rehearse():
    before,proof=preserved();reader=CachedFixtureEvidence()
    now=[datetime(2026,11,7,4,44,tzinfo=timezone.utc)]
    real_connect=sqlite3.connect
    with ExitStack() as stack:
        for obj,name in ((socket,'socket'),(socket,'create_connection'),(http.client,'HTTPSConnection')):
            stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Nonpaid rehearsal forbids network')))
        stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
        def connect(database,*args,**kw):
            raw=str(database);path=Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            f.p.require(path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(f.p.ROOT),
                        'Only temporary fixture database allowed')
            return real_connect(database,*args,**kw)
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=connect))
        with f.fixture_enrollment(reader,lambda:now[0]) as (resolver,rt):
            path=rt.store.directory
            def elapsed(response,pos):now[0]+=timedelta(seconds=180)
            result=f.run_authorized(rt.identity,'finer-v3-finite-readiness-fixture',resolver=resolver,transport=f.MockTransport(elapsed))
            saved=f.atomic.AdmissionWriter(rt.store,reader,lambda:now[0]).recover()
            result['atomic_readback']=saved
            result['fictional_clock_elapsed_seconds']=2880
    after,after_proof=preserved()
    f.p.require(before==after and proof==after_proof,'Real state changed during rehearsal')
    result.update(preservation_sha256=f.p.sha(proof),prior_receipt_sha256=PRIOR_SHA,
                  plan_sha256=f.PLAN_SHA,public_evidence_sha256=f.EVIDENCE_SHA,
                  temporary_store_removed=not path.exists(),real_reservations_or_releases=0,
                  published_or_uploaded=False,clinical_design_changed=False)
    return result


def verify_report():
    value=f.p.read(f.p.ROOT/REPORT);plan,_=f.read_inputs()
    f.p.require(value['provider_calls']==0 and value['new_real_cost_usd']=='0.000000'
                and value['new_real_reservation_usd']=='0.000000' and value['fixture_only'] is True,
                'Rehearsal cannot be a measured run')
    f.p.require(value['budget']['dispatches']==16 and value['budget']['unit']['closed'] is True
                and value['budget']['simulated_total_usd']=='35.923258','Complete finite fixture required')
    for path,want in value['implementation_sha256'].items():f.p.require(f.p.digest(f.p.ROOT/path)==want,'Implementation drift')
    records={}
    for row in value['budget']['requests']:
        raw=base64.b64decode(row['capture']['raw_base64'],validate=True)
        f.p.require(f.hashlib.sha256(raw).hexdigest()==row['capture']['raw_sha256'],'Capture changed')
        result,bill,reason=f.decode(plan,plan['requests'][row['position']],row['capture']['status'],raw)
        f.p.require(result==row['value'] and bill==row['billing'] and reason==row['failure'],'Captured response replay differs')
        records[row['position']]={'state':row['state'],'value':row['value'],'payload_sha256':row['payload_sha256']}
    acceptance=f.proposal.inspect_results(plan,records,semantic_review_complete=False)
    acceptance['diagnostic']['fixture_only']=True
    f.p.require(acceptance==value['acceptance'] and not acceptance['engineering_rule_met'], 'Semantic-review gate changed')
    for item in value['inspection_checks']:
        at=datetime.fromisoformat(item['at']);expiry=datetime.fromisoformat(item['inspection_expires'])
        f.p.require((expiry-at).total_seconds()==300,'Frozen inspection TTL changed')
        if item['before_dispatch']:
            end=datetime.fromisoformat(item['verified_at'])
            f.p.require(end+timedelta(seconds=240)<=min(expiry,datetime.fromisoformat(item['unit_deadline'])),
                        'Final verification time no longer permits whole timeout')
    f.p.require(len({x['inspection_expires'] for x in value['inspection_checks']})>=16,'Advancing clock was not exercised')
    return value


def seal():
    prior,proof=preserved();report=verify_report()
    log=(f.p.ROOT/LOG).read_text();match=re.search(r'Ran (\d+) tests',log)
    f.p.require(match is not None and log.rstrip().endswith('OK'),'Passing regression log required')
    for path in ARTIFACTS:f.p.require((f.p.ROOT/path).is_file() and not (f.p.ROOT/path).is_symlink(),'Missing/linked artifact')
    return {'version':'finer-atomic-v3-readiness-v1-verified','verified_at':datetime.now(timezone.utc).isoformat(),
            'artifact_sha256':{path:f.p.digest(f.p.ROOT/path) for path in ARTIFACTS},
            'unchanged_ledger_sha256':prior['unchanged_ledger_sha256'],'prior_receipt_sha256':PRIOR_SHA,
            'preservation_sha256':f.p.sha(proof),'budget':report['real_budget'],
            'tests':{'passed':int(match[1]),'log':LOG,'full_repository_suite_run':False},
            'paid_calls':0,'new_cost_usd':'0.000000','new_reservation_usd':'0.000000',
            'mock_requests':16,'real_v3_observations':0,'production_enabled':False,'live_ready':False,
            'proposed_envelope_usd':'7.100000','request_scenario_sum_usd':'6.003633',
            'semantic_review':'not_performed','scoring_adopted':False,'automatic_successor':False,
            'remaining':['Exact provider schema acceptance not verified; no silent payload patch',
                         'Production runtime/secure provider enrollment disabled',
                         'No semantic or clinical calibration claim from fixtures']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('rehearse','seal','verify','run'))
    args=parser.parse_args()
    if args.command=='run':f.run_authorized('not-enrolled','not-enrolled');return
    if args.command=='verify':
        saved=f.p.read(f.p.ROOT/RECEIPT);fresh=seal()
        f.p.require({k:v for k,v in saved.items() if k!='verified_at'}=={k:v for k,v in fresh.items() if k!='verified_at'},'Readiness seal differs')
        result={'verified':True,'receipt_sha256':f.p.digest(f.p.ROOT/RECEIPT),'budget':fresh['budget'],
                'tests':fresh['tests'],'paid_calls':0,'live_ready':False}
    else:result=rehearse() if args.command=='rehearse' else seal()
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))


if __name__=='__main__':main()
