"""Build exact 35-review scope; seal only after the focused local proof passes."""
from copy import deepcopy
from collections import Counter
import argparse, sys, time
from .common import *
from . import collection, protocol


def build():
    require(not (WORK/'DESIGN.json').exists(), 'Build once; do not overwrite prepared work')
    require(digest(BASELINE) == BASELINE_SHA and digest(OLD_BOOK) == OLD_BOOK_SHA, 'Frozen baseline and closed book')
    baseline = read(BASELINE)
    pins = {str(BASELINE.relative_to(ROOT)): BASELINE_SHA,
            str(OLD_BOOK.relative_to(ROOT)): OLD_BOOK_SHA}
    scopes = {}
    for directory, files in baseline['source_inputs'].items():
        for file, h in files.items(): pins[directory+'/'+file] = h
        manifest = read(ROOT/directory/'run/MANIFEST.json')
        scopes[manifest['spec']['unit']] = ROOT/directory
    verify_files(pins)
    observation = read(WORK/'prices/NATIVE_OBSERVATION.json')
    fetch = read(WORK/'prices/PUBLIC_FETCH.json')
    require(fetch['all_public_fetches_succeeded'], 'Genuine price observations required')
    for name, receipt in fetch['sources'].items():
        require(digest(WORK/'prices'/name) == receipt['sha256'], 'Price source changed')
    require(observation['observed_at'] == min(x['observed_at'] for x in fetch['sources'].values()), 'True observation time')
    prices = deepcopy(read(ROOT/'work/large-batch1-v1/PRICE_EVIDENCE.json'))
    for provider in ('google', 'minimax'):
        require(observation[provider]['rates_per_million_usd'] == prices['native_observation'][provider]['rates_per_million_usd'], 'Rate change needs requote')
    prices.update(observed_at=observation['observed_at'], expires_at=observation['expires_at'], native_observation=observation)
    for group in ('rates', 'candidate_rates'):
        for rate in prices[group].values():
            rate['source_sha256'] = digest(WORK/'prices/NATIVE_OBSERVATION.json')
    save(WORK/'prices/PRICE_EVIDENCE.json', prices)
    targets = [x for x in baseline['planned_review_capture_inventory'] if x['state'] == 'missing' and x['capture_present']]
    require(len(targets) == 35, 'Exactly 30 rejected and 5 UNKNOWN target reviews')
    require(Counter(x['outcome'] for x in targets) == {'rejected_known_charge':30, 'delivery_uncertain':4, 'usage_inconsistent':1}, 'Exact audited failure classes')
    requests, audit = [], []
    now = time.time()
    for row in targets:
        run = scopes[row['unit']]/'run'
        source = run/f"request-{row['position']:02d}.json"
        capture = run/f"capture-{row['position']:02d}.json"
        require(digest(capture) == row['capture_sha256'], 'Source capture differs from frozen report')
        old = read(source)
        saved = read(capture)
        require(old['kind'] == 'judge' and saved['capture']['request_id'] == old['id'], 'Exact failed judge request')
        new = collection.compile_review(old, prices, now)
        require(new['compiled_review']['compact_packet']['parent'] == old['compiled_review']['compact_packet']['parent'], 'Answer/task/rubric changed')
        require(new['compiled_review']['host_map'] == old['compiled_review']['host_map'], 'Saved candidate provenance changed')
        require(all(new[k] != old[k] for k in FIELDS), 'New substantive output contract must change every identity')
        requests.append(new)
        for p in (source,capture): pins[str(p.relative_to(ROOT))] = digest(p)
        audit.append({**row, 'source_request':str(source.relative_to(ROOT)),
            'source_request_sha256':digest(source), 'source_capture':str(capture.relative_to(ROOT)),
            'original_identity':{k:old[k] for k in FIELDS}, 'new_identity':{k:new[k] for k in FIELDS},
            'new_position':len(requests)-1, 'saved_answer_sha256':old['compiled_review']['host_map'],
            'judge':old['provider'], 'judge_settings':old['compiled_review']['settings']})
    authority = deepcopy(read(ROOT/'work/large-batch1-v1/FRESH_AUTHORITY.json'))
    closed_path = ROOT/'work/large-batch1-unit15-unsent-v1/run/CLOSED.json'
    closed = read(closed_path)
    require(closed['audit_verified'] and all(x['state']=='closed' for x in closed['state']['units']), 'All old units closed')
    require(closed['new_held_micro']==283410000 and sum(x['held'] for x in closed['state']['units'])==283410000, 'Exact carried prior holds')
    pins[str(closed_path.relative_to(ROOT))] = digest(closed_path)
    for field in FIELDS:
        authority['blocked'][field] = sorted(set(authority['blocked'][field]) | {r[field] for r in closed['state']['requests']})
        values = [r[field] for r in requests]
        require(len(set(values)) == 35 and not set(values)&set(authority['blocked'][field]), 'Blocked/duplicate identity')
    for file in (WORK/'prices').iterdir():
        if file.is_file(): pins[str(file.relative_to(ROOT))] = digest(file)
    pins[str((WORK/'OWNER_SCOPE.json').relative_to(ROOT))] = digest(WORK/'OWNER_SCOPE.json')
    authority.update(prior_retained_micro=994320000, prior_retained_components_micro=[710910000,283410000],
        fresh_cap_micro=300000000, superseded_old_available_micro=16590000,
        old_unused_balance_carried_micro=0, previous_book_sha256=OLD_BOOK_SHA,
        owner_authorization=str((WORK/'OWNER_SCOPE.json').relative_to(ROOT)),
        aggregate_planned_hold_micro=None)
    authority['protected_files'].update({str(ROOT/p):h for p,h in pins.items()})
    total = sum(r['quote_micro'] for r in requests)
    hold = (total+9999)//10000*10000
    authority['aggregate_planned_hold_micro'] = hold
    design = dict(version=protocol.VERSION, unit=UNIT, maximum_calls=35, hold_micro=hold,
        full_quote_micro=total, window_seconds=14400, prior_holds_released=False,
        baseline_sha256=BASELINE_SHA, original_candidate_unknowns_excluded=3,
        duplicate_reviews_excluded=10, judge_counts=dict(Counter(r['provider'] for r in requests)),
        source_pins=pins, requests_sha256=sha(requests), targets_sha256=sha(audit),
        one_attempt_per_target=True, frozen_grading_rules_preserved=True)
    save(WORK/'TARGETS.json', audit)
    save(WORK/'REQUESTS.json', requests)
    save(WORK/'FRESH_AUTHORITY.json', authority)
    save(WORK/'DESIGN.json', design)
    print(json.dumps({k:v for k,v in design.items() if k!='source_pins'}), flush=True)


