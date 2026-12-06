"""Unadmitted Ling roster/catch-up design over the already-frozen broader bank."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import json
from . import bridge

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work/ling-roster-v1'
MODEL = 'inclusionai/ling-3.1-flash'


def read(path):
    return json.loads(path.read_text())


def profile():
    return read(WORK / 'LING_PROFILE.json')


def verify_sources():
    p = profile()
    endpoint_path = ROOT / p['evidence_file']
    catalog_path = ROOT / p['catalog_file']
    bridge.require(bridge.digest(endpoint_path.read_bytes()) == p['evidence_sha256'], 'Endpoint evidence drift')
    bridge.require(bridge.digest(catalog_path.read_bytes()) == p['catalog_sha256'], 'Catalog evidence drift')
    e = next(x for x in read(endpoint_path)['data']['endpoints'] if x['tag'] == p['provider_slug'])
    m = next(x for x in read(catalog_path)['data'] if x['id'] == MODEL)
    bridge.require(m['canonical_slug'] == p['canonical_model'] and e['provider_name'] == p['provider_name'], 'Route drift')
    bridge.require(e['quantization'] == p['quantization'] == 'fp8', 'Precision evidence drift')
    bridge.require(e['supported_parameters'] == p['supported_parameters'] and 'reasoning' in e['supported_parameters'], 'Capability evidence drift')
    bridge.require(m['reasoning'] == p['reasoning_selection_basis'] and 'supported_efforts' not in m['reasoning'], 'Effort selection changed')
    for k in ('prompt', 'completion'):
        current = Decimal(e['pricing'][k]) * 1000000
        discount = Decimal(str(e['pricing']['discount']))
        bridge.require(0 <= discount < 1, 'Invalid public discount')
        bridge.require(Decimal(p['currently_advertised_discounted_rates_per_million'][k]) == current, 'Current price evidence drift')
        bridge.require(Decimal(p['rates_per_million'][k]) == current / (1-discount), 'Undiscounted ceiling drift')
    frozen = read(ROOT / 'work/broader-bank-v1/FROZEN.json')
    for name, h in frozen['source_pins'].items():
        bridge.require(bridge.digest((ROOT/name).read_bytes()) == h, 'Frozen bank changed')
    return p


def roster():
    # Preserve all six historical profiles/settings as exact source references.
    old = read(ROOT / 'work/broader-wave-c-v1/run/MANIFEST.json')['plan']['candidate_slots']
    entries = {}
    for s in old:
        entries.setdefault(s['candidate_model'], {'model':s['candidate_model'], 'provider':s['provider'], 'profile':deepcopy(s['profile']), 'role':'candidate'})
    bridge.require(len(entries) == 6 and MODEL not in entries, 'Original six-model roster')
    entries[MODEL] = {'model':MODEL, 'provider':'openrouter', 'profile':verify_sources(), 'role':'candidate', 'live_validation_pending':True}
    return list(entries.values())


def build(first_wave_only=False):
    p = verify_sources()
    bank = read(ROOT / 'work/broader-bank-v1/BANK.json')
    families = [f for f in bank['families'] if not first_wave_only or f['batch'] == 1 and f['topic_index'] == 1]
    expected = 6 if first_wave_only else 108
    bridge.require(len(families) == expected, 'Fixed bank family count')
    unit = 'ling-first-wave-v1' if first_wave_only else 'ling-panel-v1'
    candidates, reviews = [], []
    for f in families:
        for lang in ('en', 'zh-Hans'):
            # One task identity across catch-up and later batching. A different
            # grouping must not create a new identity for an already-consumed task.
            sid = '/'.join(('ling-panel-v1', f['id'], MODEL, lang))
            slot = {'id':sid, 'family':f['id'], 'group':f['category'], 'language':lang, 'stage':'single', 'dependency':None,
                    'provider':'openrouter', 'candidate_model':MODEL, 'profile':deepcopy(p),
                    'prompt':f['prompts'][lang], 'system_instruction':bank['system_instruction']}
            candidates.append(slot)
            for j in ('google', 'minimax'):
                reviews.append({'id':sid+'/'+j, 'family':f['id'], 'group':f['category'], 'language':lang, 'stage':'single',
                                'judge':j, 'answer_slots':[sid], 'criterion_ids':[f['rubric']['anchor']['criterion_id']]})
    out = {'version':unit, 'candidate_slots':candidates, 'review_slots':reviews, 'maximum_new_calls':len(candidates)+len(reviews),
           'bank_sha256':bridge.sha(bank), 'bank_freeze_file':'work/broader-bank-v1/FROZEN.json',
           'historical_results_changed':False, 'other_models_regenerated':False, 'new_paid_admission_ready':False,
           'precondition':'Distinct bounded native package, real fresh prices, closed predecessor, sole transport and atomic cap; Ling smoke verified first.'}
    out['plan_sha256'] = bridge.sha(out)
    return out


def candidate_request(slot, now):
    return bridge.compile_request(slot['profile'], {k:slot[k] for k in ('id','family','language')}, slot['system_instruction'], slot['prompt'], now)


def forecast():
    p = verify_sources()
    candidate = bridge.quote(p, p['observed_at'])['reserve_micro']
    old = read(ROOT / 'work/broader-panel-v1/BUDGET_DESIGN.json')
    pair = sum(x['conservative_quote_micro'] for x in old['judge_profiles_unchanged'])
    per_answer = candidate + pair
    round_cent = lambda n: ((n + 9999)//10000)*10000
    old_two_family_quote = read(ROOT / 'work/broader-wave-c-v1/READY_SUMMARY.json')['full_scope_quote_micro']
    seven_unit_quote = old_two_family_quote + 4*per_answer
    smoke = round_cent(2*per_answer)
    catchup = round_cent(12*per_answer)
    seven_hold = round_cent(seven_unit_quote)
    available = read(ROOT / 'work/broader-first-wave-v1/REPORT.json')['collection_summary']['fresh_available_micro']
    return {'kind':'Offline reservation forecast; not a live admission or invoice', 'ling_candidate_quote_micro':candidate,
            'unchanged_native_judge_pair_quote_micro':pair, 'two_language_smoke':{'answers':2,'reviews':4,'calls':6,'quote_micro':2*per_answer,'hold_micro':smoke},
            'six_family_catchup':{'answers':12,'reviews':24,'calls':36,'quote_micro':12*per_answer,'hold_micro':catchup},
            'future_seven_model_two_family_unit':{'answers':28,'reviews':56,'calls':84,'quote_micro':seven_unit_quote,'hold_micro':seven_hold},
            'seven_model_panel':{'models':7,'families':108,'answers':1512,'reviews':3024,'calls':4536,'calls_each_large_batch':1512},
            'remaining_large_batch1_including_smoke':{'calls':1302,'hold_micro':smoke+catchup+15*seven_hold,'additional_authority_gap_micro':max(0,smoke+catchup+15*seven_hold-available)},
            'remaining_full_panel_including_smoke':{'calls':4326,'hold_micro':smoke+catchup+51*seven_hold,'additional_authority_gap_micro':max(0,smoke+catchup+51*seven_hold-available)},
            'current_fresh_available_micro':available, 'new_holds_admitted_micro':0, 'actual_charges_unknown':True,
            'native_rates_are_saved_forecast_inputs_not_refreshed_admission_evidence':True,
            'future_rates_and_argon_december1_change_require_requote':True}
