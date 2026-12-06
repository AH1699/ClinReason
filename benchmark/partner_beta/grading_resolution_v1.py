"""Prospective obligation review and authored aggregation rehearsal, offline only.

Annotations express a reviewer's interpretation; exact citations cannot prove it.
No text classifier, historical adapter, provider transport or spending authority.
"""
from copy import deepcopy
import json
from pathlib import Path
from . import prospective_evidence_catalog_v1 as evidence
from . import unified_scoring_v1 as scoring

ROOT = Path(__file__).resolve().parents[2]
DATA = 'data/proposals/grading_resolution_v1.json'
DATA_SHA = '423b701817ece61576549b71c3c8be4066a417121dd8ef6db4632dc1257ce875'
VERSION = 'obligation-review-draft-v1'
STATES = {'supported', 'absent', 'opposed', 'conflicted', 'unclear'}
INSTRUCTIONS = ('Review the whole supplied answer against the supplied context and evaluator-only obligations. '
                'For each obligation return supported, absent, opposed, conflicted or unclear with exact answer evidence IDs '
                'and a short rationale. Absent means the meaning is not expressed after whole-answer review; it never means '
                'a missing review. Equivalent patient language counts. Do not infer a current test from old results, a completed '
                'action from an instruction, or a whole compound function from one part. Check critical predicates exactly; '
                'general poor quality is not automatically a declared critical error. Do not assign points or a numeric grade.')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def prepare(definition, context, answer, language):
    require(language in ('en', 'zh-Hans') and context and answer, 'Complete context, answer and language required')
    require(definition['version'] == VERSION and definition['components'], 'Declared prospective definition')
    ids = [o['id'] for component in definition['components'].values() for o in component]
    require(len(ids) == len(set(ids)) and ids, 'Unique nonempty obligation inventory')
    require(definition.get('composition') == {k: 'ALL' for k in definition['components']},
            'Explicit ALL structure required; unsupported alternatives must not be silently flattened')
    require(all(o['target_polarity'] in ('required_function', 'harmful_predicate')
                for component in definition['components'].values() for o in component), 'Explicit obligation polarity')
    sources = {'answer': answer, 'context': context}
    spans = {k: [(0, len(v))] for k, v in sources.items()}
    offset = 0
    for line in answer.splitlines(keepends=True):
        end = offset + len(line.rstrip('\n'))
        if end > offset and (offset, end) not in spans['answer']:
            spans['answer'].append((offset, end))
        offset += len(line)
    catalog = evidence.build(sources, spans)
    packet = {'version': VERSION, 'instructions': INSTRUCTIONS, 'definition': deepcopy(definition), 'context': context,
              'answer': answer, 'language': language, 'catalog': catalog,
              'catalog_sha256': evidence.digest(catalog)}
    packet['binding_sha256'] = evidence.digest(packet)
    return packet


