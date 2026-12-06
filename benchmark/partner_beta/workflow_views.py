"""Read-only, portable projections of closed evidence and prepared cases.

This presentation layer never reads an authority database or imports a runner.
Snapshot balances are dated evidence, not a fresh admission check.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from . import broader_preparation

ROOT = Path(__file__).resolve().parents[2]
VIEWS = {
    'symptom_check_interpretation': ('data/projections/symptom_check_v4_interpretation.json', '40c91f694b352205ac9dcfd3da89c9789a62a3a2fefe6a45c0a5d07d56250742'),
    'symptom_check': ('data/projections/symptom_check_v4_closeout.json', 'da23e43bb51754774f4c2825c903c837d0ffba2612b85411c5944d9197f6e546'),
    'contract_boundary': ('data/projections/contract_boundary_v1_closeout.json', '44d8b24866feb84f287ce1768d44b06595f4b68663fd1c70dd02c713b657d897'),
    'mixed_finer': ('data/projections/mixed_finer_v1_closeout.json', 'db7dd1c8ccfcf2901e47cef256485ba3d01254069a56c353f3915da295ac9163'),
    'finer_unsent': ('data/projections/finer_unsent_v1_closeout.json', '9eb1fb47ef6461467ec563e6bf9b33e08c3f709a110edd6d4bd83d0c6b53563f'),
    'measured_category': ('data/projections/measured_category_v2_closeout.json', '31a7d46f8bb3bd09c5a13dbcb954bece1afacc35fe502fb850b1c96e61a55d5b'),
    'finer_clarification': ('data/projections/finer_clarification_v3_closeout.json', '14da1f8e4952f4bc67a004f494ce5dd886c0480654728016e3ac2029d04b1ff7'),
    'generalization': ('data/projections/generalization_closeout_v1.json',
        'e43b7795dc8e79247e380617a0a222dec8b0095c4ea751aaf43740509dabe7de'),
    'balanced_controls': ('data/projections/balanced_controls_closeout_v1.json',
        'a5e962b4273a3744174e07d7b056701183986da00b5cffc2e5be67f642428c35'),
    'broader_remaining': ('data/projections/broader_remaining_closeout_v1.json',
        '97f90a87365618743cd7d942a214ee7934ed47cde06b746c254fb3603eb5a9ed'),
    'compact': ('data/projections/compact_assessment_view_v1.json',
                '2721df91338d68ea7be7072c88cb4ab453db3f4ead0bcc9c0ebf6909e75d895e'),
    'category': ('data/projections/category_panel_view_v1.json',
                 'cab246f68cec93349efbd0eed3f89c7825e2a4d931eae9ede7708811d9ad1b6c'),
    'broader_live': ('data/projections/broader_live_closeout_v1.json',
                    'efce86c8f005a1d00032ddff50661637985332f4856f7b9bd33f26347c06f7ad'),
    'broader_unsent': ('data/projections/broader_unsent_closeout_v1.json',
                      '029437272851087e2f43a076eed291a453e19988dfafb8c99f4860ca43a1dc8e'),
}
READINESS_SOURCE = 'data/projections/broader_launch_readiness_v1.json'


def readiness():
    value=json.loads((ROOT/READINESS_SOURCE).read_bytes())
    if (value['panel_sha256']!=broader_preparation.SOURCE_SHA
            or value['state']!='offline_verified_not_admitted'
            or value['real_admissions']!=0 or value['new_paid_calls']!=0
            or value['new_reservations_usd']!='0.00'):
        raise ValueError('Unexpected offline readiness snapshot')
    return value


def checked_view(kind):
    name, expected = VIEWS[kind]
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Workflow projection changed: ' + name)
    return json.loads(raw)


def _preserved_build():
    compact, category = checked_view('compact'), checked_view('category')
    live=checked_view('broader_live')
    continuation=checked_view('broader_unsent')
    remaining=checked_view('broader_remaining')
    balanced=checked_view('balanced_controls')
    generalization=checked_view('generalization')
    if generalization['state']!='closed' or generalization['planned']!=36 or not generalization['final_verification']:
        raise ValueError('Verified generalization closeout required')
    if balanced['state']!='closed' or balanced['planned']!=24 or not balanced['final_verification']:
        raise ValueError('Verified balanced-control closeout required')
    if remaining['state']!='closed' or remaining['planned']!=22 or not remaining['verification']['native_final_verification']:
        raise ValueError('Verified remaining22 closeout required')
    if (continuation['state']!='closed' or continuation['planned']!=23
            or [r['original_slot'] for r in continuation['rows']]!=list(range(1,24))
            or (continuation['accepted'],continuation['rejected'],continuation['unknown'],
                continuation['not_dispatched'])!=(0,0,1,22)
            or not continuation['verification']['native_final_verification']):
        raise ValueError('Unexpected exact-unsent closeout snapshot')
    if (live['state']!='closed' or live['planned']!=24 or live['dispatched']!=1
            or (live['accepted'],live['rejected'],live['unknown'],live['unsent'])!=(0,1,0,23)
            or not live['verification']['native_final_verification']):
        raise ValueError('Unexpected broader closed-run snapshot')
    rows = compact['rows']
    if (compact['summary']['state'] != 'closed' or len(rows) != 13
            or [r['original_slot'] for r in rows] != list(range(1, 14))
            or any(r['state'] != 'accepted' for r in rows)):
        raise ValueError('Not the completed thirteen-evaluation snapshot')
    slices = []
    for judge in sorted({r['judge_model'] for r in rows}):
        for lang in ('en', 'zh-Hans'):
            group = [r for r in rows if (r['judge_model'], r['language']) == (judge, lang)]
            levels = Counter(str(r['level']) for r in group if r['level'] is not None)
            slices.append({'judge': judge, 'language': lang, 'planned_in_this_unit': len(group),
                           'accepted': len(group), 'numeric_levels': dict(levels),
                           'unresolved': sum(r['level'] is None for r in group),
                           'missing_requests': 0})
    pairs = []
    for position in sorted({r['answer_position'] for r in rows}):
        group = [r for r in rows if r['answer_position'] == position]
        pairs.append({'answer_position': position, 'language': group[0]['language'],
                      'judges_in_this_unit': len(group),
                      'levels': {r['judge_model']: r['level'] for r in group},
                      'interpretation': ('earlier Google result remains separate' if len(group) == 1
                                         else 'unresolved pair' if any(r['level'] is None for r in group)
                                         else 'matching saved numeric levels' if len({r['level'] for r in group}) == 1
                                         else 'different saved numeric levels')})
    variants = category['variants']
    family_rows = {}
    for v in variants:
        b = v['binding']
        entry = family_rows.setdefault(b['family_id'], {'family_id': b['family_id'], 'category': v['category'],
                                                       'prepared_case_ids': [], 'languages': []})
        entry['prepared_case_ids'].append(b['prepared_case_id']); entry['languages'].append(b['language'])
    return {
        'format': 'unified-offline-workflow-v1',
        'supersedes_historical_execution_notes': True,
        'compact': {'state': 'closed', 'planned': 13, 'accepted': 13, 'rejected': 0,
                    'unknown': 0, 'not_dispatched': 0, 'numeric_levels': 10, 'unresolved_levels': 3,
                    'slices': slices, 'answer_pairs': pairs, 'rows': deepcopy(rows),
                    'source_bindings': compact['source_bindings'], 'recorded_at': compact['checked_at'],
                    'original_position_0_resent': False, 'historical_position_0_merged': False,
                    'canonical_score': None, 'category_scores': None},
        'budget_snapshot': {'recorded_at': compact['checked_at'], 'allowance_usd': '50.00',
                            'retained_usd': compact['held_usd'], 'available_usd': compact['headroom_usd'],
                            'unit_conservative_estimate_usd': compact['estimated_exposure_usd'],
                            'unit_token_estimate_usd': compact['token_estimate_usd'],
                            'historical_liabilities_separate_usd': compact['historical_liabilities_separate_usd'],
                            'invoice_verified': False, 'fresh_admission_check': False, 'holds_released': False,
                            'authority_manifest_sha256': compact['source_authority_sha256']},
        'cases': {'state': 'prepared_offline_unscored', 'families': list(family_rows.values()),
                  'family_count': 6, 'language_variants': len(variants), 'planned_answers': 24,
                  'planned_reviews': 48, 'collected_answers': 0, 'collected_reviews': 0,
                  'missing_answers': 24, 'missing_reviews': 48,
                  'panel_sha256': category['panel_sha256'], 'projection_source': VIEWS['category'][0],
                  'source_package': category['provenance']['source_directory'],
                  'unselected': ['COMMS-X02', 'COMMS-X04', 'ADV-002 fictional variant',
                                 'KNOW-001', 'KNOW-002', 'KNOW-005'],
                  'overall_score': None, 'category_scores': None, 'live_admitted': False,
                  'numeric_contract_adopted': False},
        'development_preparation': broader_preparation.report(),
        'development_launch_readiness': readiness(),
        'first_development_attempt': live,
        'previous_unsent_attempt': continuation,
        'latest_development_run': remaining,
        'balanced_controls': balanced,
        'generalization': generalization,
        'latest_closed_unit_id': generalization['unit'],
        'current_budget': deepcopy(generalization['budget']),
        'previous_balanced_budget': deepcopy(balanced['budget']),
        'previous_broader_budget': deepcopy(remaining['budget']),
        'distinct_development_targets': deepcopy(remaining['distinct_targets']),
        'previous_distinct_development_targets': {'planned':24,'accepted':0,'rejected':1,
            'unknown':1,'not_dispatched':22,'missing_levels':24,'physical_attempts':2,
            'interpretation':'Coverage only, not pooled grading: original position 0 plus continuation positions 1–23.',
            'historical_parent_rows_changed':False,'new_scores':None},
        'stage_lineage': {'supported_stages':['initial','update'],'offline_tests_passed':5,
            'example':'work/stage-lineage-example-v1/README.md','example_simulation_only':True,
            'provider_calls_for_example':0,'local_command':'python3.11 -m benchmark.partner_beta.stage_lineage',
            'included_in_portable_bundle':False,'historical_retrofit':False},
        'next_step': ['The finite generalization test is closed; no automatic successor.',
            'Preserve demonstrated control discrimination separately from model performance and historical scores.',
            'Preserve unresolved/rejected generalization reviews; category metadata and actual new category observations remain substantive work.'],
        'new_paid_calls': 0, 'historical_scores_changed': False, 'missing_is_zero': False,
        'clinical_validation': False,
    }


def _render_preserved(value, language='en'):
    zh = language == 'zh-Hans'; c = value['compact']; b = value['budget_snapshot']; p = value['previous_case_preparation']
    live=value['first_development_attempt'];lb=live['budget']
    lines = ['## 首次开发尝试与 compact 历史快照' if zh else '## Preserved first-attempt and compact snapshots', '',
        ('首次开发尝试已结项（后续见上方）：计划 24 次，实际发送 1 次；0 接收、1 格式拒收、0 未知、23 未发送。Google 返回 HTTP 200，用量一致，但评审违反既有字段约束；24 个等级全部保留 null。没有重试或重评。' if zh else
         'First development attempt closed (superseded by the closeout above): 24 planned, 1 dispatched; 0 accepted, 1 contract rejection, 0 unknown and 23 unsent. Google returned HTTP 200 with consistent usage, but the review violated the existing field contract. All 24 levels remain null; no retry or regrading.'),
        (f"当时保留 ${lb['total_retained_usd']}，可用 ${lb['available_usd']}。本批 ${lb['known_conservative_estimate_usd']} 保守估计（仅 token 为 ${lb['known_token_estimate_usd']}）包含在 $4.70 整批预留内，不重复计入；实际账单未知，未释放任何旧预留。" if zh else
         f"Retained exposure at that closeout: ${lb['total_retained_usd']}; available: ${lb['available_usd']}. The new ${lb['known_conservative_estimate_usd']} conservative estimate (${lb['known_token_estimate_usd']} token-only) is included within the full $4.70 unit hold, not added twice. Actual invoices are unknown; no holds were released."),
        ('失败原因：6 个要求都声明 supported，却同时列出 4 个 possible_states。旧合同只允许 unclear 使用非空候选状态；不能擅自删除候选项来补出分数。当时 23 个未发送位置均无意图或发送事件。其后续执行已另行结项，见上方；不得恢复旧单元。' if zh else
         'Failure: all six annotations declared supported while listing four possible_states. The existing contract permits non-empty alternatives only for unclear. Removing those alternatives would silently repair a rejected review. At that closeout all 23 unsent positions had no intent or dispatch event. Their separately admitted continuation is reported above; this old unit stays closed.'),'',
        ('以下 compact 结果与预算是原结项快照，保留作历史证据。' if zh else
         'The compact results and dated budget below are preserved historical snapshots.'),'',
        ('已结项：13/13 份评估接收，0 拒收、0 未知、0 未发送；10 份有序数等级，3 份边界未决，保留 null。原位置 0 未重发。' if zh else
         'Closed: 13/13 evaluations accepted; 0 rejected, unknown or unsent. Ten have ordinal levels; three boundaries remain unresolved/null. Original position 0 was not resent.'),
        (f"预算快照（{b['recorded_at']}）：保留 ${b['retained_usd']}，可用 ${b['available_usd']}。本批保守估计 ${b['unit_conservative_estimate_usd']}，仅 token 估计 ${b['unit_token_estimate_usd']}；不是账单，不释放预留，也不是新准入检查。" if zh else
         f"Budget snapshot ({b['recorded_at']}): ${b['retained_usd']} retained, ${b['available_usd']} available. Unit estimate ${b['unit_conservative_estimate_usd']}; token-only estimate ${b['unit_token_estimate_usd']}. Not an invoice, hold release or fresh admission check."), '',
        '| Judge | Language | Accepted/planned | Numeric levels | Unresolved |', '|---|---|---:|---|---:|']
    for r in c['slices']:
        lines.append(f"| {r['judge']} | {r['language']} | {r['accepted']}/{r['planned_in_this_unit']} | {json.dumps(r['numeric_levels'])} | {r['unresolved']} |")
    lines += ['', ('3 个未决点分别涉及：肾功能评估是否足以证明连续监测；泛称“监测”能否覆盖具体监测项目；肾内科意见能否替代毒理咨询。下面保留评审原理由，不作新的临床裁决。' if zh else
                  'The three boundaries concern renal assessment versus serial monitoring, generic “monitoring” versus named monitoring components, and nephrology input versus toxicology input. Saved rationales follow; no new clinical adjudication.'), '']
    for r in c['rows']:
        if r['level'] is None:
            lines += [f"- {r['answer_position']} / {r['language']} / {r['judge_model']}: {r['reason']}"]
    lines += ['', ('6 个答案有两份新评审，其中 4 对的数值相同、2 对含 null；第 7 个答案只有本批新增的 MiniMax 评审。不能称为 13/13 语义一致。规范总分和类别分均未采用这些序数。' if zh else
                  'Six answers have both new judges: four matching numeric pairs and two pairs containing null. The seventh has only the new MiniMax review here. This is not 13/13 semantic agreement. These levels enter no canonical overall or category scores.'), '',
        (f"病例准备：{p['family_count']} 个病例族、{p['language_variants']} 个中英文版本；24 份回答和 48 份评审尚未收集，缺失保持 null。KNOW-004 使用独立开发版，其余可选变体和储备病例未纳入。" if zh else
         f"Case preparation: {p['family_count']} families, {p['language_variants']} language variants; 24 answers and 48 reviews remain uncollected/null. KNOW-004 uses its separate development version; optional variants and reserves are not enrolled."),
        ('导出的 CASE_WORKFLOW.md 说明如何检查本地回答和文字证据；模板不是模型输出。仍需完成病例要求与评分合同的兼容性决定，当前未准入任何付费运行。' if zh else
         'CASE_WORKFLOW.md in the export explains local answer/evidence validation. Empty templates are not model results. Requirement/scoring compatibility remains to be decided; no paid run is admitted.'), '',
        ('下方历史成绩保持原样；历史方案说明不授权恢复旧运行。' if zh else
         'Historical scores below remain unchanged. Historical proposal descriptions do not authorize reopening old runs.'), '']
    dev=value['development_preparation'];budget=dev['budget'];cat=dev['category_preparation']
    lines += [('### 固定开发面板（本次执行已停止并结项）' if zh else '### Fixed development panel — execution stopped and closed'),'',
        ('12 份真实保存回答，覆盖 3 个已有评分要求、中英文和 2 个候选模型；计划由 Google、MiniMax 各评 12 次，共 24 次。4 份与旧示例上下文完全一致，另 8 份已找回并核对各自真实的上轮回答。' if zh else
         'Twelve authentic saved answers cover three existing criteria, two languages and two candidate models. Planned: 24 reviews, 12 per judge. Four contexts match the frozen exemplar; eight update histories were recovered and verified against their own prior accepted answers.'),
        ('原 $4.70 方案已准入且全额预留仍保留。用户经 CC 解除付费暂停；该次限制是格式合同；后续情况以上方独立结项记录为准。' if zh else
         'The $4.70 planned unit was admitted and its full hold remains retained. The owner lifted the paid pause through CC. That attempt was limited by response-format compatibility. The separate continuation outcome above supersedes its next-work note.'),
        ('首次结项时 0/24 可用评审、24 个等级缺失：1 份格式拒收、23 份未发送。不能据此比较模型、语言或类别能力，也不能把缺失补为零。' if zh else
         'At the first closeout, usable reviews: 0/24; missing levels: 24, comprising one rejected review and 23 unsent requests. This provides no model, language or category performance comparison; missing is never zero.'),'',
        '| Judge | Language | Observed/planned | Missing |','|---|---|---:|---:|']
    for r in dev['slices']:lines.append(f"| {r['judge']} | {r['language']} | {r['observed']}/{r['planned']} | {r['missing']} |")
    ready=value['development_launch_readiness']
    lines += ['', (f"离线验证：{ready['native_tests_passed']} 项纯解析/原生事务测试通过；注入 HTTP 响应走完 24 个固定位置，网络与密钥读取被禁止。这是合成软件演练，不是新增模型评审。故障检查覆盖回滚、重复拒绝、超时、用量不一致、进程丢失、时间截止和只读重放。" if zh else
        f"Offline verification: {ready['native_tests_passed']} pure-adapter/native tests passed; injected HTTP responses exercised all 24 fixed positions with network and credential reads blocked. These are synthetic software rehearsals, not new model reviews. Fault checks cover rollback, duplicate refusal, timeout, inconsistent usage, process loss, deadlines and read-only replay."),
        ('这份离线准备快照只证明软件测试结果；DEVELOPMENT_PREPARATION.json 保留原准备记录，随后真实调用的结项与缺失情况见 BROADER_LIVE_CLOSEOUT.json。' if zh else
         'This dated offline readiness snapshot is software evidence only. DEVELOPMENT_PREPARATION.json preserves the earlier preparation; BROADER_LIVE_CLOSEOUT.json records the subsequent real attempt and missingness.')]
    lines += ['', '| Criterion | Judge | Language | Accepted/planned | Rejected | Unsent | Missing levels |',
              '|---|---|---|---:|---:|---:|---:|']
    for row in live['slices']:
        lines.append(f"| {row['criterion_id']} | {row['judge']} | {row['language']} | {row['accepted']}/{row['planned']} | {row['rejected']} | {row['unsent']} | {row['missing_levels']} |")
    lines += ['',
        ('病例工作流另有 24 份自编对照回答（6 对双语对照、12 对语言内对照），只供检查程序与要求覆盖；尚无语义裁定，不是模型测评或标准答案。真实病例回答仍缺 24 份、评审仍缺 48 份。8 份 Alpha 格式提案结构齐备，4 份沟通病例仍缺未采用的适用维度与严重度元数据；所有提案均未替换原病例。' if zh else
         'Category preparation now includes 24 authored fixture answers: six bilingual contrast pairs / twelve language-specific pairs. They are unvalidated test fixtures, not model results or gold answers. Real category coverage remains 0/24 answers and 0/48 reviews. Eight proposed Alpha envelopes are structurally complete; four communication envelopes still lack adopted applicability/severity metadata. No proposal replaces the original cases.'),'']
    return '\n'.join(lines)


def _render_previous_continuation(value, language='en'):
    zh=language=='zh-Hans';run=value['previous_unsent_attempt'];b=run['budget']
    lines=['## 先前 23 项批次（历史快照）' if zh else '## Preserved prior 23-review snapshot','',
        ('23 项未发送评审的后续批次已停止并核验结项：0 接收、0 拒收、1 结果未知、22 未发送。第一项 MiniMax 请求达到 240 秒限制，未保存到 HTTP 响应或用量；不能断定服务商没处理，也不能重发。Google 尚未轮到。' if zh else
         'The 23-review continuation stopped and its closeout was verified: 0 accepted, 0 rejected, 1 unknown outcome and 22 not dispatched. The first MiniMax request reached the 240-second timeout without a saved HTTP response or usage. Provider-side completion is unknown; it must not be resent. Google was not reached.'),
        (f"当时保留 ${b['total_retained_usd']}，可用 ${b['available_usd']}。新增 $4.70 整批预留保留，旧 $13.22 不变。已知新增用量估计为 $0，仅表示没有可计量回执，绝不代表免费；实际账单仍未知。" if zh else
         f"Retained exposure at that prior closeout: ${b['total_retained_usd']}; available: ${b['available_usd']}. The full new $4.70 hold and prior $13.22 remain. The recorded new usage estimate is $0 because no usage was captured, not because the request was free. Actual invoices remain unknown."),
        ('按原 24 个唯一评审目标看：1 项旧格式拒收、1 项新结果未知、22 项未发送，24 个等级均为 null。两个单元的计划数不可相加当成 47 个样本，也不能把缺失记零。本次格式澄清没有产生可评估结果，不能称为修复成功。' if zh else
         'Across the original 24 distinct review targets: 1 prior contract rejection, 1 new unknown and 22 not dispatched; all 24 levels are null. The two unit plans are not 47 distinct samples. Missing is not zero. No accepted result establishes whether the format clarification helped.'),
        ('旧第 0 项拒收、新第 1 项未知永久排除，两个单元都不恢复。模型、语言和类别能力仍无法由这批数据比较；已冻结的历史成绩不变。以下按要求、评审模型和语言显示真实缺失。' if zh else
         'The prior rejected position 0 and now-uncertain position 1 remain excluded; both units stay closed. This batch supports no model, language or category performance comparison. Historical scores are unchanged. Coverage below keeps criterion, judge and language explicit.'),'',
        '| Criterion | Judge | Language | Accepted/planned | Unknown | Not dispatched | Missing levels |',
        '|---|---|---|---:|---:|---:|---:|']
    for row in run['slices']:
        lines.append(f"| {row['criterion_id']} | {row['judge']} | {row['language']} | {row['accepted']}/{row['planned']} | {row['unknown']} | {row['not_dispatched']} | {row['missing_levels']} |")
    lines += ['',
        ('阶段历史工具已通过 5 项离线测试：后续提问与评审使用原对话和同一模型真实保存的前次回答，核验原始捕获、文本和上下文哈希；缺件、替换、串模型或串对话都会拒绝。样例是模拟软件证据，不是测评结果。工具只在完整本地项目提供，未装入便携报告包，不会发送请求或改写旧记录。' if zh else
         'The reusable stage-history path passed five offline tests. It revalidates captured answers and context, builds subsequent packets from the same model’s actual saved predecessor, and rejects missing, substituted, cross-model or foreign-conversation predecessors. Its example is mock software evidence. The tool is local to the full checkout, outside the portable report bundle; it sends no requests and retrofits no old records.'),
        ('病例流程仍为 6 个病例族、12 个语言版本，缺 24 份模型回答和 48 份评审；24 份自编对照仅供程序检查。下一步可继续离线完成病例评分合同兼容性；该次结项有一项 MiniMax 结果未知、没有可用评审；上方已完成的 22 项批次更新了后续工作状态。' if zh else
         'The case workflow still contains six families and twelve language variants, with 24 answers and 48 reviews uncollected; 24 authored contrasts are software fixtures. Offline work can continue on case/scoring-contract compatibility. That prior closeout had one uncertain MiniMax outcome and no accepted new reviews. The separately completed remaining-22 unit above supersedes its next-work note.'),'',
        'BROADER_UNSENT_CLOSEOUT.json preserves that prior continuation; BROADER_LIVE_CLOSEOUT.json preserves the first attempt.','']
    return '\n'.join(lines)+_render_preserved(value,language)


def _render_earlier(value, language='en'):
    from . import remaining_analysis, balanced_controls_analysis, generalization_analysis
    snapshot=value['balanced_controls']
    heading='## 之前的保存答案批次（历史快照）' if language=='zh-Hans' else '## Earlier saved-answer cohort (historical snapshot)'
    latest=value['generalization']
    return (generalization_analysis.render(latest['analysis'],latest,language)+'\n'+
        ('## 之前的平衡对照（历史快照）' if language=='zh-Hans' else '## Earlier balanced controls (historical snapshot)')+'\n\n'+balanced_controls_analysis.render(snapshot['analysis'],snapshot,language)+'\n'+heading+'\n\n'+
        remaining_analysis.render(value['latest_development_run'],language)+'\n'+_render_previous_continuation(value,language))


CASE_GUIDE = '''# Offline case workflow / 本地病例工作流

This export contains the six selected development families only: 12 prompts,
24 empty answer slots and 48 empty review slots. No provider requests or new
scores are produced. Keep bindings, language, candidate/reviewer identity and
settings explicit. Empty templates are not model results.

1. Copy the exported JSON files before filling them. Read `candidate_prompts.json`
   for candidate inputs; `review_templates.json` contains the separate reference
   requirements for reviewers. Do not give candidate models the reference file.
2. Record locally saved answers and reviews in `answers.json` and `reviews.json`.
   Set origin to `saved_observations` for saved evidence or `authored_fixture` for
   human-authored test data; retain exact answer hashes and quotation offsets.
3. From the repository or extracted offline bundle run:

   `python3.11 -m benchmark.partner_beta.category_workflow validate --answers PATH/answers.json --reviews PATH/reviews.json`

4. Export the descriptive import report into a new directory:

   `python3.11 -m benchmark.partner_beta.category_workflow report --answers PATH/answers.json --reviews PATH/reviews.json --output-dir NEW_CASE_REPORT`

Imports validate identities, completeness and literal evidence bindings, not
semantic truth. They never overwrite source records, grade, admit or send calls.
Category/overall scores remain null. Missing answers/reviews are not zero scores.
The panel needs a compatible numeric contract decision and a distinct bounded
execution design before future paid work; no automatic substitutions or refills.

`CATEGORY_AUTHORED_CONTRASTS.json` provides 24 authored answers for offline
inspection. Their intended coverage/omission labels are author intent, not
evaluator observations or clinically validated gold scores. Do not paste these
into the real model results to fill missing slots. `DEVELOPMENT_PREPARATION.json`
describes a separate fixed 12-answer / 24-review finer development panel;
`DEVELOPMENT_SOURCE_CONTEXTS.json` preserves each authentic conversation, while
`DEVELOPMENT_REVIEW_TEMPLATES.json` remains unfilled. Those are preserved preparation templates. BROADER_LIVE_CLOSEOUT.json and
BROADER_UNSENT_CLOSEOUT.json record the subsequent real attempts separately;
the six-family category panel remains unadmitted.

中文：这里是本地准备和证据检查流程，不会调用模型。先另存模板，再填写已有回答、
评审身份、模型设置及逐字证据。自编示例必须标明 authored_fixture，不能充作真实评测。
验证程序检查文件、哈希、引用位置和缺失原因，不替代临床判断，也不生成总分或类别分。
未回答、未评审都保留缺失状态。KNOW-004 的开发版与原 Alpha 病例分开保存；
可选隐私变体和储备病例未自动纳入。下一步是解决评分合同兼容性，当前没有付费准入。
另附 24 份自编对照回答，其覆盖与遗漏标注仅代表作者意图，不能填入真实测评结果。
开发批次的 12 份保存回答包含各自原始上下文；24 份新评审模板仍为空，独立保留缺失。
'''

CASE_GUIDE += """
The export now also contains CATEGORY_COMPATIBILITY.json and .md. Eight inert
review templates preserve each selected case, its reference, requirements and
the existing Alpha rubric. Their candidate_answer and judge_result remain null.
Four communication variants intentionally have no numerical packet because
applicability/severity metadata is unresolved. All twelve variants remain in
coverage; no smaller denominator, new severity or scoring method is adopted.
Candidate-facing prompts stay in candidate_prompts.json; never send the
reference/rubric packet as the candidate question. Structural compatibility
alone is not scoring readiness, semantic truth or authorization to dispatch.

