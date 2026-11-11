"""Future-only review guidance with the unchanged quote/observation compiler.

Pure request/response functions: no transport, keys, ledger access or admission.
This unsealed development path is NOT installed into any closed/live unit. A
different instruction/body hash is not a new semantic task or resend permission.
Provider interfaces are inherited snapshots, not freshly verified capabilities.
"""
from copy import deepcopy
import hashlib
import math
from pathlib import Path

from . import semantic_quote_provider_v3 as wire

q = wire.q
VERSION = 'prospective-review-state-guidance-1'
ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    'benchmark/partner_beta/semantic_quote_provider_v3.py': '915de0580828e0325641de8fcf64e64763db6da4bcc58bb3985605df6ea592db',
    'benchmark/partner_beta/semantic_quote_contract_v2.py': '997020a84badd7b9f70f5a860cdfc5c04e9305d7a3ec9a6a51913389e3fdc0c9',
    'benchmark/partner_beta/anchored_components_v2.py': 'a087a45ee2ec55411c8b6733a1e1047636f011b5557edea87aae686a2c0c0f20',
    'benchmark/partner_beta/anchored_components_v1.py': '918889e7024f97986ae42949df0e62e484d56eea0b1e0404363a92658228129a',
}


def state_rules():
    """Describe existing compiler requirements, not clinical grading decisions."""
    stances = {'supported': ['support'], 'opposed': ['oppose'],
               'not_observed': [], 'not_reviewed': [],
               'unclear': ['unclear'], 'conflicting': ['oppose', 'support']}
    return {state: {
        'possible_states': ({'minimum': 2, 'maximum': 4, 'unique': True,
            'allowed': ['supported', 'not_observed', 'opposed', 'conflicting']}
            if state == 'unclear' else {'exact': []}),
        'exact_evidence_stance_set': values,
        'nonblank_rationale_required': state != 'not_reviewed',
        'whole_answer_review_required': state == 'not_observed',
    } for state, values in stances.items()}


GUIDANCE = """
Existing state-consistency rules (not additional clinical rules or credits):
- possible_states is [] for supported, opposed, not_observed, conflicting and
  not_reviewed. Do not repeat the selected state in that list.
- Only unclear has alternatives: supply 2 to 4 DISTINCT entries selected from
  supported, not_observed, opposed, conflicting. A singleton is not uncertainty.
- supported requires exact answer quotes with support stance only; opposed
  requires exact answer quotes with oppose stance only.
- conflicting requires both support and oppose quote stances, and no unclear
  stance. unclear requires unclear quote stances only. Preserve these states;
  do not force an uncertain/conflicting observation into a definite state.
- not_observed and not_reviewed require evidence: []. An omission may be called
  not_observed only after whole_answer_reviewed is true. Unfinished review is
  not_reviewed, never an inferred omission.
- Every reviewed observation needs a nonblank rationale. Use exact quote text
  and its zero-based occurrence in THIS answer; no duplicate quote/occurrence/
  stance selections. Do not change case, whitespace or Unicode spelling.
- Leave whole_answer_reviewed/context_and_equivalents_checked false unless
  actually completed. Preserve unclear applicability and boundary_concern.
These cross-field constraints are enforced locally even where output_contract
cannot express them in the inherited provider schema subset. Do not change a
clinical judgment merely to satisfy formatting. There is no automatic repair.
"""


def _sources():
    for path, expected in SOURCES.items():
        q.require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected,
                  'Inherited review implementation changed: ' + path)


def compose(item, reviewer_id, provider, model, *, mode='schema', max_output_tokens=8192):
    """Compose inert future wire data; retain definitions, schema and settings.

The caller must separately prove substantive novelty and obtain atomic budget
admission before transport. This module cannot do either and never sends.
"""
    _sources()
    request = wire.compose(item, reviewer_id, provider, model, mode=mode,
                           max_output_tokens=max_output_tokens)
    if provider == 'google':
        request['body']['system_instruction'] += GUIDANCE
    else:
        request['body']['messages'][0]['content'] += GUIDANCE
    request.update(version=VERSION, inherited_codec_version=wire.VERSION,
        inherited_source_sha256=deepcopy(SOURCES),
        state_rules=state_rules(), cross_field_rules_provider_enforced=False,
        transport_identity_is_semantic_novelty=False, live_runner_installed=False,
        historical_response_repair=False,
        identity_policy='unchanged_semantic_v1_identity_no_version_or_wire_novelty',
        body_sha256=hashlib.sha256(wire.encoded(request['body'])).hexdigest())
    q.require(len(wire.encoded(request['body'])) <= q.LIMIT, 'Local request byte limit exceeded')
    return request


