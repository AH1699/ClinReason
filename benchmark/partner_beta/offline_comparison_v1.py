"""Receipt-authenticated comparison of three existing inert archives only.

No controller/enrollment/dispatch route. The fixed catalogue obtains each
independent receipt hash from the prior verified delivery, not a fresh file hash.
Reuses immutable archived replay and the unchanged common-subset arithmetic.
"""
from copy import deepcopy
from fractions import Fraction

from . import offline_operator_v1 as saved

p = saved.p
g = saved.g
VERSION = 'durable-offline-comparison-v1'
PARENT = 'data/audit/offline_operator_v1_verified.json'
PARENT_SHA = '09df5fe0ea3a8cc78674e4d7de36696a62dba9a1b83604444eee005e4ec29ac3'
ALIASES = ('complete', 'unknown', 'interval')
SELF = 'benchmark/partner_beta/offline_comparison_v1.py'


def parent():
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Saved delivery receipt changed')
    value = p.read(p.ROOT/PARENT)
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Receipt changed during read')
    for name, digest in value['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/name) == digest, 'Preserved operator/evidence changed: '+name)
    return value


def preservation():
    value = parent(); before = saved.preservation()
    p.require(before['files'] == value['inherited_protected_sha256']
              and before['ledgers'] == value['actual_ledger_inventory_sha256']
              and before['cost'] == value['cost'], 'Historical files or actual budget changed')
    packages = {f: digest for files in value['fixture_artifact_sha256'].values() for f, digest in files.items()}
    files = {**before['files'], **value['artifact_sha256'], **packages, PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/f) == digest for f, digest in files.items()), 'Saved archive package changed')
    return {**before, 'files': files, 'fixture_files': packages, 'prior_tests': deepcopy(value['tests'])}


def load(alias, receipt_sha256=None):
    # Reject arbitrary paths, older/partial packages and real models before I/O.
    p.require(alias in ALIASES, 'Only the existing complete, unknown and interval archives are admitted')
    delivery = parent(); name = 'acceptance-v1-'+alias; folder = saved.directory(name)
    pins = delivery['fixture_artifact_sha256'][name]
    rel = str((folder/'receipt.json').relative_to(p.ROOT)); expected = pins[rel]
    p.require(receipt_sha256 is None or receipt_sha256 == expected, 'Receipt differs from the independently pinned delivery')
    p.require(all(p.digest(p.ROOT/f) == digest for f, digest in pins.items()), 'Pinned saved package changed')
    value = saved.report(name, expected)  # Existing immutable, no-runtime replay.
    record = p.read(folder/'registration.json')
    protocol = record['policy_binding']['protocol']; adapter = record['manifest']['config']['adapter']
    p.require(record['fixture_only'] is True and value['fixture_only'] is True and not value['measured_model_scores']
              and value['closed_verified'] is True and not value['runtime_reenrolled']
              and value['run_id'] == record['unit_id'] == 'offline-'+name, 'Exact closed fixture identity required')
    p.require(adapter['model'] == protocol['candidate_model'] == 'fixture-generic-'+name
              and value['canonical_scorecard']['candidate'] == protocol['candidate_model']
              and value['canonical_scorecard']['judge'] == protocol['judge'], 'Candidate/judge identity differs')
    p.require(record['policy_binding'] == g.plan_binding(record['unit_id'], record['manifest'])
              and record['stage_origins'] == g.stage_origins(record), 'Original policy/plan/source/settings differ')
    p.require(value['binding_sha256'] == p.sha(record['policy_binding'])
              and value['policy_sha256'] == g.policy.POLICY_SHA256
              and value['policy_applies_only_to_this_new_fixture'] is True, 'Unbound/old reporting policy')
    p.require(all(p.digest(p.ROOT/f) == digest for f, digest in pins.items()) and parent() == delivery,
              'Saved archive changed during load')
    references = {}
    for key, file in (('receipt', 'receipt.json'), ('registration', 'registration.json'), ('analysis', 'analysis.json')):
        path = str((folder/file).relative_to(p.ROOT))
        references[key] = {'path': path, 'file_sha256': pins[path]}
    return {'alias': alias, 'source': references, 'record': record, 'report': value,
            'record_json_sha256': p.sha(record), 'report_json_sha256': p.sha(value)}


