"""Public MiniMax-only observation for the bounded 24-input re-measure.

No credentials, inference, Batch 2 final quote or allowance mutation.
"""
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import os
import subprocess
import time
from .admission import require
from companions.bank_v2_pilot_c2.preflight import VisibleText
from benchmark.partner_beta import unified_provider_bridge_v1 as wire

URL = 'https://platform.minimax.io/docs/pricing/overview'
MAXIMUM_MICRO = 4_160_544
ROW = 'MiniMax-M3 ≤ 512k input tokens Permanent 50% off $0.60 $0.30 $2.40 $1.20 $0.12 $0.06'


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle:
        handle.write(wire.encoded(value) + b'\n')
        handle.flush()
        os.fsync(handle.fileno())
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return file_hash(path)


def bind(directory):
    directory = Path(directory)
    fetch = json.loads((directory / 'PUBLIC_FETCH.json').read_text())
    source = directory / 'minimax-pricing.html'
    require(fetch['url'] == URL and fetch['exit_code'] == 0 and file_hash(source) == fetch['sha256'], 'Public price source mismatch')
    parser = VisibleText()
    parser.feed(source.read_text())
    require(ROW in ' '.join(' '.join(parser.parts).split()), 'Published MiniMax schedule changed; return for review')
    observed = fetch['observed_at']
    return {'evidence_kind': 'saved_public_price_evidence', 'observed_at': observed,
            'expires_at': observed + 86400, 'purpose': '24-input re-measure only; not Batch 2 final quote',
            'rates': {'minimax': {'model': 'MiniMax-M3', 'input_rate_per_million_usd': '0.30',
                       'output_rate_per_million_usd': '1.20', 'source_url': URL, 'source_sha256': file_hash(source)}},
            'paid_calls': 0, 'authenticated_requests': 0}


def observe(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    observed = time.time()
    result = subprocess.run(['curl', '--fail', '--location', '--max-time', '45', '--silent', '--show-error', URL],
                            capture_output=True, timeout=50)
    fetch = {'url': URL, 'observed_at': observed, 'exit_code': result.returncode,
             'paid_calls': 0, 'authenticated_requests': 0}
    if result.returncode == 0:
        with (directory / 'minimax-pricing.html').open('xb') as handle:
            handle.write(result.stdout)
        fetch['sha256'] = file_hash(directory / 'minimax-pricing.html')
    save(directory / 'PUBLIC_FETCH.json', fetch)
    require(result.returncode == 0, 'Public MiniMax fetch failed; no admission')
    price = bind(directory)
    save(directory / 'PRICE_EVIDENCE.json', price)
    return price


def check_bounds(requests, prices, now):
    require(len(requests) == 24, 'All 24 prepared inputs required')
    rows = []
    for request in requests:
        raw = wire.encoded(request['body'])
        require(wire.digest(raw) == request['payload_sha256'], 'Exact prepared bytes')
        quote = wire.quote(request['compiled_review']['settings'], prices, now)
        require(quote['input_scenario_tokens'] == request['historical_input_bound'] == 65536, 'Input bound unchanged')
        require(len(raw) + 4096 <= quote['input_scenario_tokens'], 'Serialized bytes exceed bound; never trim')
        reserve = int(Decimal(quote['conservative_reservation_scenario_usd']) * 1_000_000)
        require(reserve == request['historical_quote_reference_micro'], 'Per-attempt ceiling changed')
        rows.append({'id': request['id'], 'serialized_bytes': len(raw), 'input_bound': 65536,
                     'padding': 4096, 'quote_micro': reserve, 'quote': quote})
    maximum = sum(2 * row['quote_micro'] for row in rows)
    require(maximum == MAXIMUM_MICRO, 'Re-measure must remain exactly within reviewed $4.160544 envelope')
    return {'rows': rows, 'maximum_hold_micro': maximum, 'maximum_physical_attempts': 48,
            'not_batch2_final_quote': True, 'bounds_trimmed': False}