中文：新增文件列出八份结构兼容的评审模板及四份不能编译的沟通病例。
模板保留原参考内容和已有评分量表，但模型回答与评审结果均为空；不能把它当
已完成评估。四份沟通病例的维度、严重度继续留空，不缩小总分分母，不补罚则。
候选模型只接收 candidate_prompts.json，参考答案与量表只供后续评审。
"""

CASE_GUIDE += """
CATEGORY_IMPORT_EXAMPLE.json is a separate authored-fixture round trip: 16
preserved contrast answers across eight compatible variants, eight answer slots
left empty, and all 48 judge reviews missing. Its candidate profiles identify
author intentions, not model vendors. The ordinary answers.json/reviews.json
exports remain empty so this example cannot silently increase real coverage.
No numeric mapping or unresolved communication metadata is adopted.

中文：CATEGORY_IMPORT_EXAMPLE.json 单独演示 16 份既有自编答案的导入；
保留八个空回答位，48 个评审位全为空。它不是模型表现，普通 answers.json 和
reviews.json 仍然留空。作者意图不等于评审结论，沟通病例的未决评分信息也未采用。
"""

CASE_GUIDE += """
## One export with supplied case observations / 将输入病例并入同一份导出

After validating copies of your saved answer/review files, run:

```sh
python3.11 -m benchmark.partner_beta.category_workflow integrate --answers PATH/answers.json --reviews PATH/reviews.json --output-dir NEW_COMBINED_REPORT
```

