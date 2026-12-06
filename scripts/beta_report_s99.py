"""Approved reporting arithmetic and bounded saved-evidence reuse; no grading."""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from scripts import beta_scope_s98 as scope

base, history = scope.base, scope.history
ROOT=scope.ROOT
read,digest,require,sha=scope.read,scope.digest,scope.require,scope.sha
AUTHORITY='data/audit/s99_reporting_authority_v1.json'
CONTRACT='data/audit/s99_adopted_reporting_contract_v1.json'
LEDGER='data/audit/s99_reporting_compatibility_v1.json'
REPORT='data/audit/s99_beta_results_v1.json'
DOCS={l:f'docs/S99_BETA_RESULTS_{l}.md' for l in ('EN','ZH')}
CATEGORIES=('triage','medication_safety','clinical_reasoning')
LANGUAGES=('en','zh-Hans')


def fraction(value):
    require(type(value) in (int,float,str,Decimal),'Non-numeric score')
    number=Decimal(str(value))
    require(number.is_finite() and 0<=number<=100,'Invalid stored score')
    return Fraction(number)


def exact(value):
    return {'numerator':str(value.numerator),'denominator':str(value.denominator)}


def display(value):
    scaled=value*100
    whole,rem=divmod(scaled.numerator,scaled.denominator)
    if rem*2>=scaled.denominator:whole+=1
    return f'{whole//100}.{whole%100:02d}'


def score_bounds(score):
    require(isinstance(score,dict),'Missing score cannot become a bound')
    require(score['score_version']=='s36-v1-variable-criteria-provisional','Wrong scorer')
    bounds=score['criterion_score_interval']
    require(isinstance(bounds,list) and len(bounds)==2,'Missing original bounds')
    low,high=map(fraction,bounds)
    require(low<=high,'Reversed bounds')
    point=None if score['point_score'] is None else fraction(score['point_score'])
    if point is not None:require(low==high==point,'Point/bound mismatch')
    return point,low,high


def aggregate(cells,families,category=None,language=None):
    """Exact fixed-weight arithmetic over ORIGINAL S36 results, not a scorer."""
    require(category is None or category in CATEGORIES,'Unknown category')
    require(language is None or language in LANGUAGES,'Unknown language')
    cats=(category,) if category else CATEGORIES
    langs=(language,) if language else LANGUAGES
    selected={fid:cat for fid,cat in families.items() if cat in cats}
    keys=set(product(selected,langs))
    require(set(cells)==keys,'Exact planned membership required, including missing cells')
    counts=Counter(selected.values());require(all(counts[c] for c in cats),'Empty category')
    missing=[{'family_id':fid,'language':lang,'reasons':deepcopy(cells[fid,lang]['reasons'])}
             for fid,lang in sorted(keys) if not cells[fid,lang]['eligible']]
    available={key:score_bounds(cell['score']) for key,cell in cells.items() if cell['eligible']}
    npoint=sum(v[0] is not None for v in available.values())
    result={'status':'unavailable','point':None,'point_display':None,'point_exact':None,'scoring_interval':None,
        'planned_cells':len(keys),'point_cells':npoint,'interval_only_cells':len(available)-npoint,
        'missing_cells':len(missing),'withholding_reasons':sorted({r for m in missing for r in m['reasons']}),
        'missing':missing,'weights':'equal category / fixed family within category / language',
        'missing_is_not_zero':True}
    if missing:
        require(all(m['reasons'] for m in missing),'Missing evidence needs a reason')
        result['status']='partial' if available else 'unavailable'
        return result
    weights={key:Fraction(1,len(cats)*counts[selected[key[0]]]*len(langs)) for key in keys}
    require(sum(weights.values())==1,'Weights do not conserve one')
    low=sum((weights[k]*available[k][1] for k in keys),Fraction())
    high=sum((weights[k]*available[k][2] for k in keys),Fraction())
    if npoint==len(keys):
        require(low==high,'Complete points have interval width')
        result.update(status='complete_point',point=float(display(low)),point_display=display(low),point_exact=exact(low))
    else:
        result.update(status='complete_interval',scoring_interval={'lower':float(display(low)),'upper':float(display(high)),
            'lower_display':display(low),'upper_display':display(high),'lower_exact':exact(low),'upper_exact':exact(high),
            'meaning':'original_scoring_ambiguity_not_sampling_confidence'},withholding_reasons=['original_interval_only_cell'])
    return result


