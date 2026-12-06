"""One authorized byte-reconciled relocation of an inert test archive only."""
import json
from pathlib import Path
from benchmark.partner_beta import portable_saved_v1 as s
from benchmark.partner_beta.partner_liability_binding_v1 import DiskEvidence
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.partner_beta_evidence import tree_hash

FAILURE='data/audit/portable_saved_v1_failed.json'
FAILURE_SHA='3611e15a0ab40ad45e7fc7ec08ca3a54e8f0806456b035508d361eb9581ef111'
SOURCE='work/portable-saved-v1-inputs/relocated-offline-acceptance-v1-complete'
DESTINATION='data/fixtures/portable_saved_v1_corrected_inputs/relocated-offline-acceptance-v1-complete'
INTENT='data/audit/portable_saved_v1_relocation_intent.json'
PROOF='data/audit/portable_saved_v1_relocation_verified.json'
NATIVE_TURN='01a1bf7c-c1c8-7021-94f0-1675e780964b'


def ledgers():
    return {name:s.p.digest(s.p.ROOT/name) for name in DiskEvidence().ledgers()}


def marks(folder,names):
    p=s.p
    p.require(folder==folder.resolve() and folder.is_dir(),'Exact unlinked package directory required')
    entries=list(folder.rglob('*'))
    p.require(all(not f.is_symlink() for f in entries),'Linked package entry')
    p.require({str(f.relative_to(folder)) for f in entries if f.is_file()}==set(names)
              and {str(f.relative_to(folder)) for f in entries if f.is_dir()}=={'archive'},'Exact 13-file package required')
    result={}
    for name,want in names.items():
        file=folder/name;st=file.stat()
        p.require(st.st_nlink==1 and p.digest(file)==want,'Copy differs from independently pinned original: '+name)
        result[name]={'sha256':want,'device':st.st_dev,'inode':st.st_ino,'size':st.st_size,'mtime_ns':st.st_mtime_ns}
    return result


def main():
    p=s.p;source=p.ROOT/SOURCE;dest=p.ROOT/DESTINATION
    p.require(p.digest(p.ROOT/FAILURE)==FAILURE_SHA,'Original failure closeout changed')
    failure=p.read(p.ROOT/FAILURE)
    p.require(all(p.digest(p.ROOT/f)==h for f,h in failure['failed_artifact_sha256'].items()),'Failed source/log changed')
    p.require(not dest.exists() and not dest.parent.exists() and not (p.ROOT/INTENT).exists()
              and not (p.ROOT/PROOF).exists(),'Existing/uncertain recovery must not be retried')
    anchor,pins=s.authority()
    original='data/fixtures/offline_operator_v1/acceptance-v1-complete'
    delivery=p.read(p.ROOT/s.c.PARENT)['fixture_artifact_sha256']['acceptance-v1-complete']
    p.require(len(delivery)==13 and all(pins.get(f)==h for f,h in delivery.items()),'Original producer pins absent')
    names={str(Path(f).relative_to(original)):h for f,h in delivery.items()}
    before_marks=marks(source,names);original_marks=marks(p.ROOT/original,names)
    additions={SOURCE+'/'+name:names[name] for name in ('archive/admission.sqlite','archive/execution.sqlite')}
    expected=anchor['actual_ledger_inventory_sha256']
    p.require(len(expected)==24 and additions==failure['reconciliation']['added_detected_files']
              and ledgers()=={**expected,**additions},'Unexpected ledger/inventory difference; stop')
    expected_tree=(anchor['original_candidate_tree']['files'],anchor['original_candidate_tree']['sha256'])
    p.require(tree_hash(p.ROOT/'work/partner-beta-gemini-v2/run-001')==expected_tree,'Original candidate tree changed')
    intent={'version':'portable-saved-v1-identified-artifact-relocation','native_turn':NATIVE_TURN,
        'failure':{'path':FAILURE,'sha256':FAILURE_SHA},'source':SOURCE,'destination':DESTINATION,
        'independent_delivery':{'path':s.c.PARENT,'sha256':s.c.PARENT_SHA},'original_package':original,
        'original_package_marks':original_marks,'source_marks':before_marks,'relative_file_sha256':names,
        'pre_scan_sha256':ledgers(),'original_24_ledger_sha256':expected,
        'scope':'rename this single inert copy; no originals, scanner exemptions, claims or execution',
        'resume_allowed':False,'automatic_successor':False}
    write_new(p.ROOT/INTENT,intent)
    # Same-filesystem rename retains bytes/inodes and is reversible. Never
    # replace a destination or remove any original ledger/package/history.
    dest.parent.mkdir(mode=0o700)
    p.require(marks(source,names)==before_marks and not dest.exists(),'Pre-move identity changed')
    source.rename(dest)
    p.require(not source.exists() and marks(dest,names)==before_marks,'Relocation identity/bytes not reconciled')
    p.require(ledgers()==expected and marks(p.ROOT/original,names)==original_marks,'Original ledger/package changed')
    p.require(s.authority()[1]==pins and tree_hash(p.ROOT/'work/partner-beta-gemini-v2/run-001')==expected_tree,
              'Protected source/candidate tree changed')
    restored=s.preservation()
    p.require(restored['ledgers']==expected,'Unchanged normal preservation must pass before testing')
    proof={**intent,'version':'portable-saved-v1-relocation-verified','intent_file_sha256':p.digest(p.ROOT/INTENT),
        'destination_marks':marks(dest,names),'post_scan_sha256':ledgers(),'normal_preservation_passed':True,
        'original_candidate_tree':anchor['original_candidate_tree'],'failed_sources_and_log_unchanged':True,
        'cost':restored['cost'],'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'holds_released':False,'no_deletion':True,'recoverable_at':DESTINATION}
    write_new(p.ROOT/PROOF,proof)
    print(json.dumps({'proof':PROOF,'sha256':p.digest(p.ROOT/PROOF),'moved_files':len(names),
        'original_ledgers':len(expected),'normal_preservation_passed':True,'cost':restored['cost']}))


if __name__=='__main__':main()