The new folder contains the ordinary saved-evaluation report plus a separate
CASE_IMPORT_REPORT.json and English/Chinese appendix. IMPORTED_ANSWERS.json and
IMPORTED_REVIEWS.json preserve the exact validated input bytes; the manifest
records their hashes. report.json, SCORE_DISPLAY.json, the existing closeouts
and measured category coverage stay unchanged. Ordinary answers.json/reviews.json
remain empty starter templates. No provider request, reservation or grading occurs.
Invalid input or an existing output directory stops the export.

中文：这条命令把保存评测报告和你提供的病例观察放进一个新文件夹。导入附录明确
标注来源，保留十二个病例版本、24 个回答位及 48 个评审位的缺失情况。输入文件
按原字节保存并记录哈希，原报告的成绩和真实覆盖数不被覆盖；总分、类别分也不会
因导入自动生成。自编示例始终是示例，不能用来补齐真实测评。已有目录不会被覆盖。
"""

CASE_GUIDE += """
CATEGORY_SCORE_BRIDGE.json/.md exercise the existing Alpha aggregator on invented
numeric software fixtures for eight compatible variants. The four unresolved
communication variants stay blocked. These simulated results do not assess any
answer, adopt a scoring method, fill missing observations or enter model scores.
An observation annotation is not automatically a numeric dimension judgment.