def preserve(root):
    value=scope.preserve(root)
    receipt=read(root/'data/audit/s98_scope_verification_v1.json')
    paths={**receipt['artifact_sha256'],'data/audit/s98_scope_verification_v1.json':digest(root/'data/audit/s98_scope_verification_v1.json')}
    for p,h in paths.items():require(digest(root/p)==h,'S98 artifact changed: '+p)
    # Verify only already-audited journals, never discover another history.
    ledger=read(root/base.LEDGER)
    for p,h in ledger['verified_journal_trees'].items():require(base.tree_hash(root,root/p)==h,'Fixed-study journal changed')
    return {'S98_artifact_sha256':paths,'earlier':value,'fixed_study_journal_trees':ledger['verified_journal_trees']}


def contract(root):
    authority=read(root/AUTHORITY)
    require(authority['owner_message_id']=='Sentinel_06656e9a3abc8191a2a7926394bd2eb1'
            and authority['owner_reply_verbatim']=='yes go ahead' and authority['direct_reply'] is True,'Owner evidence changed')
    require(authority['adopt_reporting_contract'] is True and authority['one_offline_implementation'] is True,'No reporting authority')
    require(all(authority[k] is False for k in ('new_evaluation_admission','grading_or_rescoring','rankings','publication','automatic_successor'))
            and authority['paid_calls']==authority['provider_preflights']==0,'Authority expanded')
    for p,h in authority['approved_sources'].items():require(digest(root/p)==h,'Approved packet changed')
    spec=read(root/base.proposal.SPEC);proposal=read(root/scope.PROPOSAL);adopted=read(root/scope.DECISION)
    conditions={'scope_binding_sha256':adopted['scope_binding_sha256'],
        'request_constructor':'scripts/prospective_package_s85.py#context',
        'request_constructor_sha256':digest(root/'scripts/prospective_package_s85.py'),
        'runtime_request_reference_sha256':digest(root/'config/broad_test_s85_plan_v1.json'),
        'candidate_prompt_sha256':digest(root/'config/candidate_prompt_bilingual_v2.txt'),
        'output_limit':32768,'gemini_thinking':'medium','minimax_thinking':'adaptive','M3.1_Flash_reasoning_effort':'max',
        'tools':False,'grounding':False,'stage_visible_text_only':True,'canonical_arm':'A',
        'immutable_historical_snapshots':'unavailable_not_invented','not_a_dispatch_freeze':True}
    return {'version':'s99-adopted-offline-reporting-contract-v1','status':'adopted_reporting_only',
        'authority':authority,'scope_decision':scope.DECISION,'scope_decision_sha256':digest(root/scope.DECISION),
        'aggregation':{**deepcopy(spec['aggregation_proposal']),'status':'adopted_and_implemented_for_reporting_only'},
        'comparison_conditions':conditions,'comparison_conditions_sha256':sha(conditions),'reuse':deepcopy(proposal['reuse']),
        'source_proposal_sha256':digest(root/scope.PROPOSAL),
        'candidates':deepcopy(spec['scorecard_contract']['candidate_roster_reference_only']),
        'judges':deepcopy(spec['scorecard_contract']['judge_roster_reference_only']),
        'scorer_sha256':digest(root/'benchmark/scoring_s36.py'),
        'clinical_validation':False,'new_paid_allowance':0,'new_evaluation_admission':False,
        'no_endpoint_or_account_verification':True,'automatic_successor':False}


def target_bundle(root,adopted,rule):
    bundle={'catalog':{},'models':{m:{'provider':'minimax' if m.startswith('MiniMax') else 'gemini'}
                                  for m in set(rule['candidates']+rule['judges'])},
            'plan':{'runtime_policy':{'max_request_bytes':65536}}}
    for b in adopted['family_bindings']:
        for pathkey,hashkey in [('case_path','case_file_sha256'),('anchor_path','anchor_file_sha256'),('provenance_path','provenance_file_sha256')]:
            require(digest(root/b[pathkey])==b[hashkey],'Adopted version changed')
        bundle['catalog'][b['family_id']]={'family':deepcopy(scope.pointer(read(root/b['case_path']),b['case_pointer'])),
                                          'anchors':read(root/b['anchor_path'])}
    return bundle


def source_event_sets(ledger,addendum):
    result={name:set() for name in ('S94','S83','S63')}
    for c in ledger['cells']:
        for e in c['evidence']:
            if e['source']=='S94':
                for field in ('candidate_history','first_judge_requests'):
                    result['S94'].update(r['directory'] for r in e[field].values())
    for name in ('S83','S63'):result[name].update(t['event'] for t in addendum['histories'][name]['request_traces'])
    return result


