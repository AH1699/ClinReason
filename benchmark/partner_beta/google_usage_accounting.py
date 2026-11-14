"""Prospective evaluator integration; no installation, grant, sender or ledger.

An explicitly opted-in future manifest may classify the documented text usage
shape. Historical manifests delegate unchanged. The existing native coordinator
still owns admission, source validation, no-resend, atomic accounting and holds.
"""
from copy import deepcopy
from decimal import Decimal
from functools import wraps
import hashlib
from pathlib import Path

from . import action_observation_binding as original
from . import google_text_usage_projection as usage_reader

VERSION = 'prospective-google-usage-accounting-1'
FIELD = 'prospective_google_usage_accounting'
SELF = 'benchmark/partner_beta/google_usage_accounting.py'
ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'benchmark/partner_beta/google_text_usage_projection.py':
        '279080741de5ab7ce533605cdb9d8df3c0234fe8d65422521e7f2f2ea26d0ac2',
    'benchmark/partner_beta/action_observation_binding.py':
        '0ee3873d5284283e54df402c8fa7807b1f18248c5a3bf1554a8641ebf3ca7980',
    'benchmark/partner_beta/semantic_unit_v1.py':
        '63e7bcaa10b0689682c77d67f96bfea3f7d3003413989d516ae409fde44cca3a',
    'benchmark/partner_beta/owned_coordinator_v1.py':
        '1a9d6e753c930cb51cd7e1a0ad16c0fd4635abf7570703f7ed9931a1419a840c',
}
CORE_USAGE = frozenset(('total_input_tokens', 'total_output_tokens',
                        'total_thought_tokens', 'total_tokens'))
HISTORICAL_VERSIONS = frozenset((original.VERSION, 'action-observation-live-1',
                               'corrected-report-live-1'))
p, s = original.op.policy, original.s
require = original.p.require


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def binding():
    """Source descriptor only. Does not establish readiness or paid authority."""
    for path, wanted in PINS.items():
        require(digest(path) == wanted, 'Usage integration source drift: ' + path)
    return {'version': VERSION, 'source_sha256': {**PINS, SELF: digest(SELF)},
            'minimum_created_at': '2026-11-14T02:00:00Z'}


def wrap(base_evaluate):
    """Wrap only the unchanged action accounting contract, at future opt-in.

No global hook is installed here. A future native installation must separately
pin this descriptor in its manifest/source map and pass all existing guards.
"""
    require(getattr(base_evaluate, '__code__', None) is original.evaluate.__code__,
            'Exact unchanged base evaluator code required')

    @wraps(base_evaluate)
    def evaluate(m, row, ctx, response):
        if FIELD not in m:
            return base_evaluate(m, row, ctx, response)
        expected = binding()
        require(m[FIELD] == expected, 'Exact prospective usage source binding required')
        require(type(m.get('action_batch_version')) is str and
                m['action_batch_version'] not in HISTORICAL_VERSIONS,
                'Historical evaluator generation cannot opt in')
        created = p.timestamp(m['created_at']); prices = m['prices']
        require(p.timestamp(expected['minimum_created_at']) <= created and
                p.timestamp(prices['observed_at']) <= created < p.timestamp(m['deadline']) <=
                p.timestamp(prices['expires_at']), 'Prospective dated price scope required')
        require(row in m['rows'] and row['kind'] == 'review_google' and row['model'] == usage_reader.MODEL and
                ctx['provider'] == 'google' and ctx['model'] == row['model'] and
                ctx['endpoint_descriptor'] == 'https://generativelanguage.googleapis.com/v1beta/interactions' and
                ctx['headers_without_auth'].get('Api-Revision') == '2026-05-20' and
                ctx['payload'] == ctx['quote_request']['body'] and
                prices['roles'][row['kind']] == ['0.75', '3.75'] and
                prices['reserve_multiplier'] == '1.30' and prices['usage_fee_usd'] == '0.01',
                'Prospective route, payload or rates differ')
        result = base_evaluate(m, row, ctx, response)
        require(type(result) is tuple and len(result) == 4 and result[3] is False,
                'No retry or changed evaluator result contract')
        value, bill, failure, retry = result
        if bill is None:
            return result  # Unknown attribution remains unknown, with full native hold.
        raw = original.batch.inherited._strict(response['raw'])
        projection = usage_reader.project(raw.get('usage'), request_body=ctx['payload'],
            response_model=raw.get('model'), price_date=created.date().isoformat())
        updated = deepcopy(bill)
        updated['usage_accounting'] = projection
        if projection['state'] != 'classified_offline_estimate_only':
            updated['unexpected'] = True
            return value, updated, failure, retry
        usage = raw['usage']; quote = s.quote(m, row, ctx)
        amount = projection['estimate_with_fee_room_usd']
        other_warning = (type(response['http_status']) is not int or response['http_status'] != 200 or
            raw.get('fees_uncertain', False) is not False or
            usage['total_input_tokens'] > quote['input_scenario'] or
            usage['total_output_tokens'] + usage['total_thought_tokens'] > quote['output_scenario'] or
            Decimal(amount) > Decimal(quote['maximum_usd']))
        expected_bill = {
            'token_estimate_usd': p.dollars(p.ticks(Decimal(projection['estimate_usd']))),
            'estimated_reserved_usd': amount, 'invoice_verified': False, 'usage': usage,
            'unexpected': bool(set(usage) - CORE_USAGE) or other_warning}
        require(bill == expected_bill, 'Base accounting contract differs; cannot remove warning')
        updated['unexpected'] = other_warning
        # Value, failure, raw response, original decoder flags and quote are never changed.
        return value, updated, failure, retry
    return evaluate
