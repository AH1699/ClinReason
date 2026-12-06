import argparse
import http.client
import json
import os
import time
from . import native as n, report
from .network_preflight import network_ready_prepare

def main():
    p = argparse.ArgumentParser(); p.add_argument('command', choices=('launch', 'replay')); a = p.parse_args()
    if a.command == 'replay':
        print(json.dumps(n.replay(n.RUN, n.BOOK), ensure_ascii=False)); return
    proof = n.read(n.WORK / 'READY.json')
    n.require(proof['native_tests_passed'] and proof['http_rehearsal_passed'] and proof['new_calls'] == 0, 'Offline proof required')
    n.old.binding.verify_files(n.ROOT, proof['source_pins'])
    n.require(proof['source_pins'] == n.source_pins(), 'Untested source change')
    m, network = network_ready_prepare(n.prepare, time.time())
    print(json.dumps({'phase': 'network_preflight', **network}), flush=True)
    n.require(m['spec']['plan_sha256'] == proof['plan_sha256'], 'Design changed')
    # Atomic single-use launch ownership; no automatic recovery or alternative owner.
    with (n.WORK / 'LAUNCH_CLAIM.json').open('x') as f:
        json.dump({'pid': os.getpid(), 'at': time.time(), 'manifest_sha256': m['manifest_sha256'], 'network_preflight': network}, f)
    n.write_new(n.WORK / 'RUN_OWNER.json', {'pid': os.getpid(), 'started_at': time.time(), 'unit': n.UNIT})
    from benchmark.local_settings import read_setting
    def key(provider):
        if provider=='openrouter':
            from companions.openrouter_candidate_v1.credentials import read_api_key
            return read_api_key()
        return read_setting(n.ROOT / '.env.local', 'GEMINI_API_KEY' if provider == 'google' else 'MINIMAX_API_KEY', environ={}, secret=True)
    store = n.Store(n.BOOK, m)
    try:
        with store.lease():
            n.require(not n.RUN.exists() and n.old.binding.digest(n.BOOK) == n.before_hash(), 'First writer only')
            n.execute(store, n.Transport(http.client.HTTPSConnection, key), n.RUN,
                      hook=lambda v: print(json.dumps(v), flush=True))
        c = n.replay(n.RUN, n.BOOK)
        n.write_new(n.WORK / 'CLOSEOUT.json', c)
        n.write_new(n.WORK / 'REPORT.json', report.build(c))
        with (n.WORK / 'READOUT.md').open('x') as f: f.write(report.render(report.build(c), c))
        print(json.dumps({k: c[k] for k in ('request_outcomes', 'stop_reason', 'fresh_retained_micro', 'fresh_available_micro', 'new_known_conservative_estimate_micro')}), flush=True)
    except BaseException as e:
        n.write_new(n.WORK / 'EXECUTOR_ERROR.json', {'type': type(e).__name__, 'no_retry_or_resume': True,
                   'message': 'Inspect saved records; marker alone does not establish delivery or accounting.'})
        raise SystemExit(1)

if __name__ == '__main__': main()