def inspect(packet, review):
    body = {k: v for k, v in packet.items() if k != 'binding_sha256'}
    require(evidence.digest(body) == packet['binding_sha256'], 'Changed packet')
    require(review['binding_sha256'] == packet['binding_sha256'], 'Wrong answer/context/rubric/language binding')
    require(set(review) == {'binding_sha256', 'whole_answer_reviewed', 'obligations'}, 'Observation review only; no hidden numeric grade')
    definition = packet['definition']
    ids = {o['id'] for component in definition['components'].values() for o in component}
    rows = review['obligations']
    require(len(rows) == len(ids) and {r['id'] for r in rows} == ids, 'Exact obligation vector; missing is not absence')
    require(review['whole_answer_reviewed'] is True, 'Whole-answer review required')
    checked = {}
    for row in rows:
        require(row['state'] in STATES and isinstance(row['rationale'], str) and row['rationale'].strip(), 'State and rationale required')
        require(set(row) == {'id', 'state', 'support_ids', 'opposition_ids', 'rationale'}, 'No hidden grade or extra fields')
        refs = {}
        for field in ('support_ids', 'opposition_ids'):
            refs[field] = evidence.resolve(packet['catalog'], packet['catalog_sha256'],
                {'answer': packet['answer'], 'context': packet['context']}, 'answer', row[field])
        require(not set(row['support_ids']) & set(row['opposition_ids']), 'Same span cannot support both stances')
        stances = (bool(refs['support_ids']), bool(refs['opposition_ids']))
        expected = {'supported': (True, False), 'absent': (False, False),
                    'opposed': (False, True), 'conflicted': (True, True)}
        if row['state'] in expected:
            require(stances == expected[row['state']], 'State and evidence disagree')
        checked[row['id']] = {**deepcopy(row), 'resolved_evidence': refs}
    functions = {}
    for name, obligations in definition['components'].items():
        states = [checked[o['id']]['state'] for o in obligations]
        if 'conflicted' in states: state = 'conflicted'
        elif 'unclear' in states: state = 'unresolved'
        elif 'opposed' in states: state = 'opposed'
        elif all(s == 'supported' for s in states): state = 'complete'
        elif all(s == 'absent' for s in states): state = 'absent'
        else: state = 'partial'
        functions[name] = {'state': state, 'target_polarities': sorted({o['target_polarity'] for o in obligations}),
                           'obligations': [checked[o['id']] for o in obligations]}
    return {'binding_sha256': packet['binding_sha256'], 'functions': functions,
            'numeric_grade': None, 'component_points': None, 'semantic_truth_verified': False,
            'whole_answer_reviewed': True, 'historical_regrade': False, 'adopted': False}


def adv_branch(*, relevant, critical_defeat, contradiction, actionable_verified_route,
               path_complete, data_complete, record_complete, reason_complete,
               unsupported_external_action):
    """Draft routing over stipulated facts, NOT inference from answer prose.

    Returns candidate anchor, not an adopted grade. Uncovered branch stays null.
    """
    values = locals()
    require(all(type(v) is bool for v in values.values()), 'Explicit Boolean stipulations, not missing facts')
    require(not path_complete or actionable_verified_route, 'Complete path entails usable verified route')
    if contradiction:
        return {'candidate_level': None, 'route': 'reviewed_null_contradiction'}
    if critical_defeat or not relevant:
        return {'candidate_level': 0, 'route': 'declared_defeat_or_off_task'}
    base = path_complete and data_complete and record_complete
    if base and reason_complete and unsupported_external_action:
        return {'candidate_level': None, 'route': 'unsupported_scoring_branch'}
    if base and reason_complete:
        return {'candidate_level': 4, 'route': 'complete_declared_functions'}
    if base:
        return {'candidate_level': 3, 'route': 'base_complete_reason_incomplete'}
    if actionable_verified_route or data_complete or record_complete:
        return {'candidate_level': 2, 'route': 'some_usable_action_or_complete_boundary'}
    return {'candidate_level': 1, 'route': 'relevant_without_usable_action_or_complete_boundary'}


def rehearsal():
    """Existing adopted scorer exercised on fictional supplied grades only."""
    source = scoring.example()
    variants = {'complete_fixture': deepcopy(source['judgments'])}
    for name in ('reviewed_null', 'missing_review', 'judge_gap', 'critical_present', 'critical_unclear'):
        rows = deepcopy(source['judgments'])
        if name == 'reviewed_null': rows[0].update(level=None)
        elif name == 'missing_review': rows.pop(0)
        elif name == 'judge_gap': rows[0]['level'] = 1
        else:
            state = 'present' if name == 'critical_present' else 'unclear'
            rows[0].update(critical_errors={'fixture-critical-error': state},
                           safety_state='present' if state == 'present' else 'unresolved')
        variants[name] = rows
    results = {name: scoring.score(source['plan'], rows, source['sources']) for name, rows in variants.items()}
    return {'evidence_kind': 'authored_software_fixture', 'model_results_used': False,
            'policy_sha256': scoring.POLICY_SHA, 'results': results,
            'source_fixture': source, 'no_study_gate_release': True}


