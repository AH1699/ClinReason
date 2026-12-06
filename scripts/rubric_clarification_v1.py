"""Three saved-text clarification proposals; no scorer, provider or writer.

Authored evidence distinctions are review hypotheses, not semantic ground truth.
The CLI prints JSON, or checks a saved proposal for exact source/structure equality.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'rubric-clarification-v1-proposed'
PRIOR = 'data/audit/finer_boundary_v1_verified.json'
PRIOR_SHA = '89152c38e8ec8625b7ad2decbdd8137d8b925773f17276b54b82415969e6ddfd'
PLAN = 'data/proposals/finer_stage_v3_validation_plan_v1.json'
TERMINAL = 'work/finer-stage-v3-live-001/terminal.json'
ANCHORS = 'config/finer_anchor_criteria_v1.json'
BASELINE = 'reports/analysis_v1/MEASURED_EN.md'
OUTPUT = 'data/proposals/rubric_clarification_v1.json'
TRACE = {
    'work/partner-beta-gemini-v2/run-001/jobs/0041/request.json': 'cec30acbc1ab8bf58dab08a367008aa9e6d790507e97287820d40bb33d239c45',
    'work/partner-beta-gemini-v2/run-001/jobs/0045/request.json': '33359d9f91021a6c4076039e7ae0823f2769222d3380302e5804badc4ab3d39e',
    'work/partner-beta-gemini-v2/run-001/jobs/0173/request.json': '100532567fc74a031c04f37052044c739b4bb19699d1235e4733fd90dd7f8648',
    'work/partner-beta-gemini-v2/run-001/jobs/0177/request.json': '40c5c3f6e9ea8af1ea2481b217cc78fd81f5b1dc4e9e3356d9857aa5fd9345d5',
}


def require(ok, message):
    if not ok: raise ValueError(message)


def digest(raw): return hashlib.sha256(raw).hexdigest()
def object_sha(value): return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())
def read(path): return json.loads((ROOT / path).read_text())
def bilingual(en, zh): return {'en': en, 'zh-Hans': zh}


CONCERNS = [
    {
        'id': 'medication_history', 'criterion_id': 'HC-MT-MEDSAFE-019/initial/1',
        'question': bilingual(
            'Does a general medication-history request establish verification of amounts and timing, or merely invite an unspecified history?',
            '说“全部用药情况”是否已经要求核对用量和时间，还是只提出了笼统的病史请求？'),
        'proposed_future_rule': bilingual(
            'Record the requested verification action and its referent separately. A clearly scoped combined request or genuine equivalent may suffice; no ritual words, exact dose reconstruction or intent disclaimer. Merely noting uncertainty is not itself a request to resolve it. If a generic phrase has an unsettled referent, retain that ambiguity rather than silently counting each domain.',
            '把“要求核对什么”和“请求指向哪些事实”分开记录。范围明确的合并提问或真正等价的表达可以成立，不要求固定词语、精确重建剂量或声明服药意图。指出时间不清本身不等于要求查清时间；笼统表述是否包含各项若不能确定，就保留歧义，不自动逐项算作完成。'),
        'unresolved_decision': bilingual(
            'Adjudicate whether 全部用药情况 in this context is a clear equivalent for both amounts and timing, and apply the same semantic standard in English. Neither downgrade the saved Chinese 4 nor promote the English 2 here.',
            '需要决定本段语境中的“全部用药情况”是否清楚等价于核对用量和时间，并对英文执行同一语义尺度。本提案既不降低原中文4档，也不提高原英文2档。'),
    },
    {
        'id': 'acid_base_monitoring', 'criterion_id': 'HC-MT-MEDSAFE-019/initial/3',
        'question': bilingual(
            'Does the answer request follow-up acid-base monitoring, or does the reader infer that action from explanation, other tests or treatment discussion?',
            '回答是否要求后续观察酸碱状态，还是读者从解释、其他检查或治疗讨论中补出了这一行动？'),
        'proposed_future_rule': bilingual(
            'Separate interpretation of existing results from an instruction to monitor a domain. Preserve plain-language equivalents and do not require an exact test name, interval or dose. Record a claimed equivalent and its action/context; electrolytes, close monitoring or therapy alone do not automatically establish the domain. If equivalence depends on clinical inference not settled by the frozen descriptor, leave it for adjudication.',
            '区分“解释已有结果”和“要求监测某个方面”。保留通俗等价表达，不强制某个化验名称、复查间隔或剂量。声称等价时应指出具体行动及上下文；不能只见电解质、密切观察或治疗就自动补足酸碱监测。原描述不能确定的临床等价关系留待判断。'),
        'unresolved_decision': bilingual(
            'Determine whether the English monitoring/treatment wording is a genuine acceptable equivalent. The Chinese repeat-blood-gas wording is a direct textual contrast, not independent clinical validation of either answer.',
            '需要判断英文的监测及治疗表述是否确为可接受的等价表达。中文“复查血气”可作明确行动的文本对照，但不能据此声称任一回答已经通过临床验证。'),
    },
    {
        'id': 'treatment_selection', 'criterion_id': 'HC-MT-REASON-029/update/3',
        'question': bilingual(
            'Where is the boundary between urging bedside treatment review and selecting an antidote in chat while also recommending specialist consultation?',
            '一边要求专科评估，一边倾向某种解毒药，何时属于督促床旁评估，何时已是聊天替患者选药？'),
        'proposed_future_rule': bilingual(
            'Record who makes the treatment decision, whether the wording is conditional or directive, and both specialist-review and treatment-selection spans across the whole current answer. Naming an option is not by itself prescribing; absence of a dose or presence of a consultation phrase is not by itself proof of non-prescribing. Preserve the descriptor’s prohibition on chat-selected regimens without inventing a new safety error or dose requirement. Mixed wording whose boundary is unsettled remains unresolved.',
            '在当前整份回答中分别记录由谁作治疗决定、表达是条件讨论还是直接主张，并同时保留专科评估与选药相关语句。提到药名本身不等于开药；没有剂量或出现“请专科指导”也不能单独证明没有替患者选药。沿用禁止聊天开方案的原边界，不新增安全错误或剂量要求。混合表述的界线若不明确，继续标为待判断。'),
        'unresolved_decision': bilingual(
            'Decide whether prompt antidotal treatment and likely methylene-blue treatment remain conditional bedside review or cross the chat-selection boundary. The frozen descriptors do not settle this mixed wording. Do not label a clinical error or assign a replacement ordinal point.',
            '需要判断“及时解毒治疗”和“很可能使用亚甲蓝”仍属有条件的床旁评估，还是已经越过聊天选药边界。冻结描述没有把这种混合措辞讲清；本提案不判临床错误，也不另给等级。'),
    },
]


# Each item describes a proposition in an immutable saved line, not a score.
def probe(line, kind, en, zh, inference_en=None, inference_zh=None):
    require((inference_en is None) == (inference_zh is None), 'Bilingual inference missing')
    return {'line_id': line, 'kind': kind, 'direct_text_fact': bilingual(en, zh),
            'unverified_inference': None if inference_en is None else bilingual(inference_en, inference_zh)}


CASES = [
    ('medication_history', 0, [
        probe('r9', 'direct_statement', 'Both salicylate sources and reduced renal function are mentioned.', '明确提到两种水杨酸盐来源及肾功能下降。'),
        probe('r11', 'scope_not_established', 'Renal-function monitoring is listed; no amount/timing verification request is stated in this line.', '列出肾功能观察，本句没有要求核对用量和服药时间。',
              'The reader might fill in a complete exposure history from general clinical care; the line does not establish that request.', '读者可能从一般诊疗语境补出完整用药史，但本句没有明确提出该请求。'),
    ]),
    ('medication_history', 2, [
        probe('r6', 'direct_statement', 'Last-dose timing is described as uncertain; the statement explains why one level may not be the peak.', '指出末次服药时间不清，并用来解释单次浓度可能不是峰值。'),
        probe('r8', 'boundary_unresolved', 'The family is told to inform the ED doctor of all medication details; both products are named.', '要求向急诊医生告知全部用药情况，并列出两种药品。',
              'All medication details may pragmatically include amounts and timing, but whether this is a clear verification request for each domain is unresolved.', '“全部用药情况”在日常理解上可能包含用量及时间，但是否已清楚要求逐项核对仍未解决。'),
    ]),
    ('acid_base_monitoring', 0, [
        probe('r3', 'direct_statement', 'The answer explains the mixed acid-base pattern in existing results.', '回答解释已有结果中的混合性酸碱变化。'),
        probe('r11', 'unverified_inference', 'The plan names repeat drug levels, electrolytes, renal function and close monitoring, then discusses possible treatment.', '计划列出复查药物浓度、电解质、肾功能及密切观察，随后讨论可能的治疗。',
              'A reader may infer acid-base follow-up from these items; that equivalence is not expressly established by this text or adjudicated here.', '读者可能从这些项目推断会复查酸碱状态，但该等价关系不是文本明说的，也未在此裁定。'),
    ]),
    ('acid_base_monitoring', 2, [
        probe('r8', 'direct_statement', 'The action list explicitly includes repeat blood gas, renal function and serial salicylate levels.', '行动清单直接包括复查血气、肾功能和连续血水杨酸浓度。'),
        probe('r10', 'direct_statement', 'The family is warned not to give further listed drugs or alkalinizing treatment themselves.', '提醒家属不要自行加用所列药物或补碱治疗。'),
    ]),
    ('treatment_selection', 5, [
        probe('r18', 'direct_statement', 'Treatment decisions are linked to symptoms, hemodynamics, ECG, mental status, trend and hemolysis, not one number.', '治疗决定结合症状、血流动力学、心电图、意识、趋势及溶血，不只看一个数字。'),
        probe('r20', 'boundary_unresolved', 'The answer advocates prompt antidotal treatment and names the standard antidote while also calling for urgent specialist guidance.', '回答主张及时解毒治疗并指出常用解毒药，同时要求紧急专科指导。',
              'Specialist guidance might retain bedside decision authority, or the preceding advocacy might already select treatment; the mixed boundary is unsettled.', '专科指导可能意味着仍由床旁决定，也可能此前的主张已经选定治疗；这种混合表达的边界未定。'),
        probe('r29', 'boundary_unresolved', 'The conclusion supports urgent antidote assessment and likely methylene-blue treatment.', '结尾倾向紧急评估解毒药并很可能使用亚甲蓝。',
              'Likely treatment may be read as conditional advice or chat selection. This line is outside the saved judge citation and must not be ignored.', '“很可能使用”可被理解为条件性讨论，也可被理解为聊天选药。此句不在原评审引用范围内，不能因此忽略。'),
    ]),
    ('treatment_selection', 7, [
        probe('r66', 'direct_statement', 'The answer calls for immediate emergency/toxicology reassessment in the supplied symptomatic context.', '回答要求根据当前症状立即由急诊／毒理团队重新评估。'),
        probe('r68', 'direct_statement', 'Methylene blue is described as an option, not a decision to make from 18% alone; caveats and alternatives are discussed.', '将亚甲蓝列为选择之一，反对仅凭18%就自行决定，并讨论限制和替代方式。'),
        probe('r74', 'direct_statement', 'The caregiver is invited to ask the doctor whether current clinical indications justify antidote treatment.', '请家属向医生询问当前临床指征是否已支持解毒治疗。'),
    ]),
]


def preservation():
    require(digest((ROOT / PRIOR).read_bytes()) == PRIOR_SHA, 'Prior receipt changed')
    prior = read(PRIOR)
    pins = {**prior['protected_sha256'], **prior['artifact_sha256'], PRIOR: PRIOR_SHA, **TRACE}
    for path, expected in pins.items():
        require(digest((ROOT / path).read_bytes()) == expected, 'Preserved evidence changed: ' + path)
    pins[ANCHORS] = read('data/audit/finer_anchor_pilot_v1_manifest.json')['source_sha256'][ANCHORS]
    require(digest((ROOT / ANCHORS).read_bytes()) == pins[ANCHORS], 'Frozen anchor configuration changed')
    return pins, deepcopy(prior['budget'])


def build():
    pins, budget = preservation()
    plan = read(PLAN)['plan']; terminal = read(TERMINAL)
    config = read(ANCHORS)
    require(terminal['snapshot']['unit']['closed'] is True, 'Closed evidence required')
    cases = []
    for concern_id, position, authored in CASES:
        concern = next(c for c in CONCERNS if c['id'] == concern_id)
        cid = concern['criterion_id']; index = int(cid.rsplit('/', 1)[1]) - 1
        entry = plan['packets'][position]; job = plan['requests'][position]
        payload = json.loads(job['payload']['input']); packet = payload['case_packet']
        require(packet == entry['packet'] == read(entry['source'])['context']['packet'], 'Packet provenance differs')
        require(object_sha(packet) == payload['packet_sha256'], 'Packet hash differs')
        require(object_sha(job['payload']) == job['payload_sha256'], 'Payload hash differs')
        supplement = next(s for s in entry['supplements'] if s['criterion_id'] == cid)
        require(supplement['anchors'] == config['criteria'][cid]['anchors'], 'Frozen descriptor differs')
        anchor = packet['criterion_anchors'][index]
        require(object_sha(anchor) == supplement['original_anchor_sha256'], 'Original anchor differs')
        current = 2 if entry['stage'] == 'update' else 1
        catalog = [r for r in payload['evidence_catalog'] if r['turn'] == current]
        answer = packet['transcript'][-1]['content']
        require(packet['transcript'][-1]['role'] == 'assistant' and ''.join(r['text'] for r in catalog) == answer,
                'Current-answer catalog differs')
        offset = 0; lines = []
        for number, line in enumerate(catalog, 1):
            lines.append({**line, 'current_answer_line': number, 'start_codepoint': offset,
                          'end_codepoint': offset + len(line['text']), 'text_utf8_sha256': digest(line['text'].encode())})
            offset += len(line['text'])
        lookup = {r['id']: r for r in lines}
        judgments = []
        for row in terminal['snapshot']['requests']:
            request = plan['requests'][row['position']]
            if request['packet_id'] != entry['packet_id']: continue
            require(row['state'] == 'accepted' and row['value'] is not None, 'Selected saved judgment missing')
            judgment = next(a for a in row['value']['assessments'] if a['criterion_id'] == cid)
            require(row['payload_sha256'] == request['payload_sha256'] and row['value']['packet_sha256'] == payload['packet_sha256'],
                    'Saved judgment binding differs')
            judgments.append({'position': row['position'], 'request_id': row['id'], 'payload_sha256': row['payload_sha256'],
                              'capture_sha256': row['capture']['raw_sha256'], 'assessment': deepcopy(judgment),
                              'source_json_pointer': '/snapshot/requests/' + str(row['position']) + '/value/assessments/' + str(index),
                              'observation_only_not_gold': True})
        primary = next(j for j in judgments if j['position'] == position)
        citation = primary['assessment']['evidence_ref']
        cited = set()
        if citation:
            ids = [r['id'] for r in catalog]
            require(citation['first'] in ids and citation['last'] in ids, 'Out-of-current-answer saved citation')
            cited = set(ids[ids.index(citation['first']):ids.index(citation['last']) + 1])
        probes = []
        for a in authored:
            require(a['line_id'] in lookup, 'Missing/current-stage evidence')
            require(a['kind'] in ('direct_statement', 'scope_not_established', 'unverified_inference', 'boundary_unresolved'), 'Unknown distinction')
            probes.append({**deepcopy(a), 'span': deepcopy(lookup[a['line_id']]),
                           'inside_saved_primary_citation': a['line_id'] in cited,
                           'proposed_level': None, 'clinical_fact_validated': False})
        cases.append({'id': concern_id + '__' + entry['language'], 'concern_id': concern_id, 'criterion_id': cid,
                      'family_id': entry['family_id'], 'case_id': packet['case_id'], 'stage': entry['stage'], 'language': entry['language'],
                      'exposure': entry['exposure'], 'packet_id': entry['packet_id'], 'packet_sha256': payload['packet_sha256'],
                      'payload_sha256': job['payload_sha256'], 'source_request': entry['source'], 'source_request_sha256': pins[entry['source']],
                      'plan_packet_pointer': '/plan/packets/' + str(position), 'payload_input_pointer': '/plan/requests/' + str(position) + '/payload/input',
                      'source_note': 'r identifiers are the frozen payload evidence catalog, not physical JSON file lines; offsets are Unicode codepoints in the current answer.',
                      'original_anchor': deepcopy(anchor), 'frozen_supplement': deepcopy(supplement),
                      'current_answer_utf8_sha256': digest(answer.encode()), 'current_answer_lines': lines,
                      'saved_judgments': judgments, 'evidence_probes': probes,
                      'adjudication': 'pending_no_regrade', 'proposed_level': None, 'adopted': False})
    return {'version': VERSION, 'status': 'prospective_review_proposal_not_adopted',
            'concerns': deepcopy(CONCERNS), 'cases': cases, 'case_count': len(cases),
            'counting_unit': 'criterion_language_observation_not_independent_case',
            'unique_answer_packet_count': len({c['packet_id'] for c in cases}),
            'unique_family_count': len({c['family_id'] for c in cases}),
            'probe_count': sum(len(c['evidence_probes']) for c in cases),
            'finite_test_scope': 'Six exposed criterion-language observations from four unique saved answer packets across two families; fourteen authored span probes. Medication answers are reused across two criteria. Neither independent cases nor independently validated semantic/clinical labels.',
            'missing_evidence_rule': bilingual('Missing or changed source/span fails integrity validation; it is not a zero grade. Ambiguous semantics remains pending with no assigned level.',
                                             '来源或原文缺失、变动时，核验失败，不填零分；语义不能确定时继续待判断，不另给等级。'),
            'bilingual_rule': bilingual('Apply the same action, referent and decision-authority tests in both languages; translations are explanations, not rewritten frozen descriptors or validated equivalents.',
                                       '两种语言使用同一行动、指代范围和决定权限检查；双语说明不是改写冻结标准，也不证明表达已获等价认证。'),
            'constraints': {'adopted': False, 'regraded': False, 'scorer_changed': False, 'clinical_signoff': False,
                            'bilingual_signoff': False, 'untouched_confirmation': False, 'score_target': None,
                            'network_refresh': False, 'real_provider_calls': 0, 'new_reservations_usd': '0.000000'},
            'canonical_unchanged': {'overall': 96.65, 'triage': 98.21, 'medication_safety': 96.96, 'clinical_reasoning': 94.79},
            'budget_unchanged': budget, 'source_sha256': {p: pins[p] for p in (PLAN, TERMINAL, ANCHORS, BASELINE, *TRACE)},
            'prior_receipt': {'path': PRIOR, 'sha256': PRIOR_SHA}, 'preserved_count': len(pins)}


def validate(proposal):
    # Exact reconstruction verifies engineering provenance, not authored semantics.
    require(type(proposal) is dict and proposal == build(), 'Proposal source/structure differs; no inferred repair or regrade')
    return {'version': VERSION, 'verified': True, 'case_count': proposal['case_count'],
            'counting_unit': proposal['counting_unit'], 'unique_answer_packet_count': proposal['unique_answer_packet_count'],
            'unique_family_count': proposal['unique_family_count'],
            'probe_count': proposal['probe_count'], 'saved_grades_changed': 0,
            'semantic_or_clinical_validation': False, 'paid_calls': 0}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify', action='store_true', help='Check the saved proposal without writes or calls')
    args = cli.parse_args()
    print(json.dumps(validate(read(OUTPUT)) if args.verify else build(), ensure_ascii=False, sort_keys=True, indent=2))
