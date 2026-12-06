"""One offline beta entry: saved scores, examples and local submission checks.

No provider, credential reader, runner or ledger writer is called here.
The submission preview lazily reuses frozen scoring code, never its API paths.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from scripts import beta_saved_scores_v1 as scores
from benchmark.partner_beta import item_diagnostics, criterion_trace, evidence_report

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE='reports/offline_component_contrasts_v1/report.json'
EXAMPLE_SHA='76f1159103df1ca2be9b0d43937e3d78138da21fd95be9c0ccb2d95051e26f8d'
FIDELITY_EXAMPLE='reports/source_fidelity_offline_example/example.json'
FIDELITY_EXAMPLE_SHA='b28a878cda136c410d98258bc80713dc139166e7b7e0edaae9d47398927da04e'
CLOSEOUT='data/audit/accepted_review_v1_closeout.json'
CLOSEOUT_SHA='bfbe0187b99d3982fbfcccefb9fcd5594de5225b3975f053d6142e2aeee53321'
# Keep the original constants for historical runtime provenance. New native
# status evidence is optional in older portable packages, never a send permit.
CANONICAL_CLOSEOUT='data/audit/canonical_medsafe025_closeout.json'
CANONICAL_CLOSEOUT_SHA='1a82808093cf03f4286eb1b2c0b0dbf52894735ee86b835f44b7da481a89575c'
EXPOSURE_CLOSEOUT='data/audit/exposure_observation_closeout.json'
EXPOSURE_CLOSEOUT_SHA='fbac6399527989d7a1b195abcbc89a44ad78acde120fcc4871d7b7caa1f6dda4'
TEXT_CLOSEOUT='data/audit/four_text_reviews_closeout.json'
TEXT_CLOSEOUT_SHA='38809f9af3f56ca99d96e5349f31ac0881f2fe7a55db6081e222edb97deb7cc1'
CALIBRATION_STOP='data/audit/fresh_calibration_activation_stop.json'
CALIBRATION_STOP_SHA='f4e6e5d3dfc60936d59dd6a63d21be4aef662b9aabd0d5d5ec3ea318d0e09bab'
CALIBRATION_CLOSEOUT='data/audit/calibration_corrected_closeout.json'
CALIBRATION_CLOSEOUT_SHA='17c3f958403cbcdd9996420c03a71888966584c144fcb7065554f41755fa257e'
# Repeatable, portable behavior only. Native transaction/replay and sealed
# historical acceptance suites are intentionally NOT discovered here.
PORTABLE_TEST_MODULES = (
    'tests.test_beta_workflow', 'tests.test_evidence_report', 'tests.test_submission_preview',
    'tests.test_submission_details', 'tests.test_offline_bundle',
    'tests.test_category_comparisons', 'tests.test_paired_ceilings',
    'tests.test_submission_report',
    'tests.test_submission_coverage',
    'tests.test_model_report',
    'tests.test_submission_comparison',
    'tests.test_interpretation_calibration',
    'tests.test_offline_scoring_examples',
    'tests.test_reliability_report',
    'tests.test_grading_resolution',
)


def run_checks():
    """One explicit portable test lane; missing modules/errors/skips fail."""
    from contextlib import ExitStack
    import unittest
    from unittest.mock import patch
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'sqlite3.connect'):
            stack.enter_context(patch(name, side_effect=AssertionError('Portable checks are offline')))
        suite = unittest.defaultTestLoader.loadTestsFromNames(PORTABLE_TEST_MODULES)
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
    issues = {'failures': [t.id() for t, _ in result.failures],
              'errors': [t.id() for t, _ in result.errors],
              'skipped': [t.id() for t, _ in result.skipped],
              'expected_failures': [t.id() for t, _ in result.expectedFailures],
              'unexpected_successes': [t.id() for t in result.unexpectedSuccesses]}
    return {'suite': 'maintained-portable-beta', 'modules': list(PORTABLE_TEST_MODULES),
            'tests_run': result.testsRun, **issues,
            'success': result.testsRun > 0 and result.wasSuccessful() and not any(issues.values()),
            'native_transaction_tests_included': False, 'sealed_acceptance_tests_included': False,
            'provider_calls_authorized': False, 'fresh_financial_verification': False}


def checked(path,want):
    raw=(ROOT/path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=want:raise ValueError('Saved source hash mismatch: '+path)
    return json.loads(raw)


def example_details(value, language='en'):
    """Display saved authored annotations, never infer observations or scores."""
    if language not in ('en', 'zh-Hans'): raise ValueError('Unsupported example language')
    zh = language == 'zh-Hans'
    states = {
        'supported_text': ('supporting text', '有支持文本'),
        'not_observed': ('not observed in reviewed answer', '完整审阅后未见'),
        'opposing_text': ('opposing text', '有相反文本'),
        'conflicting_text': ('conflicting text', '文本相互矛盾'),
        'not_reviewed': ('not reviewed', '尚未审阅'),
        'unclear': ('unclear', '无法明确判断'),
        'incomplete_answer': ('incomplete answer capture', '回答采集不完整'),
        'missing_answer': ('missing answer', '缺少回答'),
        'missing_review': ('missing review', '缺少评审'),
    }
    names = ('complete_text', 'hypothesis_and_direct', 'direct_and_limit', 'hypothesis_only',
             'opposing_text', 'conflict', 'partial_review', 'unclear_review',
             'incomplete_capture', 'missing_answer', 'missing_review')
    components = ('hypothesis', 'direct_measurement', 'calculated_value_limit')
    examples = {e['id']: e for e in value['contrasts']['examples']}
    lines = [('# 离线示例：先区分观察到什么，再讨论如何计分' if zh else
              '# Offline example: separate observations before scoring'), '',
             ('以下是已保存的人工编写示例与标注，不是模型测试成绩，也不是医疗建议。'
              '未获临床／语义验证；不会调用服务商、给观察项打分或改变历史分数。' if zh else
              'Saved self-authored examples and annotations, not measured model results or medical advice. '
              'No clinical/semantic validation, provider calls, component scoring or historical regrading.'), '',
             '| 示例 ID | 病因假设 | 直接测量 | 计算值的局限 |' if zh else
             '| Example ID | Hypothesis | Direct measurement | Calculated-value limitation |', '|---|---|---|---|']
    for name in names:
        item = examples[language + '/' + name]
        observed = {c['component_id']: c['state'] for c in item['observed_components']['components']}
        if set(observed) != set(components) or any(s not in states for s in observed.values()):
            raise ValueError('Unsupported saved component/state; do not invent a display mapping')
        lines.append('| ' + name + ' | ' + ' | '.join(states[observed[c]][int(zh)] for c in components) + ' |')
    lines += ['', ('两个示例都有两项支持文本，但涵盖的作用不同，不能据此认定质量相同：' if zh else
                  'Both examples below contain two supported components, but cover different functions; equal counts do not establish equal quality:'), '']
    for name in ('hypothesis_and_direct', 'direct_and_limit'):
        text = examples[language + '/' + name]['input']['answer']['text']
        lines += ['- ' + name + ': ' + text, '']
    lines += [('“未见”只表示在完整回答、完整审阅的前提下未观察到；缺少回答、缺少评审、'
               '未审阅、含糊或采集不完整都不能当成遗漏或零分。各项权重、严重程度与最终分数仍未在此定义。'
               '用 --json 查看全部 24 个示例、14 组对照和原文证据位置。' if zh else
               '“Not observed” requires a complete answer and whole-answer review. Missing answers/reviews, '
               'unreviewed, unclear or incomplete capture are not omissions or zero scores. '
               'Weights, severity and a final score are not defined here. '
               'Use --json for all 24 examples, 14 contrasts and exact evidence spans.')]
    return '\n'.join(lines)


def fidelity_details(value, language='en'):
    """Display authored fixture evidence; never infer sends or create a grade."""
    zh = language == 'zh-Hans'
    lines = [('# 原文一致性：引用、判断和重复一致性分开看' if zh else
              '# Source fidelity: quotes, truth and repeat consistency'), '',
             ('人工编写的离线示例，评审回复也是示例；没有调用模型，不是测试成绩。'
              '记录为首次137、复查139；对照回答把复查值写成137。' if zh else
              'Authored offline illustrations, including imagined reviewer responses; no model calls or measured scores. '
              'The source records 137 then 139; the contrast answer incorrectly repeats 137.'), '',
             '| 示例 | 提供的记录数 | 精确引用 | 符合记录中的事实 | 重复一致性 |' if zh else
             '| Illustration | Supplied records | Exact quotes | Matches supplied facts | Repeat consistency |',
             '|---|---:|---|---|---|']
    labels = {'faithful_and_correct': ('Faithful and correct', '忠实回答，判断正确'),
              'valid_quote_but_wrong_status': ('Valid quote, wrong judgment', '引用真实，判断错误'),
              'same_answer_disagreement': ('Same answer, conflicting judgments', '同一回答，两次判断相反'),
              'unresolved': ('Unresolved judgment', '无法判断'), 'missing': ('Missing review', '缺少评审')}
    for name, label in labels.items():
        item = value['examples'][name]
        obs = [o for o in item['observations'] if o['state'] != 'not_supplied']
        empty = '缺少' if zh else 'missing'
        quote = ' / '.join(('有效' if zh else 'valid') if o['quote_format_valid'] else empty for o in obs) or empty
        fact = ' / '.join(('是' if zh else 'yes') if o['matches_supplied_facts'] is True else
                          ('否' if zh else 'no') if o['matches_supplied_facts'] is False else
                          ('未决' if zh else 'unresolved') for o in obs) or empty
        checks = [check for stratum in item['strata']
                  for check in stratum['within_condition_consistent'].values() if check is not None]
        repeat = ' / '.join(('一致' if zh else 'agrees') if check else
                            ('不一致' if zh else 'disagrees') for check in checks)
        repeat = repeat or ('证据不足' if zh else 'unassessable')
        lines.append(f'| {label[int(zh)]} | {len(obs)} | {quote} | {fact} | {repeat} |')
    lines += ['', ('引用真实不代表判断正确；两次判断一致也可能都错。缺少或未决不补成零分。'
                   '这五个小示例都没有提供完整16项，因此保留证据不足。发送次数未知，'
                   '不能由提供的记录数推算；总体和分类成绩均为空。用 --json 查看全部计划位置。' if zh else
                   'Valid quotes do not establish a correct judgment, and repeated agreement can still be wrong. '
                   'Missing and unresolved results are not zero scores. Each illustration supplies fewer than the '
                   '16 planned observations and remains inconclusive. Delivery counts are unknown, not inferred '
                   'from supplied records; overall and category grades remain null. Use --json for all planned positions.')]
    return '\n'.join(lines)


def status():
    saved=scores.build();closeout=checked(CLOSEOUT,CLOSEOUT_SHA);budget=closeout['allowance']
    latest=checked(CANONICAL_CLOSEOUT,CANONICAL_CLOSEOUT_SHA) if (ROOT/CANONICAL_CLOSEOUT).exists() else None
    financial=latest or closeout
    if latest:
        if not latest['closed_verified'] or latest['execution']['dispatches']!=4:
            raise ValueError('Canonical closeout is not the verified bounded run')
        budget=latest['allowance']
    exposure=checked(EXPOSURE_CLOSEOUT,EXPOSURE_CLOSEOUT_SHA) if (ROOT/EXPOSURE_CLOSEOUT).exists() else None
    if exposure:
        if not exposure['closed_verified'] or exposure['execution']['request_states']!={'unknown':1} or exposure['execution']['observed_http_dispatches']!=0:
            raise ValueError('Exposure closeout is not the preserved closed-uncertain unit')
        financial=exposure;budget=exposure['allowance']
    text_reviews=checked(TEXT_CLOSEOUT,TEXT_CLOSEOUT_SHA) if (ROOT/TEXT_CLOSEOUT).exists() else None
    if text_reviews:
        if not text_reviews['closed_verified'] or text_reviews['execution']['planned']!=4:
            raise ValueError('Text reviews are not the verified bounded four-review closure')
        financial=text_reviews;budget=text_reviews['allowance']
    calibration=checked(CALIBRATION_CLOSEOUT,CALIBRATION_CLOSEOUT_SHA) if (ROOT/CALIBRATION_CLOSEOUT).exists() else None
    if calibration:
        if not calibration['closed_verified'] or not calibration['independent_read_only_replay']:
            raise ValueError('Calibration closeout lacks independent closed verification')
        financial=calibration;budget=calibration['allowance']
    ledger=ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite'
    matches=ledger.is_file() and hashlib.sha256(ledger.read_bytes()).hexdigest()==financial['actual_ledger_sha256_before_and_after']
    value={'offline_beta':True,'partner_api_required':False,'partner_live_integration_performed':False,
        'historical_scores':saved['historical'],'missing_scores':saved['missing_scores'],
        'latest_bounded_review':{'planned':1,'dispatches':closeout['execution']['dispatches'],
            'states':closeout['execution']['request_states'],'determinate':closeout['execution']['review_coverage']['determinate'],
            'canonical_score':None,'old_unit_backfilled':False},
        'budget':{'recorded_at':financial['verified_at'],'estimated_reserved_usd':budget['new_estimated_reserved_usd'],
            'available_usd':budget['new_remaining_usd'],'additional_allowance_usd':budget['new_allowance_usd'],
            'local_ledger_matches_closed_snapshot':matches,'fresh_admission_check':False,'invoice_verified':False,
            'new_financial_uncertainty':budget.get('new_financial_uncertainty',False),
            'interpretation':'Latest verified closed snapshot; not spending authority. No live/account check.'},
        'links':{'scores':scores.SOURCE,'example':EXAMPLE,'criterion_trace':criterion_trace.SOURCE,
                 'review_closeout':CLOSEOUT,'workflow':'docs/BETA_WORKFLOW.md'},
        'ranking':None,'missing_is_zero':False,'provider_calls':0}
    if latest:
        value['latest_bounded_conversation']={
            'run_id':latest['run_id'],'task':latest['task'],'planned':latest['execution']['planned'],
            'dispatches':latest['execution']['dispatches'],'states':latest['execution']['request_states'],
            'missing':latest['execution']['missing'],'score':latest['score'],'cost':latest['cost'],
            'historical_scores_changed':False,'included_in_historical_category_means':False}
        value['links']['canonical_closeout']=CANONICAL_CLOSEOUT
    if exposure:
        value['latest_exposure_observation']={
            'run_id':exposure['run_id'],'task':exposure['task'],'execution':exposure['execution'],
            'observations':exposure['observations'],'cost':exposure['cost'],
            'retry_allowed':False,'original_epoch_guard_blocks_unbound_admission':True,
            'included_in_historical_category_means':False}
        value['links']['exposure_closeout']=EXPOSURE_CLOSEOUT
    if text_reviews:
        value['latest_text_reviews']={'execution':text_reviews['execution'],'reviewer':text_reviews['reviewer'],
            'canonical_score':None,'category_scores':None,'clinical_validation':False,
            'included_in_historical_category_means':False,'retry_allowed':False}
        value['links']['text_reviews']=TEXT_CLOSEOUT
    if (ROOT/CALIBRATION_STOP).exists():
        stopped=checked(CALIBRATION_STOP,CALIBRATION_STOP_SHA)
        if not stopped['read_only_audit_verified'] or stopped['native_closed_run_verified'] or stopped['dispatched_requests']!=0:
            raise ValueError('Calibration stop is not the preserved pre-admission failure')
        value['latest_calibration_attempt']={k:stopped[k] for k in (
            'outcome','planned_requests','admitted_units','dispatched_requests','not_dispatched',
            'complete_answers','planned_answers','determinate_reviews','planned_reviews',
            'native_closed_run_verified','new_provider_cost_estimate_usd','new_reservation_usd','next_step')}
        value['links']['calibration_stop']=CALIBRATION_STOP
    if calibration:
        value['latest_calibration_run']={k:calibration[k] for k in (
            'run_id','execution','diagnosis','evidence_exit','cost','canonical_score','category_scores',
            'overall_score','clinical_validation','historical_scores_changed','missing_is_zero','next_step')}
        value['links']['calibration_closeout']=CALIBRATION_CLOSEOUT
    return value


def submission_details(value,language='en',family=None):
    """Explain existing preview fields only; never grade, repair or filter scope."""
    if language not in ('en','zh-Hans'):raise ValueError('Unsupported submission display language')
    zh=language=='zh-Hans';cells=value['cells'];coverage=value.get('coverage_preview')
    if family is not None and family not in {c['family_id'] for c in cells}:
        raise ValueError('Unknown family for display; use an exact family ID from submission-template')
    selected=[c for c in cells if family is None or c['family_id']==family]
    missing=[c for c in selected if c['score'] is None]
    reasons=Counter(reason for c in missing for reason in set(c['reasons']))
    descriptions={
        'absent_record_delivery_not_inferred':(
            'No local record supplied; delivery is not known. Locate an existing matching record, if available; this is not permission to send.',
            '本地未提交该对话，不能据此判断是否发送过。若已有匹配记录，可查找原件；这里不授权发送。'),
        'missing':('Material declared missing. Locate existing matching saved material; do not substitute a score or fabricate an answer.',
                   '提交者标为缺失。只能查找已有匹配材料，不能填分或编造回答。'),
        'not_dispatched':('Submitter declares not dispatched; not independently verified. No automatic send or eligibility follows.',
                          '提交者声明未发送，尚未独立核实；不因此自动发送，也不构成调用资格。'),
        'rejected':('Declared rejected material is unusable. Preserve the state; no repair, replacement or retry of historical requests.',
                    '声明为拒收的材料不可用于出分。保留该状态，不修复、替换或重试历史请求。'),
        'unknown':('Declared outcome is unresolved. Preserve the uncertainty; do not resend or treat it as absent.',
                   '声明的结果尚不确定。保留不确定状态，不能当成未发生，也不能重发。'),
        'invalid_contract':('Supplied local judgment failed structure/evidence checks. Inspect its original stage packet/schema; do not relabel or repair historical rejected/uncertain results.',
                            '本地提供的评审未通过格式或引用检查。请对照该阶段原始 packet/schema；不据此重标或修复历史拒收／未知结果。'),
        'uncheckable_missing_answer_context':('Judgment cannot be checked without matching current/prior answer context. Use only existing complete visible answers; no placeholders or cross-condition splicing.',
                                             '缺少匹配的当前／前序回答，评审无法核验。只能使用已保存的完整可见回答；不能填占位文本或拼接不同条件。')}
    lines=[('## 缺分与覆盖率门槛' if zh else '## Missing scores and coverage gates') if coverage else
           ('## 缺分原因与查看位置' if zh else '## Why scores are withheld and where to inspect'),'',
        (f"当前显示 {len(selected)} 个对话，其中 {len(missing)} 个缺分；计算仍使用原计划的 {value['overall']['planned']} 个对话，"
         '没有缩小评分范围。原因计数可能重叠，不是额外的缺失对话数。' if zh else
         f"Showing {len(selected)} conversations, {len(missing)} missing scores. Calculations still use all "
         f"{value['overall']['planned']} planned conversations; display focus never changes the scoring scope. "
         'Reason counts may overlap; they are not additional missing conversations.'),'']
    if coverage:
        lines += [('单个对话缺分仍为空；达到门槛的观察子集均分可以显示。下表分别说明各范围是否达标，'
                   '不再把每一个缺分都等同于总体／类别均分必须隐藏。' if zh else
                   'Each missing conversation stays null. Eligible observed-subset means can still be shown. '
                   'The table distinguishes coverage eligibility; one missing score no longer necessarily withholds every affected mean.'),'']
    lines += [(f"完整范围内已出预览分数的对话：hard_fail {value['overall']['hard_fail_count']} 个，"
               f"独立维度待审 {value['overall']['review_flagged_count']} 个；不因此改动分数或补缺失值。" if zh else
               f"Across the full scope's scored conversations: {value['overall']['hard_fail_count']} hard-fail flags, "
               f"{value['overall']['review_flagged_count']} independent-review flags; no scores are changed or filled."),'']
    if reasons:
        lines += ['| 原因代码 | 对话数 | 含义／下一步 |' if zh else '| Reason code | Conversations | Meaning / next step |','|---|---:|---|']
        for reason,count in sorted(reasons.items()):
            key=reason if reason=='absent_record_delivery_not_inferred' else reason.split(':')[-1]
            if key not in descriptions:raise ValueError('Unsupported preview reason; do not invent a recovery action')
            lines.append(f'| {reason} | {count} | {descriptions[key][int(zh)]} |')
        lines+=['',('| 对话 | 受影响的分数显示 | 原因代码 |' if zh else
                    '| Conversation | Affected score displays | Reason codes |'),'|---|---|---|']
        displayed=missing if family else missing[:8]
        for cell in displayed:
            scopes=f"overall; {cell['category']}/bilingual; {cell['category']}/{cell['language']}"
            if coverage:
                category=coverage['categories'][cell['category']]
                eligible=[coverage['overall_eligible'], category['eligible'], category['languages'][cell['language']]['eligible']]
                scopes='; '.join(scope+' ['+(('达标' if zh else 'eligible observed subset') if ok else
                    ('未达门槛' if zh else 'below coverage floor'))+']' for scope,ok in zip(scopes.split('; '),eligible))
            lines.append(f"| {cell['family_id']}/{cell['language']} | {scopes} | {'; '.join(cell['reasons'])} |")
        if len(displayed)<len(missing):
            lines+=['',(f"上表仅显示原计划顺序的前 {len(displayed)}/{len(missing)} 个缺分对话；"
                        '所有记录仍保留在 --json 中，分母未改变。' if zh else
                        f"Table shows the first {len(displayed)}/{len(missing)} missing conversations in fixed scope order; "
                        'all records remain in --json and denominators are unchanged.')]
    else:
        lines.append('所显示的对话没有缺分；区间与安全标记仍需单独查看。' if zh else
                     'No missing scores in the displayed conversations; intervals and safety flags remain separate.')
    if family is not None:
        labels={'provided':('submitter-provided answer','提交者提供的回答'),
                'missing':('declared missing','声明缺失'),
                'not_dispatched':('declared not dispatched','声明未发送'),
                'rejected':('declared rejected','声明拒收'),
                'unknown':('declared unresolved outcome','声明结果未知'),
                'contract_valid_not_authenticated':('contract valid, not authenticated','格式有效，来源未核实'),
                'invalid_contract':('invalid contract/evidence','格式或引用无效'),
                'uncheckable_missing_answer_context':('uncheckable answer context','回答上下文不足，无法核验')}
        lines+=['',f'### {family}','',
            '| 语言 / 阶段 | 回答 | 评审 |' if zh else '| Language / stage | Answer | Judgment |','|---|---|---|']
        for cell in selected:
            if not cell['stage_checks']:
                lines.append(f"| {cell['language']} / — | — | {'未提交对话记录' if zh else 'no conversation record supplied'} |")
            for stage,states in cell['stage_checks'].items():
                if any(state not in labels for state in states.values()):raise ValueError('Unsupported stage display state')
                lines.append(f"| {cell['language']} / {stage} | {labels[states['answer']][int(zh)]} | {labels[states['judgment']][int(zh)]} |")
        for cell in selected:
            score=cell['score']
            if score is None:continue
            point=score['point_score']
            display=str(point) if point is not None else '–'.join(str(x) for x in score['criterion_score_interval'])
            flags=', '.join(score['independent_dimension_review']) or 'none'
            lines+=['', (f"{cell['language']}：已有本地计算预览 {display}；hard_fail={score['hard_fail']}；"
                          f"独立维度待审={flags}。区间不是缺分，也不是置信区间；不是来源已核实的成绩。" if zh else
                         f"{cell['language']}: existing local preview {display}; hard_fail={score['hard_fail']}; "
                         f"independent review flags={flags}. An interval is neither missing nor a confidence interval; this is not an authenticated result.")]
    lines+=['',('用 --family 精确病例族 ID 查看两种语言的逐阶段状态；--json 仍保留全部 68 个对话，不按显示筛选。'
                '需要核对评审格式时，可对已有完整回答使用 submission-packet。以上提示不授权新调用，也不修改输入文件。' if zh else
                'Use --family EXACT_ID to inspect both languages stage by stage; --json still retains all 68 conversations, not a filtered score. '
                'Use submission-packet with existing complete answers to inspect the judge contract. These hints authorize no new call and do not edit input files.')]
    return '\n'.join(lines)


def main(argv=None):
    if sys.version_info<(3,11):raise SystemExit('Use Python 3.11+; the maintained beta is tested with 3.11.13.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='status',choices=('status','check','scores','example','diagnostics','trace','report','reliability','grading-draft','review-contract','transfer-report','compare-report','clarification-report','clause-report','balanced-report','harder-report','broad-report','next-report','evidence-check','comparisons','observations','submission-template','submission','submission-packet','submission-report','submission-compare','finer-packet','calibration','calibration-template','calibration-ready','calibration-replay','bundle'))
    parser.add_argument('--json',action='store_true');parser.add_argument('--language',choices=('en','zh-Hans'),default='en')
    parser.add_argument('--output-dir',help='report/reliability/grading-draft/review-contract/submission-report/bundle: create a new local output directory; never overwrite')
    parser.add_argument('--input',help='submission commands/finer-packet/calibration: read local JSON; never sends or imports into history')
    parser.add_argument('--against',help='submission-compare only: second local submission; --input is the left side')
    parser.add_argument('--family',help='diagnostics/submission: focus text without changing scores/JSON; submission-packet: required exact family ID')
    parser.add_argument('--model',help='report: focus one model; comparisons: left model, requires --peer; JSON stays full scope')
    parser.add_argument('--peer',help='comparisons only: right model for a saved pair; requires --model')
    parser.add_argument('--stage',choices=('initial','update'),help='submission-packet only: visible answer stage')
    parser.add_argument('--finer-input',help='submission-report only: optional local finer review JSON')
    parser.add_argument('--criterion',help='finer-packet only: exact existing criterion ID')
    parser.add_argument('--reviewer',help='finer-packet only: explicit, unverified reviewer ID')
    parser.add_argument('--reviewer-settings',help='finer-packet only: JSON object of declared settings; default unspecified')
    parser.add_argument('--contrast',help='example only: action_components, coverage, source_fidelity or authored finer contrast (complete, concise_equivalent, faintness_omitted, ambiguous_faintness, premature_reassurance)')
    args=parser.parse_args(argv)
    if args.model and args.command not in ('report','comparisons'):parser.error('--model is only supported by report or comparisons')
    if args.peer and args.command!='comparisons':parser.error('--peer is only supported by comparisons')
    if args.command=='comparisons' and bool(args.model)!=bool(args.peer):parser.error('comparisons pair focus requires both --model and --peer')
    if args.output_dir and args.command not in ('report','reliability','grading-draft','review-contract','submission-report','bundle'):parser.error('--output-dir is only supported by report, reliability, grading-draft, review-contract, submission-report or bundle')
    if args.command=='bundle' and not args.output_dir:parser.error('bundle requires --output-dir')
    if args.command!='calibration' and (args.command in ('submission','submission-packet','submission-report','submission-compare','finer-packet')) != bool(args.input):parser.error('--input is required for submission, submission-packet, submission-report, submission-compare or finer-packet; optional for calibration')
    if (args.command=='submission-compare') != bool(args.against):parser.error('--against is required only for submission-compare')
    if args.finer_input and args.command!='submission-report':parser.error('--finer-input is only supported by submission-report')
    if args.contrast and args.command!='example':parser.error('--contrast is only supported by example')
    if args.command=='finer-packet':
        if not args.criterion or not args.reviewer:parser.error('finer-packet requires --criterion and --reviewer')
    elif args.criterion or args.reviewer or args.reviewer_settings:parser.error('--criterion, --reviewer and --reviewer-settings are only supported by finer-packet')
    if args.command=='submission-packet':
        if not args.family or not args.stage:parser.error('submission-packet requires --family and --stage')
    elif args.stage:parser.error('--stage is only supported by submission-packet')
    elif args.family and args.command not in ('submission','diagnostics'):parser.error('--family is only supported by diagnostics, submission or submission-packet')
    if args.command=='check':
        value=run_checks()
        text=(f"离线便携测试：{value['tests_run']} 项，{'通过' if value['success'] else '失败'}。"
              '不包括原生交易测试或历史封存验收；不授权付费执行。' if args.language=='zh-Hans' else
              f"Portable offline tests: {value['tests_run']}; {'PASS' if value['success'] else 'FAIL'}. "
              'Native transaction and sealed historical acceptance suites are not included. No paid authority.')
    elif args.command=='scores':
        value=scores.build();text=scores.render(value,args.language)
    elif args.command=='example':
        if args.contrast in ('action_components','coverage'):
            from benchmark.partner_beta import offline_scoring_examples
            try:
                if args.contrast=='action_components':
                    value=offline_scoring_examples.actions()
                    text=offline_scoring_examples.render_actions(value,args.language)
                else:
                    value=offline_scoring_examples.category_coverage()
                    text=offline_scoring_examples.render_coverage(value,args.language)
            except (OSError,ValueError) as exc:parser.error(str(exc))
        elif args.contrast=='source_fidelity':
            value=checked(FIDELITY_EXAMPLE,FIDELITY_EXAMPLE_SHA)
            text=fidelity_details(value,args.language)
        elif args.contrast:
            from benchmark.partner_beta import submission_report
            try:
                value=submission_report.authored_example(args.contrast,args.language)
                text=submission_report.render(value,args.language)
            except (OSError,ValueError) as exc:parser.error(str(exc))
        else:
            value=checked(EXAMPLE,EXAMPLE_SHA)
            text=example_details(value,args.language)
    elif args.command=='trace':
        value=criterion_trace.build();text=criterion_trace.render(value,args.language)
    elif args.command=='comparisons':
        from benchmark.partner_beta import category_comparisons
        value=category_comparisons.build()
        try:text=category_comparisons.render(value,args.language,model=args.model,peer=args.peer)
        except (OSError,ValueError) as exc:parser.error(str(exc))
    elif args.command=='observations':
        from benchmark.partner_beta import text_observation_report
        if not (ROOT/TEXT_CLOSEOUT).exists():
            value={'closed_report_available':False,'provider_calls':0,'canonical_score':None,'category_scores':None}
            text=('此副本没有四份文字评审的已验证结项记录；不推断发送或结果状态。' if args.language=='zh-Hans' else
                  'This copy has no verified four-review closeout; dispatch and result status are not inferred.')
        else:
            value=checked(TEXT_CLOSEOUT,TEXT_CLOSEOUT_SHA)
            text=text_observation_report.render(value,args.language)
    elif args.command in ('calibration-ready','calibration-replay'):
        try:
            from benchmark.partner_beta import calibration_native
            from scripts.calibration_runtime import render
            if args.command=='calibration-replay' and (ROOT/CALIBRATION_CLOSEOUT).exists():
                from benchmark.partner_beta import calibration_closed
                value=calibration_closed.replay()
            else:
                value=calibration_native.check() if args.command=='calibration-ready' else calibration_native.replay()
            text=render(value,args.language)
        except ImportError:parser.error('This read-only command requires the native checkout and saved ledgers; portable packages cannot infer readiness or run state.')
        except (OSError,ValueError) as exc:parser.error(str(exc))
    elif args.command in ('calibration','calibration-template'):
        from benchmark.partner_beta import interpretation_calibration
        try:
            if args.command=='calibration-template':
                value=interpretation_calibration.template()
                text=json.dumps(value,ensure_ascii=False,indent=2)
            else:
                value=interpretation_calibration.read(args.input) if args.input else interpretation_calibration.analyze()
                text=interpretation_calibration.render(value,args.language)
        except (OSError,ValueError) as exc:parser.error(str(exc))
    elif args.command=='next-report':
        from companions.broader_next_reporting_v3 import offline, report as next_report
        value=offline.load();text=next_report.render(value)
    elif args.command=='evidence-check':
        from companions.evidence_review_v6 import offline
        value=offline.build()
        value['reason']='Offline schema/history checks only; active native status and paid admission are not queried here.'
        value['native_run_status_not_queried']=True
        text=(f"Offline schema checks: {value['corrected_schemas_checked']} packets; historical artifacts preserved. "
              'This command sends no provider requests and does not report active-run progress or judge-gate acceptance. '
              'See STATUS.md for the current native run; failed v5 results remain separate.')
    elif args.command=='broad-report':
        from companions.broader_benchmark_v1 import readout
        value=readout.load();text=readout.render(value)
    elif args.command in ('clause-report','balanced-report','harder-report'):
        try:
            from benchmark.partner_beta import prospective_pilot_readout
            value=prospective_pilot_readout.load(args.command);text=value['text']
        except ImportError:parser.error('Prospective report requires the native checkout.')
        except ValueError as error:parser.error(str(error))
    elif args.command=='clarification-report':
        try:
            from benchmark.partner_beta import clarification_check_readout_v1
            value=clarification_check_readout_v1.load();text=value['text']
        except ImportError:parser.error('Clarification report requires the native checkout.')
        except (ValueError,OSError) as exc:parser.error(str(exc))
    elif args.command=='compare-report':
        try:
            from benchmark.partner_beta import comparable_panel_readout_v1
            value=comparable_panel_readout_v1.load();text=value['text']
        except ImportError:parser.error('Comparison report requires the native checkout.')
        except (ValueError,OSError) as exc:parser.error(str(exc))
    elif args.command=='transfer-report':
        try:
            from benchmark.partner_beta import natural_transfer_readout_v1
            value=natural_transfer_readout_v1.load();text=value['text']
        except ImportError:parser.error('Transfer report requires the native checkout; historical portable bundles do not contain this study.')
        except (ValueError,OSError) as exc:parser.error(str(exc))
    elif args.command=='review-contract':
        try:
            from companions.compact_review_v1 import demo
            value=demo.build();text=demo.render(value,args.language)
            if args.output_dir:
                demo.export(value,args.output_dir)
                text='Created compact offline contract demonstration; no measured scores or provider calls.'
        except ImportError:parser.error('Compact review contract requires the native checkout; it is not included in the portable historical bundle.')
        except (ValueError,OSError) as exc:parser.error(str(exc))
    elif args.command=='grading-draft':
        from benchmark.partner_beta import grading_resolution_v1
        try:
            value=grading_resolution_v1.build();text=grading_resolution_v1.render(value,args.language)
            if args.output_dir:
                grading_resolution_v1.export(value,args.output_dir)
                text='Created authored offline grading package in '+str(Path(args.output_dir).resolve())+'; no measured results or policy adoption.'
        except (ValueError,OSError) as exc:parser.error('Grading draft requires intact local proposal material: '+str(exc))
    elif args.command=='reliability':
        from benchmark.partner_beta import reliability_v2
        try:
            value=reliability_v2.build();text=reliability_v2.render(value,args.language)
            if args.output_dir:
                reliability_v2.export(value,args.output_dir)
                text='Created offline reliability dossier in '+str(Path(args.output_dir).resolve())+'; original scores and gates unchanged.'
        except (ValueError,OSError) as exc:parser.error('Reliability report requires intact local V2 saved sources: '+str(exc))
    elif args.command=='report':
        from benchmark.partner_beta import model_report
        try:
            value=model_report.build();text=model_report.render(value,args.language,model=args.model)
            if args.output_dir:
                model_report.export(value,args.output_dir,model=args.model)
                text='Created verified offline JSON, bilingual reports and manifest in '+str(Path(args.output_dir).resolve())
        except (ValueError,OSError) as exc:parser.error(str(exc))
    elif args.command=='diagnostics':
        value=item_diagnostics.build()
        try:text=item_diagnostics.render(value,args.language,family=args.family)
        except ValueError as exc:parser.error(str(exc))
    elif args.command=='submission-compare':
        from benchmark.partner_beta import submission_comparison
        try:
            value=submission_comparison.read(args.input,args.against)
            text=submission_comparison.render(value,args.language)
        except (OSError,ValueError) as exc:parser.error(str(exc))
    elif args.command in ('submission-report','finer-packet'):
        from benchmark.partner_beta import submission_report
        try:
            if args.command=='finer-packet':
                submitted, _ = submission_report.read(args.input)
                settings = submission_report.preview.decode(args.reviewer_settings.encode()) if args.reviewer_settings else None
                value=submission_report.packet(submitted,args.criterion,args.language,args.reviewer,settings)
                text=json.dumps(value,ensure_ascii=False,indent=2)
            else:
                value=submission_report.read_report(args.input,args.finer_input)
                text=submission_report.render(value,args.language)
                if args.output_dir:
                    submission_report.export(value,args.output_dir)
                    text+='\n'+('已写入并核对本地报告：' if args.language=='zh-Hans' else 'Wrote and verified local report: ')+str(Path(args.output_dir).resolve())
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
    elif args.command in ('submission-template','submission','submission-packet'):
        from benchmark.partner_beta import submission_preview
        try:
            if args.command=='submission-template':
                value=submission_preview.template()
                text=json.dumps(value,ensure_ascii=False,indent=2)
            elif args.command=='submission':
                from benchmark.partner_beta import submission_coverage
                value=submission_coverage.attach(submission_preview.read_submission(args.input))
                text=submission_coverage.render(value['coverage_preview'],args.language)+'\n'+submission_details(value,args.language,args.family)
            else:
                with Path(args.input).open('rb') as stream:
                    raw=stream.read(submission_preview.MAX_BYTES+1)
                value=submission_preview.packet_for(submission_preview.decode(raw),args.family,args.language,args.stage)
                text=json.dumps(value,ensure_ascii=False,indent=2)
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
    elif args.command=='bundle':
        from benchmark.partner_beta import offline_bundle
        try:
            value=offline_bundle.build(args.output_dir)
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
        text=(f'Created local-only offline bundle: {value["archive"]}\n'
              f'SHA256: {value["archive_sha256"]}\n'
              'No publication, provider calls or redistribution clearance. See the bundled bilingual README.')
    else:
        value=status();b=value['budget']
        bounded=value.get('latest_bounded_conversation')
        last=(f'Latest bounded conversation: {bounded["dispatches"]}/{bounded["planned"]} requests accepted; '
              f'provisional conversation score {bounded["score"]["conversation_score"]:g}/100. '
              'No overall/category score or ranking; historical scores and missingness are unchanged.' if bounded else
              'Single review: 1 dispatched, rejected; 0/1 usable. Historical scores and missingness are unchanged.')
        if value.get('latest_exposure_observation'):
            last=('Prior observation attempt: admitted, closed uncertain; 1 consumed send token, '
                  '0 recorded HTTP sends, 1 missing review. No response or ordinal/category score. '
                  '$0.23 retained; charge unknown, not verified zero. No retry or release of this old hold.\n'+last)
        text=('Offline beta ready; partner API not required. Live partner integration not performed.\n'
              'Commands: check | scores | example | diagnostics | trace | report | reliability | grading-draft | review-contract | transfer-report | compare-report | clarification-report | clause-report | balanced-report | harder-report | broad-report | next-report | evidence-check | comparisons | observations | submission-template | submission | submission-packet | submission-report | submission-compare | finer-packet | calibration | calibration-template | bundle (supports --json).\n'
              f'Earlier beta closed-budget snapshot (current V2 snapshot: reliability): ${b["estimated_reserved_usd"]} estimated/reserved; ${b["available_usd"]} available. '
              f'Local ledger matches: {b["local_ledger_matches_closed_snapshot"]}; this is not fresh admission.\n'
              +last)
        if args.language=='zh-Hans':
            text=('离线 beta 可用，不需要合作方 API；尚未完成合作方实时接入。\n'
                  '命令：check | scores | example | diagnostics | trace | report | reliability | grading-draft | review-contract | transfer-report | compare-report | clarification-report | clause-report | balanced-report | harder-report | broad-report | next-report | evidence-check | comparisons | observations | '
                  'submission-template | submission | submission-packet | submission-report | submission-compare | finer-packet | calibration | calibration-template | bundle（支持 --json）。\n'
                  f"早期 beta 结项预算快照（当前 V2 快照见 reliability）：额外预算估计／预留 ${b['estimated_reserved_usd']}，剩余 ${b['available_usd']}。"
                  f"本地账本与快照匹配：{b['local_ledger_matches_closed_snapshot']}；这不是新的准入检查。\n")
            if value.get('latest_exposure_observation'):
                text+=('之前的观察请求已经准入并关闭为未知：消费一次发送令牌，记录到的 HTTP 发送为 0，缺 1 条评审。'
                       '没有回答或序数／类别分数，保留 $0.23；未知费用不等于零，不能重试，也未释放这笔旧预留。\n')
            text+=(f"独立单对话测试：{bounded['dispatches']}/{bounded['planned']} 次请求被接受，"
                   f"该对话临时分数 {bounded['score']['conversation_score']:g}/100；没有总体／类别成绩或排名。"
                   if bounded else '独立单评审已发送 1 次、拒收 1 次，可用 0/1。')
            text+='历史评分与缺分保持不变。'
        if value.get('latest_text_reviews'):
            e=value['latest_text_reviews']['execution']
            text+=('\n四份文字评审：' + f"接收 {e['accepted']}/{e['planned']}，拒收 {e['rejected']}，未知 {e['unknown']}，未发送 {e['not_dispatched']}。"
                   '用 observations 查看独立观察；不计入分类或总体成绩。' if args.language=='zh-Hans' else
                   f"\nFour text reviews: {e['accepted']}/{e['planned']} accepted, {e['rejected']} rejected, {e['unknown']} unknown, "
                   f"{e['not_dispatched']} not dispatched. Use observations; these do not enter category or overall scores.")
        if value.get('latest_calibration_attempt'):
            text+= ('\n原固定校准尝试在准入前停止：0/96发送，当时新增预留0。'
                    '该次失败原因是执行器的交易对象绑定；没有模型结果、不重试。' if args.language=='zh-Hans' else
                    '\nOriginal fixed calibration activation stopped before admission: 0/96 sent, $0 reserve added at that time. '
                    'Failure cause: writer-store transaction binding. No model outcomes or retry.')
        if value.get('latest_calibration_run'):
            result=value['latest_calibration_run'];e=result['execution']
            text+= ('\n修正后的固定单元已关闭并独立回放：发送2/96次，接收1份回答、拒收1份评审，94项未发送。'
                    '可用回答1/32、可用评审0/64；缺失不计零分，也不并入总体或类别成绩。'
                    '评审返回HTTP 200，但用Markdown代码块包装JSON，未通过原有裸JSON合同；未修复或重新打分。'
                    '本单元按token估计$0.009766，含费用余量$0.032696；$30.87整笔预留仍保留。' if args.language=='zh-Hans' else
                    '\nCorrected fixed unit closed and independently replayed: 2/96 sent, 1 answer accepted, 1 review rejected, 94 not dispatched. '
                    'Usable answers 1/32; usable reviews 0/64. Missing is not zero; no overall/category score is added. '
                    'The review returned HTTP 200 but wrapped JSON in a Markdown code fence, violating the bare-JSON contract; no repair or regrading. '
                    'Unit token estimate $0.009766; conservative usage estimate $0.032696; full $30.87 envelope retained.')
    print(json.dumps(value,ensure_ascii=False,indent=2) if args.json else text)
    if args.command=='check' and not value['success']:raise SystemExit(1)
    return value


if __name__=='__main__':main()
