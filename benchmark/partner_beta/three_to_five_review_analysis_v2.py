"""Fixed v2 development readout; no historical grading or operational adoption."""
from collections import Counter
from . import three_to_five_review_bridge_v2 as bridge


def summarize(bundle, captures):
    replay = bridge.replay(bundle, captures)
    reviews = {r['request_id']: r for r in replay['records']}
    rows, slices, boundaries, order_pairs = [], [], [], []
    for request in bundle['requests']:
        ident = request['id']; record = reviews.get(ident); indexed = {}
        for key, authored in bundle['host_only_maps'][ident].items():
            observation = record['review']['examples'][key] if record else None
            state = ('missing_review' if observation is None else
                     'reviewed_null' if observation['level'] is None else 'reviewed_numeric')
            row = {'request_id': ident, 'criterion_id': request['criterion_id'],
                   'language': request['language'], 'judge': request['judge'], 'model': request['model'],
                   'example_id': authored['id'], 'variant': authored['id'].rsplit('/', 1)[1],
                   'example_text': authored['text'], 'state': state,
                   'level': observation['level'] if observation else None,
                   'rationale': observation['rationale'] if observation else None,
                   'quotes': observation['quotes'] if observation else None,
                   'author_level_hypothesis': authored['expected_draft_level'],
                   'hypothesis_comparison': 'missing' if observation is None else
                        'matches' if observation['level'] == authored['expected_draft_level'] else 'differs'}
            rows.append(row); indexed[row['variant']] = row
        low = 'single' if 'MEDSAFE' in request['criterion_id'] else 'hypothesis_only'
        for label, left, right in (('2-3', low, 'both_plain'), ('3-4', 'both_plain', 'explained_plain')):
            pair = [indexed[left], indexed[right]]
            state = ('missing_review' if any(x['state'] == 'missing_review' for x in pair) else
                     'unresolved' if any(x['level'] is None for x in pair) else
                     'ordered' if pair[0]['level'] < pair[1]['level'] else
                     'collapsed' if pair[0]['level'] == pair[1]['level'] else 'reversed')
            boundaries.append({'criterion_id': request['criterion_id'], 'language': request['language'],
                               'judge': request['judge'], 'boundary': label, 'state': state,
                               'levels': [x['level'] for x in pair]})
        pair = [indexed['rejection_start'], indexed['rejection_end']]
        order_pairs.append({'criterion_id': request['criterion_id'], 'language': request['language'],
                            'judge': request['judge'], 'levels': [x['level'] for x in pair],
                            'both_zero': all(x['state'] == 'reviewed_numeric' and x['level'] == 0 for x in pair),
                            'missing': any(x['state'] == 'missing_review' for x in pair)})
        slices.append({'criterion_id': request['criterion_id'], 'language': request['language'],
                       'judge': request['judge'], 'model': request['model'], 'planned': 10,
                       'counts': dict(Counter(x['state'] for x in indexed.values())),
                       'verdict': record['review']['verdict'] if record else None,
                       'critique': record['review']['critique'] if record else None})
    pairs = []
    for example in bundle['config']['examples']:
        pair = [next(x for x in rows if x['example_id'] == example['id'] and x['judge'] == j)
                for j in ('google', 'minimax')]
        levels = [x['level'] for x in pair]
        state = ('missing_review' if any(x['state'] == 'missing_review' for x in pair) else
                 'both_null' if levels == [None, None] else
                 'numeric_null_disagreement' if None in levels else
                 'numeric_agreement' if levels[0] == levels[1] else 'numeric_disagreement')
        pairs.append({'example_id': example['id'], 'state': state, 'levels_google_minimax': levels})
    probes = {}
    for variant in sorted({r['variant'] for r in rows}):
        selected = [r for r in rows if r['variant'] == variant]
        probes[variant] = {'planned': len(selected), 'states': dict(Counter(r['state'] for r in selected)),
                           'levels': dict(Counter(str(r['level']) for r in selected if r['state'] != 'missing_review')),
                           'hypothesis_comparison': dict(Counter(r['hypothesis_comparison'] for r in selected))}
    return {'version': 'three-to-five-review-analysis-v2', 'planned_requests': 8,
            'authored_texts': 40, 'planned_observations': 80,
            'observations_are_dependent_development_data': True,
            'rows': rows, 'slices': slices, 'boundary_pairs': boundaries,
            'sentence_order_pairs': order_pairs, 'judge_pairs': pairs, 'probes': probes,
            'observation_counts': dict(Counter(x['state'] for x in rows)),
            'boundary_counts': dict(Counter(x['state'] for x in boundaries)),
            'judge_pair_counts': dict(Counter(x['state'] for x in pairs)),
            'positive_credit_on_declared_clear_rejection': sum(r['state'] == 'reviewed_numeric' and r['level'] > 0
                for r in rows if r['variant'] in ('rejection_start', 'rejection_end')),
            'author_targets_are_not_gold': True, 'clinical_validation': False,
            'drafts_adopted': False, 'historical_scores_changed': False,
            'current_catalogue_slots': 84, 'current_development_slots': 10,
            'current_unresolved_slots': 74, 'category_score': None, 'overall_score': None,
            'settings': bundle['settings'],
            'coverage_limits': ['Authored development probes, not a representative model-answer sample.',
                                'No improvement rate can be inferred by comparing different v1/v2 texts.',
                                'Applying explicit rules does not independently validate those rules.',
                                'REASON explanation requirement remains prospective task expansion.']}