def compare_requests(root,paths,bundle):
    events,answers={},{}
    for p in sorted(paths):
        reservation=read(root/p/'reservation.json');row=reservation['row'];payload=read(root/p/'payload.json')
        accepted=root/p/'transport/0001.accepted.json'
        parsed=read(accepted)['result'] if accepted.exists() else None
        events[p]=(reservation,payload,parsed)
        if row['kind']=='candidate' and parsed is not None:
            key=(row['cell_id'],row['stage'])
            require(key not in answers,'Duplicate accepted candidate within source')
            answers[key]=parsed['text']
    comparisons={}
    for p,(reservation,payload,parsed) in events.items():
        row=deepcopy(reservation['row']);cid=row['cell_id']
        fid,lang,candidate=cid.split('__')
        row['model']=candidate if row['kind']=='candidate' else payload['model']
        actual_answers={s:answers[cid,s] for s in base.STAGES if (cid,s) in answers}
        expected=base.historical.context(root,bundle,{cid:{'family_id':fid,'language':lang}},row,actual_answers)
        comparisons[p]={'event':p,'job_id':row['id'],'kind':row['kind'],'stage':row['stage'],'cell_id':cid,
            'reserved_at':reservation.get('reserved_at'),
            'actual_payload_file_sha256':digest(root/p/'payload.json'),'actual_payload_sha256':sha(payload),
            'target_payload_sha256':sha(expected['payload']),'payload_matches':payload==expected['payload'],
            'settings_match':base.settings_profile(payload)==base.settings_profile(expected['payload']),
            'actual_settings':base.settings_profile(payload),'target_settings':base.settings_profile(expected['payload']),
            'differing_payload_fields':sorted(k for k in set(payload)|set(expected['payload']) if payload.get(k)!=expected['payload'].get(k)),
            'accepted_result_sha256':sha(parsed) if parsed is not None else None,
            'no_redecode_or_grade':True}
    return comparisons


def classify_evidence(e,cell,panel,comparisons,older_rows,original_scores):
    name=e['source'];cid='__'.join((cell['family_id'],cell['language'],cell['candidate_model']))
    if name=='S94':
        paths=[e[field][s]['directory'] for field in ('candidate_history','first_judge_requests') for s in base.STAGES]
        available=e['historical_score_available']
        candidate_complete=e['checks']['answer_history']['state']=='compatible'
        stage_evidence={k:deepcopy(e[k]) for k in ('historical_stage_status','historical_missing_reasons','candidate_history','first_judge_requests')}
    else:
        old=older_rows[name][cid]
        paths=[p for field in ('candidate_stages','first_judge_stages') for stage in old[field].values() for p in stage['attempted_events']]
        available=old['historical_score_available']
        candidate_complete=all(v['accepted'] for v in old['candidate_stages'].values())
        stage_evidence={k:deepcopy(old[k]) for k in ('candidate_stages','first_judge_stages','unavailable_accepted_stages','no_call_jobs')}
    traces=[comparisons[name][p] for p in paths]
    checks={k:e['checks'][k]['state']=='compatible' for k in ('case','anchor','scorer','source','judge')}
    checks.update(answer_history=candidate_complete,first_result=available,
        request_contract=all(t['payload_matches'] for t in traces) and bool(traces),
        settings=all(t['settings_match'] for t in traces) and bool(traces),
        allowed_series=name=='S94' or name=='S83' and cell['family_id'] not in panel)
    reasons=[]
    if not checks['allowed_series']:reasons.append('S63_separate_contract' if name=='S63' else 'S94_panel_priority_no_older_replacement')
    if not available:reasons.append('missing_original_first_score')
    if not candidate_complete:reasons.append('incomplete_saved_candidate_history')
    for key,label in [('case','case_version_mismatch'),('anchor','anchor_version_mismatch'),('scorer','scorer_version_mismatch'),
                      ('source','unproven_execution_provenance'),('judge','judge_identity_mismatch'),
                      ('request_contract','request_contract_mismatch'),('settings','settings_mismatch')]:
        if not checks[key]:reasons.append(label)
    score=original_scores[name][cid,cell['judge']] if name=='S94' else original_scores[name][cid]
    require((score is not None)==available,'Saved score availability differs')
    if name!='S94':require(sha(score)==older_rows[name][cid]['saved_first_score_sha256'],'Old score changed')
    return {'source':name,'source_path':e['source_path'],'source_pointer':e['source_pointer'],
        'saved_first_score_sha256':sha(score),'historical_score_available':available,'checks':checks,
        'eligible':not reasons,'reasons':reasons,'request_events':paths,
        'historical_stage_evidence':stage_evidence,
        'first_result_flags':deepcopy(score) if score is not None else None,
        'no_clinical_certification':True}


