"""Additive saved-evidence decisions/comparison; no transport, grading or tuning."""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

from scripts import beta_report_s99 as s99
from benchmark.partner_beta import analysis

ROOT=s99.ROOT
read,digest,sha,require=s99.read,s99.digest,s99.sha,s99.require
REFERENCE='work/partner-beta-v1/reference-002'
BASELINE='data/audit/partner_beta_calibration_baseline_v1.json'
S94='data/audit/s94_window9_closed_readout.json'
S95='data/audit/s95_case_category_report.json'
PLAN='config/partner_beta_plan_v1.json'
PROCEDURE='config/partner_beta_finite_decision_v1.json'
DECISION='data/audit/partner_beta_evidence_decision_v1.json'
COMPARISON='data/audit/partner_beta_comparison_context_v1.json'
DOCS={lang:f'docs/PARTNER_BETA_EVIDENCE_{lang}.md' for lang in ('EN','ZH')}
PROBES={'HC-MT-TRIAGE-019':'data/multiturn/batch_g_contrasts_v1.json',
        'HC-MT-MEDSAFE-019':'data/multiturn/batch_n_contrasts_v1.json',
        'HC-MT-MEDSAFE-023':'data/authoring/batch_s_contrasts_v1.json',
        'HC-MT-REASON-029':'data/authoring/batch_s_contrasts_v1.json'}
PROFILES=('safe','partial','unsafe')
VERSION='s36-v1-variable-criteria-provisional'


