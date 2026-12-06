"""Fixed two-observation preliminary review of saved answers, never regrading."""
from copy import deepcopy
import json

from . import annotation_disagreement_v1 as view
from scripts.partner_beta_evidence import tree_hash

c = view.c
p = c.p
VERSION = 'preliminary-annotation-review-v1'
PARENT = 'data/audit/annotation_disagreement_v1_verified.json'
PARENT_SHA = '9e9097a3fc91156a4faf61aedcddf6742c27edc1a14489eda0afbd9f6615a0d2'
SELECTION = 'data/proposals/preliminary_annotation_review_v1_selection.json'
SELECTION_SHA = 'a1b27e5206570a92be679a4e59b5eb17e3d0b71468872d108589a98d2a6dc4ff'
NOTES = 'data/proposals/preliminary_annotation_review_v1_notes.json'
NOTES_SHA = 'e6a9cc2ae85ccc128f41856c332e5f4e8020ebfa1825def2b64f28a28f154fa5'
INVENTORY = 'data/proposals/unresolved_anchor_support_v2.json'
PILOT = 'data/audit/finer_anchor_pilot_v1_manifest.json'
RUN = 'work/partner-beta-gemini-v2/run-001'
CLOSEOUT = 'data/audit/gemini_primary_v2_closeout.json'
IDS = (c.CRITERION+'/en', c.CRITERION+'/zh-Hans')
POSITIONS = {'en': (4, '0171', '0170'), 'zh-Hans': (6, '0175', '0174')}


def sealed(path, digest):
    p.require(p.digest(p.ROOT/path) == digest, 'Sealed source changed: '+path)
    value = p.read(p.ROOT/path)
    p.require(p.digest(p.ROOT/path) == digest, 'Source changed during read: '+path)
    return value


def source_context():
    # Check the pre-inspection selection before opening any saved answer source.
    selection = sealed(SELECTION, SELECTION_SHA)
    p.require(selection['selected_observation_ids'] == list(IDS) and selection['selected_planned_observations'] == 2
              and selection['original_unresolved_primary_observations'] == 30
              and selection['unselected_observations'] == 28, 'Fixed selection/denominators changed')
    parent = sealed(PARENT, PARENT_SHA)
    pins = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    notes = sealed(NOTES, NOTES_SHA)
    p.require(notes['selection_sha256'] == SELECTION_SHA, 'Notes not bound to selection')
    closeout = sealed(CLOSEOUT, pins[CLOSEOUT])
    expected_tree = (closeout['run_tree']['files'], closeout['run_tree']['sha256'])
    p.require(tree_hash(p.ROOT/RUN) == expected_tree, 'Original closed candidate tree changed')
    definition = view.saved_examples()['definition']
    p.require(p.sha(definition) == selection['existing_definition_sha256'], 'Selected definition differs')
    values = {name: sealed(name, pins[name]) for name in (INVENTORY, PILOT, RUN+'/manifest.json', RUN+'/report.json')}
    return selection, parent, pins, notes, definition, values, expected_tree


def preservation():
    parent = sealed(PARENT, PARENT_SHA)
    files = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/path) == want for path, want in files.items()), 'Protected history changed')
    ledgers = {path: p.digest(p.ROOT/path) for path in c.previous.source_bindings.old.DiskEvidence().ledgers()}
    p.require(ledgers == parent['actual_ledger_inventory_sha256'] and len(ledgers) == 24, 'Actual liability inventory changed')
    closeout = sealed(CLOSEOUT, files[CLOSEOUT]); tree = tree_hash(p.ROOT/RUN)
    p.require(tree == (closeout['run_tree']['files'], closeout['run_tree']['sha256']), 'Original candidate tree changed')
    return {'files': files, 'ledgers': ledgers, 'cost': deepcopy(parent['cost']), 'original_candidate_tree': tree,
            'parent_qualification': parent['parent']['inherited_generic_qualification']}


