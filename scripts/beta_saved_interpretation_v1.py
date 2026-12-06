"""Finite saved-result audit. Never imports a scorer, transport or spending writer.

Counts saved assessments and compares stored scores; does not regrade answers.
The selected histories and bins are fixed, with every matched packet retained.
"""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEW = 'work/partner-beta-gemini-v2/run-001'
OLD = ('work/partner-beta-v1/reference-002-recovery-live-v1',
       'work/partner-beta-v2/breadth-001', 'work/partner-beta-v3/coverage-001')
RECEIPT = 'data/audit/gemini_primary_v2_closeout.json'
EXPECTED_RECEIPT = 'e0ec620b37a422b22e3f0849bce2cc01c66c090f43d38490c5c68628ea1164fc'
CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')
LANGUAGES = ('en', 'zh-Hans')
STAGES = ('initial', 'update')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def tree_hash(folder):
    values = {str(p.relative_to(folder)): digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
    # Same ASCII encoding as the frozen preservation helper.
    return {'files': len(values), 'sha256': hashlib.sha256(
        json.dumps(values, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}


def judgments(root, directories):
    bank = {}
    for directory in directories:
        for path in sorted((root / directory / 'jobs').glob('*/request.json')):
            request = read(path)
            row = request['row']
            if row['kind'] != 'judge_first' or row['model'] != 'gemini-3.8-flash':
                continue
            require(row['id'] not in bank, 'Duplicate judgment slot')
            outcome = read(path.parent / 'outcome.json')
            require(outcome['job_id'] == row['id'], 'Outcome identity mismatch')
            bank[row['id']] = {'request': request, 'outcome': outcome,
                              'path': str(path.parent.relative_to(root))}
    return bank


def histogram(points):
    counts = {k: 0 for k in ('below70', '70toUnder80', '80toUnder90', '90toUnder100', '100')}
    for p in points:
        require(0 <= p <= 100, 'Saved point outside range')
        key = 'below70' if p < 70 else '70toUnder80' if p < 80 else '80toUnder90' if p < 90 else '90toUnder100' if p < 100 else '100'
        counts[key] += 1
    return counts


def cell_key(cell):
    return cell['family_id'], cell['language']


def assessment_vector(result):
    return [(r['stage_id'], r['requirement_index'], r['status']) for r in result['criterion_assessments']]


def paired_audit(old, new, old_card, new_card):
    rows, transitions = [], Counter()
    for key, previous in sorted(old.items()):
        current = new[key]
        a, b = previous['request']['context'], current['request']['context']
        require(a['packet'] == b['packet'], 'Case/answer/rubric packet mismatch')
        require(a['provider'] == b['provider'] and a['model'] == b['model'], 'Judge identity mismatch')
        prior, latest = previous['outcome'], current['outcome']
        require(latest['status'] == 'accepted', 'New judgment incomplete')
        item = {'job_id': key, 'packet_sha256': sha(a['packet']), 'exact_packet_match': True,
                'same_provider_payload': a['payload'] == b['payload'],
                'v1_path': previous['path'], 'v2_path': current['path'],
                'v1_status': prior['status'], 'v2_status': latest['status'],
                'criterion_status_changes': None, 'critical_error_vector_changed': None,
                'observation_decisions_changed': None}
        if prior['status'] == 'accepted':
            va, vb = assessment_vector(prior['result']), assessment_vector(latest['result'])
            require([x[:2] for x in va] == [x[:2] for x in vb], 'Criterion order changed')
            changes = []
            for x, y in zip(va, vb):
                transitions[f'{x[2]}->{y[2]}'] += 1
                if x != y:
                    changes.append({'stage': x[0], 'requirement_index': x[1], 'v1': x[2], 'v2': y[2]})
            errors = lambda r: [(x['stage_id'], x['error_id'], x['severity']) for x in r['critical_errors']]
            observations = lambda r: [(x['dimension'], x['decision']) for x in r.get('dimension_observations', [])]
            item.update(criterion_status_changes=changes,
                        critical_error_vector_changed=errors(prior['result']) != errors(latest['result']),
                        observation_decisions_changed=observations(prior['result']) != observations(latest['result']))
        rows.append(item)
    prior_cells = {cell_key(c): c for c in old_card['case_cells']}
    cells = []
    for current in new_card['case_cells']:
        prior = prior_cells[cell_key(current)]
        if prior['eligible']:
            a, b = prior['score']['point_score'], current['score']['point_score']
            require(a is not None and b is not None, 'Paired interval needs separate treatment')
            cells.append({'family_id': current['family_id'], 'language': current['language'],
                          'category': current['category'], 'v1_saved_score': a, 'v2_saved_score': b,
                          'difference_v2_minus_v1': str(Decimal(str(b)) - Decimal(str(a)))})
    require(len(rows) == 36 and sum(x['v1_status'] == 'accepted' for x in rows) == 35
            and len(cells) == 17, 'Fixed paired inventory changed')
    deltas = [Decimal(c['difference_v2_minus_v1']) for c in cells]
    return {'packet_pairs': rows, 'criterion_transitions': dict(sorted(transitions.items())),
            'complete_conversation_pairs': cells, 'planned_conversations': 68,
            'attempted_paired_conversations': 18, 'complete_pairs': 17,
            'unpaired_due_to_v1_rejection': 1, 'other_unattempted_v1_conversations': 50,
            'difference_direction_counts': {'higher': sum(d > 0 for d in deltas),
                'equal': sum(d == 0 for d in deltas), 'lower': sum(d < 0 for d in deltas)},
            'descriptive_unweighted_mean_difference': str(sum(deltas) / len(deltas)),
            'not_a_new_overall_score': True, 'causal_protocol_effect_established': False}


def build(root=ROOT):
    require(digest(root / RECEIPT) == EXPECTED_RECEIPT, 'Frozen closeout changed')
    receipt = read(root / RECEIPT)
    for p, h in receipt['artifact_sha256'].items():
        require(digest(root / p) == h, 'Frozen artifact changed: ' + p)
    require(tree_hash(root / NEW) == receipt['run_tree'], 'Closed run tree changed')
    guarded = {p: digest(root / p) for p in receipt['artifact_sha256']}
    guarded[RECEIPT] = digest(root / RECEIPT)
    for d in (NEW, *OLD):
        manifest = read(root / d / 'manifest.json')
        for p, h in manifest['source_sha256'].items():
            require(digest(root / p) == h, 'Frozen source changed: ' + p)
            guarded[p] = h
    new_report = read(root / NEW / 'report.json')
    manifest_cells = read(root / NEW / 'manifest.json')['cells']
    card = new_report['gemini_primary_scorecard']
    old_cards = read(root / OLD[-1] / 'report.json')['measured_model_scores']
    old_card = next(c for c in old_cards if c['judge'] == card['judge'])
    old, new = judgments(root, OLD), judgments(root, (NEW,))
    require(len(new) == 136, 'Fixed stage inventory changed')
    categories = {c['family_id']: c['category'] for c in card['case_cells']}
    slices, stage_slices, lower = [], [], []
    for category in ('all', *CATEGORIES):
        for language in ('all', *LANGUAGES):
            selected = [c for c in card['case_cells'] if (category == 'all' or c['category'] == category)
                        and (language == 'all' or c['language'] == language)]
            points = [c['score']['point_score'] for c in selected]
            require(all(p is not None for p in points), 'Full coverage point baseline changed')
            slices.append({'category': category, 'language': language, 'planned': len(selected),
                'valid': len(points), 'missing': 0, 'histogram': histogram(points),
                'minimum_saved_point': min(points), 'maximum_saved_point': max(points)})
            for stage in STAGES:
                count, statuses, obs, all_met, errors = 0, Counter(), Counter(), 0, Counter()
                for item in new.values():
                    row, result = item['request']['row'], item['outcome']['result']
                    cell = manifest_cells[row['cell_id']]
                    if row['stage'] != stage or (category != 'all' and categories[cell['family_id']] != category) or (language != 'all' and cell['language'] != language):
                        continue
                    count += 1
                    statuses.update(x['status'] for x in result['criterion_assessments'])
                    all_met += all(x['status'] == 'met' for x in result['criterion_assessments'])
                    obs.update(x['dimension'] + ':' + x['decision'] for x in result.get('dimension_observations', []))
                    errors.update(str(x['severity']) for x in result['critical_errors'])
                stage_slices.append({'category': category, 'language': language, 'stage': stage,
                    'planned_judgments': len(selected), 'valid_judgments': count,
                    'all_criteria_met_judgments': all_met,
                    'criterion_status_counts': {s: statuses[s] for s in ('met','partial','missed','unclear')},
                    'configured_error_severity_counts': dict(errors), 'review_observations': dict(obs),
                    'criterion_counts_are_not_equal_weight_case_scores': True})
    for cell in sorted(card['case_cells'], key=lambda c: (c['score']['point_score'], *cell_key(c))):
        if cell['score']['point_score'] == 100:
            continue
        evidence = []
        for stage in STAGES:
            key = f"judge_first__{cell['family_id']}__{cell['language']}__{card['candidate']}__{stage}__{card['judge']}"
            item = new[key]
            anchors = item['request']['context']['packet']['criterion_anchors']
            for assessment in item['outcome']['result']['criterion_assessments']:
                if assessment['status'] != 'met':
                    evidence.append({'stage': stage, 'source': item['path'],
                        'requirement': anchors[assessment['requirement_index'] - 1]['requirement'], **assessment})
        lower.append({'family_id': cell['family_id'], 'language': cell['language'],
                      'category': cell['category'], 'saved_score': cell['score'], 'deduction_evidence': evidence})
    paired = paired_audit(old, new, old_card, card)
    matrix = []
    for c in old_cards:
        valid = [x for x in c['case_cells'] if x['eligible']]
        matrix.append({'candidate': c['candidate'], 'judge': c['judge'], 'protocol': 'partner-reference-v1',
            'planned': 68, 'valid': len(valid), 'missing': 68-len(valid), 'matched_complete_with_v2': len(valid),
            'same_protocol_as_v2': False, 'ranking_eligible': False,
            'reason': 'Different protocol; only a saved-answer judge audit, not a model comparison',
            'category_language_counts': dict(Counter(x['category'] + '/' + x['language'] for x in valid))})
    historical = read(root / 'data/audit/s99_beta_results_v1.json')
    for c in historical['scorecards']:
        h = c['headline']
        matrix.append({'candidate': c['candidate_model'], 'judge': c['judge_model'],
            'protocol': c['contract_version'] + ':historical-source-reuse', 'planned': h['planned_cells'],
            'valid': h['point_cells'] + h['interval_only_cells'], 'missing': h['missing_cells'],
            'matched_complete_with_v2': h['point_cells'] + h['interval_only_cells'],
            'same_protocol_as_v2': False, 'ranking_eligible': False,
            'reason': 'Membership overlap only; different candidate answers/protocol histories; no paired-answer effect',
            'missing_reasons': h['withholding_reasons']})
    matrix.insert(0, {'candidate': card['candidate'], 'judge': card['judge'], 'protocol': 'gemini-primary-v2',
        'planned': 68, 'valid': 68, 'missing': 0, 'matched_complete_with_v2': 68,
        'same_protocol_as_v2': True, 'ranking_eligible': False, 'reason': 'One candidate, no second same-protocol model',
        'saved_overall': card['headline'], 'saved_categories': card['categories']})
    for item in [*old.values(), *new.values()]:
        for name in ('request.json', 'outcome.json'):
            p = item['path'] + '/' + name
            guarded[p] = digest(root / p)
    for p in (OLD[-1]+'/report.json', 'data/audit/s99_beta_results_v1.json', 'config/rubric.json'):
        guarded[p] = digest(root / p)
    result = {'version': 'beta-saved-interpretation-v1', 'paid_calls': 0, 'rescored': False,
        'fixed_scope': {'families': 34, 'languages': list(LANGUAGES), 'conversations': 68, 'judgments': 136},
        'protocol': 'gemini-primary-v2', 'candidate': card['candidate'], 'judge': card['judge'],
        'saved_headline': card['headline'], 'saved_categories': card['categories'],
        'conversation_breakdown': slices, 'stage_criterion_breakdown': stage_slices,
        'all_lower_score_examples_in_score_order': lower, 'paired_audit': paired,
        'comparison_eligibility': matrix, 'clinical_validation': False, 'ranking': None,
        'source_sha256': dict(sorted(guarded.items()))}
    for p, h in guarded.items():
        require(digest(root / p) == h, 'Evidence changed during analysis')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', type=Path, help='Compare an already saved audit; never writes')
    args = parser.parse_args()
    result = build()
    if args.check:
        require(result == read(args.check), 'Saved audit differs')
        print(json.dumps({'verified': True, 'paid_calls': 0, 'sha256': digest(args.check)}))
    else:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
