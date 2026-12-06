"""Disabled real operator or nonpaid boundary rehearsal; never activates bindings."""
import argparse
import json
import base64
import re
from datetime import datetime,timezone
from datetime import timedelta

from benchmark.partner_beta import finer_production_v1 as n

REPORT='data/audit/finer_production_v1_rehearsal.json'
LOG='data/audit/finer_production_v1_tests.txt'
RECEIPT='data/audit/finer_production_v1_verified.json'
ARTIFACTS=('benchmark/partner_beta/finer_production_v1.py','scripts/finer_production_v1.py',
    'tests/finer_production_fixtures_v1.py','tests/test_finer_production_v1.py',REPORT,LOG,
    'docs/FINER_PRODUCTION_SEAMS_V1_EN.md','docs/FINER_PRODUCTION_SEAMS_V1_ZH.md','CURRENT_STATUS_FINER_PRODUCTION_V1.md')


def rehearse():
    from tests.finer_production_fixtures_v1 import BoundaryHarness
    from scripts.finer_atomic_v3 import preserved
    n.check_seal();before,proof=preserved()
    with BoundaryHarness() as h:
        def elapsed(phase,pos):
            if phase=='read':h.now+=timedelta(seconds=180)
        h.hook=elapsed
        result=h.run();path=h.directory
        result.update(mock_http_constructions=h.calls,mock_sent_payload_sha256=h.sent,
            all_connections_closed=all(c.closed for c in h.connections),boundary_events=h.events,
            paid_calls=0,new_real_cost_usd='0.000000',new_real_reservation_usd='0.000000')
    n.check_seal();after,after_proof=preserved();n.p.require(before==after and proof==after_proof,'Preserved history changed')
    result.update(preservation_sha256=n.p.sha(proof),prior_receipt_sha256=n.PRIOR_SHA,
                  temporary_store_removed=not path.exists(),scoring_adopted=False)
    return result


def verify_report():
    r=n.p.read(n.p.ROOT/REPORT);plan,_=n.prior.read_inputs()
    n.p.require(r['binding_test_only'] and r['paid_calls']==0 and r['new_real_cost_usd']=='0.000000'
                and r['new_real_reservation_usd']=='0.000000' and r['temporary_store_removed'],'Nonpaid fixture scope changed')
    n.p.require(r['budget']['dispatches']==16 and len(r['mock_sent_payload_sha256'])==16
                and r['all_connections_closed'] and r['budget']['unit']['closed'],'Incomplete boundary rehearsal')
    n.p.require(r['bindings']=={'production':0,'storage':0,'credential':0}
                and not r['production_enabled'] and not r['live_ready'],'Production gate changed')
    n.p.require(r['implementation_sha256']==n.sources(),'Runtime source binding changed')
    registration=r['budget']['unit']['registration']
    n.p.require(n.p.sha(registration)==r['registration_sha256']==r['budget']['unit']['registration_sha256']
                and registration['implementation_sha256']==r['implementation_sha256']
                and registration['plan_sha256']==n.prior.PLAN_SHA
                and registration['public_evidence_sha256']==n.prior.EVIDENCE_SHA,'Saved registration binding changed')
    n.p.require(r['mock_sent_payload_sha256']==[j['payload_sha256'] for j in plan['requests']],'Transport bytes changed')
    records={}
    for row in r['budget']['requests']:
        cap=row['capture'];raw=base64.b64decode(cap['raw_base64'],validate=True)
        n.p.require(n.hashlib.sha256(raw).hexdigest()==cap['raw_sha256'] and len(raw)==cap['captured_bytes'],'Saved capture changed')
        value,bill,reason=n.prior.decode(plan,plan['requests'][row['position']],cap['status'],raw)
        n.p.require((value,bill,reason)==(row['value'],row['billing'],row['failure']),'Response decode/accounting replay changed')
        records[row['position']]={'state':row['state'],'value':value,'payload_sha256':row['payload_sha256']}
    acceptance=n.prior.proposal.inspect_results(plan,records,semantic_review_complete=False)
    acceptance['diagnostic']['fixture_only']=True
    n.p.require(acceptance==r['acceptance'] and not acceptance['engineering_rule_met'],'Semantic gate changed')
    for item in r['inspection_checks']:
        at=datetime.fromisoformat(item['at']);end=datetime.fromisoformat(item['verified_at']);expiry=datetime.fromisoformat(item['inspection_expires'])
        n.p.require((expiry-at).total_seconds()==300,'Inspection TTL changed')
        if item['before_dispatch']:n.p.require(end+timedelta(seconds=240)<=min(expiry,datetime.fromisoformat(item['unit_deadline'])),'Timeout no longer fits')
    return r


def seal():
    from scripts.finer_atomic_v3 import preserved
    n.check_seal();prior,proof=preserved();r=verify_report()
    log=(n.p.ROOT/LOG).read_text();match=re.search(r'Ran (\d+) tests',log)
    n.p.require(match and log.rstrip().endswith('OK'),'Passing finite regression log required')
    for path in ARTIFACTS:n.p.require((n.p.ROOT/path).is_file() and not (n.p.ROOT/path).is_symlink(),'Missing/linked artifact')
    return {'version':'finer-production-seams-v1-nonpaid-verified','verified_at':datetime.now(timezone.utc).isoformat(),
        'artifact_sha256':{path:n.p.digest(n.p.ROOT/path) for path in ARTIFACTS},
        'prior_receipt_sha256':n.PRIOR_SHA,'preservation_sha256':n.p.sha(proof),
        'unchanged_ledger_sha256':prior['unchanged_ledger_sha256'],'budget':r['real_budget'],
        'tests':{'passed':int(match[1]),'log':LOG,'full_repository_suite_run':False},
        'paid_calls':0,'new_real_cost_usd':'0.000000','new_real_reservations_usd':'0.000000',
        'mock_http_requests':16,'production_enabled':False,'live_ready':False,
        'implemented':['Validated registration/storage resolution','Stable project-store identity across run registrations',
            'Shared atomic writer primitives and durable child journal','Actual HTTPS adapter with low-level boundaries mocked in tests',
            'Shared v3 decoding/usage/raw captures and terminal reporting'],
        'disabled':['Default trusted registration before I/O','Actual intent/storage/credential-provider enrollment'],
        'unverified':['Real provider schema acceptance and behavior','Real credential provider/account wiring',
            'Production storage and own-ledger inventory enrollment','Cross-restart rollback resistance or adversarial filesystem writers',
            'Semantic/clinical calibration'],
        'scoring_adopted':False,'automatic_successor':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('run','rehearse','seal','verify'))
    args=parser.parse_args()
    if args.command=='run':n.run_authorized('not-enrolled','not-enrolled');return
    if args.command=='verify':
        saved=n.p.read(n.p.ROOT/RECEIPT);fresh=seal()
        n.p.require({k:v for k,v in saved.items() if k!='verified_at'}=={k:v for k,v in fresh.items() if k!='verified_at'},'Receipt drift')
        result={'verified':True,'receipt_sha256':n.p.digest(n.p.ROOT/RECEIPT),'tests':fresh['tests'],
                'budget':fresh['budget'],'paid_calls':0,'production_enabled':False}
    else:result=seal() if args.command=='seal' else rehearse()
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))


if __name__=='__main__':main()
