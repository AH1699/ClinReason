"""Derive the remaining batch from frozen tasks and verified closed evidence."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
import hashlib
import json
import sqlite3

from companions.openrouter_candidate_v2 import bridge as router
from companions.ling_candidate_v1 import bridge as ling
from companions.openrouter_candidate_v1 import native_candidate

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/large-batch1-preparation-v1'
FIELDS = ('id', 'logical', 'semantic', 'payload_sha256')
COMPLETED = ('broader-wave-a-v1', 'broader-wave-b-v1', 'broader-wave-c-v1', 'ling-first-wave-v1')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def task_key(slot):
    # Independent of unit/slot IDs: renaming a consumed task cannot hide it.
    return slot['family'], slot['candidate_model'], slot['language']


def select_remaining(families, consumed, models):
    selected = []
    for family in families:
        if family['batch'] != 1:
            continue
        keys = {(family['id'], model, lang) for model in models for lang in ('en', 'zh-Hans')}
        overlap = keys & consumed
        require(not overlap or overlap == keys, 'Partial consumed family requires explicit reconciliation')
        if not overlap:
            selected.append(family)
    return selected


def ensure_new(slot, request, consumed, blocked):
    require(task_key(slot) not in consumed, 'Consumed family/model/language')
    for field in FIELDS:
        require(request[field] not in blocked[field], 'Consumed or uncertain request identity: ' + field)


def reservation(profile):
    output = profile.get('completion_cap', profile.get('completion_cap_including_reasoning'))
    rates = profile['rates_per_million']
    token_micro = Decimal(profile['input_cap']) * Decimal(rates['prompt']) + Decimal(output) * Decimal(rates['completion'])
    return int((token_micro * Decimal('1.30') + Decimal(10000)).to_integral_value(rounding=ROUND_CEILING))


def budget(quote_micro, units, available_micro):
    hold = ((quote_micro + 9999) // 10000) * 10000
    total = hold * units
    return {'unit_quote_micro': quote_micro, 'unit_hold_micro': hold,
            'units': units, 'aggregate_hold_micro': total,
            'available_micro': available_micro, 'gap_micro': max(0, total - available_micro),
            'aggregate_funded': total <= available_micro,
            'hold_release_authorized': False, 'actual_charges_unknown': True}


def build():
    bank = read(ROOT / 'work/broader-bank-v1/BANK.json')
    frozen = read(ROOT / 'work/broader-bank-v1/FROZEN.json')
    for path, expected in frozen['source_pins'].items():
        require(digest(ROOT/path) == expected, 'Frozen source changed: ' + path)
    pins = dict(frozen['source_pins'])
    fetch = read(WORK/'PUBLIC_FETCH.json')
    require(fetch['all_public_fetches_succeeded'], 'Incomplete official evidence')
    for name, receipt in fetch['sources'].items():
        require(digest(WORK/name) == receipt['sha256'], 'Public evidence changed')
        pins[str((WORK/name).relative_to(ROOT))] = receipt['sha256']
    for name in ('PROFILES.json', 'NATIVE_OBSERVATION.json', 'PUBLIC_FETCH.json', 'OWNER_SCOPE.json', 'build_evidence.py', 'refresh_public.py'):
        pins[str((WORK/name).relative_to(ROOT))] = digest(WORK/name)
    authority_scope = read(WORK/'OWNER_SCOPE.json')
    require(authority_scope['new_available_cap_micro'] == 200000000 and authority_scope['superseded_old_available_micro'] == 87610000, 'Exact clarified replacement authority')
    inputs = read(ROOT / 'work/ling-first-wave-v1/SEVEN_MODEL_INPUTS.json')
    completed_slots = []
    for unit in COMPLETED:
        directory = ROOT/'work'/unit
        for name, expected in inputs[unit].items():
            require(digest(directory/name) == expected, 'Completed input changed')
            pins[str((directory/name).relative_to(ROOT))] = expected
        require(read(directory/'VERIFICATION.json')['closed_replay_equal'], 'Unverified predecessor')
        completed_slots.extend(read(directory/'run/MANIFEST.json')['plan']['candidate_slots'])
    consumed = {task_key(slot) for slot in completed_slots}
    require(len(consumed) == len(completed_slots) == 84, 'Exact completed cohort')
    profiles = read(WORK/'PROFILES.json')
    prices = read(WORK/'NATIVE_OBSERVATION.json')
    models = [profile['model'] for profile in profiles]
    require(len(set(models)) == len(models) == 7, 'Exact seven-model roster')
    verification = read(ROOT/'work/ling-first-wave-v1/VERIFICATION.json')
    closed = ROOT/'work/ling-first-wave-v1/closed-book.sqlite'
    require(digest(closed) == verification['closed_book_sha256'], 'Closed snapshot hash mismatch')
    # Explicit immutable saved snapshot; never opens the live authority book.
    connection = sqlite3.connect(closed.as_uri()+'?mode=ro&immutable=1', uri=True)
    try:
        require(all(row[0] == 'closed' for row in connection.execute('SELECT state FROM units')), 'Predecessor remains open')
        authority = json.loads(connection.execute('SELECT authority FROM epoch').fetchone()[0])
        blocked = {field: set(authority['blocked'][field]) for field in FIELDS}
        for row in connection.execute('SELECT id,logical,semantic,payload_sha256 FROM requests'):
            for field, value in zip(FIELDS, row):
                blocked[field].add(value)
        retained = connection.execute('SELECT SUM(held) FROM units').fetchone()[0]
    finally:
        connection.close()
    require(retained == 112390000, 'Unexpected retained history')
    remaining = select_remaining(bank['families'], consumed, models)
    require(len(remaining) == 30, 'Exact remaining Batch 1 scope')
    require(set(Counter(f['category'] for f in remaining).values()) == {5}, 'Five families per category')
    categories = bank['categories']
    order = {category: i for i, category in enumerate(categories)}
    remaining.sort(key=lambda f: (f['topic_index'], order[f['category']]))
    ling_inventory = {s['id']: s for s in read(ROOT/'work/ling-roster-v1/LING_PANEL_PLAN.json')['candidate_slots']}
    units, screens = [], []
    for offset in range(0, 30, 2):
        candidates, reviews = [], []
        for family in remaining[offset:offset+2]:
            for profile in profiles:
                for language in ('en', 'zh-Hans'):
                    is_ling = profile['model'] == 'inclusionai/ling-3.1-flash'
                    prefix = 'ling-panel-v1' if is_ling else 'broader-panel-v1'
                    sid = '/'.join((prefix, family['id'], profile['model'], language))
                    provider = 'openrouter' if 'provider_slug' in profile else ('minimax' if profile['model'] == 'MiniMax-M3' else 'google')
                    slot = {'id': sid, 'family': family['id'], 'group': family['category'], 'language': language,
                            'candidate_model': profile['model'], 'provider': provider, 'stage': 'single', 'dependency': None,
                            'profile': deepcopy(profile), 'prompt': family['prompts'][language], 'system_instruction': bank['system_instruction']}
                    if is_ling:
                        saved = ling_inventory[sid]
                        require(all(saved[k] == slot[k] for k in slot if k != 'profile'), 'Stable Ling task identity changed')
                    short = {k: slot[k] for k in ('id', 'family', 'language')}
                    if provider == 'openrouter':
                        adapter = ling if is_ling else router
                        request = adapter.compile_request(profile, short, slot['system_instruction'], slot['prompt'], profile['observed_at'])
                    else:
                        request = native_candidate.compile_request(profile, short, slot['system_instruction'], slot['prompt'], prices, prices['observed_at'])
                    ensure_new(slot, request, consumed, blocked)
                    for field in FIELDS:
                        blocked[field].add(request[field])
                    screens.append({'slot_id': sid, 'task_key': list(task_key(slot)), 'identity': {k: request[k] for k in FIELDS}, 'quote_micro': request['quote_micro']})
                    candidates.append(slot)
                    for judge in ('google', 'minimax'):
                        reviews.append({'id': sid+'/'+judge, 'family': family['id'], 'group': family['category'], 'language': language,
                                        'stage': 'single', 'judge': judge, 'answer_slots': [sid], 'criterion_ids': [family['rubric']['anchor']['criterion_id']]})
        units.append({'unit': f'large-batch1-unit-{offset//2+1:02d}-v1', 'candidate_slots': candidates,
                      'review_slots': reviews, 'maximum_new_calls': 84, 'window_seconds': 14400,
                      'new_paid_admission_ready': False, 'review_identities_screen_before_dispatch': True})
    judge_profiles = read(ROOT/'work/broader-panel-v1/BUDGET_DESIGN.json')['judge_profiles_unchanged']
    for profile in judge_profiles:
        provider = 'google' if profile['model'] == 'gemini-4-argon' else 'minimax'
        require([Decimal(profile['rates_per_million'][k]) for k in ('prompt', 'completion')] == [Decimal(x) for x in prices[provider]['rates_per_million_usd'][profile['model']]], 'Judge price differs')
    pair = sum(reservation(p) for p in judge_profiles)
    quote = sum(x['quote_micro'] for x in screens[:28]) + 28*pair
    require(all(sum(x['quote_micro'] for x in screens[i:i+28])+28*pair == quote for i in range(0, 420, 28)), 'Unit quote differs')
    budget_report = budget(quote, 15, authority_scope['new_available_cap_micro'])
    return {'version': 'large-batch1-preparation-v1', 'source_pins': pins, 'closed_book_sha256': digest(closed),
            'completed_task_keys': sorted(consumed), 'remaining_family_ids': [f['id'] for f in remaining],
            'counts': {'families': 30, 'answers': 420, 'reviews': 840, 'calls': 1260},
            'units': units, 'candidate_identity_screen': screens, 'budget': budget_report,
            'paid_calls': 0, 'new_holds': 0, 'native_admission_implemented': False,
            'future_requirements': ['Fund aggregate scope', 'Install exact replacement allowance with protected prior history',
                                    'Implement and test distinct native admission/transport/replay/reporting',
                                    'Check current sole ownership and full evidence window at admission',
                                    'Inspect every closed unit before its successor']}


if __name__ == '__main__':
    report = build()
    # Repeatable offline preparation, never a seal/admission or a live replay.
    with (WORK/'PLAN.json').open('w') as target:
        json.dump(report, target, ensure_ascii=False, indent=2)
    print(json.dumps({'counts': report['counts'], 'budget': report['budget'], 'candidate_identity_checks': len(report['candidate_identity_screen'])}, indent=2))