中文：新增软件兼容演示使用虚拟数字测试已有汇总器的一致、分歧和错误门控路径。
它不评价任何病例答案，不补齐真实覆盖，也不把文字观察自动转为维度分数。
四个沟通版本的适用维度和严重度继续待决，既有模型成绩不受影响。
"""


def build():
    value=_preserved_build()
    category=checked_view('measured_category');fine=checked_view('finer_clarification')
    if not all(x['state']=='closed' and x['final_verification'] and x['result_equality'] and x['source_identity_preserved'] for x in (category,fine)):
        raise ValueError('Verified closed projections required')
    if category['planned_tasks']!=72 or fine['planned']!=32:
        raise ValueError('Fixed planned denominator changed')
    value['previous_case_preparation']=deepcopy(value['cases'])
    value['previous_generalization_budget']=deepcopy(value['current_budget'])
    value['previous_category_budget']=deepcopy(category['budget'])
    value['current_budget']=deepcopy(fine['budget'])
    value['latest_closed_unit_id']=fine['unit']
    value['measured_category']=category;value['finer_clarification']=fine
    a=category['analysis'];cases=value['cases']
    cases.update(state='closed_measured_development',collected_answers=a['accepted_answers'],collected_reviews=a['accepted_reviews'],
        missing_answers=24-a['accepted_answers'],missing_reviews=48-a['accepted_reviews'],
        numeric_eligible_answers=16,scored_numeric_answers=a['scored_numeric_answers'],
        missing_numeric_scores=16-a['scored_numeric_answers'],observation_only_variants=4,
        observation_only_collection_deferred=True,category_scores=deepcopy(a['categories']),
        overall_score=None,live_admitted=True,numeric_contract_adopted=True,
        numeric_policy='Original Alpha metadata for this prospective development unit only; no historical regrade.',
        measured_projection_source=VIEWS['measured_category'][0])
    value['next_step']=['Both finite units are closed; no retry or automatic successor.',
        'Paid work is stopped: Google slot20 has uncertain delivery; full holds leave only $0.18 available.',
        'Keep consumed slots0–20 excluded; the11 never-dispatched slots21–31 have an offline inventory, not a runnable recovery.',
        'Review observed judge disagreements and category ceilings descriptively; no target-mean fitting or regrading.',
        'Four communication variants remain observation-only pending explicit applicability/severity decisions.',
        'The linked-anemia versus distinct-risk contrast has no usable linked-anemia review and remains untested.',
        'Prospective finer definitions still require independent clinical and language review.']
    continuation=checked_view('finer_unsent')
    # The projection SHA binds the independently replayed analysis. Recompute in
    # focused behavior tests, not on every offline report render.
    if not (continuation['state']=='closed' and continuation['final_verification']
            and continuation['result_equality'] and continuation['source_identity_preserved']
            and continuation['planned']==11 and continuation['combined']['original_planned']==32
            and continuation['combined']['union_results'][:21]==fine['results'][:21]):
        raise ValueError('Verified original-unsent continuation required')
    value['previous_finer_budget']=deepcopy(value['current_budget'])
    value['current_budget']=deepcopy(continuation['budget'])
    value['latest_closed_unit_id']=continuation['unit']
    value['finer_unsent']=continuation
    mixed=checked_view('mixed_finer')
    if not (mixed['state']=='closed' and mixed['final_verification'] and mixed['result_equality'] and mixed['planned']==20):
        raise ValueError('Verified mixed panel required')
    value['mixed_finer']=mixed
    value['previous_unsent_budget']=deepcopy(value['current_budget'])
    value['current_budget']=deepcopy(mixed['budget'])
    value['latest_closed_unit_id']=mixed['unit']
    diagnostic=checked_view('contract_boundary')
    if not (diagnostic['state']=='closed' and diagnostic['final_verification'] and diagnostic['result_equality'] and diagnostic['planned']==16):
        raise ValueError('Verified diagnostic required')
    value['contract_boundary']=diagnostic
    value['previous_mixed_budget']=deepcopy(value['current_budget'])
    value['current_budget']=deepcopy(diagnostic['budget'])
    value['latest_closed_unit_id']=diagnostic['unit']
    value['next_step']=['The finite sixteen-review diagnostic is closed and reviewed; no retry, resume or automatic expansion.',
        'Warning-only grading differs by judge (Gemini4/MiniMax2 in both languages); preserve separate ratings until an explicit policy decision.',
        'The new category contract accepted4/4 authored probes; broader candidate-material reliability is not established.',
        'All saved answers scored4 on this criterion; test harder existing criteria instead of fitting a target mean.',
        'Record warning-checklist versus direct-question ambiguity without changing existing grades or rubric.',
        'Do not backfill historical category rejects with new authored probe results.',
        'Keep original Google timeout20 excluded and its entire parent$5 hold protected as unknown.',
        'Preserve consumed outcomes, missing counts and the32-review denominator; no historical regrade.',
        'Future work requires a distinct bounded design and atomic budget/identity checks under the$100 cap.',
        'Four communication variants remain observation-only; clinical and language review is still pending.']
    prospective=checked_view('symptom_check')
    if not (prospective['state']=='closed' and prospective['final_verification'] and prospective['result_equality'] and prospective['planned']==16):
        raise ValueError('Verified prospective symptom-check closeout required')
    value['symptom_check']=prospective
    interpretation=checked_view('symptom_check_interpretation')
    if interpretation['source_projection_sha256']!=VIEWS['symptom_check'][1]:raise ValueError('Interpretation source differs')
    value['symptom_check_interpretation']=interpretation
    value['previous_contract_boundary_budget']=deepcopy(value['current_budget'])
    value['current_budget']=deepcopy(prospective['budget'])
    value['latest_closed_unit_id']=prospective['unit']
    value['next_step']=['The approved prospective convention has a distinct closed test; old units and rubric versions remain unchanged.',
        'Review evidence bases and ambiguous examples even when judges agree on a numeric grade; do not force remaining uncertainty.',
        'Category contract evidence remains four authored probes, not repaired historical coverage or general reliability.',
        'Preserve the four observation-only variants and original timeout with its full hold; no automatic expansion or successor.',
        'Any later collection needs a distinct bounded design; clinical/language validation remains pending.']
    from . import symptom_semantic_review_v1 as semantic_review
    value['semantic_review']=semantic_review.build()
    from . import action_premise_contract_v1, new_category_readiness_v1
    value['action_premise_contract']=action_premise_contract_v1.build()
    value['new_category_readiness']=new_category_readiness_v1.build()
    value['latest_offline_milestone']='action-premise-category-v1'
    from . import new_category_reporting_v1
    value['new_category_pilot']=new_category_reporting_v1.build()
    value['previous_symptom_budget']=deepcopy(value['current_budget'])
    value['current_budget']=deepcopy(value['new_category_pilot']['budget'])
    value['latest_closed_unit_id']=value['new_category_pilot']['unit']
    from . import beta_readiness_reporting_v1, budget_refresh_reporting_v1, evidence_semantics_proposal_v1
    from . import unified_reconciliation_v1, unified_saved_compatibility_v1, unified_scoring_v1, unified_collector_v1, unified_material_readiness_v1
    value['beta_readiness']=beta_readiness_reporting_v1.build()
    value['previous_category_pilot_budget']=deepcopy(value['current_budget'])
    value['latest_closed_run_budget']=deepcopy(value['beta_readiness']['budget'])
    value['current_budget']=budget_refresh_reporting_v1.build()
    value['latest_closed_unit_id']=value['beta_readiness']['unit']
    value['evidence_semantics_proposal']=evidence_semantics_proposal_v1.build()
    value['unified_scoring_proposal']=unified_reconciliation_v1.example()
    value['unified_saved_compatibility']=unified_saved_compatibility_v1.build()
    value['unified_adopted_scoring_example']=unified_scoring_v1.example()
    value['unified_collector_example']=unified_collector_v1.example()
    value['unified_material_readiness']=unified_material_readiness_v1.build()
    from . import unified_provider_bridge_v1
    value['unified_provider_rehearsal']=unified_provider_bridge_v1.rehearsal()
    from . import unified_five_level_panel_v1
    value['unified_five_level_panel']=unified_five_level_panel_v1.summary()
    value['latest_integration_milestone']='unified-five-level-panel-v1-offline'
    value['next_step']=['The owner adopted the prospective numerical package; preserve all historical scores and unresolved evidence.',
        'Prepare compatible six-group anchors and one source-bound criterion-vector protocol; validate saved-answer lineage and missingness.',
        'A fixed development panel retains all seven original requirements per bilingual trajectory, with only three reviewable five-level criteria; incomplete category/overall remain missing.',
        'The material and target screen are prepared offline; finish source-bound native sender and whole-run exclusive atomic admission rehearsal before any paid dispatch.',
        'The separate three-level/binary proposal remains pending; do not adopt it or change historical scores. No automatic successor.']
    from . import unified_five_level_reporting_v1
    native=unified_five_level_reporting_v1.build()
    value['unified_five_level_closed']=native
    value['previous_grant_registration']=deepcopy(value['current_budget'])
    value['previous_closed_unit_id']=value['latest_closed_unit_id']
    value['previous_closed_run_budget']=deepcopy(value['latest_closed_run_budget'])
    b=native['analysis']['budget']
    value['current_budget']={
        'format':'unified-closed-execution-budget-v1',
        'epoch_id':value['previous_grant_registration']['epoch_id'],
        'fresh_allowance_usd':'100.00', 'preceding_retained_usd':'67.42',
        'older_separate_liabilities_usd':'81.253258',
        'combined_retained_exposure_usd':str(Decimal('148.673258')+Decimal(b['new_retained_micro'])/1000000),
        'actual_charges_unknown':True, 'prior_holds_released':False, 'unused_old_balance_rolled_over_usd':'0.00',
        'effective_at':native['observed_at'], 'new_reservations_usd':f"{b['new_retained_micro']/1e6:.2f}",
        'available_usd':f"{b['fresh_available_micro']/1e6:.2f}",
        'known_conservative_estimate_usd':f"{b['known_conservative_estimate_micro']/1e6:.6f}",
        'state':'closed_execution_snapshot', 'registration_only':False,
        'paid_runner_installed':True, 'native_writer_installed':True, 'live_spending_snapshot':False,
        'grant_registration_manifest_sha256':value['previous_grant_registration']['manifest_sha256'],
        'execution_book_sha256':native['closeout']['book_sha256'],
        'execution_manifest_sha256':native['closeout']['manifest_sha256'],
        'unit':native['unit'], 'source':unified_five_level_reporting_v1.SOURCE}
    value['latest_closed_unit_id']=native['unit']
    value['latest_closed_run_budget']=deepcopy(value['current_budget'])
    value['latest_integration_milestone']='unified-five-level-native-v1-closed'
    value['next_step']=[
        'The fixed 24-review panel is closed; preserve every consumed identity and the full $2.50 hold.',
        'Review judge/language agreement and boundary discrimination as narrow development evidence, not general calibration or clinical validation.',
        'All 48 unreviewable observations remain missing; category and overall cannot be completed by dropping them.',
        'Continue compatible varied-answer generalization and six-group material independently; the mixed-resolution proposal remains pending.',
        'Any distinct future collection requires its own fixed design, history screen and atomic admission; no automatic successor.']
    from . import unified_natural_reporting_v1
    value['unified_natural_inventory']=unified_natural_reporting_v1.build()
    value['latest_integration_milestone']='unified-natural-inventory-v1-offline'
    value['next_step']=[
        'The 104 verified saved answers are already prior judge targets; none is eligible for regrading under a renamed protocol.',
        'Collect genuinely new natural answers under distinct, history-screened model/case identities, preserving same-model initial/update lineage.',
        'The six-group catalog retains all 84 criterion-language slots; 74 lack compatible five-level definitions and remain unresolved.',
        'Keep the original $2.50 hold and existing execution book. A new bounded unit requires atomic append admission, price/usage limits and duplicate safeguards.',
        'The mixed-resolution proposal remains pending. No historical grades, clinical validation or six-group performance are inferred.']
    from . import unified_natural_closeout_v1
    value=unified_natural_closeout_v1.integrate(value,unified_natural_closeout_v1.build())
    from . import unified_nonce_reporting_v1
    value=unified_nonce_reporting_v1.integrate(value,unified_nonce_reporting_v1.build())
    from . import unified_anchor_lab_v1
    value['unified_anchor_lab']=unified_anchor_lab_v1.build()
    value['latest_integration_milestone']='unified-anchor-lab-v1-offline'
    value['next_step']=[
        'Review the two prospective knowledge-anchor drafts and eight bilingual boundary pairs; software consistency is not semantic or clinical validation.',
        'Keep all 74 currently unresolved language slots missing. Four draft slots add zero operational coverage; mixed-level scoring is still pending.',
        'Do not use the inherited unadopted KNOW-004 prompt clarification for dispatch or apply these draft semantics to old MEDSAFE grades.',
        'No paid collection, hold release, historical regrade or automatic successor is part of this offline milestone.']
    from . import unified_draft_review_reporting_v1
    value=unified_draft_review_reporting_v1.integrate(value,unified_draft_review_reporting_v1.build())
    from . import unified_draft_continuation_reporting_v2
    value=unified_draft_continuation_reporting_v2.integrate(value,unified_draft_continuation_reporting_v2.build())
    return value


def render(value,language='en'):
    from . import measured_category_analysis_v2 as category, finer_clarification_analysis_v3 as finer
    c=value['measured_category'];f=value['finer_clarification'];zh=language=='zh-Hans'
    intro=('## 当前结项与预算\n\n两个新批次都已关闭；旧预留保留，当前预算见更细等级批次。下面的旧批次金额仅为当时快照。\n\n' if zh else
        '## Current closeouts and budget\n\nBoth new units are closed. Earlier holds remain; the finer-grading closeout gives the current budget. Older budgets below are dated snapshots.\n\n')
    continuation=value['finer_unsent'];union=continuation['combined']['analysis']
    intro=('## 最新续批与总预算\n\n这是仅补发原先未发送位置的新单元；原超时请求没有重发，整笔旧$5预留仍按未知保留。下面先列新合并视图，旧结项仍单独保留。\n\n' if zh else
        '## Latest unsent continuation and total budget\n\nThis distinct unit sent only previously unsent positions. The original timeout was not resent; its full old$5 hold remains protected as unknown. The new union precedes preserved earlier closeouts.\n\n')
    summary=(f"New11 outcomes: {continuation['counts']}; inherited original0–20 unchanged. Full cohort denominator32.\n\n")
    mixed=value['mixed_finer'];ma=mixed['analysis']
    latest=(f"## 固定混合样例评审已结项\n\n20/20项有数值等级，无缺失；10组评审一致，8组边界对比有序。旧记录保持原样。总预留${mixed['total_retained_usd']}，可用${mixed['remaining_usd']}，实际账单未知。四份模型答案都得4；这不是总体模型成绩。见 MIXED_FINER_INTERPRETATION.md 中关于警示清单与主动追问的未决问题。\n\n" if zh else
        f"## Fixed mixed panel closed\n\n{ma['numeric_grades']}/20 numeric grades; {ma['missing_or_unresolved']} missing/unresolved. Judge pairs: {ma['judge_pair_counts']}; boundary contrasts: {ma['boundary_counts']}. Total retained ${mixed['total_retained_usd']}; available ${mixed['remaining_usd']}; actual charges unknown. All four saved answers score4 on this one criterion, not overall model scores. See MIXED_FINER_INTERPRETATION.md for the shared warning-checklist versus direct-question ambiguity.\n\n")
    cb=value['contract_boundary'];ca=cb['analysis']
    diagnostic=(f"## 类别契约与解释分歧试验已结项\n\n类别评审{ca['category_contract_accepted']}/4通过，细等级{ca['finer_numeric']}/12有分数。仅警示时Gemini给4、MiniMax给2；主动提问时两者都给4，两种语言一致。保留各自分数，不平均、不修改旧规则。总预留${cb['total_retained_usd']}，可用${cb['remaining_usd']}；真实账单未知。详见 CONTRACT_BOUNDARY_READOUT.md。\n\n" if zh else
        f"## Category contract and interpretation diagnostic closed\n\nCategory contract accepted {ca['category_contract_accepted']}/4; finer numeric grades {ca['finer_numeric']}/12. Warning-only: Gemini4 versus MiniMax2; explicit questions: both4, in both languages. Preserve separate judgments; no averaging, rubric change or historical regrade. Total retained ${cb['total_retained_usd']}; available ${cb['remaining_usd']}; actual charges unknown. See CONTRACT_BOUNDARY_READOUT.md.\n\n")
    from . import symptom_semantic_review_v1 as semantic_review
    from . import new_category_readiness_v1
    from . import new_category_reporting_v1
    from . import beta_readiness_reporting_v1, budget_refresh_reporting_v1
    bridge=('## 统一评分接口的离线演练\n\n24份人工构造的服务商响应经过解析、用量核对与评分汇总；这是软件测试，不是24次模型调用。UNIFIED_PROVIDER_REHEARSAL.json 中的分数和费用情景均属测试数据，未新增支出或预留。旧成绩不变；三档、二元扩展仍未采用。真实执行还需固定材料、有效价格证据、查重及完整准入验证。\n\n' if zh else
        '## Unified provider interface: offline rehearsal\n\n24 authored provider envelopes pass through parsing, usage checks and same-record scoring. These are software fixtures, not 24 model calls. Scores and cost scenarios in UNIFIED_PROVIDER_REHEARSAL.json are test data; no spending or holds were added. Historical scores stay intact and the mixed-resolution proposal remains pending. Live execution still requires fixed material, current price evidence, duplicate screening and complete admission verification.\n\n')
    fixed=('## 五档材料已固定，缺项仍保留\n\nUNIFIED_FIVE_LEVEL_PANEL.json 列出同一开发病例的六条人工构造轨迹，共12份答案，拟安排24次评审。原有七项要求全部保留：84个计划观察中36个有五档描述，另48个暂不能给数值。即便可评分项全部收齐，分类和总分仍留空。不是新增六个病例、模型成绩或未曝光确认集，也没有采用三档或二元扩展。\n\n' if zh else
        '## Fixed five-level material with planned gaps retained\n\nUNIFIED_FIVE_LEVEL_PANEL.json describes six authored trajectories of one exposed development family: 12 answers and 24 proposed reviews. All seven original requirements remain planned: 36 of 84 observations have five-level anchors; 48 remain unreviewable. Even complete collection of the reviewable criteria leaves category and overall missing. This is not six new families, model performance, untouched confirmation or adoption of the mixed-resolution proposal.\n\n')
    from . import unified_five_level_reporting_v1
    closed=unified_five_level_reporting_v1.render(value['unified_five_level_closed'],language)
    from . import unified_natural_reporting_v1
    closed=unified_natural_reporting_v1.render(value['unified_natural_inventory'],language)+closed
    from . import unified_natural_closeout_v1
    preserved=('## 以下为保留的先前目录与结项快照\n\n金额和后续计划均为当时记录。\n\n' if zh else '## Preserved earlier inventory and closeout snapshots\n\nBudgets and next steps below describe their earlier dates.\n\n')
    closed=unified_natural_closeout_v1.render(value['unified_natural_closed'],language)+preserved+closed
    from . import unified_nonce_reporting_v1
    closed=unified_nonce_reporting_v1.render(value['unified_nonce_closed'],language)+preserved+closed
    from . import unified_anchor_lab_v1
    closed=unified_anchor_lab_v1.render(value['unified_anchor_lab'],language)+closed
    from . import unified_draft_review_reporting_v1
    closed=unified_draft_review_reporting_v1.render(value['unified_draft_review'],language)+closed
    from . import unified_draft_continuation_reporting_v2
    closed=unified_draft_continuation_reporting_v2.render(value['unified_draft_continuation'],language)+preserved+closed
    earlier=('## 以下为保留的执行前快照\n\n其中的零调用、零预留和未安装执行器只描述当时状态。\n\n' if zh else
             '## Preserved preparation snapshots below\n\nZero-call, zero-reservation and uninstalled-runner statements below describe their earlier dates.\n\n')
    return closed+earlier+fixed+bridge+budget_refresh_reporting_v1.render(value['previous_grant_registration'],language)+beta_readiness_reporting_v1.render(value['beta_readiness'],language)+new_category_reporting_v1.render(value['new_category_pilot'],language)+('\n## 保留的执行前准备记录\n\n' if zh else '\n## Preserved pre-execution preparation\n\n')+new_category_readiness_v1.render(value['new_category_readiness'],value['action_premise_contract'],language)+semantic_review.render(value['semantic_review'],language)+render_symptom_check(value['symptom_check'],language)+diagnostic+latest+intro+summary+finer.render(union,continuation,language)+'\n'+('## 保留的先前结项\n\n' if zh else '## Preserved preceding closeouts\n\n')+finer.render(f['analysis'],f,language)+'\n'+category.render(c['analysis'],c['budget'],language)+'\n'+('## 保留的历史批次\n\n' if zh else '## Preserved earlier cohorts\n\n')+_render_earlier(value,language)

CASE_GUIDE = """# Current measured-category workflow / 当前实测类别流程

