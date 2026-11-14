"""Pure prospective panel readout: all planned positions, no score adoption.

Inputs are supplied observations, not authenticated provider provenance. This
module has no sender, financial ledger or admission hook. Historical data is
shown as supplied context only and cannot fill a missing prospective position.
"""
from collections import Counter
from copy import deepcopy
from itertools import combinations

from . import semantic_pair_view_v1 as pair

VERSION = 'saved-assessment-panel-readout-1'
TARGET = 'HC-MT-MEDSAFE-019/initial/3'
require = pair.require


def empty_positions(proposal):
    return {str(r['slot']): {'state': 'not_dispatched', 'review': None} for r in proposal['rows']}


def summarize(proposal, positions):
    """Validate complete positional coverage; never infer a numeric zero."""
    rows, samples = proposal['rows'], proposal['samples_local_only']
    require(proposal['criterion_id'] == TARGET and len(rows) == 2*len(samples) and
            [r['slot'] for r in rows] == list(range(len(rows))), 'Fixed complete ordered panel required')
    require(set(positions) == {str(r['slot']) for r in rows}, 'All planned positions must be explicit')
    require(len({s['position'] for s in samples}) == len(samples), 'Duplicate panel answer')
    answers = []; by_answer = {}
    for sample in samples:
        require(sample['language'] == sample['item']['definition']['language'], 'Language/context binding changed')
        planned = [r for r in rows if r['answer_position_local_only'] == sample['position']]
        require(len(planned) == 2 and {r['role'] for r in planned} == set(pair.ROLES), 'Two distinct reviewer roles required')
        reviewers, slots = {}, {}
        for row in planned:
            require(row['item'] == sample['item'] and row['item']['definition']['criterion_id'] == TARGET,
                    'Answer/definition changed')
            role = row['role']; pos = positions[str(row['slot'])]
            pair.exact(pos, ('state', 'review'), 'panel position')
            require(pos['state'] in pair.STATES, 'Unknown position state')
            require((pos['state'] == 'accepted') == (pos['review'] is not None),
                    'Accepted positions require reviews; unavailable positions cannot supply them')
            reviewers[role] = {'reviewer_id': row['reviewer_id'], 'reviewer_kind': 'model'}
            slots[role] = {'state': pos['state'],
                'item': {**deepcopy(row['item']), 'review': deepcopy(pos['review'])} if pos['review'] is not None else None,
                'protocol': deepcopy(pair.PROTOCOL) if pos['review'] is not None else None}
        compared = pair.compare(sample['item'], reviewers, slots)
        result = {'answer_position': sample['position'], 'language': sample['language'],
            'source_record': sample.get('source_record'),
            'candidate_model_local_only': sample.get('candidate_model_local_only'),
            'historical_comparison_local_only': deepcopy(sample['historical_comparison_local_only']),
            'comparison': compared}
        answers.append(result); by_answer[sample['position']] = result

    pairs = []
    for language in sorted({s['language'] for s in samples}):
        for a, b in combinations([s for s in samples if s['language'] == language], 2):
            relation = {}
            for role in pair.ROLES:
                left = by_answer[a['position']]['comparison']['reviews'][role]
                right = by_answer[b['position']]['comparison']['reviews'][role]
                lo, ro = left['evaluation'], right['evaluation']
                complete = lo['state'] == ro['state'] == 'graded'
                ordering = ('equal' if lo['level'] == ro['level'] else
                            'left_higher' if lo['level'] > ro['level'] else 'right_higher') if complete else 'unavailable'
                judge = left['reviewer']['reviewer_id'].split('::', 1)[1]
                old = []
                for s in (a, b):
                    original = next(x for x in s['historical_comparison_local_only'] if x['judge'] == judge)
                    assessment = original['assessment_local_only']
                    old.append(assessment['status'] if assessment is not None else None)
                relation[role] = {'ordering': ordering, 'levels': [lo['level'], ro['level']],
                    'possible_levels': [deepcopy(lo['possible_levels']), deepcopy(ro['possible_levels'])],
                    'original_coarse_status_local_only': old,
                    'original_coarse_relation': ('same' if old[0] == old[1] else 'different') if None not in old else 'unavailable',
                    'missing_or_unresolved': not complete}
            ordering = [relation[r]['ordering'] for r in pair.ROLES]
            pairs.append({'language': language, 'answers': [a['position'], b['position']], 'reviewers': relation,
                'cross_judge_relation': 'unavailable' if 'unavailable' in ordering else
                    'same_order_or_tie' if ordering[0] == ordering[1] else 'different_order_or_tie'})
    expected_pairs = proposal['decision']['pair_counts_per_judge']
    require({lang: sum(p['language'] == lang for p in pairs) for lang in expected_pairs} == expected_pairs,
            'Finite same-language comparisons changed')
    coverage = {}
    for language in sorted({s['language'] for s in samples}):
        coverage[language] = {}
        for role in pair.ROLES:
            subset = [a['comparison']['reviews'][role] for a in answers if a['language'] == language]
            counts = dict(Counter(x['record_state'] for x in subset))
            determinate = sum(x['evaluation']['state'] == 'graded' for x in subset)
            accepted = sum(x['record_state'] == 'accepted' for x in subset)
            coverage[language][role] = {'planned': len(subset), 'record_states': counts,
                'accepted_records': accepted, 'missing_records': len(subset)-accepted,
                'determinate_levels': determinate, 'accepted_unresolved_levels': accepted-determinate}
    return {'version': VERSION, 'criterion_id': TARGET, 'answers': answers,
        'same_language_pairs': pairs, 'coverage_by_language_and_judge': coverage,
        'planned_positions': len(rows), 'record_states': dict(Counter(p['state'] for p in positions.values())),
        'provider_provenance_authenticated': False, 'provider_calls': 0,
        'historical_scores_changed': False, 'adopted': False,
        'overall_score': None, 'category_scores': None, 'model_ranking': None,
        'clinical_validation': False, 'repeatability_established': False,
        'meaning': 'Descriptive observations on exposed development answers. Ties and disagreement are valid; '
                   'uncertain intervals stay intervals, missing values stay null, paired comparisons are dependent.'}
