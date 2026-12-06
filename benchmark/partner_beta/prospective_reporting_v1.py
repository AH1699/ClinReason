"""Offline integration of existing missingness and anchored-criterion mechanics.

No transport, policy adoption or new grades. Canonical complete-input outputs
remain separate from explicitly configured prospective partial-data previews.
"""
from collections import Counter
from copy import deepcopy

from . import missing_reporting_v1 as missing
from . import finer_stage_contract_v3 as finer
from . import gated_controller_v3 as operator

p=operator.p
VERSION='prospective-beta-reporting-v1'


def quality_status(planned, units, protocol):
    """Topic completeness is not quality-dimension measurement coverage.

    No mapping is adopted for this full-panel operator protocol. Do not apply
    the separately versioned three-family diagnostic map to the other cases or
    invent a universal list of dimensions merely to fill a dashboard.
    """
    return {'status':'unmeasured_no_adopted_mapping','mapping_version':None,
            'mapping_scope':{'protocol':deepcopy(protocol),'families':len({p['family_id'] for p in planned}),
                             'planned_case_language_units':len(planned)},
            'mapping_adopted':False,'declared_dimensions':None,'dimension_values':None,
            'numeric_dimension_total':None,
            'coverage':{'topic_complete_units':sum(u['complete'] for u in units),
                        'planned_units':len(planned),'quality_mapped_criterion_instances':None,
                        'quality_unmapped_criterion_instances':None,'quality_mixed_criterion_instances':None},
            'reasons':['No adopted criterion-to-quality mapping for this operator protocol/population',
                       'Complete topic cells do not establish independent dimension coverage',
                       'The fixed three-family finer-pilot mapping is not a 34-family mapping'],
            'secondary_tags_add_numeric_credit':False,'finer_pilot_mapping_applied':False}


def unselected_policy():
    return {'version':'prospective-missing-reporting-v1',
            'minimum_each_language':{c:{l:None for l in missing.LANGUAGES} for c in missing.CATEGORIES},
            'arithmetic':None,'intervals':None,
            'category_weights':{c:'1/3' for c in missing.CATEGORIES},
            'language_weights':{l:'1/2' for l in missing.LANGUAGES}}


def operator_inputs(report,manifest,bundle):
    """Consume a closed shared-operator replay, not model-supplied scores.

    The artifact loader must verify the saved report/manifest hashes. This pure
    adapter also checks the schedule and every accepted stage dependency.
    """
    missing.require(report['final_closed_replay'] is True and report['fixture_only'] is True
                    and report['measured_model_scores'] is False,'Only closed offline operator fixtures admitted')
    missing.require(p.shared.schedule(bundle,manifest['config'])==(manifest['cells'],manifest['rows']),
                    'Frozen complete panel required')
    missing.require(manifest['judge_contract']==p.shared.refs.VERSION and manifest['coverage_proposal_effective'] is False,
                    'Canonical scorer/coverage contract changed')
    iid=p.sha({'measurement':manifest['measurement_sha256']})
    cards=[x for x in report['scorecards'] if x['intent']==iid]
    missing.require(len(cards)==1 and cards[0]['fixture_scorecard']['judge']==p.shared.refs.MODEL,'Separate exact judge required')
    card=cards[0]['fixture_scorecard']; cells={(x['family_id'],x['language']):x for x in card['case_cells']}
    missing.require(len(cells)==68 and len(card['case_cells'])==68,'No duplicate/missing score cells')
    settings={k:v for k,v in manifest['config']['adapter'].items() if k not in ('model','endpoint','credentials_env')}
    protocol={'version':manifest['judge_contract'],'candidate_model':manifest['config']['adapter']['model'],
              'judge':manifest['judge_model'],'judge_settings_sha256':p.sha({'contract':manifest['judge_contract']}),
              'candidate_settings_sha256':p.sha(settings),
              'scorer_sha256':p.sha({'version':p.shared.runner.scorer.VERSION,'arithmetic':p.shared.runner.scorer.ARITHMETIC})}
    bank={};outcomes={};accepted_ids=set()
    for r in report['budget']['requests']:
        missing.require(r['intent']==iid,'Mixed intent not supported in one report input')
        row=manifest['rows'][r['slot']]
        missing.require(row['id']==r['job_id'],'Request/schedule mismatch')
        bank.setdefault(row['id'],[]).append(r)
        if r['state']=='accepted':
            missing.require(row['id'] not in accepted_ids,'Duplicate accepted logical stage')
            missing.require(all(x in accepted_ids for x in row['dependencies']),'Accepted stage lacks dependencies')
            accepted_ids.add(row['id']);outcomes[row['id']]={'status':'accepted','result':r['value']}
    # Same complete-input S36/S99 path, never fabricate stages or regrade answers.
    expected=next(c for c in p.shared.runner.scorecards(manifest['cells'],outcomes,bundle,protocol['candidate_model'])
                  if c['judge']==protocol['judge'])
    missing.require(card==expected,'Stored canonical score differs from complete accepted stages')
    planned=[];records=[]
    for cid,cell in manifest['cells'].items():
        entry=bundle['catalog'][cell['family_id']]
        item={'family_id':cell['family_id'],'language':cell['language'],'category':entry['category'],
              'case_hash':p.sha({'family':entry['family'],'anchors':entry['anchors'],'language':cell['language']})}
        planned.append(item);states={}
        for stage in missing.STAGES:
            states[stage]={}
            for role,job in [('candidate',f'candidate__{cid}__{stage}'),
                             ('judge',f'judge_first__{cid}__{stage}__{protocol["judge"]}')]:
                rows=bank.get(job,[])
                if any(r['state']=='accepted' for r in rows):state='accepted'
                elif rows:
                    last=rows[-1]['state']
                    state='unknown' if last in ('unknown','dispatched','reserved') else 'not_dispatched' if last=='not_sent' else 'rejected'
                else:
                    jobrow=next(r for r in manifest['rows'] if r['id']==job)
                    state='dependency_blocked' if any(d not in accepted_ids for d in jobrow['dependencies']) else 'not_dispatched'
                states[stage][role]=state
        records.append({**item,'protocol':deepcopy(protocol),'stages':states,
                        'score':deepcopy(cells[item['family_id'],item['language']]['score'])})
    return planned,records,protocol,deepcopy(card)