def selected_source(family_id,panel,evidence):
    wanted='S94' if family_id in panel else 'S83'
    found=[e for e in evidence if e['source']==wanted]
    require(len(found)<=1,'Duplicate first logical observation')
    return found[0] if found else None


def primary_reason(cell):
    if cell['eligible']:return 'eligible'
    reasons=cell['reasons']
    if 'no_allowed_first_evidence_in_named_histories' in reasons:return 'no_allowed_first_evidence'
    if 'missing_original_first_score' in reasons:return 'missing_original_first_score'
    if any(x.endswith('_mismatch') for x in reasons):return 'case_anchor_or_request_version_mismatch'
    if 'unproven_execution_provenance' in reasons:return 'unproven_execution_provenance'
    return 'other_explicit_incompatibility'


def generate(root=ROOT):
    root=Path(root)
    with history.evidence_only():
        before=preserve(root);rule=contract(root);adopted=read(root/scope.DECISION)
        source_ledger=read(root/base.LEDGER);addendum=read(root/history.OUTPUT);historical=read(root/base.LIST)
        bundle=target_bundle(root,adopted,rule)
        comparisons={name:compare_requests(root,paths,bundle) for name,paths in source_event_sets(source_ledger,addendum).items()}
        older_rows={name:{r['cell_id']:r for r in addendum['histories'][name]['records']} for name in ('S83','S63')}
        original_scores={'S94':{(r['canonical']['cell_id'],r['canonical']['judge']):r['canonical']['score'] for r in historical['canonical_cells']},
            'S83':{r['cell_id']:r['first']['score'] for r in read(root/base.OLD_REPORT)['conversations']},
            'S63':{r['cell_id']:r['first']['score'] for r in read(root/base.STANDALONE_RUN/'report.json')['conversations']}}
        panel={r['canonical']['family_id'] for r in historical['canonical_cells']}
        require(len(panel)==16,'Historical panel changed')
        cells=[]
        for old in source_ledger['cells']:
            evidence=[classify_evidence(e,old,panel,comparisons,older_rows,original_scores) for e in old['evidence']]
            chosen=selected_source(old['family_id'],panel,evidence)
            reasons=chosen['reasons'] if chosen else ['no_allowed_first_evidence_in_named_histories']
            eligible=chosen is not None and chosen['eligible']
            cells.append({k:deepcopy(old[k]) for k in ('family_id','language','candidate_model','judge','category','exposure')} |
                {'selected_source':chosen['source'] if chosen else None,'eligible':eligible,'reasons':deepcopy(reasons),
                 'score':deepcopy(chosen['first_result_flags']) if eligible else None,'evidence':evidence,
                 'selected_source_pointer':chosen['source_path']+'#'+chosen['source_pointer'] if chosen else None,
                 'no_replacement_or_clinical_certification':True})
        families={b['family_id']:b['category'] for b in adopted['family_bindings']}
        require(len(cells)==680 and len({(c['family_id'],c['language'],c['candidate_model'],c['judge']) for c in cells})==680,'Grid changed')
        scorecards=[]
        for model,judge in product(rule['candidates'],rule['judges']):
            rows=[c for c in cells if c['candidate_model']==model and c['judge']==judge]
            bank={(c['family_id'],c['language']):c for c in rows}
            card={'candidate_model':model,'judge_model':judge,'candidate_snapshot':None,'judge_snapshot':None,
                'same_model':model==judge,'same_provider':model.startswith('MiniMax')==judge.startswith('MiniMax'),
                'contract_version':rule['version'],'subset_version':adopted['version'],'subset_sha256':digest(root/scope.DECISION),
                'scorer_sha256':rule['scorer_sha256'],'comparison_conditions_sha256':rule['comparison_conditions_sha256'],
                'headline':aggregate(bank,families),'categories':[],
                'eligible_source_counts':dict(Counter(c['selected_source'] for c in rows if c['eligible'])),
                'rank':None,'model_pass':None,'dimensions':None,'clinical_validation':False,
                'label':'Provisional engineering beta; clinically unvalidated; no global clinical ranking',
                'planned_family_ids':list(families),'source_cells':[i for i,c in enumerate(cells) if c['candidate_model']==model and c['judge']==judge],
                'safety':{'hard_fail_count':sum(c['score']['hard_fail'] for c in rows if c['eligible']),
                    'evaluated_cells':sum(c['eligible'] for c in rows),'planned_cells':68,'absence_is_not_proof_of_safety':True},
                'sampling_confidence_interval':None,'untouched_confirmation':False,'pretraining_contamination_excluded':False}
            used=[e for c in rows if c['eligible'] for e in c['evidence'] if e['source']==c['selected_source']]
            times=[comparisons[e['source']][p]['reserved_at'] for e in used for p in e['request_events'] if comparisons[e['source']][p]['reserved_at']]
            card['run_ids']=sorted({Path(p).parts[2] for e in used for p in e['request_events']})
            card['observed_request_period']={'first':min(times) if times else None,'last':max(times) if times else None}
            for cat in CATEGORIES:
                subset={k:v for k,v in bank.items() if v['category']==cat}
                card['categories'].append({'category':cat,'planned_families':sum(v==cat for v in families.values()),
                    'en':aggregate({k:v for k,v in subset.items() if k[1]=='en'},families,cat,'en'),
                    'zh-Hans':aggregate({k:v for k,v in subset.items() if k[1]=='zh-Hans'},families,cat,'zh-Hans'),
                    'bilingual':aggregate(subset,families,cat)})
            scorecards.append(card)
        reason_counts=dict(Counter(reason for c in cells if not c['eligible'] for reason in c['reasons']))
        ledger={'version':'s99-approved-reporting-compatibility-v1','contract_sha256':sha(rule),
            'cells':cells,'eligible_cells':sum(c['eligible'] for c in cells),'ineligible_cells':sum(not c['eligible'] for c in cells),
            'eligible_by_source':dict(Counter(c['selected_source'] for c in cells if c['eligible'])),
            'overlapping_exclusion_reason_counts':reason_counts,
            'exclusive_disposition_counts':dict(Counter(primary_reason(c) for c in cells)),
            'selected_source_counts':dict(Counter(c['selected_source'] or 'no_allowed_record' for c in cells)),
            'request_comparisons':comparisons,'comparison_counts':{name:{'available_requests':len(items),
                'exact_target_matches':sum(x['payload_matches'] for x in items.values()),
                'settings_matches':sum(x['settings_match'] for x in items.values())} for name,items in comparisons.items()},
            'source_sha256':{p:digest(root/p) for p in (base.LEDGER,base.LIST,history.OUTPUT,base.OLD_REPORT,base.STANDALONE_RUN+'/report.json')},
            'bounded_classification_only':True,'other_histories':'not_searched_not_asserted_absent','paid_calls':0}
        result={'version':'s99-internal-beta-report-v1','status':'implemented_reporting_contract_partial_evidence',
            'adopted_scope':scope.DECISION,'adopted_scope_sha256':digest(root/scope.DECISION),
            'contract':CONTRACT,'contract_sha256':sha(rule),'compatibility_ledger':LEDGER,
            'scorecards':scorecards,'historical_S97_results_unchanged':deepcopy(historical),
            'historical_results_note':'Original16-family descriptions, not relabelled34-family beta; their v1 unadopted-status wording is historical. Current authority/status is S99.',
            'spending_unchanged':deepcopy(historical['spending']),'preservation':before,
            'counts':{'planned_score_cells':680,'eligible':ledger['eligible_cells'],'unavailable':ledger['ineligible_cells'],
                'full_headlines_available':sum(c['headline']['status'].startswith('complete') for c in scorecards),
                'model_judge_rows':len(scorecards)},
            'remaining_limitations':['Missing qualified evidence, not unapproved scope/rules or an unimplemented aggregator',
                'Historical source binding cannot be created retrospectively','Case/anchor/settings series cannot be silently pooled',
                'Clinical/language/source-rights review and global representativeness remain unresolved',
                'Named historical models lack immutable snapshots; endpoints were not verified'],
            'no_new_grading_or_evaluation':True,'rankings':None,'paid_calls':0,'automatic_successor':False}
        require(before==preserve(root),'Historical records changed during report')
        return rule,ledger,result