def _compatible(left_record, right_record):
    """Same strict fictional-model rule as generic_coverage_v1.compare_fixtures.

    Different candidate names are comparison subjects, never an exemption for
    changed settings/judge/scorer. No real-model compatibility inference.
    """
    a, b = left_record['policy_binding'], right_record['policy_binding']
    for key in ('original_plan', 'original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256', 'config', 'policy_sha256'):
        p.require(a[key] == b[key], 'Exact comparison scope/source/policy mismatch: '+key)
    p.require(a['policy_sha256'] == g.policy.POLICY_SHA256
              and a['config'] == g.policy.config_for(a['original_plan']), 'Only the adopted future per-group floors')
    for key in g.policy.m.PROTOCOL_FIELDS - {'candidate_model'}:
        p.require(a['protocol'][key] == b['protocol'][key], 'Strict candidate-settings/judge/scorer mismatch: '+key)
    adapters = [deepcopy(r['manifest']['config']['adapter']) for r in (left_record, right_record)]
    for record, adapter in zip((left_record, right_record), adapters):
        protocol = record['policy_binding']['protocol']
        model = adapter.pop('model')
        p.require(model == protocol['candidate_model'] and model.startswith('fixture-generic-')
                  and adapter['endpoint'] is None and adapter['credentials_env'] is None
                  and p.sha(adapter) == protocol['candidate_settings_sha256'], 'Actual adapter/protocol identity differs')
    p.require(adapters[0] == adapters[1], 'Actual candidate settings differ')
    p.require(left_record['implementation_sha256'] == right_record['implementation_sha256'] == g.sources(),
              'Implementation/source identity differs')
    return {'compatible_fixture_protocol': True, 'candidate_names_may_differ': True,
            'candidate_settings_exactly_equal': True, 'original_plan_and_sources_exactly_equal': True,
            'judge_and_scorer_exactly_equal': True, 'policy_exactly_equal': True,
            'real_model_compatibility_verified': False}


def _compose(left, right):
    # Internal composition only. The public function below always authenticates
    # both fixed archives; caller JSON is never a public input/enrollment.
    for side in (left, right):
        p.require(side['record_json_sha256'] == p.sha(side['record'])
                  and side['report_json_sha256'] == p.sha(side['report']), 'Loaded record changed before comparison')
    p.require(left['alias'] != right['alias'] and left['report']['run_id'] != right['report']['run_id']
              and left['source']['receipt'] != right['source']['receipt'], 'Two distinct saved fixture runs required')
    compatibility = _compatible(left['record'], right['record'])
    lr, rr = left['report'], right['report']; binding = left['record']['policy_binding']
    p.require(lr['current_project_budget'] == rr['current_project_budget'], 'Current budget views differ')
    # This preserves original floors; selected-out rows in this common view are
    # not substituted for the original missing/unknown inventory retained below.
    common = g.common_subset(lr['aggregation']['units'], rr['aggregation']['units'], binding['config'])
    common_ids = [[a['family_id'], a['language']] for a, b in zip(lr['aggregation']['units'], rr['aggregation']['units'])
                  if a['complete'] and b['complete']]
    originals = {}
    identities = {}
    for label, side in (('left', left), ('right', right)):
        report = side['report']; record = side['record']
        originals[label] = {key: deepcopy(report[key]) for key in
            ('aggregation', 'missing_reasons', 'request_states', 'logical_states', 'request_coverage', 'request_outcomes',
             'stage_safety', 'canonical_scorecard', 'criterion_diagnostic', 'terminal_reason', 'dispatches', 'planned_requests')}
        identities[label] = {'alias': side['alias'], 'run_id': report['run_id'], 'source': deepcopy(side['source']),
            'protocol': deepcopy(record['policy_binding']['protocol']),
            'candidate_settings': deepcopy(record['manifest']['config']['adapter']),
            'policy_binding_sha256': p.sha(record['policy_binding']), 'record_json_sha256': side['record_json_sha256']}
    value = {'version': VERSION, 'fixture_only': True, 'measured_model_scores': False,
        'parent': {'path': PARENT, 'sha256': PARENT_SHA}, 'identity': identities, 'compatibility': compatibility,
        'policy_sha256': g.policy.POLICY_SHA256, 'original_plan_sha256': binding['original_plan_sha256'],
        'measurement_sources_sha256': binding['measurement_sources_sha256'], 'mapping_sha256': binding['mapping_sha256'],
        'original': originals, 'common': common, 'common_ids': common_ids,
        'left_unmatched_complete': lr['aggregation']['complete']-len(common_ids),
        'right_unmatched_complete': rr['aggregation']['complete']-len(common_ids),
        'selection_is_not_new_delivery_failure': True, 'missing_is_not_zero': True,
        'interval_midpoints_used': False, 'ranking': None, 'formal_quality_dimension_scores': None,
        'clinical_validation': False, 'historical_regrade': False, 'new_policy_adoption': False,
        'current_project_budget': deepcopy(lr['current_project_budget']),
        'historical_simulation_accounting_is_not_current_budget': True,
        'new_provider_calls': 0, 'new_fixture_dispatches': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'runtime_reenrolled': False,
        'saved_state_proves_liveness': False, 'automatic_successor': False}
    p.require(len(common_ids) == common['common_complete'], 'Common denominator differs')
    value['display_sha256'] = p.sha(value)
    return value


