"""Write-once M2 seal and recoverable allowlisted checkpoint; no paid dispatch."""
from pathlib import Path
import re
import sys
import time
import zipfile
import hashlib
from .common import ROOT,WORK,M1,PARENT,read,save,digest,sha,require,VerifiedSources
from .prepare import build
from .runtime import verify_release


def main():
    require(sys.version_info[:3]==(3,11,13),'Python 3.11.13 required')
    require(not (WORK/'SEAL.json').exists(),'Consumed sealer: preserve this checkpoint')
    require(not (WORK/'execution').exists() and not any(WORK.rglob('GO.json')),'No paid run or go at M2')
    t2=read(WORK/'receipts/FOCUSED_TESTS_02.json');t3=read(WORK/'receipts/FOCUSED_TESTS_03.json')
    require(t2['success'] and t3['success'] and t2['tests_run']==15 and t3['tests_run']==9,'Focused tests must pass')
    require(digest(WORK/'receipts/FOCUSED_TESTS_02.log')==t2['log_sha256'] and digest(WORK/'receipts/FOCUSED_TESTS_03.log')==t3['log_sha256'],'Immutable test logs')
    for path,h in t3['source_hashes'].items():require(digest(ROOT/path)==h,'Tested source drift: '+path)
    for path,h in t2['source_hashes'].items():
        if not path.endswith('/test_release.py'):require(digest(ROOT/path)==h,'Preparation-tested source drift: '+path)
    for name,value in build().items():require(read(WORK/name)==value,'Exact package reconstruction: '+name)
    verify_release()
    release=read(WORK/'RELEASE_RECEIPT.json');protocol=read(M1/'HOLD_RELEASE_PROTOCOL.json')
    require(release['amount_micro']==39244548 and release['disposition']=='release' and release['donor_mutations']==0,'Reviewed release only')
    protected=read(M1/'PROTECTED_INPUTS.json')
    for path,m in protected['file_metadata'].items():
        s=(ROOT/path).stat();require(s.st_size==m['size'] and s.st_mtime_ns==m['mtime_ns'],'Historical metadata changed: '+path)
    for path,h in protected['sha256'].items():require(digest(ROOT/path)==h,'Historical hash drift: '+path)
    # M1 files remain intact; its review source alone appended the signed-off check.
    checkpoint=read(M1/'M1_REVISION1_CHECKPOINT.json')
    for path,h in checkpoint['allowlisted_files'].items():
        if path in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md','docs/BANK_V2_ROUND3_M1_REVIEW.md'):continue
        require(digest(ROOT/path)==h,'M1 checkpoint artifact changed: '+path)
    counter=read(WORK/'COUNTERS.json');plan=read(WORK/'PLAN.json')
    require(counter['one_new_google_block_would_stop'] and plan['prior_content_blocks']=={'google':2,'minimax':0,'openrouter':0},'Counter seeds not reset')
    require(read(WORK/'BASELINE_COMPARISON.json')['complete_numeric_pairs']==23,'Original-only baseline coverage')
    credit=read(WORK/'OPENROUTER_CREDIT_OBSERVATION.json')
    require(credit['remaining_micro']>=plan['maximum_hold_by_provider_micro']['openrouter'],'Preparation credit below full router hold')
    require(not (WORK/'owner-observations').exists(),'No owner yes inferred at M2')
    # This is preparation-only evidence; freshness must be re-established at launch.
    links=0;pending={WORK/'SEAL.json',WORK/'M2_CHECKPOINT.json'}
    for p in WORK.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if link.startswith(('http:','https:','#')):continue
            target=(p.parent/link.split('#',1)[0]).resolve();links+=1
            require(target.exists() or target in pending,'Broken documentation link: '+link)
    save(WORK/'receipts/PRESEAL_VERIFICATION.json',{'verified':True,'at':time.time(),'unique_focused_tests':16,
        'release_tests':9,'preparation_tests':7,'historical_files_preserved':len(protected['file_metadata']),
        'frozen_inputs':12,'old_donor_hash_unchanged':True,'release_reconciled':True,'new_pilot_admitted':False,
        'candidate_requests':36,'anchor_requests':48,'candidate_review_templates':72,'local_links_checked':links,
        'paid_calls':0,'pretests':0,'regrading':False,'push':False})
    paths={p for p in WORK.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    paths.update((ROOT/'companions/bank_v2_round3_m2').glob('*.py'))
    # Bind every loaded local Python dependency of the exact executor/compiler/store.
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            p=Path(filename).resolve()
            if p.is_relative_to(ROOT) and p.suffix=='.py':paths.add(p)
    paths.update(ROOT/p for p in protected['sha256'])
    paths.update(ROOT/item['source'] for item in read(WORK/'FROZEN_INPUTS.json')['files'].values())
    paths.update(ROOT/p for p in read(M1/'HOLD_RELEASE_PROPOSAL.json')['proof_sources'])
    paths.update([ROOT/protocol['exclusive_intent_path'],ROOT/protocol['future_allocation_registry_path']])
    paths.update(M1/n for n in ('OWNER_AUTHORITY.json','OWNER_AMENDMENTS.md','INVARIANTS.json','HOLD_RELEASE_PROPOSAL.json','HOLD_RELEASE_PROTOCOL.json','M1_REVISION1_CHECKPOINT.json','AUTHOR_AUDIT.md'))
    paths.update([ROOT/'work/batch1-recovery-v1/prices/PROFILES.json',PARENT/'execution/pilot/ADMISSION_ARTIFACTS.json',PARENT/'execution/pilot/VERIFICATION.json',PARENT/'SEAL.json',
        ROOT/'work/bank-v2-pilot-round2-m2/EXECUTION_RULES.md',ROOT/'docs/BANK_V2_AUTHORING_RULES_ROUND3.md'])
    # Mutable coordination documents are snapshotted above, not pinned live.
    pins={str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)};VerifiedSources().verify(pins)
    budget=read(WORK/'BUDGET.json')
    save(WORK/'SEAL.json',{'version':'bank-v2-round3-m2-seal-v1','sealed_at':time.time(),'runtime':'Python 3.11.13',
        'runtime_module':'companions.bank_v2_round3_m2.runtime','sources':pins,'frozen_inputs_sha256':digest(WORK/'FROZEN_INPUTS.json'),
        'criteria_sha256':digest(WORK/'PASS_CRITERIA.json'),'parent_closed_book_sha256':release['donor_closed_book_sha256'],
        'release_receipt_sha256':digest(WORK/'RELEASE_RECEIPT.json'),'release_registry_sha256':digest(ROOT/protocol['future_allocation_registry_path']),
        'selected_variant':'original','output_contracts':plan['output_contracts'],'plan_sha256':digest(WORK/'PLAN.json'),
        'maximum_new_hold_micro':plan['maximum_hold_micro'],'provider_hold_micro':plan['maximum_hold_by_provider_micro'],
        'owner_confirmation_minimum_micro':read(WORK/'BALANCE_PREFLIGHT.json')['minimum_micro'],'margin_micro':budget['margin_micro'],
        'third_cumulative_google_content_block_stops':True,'counter_rules_unchanged':True,'no_fourth_round':True,
        'any_failure_owner_checkpoint':'Batch 2 with ceiling accepted, or stop at Batch 1; unchanged P6-only authoring-rule exception is not permission to proceed automatically.',
        'focused_tests_passed':16,'claude_M2_check':False,'owner_paid_go':False,'paid_calls':0,'native_admitted':False,
        'hold_release_applied':True,'hold_release_micro':39244548,'stop':'Claude M2 check; separate owner paid go and balance confirmation afterward.'})
    exclude={'CANDIDATE_REQUESTS.json','ANCHOR_REQUESTS.json'}
    allowed={p for p in WORK.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.md','.json','.log') and p.name not in exclude}
    allowed.update((ROOT/'companions/bank_v2_round3_m2').glob('*.py'))
    allowed.update(ROOT/n for n in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md'))
    allowed.update(M1/n for n in ('OWNER_AMENDMENTS.md','HOLD_RELEASE_PROPOSAL.json','HOLD_RELEASE_PROTOCOL.json'))
    hashes={str(p.relative_to(ROOT)):digest(p) for p in sorted(allowed)}
    archive=WORK/'M2_CHECKPOINT.zip'
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for path in hashes:z.write(ROOT/path,path)
    with zipfile.ZipFile(archive) as z:
        require(set(z.namelist())==set(hashes) and all(hashlib.sha256(z.read(p)).hexdigest()==h for p,h in hashes.items()),'Recoverable archive verified')
    save(WORK/'M2_CHECKPOINT.json',{'status':'ROUND3_M2_COMPLETE_STOP_FOR_CLAUDE','at':time.time(),
        'seal_sha256':digest(WORK/'SEAL.json'),'archive_sha256':digest(archive),'allowlisted_files':hashes,
        'archive_verified':True,'excludes':['credentials','databases','raw paid captures/answers','compiled candidate/judge request bodies','Git objects'],
        'paid_calls':0,'native_admitted':False,'release_applied':True,'owner_balance_confirmation_pending':True})
    print({'seal_sha256':digest(WORK/'SEAL.json'),'sealed_sources':len(pins),'checkpoint_files':len(hashes),'unique_tests':16,'release_applied':True,'paid_calls':0})

if __name__=='__main__':main()
