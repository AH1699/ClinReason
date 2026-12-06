"""Exact-answer annotation comparison, not adjudication or semantic grading."""
from copy import deepcopy
from collections import Counter

from . import observable_components_v1 as c

p = c.p
VERSION = 'annotation-disagreement-v1-offline'
PARENT = 'data/audit/observable_components_beta_v1_verified.json'
PARENT_SHA = '6d1c846f2e39c90e19e1f6f894343e9777febd3317f30d3b501242ec5aa421b4'
EXAMPLES = 'data/proposals/observable_components_v1.json'
DETERMINATE = c.STATES - {'unclear'}
SCENARIOS = ('matching', 'opposite_annotations', 'different_citation', 'review_missing', 'partial_unclear', 'answer_missing')
STATE_LABELS = {
    'supported_text': ('Supporting text', '支持文字'), 'opposing_text': ('Opposing text', '反对文字'),
    'conflicting_text': ('Conflicting text', '前后冲突'), 'not_observed': ('Reviewed omission', '通读后未观察到'),
    'unclear': ('Unclear', '无法确定'), 'missing_answer': ('Answer missing', '没有回答'),
    'incomplete_answer': ('Incomplete capture', '回答截断'), 'missing_review': ('Review missing', '没有评审'),
    'not_reviewed': ('Component unreviewed', '此项未评'),
}
RELATION_LABELS = {
    'same_state_same_evidence': ('Same label and citations', '标签与引用相同'),
    'same_state_different_evidence': ('Same label, different citations', '标签相同，引用不同'),
    'different_states': ('Different labels; unresolved', '标签不同，未裁定'),
    'unclear_in_pair': ('Unclear; no determinate agreement', '含待定标注，不计确定性一致'),
    'not_jointly_reviewed': ('Not jointly reviewed', '未获双方评审'),
}


def preservation():
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Parent receipt changed')
    parent = p.read(p.ROOT/PARENT)
    files = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/path) == want for path, want in files.items()), 'Protected history changed')
    ledgers = {path: p.digest(p.ROOT/path) for path in c.previous.source_bindings.old.DiskEvidence().ledgers()}
    p.require(ledgers == parent['actual_ledger_inventory_sha256'] and len(ledgers) == 24, 'Actual ledger inventory changed')
    return {'files': files, 'ledgers': ledgers, 'cost': deepcopy(parent['cost']),
            'parent_qualification': parent['parent']['inherited_generic_qualification']}


def saved_examples():
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Parent receipt changed')
    parent = p.read(p.ROOT/PARENT)
    p.require(p.digest(p.ROOT/EXAMPLES) == parent['artifact_sha256'][EXAMPLES], 'Saved bilingual examples changed')
    result = p.read(p.ROOT/EXAMPLES)
    p.require(result['definition'] == c.definition(), 'Original component definition differs')
    return result


def envelope(item, definition):
    return {'definition_sha256': p.sha(definition), 'turn': definition['turn'], 'observation': deepcopy(item)}