def actual_answer(row, packet, language, pins, values, tree):
    position, judge_job, candidate_job = POSITIONS[language]
    judge_path = RUN+'/jobs/'+judge_job+'/request.json'
    judge = sealed(judge_path, pins[judge_path])
    p.require(judge['context']['packet'] == packet and judge['row']['kind'] == 'judge_first', 'Original judge packet differs')
    prefix = RUN+'/jobs/'+candidate_job
    paths = {key: prefix+'/'+name for key, name in (
        ('request', 'request.json'), ('outcome', 'outcome.json'), ('capture', 'transport/capture.json'), ('raw', 'transport/raw.bin'))}
    # These exact members are authenticated by the *pre-existing* closed-tree
    # digest, not by fresh hashes or mere directory membership. Check again below.
    request, outcome, capture = (p.read(p.ROOT/paths[k]) for k in ('request', 'outcome', 'capture'))
    raw_bytes = (p.ROOT/paths['raw']).read_bytes(); raw = json.loads(raw_bytes)
    cell = values[RUN+'/manifest.json']['cells'][judge['row']['cell_id']]
    expected_cell = {'candidate_model': 'MiniMax-M3.1-Flash', 'family_id': 'HC-MT-REASON-029', 'language': language}
    p.require(cell == expected_cell and request['row']['kind'] == 'candidate' and request['row']['stage'] == 'initial'
              and request['row']['cell_id'] == judge['row']['cell_id'] and request['row']['model'] == cell['candidate_model']
              and request['context']['provider'] == 'minimax' and request['context']['model'] == cell['candidate_model'], 'Candidate identity differs')
    p.require(judge['row']['dependencies'] == [request['row']['id']] and outcome['job_id'] == request['row']['id'], 'Candidate dependency differs')
    journal = next(x for x in values[RUN+'/report.json']['budget']['requests'] if x['position'] == int(candidate_job))
    p.require(values[RUN+'/manifest.json']['rows'][request['slot']] == request['row']
              and journal['id'] == request['logical_id'] == outcome['logical_id'] == capture['request_id']
              and journal['state'] == outcome['status'] == 'accepted' and journal['attempt'] == outcome['attempt'] == request['attempt'] == 0
              and journal['payload_hash'] == p.sha(request['context']['payload']), 'Accepted candidate record differs')
    p.require(outcome['failure_category'] is None and not outcome['recoverable'] and capture['http_status'] == 200
              and capture['complete_body'] is True and capture['simulation_only'] is False
              and capture['response_bytes'] == len(raw_bytes)
              and capture['raw_sha256'] == outcome['raw_sha256'] == p.digest(p.ROOT/paths['raw']), 'Incomplete or uncertain capture')
    p.require(len(raw['choices']) == 1 and raw['choices'][0]['finish_reason'] == 'stop'
              and raw['model'] == cell['candidate_model'], 'Truncated/non-matching model output')
    text = packet['transcript'][1]['content']
    p.require(outcome['result']['text'] == raw['choices'][0]['message']['content'] == text, 'Saved answer text differs across sources')
    p.require(tree_hash(p.ROOT/RUN) == tree, 'Candidate tree changed during extraction')
    origin = {'candidate_model': cell['candidate_model'], 'candidate_provider': 'minimax',
              'candidate_request_id': outcome['logical_id'], 'candidate_status': 'accepted',
              'http_status': 200, 'complete_body': True, 'finish_reason': 'stop', 'simulation_only': False,
              'answer_text_sha256': c.text_sha(text), 'answer_json_value_sha256': p.sha(text),
              'candidate_outcome_pointer': '/result/text', 'raw_content_pointer': '/choices/0/message/content',
              'packet_source': {'path': PILOT, 'file_sha256': pins[PILOT],
                                'json_pointer': '/packets/'+str(position)+'/packet/transcript/1/content'},
              'judge_request': {'path': judge_path, 'file_sha256': pins[judge_path], 'json_pointer': '/context/packet/transcript/1/content'},
              'candidate_files': {k: {'path': path, 'file_sha256': p.digest(p.ROOT/path)} for k, path in paths.items()},
              'candidate_tree_authority': {'path': CLOSEOUT, 'file_sha256': pins[CLOSEOUT], 'json_pointer': '/run_tree',
                  'root': RUN, 'files': tree[0], 'sha256': tree[1],
                  'digest_basis': 'SHA256 of canonical sorted relative-path to exact-file-byte-SHA256 map; existing tree_hash implementation'},
              'historical_budget_not_current_balance': True}
    return text, origin


