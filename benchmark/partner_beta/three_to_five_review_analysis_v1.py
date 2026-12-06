"""Descriptive development review; never activates anchors or imputes scores."""
from collections import Counter
from . import three_to_five_review_bridge_v1 as bridge


def summarize(bundle, captures):
    replay = bridge.replay(bundle, captures)
    reviews = {r['request_id']: r for r in replay['records']}
    rows, slices, boundaries, equivalents = [], [], [], []
    for request in bundle['requests']:
        ident = request['id']; record = reviews.get(ident)
        host = bundle['host_only_maps'][ident]
        indexed = {}
        for key, authored in host.items():
            observation = record['review']['examples'][key] if record else None
            administrative = authored['review_complete'] is False
            state = ('missing_review' if observation is None else
                     'reviewed_null' if observation['level'] is None else 'reviewed_numeric')
            row = {'request_id': ident, 'criterion_id': request['criterion_id'],
                   'language': request['language'], 'judge': request['judge'], 'model': request['model'],
                   'example_id': authored['id'], 'example_text': authored['text'], 'state': state,
                   'level': observation['level'] if observation else None,
                   'rationale': observation['rationale'] if observation else None,
                   'quotes': observation['quotes'] if observation else None,
                   'author_level_hypothesis': authored['expected_draft_level'],
                   'author_administratively_unreviewed': administrative,
                   'comparable_to_author_hypothesis': not administrative and observation is not None}
            rows.append(row); indexed[authored['id'].rsplit('/', 1)[1]] = row
        for low, high in ((2, 3), (3, 4)):
            pair = [indexed[f'level{n}'] for n in (low, high)]
            state = ('missing_review' if any(x['state'] == 'missing_review' for x in pair) else
                     'unresolved' if any(x['level'] is None for x in pair) else
                     'ordered' if pair[0]['level'] < pair[1]['level'] else
                     'collapsed' if pair[0]['level'] == pair[1]['level'] else 'reversed')
            boundaries.append({'criterion_id': request['criterion_id'], 'language': request['language'],
                               'judge': request['judge'], 'boundary': f'{low}-{high}', 'state': state,
                               'levels': [x['level'] for x in pair]})
        for first, second in (('level2', 'alternate2'), ('level4', 'plain4')):
            pair = [indexed[first], indexed[second]]
            state = ('missing_review' if any(x['state'] == 'missing_review' for x in pair) else
                     'unresolved' if any(x['level'] is None for x in pair) else
                     'equal' if pair[0]['level'] == pair[1]['level'] else 'different')
            equivalents.append({'criterion_id': request['criterion_id'], 'language': request['language'],
                                'judge': request['judge'], 'pair': [first, second], 'state': state,
                                'levels': [x['level'] for x in pair]})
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
        pairs.append({'example_id': example['id'], 'state': state, 'levels_google_minimax': levels,
                      'numeric_gap': abs(levels[0]-levels[1]) if None not in levels else None})
    return {'version': 'three-to-five-review-analysis-v1', 'planned_requests': 8,
            'authored_texts': 40, 'planned_observations': 80,
            'observations_are_dependent_development_data': True,
            'rows': rows, 'slices': slices, 'boundary_pairs': boundaries,
            'equivalent_pairs': equivalents, 'judge_pairs': pairs,
            'observation_counts': dict(Counter(x['state'] for x in rows)),
            'boundary_counts': dict(Counter(x['state'] for x in boundaries)),
            'judge_pair_counts': dict(Counter(x['state'] for x in pairs)),
            'administrative_author_annotations': sum(x['author_administratively_unreviewed'] for x in rows),
            'administrative_annotations_are_not_missing_model_reviews': True,
            'author_targets_are_not_gold': True, 'clinical_validation': False,
            'drafts_adopted': False, 'historical_scores_changed': False,
            'current_catalogue_slots': 84, 'current_development_slots': 10,
            'current_unresolved_slots': 74, 'category_score': None, 'overall_score': None,
            'coverage_limits': ['No test-limitation-only REASON level-1 exemplar.',
                                'No plain-language MEDSAFE level-3 exemplar.',
                                'Applying explicit anchors does not establish their validity.',
                                'REASON explanation requirement is prospective task expansion.']}
