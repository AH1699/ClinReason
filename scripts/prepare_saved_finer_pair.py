"""One fixed saved-answer diagnostic proposal; no admission, sender or regrading.

Reuse prospective_review for wire composition/interpretation and semantic_pair_view
for the two planned reviewer positions. This prepares data, not another runner.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path
import sqlite3
import unicodedata

from benchmark.partner_beta import prospective_review as review
from benchmark.partner_beta import semantic_pair_view_v1 as pair
from benchmark.partner_beta import canonical_task_history as history

ROOT = Path(__file__).resolve().parents[1]
TARGET = 'HC-MT-MEDSAFE-019/initial/1'
RUN = 'work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e'
REGISTER = 'data/audit/real_history_protocol_lookup_v1_requests.json'
REGISTER_SHA = 'b4c6be10077cd4805540200d78e8e2a1f172af8638842aaa9a66958c45304ef7'
CLOSED = 'data/audit/s94_window9_closed_readout.json'
CLOSED_SHA = '5e4e7ed24c3f206df04397e6856c9926a517e0ec3449a875f953a983ffe22ab9'
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
LEDGER_SHA = 'b1977a2a18f7cc755137d29bd60b5cb6df2ae1d37f99968d78021c1df4deafcf'
SELECTION = (('A', 'gemini-3.5-flash-lite', '0448', ('0465', '0466')),
             ('B', 'MiniMax-M3', '0446', ('0461', '0462')))
REVIEWERS = {'review_google': ('google', 'gemini-3.8-flash'),
             'review_minimax': ('minimax', 'MiniMax-M3')}
ORDER = (('A', 'review_google'), ('B', 'review_google'),
         ('A', 'review_minimax'), ('B', 'review_minimax'))
PRICES = {'google': ('0.75', '3.75'), 'minimax': ('0.45', '1.80')}
require = review.q.require
sha = lambda value: hashlib.sha256(review.wire.encoded(value)).hexdigest()
digest = lambda raw: hashlib.sha256(raw).hexdigest()
normalize = lambda text: ' '.join(unicodedata.normalize('NFC', text).split())
money = lambda x: format(Decimal(x).quantize(Decimal('.000001'), rounding=ROUND_CEILING), 'f')


def checked(path, expected):
    raw = (ROOT / path).read_bytes()
    require(digest(raw) == expected, 'Saved source changed: ' + path)
    return json.loads(raw)


def packet_answers(packet):
    result = []
    for turn in packet.get('transcript', []):
        if turn['role'] == 'assistant':
            text = turn.get('content')
            if text is None:
                text = ''.join(chunk[1] for chunk in turn['chunks'])
            require(type(text) is str, 'Unknown saved answer layout')
            result.append(text)
    return result


def validate_source(packet, answer):
    d = review.q.anchors.definition(TARGET, 'en')
    require(packet['language'] == 'en' and packet['scoring_stage'] == 'initial'
            and packet['case_content_hash'] == d['case_content_hash']
            and packet['transcript'][:-1] == d['context']
            and packet_answers(packet) == [answer], 'Exact source/stage/context/answer required')
    anchor = next(a for a in packet['criterion_anchors'] if a['requirement_index'] == 1)
    require(anchor == d['original_anchor'], 'Original criterion/equivalents changed')
    return review.q.anchors.template(TARGET, 'en', answer)


def load_pair():
    records = checked(REGISTER, REGISTER_SHA)['records']
    closed = checked(CLOSED, CLOSED_SHA)
    require(closed['finite_execution_closed'] and closed['saved_data_only']
            and not closed['replay']['journal_open_or_incomplete'], 'Closed original evidence required')
    by_id = {r['record_id']: r for r in records}
    pins = {REGISTER: REGISTER_SHA, CLOSED: CLOSED_SHA}

    def event(position):
        record = by_id[RUN + '/events/' + position]
        require(record['original_state'] == 'accepted' and
                record['representation'] == 'original_journal_attempt', 'Accepted original event required')
        values = {}
        for name, expected in record['evidence_sha256'].items():
            path = record['source'] + '/' + name
            require(digest((ROOT / path).read_bytes()) == expected, 'Original event artifact changed')
            pins[path] = expected
            if name.endswith(('/payload.json', '/reservation.json', '/0001.accepted.json')):
                values[name.split('/')[-1]] = checked(path, expected)
        payload, reservation, accepted = values['payload.json'], values['reservation.json'], values['0001.accepted.json']
        require(sha(payload) == record['canonical_payload_sha256'] and
                reservation['row']['id'] == record['identity']['job_id'], 'Original event identity differs')
        raw_path = RUN + '/events/' + position + '/transport/0001.raw.bin'
        require(digest((ROOT / raw_path).read_bytes()) == accepted['raw_sha256'], 'Accepted capture differs')
        return record, payload, accepted['result']

    samples = []
    for alias, model, answer_pos, judgments in SELECTION:
        record, payload, result = event(answer_pos)
        require(record['identity']['model'] == model and record['identity']['kind'] == 'candidate',
                'Original candidate differs')
        answer = result['text']; old = []; item = None
        for position, (_, judge) in zip(judgments, REVIEWERS.values()):
            rec, request, accepted = event(position)
            require(request['model'] == judge and rec['identity']['kind'] == 'judge_first', 'Original judge differs')
            packet = json.loads(request.get('input') or request['messages'][-1]['content'])
            # Old compact packets encode assistant turns as source chunks.
            packet = deepcopy(packet)
            for turn in packet['transcript']:
                if 'content' not in turn:
                    turn['content'] = ''.join(x[1] for x in turn.pop('chunks'))
            current = validate_source(packet, answer)
            require(item is None or item == current, 'Original judges saw different tasks')
            item = current
            assessment = next(a for a in accepted['criterion_assessments'] if a['requirement_index'] == 1)
            score = next(r for r in closed['first_score_records'] if r['family_id'] == TARGET.split('/')[0]
                and r['language'] == 'en' and r['candidate_model'] == model and r['judge'] == judge)
            require(score['split'] == 'development' and assessment['status'] == 'partial'
                    and ['initial', 1, 'partial'] in score['vector']['criteria'], 'Fixed partial tie/source join changed')
            old.append({'judge': judge, 'criterion_status': assessment['status'],
                'conversation_score_for_context_only': deepcopy(score['score']),
                'original_judgment_record': rec['record_id'], 'assessment_sha256': sha(assessment)})
        context = item['definition']['context']
        if 'messages' in payload:
            require(payload['messages'][1:] == context, 'Original candidate context changed')
        else:
            expected = 'Conversation so far (reply only to the final user turn):\n\n<user turn="1">\n' + context[0]['content'] + '\n</user>'
            require(payload['input'] == expected, 'Original candidate context changed')
        samples.append({'alias': alias, 'candidate_model_local_only': model,
            'source_record': record['record_id'], 'item': item, 'historical_comparison_local_only': old})
    return samples, records, pins


def strings(value):
    if isinstance(value, dict):
        for child in value.values(): yield from strings(child)
    elif isinstance(value, list):
        for child in value: yield from strings(child)
    elif isinstance(value, str): yield value


def screen(samples, records, pins):
    """Finite source screen, not an installed history-clearance capability."""
    targets = {normalize(s['item']['answer']['text']) for s in samples}
    relations = []; count = 0
    for r in records:
        kind = r['representation']
        if kind not in ('original_journal_attempt', 'original_bank_attempt', 'initial_operational_attempt_partial_identity'):
            continue
        payload = (history.evidence(r, '/payload.json') if kind == 'original_journal_attempt'
                   else history.evidence(r, 'request.json', transport=True)['payload'])
        require(sha(payload) == r['canonical_payload_sha256'], 'Original payload identity differs')
        count += 1
        content = payload.get('input') or payload.get('messages', [{}])[-1].get('content', '')
        try: inner = json.loads(content)
        except (TypeError, ValueError): continue
        packet = inner.get('case_packet', inner)
        if not any(normalize(a) in targets for a in packet_answers(packet)): continue
        schema = payload.get('response_format', {}).get('schema')
        if schema is None:
            instruction = payload.get('messages', [{}])[0].get('content', '')
            require(instruction.count('Required JSON Schema:\n') == 1, 'Matching task has unexamined requested output')
            schema = json.loads(instruction.split('Required JSON Schema:\n')[1])
        props = schema['properties']; statuses = props['criterion_assessments']['items']['properties']['status']['enum']
        require(set(statuses) == {'met', 'partial', 'missed', 'unclear'}
                and set(props) <= {'criterion_assessments', 'critical_errors', 'packet_sha256', 'evidence_version', 'dimension_observations'},
                'Matching prior finer/unknown task; new wrapper is not novelty')
        relations.append({'record_id': r['record_id'], 'payload_sha256': sha(payload),
            'relation': 'original_S36_criterion_assessment_not_new_feature_level_observation', 'still_excluded': True})
    require(count == 2939, 'Original finite producer membership changed')
    receipt = checked(history.closure.RECEIPT, history.closure.RECEIPT_SHA)
    pins[history.closure.RECEIPT] = history.closure.RECEIPT_SHA
    finer = []
    for path, external in history.closure.JUDGES.items():
        expected = receipt['actual_ledger_inventory_sha256'][path]
        meta, rows = history.closure.ledger(path, expected); pins[path] = expected
        if external:
            expected = receipt['inherited_protected_sha256'][external]
            manifest = checked(external, expected); pins[external] = expected
            if 'registration' in meta: manifest = manifest['plan']
        else: manifest = meta['registration']['plan']
        for row in manifest['requests']:
            inner = json.loads(row['payload']['input']); packet = inner.get('case_packet', inner)
            require(not any(normalize(a) in targets for a in packet_answers(packet)),
                    'Old planned fine review already contains this answer; no replacement')
        finer.append({'source': path, 'planned': len(manifest['requests']), 'claimed': len(rows), 'same_answer': 0})
    lp = ROOT / LEDGER
    require(digest(lp.read_bytes()) == LEDGER_SHA and not any(Path(str(lp)+s).exists() for s in ('-wal','-shm','-journal')),
            'Current parent drift or active journal')
    with sqlite3.connect(lp.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        units = [json.loads(v) for v, in db.execute('SELECT data FROM units')]
        requests = [json.loads(v) for v, in db.execute('SELECT data FROM requests')]
    require(len(units) == 8 and len(requests) == 22 and all(u['state'] in ('closed','closed_uncertain') for u in units),
            'Current closed parent membership differs')
    require(not any(normalize(t) in targets for t in strings([units, requests])), 'Current consumed/planned review match')
    exposure = sum(max(u['reserve'], sum(r['exposure'] for r in requests if r['unit'] == u['id']))
        for u in units if u['id'] != 'triage-component-probe-v1-four-slots')
    require(exposure == 38610000 and digest(lp.read_bytes()) == LEDGER_SHA, 'Parent/budget changed during read')
    pins[LEDGER] = LEDGER_SHA
    return {'original_payloads_checked': count, 'same_answer_original_coarse_tasks': relations,
        'old_saved_review_plans': finer, 'closed_units': 8, 'current_request_count': 22,
        'current_request_states': dict(Counter(r['state'] for r in requests)),
        'full_current_plans_screened': True, 'stopped_96_and_closed_16_all_slots_retained': True,
        'substantive_match_to_consumed_finer_task_found': False,
        'runtime_history_clearance': False, 'global_history_complete': False,
        'opaque_and_all_original_exclusions_retained': True,
        'limit': 'Pinned finite source screen only; current full producer/parent/inventory and all identity exclusions must still bind atomically at installation and both send checks.'}


def build():
    samples, records, pins = load_pair()
    history_result = screen(samples, records, pins)
    rows = []
    for alias, role in ORDER:
        sample = next(s for s in samples if s['alias'] == alias)
        provider, model = REVIEWERS[role]; reviewer = provider+'::'+model
        request = review.compose(sample['item'], reviewer, provider, model,
            mode='schema' if provider == 'google' else 'prompt_only', max_output_tokens=8192)
        size = len(review.wire.encoded(request['body']))
        require(size <= 32768, 'Fixed conservative input scenario exceeded')
        ri, ro = map(Decimal, PRICES[provider])
        token = (32768*ri + 8192*ro)/1000000
        descriptor = {'criterion_id': TARGET, 'language': 'en', 'context': sample['item']['definition']['context'],
            'features': sample['item']['definition']['features'], 'answer_sha256': sample['item']['answer']['sha256'],
            'reviewer': reviewer, 'task': 'feature_level_observations_under_existing_five_level_rubric'}
        rows.append({'slot': len(rows), 'answer_alias_local_only': alias, 'role': role,
            'reviewer_id': reviewer, 'item': deepcopy(sample['item']), 'request': request,
            'substantive_descriptor': descriptor, 'proposed_content_key': sha(descriptor),
            'native_identity_verified': False, 'request_bytes': size,
            'token_scenario_usd': money(token),
            'conservative_request_exposure_usd': money(token*Decimal('1.30')+Decimal('.10'))})
    require(len({r['proposed_content_key'] for r in rows}) == 4, 'Duplicate fixed task')
    scenario = sum(Decimal(r['conservative_request_exposure_usd']) for r in rows)
    require(scenario <= Decimal('.72'), 'Fixed outer envelope insufficient')
    pins.update(review.SOURCES)
    for name in ('scripts/prepare_saved_finer_pair.py', 'benchmark/partner_beta/prospective_review.py',
                 'benchmark/partner_beta/semantic_pair_view_v1.py'):
        pins[name] = digest((ROOT/name).read_bytes())
    return {'version': 'saved-partial-tie-finer-proposal-v1', 'status': 'offline_proposal_not_installed_or_admitted',
        'question': 'For two saved answers rated partial on the same requirement by both original judges, do the existing finer observations yield distinct determinate ordinal levels, preserve the tie, disagree by judge, or remain unresolved?',
        'selection': 'Purposive exposed-development English initial-stage pair, fixed before new outcomes; both have compatible context and both original judges label requirement 1 partial. Not random, representative, or selected to force a gap.',
        'criterion_id': TARGET, 'language': 'en', 'samples_local_only': samples, 'rows': rows,
        'blindness': 'Only request.body plus its non-auth headers goes to the provider. Candidate identities, original grades/rationales, pair aliases, selection question and expected outcomes are local. No author grade supplied. Providers may infer style; not proven blind.',
        'history_screen': history_result, 'sources_sha256': pins,
        'readout_path': ['prospective_review.evaluate', 'semantic_pair_view_v1.compare'],
        'decision': {'complete_design': 'All four accepted and interpretable; report each judge separately, without averaging.',
            'two_answer_relation_per_judge': ['different_determinate_levels', 'same_determinate_level', 'unresolved_or_missing'],
            'positive_signal': 'Both judges independently report the same strict ordering on this one pair; descriptive only, not validity or reliability.',
            'finite_exit': 'Close after four slots or first rejection/unknown/guard/budget/time stop. Any missing or unresolved position remains explicit; no replacement or larger follow-up is automatic.',
            'repeats': 0, 'repeat_reliability_established': False, 'historical_regrading': False,
            'category_or_overall_from_finer': None, 'clinical_validation': False, 'target_mean': None},
        'execution_limits': {'paid_calls': 4, 'candidate_calls': 0, 'serial_only': True, 'unit_seconds': 3600,
            'request_timeout_seconds': 240, 'output_token_limit': 8192, 'response_max_bytes': 2097152,
            'retries': 0, 'refill': False, 'resume': False, 'fallback': False, 'successor': False,
            'stop_on_first_rejection_unknown_or_guard': True},
        'public_price_check': {'checked_utc': '2026-11-13T00:08:47Z', 'refresh_before_activation': True,
            'google_url': 'https://aistudio.google.com/docs/pricing#gemini-3.8-flash',
            'google_standard_usd_per_million': ['0.75','3.75'], 'google_rate_period_end': '2026-12-31',
            'minimax_url': 'https://platform.minimax.io/docs/pricing/overview',
            'minimax_standard_usd_per_million': ['0.30','1.20'],
            'minimax_conservative_priority_usd_per_million': ['0.45','1.80'],
            'thinking_tokens_in_output': True, 'invoice': False},
        'budget': {'input_token_scenario': 32768, 'reserve_multiplier': '1.30', 'fee_room_each_usd': '0.10',
            'actual_usage_fee_room_each_usd': '0.01', 'four_request_scenarios_usd': money(scenario),
            'proposed_outer_reserve_usd': '0.720000', 'current_retained_exposure_usd': '38.610000',
            'current_headroom_usd': '11.390000', 'if_admitted_exposure_usd': '39.330000',
            'if_admitted_headroom_usd': '10.670000', 'cap_usd': '50.000000',
            'new_reservations_usd': '0.000000', 'holds_released': False,
            'note': 'Conservative token scenario with fee room, not a billing ceiling. Retain outer hold; child estimates count inside it. Unknown usage, fees or exposure threatening cap stops further sends.'},
        'remaining_activation_requirements': [
            'Exact four-review-only installation over the maintained coordinator; all existing installations are bound to other closed units, so no old grant is reusable.',
            'Bind current full history/parent/account/route/model/price/time plus atomic admission and claim, and both existing send checks. Preserve every old hold and unknown, including all 96 and 16 closed design identities.',
            'Verify the exact installation with denied-network native transactions and archive readout; pure codec tests are not live readiness.',
            'Resolve the explicit offline-only activation boundary for this exact new four-call unit; prior approval covered the closed sixteen-call cycle only. Standing budget is not missing routine per-session consent.'],
        'results': {'planned': 4, 'received': 0, 'missing': 4, 'missing_is_zero': False,
            'ordinal_levels': None, 'category_scores': None, 'overall_score': None},
        'provider_calls': 0, 'historical_scores_changed': False, 'ledger_mutated': False,
        'credentials_read': False, 'paid_admission': False}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'No proposal overwrite')
    value = build()
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({'output': str(args.output), 'planned': 4, 'received': 0,
        'screened_original_payloads': value['history_screen']['original_payloads_checked'],
        'paid_admission': False, 'budget': value['budget']}))
