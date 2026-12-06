"""Write-once revision seal; preserve the prior seal and all source paths."""
from pathlib import Path
import json
import re
import sys
import tarfile
import time
from .common import ROOT,WORK,PARENT_WORK,read,save,digest,require,VerifiedSources
from . import runtime
from .prepare import build


def main():
    require(sys.version_info[:3]==(3,11,13),'Python 3.11.13 required')
    require(not (WORK/'SEAL.json').exists(),'Consumed sealer; preserve this revision')
    require(not (WORK/'execution').exists() and not any(WORK.rglob('GO.json')),'No native execution/go at M2')
    inputs=read(WORK/'REVISION_INPUTS.json');previous=read(PARENT_WORK/'SEAL.json')
    require(digest(PARENT_WORK/'SEAL.json')==inputs['parent_seal_sha256'],'Parent seal unchanged')
    for name,h in inputs['preserved_parent_files'].items():require(digest(ROOT/name)==h,'Prior checkpoint changed: '+name)
    snapshot=WORK/'history/before-revision/docs/BANK_V2_ROUND2_M2_REVIEW.md'
    require(digest(snapshot)==inputs['review_sha256'],'Immutable review authority')
    receipt=read(WORK/'VALIDATION_RECEIPTS.json');test=read(WORK/'receipts/FOCUSED_TESTS_01.json')
    require(receipt['success'] and receipt['tests_run']==25 and test['success'],'25 passing focused tests')
    require(digest(WORK/'receipts/FOCUSED_TESTS_01.log')==receipt['log_sha256']==test['log_sha256'],'Test log unchanged')
    for name,h in receipt['tested_runtime_sources'].items():require(digest(ROOT/name)==h,'Runtime changed after testing: '+name)
    for name,value in build().items():require(read(WORK/name)==value,'Exact reconstructed revision artifact: '+name)
    for name in ('BANK.json','CANDIDATE_REQUESTS.json','REMEASURE_REQUESTS.json','PASS_CRITERIA.json','BUDGET.json','BASELINE_COMPARISON.json'):
        require(digest(WORK/name)==digest(PARENT_WORK/name),'Preserved request/bank/criteria/budget: '+name)
    protected=read(ROOT/'work/bank-v2-pilot-round2-m1/PROTECTED_INPUTS.json')
    for name,m in protected['before_file_metadata'].items():
        s=(ROOT/name).stat();require(s.st_size==m['size'] and s.st_mtime_ns==m['mtime_ns'],'Historical metadata drift: '+name)
    for name,h in protected['sha256'].items():require(digest(ROOT/name)==h,'Historical source drift')
    pending={WORK/'SEAL.json',WORK/'M2_CHECKPOINT.json'};links=0
    for p in WORK.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if link.startswith(('https:','http:','#')):continue
            target=(p.parent/link.split('#',1)[0]).resolve();links+=1
            require(target.exists() or target in pending,'Broken local documentation link: '+link)
    paths=set()
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            p=Path(filename).resolve()
            if p.is_relative_to(ROOT) and p.suffix=='.py':paths.add(p)
    paths.update((ROOT/'companions/bank_v2_round2_m2_r1').glob('*.py'))
    paths.update(p for p in WORK.rglob('*') if p.is_file())
    pins=dict(previous['sources']);pins.update(inputs['preserved_parent_files'])
    pins.update({str(p.relative_to(ROOT)):digest(p) for p in paths})
    verifier=VerifiedSources();verifier.verify(pins)
    save(WORK/'receipts/PRESEAL_VERIFICATION.json',{'success':True,'paid_calls':0,'tests_run':25,
        'historical_metadata_files_preserved':len(protected['before_file_metadata']),
        'parent_sources_preserved':len(previous['sources']),'parent_files_preserved':len(inputs['preserved_parent_files']),
        'both_variants_reconstructed':True,'local_document_links_checked':links,
        'candidate_and_remeasure_requests_byte_identical':True,'criteria_and_budget_byte_identical':True})
    p=WORK/'receipts/PRESEAL_VERIFICATION.json';pins[str(p.relative_to(ROOT))]=digest(p)
    variants=read(WORK/'PILOT_VARIANTS.json')['variants']
    save(WORK/'SEAL.json',{'version':'bank-v2-round2-m2-revision1-seal','sealed_at':time.time(),
        'parent_seal_sha256':inputs['parent_seal_sha256'],'parent_closed_book_sha256':previous['parent_closed_book_sha256'],
        'review_snapshot_sha256':digest(snapshot),'runtime':'Python 3.11.13','runtime_module':'companions.bank_v2_round2_m2_r1.runtime',
        'sources':pins,'criteria_sha256':digest(WORK/'PASS_CRITERIA.json'),
        'pilot_variants':{name:{'contract':v['contract'],'plan_sha256':digest(WORK/v['plan']),
            'anchor_requests_sha256':digest(WORK/v['anchors']),'review_templates_sha256':digest(WORK/v['templates'])} for name,v in variants.items()},
        'remeasure_plan_sha256':digest(WORK/'REMEASURE_PLAN.json'),'control_baselines_sha256':digest(WORK/'CONTROL_BASELINES.json'),
        'failure_taxonomy_sha256':digest(WORK/'FAILURE_TAXONOMY.json'),
        'selection_rule':'Positional iff 24 completed first attempts, at most 1 rejected, no UNKNOWN/terminal on any attempt and no new failure type; otherwise original.',
        'R2':'Descriptive exact-level agreement on eleven controls; flag >=3 numeric differences >=1 level before pilot go. No contract/score change.',
        'run_exactly_one_pilot_variant':True,'combined_ceiling_micro':91784436,'margin_micro':13786017,
        'tests_passed':25,'ready_for_claude_short_recheck':True,'claude_check':False,'owner_go':False,
        'paid_calls':0,'native_admitted':False,'historical_holds_released':False})
    names=('README.md','REVISION_RESPONSE.md','EXECUTION_RULES.md','REVISION_INPUTS.json','PILOT_VARIANTS.json',
        'REMEASURE_PLAN.json','CONTROL_BASELINES.json','FAILURE_TAXONOMY.json','PASS_CRITERIA.json','BUDGET.json',
        'BANK.json','ANCHOR_INPUTS.json','AUTHORITY_PROPOSAL.json','PARENT_SUMMARY.json','BASELINE_COMPARISON.json',
        'CANDIDATE_PROFILES.json','FUTURE_PRICE_FORECAST.json','BALANCE_PREFLIGHT.json','OPENROUTER_CREDIT_OBSERVATION.json',
        'MINIMAX_REJECT_ANALYSIS.json','VALIDATION_RECEIPTS.json','SEAL.json')
    allowed=set(ROOT/'companions/bank_v2_round2_m2_r1'/p.name for p in (ROOT/'companions/bank_v2_round2_m2_r1').glob('*.py'))
    allowed.update(WORK/n for n in names)
    allowed.update(WORK/'variants'/v/n for v in variants for n in ('PLAN.json','REVIEW_TEMPLATES.json'))
    allowed.update(p for folder in ('receipts','history') for p in (WORK/folder).rglob('*') if p.is_file())
    allowed.update(ROOT/n for n in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md'))
    manifest={str(p.relative_to(ROOT)):digest(p) for p in sorted(allowed)}
    with tarfile.open(WORK/'M2_CHECKPOINT.tar','x') as archive:
        for name in manifest:archive.add(ROOT/name,arcname=name,recursive=False)
    save(WORK/'M2_CHECKPOINT.json',{'seal_sha256':digest(WORK/'SEAL.json'),'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),
        'allowlisted_files':manifest,'paid_calls':0,'native_admitted':False,
        'excludes':['credentials','raw purchased outputs/captures','compiled request bodies','databases','Git objects'],
        'stop':'Claude short recheck. No paid launch.'})
    print(json.dumps({'seal_sha256':digest(WORK/'SEAL.json'),'sealed_sources':len(pins),'checkpoint_files':len(manifest),
        'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),'paid_calls':0}))


if __name__=='__main__':main()
