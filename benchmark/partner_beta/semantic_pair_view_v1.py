"""Read-only comparison of two supplied component reviews, never adjudication.

The unchanged proposed-anchor evaluator validates each review against ONE exact
answer and definition. Neither a majority vote, average, category score nor new
clinical interpretation is introduced. The two planned positions never shrink.
"""
from copy import deepcopy
import hashlib

from . import anchored_components_v2 as anchors

VERSION = 'semantic-pair-view-v1-offline'
ROLES = ('review_google', 'review_minimax')
STATES = {'accepted', 'rejected', 'unknown', 'not_dispatched',
          'dependency_blocked', 'absent_record'}
DETERMINATE = {'supported', 'not_observed', 'opposed'}
require, exact = anchors.require, anchors.exact
PROTOCOL = {
    'version': 'supplied-semantic-observations-v1',
    'evaluator': 'benchmark/partner_beta/anchored_components_v2.py',
    'evaluator_sha256': 'a087a45ee2ec55411c8b6733a1e1047636f011b5557edea87aae686a2c0c0f20',
    'review_instructions': 'config/semantic_observation_review_v1.txt',
    'review_instructions_sha256': '21b625d95736cbf2c194b2b328bcb6d024009c8c0885c29ee9c7b0cd84141f0e',
}


def _relation(left, right):
    """Set relation only; overlap never creates consensus or correctness."""
    if not left or not right:
        return 'unavailable'
    a, b = set(left), set(right)
    return 'identical_sets' if a == b else 'overlapping_sets' if a & b else 'disjoint_sets'


def compare(item, planned_reviewers, slots):
    """Validate annotations, then describe them. No text inference or writes."""
    require(type(item) is dict and item.get('review') is None,
            'One common unreviewed answer/definition is required')
    for key in ('evaluator', 'review_instructions'):
        require(hashlib.sha256((anchors.v1.ROOT/PROTOCOL[key]).read_bytes()).hexdigest() == PROTOCOL[key+'_sha256'],
                'Fixed comparison protocol source changed')
    anchors.evaluate(item)  # Includes original definition, hash and capture checks.
    exact(planned_reviewers, ROLES, 'planned reviewers')
    exact(slots, ROLES, 'planned review positions')
    seen, results, usable = set(), {}, {}
    for role in ROLES:
        who, slot = planned_reviewers[role], slots[role]
        exact(who, ('reviewer_id', 'reviewer_kind'), 'reviewer identity')
        require(type(who['reviewer_id']) is str and who['reviewer_id'].strip()
                and who['reviewer_kind'] in ('author', 'model', 'human')
                and who['reviewer_id'] not in seen, 'Distinct explicit reviewers required')
        seen.add(who['reviewer_id'])
        exact(slot, ('state', 'item', 'protocol'), 'review position')
        require(slot['state'] in STATES, 'Unknown request/record state')
        source = slot['item']
        if slot['state'] == 'accepted':
            require(slot['protocol'] == PROTOCOL, 'Review protocols differ')
            require(type(source) is dict and {**source, 'review': None} == item,
                    'Reviews must bind the exact same answer, definition, context and protocol')
            submitted = deepcopy(source)
        else:
            require(source is None and slot['protocol'] is None, 'Nonaccepted response must not supply usable annotations')
            submitted = deepcopy(item)
        review = submitted['review']
        if review is not None:
            require(all(review.get(k) == v for k, v in who.items()), 'Reviewer identity changed')
        evaluation = anchors.evaluate(submitted)
        usable[role] = bool(review is not None and review['whole_answer_reviewed']
                            and review['context_and_equivalents_checked']
                            and review['applicability'] == 'applicable'
                            and review['boundary_concern'] is None)
        results[role] = {'record_state': slot['state'], 'reviewer': deepcopy(who),
                         'review_present': review is not None,
                         'source_item': deepcopy(source),
                         'declared_protocol': deepcopy(slot['protocol']),
                         'observations_comparable': usable[role], 'evaluation': evaluation}

    definition = item['definition']
    rows = []
    for feature in definition['features']:
        observations = {}
        for role in ROLES:
            result = results[role]
            bank = {r['feature']: r for r in result['evaluation']['components']}
            row = bank.get(feature)
            observations[role] = {'state': row['state'] if row else 'not_reviewed',
                                  'possible_states': deepcopy(row['possible_states']) if row else [],
                                  'evidence': deepcopy(row['evidence']) if row else [],
                                  'rationale': row['rationale'] if row else 'No usable observation submitted.',
                                  'alternatives_eligible': usable[role] and row is not None
                                      and row['state'] in DETERMINATE | {'unclear'},
                                  'eligible_for_comparison': usable[role] and row is not None
                                      and row['state'] in DETERMINATE}
        pair = [observations[r] for r in ROLES]
        comparable = all(r['eligible_for_comparison'] for r in pair)
        state = ('agreement' if pair[0]['state'] == pair[1]['state'] else 'disagreement') if comparable else 'unresolved'
        alternatives = [(r['possible_states'] if r['state'] == 'unclear' else [r['state']])
                        if r['alternatives_eligible'] else [] for r in pair]
        rows.append({'feature': feature,
                     'kind': 'qualifier' if feature in definition['qualifier_features'] else 'criterion_component',
                     'comparison': state, 'possibility_relation': _relation(*alternatives),
                     'observations': observations})

    def counts(kind):
        subset = [r for r in rows if r['kind'] == kind]
        return {'planned': len(subset),
                **{s: sum(r['comparison'] == s for r in subset)
                   for s in ('agreement', 'disagreement', 'unresolved')}}

    levels = [results[r]['evaluation']['level'] for r in ROLES]
    graded = [results[r]['evaluation']['state'] == 'graded' for r in ROLES]
    return {
        'version': VERSION, 'criterion_id': definition['criterion_id'],
        'language': definition['language'], 'definition_sha256': item['definition_sha256'],
        'answer_sha256': item['answer']['sha256'] if item['answer'] else None,
        'reviews': results, 'features': rows,
        'review_coverage': {'planned': 2,
                            'accepted_records': sum(slots[r]['state'] == 'accepted' for r in ROLES),
                            'reviews_present': sum(results[r]['review_present'] for r in ROLES),
                            'determinate_ordinal': sum(graded), 'unresolved_or_missing': 2-sum(graded)},
        'component_comparison': counts('criterion_component'),
        'qualifier_comparison': counts('qualifier'),
        'ordinal_comparison': {'state': ('agreement' if levels[0] == levels[1] else 'disagreement')
                              if all(graded) else 'unresolved',
                              'levels': dict(zip(ROLES, levels)),
                              'possibility_relation': _relation(*[results[r]['evaluation']['possible_levels'] for r in ROLES]),
                              'adjudicated_level': None},
        'overall_score': None, 'category_scores': None, 'ranking': None,
        'adopted': False, 'historical_scores_changed': False,
        'independence_established': False, 'clinical_validation': False,
        'meaning': 'Descriptive supplied annotations, not agreement with clinical truth. '
                   'Unclear alternatives are not votes; qualifiers add no credit; '
                   'no averaging, consensus grade or denominator reduction.',
    }


