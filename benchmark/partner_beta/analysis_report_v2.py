"""Read-only integration of the sealed full baseline and measured matched slice.

No generic input, grading, candidate calls, credentials, enrollment or execution.
Existing closed replay runs in a separate interpreter so its one-shot local
source configuration cannot leak into this report process.
"""
from copy import deepcopy
from decimal import Decimal
import json
import os
import subprocess
import sys

from . import analysis_report_v1 as old
from . import saved_answer_import_v1 as saved
from . import saved_judge_history_v1 as history

r = old.p.r
require = r.require
VERSION = 'post-run-analysis-report-v2-measured-slice'
RECEIPT = 'data/audit/saved_judge_live_v3_verified.json'
RECEIPT_SHA = 'b569c8ca594f1e638f5ab5f5b1aeaf125053a19abd7eb8d2561596387007f2e8'
READOUT = 'data/audit/saved_judge_live_v3_readout.json'
FAMILIES = ('HC-MT-MEDSAFE-015','HC-MT-REASON-019','HC-MT-TRIAGE-024')
REPLAY = 'benchmark.partner_beta.saved_judge_live_v3'


def _check_hashes(pins):
    for path,want in pins.items():
        require(r.digest(r.ROOT/path) == want, 'Report evidence changed: '+path)


def preservation():
    require(r.digest(r.ROOT/RECEIPT) == RECEIPT_SHA, 'Closed comparison receipt changed')
    receipt = r.read(r.ROOT/RECEIPT); basis = receipt['protected_basis']
    require(r.digest(r.ROOT/basis['path']) == basis['sha256'], 'Protected basis changed')
    previous = r.read(r.ROOT/basis['path'])
    inherited = {**previous['protected_sha256'],**previous['artifact_sha256'],basis['path']:basis['sha256']}
    require(len(inherited) == basis['count'] and r.sha(inherited) == basis['canonical_map_sha256'],
            'Protected basis construction differs')
    pins = {**inherited,**receipt['artifact_sha256'],**receipt['own_ledger_sha256'],RECEIPT:RECEIPT_SHA}
    _check_hashes(pins)
    ledgers = {**previous['historical_ledger_inventory_sha256'],**receipt['own_ledger_sha256']}
    require(set(history.DiskHistory().ledgers()) == set(ledgers),
            'New or missing liability ledger; do not display stale current finances')
    require(old.p.missing.ADOPTED_POLICIES == {}, 'Coverage policy remains unadopted')
    return {'file_sha256':pins,'ledger_sha256':ledgers,'cost':deepcopy(receipt['cost']),
            'receipt':RECEIPT,'receipt_sha256':RECEIPT_SHA}


def _replay():
    completed = subprocess.run([sys.executable,'-B','-m',REPLAY,'replay'],cwd=r.ROOT,
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=180,check=False)
    require(completed.returncode == 0, 'Closed read-only replay failed; no complete comparison rendered')
    return old.p.adapter.strict_json(completed.stdout,8*1024*1024)


def _proof(value):
    allowed = ('unit_id','position','request_id','payload_sha256','raw_sha256','reason')
    return {key:deepcopy(value[key]) for key in allowed if key in value}