def report_operator(report,manifest,bundle,config=None,*,fixture_preview=False):
    planned,records,protocol,card=operator_inputs(report,manifest,bundle)
    config=unselected_policy() if config is None else deepcopy(config)
    preview=missing.preview(planned,records,protocol,config,fixture_only=fixture_preview)
    return {'version':VERSION,'source':'closed_mock_operator_only','measured_model_scores':False,
            'canonical_complete_input':card,'prospective':preview,
            'policy_status':'unselected' if not preview['configured'] else 'fixture_preview_not_adopted' if fixture_preview else 'configured_not_adopted',
            'partial_policy_adopted':False,'ninety_percent_policy_selected':False,
            'category_weights':deepcopy(config['category_weights']),
            'quality_dimensions':quality_status(planned,preview['units'],protocol),
            'missing_reasons':dict(Counter(reason for unit in preview['units'] for reason in unit['reasons'])),
            'no_automatic_new_calls':True}


def compare_operators(left,left_manifest,right,right_manifest,bundle,config=None,*,fixture_preview=False):
    lp,lr,lproto,_=operator_inputs(left,left_manifest,bundle)
    rp,rr,rproto,_=operator_inputs(right,right_manifest,bundle)
    missing.require(lp==rp,'Different planned case versions/populations cannot be compared')
    return missing.compare(lp,lr,rr,lproto,rproto,unselected_policy() if config is None else config,
                           fixture_only=fixture_preview)