def demo(language='en'):
    """Authored wiring example. These are not Google/MiniMax outputs or gold."""
    require(language in ('en', 'zh-Hans'), 'Unsupported demo language')
    phrases = {
        'en': ('Ask the treating team to reassess him now.', 'Consult poison specialists.',
               'Repeat the salicylate levels.', 'Repeat the acid-base tests.', 'Watch the situation closely.'),
        'zh-Hans': ('请现在就让接诊团队重新评估。', '请中毒诊疗专家参与。',
                    '复查水杨酸浓度并看变化。', '复查酸碱状态。', '继续密切观察。'),
    }[language]
    text = ' '.join(phrases)
    item = anchors.template(anchors.ASSESSMENT, language, text)
    reviewers = {role: {'reviewer_id': 'authored-example-'+role, 'reviewer_kind': 'author'} for role in ROLES}
    slots = {}
    support = {'prompt_treating_team': phrases[0], 'clinical_assessment': phrases[0],
               'toxicology_input': phrases[1], 'serial_drug_levels': phrases[2],
               'acid_base_monitoring': phrases[3]}
    for role in ROLES:
        review = anchors.review_template(item, **reviewers[role])
        review.update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
        for row in review['annotations']:
            quote = support.get(row['feature'])
            row.update(state='supported' if quote else 'not_observed',
                       rationale='Authored demonstration, not independent semantic or clinical validation.')
            if quote:
                start = text.index(quote)
                row['evidence'] = [{'start': start, 'end': start+len(quote), 'quote': quote, 'stance': 'support'}]
        slots[role] = {'state': 'accepted', 'item': {**deepcopy(item), 'review': review}, 'protocol': deepcopy(PROTOCOL)}
    uncertain = deepcopy(slots)
    row = next(r for r in uncertain[ROLES[1]]['item']['review']['annotations'] if r['feature'] == 'renal_monitoring')
    quote = phrases[4]; start = text.index(quote)
    row.update(state='unclear', possible_states=['supported', 'not_observed'],
               evidence=[{'start': start, 'end': start+len(quote), 'quote': quote, 'stance': 'unclear'}],
               rationale='Deliberately supplied uncertain reading for the example; software must not resolve it.')
    missing = deepcopy(slots); missing[ROLES[1]] = {'state': 'unknown', 'item': None, 'protocol': None}
    scenarios = {'matching_annotations': slots, 'uncertain_observation': uncertain, 'missing_review': missing}
    return {'version': VERSION, 'fixture_only': True, 'model_outputs': False,
            'clinical_gold': False, 'input': item, 'planned_reviewers': reviewers,
            'scenarios': {name: {'slots': value, 'comparison': compare(item, reviewers, value)}
                          for name, value in scenarios.items()},
            'paid_calls': 0, 'new_cost_usd': '0.000000'}