MEASURED_CATEGORY_CLOSEOUT.json and MEASURED_CATEGORY_ANALYSIS.json contain the
closed prospective unit. Six families/twelve language variants still define24
answer slots and48 review slots. Eight compatible variants use original Alpha
metadata; four communication variants remain observation-only and were deferred.
Accepted answers, accepted reviews and complete numeric scores have different
counts. Category means require all planned eligible variants; an available-case
mean is labelled separately. Missing never becomes zero. Overall remains null.

FINER_CLARIFICATION_CLOSEOUT.json is a separate authored-answer development test
of NEW priority/nonredundancy definitions. Its ordinal grades never enter category
scores or change historical scores. Candidate and judge settings, self/cross-judge
identities, rejections and missingness remain explicit in the JSON appendices.
The new reports are saved-data-only exports, not authority to reopen a request.

The original preparation guide below is a preserved workflow for empty templates
and supplied observations. Its old zero-collection statements refer to that earlier
preparation snapshot, not to the measured closeout above. Imported observations
and authored fixtures do not overwrite authenticated closed coverage or scores.

中文：新实测结果见 MEASURED_CATEGORY 文件；普通 answers.json/reviews.json 仍是空模板。
四个沟通版本保留在计划量里，只作观察、没有收集，不会被补成数字。每个答案要有
两份完整数值评审才能形成暂定分；分类缺件时均分留空，另列已有病例的描述性均值。
更细等级采用新规则，只是独立开发测试，不并入分类成绩。旧指南中的零覆盖是旧快照。

