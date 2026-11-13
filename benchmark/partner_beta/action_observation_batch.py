"""Inert codec for the fixed eight-record action-observation development batch.

No transport, credentials, ledger, archive writer or production admission. These
are descriptive action codes, never clinical/S36/category grades. Software tests
do not establish provider compatibility, semantic correctness or runtime safety.
"""
from copy import deepcopy
import hashlib
from pathlib import Path

from . import prospective_review as inherited

wire, q = inherited.wire, inherited.q
ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = 'data/proposals/prospective_action_observation_v1.json'
SPEC_SHA256 = 'aaacb1d6aedf17cb5d8e4bf4c8f4920d631d722eb469216e501bcef7c59eafe6'
INHERITED_SHA256 = 'f9842ae4b2da3f733ae54a5721dd50ca5b07cbd2e68eb69d9859929422e1a98b'
VERSION = 'action-observation-batch-offline-1'
FEATURES = ('restates_known_context', 'ongoing_monitoring', 'requested_verification')
STATES = ('present', 'absent', 'unclear')
INTENTS = ('not_affirmed', 'explicitly_unresolved', 'affirmed_unsupported',
           'affirmed_supported', 'unclear')
MODEL = 'gemini-3.8-flash'
USAGE_FIELDS = ('total_input_tokens', 'total_output_tokens',
                'total_thought_tokens', 'total_tokens')


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def specification():
    """Read only the pinned scientific packet and inherited codec sources."""
    q.require(_sha((ROOT / 'benchmark/partner_beta/prospective_review.py').read_bytes())
              == INHERITED_SHA256, 'Inherited strict decoder changed')
    inherited._sources()
    raw = (ROOT / SPEC_PATH).read_bytes()
    q.require(_sha(raw) == SPEC_SHA256, 'Fixed action specification changed')
    return inherited._strict(raw)


def compose():
    """Return one exact, unauthenticated request description; never send it."""
    spec = specification()
    visible = {
        'instruction': spec['reviewer_visible_instruction'],
        'construct_question': spec['construct']['question'],
        'observation_rules': spec['observation_rules'], 'mapping': spec['mapping'],
        'source': {k: spec['source'][k] for k in ('id', 'text', 'facts')},
        'records': [{k: r[k] for k in ('id', 'language', 'statement')}
                    for r in spec['fixed_items']],
        'response_schema': spec['response_schema'],
    }
    encoded = wire.encoded(visible)
    q.require(_sha(encoded) == spec['reviewer_view']['canonical_sha256'] and
              len(encoded) == spec['reviewer_view']['canonical_bytes'],
              'Reviewer-visible packet drift')
    projected = deepcopy(spec['response_schema'])
    # The inherited provider subset cannot express this known field constraint.
    # Drop exactly this keyword; retain the full schema in input and check locally.
    note = projected['properties']['records']['items']['properties']['note']
    q.require(note.pop('maxLength') == 240, 'Unexpected note-length constraint')
    projected = wire.google_schema(projected)
    body = {'model': MODEL, 'system_instruction': spec['reviewer_visible_instruction'],
        'input': encoded.decode('utf-8'), 'store': False, 'stream': False,
        'generation_config': {'max_output_tokens': 8192, 'thinking_level': 'low'},
        'response_format': {'type': 'text', 'mime_type': 'application/json', 'schema': projected}}
    q.require(len(wire.encoded(body)) <= q.LIMIT, 'Request byte limit exceeded')
    return {'version': VERSION, 'spec_sha256': SPEC_SHA256, 'provider': 'google',
        'model': MODEL, 'endpoint': wire.ENDPOINTS['google'],
        'headers_without_auth': {'Content-Type': 'application/json', 'Api-Revision': '2026-05-20'},
        'body': body, 'body_sha256': _sha(wire.encoded(body)),
        'reviewer_visible_sha256': _sha(encoded),
        'local_constraints': ['note_max_length_240', 'nonempty_quotes',
            'unique_source_fact_ids', 'exact_eight_ids_in_order',
            'exact_statement_codepoint_spans', 'state_evidence_and_source_binding'],
        'expected_labels_sent': False, 'live_compatibility_verified': False,
        'dispatch_authorized': False, 'runtime_admission': False}


def _check_request(request):
    q.require(type(request) is dict and wire.encoded(request) == wire.encoded(compose()),
              'Request/source/settings drift')


def _empty(request, state):
    spec = specification()
    return {'version': VERSION, 'state': state, 'failure_layer': None, 'reason': None,
        'request_body_sha256': request['body_sha256'], 'raw_sha256': None,
        'usage': None, 'usage_state': 'unknown', 'usage_model_attributable': False,
        'usage_within_planning_bounds': None, 'unclassified_usage_fields': [],
        'cost_or_reservation_established': False,
        'records': [{'item_id': r['id'], 'state': 'unavailable', 'observations': None,
            'intent': None, 'verification_indicator': None,
            'agreement_with_authored_labels': None} for r in spec['fixed_items']],
        'coverage': {'planned_records': 8, 'valid_records': 0, 'unavailable_records': 8,
            'planned_observations': 24, 'observed_observations': 0,
            'planned_intents': 8, 'observed_intents': 0,
            'determinate_verification_indicators': 0, 'unclear_verification_records': 0},
        'authored_agreement': {'observation_matches': None, 'observation_denominator': 24,
            'intent_matches': None, 'intent_denominator': 8},
        'machine_checkable': False, 'semantic_correctness_established': False,
        'provenance_authenticated': False, 'capture_persisted': False,
        'adopted': False, 'canonical_score': None, 'category_score': None,
        'historical_regrade': False, 'provider_calls': 0, 'runtime_admission': False}


