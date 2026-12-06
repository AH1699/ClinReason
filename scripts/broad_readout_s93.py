"""Read-only, text-free S93 terminal analysis; never credentials or dispatch.

Requires the exact approved run to be closed and its raw replay to verify.
Incomplete journals are deliberately not promoted to a final readout.
"""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
from unittest.mock import patch

from scripts import broad_tail_s93 as s
from scripts import broad_readout_s92 as earlier

RUN = '80d5d98f-86bd-4af9-b781-f107a1c1a304'
DIRECTORY = 'work/s93-runs/' + RUN
VERSION = 's93-exact-tail-closed-readout-v1'
JUDGES = earlier.JUDGES


def analyze(root, value, core, source):
    s.require(value['report_verified'] and not value['journal_open_or_incomplete'] and
        value['incomplete_tail'] is None and value['mode'] == 'live', 'Verified closed live run required')
    report = value['report']
    s.require(core.pending is None and report['new_reserved_attempts'] == report['new_settled_attempts'] <= 22,
        'Closed request conservation differs')
    new = {k:v for k,v in core.outcomes.items() if k not in source.outcomes}
    statuses = dict(Counter(v['status'] for v in new.values()))
    records = []
    for pair in report['pairs']:
        if pair['kind'] != 'judge_first': continue
        cell = core.cells[pair['cell_id']]
        rows = [r for r in core.rows if r['kind'] == 'judge_first' and
            r.get('cell_id') == pair['cell_id'] and r['model'] == pair['judge']]
        records.append({'cell_id':pair['cell_id'],'judge':pair['judge'],**cell,
            'split':'confirmation' if cell['family_id'] in core.bundle['split']['confirmation_family_ids'] else 'development',
            'score':deepcopy(pair['score'][1]) if pair['score'] is not None else None,
            'vector':earlier.prior.vector(pair['score'][0]) if pair['score'] is not None else None,
            'stage_status':{r['stage']:core.outcomes.get(r['id'],{'status':'unreached'})['status'] for r in rows}})
    pairs = earlier.matched(records)
    cost, usage, http, counts = Counter(),Counter(),Counter(),Counter()
    rejected, new_records = [], []
    for event in sorted((root/DIRECTORY/'events').iterdir()):
        reservation = s.read(event/'reservation.json');row = reservation['row']
        settled = s.read(event/'result.json');capture = s.read(event/'transport/0001.capture.json')
        s.require(all(s.old.digest((event/'transport'/p).read_bytes()) == h for p,h in settled['capture_hashes'].items()),
            'Settlement capture hashes differ')
        delta = s.old.engine.monitoring_delta(settled['accounting'],core.contexts[row['id']]['provider'])['delta_ticks']
        if delta is not None: cost[settled['outcome']['status']] += delta
        usage[settled['accounting']['status']] += 1;http[str(capture['status'])] += 1
        counts[row['kind'],settled['outcome']['status']] += 1
        record = {'event':int(event.name),'job_id':row['id'],'model':row['model'],'kind':row['kind'],
            'stage':row['stage'],'status':settled['outcome']['status'],'http_status':capture['status'],
            'raw_sha256':capture['body_sha256'],'estimated_usd':s.usd(delta) if delta is not None else None,
            'numeric_failure_score':None,'repaired_or_retried':False}
        new_records.append(record)
        if settled['outcome']['status'] == 'rejected':
            detail = {}
            if row['kind'] == 'judge_first':
                try:
                    raw=s.old.capture.strict_json((event/'transport/0001.raw.bin').read_bytes())
                    detail=earlier.prior.rejection_detail(raw,core.contexts[row['id']])
                except (ValueError,KeyError,TypeError,AttributeError):
                    detail={'first_failure':'not_structurally_classifiable_by_existing_detail_helper',
                        'numeric_score':None,'repair_or_rejudge':False}
            rejected.append({**record,**detail})
    s.require(source.known+sum(cost.values()) == core.known and core.known+core.reserve == core.monitored,
        'Cost conservation differs')
    candidates=Counter()
    for cid in core.cells:
        stages={stage for stage in earlier.prior.STAGES if (cid,stage) in core.answers}
        candidates['complete' if len(stages)==2 else 'initial_only' if stages=={'initial'} else 'unreached' if not stages else 'other_partial']+=1
    coverage={kind:{'planned':sum(r['kind']==kind for r in core.rows),**dict(Counter(
        core.outcomes.get(r['id'],{'status':'unreached'})['status'] for r in core.rows if r['kind']==kind))}
        for kind in sorted({r['kind'] for r in core.rows})}
    eligible,blocked,_=s.eligible(core.rows,core.outcomes)
    return {'version':VERSION,'read_only':True,'new_analysis_model_calls':0,'replay':s.summary(value),
        'new_outcomes':statuses,'combined_outcomes':dict(Counter(v['status'] for v in core.outcomes.values())),
        'new_by_kind':[{'kind':k[0],'status':k[1],'count':v} for k,v in sorted(counts.items())],
        'candidate_conversations':dict(candidates),'job_coverage':coverage,
        'judge_profiles':{j:earlier.profile([r for r in records if r['judge']==j]) for j in JUDGES},
        'by_model':earlier.grouped_coverage(records,pairs,'candidate_model',core.bundle['plan']['candidates']),
        'by_language':earlier.grouped_coverage(records,pairs,'language',core.bundle['plan']['languages']),
        'by_family':earlier.grouped_coverage(records,pairs,'family_id',core.bundle['catalog']),
        'by_split':earlier.grouped_coverage(records,pairs,'split',('development','confirmation')),
        'matched':pairs,'matched_summary':earlier.match_summary(pairs),
        'missing_stage_patterns':{j:dict(Counter(';'.join(k+':'+v for k,v in sorted(r['stage_status'].items()))
            for r in records if r['judge']==j and r['score'] is None)) for j in JUDGES},
        'new_records':new_records,'new_rejections':rejected,'historical_rejections_repaired':False,
        'spending':{'incremental_known_estimate_usd':s.usd(sum(cost.values())),
            'new_rejected_estimate_usd':s.usd(cost['rejected']),'known_cumulative_estimate_usd':s.usd(core.known),
            'unknown_reserves_usd':s.usd(core.reserve),'monitored_usd':s.usd(core.monitored),
            'new_unknown_attempts':core.unknown-source.unknown,'usage_status':dict(usage),'http_status':dict(http),
            'provider_invoice_verified':False,'reserve_is_charge_bound':False},
        'remaining':{'unreached_original_rows':len(core.rows)-len(core.outcomes),
            'conditionally_eligible_original_rows':len(eligible),'blocked_dependencies':blocked,
            'unvisited_tail_ids':[rid for rid in core.allowed if rid not in core.outcomes]},
        'calibration_complete':False,'clinical_validation':False,'headline_mean':None,'ranking':None,
        'score_fitting':False,'scoring_changed':False,'new_window_authorized':False,
        'limits':'One approved tail only; original S92 window 2 and any successor remain unapproved.',
        'control_repeat_confirmation_anchor_B_claim':'Report original coverage explicitly; unrun evidence remains missing.',
        'next_step':'Review the existing broad-protocol remainder at an owner decision; do not resume, retry, repair, add a panel or auto-dispatch.'}