def render(result,lang):
    zh=lang=='ZH'
    lines=['# S99 内部beta结果：规则已实现，证据覆盖仍不完整' if zh else '# S99 internal beta results — implemented contract, incomplete evidence','',
        '采用34族／68个中英文版本；沿用原S36分数，未重新评分。模型与评审分列，顺序不是排名。' if zh else
        'Adopted 34-family/68-variant scope; original S36 scores reused without regrading. Model/judge rows are separate; order is not ranking.','',
        '| 模型 | 评审 | 符合复用规则／68 | 34族总分 |' if zh else '| Model | Judge | Eligible /68 | 34-family overall |',
        '|---|---|---:|---|']
    for c in result['scorecards']:
        metric=c['headline'];value=metric['point_display'] or ('原始区间' if zh else 'Original interval') if metric['status'].startswith('complete') else ('不可用' if zh else 'Unavailable')
        lines.append(f"| {c['candidate_model']} | {c['judge_model']} | {metric['point_cells']+metric['interval_only_cells']}/68 | {value} |")
    lines+=['',
        '总分空缺是兼容证据不足，不是范围／算法未批准。缺失不算零、不缩分母，也不要求自动花钱补满。' if zh else
        'Overall gaps reflect incomplete compatible evidence, not unapproved scope/rules or missing implementation. No zero imputation, denominator shrinkage or automatic spend-to-complete.','',
        '## 原历史类别成绩（完整保留）' if zh else '## Historical category results (preserved unchanged)','']
    old=base.render(result['historical_S97_results_unchanged'],lang)
    start=old.index('| 模型 |' if zh else '| Candidate |')
    table=old[start:old.index('\n\n',start)]
    lines += [table,'',
        '上表仍是历史16族：分诊5、用药安全5、推理6。括号是原可用／计划题族，不是34族分母。60个语言类别块、30个配对块、320个原位置及安全标记均在JSON中原样保存；不能把1/5覆盖的95分当作完整类别成绩。' if zh else
        'This table remains historical 16-family evidence: triage 5, medication safety 5, reasoning 6. Parentheses retain original usable/planned families, not 34-family denominators. All 60 language slices, 30 paired slices, 320 original cells and safety flags are preserved in JSON. A 95 from 1/5 families is not a full-category score.','',
        '临床／双语审核后置；来源限制、同厂商／同模型评审和确认题曝光仍需注意。无临床验证、全球排名或发布许可。' if zh else
        'Clinical/bilingual review remains later. Source limits, same-provider/model judging and exposed confirmation remain limitations. No clinical validation, global ranking or publication authority.','',
        '[JSON结果](../data/audit/s99_beta_results_v1.json) · [逐位置台账](../data/audit/s99_reporting_compatibility_v1.json) · [交付说明](S99_REPORTING_HANDOFF_ZH.md)' if zh else
        '[JSON results](../data/audit/s99_beta_results_v1.json) · [Cell ledger](../data/audit/s99_reporting_compatibility_v1.json) · [Handoff](S99_REPORTING_HANDOFF_EN.md)']
    return '\n'.join(lines)+'\n'