def finer_diagnostics(records,*,protocol=finer.VERSION,fixture_only=False):
    """Fixed 12 primaries + 4 predeclared repeats; no sample selection by score.

    Accepted older protocols are described only under their ORIGINAL validators.
    Nothing is promoted/reinterpreted as a v3 accepted grade.
    """
    v1=finer.v1;v2=finer.v2
    missing.require(protocol in (finer.VERSION,v2.VERSION,'finer-anchor-pilot-v1'),'Unsupported diagnostic protocol')
    old=v1.read(v1.ROOT/finer.TEMPLATE)
    missing.require(v1.digest(v1.ROOT/finer.TEMPLATE)==finer.TEMPLATE_SHA,'Fixed pilot template changed')
    packets=old['packets'];bank={x['packet_id']:x for x in packets}
    prepared={x['packet_id']:x for x in finer.build()['payloads']} if protocol==finer.VERSION else {}
    if protocol=='finer-anchor-pilot-v1':
        original=v1.read(v1.ROOT/'data/audit/finer_anchor_pilot_v1_manifest.json')
    else:original=old
    missing.require(type(records) is dict and all(type(k) is int and 0<=k<16 for k in records),'Exact fixed physical inventory required')
    accepted={};states={};reasons={}
    for pos in range(16):
        record=records.get(pos)
        if record is None:states[pos]='not_observed';continue
        missing.require(set(record)=={'state','value','payload_sha256'},'Exact diagnostic record envelope required')
        missing.require(record['state'] in ('accepted','rejected','unknown','not_dispatched'),'Unknown record state')
        if record['state']!='accepted':states[pos]=record['state'];continue
        value=record['value'];job=original['requests'][pos];packet=bank[job['packet_id']]
        if type(value) is not dict or value.get('protocol')!=protocol:
            states[pos]='unsupported_protocol';continue
        want=prepared[job['packet_id']]['payload_sha256'] if protocol==finer.VERSION else job['payload_sha256']
        if record['payload_sha256']!=want:
            states[pos]='rejected_binding';continue
        try:
            validate=finer.validate if protocol==finer.VERSION else v2.validate if protocol==v2.VERSION else v1.validate_output
            validate(value,packet['packet'],packet['supplements'])
        except (ValueError,KeyError,TypeError,IndexError,AttributeError):
            states[pos]='rejected_contract';continue
        states[pos]='accepted'
        # Structural compatibility projection AFTER exact original validation,
        # solely to reuse inventory/repeat mechanics. Not a new accepted version.
        projected=dict(deepcopy(value),protocol='finer-anchor-pilot-v1')
        # v2/v3 explicitly accept these exact absence markers. Use the v1
        # inventory's representation only after the original validator passed;
        # a real concern or rejected response is never normalized into a grade.
        for assessment in projected['assessments']:
            if assessment['boundary_concern'] in v2.NO_CONCERN:
                assessment['boundary_concern']=''
        accepted[pos]=projected
    primary={old['requests'][i]['packet_id']:value for i,value in accepted.items() if i<12}
    coverage=v1.inventory(packets,primary)
    repeats=v1.repeat_readout(old,accepted)
    levels=[row['level'] for i,value in accepted.items() if i<12 for row in value['assessments'] if row['state']=='graded']
    counts=Counter(states.values());total=len(levels)
    grouped={}
    for language in missing.LANGUAGES:
        for stage in missing.STAGES:
            rows=[r for r in coverage['criteria'] if r['language']==language and r['stage']==stage]
            grouped[language+'/'+stage]={'planned':len(rows),'anchorable':sum(r['anchorability']=='proposed_five_levels' for r in rows),
                'accepted_point':sum(r['state']=='graded' for r in rows),'accepted_interval':sum(r['state']=='unclear_evidence' for r in rows),
                'unmeasured_anchor':sum(r['anchorability']=='unresolved' for r in rows),'missing_judgment':sum(r['judgment_missing'] for r in rows)}
    mapping=v1.read(v1.ROOT/v1.CRITERIA)
    return {'version':VERSION,'diagnostic_protocol':protocol,'fixture_only':fixture_only,
            'historical_results_promoted':0,'planned_primary_packets':12,'planned_repeat_packets':4,
            'request_states':{str(k):v for k,v in states.items()},'request_state_counts':dict(counts),
            'criterion_coverage':coverage,'coverage_by_language_stage':grouped,
            'ordinal_distribution':{str(k):levels.count(k) for k in range(5)},
            'accepted_primary_ordinal_points':total,'conditional_top_anchor_fraction':None if not total else {'numerator':levels.count(4),'denominator':total},
            'distribution_is_not_a_model_score':True,'repeatability':repeats,
            'repeat_operational_states':[{'repeat_position':i,'first_position':old['requests'][i]['repeat_of_position'],
                'repeat_state':states[i],'first_state':states[old['requests'][i]['repeat_of_position']]} for i in range(12,16)],
            'evidence_status':'insufficient_for_calibration_claim',
            'limitations':['Fixed three-family exposed diagnostic sample, not general model separation',
                           'Rejected, unsupported and unresolved material never becomes a grade',
                           'No target-fitting, clinical validation, scorer adoption or aggregate ordinal score'],
            'mapping':{'version':mapping['version'],'artifact':v1.CRITERIA,'sha256':v1.digest(v1.ROOT/v1.CRITERIA),
                       'adopted':False,'secondary_tags_descriptive_only':True,'one_primary_allocation_per_criterion':True,
                       'numeric_dimension_totals':None,'unmapped_and_mixed_remain_unmeasured':True},
            'scoring_adopted':False,'new_paid_calls':0}
