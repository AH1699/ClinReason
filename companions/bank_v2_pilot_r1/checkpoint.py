"""Seal the owner-approved M2 R1–R4 revision once; preserve its predecessor."""
from pathlib import Path
import importlib
import json
import sys
import tarfile
import time
from .common import ROOT, WORK, PRICE_DIR, M1, read, save, digest, sha, require, VerifiedSources
from . import runtime


def main():
    require(sys.version_info[:3]==(3,11,13),'Maintained Python 3.11.13 required')
    require(not (WORK/'SEAL.json').exists(),'Existing seal is preserved; make a reviewed revision instead')
    prices=read(PRICE_DIR/'PRICE_EVIDENCE.json')
    require(prices['observed_at']<=time.time()<prices['expires_at'],'Fresh public prices before sealing proof')
    require(not (WORK/'run').exists(),'M2 cannot contain a paid admission')
    revision_inputs=read(WORK/'REVISION_INPUTS.json')
    for name,h in revision_inputs['preserved_files'].items():
        require(digest(ROOT/name)==h,'Previous M2 artifact or runtime changed: '+name)
    require(digest(WORK/'REVIEW_INPUT.md')==revision_inputs['review_sha256'],'Immutable owner-review snapshot changed')
    previous=ROOT/'work/bank-v2-pilot-m2'
    require(digest(previous/'SEAL.json')==revision_inputs['parent_seal_sha256'],'Previous M2 seal changed')
    old_seal=read(previous/'SEAL.json')
    for name,h in old_seal['sources'].items():
        require(digest(ROOT/name)==h,'Previous M2 sealed source changed: '+name)
    receipts=read(WORK/'VALIDATION_RECEIPTS.json')
    require(receipts['success'] and receipts['tests_run']==18 and receipts['paid_calls']==0,'Passing focused revision proof required')
    protected=read(M1/'PROTECTED_INPUTS.json');revision=read(M1/'REVIEW_REVISION_INPUTS.json')
    for name,expected in protected['before_file_metadata'].items():
        stat=(ROOT/name).stat();require({'mtime_ns':stat.st_mtime_ns,'size':stat.st_size}==expected,'Historical metadata changed: '+name)
    for name,h in protected['sha256'].items():
        if name=='docs/BANK_V2_EXECUTION_PLAN.md':
            require(digest(ROOT/name)==read(WORK/'PASS_CRITERIA.json')['plan_sha256'],'Approved plan changed')
        else:require(digest(ROOT/name)==h,'Historical source hash changed: '+name)
    # Import the lazy transport dependencies without reading credentials or
    # invoking transports. All local imported source modules become pins.
    for name in ('companions.strict_transport_timeout_v1.native','companions.strict_transport_timeout_v1.deadline',
                 'companions.openrouter_candidate_v1.credentials','benchmark.local_settings'):
        importlib.import_module(name)
    paths=set()
    for module in list(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            p=Path(filename).resolve()
            if p.is_relative_to(ROOT) and p.suffix=='.py':paths.add(p)
    paths.update((ROOT/'companions/bank_v2_pilot_r1').glob('*.py'))
    paths.update((M1/'families').glob('*.json'));paths.update((M1/'reviews').glob('*.json'))
    paths.update(WORK.glob('*.json'))
    paths.add(WORK/'REVIEW_INPUT.md')
    paths.update(previous/name for name in ('SEAL.json','M2_CHECKPOINT.json','M2_CHECKPOINT.tar'))
    paths.update(PRICE_DIR.glob('*'))
    paths.update(ROOT/name for name in ('docs/BANK_V2_EXECUTION_PLAN.md','docs/BANK_V2_M1_REVIEW.md',
        'docs/BANK_V2_AUTHORING_RULES.md','work/batch1-backfill-tail-v1/authority.sqlite',
        'work/batch1-backfill-tail-v1/VERIFICATION.json','work/batch1-recovery-report-v1/SUPPLEMENT.json',
        'work/large-batch1-v1/BATCH1_REPORT.json','work/batch1-recovery-v1/prices/PROFILES.json'))
    paths.update(M1/name for name in ('INVARIANTS.json','CHECK_REPORT.json','SOURCE_CATALOG.json',
        'SIGNOFF_VALIDATION_RECEIPTS.json','M1_SIGNOFF_INPUTS.json'))
    pins={str(p.relative_to(ROOT)):digest(p) for p in sorted(paths) if p.is_file()}
    cache=VerifiedSources();cache.verify(pins)
    save(WORK/'SEAL.json',{'version':'bank-v2-m2-r1-seal-v1','sealed_at':time.time(),
        'parent_seal_sha256':revision_inputs['parent_seal_sha256'],
        'owner_review_snapshot_sha256':digest(WORK/'REVIEW_INPUT.md'),
        'approved_changes':['R1','R2','R3','R4'],'target_launch_date_local':'2026-11-29','timezone':'America/New_York',
        'runtime':'Python 3.11.13','sources':pins,'criteria_sha256':digest(WORK/'PASS_CRITERIA.json'),
        'plan_sha256':digest(WORK/'PLAN.json'),'predecessor_summary_sha256':digest(WORK/'PARENT_SUMMARY.json'),
        'provider_balances_complete':False,'claude_M2_check':False,'owner_go':False,
        'native_balance_observations_due':'once per account at admission; no repeated console observations',
        'preserved_previous_M2_files':len(revision_inputs['preserved_files']),
        'preserved_previous_M2_sealed_sources':len(old_seal['sources']),
        'paid_calls':0,'native_admitted':False,'preserved_metadata_files':4067,'preserved_hashes':35,
        'approved_plan_transition_separately_bound':True,'full_source_verifications':cache.full_checks})
    # Only explicitly named new work, authoring changes and maintained handoff
    # documents. No historical book, paid capture, credential or Git object.
    allowed=set((ROOT/'companions/bank_v2_pilot_r1').glob('*.py'))
    allowed.update(p for p in WORK.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    allowed.update((M1/'families').glob('*.json'));allowed.update((M1/'reviews').glob('*.json'))
    allowed.update(M1/name for name in ('README.md','SIGNOFF_VALIDATION_RECEIPTS.json','M1_SIGNOFF_INPUTS.json',
        'CHECK_REPORT.json','PILOT_REWRITES.md','PILOT_REVIEW_ANSWERS.md','FAMILY_INDEX.md','validate_m1.py','render_m1.py'))
    allowed.update(ROOT/name for name in ('STATUS.md','docs/SESSION_HANDOFF.md','docs/BETA_WORKFLOW.md'))
    manifest={str(p.relative_to(ROOT)):digest(p) for p in sorted(allowed)}
    with tarfile.open(WORK/'M2_CHECKPOINT.tar','x') as archive:
        for name in manifest:archive.add(ROOT/name,arcname=name,recursive=False)
    save(WORK/'M2_CHECKPOINT.json',{'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),
        'seal_sha256':digest(WORK/'SEAL.json'),'allowlisted_files':manifest,'paid_calls':0,
        'excludes':['credentials','historical books','paid captures','paid answers','Git objects'],
        'parent_checkpoint_sha256':revision_inputs['parent_checkpoint_sha256'],
        'stop':'Claude checks R1–R4 revision; owner go and admission observations precede M3; target 29 November'})
    print(json.dumps({'sealed_sources':len(pins),'allowlisted_files':len(manifest),
        'seal_sha256':digest(WORK/'SEAL.json'),'archive_sha256':digest(WORK/'M2_CHECKPOINT.tar'),
        'paid_calls':0,'admitted':False}))


if __name__=='__main__':main()
