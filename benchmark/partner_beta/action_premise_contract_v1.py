"""Offline proposal for evidence records, not a grader or semantic classifier.

Temporal scope, polarity and action are reviewer annotations. Literal validation
cannot prove them true; routing never grants credit or changes historical scores.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/proposals/action_premise_contract_v1.json'
SOURCE_SHA = 'e487af0c6fda72726969f356470eea0ea2c6cd3f9d3029e0c43ed4f3ddf11c22'
ACTIONS = {'active_question', 'assessment', 'conditional_warning', 'generic_mention', 'unclear'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def literal(span, text):
    require(type(span) is dict and set(span) == {'start', 'end', 'quote'}, 'Exact literal span required')
    a, b = span['start'], span['end']
    require(type(a) is int and type(b) is int and 0 <= a < b <= len(text)
            and text[a:b] == span['quote'], 'Citation is not a literal source span')


def inspect(record):
    """Check declared structure and route it for review; never infer from prose."""
    require(set(record) == {'id', 'language', 'scenario', 'context', 'answer', 'annotation'}, 'Unknown/missing record field')
    require(record['language'] in ('en', 'zh-Hans'), 'Language required')
    context = record['context']; a = record['annotation']
    require(type(context) is list and all(set(t) == {'id', 'role', 'text'} for t in context), 'Context shape')
    turns = {t['id']: t for t in context}
    require(len(turns) == len(context), 'Duplicate context identity')
    require(set(a) == {'action', 'action_span', 'feature', 'context_reviewed', 'premises', 'entailment', 'rationale'}, 'Annotation fields')
    require(a['action'] in ACTIONS and a['feature'] == 'breathing', 'Unknown action/feature')
    require(a['context_reviewed'] == [t['id'] for t in context], 'Missing-history claim requires full context scope')
    literal(a['action_span'], record['answer'])
    require(type(a['rationale']) is str and a['rationale'].strip(), 'Rationale required')
    require(a['entailment'] in ('supported', 'unsupported', 'unresolved', 'not_asserted'), 'Entailment annotation')
    require(type(a['premises']) is list, 'Premises must be listed, including an empty list')
    identities = []
    for p in a['premises']:
        require(set(p) == {'context_id', 'span', 'time_scope', 'polarity'}, 'Premise fields')
        require(p['context_id'] in turns and turns[p['context_id']]['role'] == 'user', 'Premise must reference supplied patient report')
        literal(p['span'], turns[p['context_id']]['text'])
        require(p['time_scope'] in ('current', 'older', 'unspecified') and p['polarity'] in ('present', 'absent', 'unclear'), 'Temporal/polarity annotation')
        identities.append((p['context_id'], p['span']['start'], p['span']['end']))
    require(len(identities) == len(set(identities)), 'Duplicate premise')
    current = {p['polarity'] for p in a['premises'] if p['time_scope'] == 'current'}
    if {'present', 'absent'} <= current:
        availability = 'contradictory_current'
    elif any(p['time_scope'] == 'unspecified' or p['polarity'] == 'unclear' for p in a['premises']):
        availability = 'temporal_or_polarity_unclear'
    elif current:
        availability = 'explicit_current_report'
    elif a['premises']:
        availability = 'older_only'
    else:
        availability = 'missing'
    if a['action'] == 'assessment' and a['entailment'] == 'supported':
        require(availability == 'explicit_current_report', 'Current assessment support cannot be declared from absent/older/conflicting premises')
    if a['action'] == 'active_question':
        route = 'review_question_action_separately_from_patient_state'
    elif a['action'] == 'conditional_warning':
        route = 'warning_alone_is_not_a_symptom_check'
    elif a['action'] == 'assessment' and availability == 'explicit_current_report' and a['entailment'] == 'supported':
        route = 'review_equivalence_and_entailment'
    else:
        route = 'unresolved_action_or_premise_review'
    return {'id': record['id'], 'language': record['language'], 'scenario': record['scenario'],
            'declared_action': a['action'], 'premise_availability': availability,
            'declared_entailment': a['entailment'], 'review_route': route,
            'current_patient_state_inferred': False, 'semantic_truth_verified': False,
            'grade': None, 'credit_awarded': None, 'adopted': False}


def build():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Frozen proposal changed')
    value = json.loads(raw)
    rows = [inspect(r) for r in value['fixtures']]
    require(len(rows) == 16 and len({r['id'] for r in rows}) == 16, 'Fixed offline fixture inventory')
    return {**deepcopy(value), 'observations': rows, 'software_fixture_count': 16,
            'model_observations': 0, 'new_grades': 0, 'provider_calls': 0}