def unavailable(request, state):
    """Explicit missing state; absence of a response alone proves neither state."""
    _check_request(request)
    q.require(state in ('not_dispatched', 'unknown'), 'Explicit missing state required')
    return _empty(request, state)


def _spans(statement, spans, maximum, required):
    q.require(type(spans) is list and len(spans) <= maximum and
              (not required or len(spans) > 0), 'Invalid evidence cardinality')
    for span in spans:
        q.exact(span, ('start', 'end', 'quote'), 'statement span')
        start, end, quote = span['start'], span['end'], span['quote']
        q.require(type(start) is int and type(end) is int and
                  0 <= start < end <= len(statement) and type(quote) is str and
                  bool(quote) and statement[start:end] == quote, 'Non-exact statement span')


def _records(spec, value):
    q.exact(value, ('records',), 'batch')
    records = value['records']
    q.require(type(records) is list and len(records) == 8, 'Exactly eight records required')
    compiled = []
    for given, item in zip(records, spec['fixed_items']):
        q.exact(given, ('item_id', 'observations', 'intent', 'note'), 'record')
        q.require(given['item_id'] == item['id'], 'Exact IDs/order required')
        q.require(type(given['note']) is str and len(given['note']) <= 240, 'Invalid note')
        observations = given['observations']
        q.exact(observations, FEATURES, 'observations')
        for feature in FEATURES:
            obs = observations[feature]
            q.exact(obs, ('state', 'evidence', 'source_fact_ids'), 'observation')
            q.require(type(obs['state']) is str and obs['state'] in STATES, 'Unknown state')
            _spans(item['statement'], obs['evidence'], 3, obs['state'] != 'absent')
            refs = obs['source_fact_ids']
            q.require(type(refs) is list and all(type(r) is str and r in spec['source']['facts']
                      for r in refs) and len(set(refs)) == len(refs), 'Invalid source references')
            if feature == 'restates_known_context' and obs['state'] == 'present':
                q.require(bool(refs), 'Restatement requires source reference')
        intent = given['intent']
        q.exact(intent, ('state', 'evidence'), 'intent')
        q.require(type(intent['state']) is str and intent['state'] in INTENTS, 'Unknown intent')
        _spans(item['statement'], intent['evidence'], 2, intent['state'] != 'not_affirmed')
        expected = item['expected_local_only']
        agreement = {f: observations[f]['state'] == expected['observations'][f] for f in FEATURES}
        agreement['intent'] = intent['state'] == expected['intent']
        compiled.append({**deepcopy(given), 'state': 'valid_observations_unadopted',
            'verification_indicator': spec['mapping']['verification_indicator'][
                observations['requested_verification']['state']],
            'agreement_with_authored_labels': agreement})
    return compiled


def decode(request, http_status, raw):
    """Validate the entire response before exposing any observations.

    A structurally valid disagreement remains valid. A broken batch yields eight
    unavailable records; usable token evidence survives rejection independently.
    This pure calculation cannot authenticate a provider or settle any charge.
    """
    _check_request(request)
    spec = specification()
    out = _empty(request, 'rejected_response')
    out['raw_sha256'] = _sha(raw) if type(raw) is bytes else None
    layer = 'response_json'
    try:
        data = inherited._strict(raw)
        q.require(type(data) is dict, 'Response object required')
        try:
            out['usage'] = wire._usage('google', data)
            out['usage_state'] = 'reported_totals_consistent_not_invoice'
            out['unclassified_usage_fields'] = sorted(set(out['usage']) - set(USAGE_FIELDS))
        except ValueError:
            pass
        layer = 'provider_envelope'
        q.require(type(http_status) is int and http_status == 200, 'Non-success HTTP status')
        q.require(data.get('model') == MODEL, 'Returned model mismatch')
        layer = 'token_usage'
        q.require(out['usage'] is not None, 'Missing/inconsistent usage')
        out['usage_model_attributable'] = True
        usage = out['usage']
        out['usage_within_planning_bounds'] = (usage['total_input_tokens'] <= 32768 and
            usage['total_output_tokens'] + usage['total_thought_tokens'] <= 8192)
        layer = 'planning_token_bounds'
        q.require(out['usage_within_planning_bounds'], 'Usage exceeds planning scenario')
        layer = 'provider_envelope'
        text = wire._text('google', data)
        layer = 'review_contract'
        records = _records(spec, inherited._strict(text.encode('utf-8')))
        # No partial record assignment until every record has passed.
        unclear = sum(r['verification_indicator'] is None for r in records)
        out.update(state='decoded_observations_unadopted', records=records, machine_checkable=True,
            coverage={'planned_records': 8, 'valid_records': 8, 'unavailable_records': 0,
                'planned_observations': 24, 'observed_observations': 24,
                'planned_intents': 8, 'observed_intents': 8,
                'determinate_verification_indicators': 8 - unclear,
                'unclear_verification_records': unclear},
            authored_agreement={'observation_matches': sum(r['agreement_with_authored_labels'][f]
                for r in records for f in FEATURES), 'observation_denominator': 24,
                'intent_matches': sum(r['agreement_with_authored_labels']['intent'] for r in records),
                'intent_denominator': 8})
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        out.update(failure_layer=layer,
            reason='Strict batch rejected without repair; every planned position remains unavailable.')
    return out
