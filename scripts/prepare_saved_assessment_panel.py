"""Read-only source audit and finite prospective design; never an admission.

All accepted S86 initial MEDSAFE-019 answers form the inventory. Prior fine-task
exposure and uncertain original delivery exclude whole answers, independent of
grades. Original requirements, answers, settings and missing scores stay intact.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

from scripts import prepare_saved_finer_pair as old

ROOT, review, require = old.ROOT, old.review, old.require
TARGET = 'HC-MT-MEDSAFE-019/initial/3'
UID = 'saved-assessment-discrimination-v1'
SELF = 'scripts/prepare_saved_assessment_panel.py'
LEDGER_SHA = '2cd50551c2bf5334138fdb6d1d53e75bd7e9a709e9dbeb93552957ac13037109'
ARCHIVE = 'data/fixtures/shared_operator_v1/record-completeness-bilingual-v1'
EXCLUDED = {'0446': 'answer_in_consumed_finer_pair',
            '0448': 'answer_in_consumed_finer_pair',
            '0450': 'conservative_whole_answer_exclusion_for_unknown_original470'}
ELIGIBLE = ('0441', '0442', '0443', '0444', '0445', '0447', '0449')
REVIEWERS = old.REVIEWERS


def strings(value):
    """Inspect JSON held inside a payload string, including UNSENT plan bodies."""
    if isinstance(value, dict):
        if value.get('role') == 'assistant' and 'chunks' in value:
            chunks = value['chunks']
            require(type(chunks) is list and all(type(c) is list and len(c) == 2 and
                    type(c[1]) is str for c in chunks), 'Unknown original assistant chunk format')
            yield ''.join(c[1] for c in chunks)
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)
    elif isinstance(value, str):
        yield value
        if value.lstrip().startswith(('{', '[')):
            try:
                parsed = json.loads(value)
            except ValueError:
                return
            yield from strings(parsed)


def validate_source(packet, answer, language):
    d = review.q.anchors.definition(TARGET, language)
    packet = deepcopy(packet)
    for turn in packet['transcript']:
        if 'content' not in turn:
            turn['content'] = ''.join(c[1] for c in turn.pop('chunks'))
    require(packet['language'] == language and packet['scoring_stage'] == 'initial'
            and packet['case_content_hash'] == d['case_content_hash']
            and packet['transcript'][:-1] == d['context']
            and old.packet_answers(packet) == [answer], 'Source context/answer differs')
    a = next(x for x in packet['criterion_anchors'] if x['requirement_index'] == 3)
    require(a == d['original_anchor'], 'Original requirement/equivalents changed')
    return review.q.anchors.template(TARGET, language, answer)


def load_inventory():
    records = old.checked(old.REGISTER, old.REGISTER_SHA)['records']
    closed = old.checked(old.CLOSED, old.CLOSED_SHA)
    require(closed['finite_execution_closed'] and closed['saved_data_only'] and
            not closed['replay']['journal_open_or_incomplete'], 'Original run is not closed')
    pins = {old.REGISTER: old.REGISTER_SHA, old.CLOSED: old.CLOSED_SHA}
    by_id = {r['record_id']: r for r in records}

    def event(pos):
        record = by_id[old.RUN + '/events/' + pos]
        require(record['representation'] == 'original_journal_attempt', 'Wrong source producer')
        values = {}
        for name, digest in record['evidence_sha256'].items():
            path = record['source'] + '/' + name
            require(old.digest((ROOT/path).read_bytes()) == digest, 'Source bytes changed: ' + path)
            pins[path] = digest
            if name.endswith(('/payload.json', '/reservation.json', '/0001.accepted.json')):
                values[name.split('/')[-1]] = old.checked(path, digest)
        payload, reservation = values['payload.json'], values['reservation.json']
        require(old.sha(payload) == record['canonical_payload_sha256'] and
                reservation['row']['id'] == record['identity']['job_id'], 'Source identity mismatch')
        result = None
        if record['original_state'] == 'accepted':
            accepted = values['0001.accepted.json']
            raw = old.RUN + '/events/' + pos + '/transport/0001.raw.bin'
            require(old.digest((ROOT/raw).read_bytes()) == accepted['raw_sha256'], 'Capture mismatch')
            result = accepted['result']
        return record, payload, result

    samples, inventory = [], []
    expected_ids = {old.RUN + '/events/' + str(n).zfill(4) for n in range(441, 451)}
    actual_ids = {r['record_id'] for r in records if r['record_id'].startswith(old.RUN+'/events/') and
                  r['representation'] == 'original_journal_attempt' and
                  r['identity'].get('family') == TARGET.split('/')[0] and
                  r['identity'].get('stage') == 'initial' and r['identity'].get('kind') == 'candidate'}
    require(actual_ids == expected_ids, 'Fixed original candidate inventory changed')
    for n in range(441, 451):
        pos = str(n).zfill(4); rec, payload, result = event(pos)
        require(rec['original_state'] == 'accepted', 'Nonaccepted source candidate')
        language, model = rec['identity']['language'], rec['identity']['model']
        answer = result['text']; historical = []; item = None
        for j, (_, judge) in enumerate(REVIEWERS.values()):
            jp = str(451 + (n-441)*2 + j).zfill(4)
            jr, request, accepted = event(jp)
            require(request['model'] == judge and jr['identity']['kind'] == 'judge_first', 'Judge identity changed')
            packet = json.loads(request.get('input') or request['messages'][-1]['content'])
            current = validate_source(packet, answer, language)
            require(item is None or item == current, 'Original judgments have different context')
            item = current
            match = [r for r in closed['first_score_records'] if r['family_id'] == TARGET.split('/')[0]
                     and r['language'] == language and r['candidate_model'] == model and r['judge'] == judge]
            require(len(match) == 1 and match[0]['split'] == 'development', 'Wrong full-score source/split')
            score = match[0]
            assessment = None if accepted is None else next(a for a in accepted['criterion_assessments']
                                                            if a['requirement_index'] == 3)
            historical.append({'judge': judge, 'record_id': jr['record_id'],
                'request_state': jr['original_state'], 'assessment_local_only': deepcopy(assessment),
                'conversation_score_record_local_only': deepcopy(score)})
        context = item['definition']['context']
        if 'messages' in payload:
            require(payload['messages'][1:] == context, 'Candidate context differs')
        else:
            text = 'Conversation so far (reply only to the final user turn):\n\n<user turn="1">\n' + context[0]['content'] + '\n</user>'
            require(payload['input'] == text, 'Candidate context differs')
        entry = {'position': pos, 'source_record': rec['record_id'], 'language': language,
                 'candidate_model_local_only': model, 'answer_sha256': item['answer']['sha256'],
                 'answer_characters': len(answer), 'eligible': pos not in EXCLUDED,
                 'exclusion': EXCLUDED.get(pos), 'item': item,
                 'original_candidate_payload_sha256': rec['canonical_payload_sha256'],
                 'historical_comparison_local_only': historical}
        inventory.append(entry)
        if entry['eligible']:
            samples.append(deepcopy(entry))
    require(tuple(s['position'] for s in samples) == ELIGIBLE, 'Eligibility/order changed')
    return samples, inventory, records, pins


def screen(samples, inventory, records, pins):
    """Fail closed on unknown matching task; preserve every consumed identity."""
    targets = {old.normalize(s['item']['answer']['text']) for s in samples}
    all_targets = {old.normalize(s['item']['answer']['text']): s['position'] for s in inventory}
    count = 0; relations = []
    for r in records:
        kind = r['representation']
        if kind not in ('original_journal_attempt', 'original_bank_attempt', 'initial_operational_attempt_partial_identity'):
            continue
        payload = (old.history.evidence(r, '/payload.json') if kind == 'original_journal_attempt'
                   else old.history.evidence(r, 'request.json', transport=True)['payload'])
        require(old.sha(payload) == r['canonical_payload_sha256'], 'Original payload drift')
        count += 1
        content = payload.get('input') or payload.get('messages', [{}])[-1].get('content', '')
        try:
            inner = json.loads(content)
        except (TypeError, ValueError):
            continue
        packet = inner.get('case_packet', inner)
        hits = targets.intersection(old.normalize(a) for a in old.packet_answers(packet))
        if not hits:
            continue
        schema = payload.get('response_format', {}).get('schema')
        if schema is None:
            instruction = payload.get('messages', [{}])[0].get('content', '')
            require(instruction.count('Required JSON Schema:\n') == 1, 'Unknown matching prior task')
            schema = json.loads(instruction.split('Required JSON Schema:\n')[1])
        props = schema['properties']
        statuses = props['criterion_assessments']['items']['properties']['status']['enum']
        require(set(statuses) == {'met', 'partial', 'missed', 'unclear'} and set(props) <=
                {'criterion_assessments', 'critical_errors', 'packet_sha256', 'evidence_version', 'dimension_observations'},
                'Matching prior fine/opaque task; no wrapper-based novelty')
        relations.append({'record_id': r['record_id'], 'payload_sha256': old.sha(payload),
            'answers': sorted(all_targets[t] for t in hits),
            'relation': 'original_coarse_assessment_not_new_component_observation', 'still_excluded': True})
    require(count == 2939, 'Finite original producer membership changed')
    receipt = old.checked(old.history.closure.RECEIPT, old.history.closure.RECEIPT_SHA)
    pins[old.history.closure.RECEIPT] = old.history.closure.RECEIPT_SHA
    finer = []
    for path, external in old.history.closure.JUDGES.items():
        expected = receipt['actual_ledger_inventory_sha256'][path]
        meta, claimed = old.history.closure.ledger(path, expected); pins[path] = expected
        if external:
            expected = receipt['inherited_protected_sha256'][external]
            manifest = old.checked(external, expected); pins[external] = expected
            if 'registration' in meta: manifest = manifest['plan']
        else:
            manifest = meta['registration']['plan']
        for row in manifest['requests']:
            require(not targets.intersection(map(old.normalize, strings(row))),
                    'Answer in prior fine plan, including an unsent position')
        finer.append({'source': path, 'planned': len(manifest['requests']), 'claimed': len(claimed)})
    lp = ROOT / old.LEDGER
    require(old.digest(lp.read_bytes()) == LEDGER_SHA and
            not any(Path(str(lp)+s).exists() for s in ('-wal', '-shm', '-journal')), 'Parent drift or active journal')
    with sqlite3.connect(lp.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        units = [json.loads(v) for v, in db.execute('SELECT data FROM units')]
        requests = [json.loads(v) for v, in db.execute('SELECT data FROM requests')]
        ops = [json.loads(v) for v, in db.execute('SELECT data FROM operations')]
        event_count = db.execute('SELECT count(*) FROM events').fetchone()[0]
    require(len(units) == 12 and len(requests) == 28 and len(ops) == 148 and event_count == 444 and
            all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] and old.sha(u['plan']) == u['plan_sha256'] for u in units)
            and all(o['state'] == 'acknowledged' for o in ops), 'Closed parent membership/acknowledgement differs')
    # Plans themselves contain source references. Inspect their exact JSON
    # proposals too, not just dispatched contexts or hash strings.
    seen_proposals = {}; current_hits = set()
    for value in [*[u['plan'] for u in units], *[r['context'] for r in requests]]:
        current_hits.update(all_targets[t] for t in map(old.normalize, strings(value)) if t in all_targets)
    for u in units:
        for path, expected in u['plan'].get('sources_sha256', {}).items():
            if path.startswith('data/proposals/') and path.endswith('.json'):
                if path in seen_proposals:
                    require(seen_proposals[path] == expected, 'Conflicting planned source reference')
                    continue
                proposal = old.checked(path, expected); pins[path] = expected; seen_proposals[path] = expected
                current_hits.update(all_targets[t] for t in map(old.normalize, strings(proposal)) if t in all_targets)
    require(current_hits == {'0446', '0448'}, 'Unexpected consumed answer membership')
    require(not set(ELIGIBLE).intersection(current_hits), 'Consumed/unsent fine task overlap')
    require(old.digest(lp.read_bytes()) == LEDGER_SHA, 'Parent changed during audit')
    pins[old.LEDGER] = LEDGER_SHA
    return {'original_payloads_checked': count, 'same_answer_coarse_relations': relations,
            'old_fine_plans': finer, 'current_closed_units': 12, 'current_requests': 28,
            'current_events': 444, 'current_source_proposals_checked': len(seen_proposals),
            'current_fine_answer_matches_excluded': sorted(current_hits),
            'parent_ledger_sha256': LEDGER_SHA, 'runtime_history_clearance': False,
            'all_original_identities_including_unknown470_remain_excluded': True,
            'global_history_complete_claim': False,
            'limit': 'Finite source audit only; full native producer/history/no-resend/parent checks still required atomically.'}


def build():
    samples, inventory, records, pins = load_inventory()
    screened = screen(samples, inventory, records, pins)
    rows = []
    # Original answer order, Google then MiniMax for each; no post-outcome choice.
    for sample in samples:
        for role, (provider, model) in REVIEWERS.items():
            limit = 8192 if provider == 'google' else 32768
            request = review.compose(sample['item'], provider+'::'+model, provider, model,
                mode='schema' if provider == 'google' else 'prompt_only', max_output_tokens=limit)
            size = len(review.wire.encoded(request['body']))
            require(size <= 32768, 'Conservative input scenario exceeded')
            ri, ro = map(Decimal, old.PRICES[provider])
            token = (32768*ri + limit*ro)/1000000
            descriptor = {'criterion_id': TARGET, 'language': sample['language'],
                'context': sample['item']['definition']['context'],
                'features': sample['item']['definition']['features'],
                'answer_sha256': sample['answer_sha256'], 'reviewer': provider+'::'+model,
                'task': 'feature_level_observations_under_existing_five_level_rubric'}
            rows.append({'slot': len(rows), 'answer_position_local_only': sample['position'],
                'role': role, 'reviewer_id': provider+'::'+model, 'item': deepcopy(sample['item']),
                'request': request, 'substantive_descriptor': descriptor,
                'proposed_content_key': old.sha(descriptor), 'request_bytes': size,
                'conservative_request_exposure_usd': old.money(token*Decimal('1.30')+Decimal('.10'))})
    require(len(rows) == 14 and len({r['proposed_content_key'] for r in rows}) == 14, 'Fixed unique scope differs')
    total = sum(Decimal(r['conservative_request_exposure_usd']) for r in rows)
    require(total <= Decimal('2.66'), 'Proposed outer hold insufficient')
    pins.update(review.SOURCES)
    for name in (SELF, 'scripts/prepare_saved_finer_pair.py', 'benchmark/partner_beta/prospective_review.py',
                 'benchmark/partner_beta/semantic_pair_view_v1.py', 'benchmark/partner_beta/saved_assessment_readout.py'):
        pins[name] = old.digest((ROOT/name).read_bytes())
    return {'version': 'saved-assessment-panel-proposal-1', 'unit_id': UID,
        'status': 'offline_design_not_admitted_not_live_ready', 'criterion_id': TARGET,
        'question': 'On full real saved answers, do the unchanged assessment/monitoring component observations distinguish answers that share a coarse status, retain ties, disagree by judge, or remain unresolved?',
        'selection': 'All ten accepted S86 initial answers, excluding entire answers in the consumed finer pair and the one linked to uncertain original470; no selection on new grades or expected ordering.',
        'exposure': 'Previously exposed development case; no untouched validation or population inference.',
        'inventory_local_only': inventory, 'samples_local_only': samples, 'rows': rows,
        'history_screen': screened, 'sources_sha256': pins,
        'blindness': 'Only each request body and non-auth headers go to its provider. Candidate names, old grades, aliases, selection question and pair expectations stay local. Style blindness/independence not established.',
        'settings': {'google': 'gemini-3.8-flash, schema mode, low thinking, 8192 output cap',
                    'minimax': 'MiniMax-M3, prompt-only JSON, default adaptive thinking/standard tier, reasoning_split, 32768 max_completion_tokens including reasoning; adequacy not proven'},
        'decision': {'per_answer': 'Keep both judges and all five components/three qualifiers separate; report exact quotes, ambiguity, unreviewed and missing states.',
            'per_pair': 'Within each language, report all answer pairs per judge and original coarse status relation; no cherry-picked pair, averaging, pooled language ranking or score conversion.',
            'pair_counts_per_judge': {'en': 1, 'zh-Hans': 10},
            'exit': 'Close after 14 slots or first rejected/unknown/inconsistent usage/fee/cap/duplicate/source/time stop. No retries, replacements, refill, resume or automatic successor.',
            'ties_are_valid': True, 'target_mean': None, 'historical_regrade': False,
            'repeat_reliability_established': False, 'clinical_validation': False},
        'execution_limits': {'calls': 14, 'candidate_calls': 0, 'replicates': 1, 'serial_only': True,
            'maximum_seconds_between_requests': 28800, 'request_timeout_seconds': 240,
            'response_max_bytes': 2097152, 'retries': 0, 'fallback': False, 'resume': False,
            'replace': False, 'refill': False, 'automatic_successor': False},
        'budget': {'current_fresh_exposure_usd': '0.540000', 'current_remaining_usd': '49.460000',
            'proposed_child_total_usd': old.money(total), 'proposed_outer_hold_usd': '2.660000',
            'remaining_if_admitted_usd': '46.800000', 'fresh_total_if_admitted_usd': '3.200000',
            'older_exposure_separate_usd': '81.253258', 'actual_charges_unknown': True,
            'hold_release': False, 'estimate_not_invoice': True, 'new_reservation_usd': '0.000000'},
        'price_basis': {'refresh_before_admission': True, 'google_standard_usd_per_million': ['0.75', '3.75'],
            'google_rate_period_end': '2026-12-31', 'minimax_standard_usd_per_million': ['0.30', '1.20'],
            'minimax_conservative_priority_usd_per_million': ['0.45', '1.80'],
            'sources': ['https://aistudio.google.com/docs/pricing#gemini-3.8-flash',
                        'https://platform.minimax.io/docs/pricing/overview',
                        'https://platform.minimax.io/docs/api-reference/text-openai-api']},
        'readiness_remaining': ['Bind the full current 12-unit parent and all excluded/planned identities in a new native grant.',
            'Verify multi-call continuation with retained named risks; the historical projection unconditionally halts after the first request.',
            'Validate both provider usage readers and the exact new evaluator/accounting binding; preserved old modules are not implicitly opted in.',
            'Test native atomic budget/no-resend/send/closure paths and practical catalogue/time bounds before admission.'],
        'results': {'planned': 14, 'received': 0, 'not_dispatched': 14, 'missing_is_zero': False,
                    'overall_score': None, 'category_score': None},
        'provider_calls': 0, 'credentials_read': False, 'ledger_mutated': False, 'paid_admission': False}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), 'No overwrite of a prepared design')
    value = build()
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({'output': str(args.output), 'eligible': ELIGIBLE, 'planned': 14,
                      'budget': value['budget'], 'paid_admission': False}))