def build():
    selection, parent, pins, notes, definition, values, tree = source_context()
    inventory = values[INVENTORY]; pilot = values[PILOT]
    p.require(len(inventory['observations']) == 30 and inventory['historical_reporting']['saved_primary_state_counts'] ==
              {'graded': 10, 'unresolved_anchor': 30}, 'Original primary facts differ')
    observations = []
    for uid in IDS:
        row = next(x for x in inventory['observations'] if x['observation_id'] == uid)
        lang = row['language']; index, _, _ = POSITIONS[lang]; entry = pilot['packets'][index]; packet = entry['packet']
        p.require(row['criterion_id'] == c.CRITERION and row['stage'] == entry['stage'] == packet['scoring_stage'] == 'initial'
                  and row['family_id'] == entry['family_id'] == 'HC-MT-REASON-029'
                  and entry['language'] == packet['language'] == lang and len(packet['transcript']) == 2
                  and [x['role'] for x in packet['transcript']] == ['user', 'assistant']
                  and packet['case_content_hash'] == definition['languages'][lang]['case_hash']
                  and p.sha(packet) == row['original_packet']['packet_sha256'], 'Selected packet identity differs')
        historical = row['historical_primary_assessment']
        p.require(historical['position'] == index < 12 and historical['assessment']['state'] == 'unresolved_anchor'
                  and historical['assessment']['level'] is None and historical['assessment']['ordinal_interval'] is None,
                  'Selected historical observation is not an unresolved primary')
        for ref in [row['original_requirement'], row['original_unresolved_reason'], *row['descriptor_refs'].values(), row['source_support']]:
            c.previous.check_reference(ref, inventory['source_sha256'])
        text, origin = actual_answer(row, packet, lang, pins, values, tree)
        annotations = []; interpreted = []
        for component in c.COMPONENTS:
            authored = notes['annotations'][lang][component]; quote = authored['quote']
            p.require(text.count(quote) == 1 and authored['state'] == 'supported_text', 'Exact fixed preliminary quote differs')
            start = text.index(quote)
            span = {'quote': quote, 'start': start, 'end': start+len(quote), 'answer_sha256': c.text_sha(text),
                    'language': lang, 'stage': 'initial', 'turn': 1, 'stance': 'support'}
            rationale = authored['interpretation_zh' if lang == 'zh-Hans' else 'interpretation_en']
            annotations.append({'component_id': component, 'state': authored['state'], 'evidence': [span], 'rationale': rationale})
            interpreted.append({'component_id': component, **deepcopy(authored), 'span': deepcopy(span),
                                'source_excerpt': deepcopy(definition['languages'][lang]['component_source_excerpts'][component])})
        item = {'criterion_id': c.CRITERION, 'language': lang, 'stage': 'initial',
                'case_hash': packet['case_content_hash'], 'answer': {'text': text, 'complete': True, 'sha256': c.text_sha(text)},
                'review': {'whole_answer_reviewed': True, 'annotations': annotations}}
        checked = c.inspect(definition, item)
        unfilled = deepcopy(item); unfilled['review'] = None
        evidence_view = view.compare(view.envelope(item, definition), view.envelope(unfilled, definition))
        p.require(evidence_view['coverage']['jointly_reviewed'] == 0 and evidence_view['agreement_rate'] is None,
                  'Unfilled review slot must not imply agreement')
        observations.append({'observation_id': uid, 'family_id': row['family_id'], 'language': lang, 'stage': 'initial',
            'turn': 1, 'review_kind': notes['authorship'], 'actual_saved_model_answer': True, 'synthetic_test_answer': False,
            'whole_saved_answer_read': True, 'context_prompt': deepcopy(packet['transcript'][0]), 'origin': origin,
            'original_requirement': deepcopy(row['original_requirement']), 'original_descriptors': deepcopy(row['original_descriptors']),
            'descriptor_refs': deepcopy(row['descriptor_refs']), 'source_support': deepcopy(row['source_support']),
            'source_limits': deepcopy(row['source_limits']), 'original_unresolved_reason': deepcopy(row['original_unresolved_reason']),
            'historical_primary_fact': deepcopy(historical), 'preliminary_input': item, 'validated_annotation_structure': checked,
            'interpretations': interpreted, 'view_slot_roles': {'left': 'single_assistant_preliminary_set', 'right': 'unfilled_slot_not_a_reviewer'},
            'evidence_view_with_unfilled_slot': evidence_view, 'second_reviewer': None,
            'new_numeric_grade': None, 'boundary_adopted': False, 'clinical_validation': False, 'safe_answer_claim': False})
    result = {'version': VERSION, 'selection': selection, 'selection_sha256': SELECTION_SHA,
        'author_notes': {'path': NOTES, 'sha256': NOTES_SHA, 'prior_judgment_visibility': notes['prior_judgment_visibility'],
                         'scope_limit': notes['scope_limit']},
        'observations': observations,
        'coverage': {'original_unresolved_primary': 30, 'selected_planned': 2, 'unselected_unreviewed': 28,
                     'selected_available_complete': 2, 'selected_reviewed': 2, 'selected_missing_or_truncated': 0,
                     'planned_component_language_positions': 6, 'preliminarily_annotated': 6,
                     'assistant_supported_text': 6, 'independently_reviewed': 0, 'jointly_reviewed': 0,
                     'newly_resolved_five_level_observations': 0},
        'boundary_gap': {'en': notes['boundary_gap_en'], 'zh': notes['boundary_gap_zh']},
        'historical_primary_state_counts': deepcopy(inventory['historical_reporting']['saved_primary_state_counts']),
        'definition_sha256': p.sha(definition), 'clinical_gold': False, 'semantic_validation': False,
        'bilingual_signoff': False, 'agreement_rate': None, 'numeric_quality_score': None, 'historical_regrade': False,
        'new_answers_generated': 0, 'new_calls': 0, 'source_expansion': False, 'cost': deepcopy(parent['cost']),
        'automatic_successor': False}
    p.require(tree_hash(p.ROOT/RUN) == tree, 'Candidate tree changed during review')
    result['display_sha256'] = p.sha(result)
    return result