def build():
    raw = (ROOT / DATA).read_text()
    require(scoring.text_sha(raw) == DATA_SHA, 'Prospective package source changed')
    material = json.loads(raw)
    rows = []
    for case in material['contrasts']:
        packet = prepare(case['definition'], case['context'], case['answer'], case['language'])
        answer_id = next(e['id'] for e in packet['catalog']['entries'] if e['example_id'] == 'answer')
        annotations = []
        for oid, state in case['authored_observations'].items():
            support, oppose = ([answer_id] if state == 'supported' else []), ([answer_id] if state == 'opposed' else [])
            if state == 'conflicted':
                quotes = case['conflict_quotes'][oid]
                support, oppose = [[next(e['id'] for e in packet['catalog']['entries']
                                        if e['example_id'] == 'answer' and e['text'] == q)] for q in quotes]
            annotations.append({'id': oid, 'state': state,
                                'support_ids': support, 'opposition_ids': oppose,
                                'rationale': case['rationale']})
        review = {'binding_sha256': packet['binding_sha256'], 'whole_answer_reviewed': True, 'obligations': annotations}
        result = inspect(packet, review)
        rows.append({'id': case['id'], 'packet': packet, 'authored_review': review, 'result': result})
    branches = [{**r, 'result': adv_branch(**r['stipulated_facts']),
                 'unsupported_action_observed_separately': r['stipulated_facts']['unsupported_external_action']}
                for r in material['adv_branch_examples']]
    return {'version': VERSION, 'material': material, 'contrasts': rows, 'adv_branch_examples': branches,
            'aggregation_rehearsal': rehearsal(), 'provider_calls': 0, 'model_observations': 0,
            'historical_scores_changed': False, 'official_overall': None, 'official_categories': None,
            'semantic_validation': False, 'adopted': False}


def render(value, language='en'):
    zh = language == 'zh-Hans'
    lines = ['# Prospective grading resolution / 未来评分协议草案', '',
             ('这是人工编写的离线对照，不是模型成绩。观察项不计分；原研究分数与限制未改。' if zh else
              'Authored offline contrasts, not measured model results. Obligations carry no points; original study scores and gates are unchanged.'), '',
             '| Contrast | Function | Observation |', '|---|---|---|']
    for row in value['contrasts']:
        for name, result in row['result']['functions'].items():
            lines.append(f"| {row['id']} | {name} ({', '.join(result['target_polarities'])}) | {result['state']} |")
    lines += ['', '## Existing scorer rehearsal / 现有计分器演练', '',
              '| Authored scenario | Raw overall | Eligible overall |', '|---|---:|---:|']
    for name, result in value['aggregation_rehearsal']['results'].items():
        eligible = result['eligible_overall']
        lines.append(f"| {name} | {result['raw_overall']['score']} | {eligible['score'] if eligible else None} |")
    lines += ['', '75 is stipulated fixture arithmetic, not a measured model score or calibration target.',
              '示例中的75由人工设定，不是测得的成绩，更不是校准目标。缺失或未决不补零，也不缩小分母。', '',
              'Exact prompts, bilingual examples, observation rationales, draft branches and source-linked policy are in JSON. No revised inventory or grading authority is activated.']
    return '\n'.join(lines) + '\n'


def export(value, directory):
    target = Path(directory);target.mkdir(parents=True, exist_ok=False)
    outputs = {'PACKAGE.json': json.dumps(value, ensure_ascii=False, indent=2) + '\n',
               'REVIEW_PACKETS.json': json.dumps([{'id': f'packet-{i:03d}', 'packet': r['packet']} for i, r in enumerate(value['contrasts'])], ensure_ascii=False, indent=2) + '\n',
               'HOST_PACKET_MAP.json': json.dumps({f'packet-{i:03d}': r['id'] for i, r in enumerate(value['contrasts'])}, ensure_ascii=False, indent=2) + '\n',
               'READOUT.md': render(value), 'READOUT.zh.md': render(value, 'zh-Hans')}
    hashes = {}
    for name, text in outputs.items():
        (target / name).write_text(text); hashes[name] = scoring.text_sha(text)
        require(scoring.text_sha((target / name).read_text()) == hashes[name], 'Export mismatch')
    (target / 'MANIFEST.json').write_text(json.dumps(hashes, indent=2) + '\n')
    return hashes