def compare(left, right):
    """Compare supplied labels/citations on one exact answer; never choose a winner.

    Two missing answers produce an availability view only, not an assertion that
    they represent the same response. Unclear annotations count as explicitly
    reviewed but never as determinate agreement. No agreement rate is produced.
    """
    definition = saved_examples()['definition']
    for supplied in (left, right):
        p.require(set(supplied) == {'definition_sha256', 'turn', 'observation'}, 'Exact supplied-set envelope required')
        p.require(supplied['definition_sha256'] == p.sha(definition) and
                  type(supplied['turn']) is int and supplied['turn'] == definition['turn'], 'Definition/turn identity differs')
    li, ri = left['observation'], right['observation']
    for field in ('criterion_id', 'language', 'stage', 'case_hash', 'answer'):
        p.require(li[field] == ri[field], 'Cannot compare different '+field)
    lv, rv = c.inspect(definition, li), c.inspect(definition, ri)
    rows = []
    for a, b in zip(lv['components'], rv['components']):
        jointly_reviewed = a['state'] in c.STATES and b['state'] in c.STATES
        jointly_determinate = a['state'] in DETERMINATE and b['state'] in DETERMINATE
        if not jointly_reviewed: relation = 'not_jointly_reviewed'
        elif not jointly_determinate: relation = 'unclear_in_pair'
        elif a['state'] != b['state']: relation = 'different_states'
        elif sorted(p.sha(span) for span in a['evidence']) != sorted(p.sha(span) for span in b['evidence']):
            relation = 'same_state_different_evidence'
        else: relation = 'same_state_same_evidence'
        cid = a['component_id']
        p.require(cid == b['component_id'], 'Original component order differs')
        rows.append({'component_id': cid, 'source': deepcopy(definition['languages'][li['language']]['component_source_excerpts'][cid]),
                     'left': deepcopy(a), 'right': deepcopy(b), 'jointly_reviewed': jointly_reviewed,
                     'jointly_determinate': jointly_determinate, 'relation': relation,
                     'rationale_text_equal': a['rationale'] == b['rationale'], 'adjudicated_state': None})
    counts = Counter(row['relation'] for row in rows)
    joint = sum(row['jointly_reviewed'] for row in rows)
    determinate = sum(row['jointly_determinate'] for row in rows)
    result = {'version': VERSION, 'measurement': 'supplied_label_and_evidence_comparison_not_semantic_agreement',
        'identity': {'criterion_id': li['criterion_id'], 'language': li['language'], 'stage': li['stage'],
                     'case_hash': li['case_hash'], 'turn': left['turn'], 'definition_sha256': left['definition_sha256'],
                     'answer_sha256': lv['answer_sha256'], 'same_answer_verified': li['answer'] is not None},
        'availability_only': li['answer'] is None, 'answer': deepcopy(li['answer']),
        'source_definition': deepcopy(definition['languages'][li['language']]),
        'supplied_sets': {'left': deepcopy(left), 'right': deepcopy(right)},
        'supplied_set_sha256': {'left': p.sha(left), 'right': p.sha(right)},
        'whole_answer_reviewed': {'left': lv['whole_answer_reviewed'], 'right': rv['whole_answer_reviewed']},
        'rows': rows,
        'coverage': {'original_planned_components': len(definition['components']),
                     'left_explicitly_annotated': sum(a['state'] in c.STATES for a in lv['components']),
                     'right_explicitly_annotated': sum(a['state'] in c.STATES for a in rv['components']),
                     'jointly_reviewed': joint, 'not_jointly_reviewed': len(rows)-joint,
                     'jointly_determinate': determinate, 'jointly_reviewed_with_unclear': joint-determinate,
                     'same_determinate_state': counts['same_state_same_evidence']+counts['same_state_different_evidence'],
                     'different_determinate_states': counts['different_states'],
                     'same_state_different_citations': counts['same_state_different_evidence']},
        'denominator_note': 'Joint review means an explicit annotation on each side, including unclear. Determinate labels require the original complete-answer review rules.',
        'independent_annotators_verified': False, 'measured_semantic_agreement': False,
        'semantic_validation': False, 'clinical_gold': False, 'agreement_rate': None,
        'automatic_adjudication': False, 'quality_score': None, 'adopted': False,
        'historical_regrade': False, 'new_calls': 0}
    result['display_sha256'] = p.sha(result)
    return result