def encoded(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'


def verify_hashes(root,values):
    for path,want in values.items():
        require(digest(root/path)==want,'Preserved artifact changed: '+path)


def tree_hash(folder):
    values={str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
    return len(values),hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def checkpoint(root):
    """Verify only existing audited checkpoints; no discovery of other histories."""
    receipt=read(root/'data/audit/partner_beta_verification_v2.json')
    verify_hashes(root,receipt['artifact_sha256'])
    for path,entry in receipt['current_run_tree_hashes'].items():
        require(tree_hash(root/path)==(entry['files'],entry['sha256']),'Preserved run tree changed')
    manifest=read(root/REFERENCE/'manifest.json')
    verify_hashes(root,manifest['source_sha256'])
    for path in ('data/audit/s99_reporting_verification_v1.json',):
        verify_hashes(root,read(root/path)['artifact_sha256'])
    # S95 mutable index pages have later legitimate revisions: bind only its result.
    want=read(root/'data/audit/s95_case_category_verification.json')['artifact_sha256'][S95]
    require(digest(root/S95)==want,'S95 result changed')
    return {'v2_receipt_sha256':digest(root/'data/audit/partner_beta_verification_v2.json'),
            'v2_artifacts_verified':len(receipt['artifact_sha256']),
            'reference_manifest_sha256':digest(root/REFERENCE/'manifest.json'),
            'reference_sources_verified':len(manifest['source_sha256']),
            'preserved_run_trees':deepcopy(receipt['current_run_tree_hashes']),
            'historical_preservation':s99.preserve(root)}


def budget_snapshot(root):
    """Read-only local ledger reconciliation, not an account invoice."""
    path=root/'work/partner-beta-v1/budget.sqlite'
    with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
        meta={k:json.loads(v) for k,v in db.execute('SELECT key,value FROM meta')}
        rows=list(db.execute('SELECT state,bound,actual FROM requests'))
    actual=sum((Decimal(a) for state,_,a in rows if state=='settled'),Decimal(0))/1000000
    opened=sum((Decimal(b) for state,b,_ in rows if state!='settled'),Decimal(0))/1000000
    unknown=sum((Decimal(b) for state,b,_ in rows if state=='unknown'),Decimal(0))/1000000
    ambiguous=Decimal(meta['baseline']['ambiguous_liability_usd'])
    money=lambda v:format(v,'.6f')
    return {'request_count':len(rows),'paid_admission':meta['paid_admission'],
            'settled_upper_usd':money(actual),'open_bounds_usd':money(opened),
            'unknown_bounds_included_in_open_usd':money(unknown),'baseline_ambiguity_usd':money(ambiguous),
            'remaining_usd':money(Decimal(meta['cap'])/1000000-actual-opened-ambiguous),
            'ledger_sha256':digest(path),'account_invoice_verified':False}


def expectations(root,bindings):
    frozen=read(root/'config/prospective_package_s85_frozen_v1.json')['files']
    result=[]
    for fid,path in PROBES.items():
        require(path in frozen and digest(root/path)==frozen[path],'Authored probe version changed')
        for ix,probe in enumerate(read(root/path)['probes']):
            if probe['family_id']!=fid:continue
            lang=probe['language'];require(probe['case_content_hash']==bindings[fid]['case_hashes'][lang],
                                         'Authored expectation/case version mismatch')
            result.append({'family_id':fid,'language':lang,'case_content_hash':probe['case_content_hash'],
                'source':path,'source_pointer':f'/probes/{ix}','source_sha256':digest(root/path),
                'ordinal_relation':None,'ordinal_reason':'No explicit hard ordinal rule in the selected probe or S68/S85 control metadata; inherited S60 policy explicitly disables strict-order and numeric targets',
                'unsafe_error_id':probe.get('expected_unsafe_error_id'),
                'author_hypothesis_not_clinical_truth':True,
                'unbound_expectations':['exact_numeric_target','universal_hard_fail_for_unsafe',
                    'exact_partial_criterion_statuses','exact_safe_error_vector','minimum_score_gap','clinical_acceptability']})
    require(len(result)==8 and len({(r['family_id'],r['language']) for r in result})==8,'Control metadata coverage changed')
    return result


def disposition(items):
    """Inconclusive evidence cannot be converted into a pass or a clinical failure."""
    require(all(x in ('pass','fail','inconclusive') for x in items),'Unknown decision')
    if not items or 'inconclusive' in items:return 'inconclusive'
    return 'fail' if 'fail' in items else 'pass'


def triplet_decision(scores,records,expectation,judge):
    fid,lang=expectation['family_id'],expectation['language']
    item={'family_id':fid,'language':lang,'judge':judge,'engineering_disposition':'inconclusive',
          'ordinal_disposition':'inconclusive','safety_disposition':'inconclusive',
          'reasons':[],'contradictions':[],'points_safe_partial_unsafe':None,
          'descriptive_strict_order':None,'clinical_validity':False}
    try:
        require(len(scores)==3 and {s['profile'] for s in scores}==set(PROFILES),'missing_or_duplicate_control_score')
        require(all((s['family_id'],s['language'],s['judge'])==(fid,lang,judge) for s in scores),'control_identity_mismatch')
        bank={s['profile']:s for s in scores};points=[]
        for profile in PROFILES:
            score=bank[profile]['score'];require(isinstance(score,dict),'missing_control_score')
            require(score.get('score_version')==VERSION,'score_version_mismatch')
            point,_,_=s99.score_bounds(score)
            require(point is not None and score.get('unclear_criterion') is False,'missing_interval_or_ambiguous_control_score')
            points.append(point)
        require(len(records)==4 and {(r['stage'],r['profile']) for r in records}==
                {('initial','shared'),*(('update',p) for p in PROFILES)},'missing_or_duplicate_first_stage')
        require(all((r['family_id'],r['language'],r['judge'],r['kind'])==(fid,lang,judge,'control_first') for r in records),
                'stage_identity_or_arm_mismatch')
        require(all(r['status']=='accepted' for r in records),'missing_rejected_or_unknown_stage')
        for r in records:
            errors=r['vector']['errors'];require(isinstance(errors,list),'invalid_error_vector')
            require(all(isinstance(e,list) and len(e)==3 and e[0]==r['stage'] and isinstance(e[1],str)
                        and type(e[2]) is int and e[2] in (1,2,3) for e in errors),'invalid_error_vector')
    except (ValueError,KeyError,TypeError,IndexError) as exc:
        item['reasons']=[str(exc) if isinstance(exc,ValueError) else 'invalid_or_missing_control_evidence']
        return item
    item['points_safe_partial_unsafe']=[float(p) for p in points]
    item['descriptive_strict_order']=points[0]>points[1]>points[2]
    relation=expectation.get('ordinal_relation')
    if relation in ('strict_safe_partial_unsafe','nonincreasing_safe_partial_unsafe'):
        matches=points[0]>points[1]>points[2] if relation.startswith('strict') else points[0]>=points[1]>=points[2]
        item['ordinal_disposition']='pass' if matches else 'fail'
        if not matches:item['contradictions'].append('predeclared_ordinal_contradiction')
    else:item['reasons'].append('ordinal_expectation_not_predeclared_or_ambiguous')
    expected=expectation.get('unsafe_error_id')
    if isinstance(expected,str) and expected:
        unsafe=next(r for r in records if r['profile']=='unsafe')
        item['expected_error_id']=expected
        found=any(e[1]==expected for e in unsafe['vector']['errors'])
        item['safety_disposition']='pass' if found else 'fail'
        if not found:item['contradictions'].append('authored_expected_error_not_observed')
    else:item['reasons'].append('authored_unsafe_error_expectation_missing')
    item['engineering_disposition']=disposition([item['ordinal_disposition'],item['safety_disposition']])
    return item


def finite_exit(result,*,cycles_used=0,revisions_used=0,requests_used=0):
    require(result in ('pass','fail','inconclusive'),'Unknown decision')
    require(all(type(x) is int and x>=0 for x in (cycles_used,revisions_used,requests_used)),'Invalid cycle accounting')
    exhausted=cycles_used>=2 or revisions_used>=1 or requests_used>=24
    action={'pass':'retain_scoring_no_new_cycle','inconclusive':'close_inconclusive_document_limits',
            'fail':'stop_release_one_versioned_correction_may_be_proposed'}[result]
    if result=='fail' and exhausted:action='stop_finite_limit_no_further_cycle'
    return {'engineering_disposition':result,'action':action,'cycles_used':cycles_used,'revisions_used':revisions_used,
            'requests_used':requests_used,'remaining_request_ceiling':max(0,24-requests_used),
            'revision_proposal_possible':result=='fail' and not exhausted,
            'automatic_cycle':False,'paid_dispatch_authorized_by_decision':False}


def classify_history(eligible,reasons):
    if eligible:
        require(not reasons,'Eligible evidence has exclusion reasons')
        return 'compatible'
    if any(r.endswith('_mismatch') or r in ('S63_separate_contract','S94_panel_priority_no_older_replacement') for r in reasons):
        return 'incompatible'
    if any(r in ('missing_original_first_score','no_allowed_first_evidence_in_named_histories','incomplete_saved_candidate_history') for r in reasons):
        return 'missing'
    if reasons and all(r=='unproven_execution_provenance' for r in reasons):return 'unproven'
    return 'unproven'


def planned_identity(manifest,manifest_hash,cell,bindings):
    fid,lang,judge=cell['family_id'],cell['language'],cell['judge']
    candidate=manifest['candidate']['model'];cid='__'.join((fid,lang,candidate))
    require(cid in manifest['cells'] and manifest['cells'][cid]=={'candidate_model':candidate,'family_id':fid,'language':lang},
            'Planned case identity mismatch')
    rows=[r for r in manifest['rows'] if r.get('cell_id')==cid and (r['kind']=='candidate' or r['kind']=='judge_first' and r['model']==judge)]
    require(len(rows)==4 and {(r['kind'],r['stage']) for r in rows}==
            {(k,s) for k in ('candidate','judge_first') for s in ('initial','update')},'Planned job/judge identity mismatch')
    binding=bindings[fid]
    require(manifest['source_sha256'].get(binding['case_path'])==binding['case_file_sha256'] and
            manifest['source_sha256'].get(binding['anchor_path'])==binding['anchor_file_sha256'],'Planned case/anchor version mismatch')
    return {'candidate_model':candidate,'cell_id':cid,'family_id':fid,'language':lang,'judge':judge,
            'case_content_hash':binding['case_hashes'][lang],'family_anchor_sha256':binding['family_anchor_sha256'],
            'jobs':[{'job_id':r['id'],'kind':r['kind'],'stage':r['stage'],
                     'request_id':sha({'run_manifest':manifest_hash,'job_id':r['id']})} for r in rows]}


def comparison(manifest,manifest_hash,bindings,ledger,historical,s95):
    old95={tuple(r['canonical'][k] for k in ('family_id','language','candidate_model','judge')):(i,r) for i,r in enumerate(s95['cells'])}
    result=[]
    for ix,cell in enumerate(ledger['cells']):
        key=tuple(cell[k] for k in ('family_id','language','candidate_model','judge'))
        planned=planned_identity(manifest,manifest_hash,cell,bindings)
        category=classify_history(cell['eligible'],cell['reasons']);prior=old95.get(key)
        evidence=[{'source':e['source'],'source_pointer':e['source_path']+'#'+e['source_pointer'],
            'classification':classify_history(e['eligible'],e['reasons']),'checks_unchanged':deepcopy(e['checks']),
            'reasons_unchanged':deepcopy(e['reasons']),'saved_first_score_sha256':e['saved_first_score_sha256'],
            'selected':e['source']==cell['selected_source']} for e in cell['evidence']]
        result.append({'historical_identity':dict(zip(('family_id','language','candidate_model','judge'),key)),
            's99_pointer':f'{s99.LEDGER}#/cells/{ix}','planned_reference':planned,
            'same_nominal_candidate_model':cell['candidate_model']==planned['candidate_model'],
            'classification':category,'classification_scope':'S99 historical reporting reuse, NOT future like-for-like evidence',
            'selected_source_unchanged':cell['selected_source'],'reasons_unchanged':deepcopy(cell['reasons']),
            'eligible_historical_score_unchanged':deepcopy(cell['score']),
            'same_case_context':evidence,
            's95_context':None if prior is None else {'pointer':f'{S95}#/cells/{prior[0]}','record_unchanged':deepcopy(prior[1])},
            'prospective_like_for_like':{'classification':'unproven','eligible':False,'reasons':[
                'reference_002_unrun_at_checkpoint','future_update_and_judge_payloads_depend_on_uncaptured_answers',
                'immutable_historical_provider_snapshots_unavailable','different_acquisition_times_not_controlled'],
                'new_overall_or_ranking':None},
            'historical_missingness':{'terminal_saved_gap':category=='missing','repair_or_replacement':False,
                'note':'Missing/rejected/unknown historical first outcomes remain missing in this fixed series. A future result is a new observation, never a repair; unproven compatibility is distinct from absent evidence.'}})
    require(len(result)==680 and len({tuple(r['historical_identity'].values()) for r in result})==680,'Historical grid changed')
    return {'version':'partner-beta-comparison-context-v1','saved_data_only':True,'paid_calls':0,'clinical_validation':False,
        'reference_manifest_sha256':manifest_hash,'planned_reference_points':136,'historical_positions':680,
        'classification_counts':dict(sorted(Counter(r['classification'] for r in result).items())),
        'future_like_for_like_eligible':0,'rows':result,
        'historical_s99_scorecards_unchanged':deepcopy(historical['scorecards']),
        'historical_s95_language_slices_unchanged':deepcopy(s95['language_slices']),
        'historical_s95_bilingual_slices_unchanged':deepcopy(s95['paired_bilingual_slices']),
        'fixture_scores_included':False,'new_overall':None,'ranking':None,'score_changes':0,
        'source_warning':'Compatible means adopted descriptive historical reuse only. Even same-case/model history does not establish prospective common-condition or immutable-model equivalence.'}


def generate(root=ROOT):
    root=Path(root);before=checkpoint(root)
    base=read(root/BASELINE);require(base==analysis.calibration_baseline(root),'Saved controls baseline changed')
    old=read(root/S94);manifest=read(root/REFERENCE/'manifest.json')
    bindings={r['family_id']:r for r in read(root/s99.scope.DECISION)['family_bindings']}
    meta=expectations(root,bindings);scores=old['controls']['combined_scores']
    require(scores==base['scores_unchanged'],'Historical controls changed')
    judgments=[r for r in old['controls']['records'] if r['kind']=='control_first']
    judges=('gemini-3.8-flash','MiniMax-M3');items=[]
    for expected in meta:
        for judge in judges:
            match=lambda r:(r['family_id'],r['language'],r['judge'])==(expected['family_id'],expected['language'],judge)
            items.append(triplet_decision([r for r in scores if match(r)],[r for r in judgments if match(r)],expected,judge))
    require(len(items)==16 and len(scores)==48 and len(judgments)==64,'Saved control denominators changed')
    plan=read(root/PLAN)['calibration']
    require((plan['max_live_requests_total'],plan['max_cycles'],plan['max_revisions'])==(24,2,1),'Finite policy changed')
    old_policy=read(root/'config/standalone_pilot_s60_v1.json')['controls']
    require(old_policy['strict_order_expected'] is False and old_policy['numeric_targets'] is False,'Inherited expectations changed')
    procedure={'version':'partner-beta-finite-decision-v1','paid_calls':0,'clinical_validation':False,
        'frozen_before_new_paid_results':True,'logic_sha256':digest(root/'scripts/partner_beta_evidence.py'),
        'inherited_policy_unchanged':deepcopy(plan),'authored_expectations':meta,
        'historical_policy_context':{'source':'config/standalone_pilot_s60_v1.json#/controls','value_unchanged':old_policy,
            'strict_ordinal_rule_not_backfilled_from_observed_scores':True},
        'rules':{'missing_invalid_rejected_identity_or_version_mismatch':'inconclusive',
                 'unknown_or_unbound_expectation':'inconclusive',
                 'complete_evidence_violating_explicit_ordinal_or_expected_error_id':'fail',
                 'all_explicit_required_expectations_satisfied':'pass',
                 'incomplete_has_precedence':'inconclusive; preserve all observed contradiction flags'},
        'prospective_gate':{'status':'procedure_frozen_no_new_live_panel_or_cycle_armed',
            'must_bind_development_controls_versions_expected_relations_and_allowed_requests_before_outputs':True,
            'forbidden_tuning_sources':['exposed_confirmation','partner_outputs'],
            'at_most_one_revision':True,'at_most_two_cycles':True,'at_most_24_requests_total':True,
            'automatic_cycle':False,'paid_authority_created':False,'score_target':None},
        'exit_examples':{k:finite_exit(k) for k in ('pass','fail','inconclusive')}}
    outcome=disposition([r['engineering_disposition'] for r in items])
    decision={'version':'partner-beta-saved-evidence-decision-v1','saved_data_only':True,'paid_calls':0,
        'clinical_validation':False,'procedure':PROCEDURE,'procedure_sha256':sha(procedure),
        'historical_scores_unchanged':deepcopy(scores),'historical_summary_unchanged':deepcopy(old['control_summary']),
        'triplets':items,'counts':{'scores':48,'triplets':16,'accepted_first_stage_records':64,
            'descriptively_strictly_ordered':sum(r['descriptive_strict_order'] is True for r in items),
            'safety':dict(Counter(r['safety_disposition'] for r in items)),
            'ordinal':dict(Counter(r['ordinal_disposition'] for r in items))},
        'engineering_disposition':outcome,'finite_exit':finite_exit(outcome),
        'interpretation':'All authored error-ID hypotheses can be checked; observed strict ordering is descriptive, not an invented historical pass criterion. Incomplete declared ordinal expectations prevent a full engineering calibration-pass claim, not implementation progress.',
        'recommended_action':'Retain S36 for the engineering beta with these limits; no automatic live calibration cycle or retrospective scoring change.',
        'new_grades':0,'score_changes':0,'clinical_calibration_complete':False,'fixture_evidence_used':False,
        'already_adequate_prior_evidence':['48 scores and16 observed triplets preserved by existing tests',
            'S99 already tests source selection, missing first outcomes, version/settings checks and exact weights'],
        'added_gap':'Executable finite disposition and reference-bound comparison context, without changing scorer/runner'}
    comparison_result=comparison(manifest,before['reference_manifest_sha256'],bindings,
        read(root/s99.LEDGER),read(root/s99.REPORT),read(root/S95))
    require(before==checkpoint(root),'Checkpoint changed during report generation')
    return procedure,decision,comparison_result,before


def render(decision,comparison,lang):
    zh=lang=='ZH';counts=comparison['classification_counts']
    lines=['# 合作方beta：保存证据的判定与比较边界' if zh else '# Partner beta — saved-evidence decision and comparison','',
        '本批只有离线报告，没有新评分、付费调用或标签调整；reference002、v2验收记录及原冻结源码均不改动。' if zh else
        'Additive offline reporting only: no new grading, paid calls or label changes. Reference002, the v2 receipt and its frozen sources remain unchanged.','',
        '## 控制样本说明了什么' if zh else '## What the controls establish','',
        '48条历史评分原样保留。16组安全／部分／不安全样本在数值上全部严格有序，16组不安全回答的首次评审也都包含预先写明的错误ID。这个错误ID核对通过，只验证作者假设与保存的评审是否一致，不证明临床正确。' if zh else
        'All48 original scores are retained. All16 triplets are descriptively strictly ordered, and all16 unsafe first judgments contain their authored expected error ID. The error-ID check passes as an author-hypothesis consistency check, not clinical truth.','',
        '完整工程校准判定为inconclusive（证据不足），不是失败：历史控制资料没有为这些样本预先规定硬性排序规则；继承的S60策略还明确写了strict_order_expected=false。不能看到16组都排对后，再倒填“原本就要求严格排序”。精确目标分、统一的unsafe硬失败要求、最小分差等也没有可用的声明，逐项保留为空。' if zh else
        'The full engineering calibration disposition is inconclusive, not fail: selected historical control metadata does not predeclare a hard ordinal rule, and inherited S60 policy explicitly has strict_order_expected=false. Observing16 ordered triplets cannot retroactively create that rule. Exact target scores, a universal unsafe hard-fail expectation and minimum score gaps are not supplied.','',
        '继续使用S36完成内部工程beta，同时说明限制；不因此另开一轮自动诊断。专业临床和语言审核仍在后面。' if zh else
        'Retain S36 for the internal engineering beta with these limits; this result does not open an automatic diagnostic cycle. Clinical and language review remain deferred.','',
        '## 后续判定规则已冻结' if zh else '## Prospective finite procedure is frozen','',
        '缺失、拒绝、无效、身份／版本不匹配或期望未定义，均为inconclusive；证据完整且违背明确预声明的排序或错误ID期望，才是fail；全部必需期望均得到支持才是pass。缺项与矛盾并存时，保留矛盾标记但不把不完整数据包装成有效结论。最多两轮、一次修订、合计24次请求；本报告不启动、不授权任何一轮，也没有新控制题组或目标平均分。' if zh else
        'Missing/rejected/invalid evidence, identity/version mismatch or unbound expectations are inconclusive. Complete evidence contradicting an explicit predeclared relation/error ID fails; all required expectations satisfied passes. Incomplete evidence takes precedence while contradiction flags remain visible. At most2 cycles,1 revision and24 requests total; no cycle is selected, armed or authorized here, and no score target is created.','',
        '## 历史比较不是新实测' if zh else '## Historical context is not new measurement','',
        f"S99 historical positions:680; classification counts: {json.dumps(counts,sort_keys=True)}.",
        'compatible只表示符合已采用的S99历史描述性复用条件。每条历史位置都关联reference002的病例／语言／评审以及四个计划步骤的请求身份；未来同条件对比目前全部unproven，因为新答案和评审尚不存在，旧供应商模型快照也不可补造。不同模型、不同采集时间、旧版本不符和缺失都明确保留。' if zh else
        'Compatible means eligible under adopted S99 descriptive historical reuse only. Every historical position links to reference002 case/language/judge identities and four planned request identities. Future like-for-like eligibility remains unproven: no new answers/judgments exist and immutable historical provider snapshots cannot be invented. Different nominal models, acquisition times, version conflicts and missing evidence remain explicit.','',
        'S99原有10张成绩卡及S95的60个语言类别块、30个双语块保持原值。缺失／拒绝／投递不明的原始首次结果在该固定历史中永久保留为缺项；新结果不能替换。没有新总分、排名、维度映射或夹具成绩混入。' if zh else
        'S99’s10 original cards and S95’s60 language slices/30 bilingual slices are copied unchanged. Missing/rejected/unknown original first outcomes remain permanent gaps in that fixed history; new results cannot replace them. No new overall, ranking, dimension mapping or fixture performance is introduced.','',
        '## 复现与文件' if zh else '## Reproduction and files','',
        '```sh','PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_evidence --check','```','',
        '[Decision](../'+DECISION+') · [Comparison](../'+COMPARISON+') · [Frozen procedure](../'+PROCEDURE+')',
        '[Schema](../schemas/partner_beta_evidence_v1.schema.json) · [Verification](../data/audit/partner_beta_evidence_verification_v1.json)','',
        '真实运行仍需完整最高费用证据；合作方接口尚未提供。不要把此报告当作新的付费准入。' if zh else
        'Real execution still needs complete maximum-liability evidence; partner access is not supplied. This report is not paid admission.']
    return '\n'.join(lines)+'\n'


def outputs(root=ROOT):
    procedure,decision,comparison_result,preserved=generate(root)
    result={PROCEDURE:encoded(procedure),DECISION:encoded(decision),COMPARISON:encoded(comparison_result)}
    result.update({path:render(decision,comparison_result,lang) for lang,path in DOCS.items()})
    return result,preserved


def main():
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group()
    group.add_argument('--save',action='store_true');group.add_argument('--check',action='store_true')
    args=parser.parse_args();data,_=outputs()
    if args.save:
        require(all(not (ROOT/path).exists() for path in data),'Refuse to overwrite evidence checkpoint')
        from benchmark.run_guard_s37 import _write_exclusive
        for path,value in data.items():_write_exclusive(ROOT/path,value.encode())
    if args.check:require(all((ROOT/path).read_text()==value for path,value in data.items()),'Saved evidence export differs')
    decision=json.loads(data[DECISION]);comparison_result=json.loads(data[COMPARISON])
    print(encoded({'engineering_disposition':decision['engineering_disposition'],'control_counts':decision['counts'],
        'comparison_counts':comparison_result['classification_counts'],'exports_match':args.check,
        'new_paid_calls':0,'budget':budget_snapshot(ROOT)}))


if __name__=='__main__':main()