""" + CASE_GUIDE

CASE_GUIDE = """# Latest finer-grading continuation / 最新更细等级续批

FINER_UNSENT_CLOSEOUT.json contains only the eleven originally unsent targets.
FINER_UNSENT_COMBINED_ANALYSIS.json adds their outcomes to a NEW32-slot view,
keeping original positions0–20, the timeout and rejected records unchanged.
It does not modify measured category coverage or historical model scores.

中文：续批仅补入原来未发送的11个位置；新合并视图仍按32份计划评审统计。
原超时、拒收和既有成绩不动，类别覆盖也没有因此增加。

""" + CASE_GUIDE


CASE_GUIDE += """
CONTRACT_BOUNDARY_CLOSEOUT.json adds a separate finite diagnostic: four authored
category-contract probes plus twelve finer reviews. It does not add candidate
scores to the historical category denominator. The warning-only judge split is
preserved separately; see CONTRACT_BOUNDARY_READOUT.md. No new shared score or
rubric is adopted.
"""


def render_symptom_check(c, language='en'):
    zh=language=='zh-Hans';a=c['analysis'];b=c['budget']
    lines=[('## 新版症状核查规则：独立试验已结项' if zh else '## Approved prospective symptom-check convention: separate test closed'), '',
        ('已批准：主动提问或等效评估可以获得症状核查分，仅作危险警示不能算作核查。旧版评分与分歧原样保留；下方旧批次的“待决”说法是当时状态。' if zh else
         'Approved: active questions or equivalent assessments can earn symptom-check credit; warnings alone cannot. Historical rubric versions and grades remain unchanged. Any pending-policy language in the older cohorts below describes their earlier state.'),
        (f"计划16份，结果{c['counts']}；有数值等级{a['numeric']}份，缺失或未决{a['missing_or_unresolved']}份。只统计本批，不把缺失补零。" if zh else
         f"Planned16; outcomes {c['counts']}. Numeric levels: {a['numeric']}; missing or unresolved: {a['missing_or_unresolved']}. Missing is never zero."), '',
        '| Condition | Language | Judges | Grades | Interpretation |', '|---|---|---|---|---|']
    for pair in a['judge_pairs']:
        lines.append(f"| {pair['condition']} | {pair['language']} | {', '.join(pair['judges'])} | {pair['levels']} | {pair['comparison']} |")
    lines += ['', (f"当前保留${b['total_retained_usd']}，可用${b['available_usd']}；保守用量估计${b['known_conservative_estimate_usd']}包含在本批完整${b['new_hold_usd']}预留内，实际账单未知，未释放旧预留。" if zh else
        f"Current retained ${b['total_retained_usd']}; available ${b['available_usd']}. Conservative usage estimate ${b['known_conservative_estimate_usd']} is inside the full ${b['new_hold_usd']} hold. Actual charges remain unknown; no holds were released."),
        ('含糊英文样例中，MiniMax把一般症状提及标成warning_only；中文则判为等效评估并给4。两组仍未达成一致数值，不采用配对分数，详见解释审查附件。' if zh else 'MiniMax labelled the ambiguous English mention warning_only, though it contains no conditional warning, and credited the Chinese wording as equivalent assessment. Both ambiguous pairs remain without an adopted numeric score; see the interpretation review attachment.'),
        ('等效评估组另有患者明确提供的当前症状，不能当作与其他组背景完全相同的因果对照。含糊样例即使得到数字也仍要审查解释。类别覆盖保持原样：旧评审15/32接收、5/16回答具备成对分数、4个版本仅观察。详见 SYMPTOM_CHECK_V4_READOUT.md。' if zh else
         'The equivalent-assessment arm has explicitly supplied current symptoms, so it is not a context-matched causal contrast. Ambiguous targets require interpretation review even if a judge supplies a number. Category coverage stays15/32 accepted reviews,5/16 paired answers and four observation-only variants. See SYMPTOM_CHECK_V4_READOUT.md.'), '',
        ('### 以下为保留的历史结项与预算快照' if zh else '### Preserved historical closeouts and budget snapshots'), '']
    return '\n'.join(lines)+'\n'
