"""Prospective, opt-in review text envelope; no receipt, score or ledger mutation.

Future request contracts must bind this version and the opt-in flag explicitly.
Frozen strict-JSON runs must never use it to replace rejected observations.
Apply only to extracted review text after the existing provider-envelope,
completion, identity and usage checks; this helper replaces none of those checks.
"""
import hashlib
from benchmark.partner_beta.adapter import strict_json
from benchmark.partner_beta.broader_response import finite_json

VERSION = 'review-envelope-v1'


def decode(raw, byte_limit, *, allow_single_json_fence=False):
    if type(raw) is not bytes or type(byte_limit) is not int or byte_limit < 1 or len(raw) > byte_limit:
        raise ValueError('Response size/type rejected')
    if type(allow_single_json_fence) is not bool:
        raise ValueError('Explicit boolean envelope policy required')
    payload = raw
    mode = 'strict_json'
    trimmed = raw.strip(b' \t\r\n')
    if allow_single_json_fence and trimmed.startswith(b'```json'):
        for newline in (b'\r\n', b'\n'):
            start, end = b'```json' + newline, newline + b'```'
            if trimmed.startswith(start) and trimmed.endswith(end):
                payload = trimmed[len(start):-len(end)]
                mode = 'single_json_fence'
                break
        else:
            raise ValueError('Incomplete or unsupported JSON fence')
    # Preserve duplicate-field, finite-number and byte-boundary checks. No JSON
    # repair, substring search, schema coercion, field filling or token rewriting.
    value = strict_json(payload, byte_limit)
    finite_json(value)
    return {
        'version': VERSION, 'mode': mode, 'value': value,
        'original_sha256': hashlib.sha256(raw).hexdigest(),
        'payload_sha256': hashlib.sha256(payload).hexdigest(),
        'schema_validated': False, 'receipt_accepted': False,
    }
