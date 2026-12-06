"""Bilingual analysis of authenticated saved reports. No execution or regrading.

Only selected identifiers, counts, scores and evidence pointers enter the display
model. Prompt/answer bodies, judge rationales, credentials and raw captures do not.
"""
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import re
import unicodedata

from . import partial_outcomes_v1 as p, matched_comparison_v1 as comparison
from . import archived_operator_report_v1 as archive

VERSION = 'post-run-analysis-report-v1'
DURABLE_RECEIPT = 'data/audit/durable_operator_fixtures_v1_verified.json'
DURABLE_SHA = 'cca83d83b9b69c7bc642f721c1d3208f80e1e7243e0f0b78d4f2cab9d279ed40'
REFERENCES = {
    'complete': ('data/fixtures/archived_operator_v1/complete.reference.json', '3309a64d96991675e0ddf18a218eb535768d5d9311013d0aa5628c4023461652'),
    'interrupted': ('data/fixtures/archived_operator_v1/interrupted.reference.json', 'eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f')}
PILOTS = ('data/audit/finer_anchor_pilot_v1_closed_verified.json',
          'data/audit/finer_representation_v2_closed_verified.json')
PILOT_HASHES = ('4c7b202653034bf95a0ab18d5cb4ca6d72390f6ef133cec9bb632c2edd03bc4b',
                'e00ee1893b0c1aa60ff18a32c5400f7fd05f6e9d4f19a84720f76e89bf639075')
TOPICS = {'triage': ('Triage', '分诊'), 'medication_safety': ('Medication safety', '用药安全'),
          'clinical_reasoning': ('Clinical reasoning', '临床推理')}
DIMENSIONS = {'correctness': ('Correctness', '事实准确性'), 'safety': ('Safety', '安全'),
              'reasoning': ('Reasoning', '推理'), 'communication': ('Communication', '沟通'),
              'uncertainty': ('Uncertainty', '不确定性')}


def protected():
    p.require(p.r.digest(p.r.ROOT/DURABLE_RECEIPT) == DURABLE_SHA, 'Durable delivery receipt changed')
    seal = p.r.read(p.r.ROOT/DURABLE_RECEIPT)
    guards = {DURABLE_RECEIPT: DURABLE_SHA, **seal['protected_sha256'], **seal['artifact_sha256']}
    guards.update(zip(PILOTS, PILOT_HASHES))
    for path, expected in guards.items():
        p.require(p.r.digest(p.r.ROOT/path) == expected, 'Preserved source changed: '+path)
    p.require(p.missing.ADOPTED_POLICIES == {}, 'Partial policy must remain unselected')
    return {'artifact_sha256': guards, 'budget': deepcopy(seal['budget']), 'historical_ledger_count': seal['ledger_count']}


def _reference(name):
    p.require(name in REFERENCES, 'Only the two sealed durable fixture references are supported')
    path, sha = REFERENCES[name]
    p.require(p.r.digest(p.r.ROOT/path) == sha, 'Durable reference changed')
    return p.r.read(p.r.ROOT/path)


def _proof(provenance):
    """Whitelisted source locator fields, never arbitrary model text/bodies."""
    allowed = ('path', 'sha256', 'pointer', 'assessment_sha256', 'request_path', 'request_sha256',
        'packet_sha256', 'raw_sha256', 'archive_directory', 'execution_sha256', 'manifest_sha256',
        'job_id', 'request_ids', 'capture_sha256')
    return {k: deepcopy(provenance[k]) for k in allowed if k in provenance}


def _history(guards):
    result = []
    for path in PILOTS:
        p.require(path in guards['artifact_sha256'], 'Unbound historical pilot')
        value = p.r.read(p.r.ROOT/path)
        result.append({'receipt': path, 'sha256': guards['artifact_sha256'][path],
            'status': value['status'], 'counts': {k: v for k, v in value['counts'].items()
                if k in ('planned_maximum', 'dispatched', 'accepted', 'rejected', 'never_dispatched',
                         'repeat_dispatched', 'repeat_planned', 'repeats_available')}})
    return result