def compare(left='complete', right='interval', *, left_receipt_sha256=None, right_receipt_sha256=None):
    p.require(left in ALIASES and right in ALIASES and left != right, 'Choose two different existing saved aliases')
    a = load(left, left_receipt_sha256); b = load(right, right_receipt_sha256)
    result = _compose(a, b)
    # Replay already checked sources before/after; pin both packages once more
    # across the paired operation so a change between loads cannot be hidden.
    proof = parent()
    for alias in (left, right):
        for file, digest in proof['fixture_artifact_sha256']['acceptance-v1-'+alias].items():
            p.require(p.digest(p.ROOT/file) == digest, 'Source archive changed during paired comparison')
    return result


def _number(value):
    n = Fraction(int(value['numerator']), int(value['denominator']))
    return str(n.numerator) if n.denominator == 1 else str(n.numerator)+'/'+str(n.denominator)


def _value(value, zh=False):
    if value is None: return '不出分' if zh else 'withheld'
    if value['point_exact'] is not None: return _number(value['point_exact'])
    return '['+_number(value['lower_exact'])+', '+_number(value['upper_exact'])+']'


def _stored(score, zh=False):
    if score is None: return '缺失' if zh else 'missing'
    return str(score['point_score']) if score['point_score'] is not None else str(score['criterion_score_interval'])


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION and value['fixture_only'] is True
              and value['display_sha256'] == p.sha({k: v for k, v in value.items() if k != 'display_sha256'}), 'Changed comparison or language')
    zh = language == 'zh'; t = lambda en, cn: cn if zh else en; safe = saved.safe
    common = value['common']; original = value['original']; identity = value['identity']
    lines = [t('# Saved fixture comparison — not measured model performance', '# 保存归档的对比——不是模型实测比较'), '',
        t('Both independent receipt hashes and original policy/plan/settings/source/judge/scorer identities were authenticated using the existing immutable archive reader. No controller, fixture or provider request was executed.',
          '两份归档分别按封存凭据核验，再检查原计划、覆盖规则、模型参数、来源、裁判及评分器。核验使用现有只读归档流程，没有运行控制器，也没有发送模拟或真实模型请求。'), '',
        t('Compatibility applies only to these fictional fixtures with identical non-model settings. It does not establish real-provider/model compatibility or an independent model ranking.',
          '兼容结论仅适用于这些除虚构模型名称外参数完全相同的测试材料，不能据此认定真实服务商／模型兼容，也不是独立模型排名。'), '']
    for side, label in (('left', t('Left', '左侧')), ('right', t('Right', '右侧'))):
        info = identity[side]; agg = original[side]['aggregation']
        lines += [label+': '+safe(info['alias'])+' · '+safe(info['protocol']['candidate_model']),
                  t('Receipt: ', '归档凭据：')+'`'+info['source']['receipt']['file_sha256']+'`',
                  t('Original complete/planned: ', '原完整／计划对话：')+str(agg['complete'])+'/'+str(agg['planned'])+
                  t('; missing ', '；缺失')+str(agg['missing'])+'.', '']
    lines += [t('Common complete conversations: ', '共同完整对话：')+str(common['common_complete'])+'/'+str(common['planned'])+'.',
              t('Unmatched complete conversations (left/right): ', '已完成但不在共同集（左／右）：')+
              str(value['left_unmatched_complete'])+'/'+str(value['right_unmatched_complete'])+'.',
              t('Common-subset overall difference (left minus right): ', '共同集总分差（左减右）：')+_value(common['overall_difference'], zh), '',
              t('## Original floors and common coverage', '## 原计划门槛与共同覆盖'), '',
              t('| Topic | Language | Original plan | Minimum | Left complete | Right complete | Common complete |',
                '| 主题 | 语言 | 原计划 | 最低完整数 | 左侧完整 | 右侧完整 | 共同完整 |'), '|---|---|---:|---:|---:|---:|---:|']
    for cat in g.policy.m.CATEGORIES:
        for lang in g.policy.m.LANGUAGES:
            a = original['left']['aggregation']['categories'][cat]['languages'][lang]
            b = original['right']['aggregation']['categories'][cat]['languages'][lang]
            c = common['left']['categories'][cat]['languages'][lang]
            lines.append('| '+saved.TOPICS[cat][zh]+' | '+lang+' | '+str(c['planned'])+' | '+str(c['minimum'])+
                         ' | '+str(a['complete'])+' | '+str(b['complete'])+' | '+str(c['complete'])+' |')
    lines += ['', t('| Common-subset topic | Left score | Right score | Difference |',
                    '| 共同集主题 | 左侧分数 | 右侧分数 | 差值 |'), '|---|---|---|---|']
    for cat in g.policy.m.CATEGORIES:
        lines.append('| '+saved.TOPICS[cat][zh]+' | '+_value(common['left']['categories'][cat]['value'], zh)+' | '+
                     _value(common['right']['categories'][cat]['value'], zh)+' | '+_value(common['category_differences'][cat], zh)+' |')
    lines += ['', t('Floors remain ceil(9*N/10) for EACH original topic/language group. No global-completion shortcut or reduced denominator. Insufficient common coverage withholds aggregate scores/differences; visible stored case scores do not override that gate. Bounds are preserved without midpoints or zero filling.',
        '每个原主题／语言组仍按原计划向上取整90%检查；不能用全体完成率替代，也不能因为只剩共同病例就缩小分母。共同覆盖不足时，汇总分和差值不显示；下面展示的原对话分数不会绕过门槛。区间保留，不取中点，不把缺失填零。'), '',
        t('## Case evidence: original states are retained', '## 对话明细：保留原始状态'), '',
        t('| Family | Language | In common set | Left stored score | Right stored score | Left original missing reasons | Right original missing reasons |',
          '| 病例族 | 语言 | 共同完整 | 左侧原分数 | 右侧原分数 | 左侧原缺失原因 | 右侧原缺失原因 |'), '|---|---|---|---|---|---|---|']
    for a, b in zip(original['left']['aggregation']['units'], original['right']['aggregation']['units']):
        lines.append('| '+safe(a['family_id'])+' | '+a['language']+' | '+str(a['complete'] and b['complete'])+' | '+
                     _stored(a['score'], zh)+' | '+_stored(b['score'], zh)+' | '+safe(', '.join(a['reasons']))+' | '+safe(', '.join(b['reasons']))+' |')
    lines += ['', t('Not in the common set is a selection reason, not a newly inferred delivery failure. Original unknown/rejected/unattempted/dependency states, stage-safety evidence, request pointers and canonical scorecards remain separate in JSON. Missing safety review is not proof of safety. Topic scores are not new formal ability-dimension scores.',
        '未进入共同集是筛选原因，不是新增的请求失败。JSON另保留原不明／拒绝／未发送／依赖缺失状态、各阶段安全记录、请求证据位置和原分数表。没有安全评估不等于安全；主题分数也不是新设的正式能力维度分。'), '',
        t('## Provenance and cost', '## 来源与费用'), '',
        t('Original plan SHA-256: ', '原计划SHA-256：')+'`'+value['original_plan_sha256']+'`',
        t('Coverage policy SHA-256: ', '覆盖规则SHA-256：')+'`'+value['policy_sha256']+'`']
    for side in ('left', 'right'):
        ref = identity[side]['source']['analysis']
        lines += ['`'+ref['path']+'` · `'+ref['file_sha256']+'`']
    cost = value['current_project_budget']
    lines += ['', t('New provider/fixture dispatches, costs, reservations and releases: zero. Current estimated/reserved project exposure $',
                     '新增真实／模拟发送、费用、预留和释放均为零。当前项目估算及预留占用$')+
              cost['estimated_reserved_total_usd']+t('; remaining $', '；剩余$')+cost['remaining_usd']+'.',
              t('All holds, including the original $5, remain counted once. These are not invoices; archived simulation accounting is not current headroom. No historical regrade, clinical-validity claim, ranking or automatic successor.',
                '原5美元及所有保留项仍各计一次。这不是发票，历史模拟账务也不是现在的可用预算。没有回改旧分数，没有临床有效性或排名结论，也不自动启动下一项工作。')]
    return '\n'.join(lines)+'\n'
