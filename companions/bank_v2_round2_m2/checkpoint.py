"""One-time offline seal and allowlisted checkpoint; never launches a phase."""
from pathlib import Path
import json
import re
import sys
import tarfile
import time
from .common import ROOT, WORK, read, digest, sha, save, require, VerifiedSources
from . import runtime
from .prepare import build, criteria


def main():
    require(sys.version_info[:3]==(3,11,13),'Python 3.11.13 required')
    require(not (WORK/'SEAL.json').exists(),'Existing seal is write-once; use a reviewed revision')
    require(not (WORK/'execution').exists(),'No native phase during M2 preparation')
    require(not any(WORK.rglob('GO.json')),'No owner go created during preparation')
    receipt=read(WORK/'VALIDATION_RECEIPTS.json')
    require(receipt['success'] and receipt['distinct_behavior_tests_passed']==18 and receipt['paid_calls']==0,'Focused behavior coverage required')
    for name,h in receipt['tested_runtime_sources'].items():require(digest(ROOT/name)==h,'Runtime changed after tests: '+name)
    require(digest(ROOT/'companions/bank_v2_round2_m2/test_offline.py')==receipt['focused_test_source_sha256'],'Test source changed')
    for name,h in receipt['receipts'].items():require(digest(WORK/name)==h,'Earlier receipt changed')
    preservation=read(WORK/'INPUT_PRESERVATION.json')['immutable_files']
    for name,h in preservation.items():require(digest(ROOT/name)==h,'Preserved input changed: '+name)
    old=read(ROOT/'work/bank-v2-pilot-round2-m1/PROTECTED_INPUTS.json')
    for name,m in old['before_file_metadata'].items():
        s=(ROOT/name).stat();require(s.st_size==m['size'] and s.st_mtime_ns==m['mtime_ns'],'Protected historical file changed: '+name)
    for name,h in old['sha256'].items():require(digest(ROOT/name)==h,'Protected source hash changed: '+name)
    for name,value in build().items():require(read(WORK/name)==value,'Prepared artifact reconstruction: '+name)
    require(read(WORK/'PASS_CRITERIA.json')==criteria(),'Criteria reconstruction')
    require(read(WORK/'BUDGET.json')['margin_micro']==13786017,'Budget arithmetic')
    # Capture the imported executable dependency closure without reading keys.
    paths=set()
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            p=Path(name).resolve()
            if p.is_relative_to(ROOT) and p.suffix=='.py':paths.add(p)
    paths.update((ROOT/'companions/bank_v2_round2_m2').glob('*.py'))
    paths.update(p for p in WORK.iterdir() if p.is_file())
    for folder in ('history','receipts','prices'):
        paths.update(p for p in (WORK/folder).rglob('*') if p.is_file())
    c2=ROOT/'work/bank-v2-pilot-m3-c2';prior=read(c2/'SEAL.json')
    pins=dict(prior['sources']);pins.update(preservation)
    for name in ('SEAL.json','run/authority.sqlite','run/HANDOFF.json','m3-handoff/CLOSEOUT_AUDIT.json','m3-handoff/M3_COMBINED_READOUT.json'):
        p=c2/name;pins[str(p.relative_to(ROOT))]=digest(p)
    combined=read(c2/'m3-handoff/M3_COMBINED_READOUT.json')
    for binding in combined['attempt_bindings'].values():
        for kind in ('request','capture'):pins[binding[kind+'_path']]=binding[kind+'_sha256']
    for p in paths:pins[str(p.relative_to(ROOT))]=digest(p)
    verifier=VerifiedSources();verifier.verify(pins)
    save(WORK/'receipts/PRESEAL_VERIFICATION.json',{'success':True,'paid_calls':0,
        'protected_historical_metadata_files':len(old['before_file_metadata']),
        'preserved_C2_source_pins':len(prior['sources']),'new_input_preservation_pins':len(preservation),
        'prepared_artifacts_reconstructed':True,'criteria_reconstructed':True,'old_receipts_preserved':True,
        'no_native_execution_directory':True,'no_go_record':True,
        'prior_attempt_bindings_verified':len(combined['attempt_bindings'])})
    p=WORK/'receipts/PRESEAL_VERIFICATION.json';pins[str(p.relative_to(ROOT))]=digest(p)
    save(WORK/'SEAL.json',{'version':'bank-v2-round2-m2-seal-v1','sealed_at':time.time(),
        'runtime':'Python 3.11.13','runtime_module':'companions.bank_v2_round2_m2.runtime',
        'parent_closed_book_sha256':read(WORK/'PARENT_SUMMARY.json')['closed_book_sha256'],
        'parent_seal_sha256':digest(c2/'SEAL.json'),'sources':pins,
        'criteria_sha256':digest(WORK/'PASS_CRITERIA.json'),'pilot_plan_sha256':digest(WORK/'PLAN.json'),
        'remeasure_plan_sha256':digest(WORK/'REMEASURE_PLAN.json'),'output_contract':'source-evidence-positional-output-v1 (MiniMax only)',
        'pre_call_criteria':True,'full_source_verifications':verifier.full_checks,
        'ready_for_claude_check':True,'claude_check':False,'owner_go':False,'paid_calls':0,'native_admitted':False,
        'new_reserve_admitted_micro':0,'historical_holds_released':False,
        'combined_prospective_ceiling_micro':91784436,'remaining_after_combined_commitment_micro':13786017,
        'phase_gates':'Re-measure requires a new owner go; pilot additionally requires 24/24 gate, Claude analysis and a different owner go bound to the closed re-measure book.',
        'admission_evidence_due':'Fresh public prices and OpenRouter credit; one numerical owner observation per Google/MiniMax account covering combined provider commitment.'})
    # Recoverable local checkpoint: explicit allowlist, no purchased responses,
    # compiled request bodies, databases, credentials or Git objects.
    names=('README.md','MINIMAX_CONTRACT_PROPOSAL.md','PASS_CRITERIA.md','PASS_CRITERIA.json',
        'BUDGET.md','BUDGET.json','EXECUTION_RULES.md','EXECUTION_RULES.json','PLAN.json','REMEASURE_PLAN.json',
        'MINIMAX_REJECT_ANALYSIS.json','BANK.json','ANCHOR_INPUTS.json','REVIEW_TEMPLATES.json',
        'PARENT_SUMMARY.json','AUTHORITY_PROPOSAL.json','BASELINE_COMPARISON.json','FUTURE_PRICE_FORECAST.json',
        'CANDIDATE_PROFILES.json','INPUT_PRESERVATION.json','BALANCE_PREFLIGHT.json',
        'OPENROUTER_CREDIT_OBSERVATION.json','VALIDATION_RECEIPTS.json','SEAL.json')
    allowed=set(ROOT/'companions/bank_v2_round2_m2'/p.name for p in (ROOT/'companions/bank_v2_round2_m2').glob('*.py'))
    allowed.update(WORK/n for n in names)
    allowed.update(p for p in (WORK/'receipts').iterdir() if p.is_file())
    allowed.update(p for p in (WORK/'history').rglob('*') if p.is_file())
    allowed.update(ROOT/n for n in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md'))
    manifest={str(p.relative_to(ROOT)):digest(p) for p in sorted(allowed)}
    with tarfile.open(WORK/'M2_CHECKPOINT.tar','x') as tar:
        for name in manifest:tar.add(ROOT/name,arcname=name,recursive=False)
    save(WORK/'M2_CHECKPOINT.json',{'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),
        'seal_sha256':digest(WORK/'SEAL.json'),'allowlisted_files':manifest,
        'excludes':['raw purchased answers/captures','compiled request bodies','databases','credentials','Git objects'],
        'paid_calls':0,'native_admitted':False,'stop':'Claude M2 check; no paid owner go'})
    print(json.dumps({'seal_sha256':digest(WORK/'SEAL.json'),'sealed_sources':len(pins),
        'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),'allowlisted_files':len(manifest),'paid_calls':0}))


if __name__=='__main__':main()
