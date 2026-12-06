"""Seal this prospective continuation once, never admit or send it."""
from pathlib import Path
import importlib
import json
import sys
import tarfile
import time
from .common import ROOT, WORK, PREVIOUS_WORK, PRICE_DIR, read, save, digest, require, VerifiedSources
from . import runtime,transfer


def main():
    require(sys.version_info[:3]==(3,11,13),'Maintained Python 3.11.13 required')
    require(not (WORK/'SEAL.json').exists(),'Existing seal is preserved; do not rerun consumed sealing')
    require(not (WORK/'run').exists() and not (WORK/'GO.json').exists(),'Preparation cannot contain admission or launch go')
    inputs=read(WORK/'CONTINUATION_INPUTS.json');old_seal=read(PREVIOUS_WORK/'SEAL.json')
    for name,h in inputs['preserved_parent_files'].items():require(digest(ROOT/name)==h,'Previous runtime/run changed: '+name)
    require(digest(PREVIOUS_WORK/'SEAL.json')==inputs['parent_seal_sha256'],'Parent seal changed')
    require(digest(WORK/'REVIEW_INPUT.md')==inputs['review_sha256'],'Review snapshot changed')
    for name,h in old_seal['sources'].items():require(digest(ROOT/name)==h,'Previous sealed source changed: '+name)
    receipt=read(WORK/'VALIDATION_RECEIPTS.json')
    require(receipt['success'] and receipt['tests_run']==28 and receipt['paid_calls']==0,'Passing focused proof required')
    require(receipt['log_sha256']==digest(WORK/'FOCUSED_TESTS_02.log'),'Test log changed')
    require(receipt['final_transfer_checks']['log_sha256']==digest(WORK/'FOCUSED_TRANSFER_04.log'),'Final transfer proof changed')
    for name,h in receipt['tested_runtime_sources'].items():require(digest(ROOT/name)==h,'Runtime changed after tested proof: '+name)
    plan=read(WORK/'PLAN.json');authority=read(WORK/'AUTHORITY_PROPOSAL.json')
    runtime.deadline_guard(plan,time.time())
    t=transfer.validate(authority,plan)
    require(not Path(t['exclusive_claim_path']).exists(),'No production transfer during preparation')
    require(plan['maximum_hold_micro']+authority['protected_current_micro']<=authority['cap_micro'],'Prospective full reservation must fit')
    for name in ('companions.strict_transport_timeout_v1.native','companions.strict_transport_timeout_v1.deadline',
                 'companions.openrouter_candidate_v1.credentials','benchmark.local_settings'):
        importlib.import_module(name)
    paths=set()
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            path=Path(filename).resolve()
            if path.is_relative_to(ROOT) and path.suffix=='.py':paths.add(path)
    paths.update((ROOT/'companions/bank_v2_pilot_c2').glob('*.py'))
    paths.update(WORK.glob('*.json'));paths.update(WORK.glob('*.md'));paths.update(WORK.glob('*.log'));paths.add(WORK/'RUNTIME_DIFF.patch')
    pins=dict(old_seal['sources']);pins.update(inputs['preserved_parent_files'])
    pins.update({str(p.relative_to(ROOT)):digest(p) for p in sorted(paths) if p.is_file()})
    cache=VerifiedSources();cache.verify(pins)
    save(WORK/'SEAL.json',{'version':'bank-v2-m3-c2-seal-v1','sealed_at':time.time(),
        'parent_seal_sha256':inputs['parent_seal_sha256'],'parent_closed_book_sha256':inputs['closed_book_sha256'],
        'predecessor_summary_sha256':digest(WORK/'PARENT_SUMMARY.json'),'owner_review_snapshot_sha256':digest(WORK/'REVIEW_INPUT.md'),
        'criteria_sha256':digest(WORK/'PASS_CRITERIA.json'),'continuation_rules_sha256':digest(WORK/'CONTINUATION_RULES.json'),
        'plan_sha256':digest(WORK/'PLAN.json'),'runtime':'Python 3.11.13','sources':pins,
        'approved_recommendations':[1,2,3,4],'runtime_behavior_change':'Prospective terminal transport_unknown, separate three-per-provider counter; conserved proven-unsent capacity transfer'
        ,'capacity_transfer_sha256':digest(WORK/'CAPACITY_TRANSFER.json'),'capacity_transfer_executed':False,'new_reserve_added_micro':0,'aggregate_commitment_micro':225183389,
        'finish_before_local':plan['finish_before_local'],'closeout_margin_seconds':720,
        'ready_requests_byte_identical':102,'dispatchable_never_sent_slots':176,'excluded_permanently_missing_dependents':2,
        'preserved_parent_files':len(inputs['preserved_parent_files']),'preserved_parent_sealed_sources':len(old_seal['sources']),
        'paid_calls':0,'native_admitted':False,'claude_continuation_check':False,'owner_launch_go':False,
        'fresh_public_prices_and_automated_openrouter_credit_due_at_admission':True,
        'native_balance_observations':'Carry original owner observations with prior cost/UNKNOWN reserve arithmetic; no new console receipts.',
        'full_source_verifications':cache.full_checks})
    # Explicit source/document/checkpoint allowlist. No paid answers, raw paid
    # captures, request bodies, historical databases, credentials or Git objects.
    names=('BANK.json','ANCHOR_INPUTS.json','BASELINE_COMPARISON.json','PASS_CRITERIA.json','PLAN.json',
        'PARENT_SUMMARY.json','AUTHORITY_PROPOSAL.json','INHERITED.json','CONTINUATION_RULES.json','IDENTITY_PROOF.json',
        'CONTINUATION_INPUTS.json','CAPACITY_TRANSFER.json','FINAL_OFFLINE_CHECKS.json','VALIDATION_RECEIPTS.json',
        'TEST_EXECUTOR_01.json','TEST_EXECUTOR_02.json','TEST_EXECUTOR_03.json','TEST_EXECUTOR_04.json','OFFLINE_FIXTURE_METRICS.json',
        'FOCUSED_TESTS_01.log','FOCUSED_TESTS_02.log','FOCUSED_TRANSFER_03.log','FOCUSED_TRANSFER_04.log','REVIEW_INPUT.md','CONTINUATION_CHECKPOINT.md','RUNTIME_DIFF.patch','SEAL.json')
    allowed=set((ROOT/'companions/bank_v2_pilot_c2').glob('*.py'))
    allowed.update(WORK/n for n in names)
    allowed.update(p for p in (WORK/'history').rglob('*.md'))
    allowed.update(ROOT/n for n in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md'))
    manifest={str(p.relative_to(ROOT)):digest(p) for p in sorted(allowed)}
    with tarfile.open(WORK/'CONTINUATION_CHECKPOINT.tar','x') as archive:
        for name in manifest:archive.add(ROOT/name,arcname=name,recursive=False)
    save(WORK/'CONTINUATION_CHECKPOINT.json',{'archive_sha256':digest(WORK/'CONTINUATION_CHECKPOINT.tar'),
        'seal_sha256':digest(WORK/'SEAL.json'),'allowlisted_files':manifest,'paid_calls':0,'admitted':False,
        'excludes':['credentials','historical books','paid answers/captures','request bodies','Git objects'],
        'stop':'Claude continuation check; no paid calls made or authorized by this checkpoint',
        'finish_before_local':plan['finish_before_local']})
    print(json.dumps({'sealed_sources':len(pins),'allowlisted_files':len(manifest),'seal_sha256':digest(WORK/'SEAL.json'),
        'archive_sha256':digest(WORK/'CONTINUATION_CHECKPOINT.tar'),'paid_calls':0,'admitted':False}))

if __name__=='__main__':main()
