"""Descriptive matched-six readout from NEW accepted v2 judgments only."""
from copy import deepcopy
import base64
from fractions import Fraction

from . import saved_judge_v1 as s

r = s.saved.r
VERSION = 'saved-judge-v1-matched-six-report'


def delta(new, old):
    """Scoring ambiguity is preserved; no midpoint or statistical interval."""
    if new is None or old is None: return None
    np, nl, nu = r.reporting.score_bounds(new)
    op, ol, ou = r.reporting.score_bounds(old)
    low, high = nl-ou, nu-ol
    exact = lambda x: str(x.numerator)+'/'+str(x.denominator)
    return {'point': float(low) if np is not None and op is not None else None,
            'lower': float(low), 'upper': float(high), 'lower_exact': exact(low), 'upper_exact': exact(high),
            'meaning': 'new_minus_baseline_original_scoring_ambiguity_not_sampling_confidence'}


def analyze(plan, execution, baseline):
    """Internal pure analyzer; public callers must first replay the bound journal."""
    p = s.p; imported = plan['import_snapshot']; snapshot = execution['snapshot']
    p.require(snapshot['unit']['closed'] is True and snapshot['planned'] == 12 and
              snapshot['unit']['manifest_sha256'] == p.sha(plan), 'Only a closed bound unit can be analyzed')
    bundle = r.panel(); cells, _ = r.schedule(bundle, s.saved.MODEL)
    p.require(baseline['fixture_only'] is False, 'Measured baseline required')
    for key in ('planned','measurement_sources_sha256','mapping_sha256'):
        p.require(baseline[key] == imported[key], 'Baseline/imported case/source/mapping identity differs: '+key)
    compatibility = s.saved.comparison_conditions(baseline['protocol'], imported['protocol'],
        s.saved.expected_candidate_settings(bundle, baseline['protocol']['candidate_model']),
        imported['candidate_settings'], bundle)
    outcomes = {}; safety = []; criteria = []; accepted = 0; recorded = {}
    for material in imported['candidates']:
        outcomes[material['row']['id']] = {'status':'accepted', 'result':deepcopy(material['result'])}
    for row in snapshot['requests']:
        pos = row['position']; job = plan['requests'][pos]
        p.require(pos not in recorded and row['id'] == job['prospective_request_id'] and
                  row['payload_sha256'] == job['payload_sha256'], 'Request identity/replay mismatch')
        recorded[pos] = row
        if row['state'] == 'accepted':
            capture = row['capture']
            p.require(capture and capture['complete'] and capture['status'] == 200, 'Accepted complete capture required')
            value, bill, issue = s.decode(plan, job, capture['status'], base64.b64decode(capture['raw_base64'],validate=True))
            p.require(issue is None and value == row['value'] and bill == row['billing'], 'Saved v2 judgment/billing no longer validates')
            outcomes[job['row']['id']] = {'status':'accepted', 'result':value}; accepted += 1
    card = next(x for x in r.scorecards(cells, outcomes, bundle, s.saved.MODEL) if x['judge'] == s.refs.MODEL)
    by_key = {(x['family_id'],x['language']):x for x in card['case_cells']}
    old = {(x['family_id'],x['language']):x for x in baseline['comparison_records']}
    keys = {(x['cell']['family_id'],x['cell']['language']) for x in imported['candidates']}
    selected = []; left = {}; right = {}
    for key in sorted(keys):
        cell = by_key[key]; other = old[key]
        selected.append({'family_id':key[0], 'language':key[1], 'category':cell['category'],
            'new_v2_score':deepcopy(cell['score']), 'baseline_v2_score':deepcopy(other['score']),
            'new_complete':cell['eligible'], 'difference':delta(cell['score'],other['score'])})
        left[key] = deepcopy(cell)
        right[key] = {'eligible': other['score'] is not None, 'score':deepcopy(other['score']),
                      'reasons':[] if other['score'] is not None else ['baseline_missing'], 'category':cell['category']}
    selected_families = {fid:bundle['catalog'][fid]['category'] for fid,_ in keys}
    categories = {}
    for cat in r.reporting.CATEGORIES:
        categories[cat] = {label:r.reporting.aggregate({k:v for k,v in bank.items() if v['category']==cat},
            selected_families,cat) for label,bank in (('new',left),('baseline',right))}
    mapping = s.saved.partial.dimensions.build_mapping(bundle)
    accepted_by = {}
    for pos,job in enumerate(plan['requests']):
        rec = recorded.get(pos); row = job['row']; cell = cells[row['cell_id']]
        value = rec['value'] if rec and rec['state']=='accepted' else None
        state = rec['state'] if rec else 'not_dispatched'
        prov = {'unit_id':execution['unit_id'],'position':pos,'request_id':job['prospective_request_id'],
                'payload_sha256':job['payload_sha256'],'raw_sha256':rec['capture']['raw_sha256'] if rec and rec['capture'] else None}
        safety.append({'family_id':cell['family_id'],'language':cell['language'],'stage':row['stage'],
            'state':state,'critical_errors':deepcopy(value['critical_errors']) if value else None,
            'independent_observations':deepcopy(value.get('dimension_observations',[])) if value else None,
            'provenance':prov,'clinical_safety_certification':False})
        if value:
            for assessment in value['criterion_assessments']:
                key=(f"{cell['family_id']}/{row['stage']}/{assessment['requirement_index']}",cell['language'])
                accepted_by[key]={'criterion_id':key[0],'language':key[1],'state':'valid',
                                  'status':assessment['status'],'provenance':prov}
    for cr in mapping['criteria']:
        for lang in r.reporting.LANGUAGES:
            key=(cr['criterion_id'],lang)
            criteria.append(accepted_by.get(key,{'criterion_id':key[0],'language':lang,'state':'missing',
                'status':None,'provenance':{'reason':'no_accepted_new_v2_judgment'}}))
    paired = sum(x['new_complete'] and x['baseline_v2_score'] is not None for x in selected)
    return {'version':VERSION,'fixture_only':execution['test_only'],
        'measured_model_scores':not execution['test_only'],'historical_s99_used_as_v2':False,
        'protocol':imported['protocol'],'comparison_conditions':compatibility,
        'paired_evidence_status':{
            'frozen_design_condition_retained':True,'accepted_new_judgments':accepted,
            'complete_pairs':paired,'planned_pairs':6,
            'individual_measured_differences_available':not execution['test_only'] and paired>0,
            'complete_slice_measured_comparison_available':not execution['test_only'] and paired==6,
            'full_panel_numeric_comparison_available':False,
            'meaning':'Frozen comparison_conditions describes design only; this separate field describes authenticated accepted paired evidence. Fixtures remain mechanical.'},
        'full_denominators':{'families':34,'conversations':68,'criterion_language_units':446},
        'descriptive_slice':{'families':3,'planned_conversations':6,'accepted_new_judgments':accepted,
            'missing_judgments':12-accepted,'complete_conversations':sum(x['new_complete'] for x in selected)},
        'slice_overall':{label:r.reporting.aggregate(bank,selected_families) for label,bank in (('new',left),('baseline',right))},
        'slice_categories':categories,'slice_records':selected,'new_full_panel_scorecard':card,
        'stage_safety':safety,'mapping_diagnostic':s.saved.partial.dimensions.diagnostic(mapping,criteria,fixture_only=execution['test_only']),
        'criterion_records':criteria,'budget':{k:snapshot[k] for k in ('estimated_reserved_total_usd','remaining_usd',
            'outer_retained_reserve_usd','child_estimated_reserved_usd','child_excess_usd','child_counted_twice')},
        'historical_holds_usd':'23.000000','previous_outer_retained_usd':'7.100000',
        'known_new_token_estimate_usd':s.dollars(sum(s.ticks(x['billing']['token_estimate_usd']) for x in snapshot['requests'] if x['billing'])),
        'unknown_or_unsent_child_reserve_usd':s.dollars(sum(x['exposure'] for x in snapshot['requests'] if x['billing'] is None)),
        'missing_is_zero':False,'interval_midpoint_used':False,'ranking':None,'full_panel_ranking':None,
        'coverage_cutoff_adopted':False,'clinical_validation':False,'bilingual_equivalence_signoff':False,
        'confirmation_remains_exposed':True,'tuning':False,'no_resume':True,'no_successor':True}


