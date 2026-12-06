"""One fixed native admission or read-only closed-run replay; no resume/retry."""
import argparse
import http.client
import json
import time
from benchmark.partner_beta import unified_native_panel_v1 as r


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('launch', 'replay'))
    args = parser.parse_args(argv)
    if args.command == 'replay':
        print(json.dumps(r.replay(r.RUN, r.BOOK), ensure_ascii=False, indent=2)); return
    proof = r.read(r.WORK / 'READY.json')
    r.require(proof['full_scope_rehearsal_passed'] and proof['native_tests_passed']
              and proof['actual_paid_calls'] == proof['actual_new_holds_micro'] == 0,
              'Exact offline rehearsal required')
    r.binding.verify_files(r.ROOT, proof['source_pins'])
    r.binding.verify_files(r.ROOT, proof['evidence_hashes'])
    r.require(proof['source_pins'] == r.source_pins(), 'Runtime closure changed since rehearsal')
    r.require(not r.BOOK.exists() and not r.RUN.exists(), 'One first admission only; no restart or resume')
    manifest = r.prepare(time.time())
    r.require(proof['request_manifest_sha256'] == manifest['spec']['requests_sha256'], 'Rehearsed scope differs')
    # No credentials read or network activity until the ready proof is checked.
    from benchmark.local_settings import read_setting
    def key(provider):
        return read_setting(r.ROOT / '.env.local', 'GEMINI_API_KEY' if provider == 'google' else 'MINIMAX_API_KEY', environ={}, secret=True)
    store = r.Store(r.BOOK, manifest)
    with store.lease():
        # Both legacy locks remain held through every wait and settlement.
        r.require(not r.BOOK.exists() and not r.RUN.exists(), 'Competing/previous admission')
        store.create()
        r.execute(store, r.Transport(manifest, http.client.HTTPSConnection, key), r.RUN,
                  hook=lambda v: print(json.dumps(v), flush=True))
    result = r.replay(r.RUN, r.BOOK)
    r.write_new(r.WORK / 'CLOSEOUT.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'groups'}, indent=2), flush=True)


if __name__ == '__main__': main()