def paired_examples():
    """Reuse sealed answer text; only self-authored annotation variations change."""
    saved = saved_examples(); definition = saved['definition']; pairs = []
    for language in ('en', 'zh-Hans'):
        for scenario in SCENARIOS:
            source_kind = {'opposite_annotations': 'conflict', 'review_missing': 'hypothesis_only',
                           'answer_missing': 'missing_answer'}.get(scenario, 'complete_text')
            index, source = next((i, e) for i, e in enumerate(saved['examples']) if e['id'] == language+'/'+source_kind)
            left, right = deepcopy(source['input']), deepcopy(source['input'])
            if scenario == 'opposite_annotations':
                for item, stance, state in ((left, 'support', 'supported_text'), (right, 'oppose', 'opposing_text')):
                    annotation = item['review']['annotations'][1]
                    annotation['evidence'] = [e for e in annotation['evidence'] if e['stance'] == stance]
                    annotation.update(state=state, rationale='Synthetic disagreement: this supplied set retains only this side of the existing conflicting text. No adjudication.')
            elif scenario == 'different_citation':
                span = right['review']['annotations'][1]['evidence'][0]
                span['end'] -= 1; span['quote'] = span['quote'][:-1]
            elif scenario == 'review_missing': right['review'] = None
            elif scenario == 'partial_unclear':
                right['review']['annotations'][1].update(state='unclear', evidence=[], rationale='Synthetic unresolved interpretation; no grade.')
                right['review']['annotations'].pop()
            pairs.append({'id': language+'/'+scenario, 'synthetic': True, 'self_authored': True,
                          'independent_annotators': False, 'clinical_gold': False,
                          'source_example': {'path': EXAMPLES, 'file_sha256': p.digest(p.ROOT/EXAMPLES),
                                             'json_pointer': '/examples/'+str(index), 'id': source['id'],
                                             'original_input_sha256': p.sha(source['input'])},
                          'answer_text_changed': False,
                          'left': envelope(left, definition), 'right': envelope(right, definition)})
    return pairs


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION and
              value['display_sha256'] == p.sha({k: v for k, v in value.items() if k != 'display_sha256'}), 'Changed display or invalid language')
    zh = language == 'zh'; t = lambda en, cn: cn if zh else en
    esc = lambda text: str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '\\|').replace('\n', '<br>')
    ident, coverage = value['identity'], value['coverage']
    lines = [t('## Annotation evidence comparison', '## 标注证据对照'), '',
             t('Supplied labels only; agreement is not correctness, independent review or clinical validation.',
               '这里只比较传入的标签；相同不等于正确，也不代表独立评审或临床验证。'), '',
             '`'+ident['criterion_id']+' / '+ident['language']+' / '+ident['stage']+'`',
             t('Definition SHA-256: ', '组件定义SHA-256：')+'`'+ident['definition_sha256']+'`',
             t('Case SHA-256: ', '病例SHA-256：')+'`'+ident['case_hash']+'`',
             t('Answer SHA-256: ', '回答SHA-256：')+'`'+str(ident['answer_sha256'])+'`', '',
             t('Planned components: ', '原计划组件：')+str(coverage['original_planned_components'])+
             t('; jointly reviewed: ', '；双方有标注：')+str(coverage['jointly_reviewed'])+
             t('; jointly determinate: ', '；双方均有确定标签：')+str(coverage['jointly_determinate'])+'.',
             t('“Jointly reviewed” includes unclear annotations. Missing/unreviewed items stay in the original denominator. No agreement percentage or score.',
               '“双方有标注”包含待定标注。未评和缺材料的项目仍留在原计划分母里，不计算一致率或分数。'), '',
             '| '+t('Component', '组件')+' | '+t('Set A', '标注组A')+' | '+t('Set B', '标注组B')+' | '+t('Comparison', '对照结果')+' |',
             '|---|---|---|---|']
    for row in value['rows']:
        lines.append('| '+row['component_id']+' | '+STATE_LABELS[row['left']['state']][int(zh)]+' | '+
                     STATE_LABELS[row['right']['state']][int(zh)]+' | '+RELATION_LABELS[row['relation']][int(zh)]+' |')
    if value['answer'] is None:
        lines += ['', t('No answer identity can be established. This is an availability view, not an answer-agreement comparison.',
                        '没有回答，无法核验同一回答身份。本页只显示材料缺失情况，不声称完成了回答一致性比较。')]
    else:
        lines += ['', t('### Exact saved answer', '### 原回答'), '', '> '+esc(value['answer']['text'])]
    for row in value['rows']:
        ref = row['source']; original = ref['source']
        lines += ['', '### '+row['component_id'], '',
                  t('Original requirement excerpt: ', '原要求中的片段：')+esc(ref['quote']),
                  '`'+original['path']+'` · `'+original['json_pointer']+'` · `'+original['file_sha256']+'`',
                  t('Source excerpt code points: ', '来源片段字数位置：')+str(ref['start_codepoint'])+':'+str(ref['end_codepoint'])]
        for side, label in (('left', 'A'), ('right', 'B')):
            annotation = row[side]
            lines += ['', label+' — '+STATE_LABELS[annotation['state']][int(zh)],
                      t('Whole answer reviewed: ', '是否通读整份回答：')+str(value['whole_answer_reviewed'][side])]
            if annotation['evidence']:
                lines.append('')
                for span in annotation['evidence']:
                    lines.append('- '+span['stance']+' · '+str(span['start'])+':'+str(span['end'])+
                                 ' · '+span['language']+' · '+span['stage']+' · turn '+str(span['turn'])+' · '+esc(span['quote']))
            else:
                lines.append(t('No quoted span. Only an explicit complete-answer review can establish a reviewed omission.',
                               '没有引用片段。只有明确通读完整回答，才能记录“通读后未观察到”，不能从材料缺失推断遗漏。'))
            lines.append(t('Supplied rationale: ', '传入的理由：')+esc(annotation['rationale']))
    return '\n'.join(lines)+'\n'