def _compile(baseline, view, guards):
    require(baseline['version'] == old.VERSION and not baseline['fixture_only'] and
            baseline['measured_model_scores'] and baseline['protocol']['candidate_model'] == old.p.BASE_MODEL and
            baseline['complete_conversations'] == 68 and baseline['planned_criterion_language_units'] == 446,
            'Complete real full-panel baseline required')
    require(not view['fixture_only'] and view['measured_model_scores'] and
            view['terminal_reason'] == 'all_twelve_completed' and not view['historical_s99_used_as_v2'],
            'Only the completed measured v2 slice is supported')
    require(view['execution_counts'] == {'accepted':12,'dispatch_intents':12,'dispatched':0,'not_sent':0,
            'rejected':0,'reserved':0,'unknown':0,'unreached':0}, 'Incomplete slice cannot render as complete')
    require(view['full_denominators'] == {'families':34,'conversations':68,'criterion_language_units':446} and
            view['descriptive_slice'] == {'families':3,'planned_conversations':6,'accepted_new_judgments':12,
                'missing_judgments':0,'complete_conversations':6}, 'Separate denominators required')
    bundle = r.panel()
    profiles = {name:saved.expected_candidate_settings(bundle,protocol['candidate_model']) for name,protocol in
                (('baseline',baseline['protocol']),('matched_candidate',view['protocol']))}
    conditions = saved.comparison_conditions(baseline['protocol'],view['protocol'],
        profiles['baseline'],profiles['matched_candidate'],bundle)
    require(view['protocol']['candidate_model'] == saved.MODEL and conditions == view['comparison_conditions'],
            'Model-specific settings or frozen comparison protocol differs')
    paired = view['paired_evidence_status']
    require(paired['complete_pairs'] == paired['planned_pairs'] == 6 and
            paired['accepted_new_judgments'] == 12 and paired['complete_slice_measured_comparison_available'] and
            not paired['full_panel_numeric_comparison_available'], 'Accepted paired evidence required')
    original = {(x['family_id'],x['language']):x for x in baseline['case_inventory']}
    expected = {(fid,lang) for fid in FAMILIES for lang in ('en','zh-Hans')}
    records = view['slice_records'];keys = [(x['family_id'],x['language']) for x in records]
    require(len(keys) == 6 and set(keys) == expected, 'Exact selected bilingual slice required')
    banks = {'new':{},'baseline':{}}; families = {}
    for item in records:
        key = item['family_id'],item['language']; base = original[key]
        require(item['new_complete'] and base['complete'] and item['category'] == base['category'] and
                {k:item['baseline_v2_score'][k] for k in base['score']} == base['score'],
                'Matched baseline does not equal original accepted conversation')
        families[key[0]] = item['category']
        for label,field in (('new','new_v2_score'),('baseline','baseline_v2_score')):
            require(item[field] is not None, 'No imputed score')
            banks[label][key] = {'eligible':True,'score':deepcopy(item[field]),'category':item['category'],'reasons':[]}
    overall = {label:r.reporting.aggregate(bank,families) for label,bank in banks.items()}
    categories = {cat:{label:r.reporting.aggregate({k:v for k,v in bank.items() if v['category'] == cat},families,cat)
        for label,bank in banks.items()} for cat in r.reporting.CATEGORIES}
    require(overall == view['slice_overall'] and categories == view['slice_categories'],
            'Exact original-score slice arithmetic differs')
    card = view['new_full_panel_scorecard']
    require(card['candidate'] == saved.MODEL and card['judge'] == saved.refs.MODEL and
            card['headline']['point'] is None and card['headline']['planned_cells'] == 68 and
            card['headline']['missing_cells'] == 62, 'Full-panel second-model score must remain unavailable')
    require(not view['missing_is_zero'] and not view['interval_midpoint_used'] and not view['coverage_cutoff_adopted']
            and not view['tuning'] and view['ranking'] is None and view['full_panel_ranking'] is None,
            'No scoring, missingness, cutoff or rank change')
    mapping = view['mapping_diagnostic']
    require(not mapping['mapping_adopted'] and mapping['overall_quality_score'] is None and
            all(x['dimension_score'] is None for x in mapping['dimensions'].values()), 'No ability-score adoption')
    cost = guards['cost']; budget = view['budget']
    require(cost['estimated_reserved_total_usd'] == budget['estimated_reserved_total_usd'] and
            cost['remaining_usd'] == budget['remaining_usd'] and
            cost['new_cushioned_estimate_usd'] == budget['child_estimated_reserved_usd'] and
            Decimal(cost['estimated_reserved_total_usd'])+Decimal(cost['remaining_usd']) == Decimal('50') and
            cost['historical_holds_usd'] == '23.000000' and cost['previous_outer_retained_usd'] == '7.100000' and
            cost['unit_outer_retained_usd'] == '2.000000' and not budget['child_counted_twice'] and
            Decimal(cost['new_cushioned_estimate_usd']) <= Decimal(cost['unit_outer_retained_usd']),
            'Current retained financial context differs')
    base = deepcopy(baseline); historical_budget = base.pop('budget')
    base['budget'] = {'estimated_reserved_usd':cost['estimated_reserved_total_usd'],'available_usd':cost['remaining_usd']}
    safety = [{k:deepcopy(x[k]) for k in ('family_id','language','stage','state','clinical_safety_certification')} | {
        'critical_errors':None if x['critical_errors'] is None else
            [{k:deepcopy(e[k]) for k in ('error_id','severity') if k in e} for e in x['critical_errors']],
        'independent_observations':None if x['independent_observations'] is None else
            [{k:deepcopy(o[k]) for k in ('dimension','decision') if k in o} for o in x['independent_observations']],
        'evidence':_proof(x['provenance'])} for x in view['stage_safety']]
    require(len(safety) == 12 and all(x['state'] == 'accepted' and x['evidence'].get('raw_sha256') for x in safety),
            'Every accepted stage must retain capture provenance')
    content = {'version':VERSION,'baseline':base,'historical_baseline_receipt_budget_not_current':historical_budget,
        'matched':{'overall':overall,'categories':categories,'records':deepcopy(records),
            'coverage':deepcopy(view['descriptive_slice']),'paired_evidence_status':deepcopy(paired),
            'full_panel_scorecard':{k:deepcopy(card[k]) for k in ('candidate','judge','headline','categories')},
            'stage_safety':safety,'mapping':deepcopy(mapping),
            'criterion_evidence':[{k:deepcopy(x[k]) for k in ('criterion_id','language','state','status')} |
                {'evidence':_proof(x['provenance'])} for x in view['criterion_records']],
            'execution_counts':deepcopy(view['execution_counts'])},
        'protocols':{'baseline':deepcopy(baseline['protocol']),'matched_candidate':deepcopy(view['protocol'])},
        'model_specific_candidate_settings':profiles,'frozen_design_conditions':conditions,
        'current_finances':deepcopy(cost),'authenticated_source':{'receipt':RECEIPT,'receipt_sha256':RECEIPT_SHA,
            'readout':READOUT,'readout_sha256':guards['file_sha256'][READOUT],
            'terminal_sha256':view['terminal_sha256'],'registration_sha256':view['registration_sha256']},
        'same_provider_judging':{'judge':saved.refs.MODEL,'gemini_candidate':saved.MODEL,
            'possible_bias_limitation':True,'measured_bias':None,'advantage_established':False},
        'partial_policy':'unselected','ranking':None,'clinical_validation':False,'bilingual_signoff':False,
        'expert_review_blocks_engineering_beta':False,'confirmation_remains_exposed':True,
        'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'new_simulation':False,'preservation_sha256':r.sha(guards)}
    content['display_sha256'] = r.sha(content)
    return content


def build():
    guards = preservation()
    baseline = old.build_saved()
    view = _replay()
    require(view == r.read(r.ROOT/READOUT), 'Replay does not equal authenticated closed readout')
    report = _compile(baseline,view,guards)
    require(preservation() == guards, 'Evidence changed during report generation')
    return report


def _checked_replace(text, before, after):
    require(text.count(before) == 1, 'Legacy display boundary changed')
    return text.replace(before,after,1)


def render(data, language='en'):
    require(language in ('en','zh') and data['version'] == VERSION and
        data['display_sha256'] == r.sha({k:v for k,v in data.items() if k != 'display_sha256'}),
        'Complete authenticated builder output required; display data changed')
    zh = language == 'zh';t = lambda en,cn:cn if zh else en;safe=old.safe
    # JSON persistence can reorder maps without changing canonical data. Use
    # the sealed dimension catalog order for display, on a copy only.
    baseline = deepcopy(data['baseline'])
    dimensions = baseline['mapping']['dimensions']
    require(set(dimensions) == set(old.DIMENSIONS), 'Exact diagnostic dimension catalog required')
    baseline['mapping']['dimensions'] = {name:dimensions[name] for name in old.DIMENSIONS}
    text = old.render(baseline,language)
    text = _checked_replace(text,t('# Post run benchmark analysis','# 测评运行后分析报告'),
        t('# Beta benchmark results and matched comparison','# Beta测评结果与同口径比较'))
    text = _checked_replace(text,t('Historical rejected attempts retained separately: ','另行保留的历史拒收尝试：'),
        t('Historical rejected attempts in this baseline source: ','这份基线来源另行保留的历史拒收尝试：'))
    text = _checked_replace(text,
        t('Evidence is narrow and already exposed. No clinical-validity claim, target-distribution fitting or untouched-confirmation claim is made. There is only one complete same-protocol measured reference; no second model or ranking is invented.',
          '证据范围有限且已经曝光，不声称临床有效性，不调分拟合预期分布，也不当作未见确认集。当前只有一份完整同协议实测参考，不能虚构第二个模型或排名。'),
        t('The full-panel baseline and the smaller measured second-model slice have different denominators. The slice is real accepted evidence, not a second full-panel result. No global ranking, clinical-validity claim, target-distribution fitting or fresh confirmation claim is made.',
          '完整面板基线与第二个模型的小范围实测分母不同。下面的配对证据是真实接收结果，但不是第二套全量成绩。不能由此推出全球排名或临床有效性，也没有迎合目标调分、重新宣称未见确认集。'))
    m = data['matched']; lines = [t('## Measured matched slice','## 已完成的同口径实测比较'),'',
        t('3 families / 6 conversations / 2 languages; one family per category. All 12 new judgments are accepted. These are the original conversation scores and exact existing aggregation, not a rescaling.',
          '三个病例族、六段对话、两种语言；每类只有一个病例族。12份新评判全部有效。沿用原对话分数和精确汇总规则，没有重新缩放分数。'),'',
        t('Selected families: MEDSAFE-015, REASON-019 and TRIAGE-024; each in English (en) and Simplified Chinese (zh-Hans).',
          '具体病例族：MEDSAFE-015、REASON-019、TRIAGE-024；每个病例都包含英文（en）和简体中文（zh-Hans）。'),'',
        t('| Scope | MiniMax M3.1 Flash matched baseline | Gemini 3.5 Flash-Lite |',
          '| 比较范围 | MiniMax M3.1 Flash配对基线 | Gemini 3.5 Flash-Lite |'),'|---|---:|---:|',
        '| '+t('Matched overall','配对总分')+' | '+old._score(m['overall']['baseline'],zh)+' | '+old._score(m['overall']['new'],zh)+' |']
    for cat in r.reporting.CATEGORIES:
        x=m['categories'][cat]
        lines.append('| '+old.TOPICS[cat][zh]+' | '+old._score(x['baseline'],zh)+' | '+old._score(x['new'],zh)+' |')
    lines += ['',t('Gemini full-panel overall: unavailable, not zero (6/68 complete conversations; 62 missing). The full beta panel remains 34 families / 68 conversations / 446 criterion-language instances; it is not the size of the entire case database.',
        'Gemini全量总分仍不可用，不是零分：68段中仅6段完整，62段缺失。完整beta面板仍是34个病例族、68段对话、446项准则—语言实例，不代表整个病例库只有这么大。'),'',
        t('Gemini 3.8 Flash is the judge for BOTH candidates. Same-provider judging of the Gemini candidate is a possible bias/limitation, not measured bias or proof of advantage. Clinical and bilingual expert sign-off remain pending; they do not block this engineering beta.',
          '两个候选模型都由Gemini 3.8 Flash评判。同一供应商的模型评判Gemini候选回答，可能带来偏倚，这是方法局限，不是已经测得偏倚或证明它占优势。临床和双语专家签字尚未完成，但不阻止工程beta推进。'),'',
        t('The measured slice is separate from mechanical fixtures, historical S99 grades, finer pilots and incomplete outcomes. Model-specific candidate settings differ; the judge settings and scorer are identical under the preserved protocol. Design compatibility is retained separately from accepted paired evidence.',
          '本实测切片与机械样例、旧S99成绩、精细评分试验和不完整结果分开。候选模型保留各自真实设置；裁判设置和评分器在原协议下相同。设计兼容性与已接收的配对证据分别记录。'),'',
        t('### Candidate settings and evidence','### 候选设置与证据'), '']
    for label in ('baseline','matched_candidate'):
        protocol=data['protocols'][label]
        lines += [safe(protocol['candidate_model'])+': '+safe(json.dumps(data['model_specific_candidate_settings'][label],ensure_ascii=False,sort_keys=True)),
            '',t('Protocol identity: ','协议身份：')+safe(json.dumps(protocol,sort_keys=True)), '']
    lines += [t('Slice safety/review observations and all 446 criterion-language states remain in JSON: 36 valid, 410 missing. Missing or unassessed is not safe; no formal ability dimension or coverage cutoff has been adopted.',
        '切片安全／复核观察及全部446项准则—语言状态保留在JSON中：36项有效，410项缺失。缺失或未评估不等于安全，正式能力分和覆盖阈值均未采用。'),'']
    boundary=t('## Missingness and saved request state','## 缺失与已保存请求状态')
    text=_checked_replace(text,boundary,'\n'.join(lines)+'\n'+boundary)
    c=data['current_finances']
    text+='\n'+t('## Current retained project finances','## 当前项目占用与余额')+'\n\n'+t(
        f"Current estimated/reserved exposure ${c['estimated_reserved_total_usd']}; available ${c['remaining_usd']} within the SAME $50. Historical holds $23, prior envelope $7.10 and new comparison envelope $2 remain retained once. The comparison's conservatively rounded token estimate ${c['new_actual_usage_token_estimate_usd']} and cushioned estimate ${c['new_cushioned_estimate_usd']} are inside the $2, not added again. This report creates no calls, costs or reservations. Estimates are not invoices.",
        f"同一笔50美元中，当前估算加保留为{c['estimated_reserved_total_usd']}美元，可用{c['remaining_usd']}美元。23美元历史保留、上一单元7.10美元和本次比较2美元预算包各计一次，均未释放。本轮比较向上保守取整的token估算为{c['new_actual_usage_token_estimate_usd']}美元，含余量估算为{c['new_cushioned_estimate_usd']}美元，包含在2美元内，不再重复相加。本报告没有新增调用、费用或预留。估算不是账单。")+'\n\n'
    text+=t('Authenticated closed sources: ','已核验关闭来源：')+\
        '['+t('Verification receipt','核验记录')+']('+str(r.ROOT/RECEIPT)+'), '+\
        '['+t('Accepted slice readout','有效实测切片')+']('+str(r.ROOT/READOUT)+').\n\n'+\
        t('Receipt SHA256: ','核验记录SHA256：')+RECEIPT_SHA+'\n'
    return text