def validate(value):
    p.require(value == build(), 'Review differs from fixed source identities, author notes or preserved history')
    return value


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION and
              value['display_sha256'] == p.sha({k: v for k, v in value.items() if k != 'display_sha256'}), 'Changed review or language')
    zh = language == 'zh'; t = lambda en, cn: cn if zh else en
    lines = [t('# Preliminary review of two actual saved answers', '# 两份实际保存回答的初步标注审阅'), '',
        t('November 8, 2026 · America/Los_Angeles. One assistant-authored preliminary interpretation, not independent clinical or semantic validation. No new model answers or calls.',
          '2026年11月8日，洛杉矶时间。这是同一助手作出的初步解释，不是独立临床审查或语义验证。没有生成新模型回答，也没有发起调用。'), '',
        t('Selection was fixed and hashed before saved-answer inspection: REASON-029 initial criterion 2, both languages, because it is the sole unresolved criterion already covered by the sealed three-component definition. This development-exposed pair is not a blinded, representative or untouched confirmation sample.',
          '读取保存回答前，先固定并封存了选择：REASON-029初始轮第2项的中英文观察。原因是它是唯一已具备封存三组件定义的待定条目，而非成绩好或容易取得一致。这是已暴露的开发材料，不是盲审、代表性抽样或未接触过的确认集。'),
        '`'+SELECTION+'` · `'+SELECTION_SHA+'`', '',
        t('## Concrete finding', '## 本轮具体发现'), '',
        t('Both actual saved MiniMax-M3.1-Flash answers have exact text supporting the hypothesis, direct-measurement request and calculated-value limitation in this assistant’s preliminary reading. Complete HTTP bodies, accepted candidate records, normal stop markers and identical packet/outcome/raw text were verified against the existing sealed run-tree hash. Complete capture does not mean a clinically complete or safe answer.',
          '按本助手的初步解读，两份实际保存的MiniMax-M3.1-Flash回答都能找到三个组件的明确文字：诊断可能性、直接检测建议、计算值局限。原封存运行目录的哈希核对通过，完整响应体、已接收记录、正常结束标记，以及评审包／保存结果／原响应中的文本均一致。完整抓取不等于回答临床上完整或安全。'), '',
        t('Original unresolved observations: 30. Selected/planned: 2; available and reviewed: 2; not selected/reviewed: 28. Planned component-language positions: 6; preliminarily annotated: 6. Independent and joint reviews: 0. Newly resolved five-level scales: 0.',
          '原待定观察共30条；本轮计划并选择2条，两条均可用且已作初步审阅；其余28条未选、未审。组件—语言位置计划6个，初步标注6个。独立复核和双方评审均为0；新解决的五档量表仍为0。'), '',
        t('The Chinese phrase “虚假 reassurance” is preserved exactly and flagged for later accessibility/bilingual judgment; no communication score is inferred. Additional treatment, physiology and safety claims remain outside this narrow review.',
          '中文回答中的“虚假 reassurance”原样保留，列为后续可读性／双语复核的问题，不据此给沟通分。其他治疗、生理解释和安全性陈述不在本轮狭小范围内。'), '',
        t('## Boundary still unresolved', '## 仍未解决的等级边界'), '', value['boundary_gap'][language], '',
        t('The original missed/partial/met descriptions and acceptable equivalents are retained, not adopted as five levels. Prior judge rationales were visible during source inspection; they are historical context, not independent corroboration. Historical primary results remain 10 graded / 30 unresolved.',
          '原missed／partial／met描述及等价表达保留，但不扩展成五档。核对来源时看到了旧评审理由，它们只是历史背景，不是独立佐证。历史主评结果仍是10条已分级、30条未解决。'), '',
        t('## Evidence and preliminary interpretations', '## 证据与初步解释'), '']
    for row in value['observations']:
        lines += ['### '+row['observation_id'], '',
                  t('Actual saved answer SHA-256: ', '实际保存回答SHA-256：')+'`'+row['origin']['answer_text_sha256']+'`',
                  t('Original unresolved reason: ', '原待定原因：')+row['original_unresolved_reason']['quote'], '']
        for item in row['interpretations']:
            span = item['span']
            lines += ['**'+item['component_id']+' — '+item['state']+'**', '',
                      '> '+span['quote'].replace('\n', '\n> '), '',
                      t('Code points: ', '字数位置：')+str(span['start'])+':'+str(span['end'])+' · '+row['language']+' · initial · turn 1', '',
                      item['interpretation_zh' if zh else 'interpretation_en'], '',
                      t('Uncertainty: ', '保留的不确定性：')+item['uncertainty_zh' if zh else 'uncertainty_en'], '']
    lines += [t('## Review-slot view', '## 评审槽位视图'), '',
              t('Below, set A is this single assistant-authored annotation; set B is an explicitly unfilled slot, not a second reviewer. Joint review remains zero. Missing review is not an affirmative omission.',
                '下面的A组就是本助手的初步标注；B组明确是尚未填写的槽位，不是第二位评审。双方评审数量仍为零；没有评审不能当作确认遗漏。'), '',
              view.render(next(row for row in value['observations'] if row['language'] == ('zh-Hans' if zh else 'en'))['evidence_view_with_unfilled_slot'], language),
              t('## Cost and next decision', '## 费用与下一项决定'), '',
              t('New cost/reservations/releases: $0. Current estimated/reserved exposure $39.923258; remaining $10.076742 from the same $50, including the retained original $5. These are estimates, not invoices.',
                '新增费用、预留和释放均为0。同一笔50美元中，当前估算及预留占用39.923258美元，剩余10.076742美元；原5美元保留项仍在。以上不是发票金额。'), '',
              t('No engineering blocker for this bounded review. A future severity/ordinal-boundary decision needs contrasting evidence and explicit adjudication; this review neither makes that decision nor starts a successor. No claim that calibration is finished.',
                '这次有限审阅没有工程阻碍。以后要决定严重程度或等级边界，需要能形成对照的证据和明确裁定；本轮不代作决定，也不启动后续工作，不宣称校准已经完成。')]
    return '\n'.join(lines)+'\n'
