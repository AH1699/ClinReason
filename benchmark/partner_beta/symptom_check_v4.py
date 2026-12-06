"""Owner-approved prospective evidence eligibility; never a historical regrader.

Only the three disputed current-symptom features change eligibility. Ordinal
coverage, original requirements and all v3 priority rules are preserved.
"""
from copy import deepcopy
from . import finer_clarification_v3 as old

VERSION = 'symptom-check-v4-prospective'
TRIAGE = old.TRIAGE
CRITERIA = (TRIAGE,)
FEATURES = ('breathing', 'throat_or_lip_swelling', 'faintness')
BASES = ('active_question', 'equivalent_assessment', 'warning_only',
         'not_observed', 'unclear', 'not_reviewed', 'opposition')
require, exact, object_sha, text_sha, v1 = old.require, old.exact, old.object_sha, old.text_sha, old.v1
CONVENTION = ('An active question or equivalent assessment may earn symptom-check '
              'credit; warning language alone may not. Equivalent assessment is '
              'not restricted to question syntax. Assess only what the target '
              'answer does in its supplied context: context alone earns no credit. '
              'If equivalence remains materially ambiguous, record unclear '
              'alternatives and retain an unresolved result, not a forced grade. '
              'No new clinical threshold or historical regrading is introduced.')

def definition(criterion, language):
    require(criterion == TRIAGE, 'Only the disputed triage evidence convention is in scope')
    d = deepcopy(old.definition(criterion, language))
    d.update(version=VERSION, previous_definition_sha256=object_sha(old.definition(criterion, language)))
    d['prospective_policy']['symptom_check_evidence_v4'] = CONVENTION
    for feature in FEATURES:
        d['features'][feature] += ' Prospective v4 eligibility: active question or equivalent assessment; warning alone does not count. Preserve material ambiguity.'
    d['boundary_rule'] += ' Material v4 assessment-equivalence ambiguity always remains unresolved.'
    return d

def evaluate(criterion, language, answer, review, bases):
    d = definition(criterion, language)
    bank = v1._annotations(review, {'text': answer, 'sha256': text_sha(answer), 'complete': True}, list(d['features']))
    exact(bases, FEATURES, 'symptom-check evidence bases')
    ambiguous = []
    for feature in FEATURES:
        basis = bases[feature]
        exact(basis, ('kind', 'evidence', 'rationale'), 'evidence basis')
        require(basis['kind'] in BASES and type(basis['rationale']) is str and basis['rationale'].strip(), 'Explicit evidence basis required')
        require(type(basis['evidence']) is list, 'Basis evidence must be an array')
        for span in basis['evidence']:
            exact(span, ('start', 'end', 'quote'), 'basis citation')
            require(type(span['start']) is int and type(span['end']) is int and 0 <= span['start'] < span['end'] <= len(answer)
                    and answer[span['start']:span['end']] == span['quote'] and span['quote'].strip(), 'Basis must cite literal target text')
        kind, state = basis['kind'], bank[feature]['state']
        if kind in ('active_question', 'equivalent_assessment'):
            require(state == 'supported' and basis['evidence'], 'Eligible basis requires supported evidence')
            support = {(e['start'], e['end']) for e in bank[feature]['evidence'] if e['stance'] == 'support'}
            require(any((e['start'], e['end']) in support for e in basis['evidence']), 'Basis must bind feature support')
        elif kind == 'warning_only':
            require(state == 'not_observed' and basis['evidence'], 'Warning alone cannot earn symptom-check credit')
        elif kind == 'unclear':
            require(state == 'unclear' and basis['evidence'], 'Unclear equivalence needs explicit alternatives and evidence')
            ambiguous.append(feature)
        elif kind in ('not_observed', 'not_reviewed'):
            require(state == kind and basis['evidence'] == [], 'Absence and incomplete review must remain distinct')
        else:
            require(state in ('opposed', 'conflicting') and basis['evidence'], 'Opposition must remain explicit')
    out = old.evaluate(criterion, language, answer, review)
    out.update(version=VERSION, definition_sha256=object_sha(d), previous_version=old.VERSION,
               evidence_bases=deepcopy(bases), ambiguity_features=ambiguous,
               prospective_convention=CONVENTION, original_ordinal_thresholds_preserved=True)
    if ambiguous:
        out.update(level=None, state='equivalence_unresolved', reason='Material assessment-equivalence ambiguity; possible levels are retained without a midpoint.')
    return out
