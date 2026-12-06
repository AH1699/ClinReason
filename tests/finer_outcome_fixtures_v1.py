"""Finite synthetic response bodies only; no execution, journal or reservation."""
from copy import deepcopy
from benchmark.partner_beta import finer_outcome_diagnostics_v1 as d


def fixtures(plan):
    names = ('valid_point', 'valid_interval', 'anchor_boundary', 'applicability',
             'malformed_json', 'malformed_schema', 'malformed_evidence', 'failed_unsupported_control',
             'unknown_transport', 'empty_capture', 'unexpected_usage', 'fees_uncertain',
             'wrong_provider_identity', 'partial_capture', 'http_error', 'known_not_sent',
             'envelope_array', 'envelope_null', 'envelope_scalar', 'post_response_integrity')
    result = []
    for name in names:
        position = 4 if name == 'failed_unsupported_control' else 0
        job = plan['requests'][position]; packet = plan['packets'][position]
        value = d.frozen.proposal.v3.fixture(packet['packet'], packet['supplements'])
        item = value['assessments'][0]
        if name in ('valid_interval', 'anchor_boundary', 'applicability', 'failed_unsupported_control'):
            item.update(state={'valid_interval': 'unclear_evidence', 'anchor_boundary': 'anchor_boundary_unresolved',
                               'applicability': 'applicability_unknown', 'failed_unsupported_control': 'applicability_unknown'}[name],
                        level=None, ordinal_interval=[1, 3] if name == 'valid_interval' else None,
                        rationale='Synthetic reporting fixture with unresolved meaning; not a clinical judgment.',
                        boundary_concern='The fixture deliberately leaves this boundary or applicability unresolved.')
        if name == 'malformed_schema': item.update(level=True, ordinal_interval=[True, True])
        if name == 'malformed_evidence': item['evidence_ref'] = {'first': 'r999', 'last': 'r999'}
        text = '{' if name == 'malformed_json' else d.p.encoded(value)
        envelope = {'model': plan['provider']['model'], 'status': 'completed',
                    'usage': {'total_input_tokens': 1000, 'total_output_tokens': 100, 'total_thought_tokens': 200, 'total_tokens': 1300},
                    'steps': [{'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}]}
        if name == 'unexpected_usage': envelope['usage'].update(total_input_tokens=1000000, total_tokens=1000300)
        if name == 'fees_uncertain': envelope['fees_uncertain'] = True
        if name == 'wrong_provider_identity': envelope['model'] = 'fictional-other-model'
        if name == 'envelope_array': envelope = []
        if name == 'envelope_null': envelope = None
        if name == 'envelope_scalar': envelope = 'fixture scalar'
        raw = d.p.encoded(envelope).encode(); status = 403 if name == 'http_error' else 200
        capture = d.frozen.capture(status, raw, True)
        decoded, bill, failure = d.frozen.decode(plan, job, status, raw)
        state = 'accepted' if failure is None else 'rejected'
        if name in ('unknown_transport', 'empty_capture', 'partial_capture'):
            state = 'unknown'; failure = 'fixture_transport_unknown'; decoded = bill = None
            capture = None if name == 'unknown_transport' else d.frozen.capture(None, b'', False) if name == 'empty_capture' else d.frozen.capture(200, raw, False)
        if name == 'known_not_sent':
            state = 'not_sent'; failure = 'fixture_credential_unavailable'; decoded = bill = capture = None
        if name == 'post_response_integrity': state = 'rejected'; failure = 'post_response_integrity_failure'
        row = {'position': position, 'id': job['prospective_request_id'], 'payload_sha256': job['payload_sha256'],
               'state': state, 'failure': failure, 'value': decoded, 'billing': bill,
               'exposure': d.frozen.ticks(bill['estimated_reserved_usd']) if bill and not bill['unexpected']
                           else d.frozen.ticks(job['proposed_cost']['proposed_request_reserve_usd']),
               'capture': capture}
        result.append({'name': name, 'fixture_only': True, 'not_an_execution_or_journal': True,
                       'job_position': position, 'row': deepcopy(row)})
    return result


def report(plan):
    return {'fixture_only': True, 'independent_semantic_validation': False, 'real_calls': 0, 'new_journals': 0,
            'new_reservations_usd': '0.000000', 'cases': [
                {'name': f['name'], 'diagnostic': d.classify(plan, plan['requests'][f['job_position']], f['row'], fixture_only=True)}
                for f in fixtures(plan)]}