def render(view, language='en'):
    r.require(language in ('en','zh'), 'English or Chinese only')
    zh = language == 'zh'; d = view['descriptive_slice']; b = view['budget']
    def metric(x):
        if x['point_display'] is not None: return x['point_display']
        interval = x['scoring_interval']
        if interval: return interval['lower_display']+'–'+interval['upper_display']
        return '未形成分数' if zh else 'Unavailable'
    def score(x):
        if x is None:return '缺失' if zh else 'Missing'
        point,lower,upper=r.reporting.score_bounds(x)
        return f'{float(point):.2f}' if point is not None else f'{float(lower):.2f}–{float(upper):.2f}'
    def difference(x):
        if x is None:return '不可比较' if zh else 'Unavailable'
        return f"{x['point']:+.2f}" if x['point'] is not None else f"[{x['lower']:+.2f}, {x['upper']:+.2f}]"
    lines = [('# 六段对话的同口径比较' if zh else '# Matched-six v2 comparison'),'',
        ('本页只比较三个病例家族的六段双语对话，不代表完整模型排名。完整基准仍为34个家族、68段对话、446个准则语言单元。'
         if zh else 'This is a descriptive comparison of six conversations in three families, not a full-panel ranking. The full benchmark remains 34 families, 68 conversations and 446 criterion-language units.'),'',
        (f"新增裁判结果：{d['accepted_new_judgments']}/12通过校验；{d['missing_judgments']}项缺失。缺失不计零分，也不拿旧版S99结果补齐。"
         if zh else f"New accepted judgments: {d['accepted_new_judgments']}/12; {d['missing_judgments']} missing. Missing scores are not zero and historical S99 grades do not fill gaps."),'',
        ('| 范围 | Gemini 3.5 Flash-Lite | MiniMax M3.1 Flash基线 |' if zh else '| Scope | Gemini 3.5 Flash-Lite | MiniMax M3.1 Flash baseline |'),
        '|---|---:|---:|',
        f"| {'六段对话整体' if zh else 'Six-conversation overall'} | {metric(view['slice_overall']['new'])} | {metric(view['slice_overall']['baseline'])} |"]
    for cat, x in view['slice_categories'].items():lines.append(f"| {cat} | {metric(x['new'])} | {metric(x['baseline'])} |")
    lines += ['',('以下差值为新模型减基线；逐项证据状态与上面的设计兼容性标记分开记录。'
        if zh else 'Differences below are new model minus baseline. Paired-evidence status is separate from the frozen design-compatibility flag.'),'',
        ('| 病例 / 语言 | 新分数 | 基线 | 差值或区间 | 状态 |' if zh else '| Case / language | New score | Baseline | Difference / bounds | State |'),
        '|---|---:|---:|---:|---|']
    for item in view['slice_records']:
        state=('完整' if zh else 'Complete') if item['new_complete'] else ('缺少新裁判结果' if zh else 'Missing new judgments')
        lines.append(f"| {item['family_id']} / {item['language']} | {score(item['new_v2_score'])} | {score(item['baseline_v2_score'])} | {difference(item['difference'])} | {state} |")
    lines += ['',('分数区间保留原始评分歧义，不取中点，也不是统计置信区间。安全问题、待复核标记和未覆盖范围保存在JSON读数中。尚未完成临床审核或中英文等价性签字；已暴露的确认集不再视为未使用的留出集。'
        if zh else 'Intervals retain original scoring ambiguity; no midpoint or statistical confidence interval is substituted. Safety flags, review status and uncovered scope remain in the JSON readout. Clinical and bilingual sign-off are pending; exposed confirmation is not a fresh holdout.'),'',
        (f"累计估算及预留：${b['estimated_reserved_total_usd']}；剩余：${b['remaining_usd']}。本单元完整保留${b['outer_retained_reserve_usd']}，其中请求成本不重复加算。估算不是账单。"
         if zh else f"Cumulative estimated/reserved exposure: ${b['estimated_reserved_total_usd']}; remaining: ${b['remaining_usd']}. The full ${b['outer_retained_reserve_usd']} unit envelope is retained; child costs are not counted twice. These are not invoices."),'']
    if view['fixture_only']:lines.insert(2,'仅机械测试，不是实测成绩。' if zh else 'Mechanical fixture only—not measured model performance.')
    return '\n'.join(lines)