def audit(root):
    root=Path(root).resolve();d=root/DIRECTORY
    with s.base.prior.offline_only(),patch.object(s,'Session',side_effect=AssertionError('Readout cannot create writer')):
        s.require((d/'report.json').exists(),'Closed terminal report required; active run cannot certify')
        exit_record=s.read(root/'work/s93-launches'/RUN/'exit_observation.json')
        s.require(exit_record['mode']=='live' and exit_record['exit_code']==0 and exit_record['report_present']
            and not exit_record['automatic_restart'] and not exit_record['automatic_next_window'],'Normal closed launcher required')
        before=s.base.prior.tree_hash(root,d);f=s.checked_freeze(root);source=s.initial_seed(root)
        value,core=s._replay_one(root,d,source,[],f)
        result=analyze(root,value,core,source)
        s.require(before==s.base.prior.tree_hash(root,d),'Journal changed during readout')
        s.require(s.audit92.closed_binding(root)==f['plan']['sources'],'Historical source changed')
        result['verification']={'journal_tree_sha256':before,'exit_observation':exit_record,
            'stop':s.read(d/'stop.json'),'all_452_frozen_bindings_match':len(f['files'])==452,
            'historical_sources_unchanged':True,'network_credentials_transport_writer_blocked':True,
            'script_sha256':s.old.digest((root/'scripts/broad_readout_s93.py').read_bytes())}
        return result


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(Path(__file__).resolve().parents[1]),ensure_ascii=False,separators=(',',':')))

if __name__=='__main__':main()