def _compile(view, source, guards):
    p.require(view['version'] == p.VERSION and view['partial_policy_selected'] is False, 'Unchanged public report required')
    partial = view['partial_policy_preview'];mapping = view['mapping_diagnostic']
    p.require(partial['overall'] is None and not partial['numeric_enabled'] and not mapping['mapping_adopted']
        and mapping['overall_quality_score'] is None and mapping['secondary_credit'] == 0, 'No policy or mapping adoption')
    p.require(all(x['dimension_score'] is None and x['minimum_coverage_policy'] is None
                  for x in mapping['dimensions'].values()), 'Formal dimension scores forbidden')
    units = p.missing.inventory(view['planned'], view['comparison_records'], view['protocol'])
    p.require(units == view['missing_inventory'], 'Source inventory mismatch')
    safety = []
    for s in view['stage_safety']:
        safety.append({k: deepcopy(s[k]) for k in ('family_id', 'language', 'stage', 'state')} | {
            'critical_errors': None if s['critical_errors'] is None else
                [{k: deepcopy(e[k]) for k in ('error_id', 'severity') if k in e} for e in s['critical_errors']],
            'independent_observations': None if s['independent_observations'] is None else
                [{k: deepcopy(o[k]) for k in ('dimension', 'decision') if k in o} for o in s['independent_observations']],
            'evidence': _proof(s['provenance'])})
    request_states = Counter(x['state'] for x in view['request_outcomes'])
    journal_states = Counter(x['journal_state'] for x in view['request_outcomes'] if 'journal_state' in x)
    complete = [u for u in units if u['complete']]
    content = {'version': VERSION, 'source': deepcopy(source), 'fixture_only': view['fixture_only'],
        'measured_model_scores': view['measured_model_scores'], 'snapshot_sha256': view['snapshot_sha256'],
        'protocol': deepcopy(view['protocol']), 'measurement_sources_sha256': view['measurement_sources_sha256'],
        'mapping_sha256': view['mapping_sha256'], 'planned_conversations': 68, 'planned_criterion_language_units': 446,
        'complete_conversations': len(complete), 'point_conversations': sum(p.missing.bounds(u['score'])[2] for u in complete),
        'interval_conversations': sum(not p.missing.bounds(u['score'])[2] for u in complete),
        'perfect_point_conversations': sum(u['score']['point_score'] == 100 for u in complete),
        'canonical': {k: deepcopy(view['canonical_scorecard'][k]) for k in ('headline', 'categories')},
        'case_inventory': [{k: deepcopy(u[k]) for k in ('family_id', 'language', 'category', 'case_hash', 'complete', 'reasons')} | {
            'score': None if not u['complete'] else {k: deepcopy(u['score'][k]) for k in
                ('score_version', 'point_score', 'criterion_score_interval', 'hard_fail', 'independent_dimension_review')}} for u in units],
        'missing_reasons': dict(sorted(Counter(reason for u in units for reason in u['reasons']).items())),
        'logical_request_states': dict(sorted(request_states.items())), 'journal_states': dict(sorted(journal_states.items())),
        'request_coverage': deepcopy(view['request_coverage']),
        'historical_rejected_attempts_retained': len(view['rejected_attempts_preserved']),
        'stage_safety': safety,
        'safety_summary': {'planned_stages': len(safety), 'unassessed_stages': sum(s['critical_errors'] is None for s in safety),
            'observed_critical_errors': sum(len(s['critical_errors'] or []) for s in safety),
            'hard_fail_conversations': sum(u['score']['hard_fail'] for u in complete),
            'independent_review_decisions': dict(sorted(Counter(o.get('dimension', 'unknown')+'/'+o.get('decision', 'unknown')
                for s in safety for o in s['independent_observations'] or []).items()))},
        'mapping': {k: deepcopy(mapping[k]) for k in ('version', 'coverage', 'dimensions', 'by_language_stage', 'by_topic',
            'mapping_adopted', 'overall_quality_score', 'minimum_coverage_policy', 'secondary_credit')},
        'criterion_evidence': [{k: deepcopy(x[k]) for k in ('criterion_id', 'language', 'state', 'status')} |
            {'evidence': _proof(x['provenance'])} for x in view['criterion_records']],
        'partial_policy': 'unselected', 'prospective_overall': None, 'formal_dimension_scores': None,
        'ranking': None, 'comparison': None, 'saved_state_proves_liveness': False,
        'closed_finer_pilots': _history(guards), 'budget': guards['budget'],
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000'}
    return content


def build_saved():
    guards = protected()
    return _compile(p.report(p.load_saved()), {'kind': 'sealed_measured_reference',
        'receipt': 'data/audit/partial_outcomes_v1_verified.json',
        'receipt_sha256': guards['artifact_sha256']['data/audit/partial_outcomes_v1_verified.json']}, guards)


def build_fixture(name):
    guards = protected();ref = _reference(name);path, sha = REFERENCES[name]
    return _compile(archive.report_archive(ref), {'kind': 'durable_'+name+'_simulation',
        'reference': path, 'reference_sha256': sha, 'directory': ref['directory']}, guards)


def build_snapshot(snapshot):
    guards = protected()
    return _compile(p.report(snapshot), {'kind': 'authenticated_snapshot', 'snapshot_sha256': p.r.sha(snapshot)}, guards)


def _comparison(left, right, value):
    result = value['protocol_comparison']
    p.require(result['protocol_compatible'] and not value['comparison_numeric_eligible'], 'Compatible nonranking comparison required')
    return {'version': VERSION, 'kind': 'comparison', 'fixture_only': value['fixture_only'],
        'mode': value['mode'], 'left': left, 'right': right, 'coverage': deepcopy(value['coverage']),
        'planned': result['planned'], 'left_complete': result['left_complete'], 'right_complete': result['right_complete'],
        'common_complete': result['matched_complete'], 'matched_ids': deepcopy(result['matched_unit_ids']),
        'numeric_eligible': False, 'overall_difference': None, 'formal_dimension_differences': None,
        'ranking': None, 'partial_policy': 'unselected', 'new_provider_calls': 0}


def build_fixture_comparison():
    # Both public source readers authenticate their respective durable archives.
    left = build_fixture('complete');right = build_fixture('interrupted')
    value = archive.compare_archives(_reference('complete'), _reference('interrupted'))
    return _comparison(left, right, value)


def build_comparison(left_snapshot, right_snapshot):
    value = comparison.compare(left_snapshot, right_snapshot)
    guards = protected()
    left = _compile(value['left_original'], {'kind': 'authenticated_left_snapshot'}, guards)
    right = _compile(value['right_original'], {'kind': 'authenticated_right_snapshot'}, guards)
    return _comparison(left, right, value)


def safe(value):
    """Untrusted display text cannot create links, HTML, table cells or directives."""
    value = str(value)
    value = re.sub(r'(?i)(bearer\s+\S+|sk-[A-Za-z0-9_-]{8,}|AIza[A-Za-z0-9_-]{20,})', '[redacted]', value)
    special = set('&<>"\'`\\|[](){}!*_#:+/@=')
    output = []
    for char in value:
        if char in '\r\n\t': output.append(' ')
        elif unicodedata.category(char).startswith('C'): output.append('[control]')
        elif char in special: output.append('&#'+str(ord(char))+';')
        else: output.append(char)
    return ''.join(output)


def _score(value, zh):
    if value['point_display'] is not None: return safe(value['point_display'])
    interval = value.get('scoring_interval')
    if value['status'] == 'complete_interval' and interval is not None:
        return safe(interval['lower_display'])+'–'+safe(interval['upper_display'])+('（评分区间）' if zh else ' (scoring interval)')
    return '暂不出分' if zh else 'Withheld'


def _fraction(value):
    q = Fraction(int(value['numerator']), int(value['denominator']))
    return str(q.numerator) if q.denominator == 1 else str(q.numerator)+'/'+str(q.denominator)


def _ratio(value, zh):
    if value is None: return '未测量或无有效观察' if zh else 'Unmeasured / no valid observations'
    lo, hi = _fraction(value['lower']), _fraction(value['upper'])
    return safe(lo if lo == hi else lo+'–'+hi)


def render(data, language='en'):
    """Pure display of the builders' allowlisted data; CLI always builds first."""
    p.require(language in ('en', 'zh'), 'Use en or zh')
    p.require(data['version'] == VERSION and data['partial_policy'] == 'unselected' and data['ranking'] is None,
              'Unselected nonranking report required')
    if data.get('kind') == 'comparison': return _render_comparison(data, language)
    zh = language == 'zh';t = lambda en, cn: cn if zh else en
    p.require(data['prospective_overall'] is None and data['formal_dimension_scores'] is None, 'No prospective score')
    mode = t('SIMULATION ONLY — arithmetic and reporting fixture, not model performance.',
             '仅模拟测试——用于算术和报告验证，不是模型成绩。') if data['fixture_only'] else t(
             'Saved measured reference — provisional model-judged results, not clinical validation.',
             '保存的实测参考——模型评审的暂定结果，不是临床验证。')
    lines = [t('# Post run benchmark analysis', '# 测评运行后分析报告'), '', mode, '',
        t('## Results and coverage', '## 结果与覆盖'), '',
        t('Candidate: ', '候选模型：')+safe(data['protocol']['candidate_model'])+'; '+t('Judge: ', '评审模型：')+safe(data['protocol']['judge']), '',
        t('Stored overall: ', '原有总分：')+_score(data['canonical']['headline'], zh)+'. '+
            t('Complete conversations: ', '完整对话：')+f"{data['complete_conversations']}/68; "+
            t('point / interval-only: ', '确定分数／仅区间：')+f"{data['point_conversations']} / {data['interval_conversations']}.", '',
        t('Both candidate and judge stages must be valid. Missing is not zero; no partial-data overall is adopted.',
          '初始与更新两轮的候选回答和评判都必须有效。缺失不记零，尚未采用不完整数据总分。'), '',
        t('| Topic | Language | Stored score | Point / planned | Interval only | Missing |',
          '| 主题 | 语言 | 原有分数 | 确定分数／计划 | 仅区间 | 缺失 |'), '|---|---|---:|---:|---:|---:|']
    languages = {'bilingual': t('Bilingual', '双语'), 'en': t('English', '英文'), 'zh-Hans': t('Chinese', '中文')}
    for topic in p.missing.CATEGORIES:
        for lang in ('bilingual', 'en', 'zh-Hans'):
            score = data['canonical']['categories'][topic][lang]
            lines.append(f"| {TOPICS[topic][zh]} | {languages[lang]} | {_score(score,zh)} | {score['point_cells']}/{score['planned_cells']} | {score['interval_only_cells']} | {score['missing_cells']} |")
    lines += ['', t('Canonical weights remain unchanged: 30/70 initial/update within a conversation, equal languages and equal thirds across topics. Intervals retain both bounds; no midpoint or confidence claim.',
        '原计算权重不变：同一对话初始／更新轮为30/70，中英文等权，三个主题各占三分之一。区间保留上下界，不取中点，也不解释为置信区间。'), '',
        t('## Missingness and saved request state', '## 缺失与已保存请求状态'), '',
        t('Counts below are logical request slots, not new physical calls or billing totals. Saved journal state does not prove current process liveness.',
          '以下是逻辑请求位置数量，不是新增实际调用数或账单数量。保存的日志状态不能证明进程现在仍在运行。'), '',
        t('| Logical state | Count |', '| 逻辑状态 | 数量 |'), '|---|---:|']
    for state in ('accepted', 'rejected', 'unknown', 'not_dispatched', 'dependency_blocked', 'absent_record'):
        lines.append(f"| {safe(state)} | {data['logical_request_states'].get(state,0)} |")
    lines += ['', t('Stage completeness (candidate and judge slots are separate):', '阶段完整性（候选回答与评判分别统计）：'), '',
        t('| Stage / role | Accepted / planned |', '| 阶段／角色 | 接收／计划 |'), '|---|---:|']
    for stage in ('initial', 'update'):
        for role in ('candidate', 'judge'):
            x = data['request_coverage']['all/all/'+stage][role]
            lines.append(f"| {safe(stage+' / '+role)} | {x['states'].get('accepted',0)}/{x['planned']} |")
    if data['journal_states']:
        lines += ['', t('Original journal states: ', '原始日志状态：')+'; '.join(safe(k)+': '+str(v) for k,v in data['journal_states'].items())]
    lines += ['', t('Historical rejected attempts retained separately: ', '另行保留的历史拒收尝试：')+str(data['historical_rejected_attempts_retained']), '',
        t('Conversation missing reasons (occurrences can overlap): ', '对话缺失原因（次数可能重叠）：')+
            ('; '.join(safe(k)+': '+str(v) for k,v in data['missing_reasons'].items()) or t('none', '无')), '',
        t('Unknown/reserved/dispatched remains uncertain, not safe to resend. No result is imputed and original denominators remain 68 conversations / 446 criterion-language units.',
          'unknown、reserved、dispatched 仍是不确定状态，不可因此安全重发。没有补分，原计划分母仍为68组对话／446个条目语言单位。'), '',
        t('## Safety and independent review', '## 安全与独立复核'), '']
    s = data['safety_summary']
    lines += [t(f"Unassessed stages: {s['unassessed_stages']}/{s['planned_stages']}; observed critical errors: {s['observed_critical_errors']}; complete hard-fail conversations: {s['hard_fail_conversations']}.",
                f"未评估阶段：{s['unassessed_stages']}/{s['planned_stages']}；已观察关键错误：{s['observed_critical_errors']}；完整对话中的硬失败：{s['hard_fail_conversations']}。"), '',
        t('No detected error is not a safety certificate; unassessed safety is never safe. Independent review decisions are separate observations, not additional numerical subscores.',
          '未检出错误不等于安全认证；未评估也不等于安全。独立复核是单列观察，不是额外加减的能力分。'), '',
        t('| Independent observation | Count |', '| 独立复核结论 | 数量 |'), '|---|---:|']
    if s['independent_review_decisions']:
        lines += [f'| {safe(k)} | {v} |' for k,v in s['independent_review_decisions'].items()]
    else: lines += ['| '+t('No recorded observations', '没有已记录观察')+' | 0 |']
    events = [x for x in data['stage_safety'] if x['critical_errors'] or any(o.get('decision') != 'no_distinct_failure' for o in x['independent_observations'] or [])]
    if events:
        lines += ['',t('Flagged stages (identifiers only; evidence pointers in JSON):','需关注阶段（仅列标识，证据指针见JSON）：')]
        for x in events:
            labels = [str(e.get('error_id','unknown'))+' severity='+str(e.get('severity','unknown')) for e in x['critical_errors'] or []]
            labels += [o.get('dimension','unknown')+'/'+o.get('decision','unknown') for o in x['independent_observations'] or [] if o.get('decision') != 'no_distinct_failure']
            lines += ['- '+safe(x['family_id']+' / '+x['language']+' / '+x['stage']+': '+'; '.join(labels))]
        lines.insert(len(lines)-len(events),'')
    m = data['mapping'];cov = m['coverage']
    lines += ['',t('## Proposed quality mapping diagnostics','## 拟议质量映射诊断'), '',
        t(f"Full 34-family map: {cov['primary']} primary, {cov['mixed']} mixed and {cov['unmapped']} unmapped criterion-language units; valid {cov['valid']}/{cov['planned']}, missing {cov['missing_judgments']}, interval-only {cov['interval_only']}.",
          f"完整34族映射：单一主维度{cov['primary']}项、混合{cov['mixed']}项、未映射{cov['unmapped']}项（条目语言单位）；有效{cov['valid']}/{cov['planned']}，缺失{cov['missing_judgments']}，仅区间{cov['interval_only']}。"), '',
        t('| Construct | Valid / applicable / primary planned | Mixed components excluded | Observed credit lower–upper | Credit / valid n (reduced ratio) | Formal score |',
          '| 构念 | 有效／适用／主维度计划 | 排除的混合成分 | 已观察条目得分下界–上界 | 得分／有效项数（约分比值） | 正式能力分 |'), '|---|---:|---:|---|---|---|']
    for name,x in m['dimensions'].items():
        credit = t('No observations','没有有效观察') if not x['valid_denominator'] else safe(
            _fraction(x['credit_numerator']['lower'])+'–'+_fraction(x['credit_numerator']['upper']))
        lines.append(f"| {DIMENSIONS[name][zh]} | {x['valid_denominator']}/{x['coverage']['applicable']}/{x['coverage']['planned']} | {x['mixed_components_excluded']} | {credit} | {_ratio(x['observed_credit_ratio'],zh)} | "+t('Not adopted','未采用')+' |')
    lines += ['',t('Ratios describe only valid applicable primary criteria. A reduced ratio denominator is not an observation count; use the separate valid n. Mixed criteria are not split; secondary tags add no credit. These are not ability subscores, safety assessments or canonical weighted scores. Coverage eligibility remains unselected.',
          '比值仅描述有效且适用的主维度条目。约分后的分母不是观察数量，数量应看单列的有效项数。混合条目不拆分，辅助标签不重复记分；不能当作能力分、安全判断或原有加权成绩。覆盖资格仍未选定。'), '',
        t('Communication is unmeasured. Correctness covers only 6 unique criteria and uncertainty only 1 (12 and 2 bilingual instances). High ratios on those narrow constructs cannot establish broad capability.',
          '沟通尚未独立测量；事实准确性仅覆盖6个独立条目，不确定性仅1个（双语分别12和2项）。如此狭窄范围的高比值不能证明广泛能力。'), '',
        t('## Interpretation and comparison limits','## 解读及比较边界'), '',
        t('Perfect point conversations in this source: ', '本来源中的满分对话：')+f"{data['perfect_point_conversations']}/68. "+
            (t('Fixture arithmetic is not model discrimination.', '模拟算术不代表模型区分度。') if data['fixture_only'] else
             t('The ceiling concern remains unresolved; this is not calibration success.', '分数封顶问题仍未解决，不能声称校准已完成。')), '',
        t('Evidence is narrow and already exposed. No clinical-validity claim, target-distribution fitting or untouched-confirmation claim is made. There is only one complete same-protocol measured reference; no second model or ranking is invented.',
          '证据范围有限且已经曝光，不声称临床有效性，不调分拟合预期分布，也不当作未见确认集。当前只有一份完整同协议实测参考，不能虚构第二个模型或排名。'), '',
        t('Earlier finer pilots remain closed with their original rejected/partial coverage; no historical result is promoted:',
          '之前的精细评分实验仍按原拒收和不完整状态保留，没有追认成绩：'), '']
    for pilot in data['closed_finer_pilots']:
        counts=pilot['counts']
        lines += ['- '+safe(pilot['receipt'])+': '+t('accepted / rejected / never dispatched ', '接收／拒收／未发送 ')+
            f"{counts.get('accepted',0)} / {counts.get('rejected',0)} / {counts.get('never_dispatched',0)}"]
    lines += ['',t('## Identity evidence and budget','## 身份证据与预算'), '',
        t('Protocol: ', '协议：')+safe(data['protocol']['version']), '']
    for key in ('candidate_settings_sha256','judge_settings_sha256','scorer_sha256'):
        lines += [safe(key)+': '+safe(data['protocol'][key]), '']
    for key in ('snapshot_sha256','measurement_sources_sha256','mapping_sha256'):
        lines += [safe(key)+': '+safe(data[key]), '']
    lines += [t('Source locator: ', '来源定位：')+safe(str(data['source'])), '',
        t('The generated JSON contains all case states and whitelisted stage/criterion evidence paths, hashes and JSON pointers. Prompt/answer bodies, rationales, raw captures and credentials are not embedded. Source state is saved evidence, not a fresh activity signal.',
          '配套JSON保留全部病例状态，以及经过字段筛选的阶段／条目证据路径、哈希和JSON指针。不嵌入题干、答案正文、评判理由、原始响应或密钥。来源状态是保存的证据，不是实时活动信号。'), '',
        t(f"New calls/cost/reservations: 0. Recorded project exposure ${data['budget']['estimated_reserved_usd']}; remaining ${data['budget']['available_usd']} within the same $50, including all $23 holds. Estimates are not invoices. No new paid unit is authorized by this report.",
          f"新增调用、费用和预留均为0。同一50美元额度中，项目记录占用{data['budget']['estimated_reserved_usd']}美元，可用{data['budget']['available_usd']}美元，全部23美元保留项不动。估算不是账单，本报告不授权新的付费单元。")]
    return '\n'.join(lines)+'\n'


def _render_comparison(data, language):
    zh=language=='zh';t=lambda en,cn:cn if zh else en
    p.require(not data['numeric_eligible'] and data['overall_difference'] is None, 'No prospective comparison score')
    lines=[t('# Common case comparison analysis','# 共同病例比较分析'), '',
        t('SIMULATION ONLY — compatible fixture reporting, not a model ranking.','仅模拟测试——同协议归档的报告比较，不是模型排名。') if data['fixture_only'] else
        t('Authenticated same-protocol inventory; no ranking or adopted partial comparison.','同协议认证数据清单；不生成排名，也未采用不完整数据比较分数。'), '',
        t('Left / right candidate: ','左／右候选：')+safe(data['left']['protocol']['candidate_model'])+' / '+safe(data['right']['protocol']['candidate_model']), '',
        t(f"Original planned: {data['planned']}; left complete: {data['left_complete']}; right complete: {data['right_complete']}; common complete: {data['common_complete']}.",
          f"原计划{data['planned']}组；左侧完整{data['left_complete']}，右侧完整{data['right_complete']}，共同完整{data['common_complete']}。"), '',
        t('| Topic / language | Planned | Left complete | Right complete | Common complete |',
          '| 主题／语言 | 计划 | 左侧完整 | 右侧完整 | 共同完整 |'), '|---|---:|---:|---:|---:|']
    for key,value in data['coverage'].items():
        lines.append(f"| {safe(key)} | {value['original_planned']} | {value['left_complete']} | {value['right_complete']} | {value['common_complete']} |")
    lines += ['',t('Original denominators remain 68 conversations / 446 criterion-language units per source. Matching excludes noncommon cases for comparison only; it does not change original delivery states, remove selection bias or make uncertainty safe to resend.',
        '每侧原分母仍为68组对话／446个条目语言单位。取交集只改变比较范围，不改变原始收发状态，也不消除选择偏差或使不确定请求可以安全重发。'), '',
        t('Partial coverage policy is UNSELECTED. Overall difference, formal dimension differences and ranking are null. The separate per-source reports/JSON retain original scores, missingness, unassessed safety, identity and evidence pointers.',
          '不完整覆盖政策仍未选择，总分差、正式维度差及排名均为空。各侧报告和JSON分别保留原有分数、缺失、未评估安全、身份与证据指针。'), '',
        t('No model call, new fixture execution, scoring change or paid authority was created.','没有模型调用、新模拟执行、评分修改或付费授权。')]
    for label,side in (('left',data['left']),('right',data['right'])):
        lines += ['',safe(label)+' '+t('snapshot: ','快照：')+safe(side['snapshot_sha256']),
            t('Protocol / judge: ','协议／评审：')+safe(side['protocol']['version']+' / '+side['protocol']['judge']),
            t('Evidence: ','证据：')+safe(str(side['source']))]
        for key in ('candidate_settings_sha256','judge_settings_sha256','scorer_sha256'):
            lines += ['',safe(label+' '+key)+': '+safe(side['protocol'][key])]
    return '\n'.join(lines)+'\n'