def outputs(root=ROOT):
    rule,ledger,result=generate(root)
    return {CONTRACT:base.proposal.encoded(rule),LEDGER:base.proposal.encoded(ledger),REPORT:base.proposal.encoded(result),
            **{p:render(result,l) for l,p in DOCS.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    g.add_argument('--save',action='store_true');g.add_argument('--check',action='store_true')
    args=p.parse_args();data=outputs()
    if args.save:
        require(all(not (ROOT/p).exists() for p in data),'Refusing to overwrite S99 exports')
        for p,text in data.items():
            with (ROOT/p).open('x',encoding='utf-8') as stream:stream.write(text)
    if args.check:require(all((ROOT/p).read_text()==text for p,text in data.items()),'S99 exports differ')
    ledger=json.loads(data[LEDGER]);result=json.loads(data[REPORT])
    print(json.dumps({'counts':result['counts'],'eligible_by_source':ledger['eligible_by_source'],
        'overlapping_reasons':ledger['overlapping_exclusion_reason_counts'],'request_checks':ledger['comparison_counts'],
        'rows':[{k:c[k] for k in ('candidate_model','judge_model','eligible_source_counts')} | {'eligible':c['headline']['point_cells']} for c in result['scorecards']],
        'exports_match':args.check,'paid_calls':0},indent=2))


if __name__=='__main__':main()
