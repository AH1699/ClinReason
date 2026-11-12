"""Unadopted, offline-only representation prototype; no grading or provider path.

A reviewer still selects exact evidence and states. Local code resolves offsets
from an exact quote plus a zero-based occurrence number. No fuzzy matching,
normalization, fence removal, inference of omissions or historical repair.
"""
from copy import deepcopy

from . import anchored_components_v2 as anchors
from .adapter import strict_json

VERSION = 'semantic-quote-selection-v2-offline-unadopted'
LIMIT = 2097152
require, exact = anchors.require, anchors.exact


def binding(item, reviewer_id):
    require(type(reviewer_id) is str and bool(reviewer_id.strip()), 'Reviewer identity required')
    require(type(item) is dict, 'Source-bound input object required')
    require(item.get('review') is None, 'Only an unreviewed input, never a converted old review')
    result = anchors.evaluate(item)
    require(result['state'] == 'missing_review', 'A complete source-bound answer is required')
    return {'input_sha256': anchors.object_sha(item), 'answer_sha256': item['answer']['sha256'],
            'definition_sha256': item['definition_sha256'], 'reviewer_id': reviewer_id}


def template(item, reviewer_id):
    review = anchors.review_template(item, reviewer_id, 'model')
    review.pop('reviewer_id'); review.pop('reviewer_kind')
    review['annotations'] = {r['feature']: {k: v for k, v in r.items() if k != 'feature'}
                             for r in review['annotations']}
    return {'contract': VERSION, 'binding': binding(item, reviewer_id), 'review': review}


def resolve_quote(answer, selection):
    exact(selection, ('quote', 'occurrence', 'stance'), 'quote selection')
    quote, occurrence = selection['quote'], selection['occurrence']
    require(type(answer) is str and type(quote) is str and bool(quote.strip()), 'Nonempty exact quote required')
    require(type(occurrence) is int and occurrence >= 0, 'Zero-based integer occurrence required')
    require(type(selection['stance']) is str and selection['stance'] in anchors.v1.SPAN_STANCES, 'Unknown evidence stance')
    # Include overlapping matches; counting is left-to-right by Unicode
    # codepoint, never by UTF-8 byte or JavaScript UTF-16 code unit.
    start = -1
    for _ in range(occurrence+1):
        start = answer.find(quote, start+1)
        require(start >= 0, 'Quote occurrence not found verbatim in this answer')
    return {'start': start, 'end': start+len(quote), 'quote': quote, 'stance': selection['stance']}


def compile_proposal(item, reviewer_id, raw):
    """Pure strict decoder. Returned review is NOT admitted or a clinical grade."""
    expected = binding(item, reviewer_id)
    value = strict_json(raw, LIMIT)
    exact(value, ('contract', 'binding', 'review'), 'v2 envelope')
    require(value['contract'] == VERSION and value['binding'] == expected, 'Protocol/input/reviewer binding mismatch')
    given = value['review']
    exact(given, ('whole_answer_reviewed', 'context_and_equivalents_checked', 'applicability',
                  'boundary_concern', 'annotations'), 'v2 review')
    features = item['definition']['features']
    exact(given['annotations'], features, 'explicit feature map')
    compiled = {k: deepcopy(v) for k, v in given.items() if k != 'annotations'}
    compiled.update(reviewer_id=reviewer_id, reviewer_kind='model', annotations=[])
    for feature in features:
        row = given['annotations'][feature]
        exact(row, ('state', 'possible_states', 'evidence', 'rationale'), 'v2 annotation')
        require(type(row['state']) is str and row['state'] in anchors.v1.STATES, 'Unknown observation state')
        require(type(row['evidence']) is list, 'Evidence list required')
        compiled['annotations'].append({**deepcopy(row), 'feature': feature,
            'evidence': [resolve_quote(item['answer']['text'], span) for span in row['evidence']]})
    # Reuse the unchanged shape/state/stance/omission checks. This does not call
    # the ordinal scorer or establish that the reviewer understood the text.
    anchors.v1._annotations(compiled, item['answer'], list(features))
    return {'contract': VERSION, 'binding': expected, 'compiled_review': compiled,
            'machine_checkable': True, 'semantic_correctness_established': False,
            'adopted': False, 'canonical_score': None, 'category_score': None,
            'historical_regrade': False, 'provider_calls': 0}


def schema(item, reviewer_id):
    """Generic JSON Schema; no claim of a provider-supported schema dialect.

JSON Schema alone cannot establish quote membership or semantic correctness.
compile_proposal remains mandatory even with constrained generation.
"""
    def obj(properties):
        return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}

    citation = obj({'quote': {'type': 'string', 'minLength': 1},
                    'occurrence': {'type': 'integer', 'minimum': 0},
                    'stance': {'enum': sorted(anchors.v1.SPAN_STANCES)}})
    annotation = obj({'state': {'enum': sorted(anchors.v1.STATES)},
                      'possible_states': {'type': 'array', 'uniqueItems': True,
                          'items': {'enum': ['supported', 'not_observed', 'opposed', 'conflicting']}, 'maxItems': 4},
                      'evidence': {'type': 'array', 'items': citation}, 'rationale': {'type': 'string'}})
    review = obj({'whole_answer_reviewed': {'type': 'boolean'},
                  'context_and_equivalents_checked': {'type': 'boolean'},
                  'applicability': {'enum': ['applicable', 'unclear']},
                  'boundary_concern': {'type': ['string', 'null'], 'minLength': 1},
                  'annotations': obj({f: deepcopy(annotation) for f in item['definition']['features']})})
    return {'$schema': 'https://json-schema.org/draft/2020-12/schema',
            '$comment': 'Offline unadopted proposal. Runtime quote/stance checks remain mandatory. No clinical validation.',
            **obj({'contract': {'const': VERSION},
                   'binding': obj({k: {'const': v} for k, v in binding(item, reviewer_id).items()}), 'review': review})}