def source_pins():
    # Only the active import closure and explicit new sources; no broad repository
    # scans or repeated historical suites. Historical inputs are separately bound.
    from . import runtime
    pins = {}
    for module in list(sys.modules.values()):
        path = getattr(module, '__file__', None)
        if path:
            p = Path(path).resolve()
            if p.suffix == '.py' and p.is_relative_to(ROOT):
                pins[str(p.relative_to(ROOT))] = digest(p)
    for p in (ROOT/'companions/batch1_recovery_v1').glob('*.py'):
        pins[str(p.relative_to(ROOT))] = digest(p)
    for name in ('DESIGN.json','TARGETS.json','REQUESTS.json','FRESH_AUTHORITY.json'):
        p = WORK/name; pins[str(p.relative_to(ROOT))] = digest(p)
    return pins


def seal():
    proof = read(WORK/'TEST_PROOF.json')
    require(proof['passed'] and digest(WORK/proof['test_log']) == proof['test_log_sha256'], 'Focused tests must pass')
    pins = source_pins()
    require(pins == proof['source_pins'], 'Tested source changed')
    authority = read(WORK/'FRESH_AUTHORITY.json')
    verify_files(authority['protected_files'])
    require(not BOOK.exists(), 'Fresh recovery epoch not installed')
    save(WORK/'READY.json', dict(tested=True, paid_calls=0, source_pins=pins,
        test_proof_sha256=digest(WORK/'TEST_PROOF.json'), authority_sha256=digest(WORK/'FRESH_AUTHORITY.json'),
        created_at=time.time(), exclusive_single_use_launch=True))
    print('Focused proof sealed; no hold or provider call created.', flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','seal'])
    args=parser.parse_args();build() if args.action=='build' else seal()
