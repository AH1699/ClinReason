"""Report archived fixture journals; never activate, resume or dispatch a model."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import tempfile

from benchmark.partner_beta import archived_operator_report_v1 as a
from scripts import partial_outcomes_v1 as compact_report, matched_comparison_v1 as prior

REFERENCE = 'data/audit/archived_operator_report_v1_fixture_reference.json'
READOUT = 'data/audit/archived_operator_report_v1_readout.json'
LOG = 'data/audit/archived_operator_report_v1_tests.txt'
RECEIPT = 'data/audit/archived_operator_report_v1_verified.json'
PRIOR_SHA = '127b59fbd1a1bb4a3403208988efdd3af6b57d402584de136cd07c93cd96f318'
ARTIFACTS = ('benchmark/partner_beta/archived_operator_report_v1.py', 'scripts/archived_operator_report_v1.py',
    'tests/test_archived_operator_report_v1.py', 'docs/ARCHIVED_OPERATOR_REPORT_V1_EN.md',
    'docs/ARCHIVED_OPERATOR_REPORT_V1_ZH.md', 'CURRENT_STATUS_ARCHIVED_OPERATOR_REPORT_V1.md',
    REFERENCE, READOUT, LOG)


def preserved():
    before=prior.preserved()
    a.require(a.p.r.digest(a.p.r.ROOT/prior.RECEIPT)==PRIOR_SHA,'Comparison receipt changed')
    receipt=a.p.r.read(a.p.r.ROOT/prior.RECEIPT)
    guards={**before['artifact_sha256'],prior.RECEIPT:PRIOR_SHA,**receipt['artifact_sha256'],a.OLD_RECEIPT:a.OLD_SHA}
    old=a.p.r.read(a.p.r.ROOT/a.OLD_RECEIPT);guards.update(old['artifact_sha256'])
    for path,wanted in guards.items():a.require(a.p.r.digest(a.p.r.ROOT/path)==wanted,'Preserved input drift: '+path)
    return {**before,'artifact_sha256':guards,'prior_receipt_sha256':PRIOR_SHA}


def capture_bounded_fixture():
    """Explicit rehearsal only: at most two mocked HTTP attempts in a temp store.

    The archived report commands below never call this factory. Retain one
    genuine failure archive for replay, not a synthetic report disguised as DB.
    """
    a.require(not (a.p.r.ROOT/REFERENCE).exists(),'Fixture reference already saved; never recreate an absent archive implicitly')
    from tests.test_archived_operator_report_v1 import emitted_archive
    with emitted_archive(fault='timeout') as (ref,unused):
        folder=Path(tempfile.mkdtemp(prefix='clinreason-archived-report-failure-')).resolve()
        for name in ref['artifact_sha256']:shutil.copyfile(Path(ref['directory'])/name,folder/name)
        result=deepcopy(ref);result['directory']=str(folder)
        a.report_archive(result)
    return result


def compact(view):
    value=compact_report.compact(view)
    value.update(adapter_version=a.VERSION,archive=view['archive'],
        journal_states={state:sum(x['journal_state']==state for x in view['request_outcomes'])
            for state in sorted({x['journal_state'] for x in view['request_outcomes']})},
        retained_nonaccepted_attempts=[attempt for row in view['request_outcomes'] for attempt in row['attempts'] if attempt['state']!='accepted'])
    return value


def build():
    before=preserved()
    complete=a.report_archive(a.saved_reference())
    ref=a.p.r.read(a.p.r.ROOT/REFERENCE);failure=a.report_archive(ref)
    # Different actual adapter model names, same non-model settings.
    comparison=a.compare_archives(a.saved_reference(),ref)
    after=preserved();a.require(before==after,'Historical artifacts/budget changed')
    return {'version':a.VERSION,'complete_archived_fixture':compact(complete),
        'failure_archived_fixture':compact(failure),
        'comparison':{'planned':comparison['protocol_comparison']['planned'],
            'matched_complete':comparison['protocol_comparison']['matched_complete'],
            'left_complete':comparison['protocol_comparison']['left_complete'],
            'right_complete':comparison['protocol_comparison']['right_complete'],
            'protocol_compatible':comparison['protocol_comparison']['protocol_compatible'],
            'ranking':None,'comparison_numeric_eligible':False},
        'original_complete_archive_reused':True,'original_complete_fixture_requests_regenerated':0,
        'budget':after['budget'],'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservation_usd':'0.000000',
        'preservation_sha256':a.p.r.sha(after),'production_enrollment':False,'policy_adopted':False}


def seal():
    before=preserved();fresh=build();a.require(a.p.r.read(a.p.r.ROOT/READOUT)==fresh,'Archive readout drift')
    log=(a.p.r.ROOT/LOG).read_text();counts=re.findall(r'Ran (\d+) tests',log)
    a.require(counts and log.rstrip().endswith('OK') and 'FAILED' not in log,'Passing test log required')
    after=preserved();a.require(before==after,'History changed during verification')
    return {'version':a.VERSION+'-verified','verified_at_utc':datetime.now(timezone.utc).isoformat(),
        'artifact_sha256':{x:a.p.r.digest(a.p.r.ROOT/x) for x in ARTIFACTS},'preservation':after,
        'tests':{'passed':sum(map(int,counts)),'log':LOG,'full_repository_suite_run':False},
        'reused_complete_archive':a.saved_reference(),'failure_archive_reference':REFERENCE,
        'budget':after['budget'],'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservation_usd':'0.000000',
        'production_enrollment':False,'policy_adopted':False}


def checked_reference(path,digest):
    path=Path(path).absolute()
    a.require(digest is not None and a.p.r.digest(path)==digest,'Explicit archive reference hash required')
    return a.p.r.read(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('saved','report','compare','capture-fixture','readout','seal','verify'))
    parser.add_argument('--reference');parser.add_argument('--reference-sha256')
    parser.add_argument('--right-reference');parser.add_argument('--right-reference-sha256')
    parser.add_argument('--detail',action='store_true')
    args=parser.parse_args()
    if args.command in ('saved','report'):
        ref=a.saved_reference() if args.command=='saved' else checked_reference(args.reference,args.reference_sha256)
        view=a.report_archive(ref);value=view if args.detail else compact(view)
    elif args.command=='compare':
        left=checked_reference(args.reference,args.reference_sha256)
        right=checked_reference(args.right_reference,args.right_reference_sha256)
        view=a.compare_archives(left,right);value=view if args.detail else prior.compact(view)
    elif args.command=='capture-fixture':value=capture_bounded_fixture()
    elif args.command=='readout':value=build()
    elif args.command=='seal':value=seal()
    else:
        saved=a.p.r.read(a.p.r.ROOT/RECEIPT);fresh=seal()
        a.require({k:v for k,v in saved.items() if k!='verified_at_utc'}==
                  {k:v for k,v in fresh.items() if k!='verified_at_utc'},'Receipt drift')
        value={'verified':True,'receipt_sha256':a.p.r.digest(a.p.r.ROOT/RECEIPT),
            'tests':fresh['tests'],'budget':fresh['budget'],'new_provider_calls':0}
    print(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True))


if __name__=='__main__':main()
