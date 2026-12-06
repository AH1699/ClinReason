"""Read-only stage lineage over the EXISTING validated prospective journal.

No independent ledger, sender, inferred answer, reference-answer substitution or
score. Current reusable scope is the project's initial -> update protocol.
"""
from copy import deepcopy
from pathlib import Path
import argparse, hashlib, json
from . import live, runner
from .budget import require, sha


def text_sha(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()


def inspect(directory, *, root=runner.ROOT):
    """Reuse live.inspect's raw/parsed-result/context/hash and dependency checks."""
    directory=Path(directory);manifest,bundle,outcomes,current=live.inspect(directory,root)
    records=[];bank={}
    for row in manifest['rows']:
        out=outcomes.get(row['id'])
        if row['kind']!='candidate' or not out or out['status']!='accepted':continue
        cell=manifest['cells'][row['cell_id']]
        require(cell['candidate_model']==row['model']==manifest['candidate']['model'],'Cross-model stage')
        prior=bank.get((row['cell_id'],'initial')) if row['stage']=='update' else None
        require(row['stage']=='initial' or prior is not None,'Missing accepted predecessor')
        text=out['result']['text']
        record={'cell_id':row['cell_id'],'family_id':cell['family_id'],'language':cell['language'],
            'candidate_model':row['model'],'stage':row['stage'],'job_id':row['id'],
            'answer':text,'answer_sha256':text_sha(text),'raw_capture_sha256':out['raw_sha256'],
            'saved_context_sha256':out['context_sha256'],
            'predecessor':None if prior is None else {k:prior[k] for k in
                ('cell_id','candidate_model','stage','job_id','answer_sha256','raw_capture_sha256')},
            'simulation_only':manifest.get('simulation_only',False)}
        bank[row['cell_id'],row['stage']]=record;records.append(record)
    return {'format':'existing-journal-stage-lineage-v1','run_manifest_sha256':runner.digest(directory/'manifest.json'),
        'candidate_model':manifest['candidate']['model'],'simulation_only':manifest.get('simulation_only',False),
        'records':records,'validated_next_status':current['status'],'provider_calls':0,
        'record_source':'live.inspect accepted candidate outcomes, redecoded from captured bytes',
        'supported_stages':['initial','update'],'not_a_dispatch_permit':True,'clinical_validation':False}


def _validated(directory,cell_id,stage,candidate_model,root):
    require(stage in runner.STAGES,'Unsupported stage; no invented extension')
    # Revalidate the original journal on every packet request; exported views
    # are never used as an authority or accepted as caller-supplied predecessors.
    manifest,bundle,outcomes,current=live.inspect(directory,root)
    require(candidate_model==manifest['candidate']['model'],'Cross-model predecessor')
    require(cell_id in manifest['cells'],'Missing or foreign conversation')
    cell=manifest['cells'][cell_id]
    require(cell['candidate_model']==candidate_model,'Cross-model cell')
    answers={}
    for row in manifest['rows']:
        if row.get('cell_id')==cell_id and row['kind']=='candidate':
            out=outcomes.get(row['id'])
            if out and out['status']=='accepted':answers[row['stage']]=out['result']['text']
    if stage=='update':require('initial' in answers,'Missing accepted predecessor')
    return bundle,cell,answers


def candidate_messages(directory,cell_id,stage,*,candidate_model,root=runner.ROOT):
    bundle,cell,answers=_validated(directory,cell_id,stage,candidate_model,root)
    family=bundle['catalog'][cell['family_id']]['family']
    return runner.wire.old.pilot.candidate_history(family,cell['language'],stage,
        answers.get('initial') if stage=='update' else None)


def judge_packet(directory,cell_id,stage,*,candidate_model,root=runner.ROOT):
    bundle,cell,answers=_validated(directory,cell_id,stage,candidate_model,root)
    require(stage in answers,'Missing accepted target-stage answer')
    return runner.wire.candidate_packet(bundle,cell,stage,answers)


def export(directory,destination,*,root=runner.ROOT):
    view=inspect(directory,root=root);packets=[]
    for record in view['records']:
        packet=judge_packet(directory,record['cell_id'],record['stage'],candidate_model=view['candidate_model'],root=root)
        packets.append({'cell_id':record['cell_id'],'stage':record['stage'],'packet_sha256':sha(packet),'packet':packet})
    path=Path(destination);path.mkdir(parents=True,exist_ok=False)
    runner.write(path/'STAGE_ANSWERS.json',view)
    runner.write(path/'STAGE_JUDGE_PACKETS.json',{'packets':packets,'provider_calls':0,'not_a_dispatch_permit':True})
    return {'recorded_stages':len(view['records']),'packets':len(packets),'output':str(path),'provider_calls':0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',required=True,type=Path)
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    value=export(args.directory,args.output_dir) if args.output_dir else inspect(args.directory)
    print(json.dumps(value,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