def _strict(raw):
    value = q.strict_json(raw, q.LIMIT)
    stack = [value]
    while stack:
        item = stack.pop()
        if type(item) is float:
            q.require(math.isfinite(item), 'Nonfinite response')
        elif type(item) is dict:
            stack.extend(item.values())
        elif type(item) is list:
            stack.extend(item)
    return value


def decode(request, item, reviewer_id, http_status, raw):
    """Strict new-response decoding; missing/rejected evidence is never a zero.

Reuses the frozen provider-envelope helpers and quote compiler. Nothing is
rewritten, normalized, stripped, coerced or sent for a second attempt. This is
a calculation preview, not provenance authentication or historical admission.
"""
    q.require(type(request) is dict, 'Composed request required')
    expected = compose(item, reviewer_id, request.get('provider'), request.get('model'),
        mode=request.get('mode'), max_output_tokens=request.get('max_output_tokens'))
    q.require(wire.encoded(request) == wire.encoded(expected), 'Request/input/guidance drift')
    out = {'version': VERSION, 'state': 'rejected_response', 'failure_layer': None,
        'reason': None, 'request_body_sha256': request['body_sha256'],
        'raw_sha256': hashlib.sha256(raw).hexdigest() if type(raw) is bytes else None,
        'usage': None, 'usage_state': 'unknown', 'usage_model_attributable': False,
        'compiled_review': None, 'observation_states': {}, 'unresolved_features': [],
        'machine_checkable': False, 'semantic_correctness_established': False,
        'adopted': False, 'canonical_score': None, 'category_score': None,
        'historical_regrade': False, 'provider_calls': 0, 'runtime_admission': False}
    layer = 'response_json'
    try:
        data = _strict(raw)
        q.require(type(data) is dict, 'Response object required')
        # Account for usable usage evidence even when a review is rejected;
        # attribution/charges are still the separately admitted caller's job.
        try:
            out['usage'] = wire._usage(request['provider'], data)
            out['usage_state'] = 'reported_totals_consistent_not_invoice'
        except ValueError:
            pass
        layer = 'provider_envelope'
        q.require(type(http_status) is int and http_status == 200, 'Non-success HTTP status')
        q.require(data.get('model') == request['model'], 'Returned model mismatch')
        layer = 'token_usage'
        q.require(out['usage'] is not None, 'Missing or inconsistent usage')
        out['usage_model_attributable'] = True
        layer = 'provider_envelope'
        text = wire._text(request['provider'], data)
        layer = 'review_contract'
        proposal_raw = text.encode('utf-8')
        _strict(proposal_raw)
        review = q.compile_proposal(item, reviewer_id, proposal_raw)['compiled_review']
        states = {row['feature']: row['state'] for row in review['annotations']}
        unresolved = [f for f, state in states.items() if state in ('not_reviewed', 'unclear', 'conflicting')]
        complete = (review['whole_answer_reviewed'] and review['context_and_equivalents_checked']
            and review['applicability'] == 'applicable' and review['boundary_concern'] is None and not unresolved)
        out.update(state='compiled_observations_unadopted' if complete else 'unresolved_review',
            compiled_review=review, machine_checkable=True,
            observation_states=states, unresolved_features=unresolved)
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        out.update(failure_layer=layer,
            reason='Response failed the strict review contract; no repair, retry or fallback.')
    return out


def evaluate(request, item, reviewer_id, http_status, raw):
    """Interpret NEW compiled observations with the existing proposed anchors.

    An opt-in, single-criterion calculation, not adoption or authentication.
    ``decode`` stays unchanged: observation completeness and ordinal availability
    are different facts. Unclear observations can span levels (or reach one
    common level), while determinate observations can expose an unranked anchor
    boundary. Neither is repaired, averaged or promoted to a canonical score.
    No historical response is fetched as a grading target, repaired or retried.
    """
    out = decode(request, item, reviewer_id, http_status, raw)
    out['finer_evaluation'] = None
    out['finer_scope'] = 'one_criterion_existing_proposed_anchors_not_adopted'
    out['provenance_authenticated'] = False
    if out['compiled_review'] is not None:
        reviewed = deepcopy(item)
        reviewed['review'] = deepcopy(out['compiled_review'])
        # The same pinned interpreter used by the offline reviewer workflow;
        # no feature-count ladder, new weights, midpoint or 0–100 conversion.
        out['finer_evaluation'] = q.anchors.evaluate(reviewed)
    return out
