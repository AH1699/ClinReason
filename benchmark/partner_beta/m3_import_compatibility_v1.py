"""Additive, offline M3 provenance/import contract and conservative exclusions.

No enrollment, sender, scorer, credential reader or financial admission. The
public builder accepts no caller source hashes or authority flags. Legacy
snapshots remain unchanged. An uninspected history never proves novelty.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from . import runner as r, gemini_primary_refs_v2 as refs
from . import coverage_policy_v1 as coverage
from .budget import encoded, sha, require

ROOT = Path(__file__).resolve().parents[2]
VERSION = 'm3-accepted-import-compatibility-v1-offline'
EXCLUSION_VERSION = 'legacy-semantic-exclusions-v1-incomplete'
PARENT = 'data/audit/provider_installation_v6_verified.json'
PARENT_SHA = '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
WALK = 'data/audit/offline_scoring_walkthrough_verified.json'
WALK_SHA = '05b331f39dadb027603130366f1ba404fae3acea67eed893d3bbb704b9e4e67d'
HISTORY = 'data/audit/s97a_history_addendum.json'
S97 = 'data/audit/s97_coverage_verification.json'
S97_LEDGER = 'data/audit/s97_compatibility_ledger.json'
S94 = 'data/audit/s94_window9_closed_readout.json'
V5 = 'data/fixtures/canonical_runtime_v5/final-project-snapshot.json'
MODEL = 'MiniMax-M3'
FAMILY = 'HC-MT-MEDSAFE-013'
LANGUAGE = 'en'
SOURCE = 'work/s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce'
EVENTS = tuple(SOURCE + '/events/' + n for n in ('0038', '0054'))
EVENT_FILES = ('reservation.json', 'result.json', 'payload.json',
    'transport/0001.accepted.json', 'transport/0001.raw.bin',
    'transport/0001.capture.json', 'transport/0001.accounting.json',
    'transport/0001.attempt.json', 'transport/0001.payload.json', 'transport/run.json')
UNCERTAIN = 'judge_first__HC-MT-MEDSAFE-019__en__gemini-3.8-flash__initial__MiniMax-M3'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(raw):
    return r.adapter.strict_json(raw, 64 * 1024 * 1024)


def read_bytes(name):
    path = ROOT / name
    require(not Path(name).is_absolute() and '..' not in Path(name).parts, 'Relative source path required')
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'Linked source refused')
    require(path.is_file() and path.stat().st_nlink == 1, 'Nonregular source refused')
    return path.read_bytes()


def bound_json(name, expected):
    raw = read_bytes(name)
    require(digest(raw) == expected, 'Anchored source changed: ' + name)
    return parse(raw)


def anchors():
    parent = bound_json(PARENT, PARENT_SHA)
    walk = bound_json(WALK, WALK_SHA)
    pins = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA,
            **walk['source_sha256'], WALK: WALK_SHA}
    for lang, expected in walk['document_sha256'].items():
        pins['docs/OFFLINE_SCORING_WALKTHROUGH_' + lang.upper() + '.md'] = expected
    historical = bound_json(HISTORY, pins[HISTORY])
    # Follow older independently sealed maps, not hashes supplied by a caller.
    pins.update(historical['preserved_S97_v1_sha256'])
    s97 = bound_json(S97, pins[S97])
    old_ledger = bound_json(S97_LEDGER, pins[S97_LEDGER])
    pins.update(old_ledger['source_sha256'])
    old_scores = bound_json(S94, pins[S94])
    v5 = bound_json(V5, pins[V5])
    trees = {**historical['verified_named_journal_trees'], **s97['verified_fixed_study_chain_journal_trees']}
    require(len(trees) == 19, 'Exact historical reconciliation scope changed')
    return {'pins': pins, 'trees': trees, 'historical': historical, 'v5': v5,
            'old_scores': old_scores, 'parent': parent, 'walk': walk}


def verify_tree(directory, expected):
    """Same file-map hash used by the original audits; never execute a journal."""
    root = ROOT / directory
    require(directory.startswith('work/s') and not root.is_symlink() and root.is_dir(), 'Unapproved journal root')
    files = {}
    for path in sorted(root.rglob('*')):
        require(not path.is_symlink() and (path.is_dir() or path.is_file()), 'Linked/nonregular journal entry')
        if path.is_file():
            name = path.relative_to(root).as_posix()
            files[name] = digest(read_bytes(directory + '/' + name))
    require(sha(files) == expected, 'Anchored journal changed: ' + directory)
    return files


def identities(job):
    logical = sha({'measurement_contract': 'frozen-partner-panel-v2', 'job_id': job})
    return (job, logical, sha({'logical': logical, 'attempt': 0}))


def aliases(row, payload_model):
    result = {row['id']}
    cid, kind, stage = row.get('cell_id'), row['kind'], row.get('stage')
    if cid and stage in ('initial', 'update') and kind in ('candidate', 'judge_first', 'judge_repeat'):
        bits = cid.split('__')
        require(len(bits) == 3, 'Ambiguous conversation identity')
        base = '__'.join((kind, cid, stage))
        require(row['id'] in (base, base + '__' + payload_model), 'Unrecognized historical job alias')
        if kind == 'candidate':
            require(bits[2] == payload_model, 'Candidate alias/model mismatch')
        result.update((base, base + '__' + payload_model))
    return sorted(result)


def event_record(event, tree_files):
    relative = event.split('/events/', 1)[1]
    prefix = 'events/' + relative + '/'
    # Every byte comes from a checked whole-tree map, including incomplete events.
    def get(leaf):
        key = prefix + leaf
        require(key in tree_files, 'Unanchored event file')
        raw = read_bytes(event + '/' + leaf)
        require(digest(raw) == tree_files[key], 'Event changed after tree check')
        return raw
    reservation_raw = get('reservation.json'); reservation = parse(reservation_raw)
    raw = get('payload.json'); payload = parse(raw)
    raw_hash, canonical = digest(raw), sha(payload)
    require(reservation['payload_sha256'] in (raw_hash, canonical), 'Reservation payload identity mismatch')
    require(reservation.get('simulation_only') is False, 'Only actual historical events belong in this inventory')
    row = reservation['row']; model = payload['model']
    outcome_raw = get('result.json') if prefix + 'result.json' in tree_files else None
    outcome = parse(outcome_raw)['outcome'] if outcome_raw else {'status': 'unknown', 'reason': 'unsettled_original_event'}
    # Exclusion is conservative regardless of acceptance, failure or unknown state.
    wire = 'chat_completions' if 'messages' in payload else 'interactions' if 'input' in payload else 'unclassified'
    parts = row.get('cell_id', '').split('__')
    settings = {k: deepcopy(v) for k, v in payload.items()
                if k not in ('messages', 'input', 'system_instruction', 'response_format')}
    return {'event': event, 'row': deepcopy(row), 'aliases': aliases(row, model), 'outcome': outcome,
        'model': model, 'wire': wire,
        'provider': 'minimax' if model.startswith('MiniMax-') else 'gemini' if model.startswith('gemini-') else 'unclassified',
        'family_id': parts[0] if len(parts) == 3 else None,
        'language': parts[1] if len(parts) == 3 else None,
        'candidate_model': parts[2] if len(parts) == 3 else None,
        'settings': settings, 'settings_sha256': sha(settings),
        'reservation_sha256': digest(reservation_raw), 'outcome_sha256': digest(outcome_raw) if outcome_raw else None,
        'payload_file_sha256': raw_hash, 'payload_canonical_sha256': canonical,
        'reserved_payload_sha256': reservation['payload_sha256'],
        'reservation_hash_basis': 'file_bytes' if reservation['payload_sha256'] == raw_hash else 'canonical_json',
        'payload_file_bytes': len(raw), 'payload_canonical_utf8_bytes': len(encoded(payload).encode()),
        'resend_permitted': False}


def exclusions(anchor):
    old = anchor['v5']['metadata']['history_exclusions']
    blocked, payloads = set(old['blocked']), set(old['payloads'])
    records, checked_trees = [], {}
    for directory, expected in sorted(anchor['trees'].items()):
        files = verify_tree(directory, expected)
        checked_trees[directory] = {'sha256': expected, 'files': len(files)}
        events = sorted({key.split('/')[1] for key in files if key.startswith('events/') and key.endswith('/reservation.json')})
        for number in events:
            record = event_record(directory + '/events/' + number, files)
            records.append(record)
            for job in record['aliases']:
                blocked.update(identities(job))
            payloads.update((record['payload_file_sha256'], record['payload_canonical_sha256']))
    require(len(records) == 2619, 'Exact anchored event count changed')
    require(any(x['row']['id'] == UNCERTAIN and x['outcome']['status'] != 'accepted' for x in records),
            'Original uncertain470 must remain blocked')
    blocked.update(identities(UNCERTAIN))
    # Preserve all project-level blocks/holds from v5, but do not pretend its
    # opaque hashes provide semantic reconciliation of every later/earlier run.
    return {'version': EXCLUSION_VERSION, 'origin': 'independently_anchored_saved_history',
        'old_v5_snapshot_sha256': anchor['pins'][V5], 'old_v5_unchanged': True,
        'inherited_blocked_count': len(old['blocked']), 'inherited_payload_count': len(old['payloads']),
        'blocked': sorted(blocked), 'payloads': sorted(payloads), 'records': records,
        'checked_journal_trees': checked_trees, 'project_history_complete': False,
        'unreconciled_scope': ['Other early diagnostic journals outside these 19 named trees',
            'Later completed/current-protocol banks: existing v5 opaque exclusions retained, semantic coverage not certified'],
        'new_measurement_eligibility': 'fail_closed_incomplete_project_inventory',
        'dispatch_authorized': False, 'original470_preserved': True}


def assess(index, job, payload):
    """Diagnostic only. Even absence from inspected sources never grants a send."""
    hits = set(identities(job)) & set(index['blocked'])
    raw_hash = digest(payload) if isinstance(payload, bytes) else None
    value = parse(payload) if isinstance(payload, bytes) else payload
    hit_payload = bool({raw_hash, sha(value)} & set(index['payloads']))
    return {'known_identity_match': bool(hits), 'known_payload_match': hit_payload,
        'status': 'known_consumed_or_excluded' if hits or hit_payload else 'novelty_not_certified',
        'eligible_for_dispatch': False, 'reason_if_unseen': 'No complete authenticated project inventory or production registration'}


def verify_candidate(files, trace, context, row):
    """Pure validation seam; public build supplies independently anchored inputs."""
    require(set(files) == set(EVENT_FILES), 'Exact ten accepted-event files required')
    reservation, result = parse(files['reservation.json']), parse(files['result.json'])
    require(digest(files['reservation.json']) == trace['reservation_sha256'] and
            digest(files['result.json']) == trace['settlement_sha256'], 'Independent outcome trace mismatch')
    historical_row = {k: deepcopy(v) for k, v in row.items() if k != 'model'}
    require(row['model'] == MODEL and row['kind'] == 'candidate' and row['cell_id'] == '__'.join((FAMILY, LANGUAGE, MODEL))
            and trace['job_id'] == row['id'] and trace['stage'] == row['stage'] and trace['cell_id'] == row['cell_id']
            and trace['kind'] == 'candidate', 'Wrong model/case/language/stage')
    require(reservation['row'] == historical_row and reservation['simulation_only'] is False,
            'Historical row/dependency mismatch')
    require(result['outcome'] == trace['outcome'] == {'status': 'accepted', 'category': 'accepted'},
            'Only independently accepted candidates can import')
    require(set(result['capture_hashes']) == {k[10:] for k in files if k.startswith('transport/')}, 'Capture inventory differs')
    for leaf, expected in result['capture_hashes'].items():
        require(digest(files['transport/' + leaf]) == expected, 'Capture bytes changed')
    payload = parse(files['payload.json'])
    require(files['payload.json'] == files['transport/0001.payload.json'] and
            digest(files['payload.json']) == reservation['payload_sha256'] == trace['payload_file_sha256'],
            'Original request file bytes differ')
    require(context['provider'] == 'minimax' and context['model'] == MODEL and context['packet'] is None and
            payload == context['payload'] and sha(context) == reservation['context_sha256'] == trace['context_sha256'],
            'Reconstructed source/context differs')
    require({k: v for k, v in payload.items() if k != 'messages'} == {
        'model': MODEL, 'max_completion_tokens': 32768, 'reasoning_split': True,
        'service_tier': 'standard', 'thinking': {'type': 'adaptive'}}, 'Original M3 settings required')
    require(trace['historical_request_binding'] == 'verified' and trace['candidate_text_raw_verified'] is True,
            'Incomplete provenance')
    capture = parse(files['transport/0001.capture.json'])
    attempt = parse(files['transport/0001.attempt.json']); run = parse(files['transport/run.json'])
    require(capture['body_eof'] is True and capture['status'] == 200 and capture['mode'] == 'live'
            and capture['fixture_only'] is False and capture['delivery'] == 'response_received', 'Complete actual HTTP200 required')
    require(attempt['fixture_only'] is False and attempt['provider'] == 'minimax' and attempt['model'] == MODEL
            and attempt['sequence'] == 1 and attempt['payload_sha256'] == digest(files['payload.json']), 'Wrong transport identity')
    require(run['mode'] == 'live' and run['costs_are_simulated'] is False and run['max_attempts'] == 1
            and run['resume_allowed'] is False and run['automatic_retries'] == attempt['automatic_retries'] == 0
            and run['protocol_sha256'] == attempt['protocol_sha256'], 'Wrong historical transport protocol')
    raw = files['transport/0001.raw.bin']; accepted_raw = files['transport/0001.accepted.json']; accepted = parse(accepted_raw)
    require(capture['bytes_saved'] == len(raw) and capture['body_sha256'] == digest(raw) == accepted['raw_sha256']
            == trace['raw_reply_sha256'], 'Response bytes changed')
    answer = r.wire.workflow.decode_candidate(parse(raw), 'minimax', MODEL)
    require(answer == accepted['result'] and sha(answer) == trace['accepted_result_sha256']
            and digest(accepted_raw) == trace['accepted_file_sha256'], 'Visible answer differs from original evidence')
    return {'row': deepcopy(row), 'origin': 'imported_accepted_candidate', 'executed_in_this_contract': False,
        'state': 'accepted_history_only', 'resend_permitted': False, 'answer': answer,
        'context': deepcopy(context), 'source_event': trace['event'], 'source_trace': deepcopy(trace),
        'payload_file_sha256': digest(files['payload.json']), 'payload_canonical_sha256': sha(payload),
        'accepted_file_sha256': digest(accepted_raw), 'answer_canonical_sha256': sha(answer),
        'visible_text_utf8_sha256': digest(answer['text'].encode()),
        'source_file_sha256': {trace['event'] + '/' + k: digest(v) for k, v in files.items()}}


def build():
    anchor = anchors(); index = exclusions(anchor)
    bundle = r.panel(); cells, rows = r.schedule(bundle, MODEL)
    rows = [row for row in rows if row['kind'] == 'candidate' or row['model'] == refs.MODEL]
    require(len(cells) == 68 and len(rows) == 272, 'Original full plan changed')
    traces = {t['event']: t for t in anchor['historical']['histories']['S83']['request_traces']}
    answers, imported, measurements = {}, [], []
    for slot, event in zip((0, 2), EVENTS):
        row = rows[slot]; require(row['kind'] == 'candidate', 'Relative stage order changed')
        files = {leaf: read_bytes(event + '/' + leaf) for leaf in EVENT_FILES}
        context = r.wire.context(ROOT, bundle, cells, row, answers)
        material = verify_candidate(files, traces[event], context, row)
        material['slot'] = slot
        material['dependency_source_events'] = [] if slot == 0 else [EVENTS[0]]
        imported.append(material); answers[row['stage']] = material['answer']['text']
        judge = rows[slot + 1]
        packet = r.wire.candidate_packet(bundle, cells[row['cell_id']], row['stage'], answers)
        payload = refs.payload(ROOT, packet)
        require(len(encoded(payload).encode()) <= 65536, 'Saved-answer judge payload exceeds adopted size')
        measurements.append({'row': deepcopy(judge), 'slot': slot + 1, 'protocol': refs.VERSION,
            'candidate_source_events': [m['source_event'] for m in imported],
            'packet_sha256': sha(packet), 'payload_sha256': sha(payload),
            'payload_utf8_bytes': len(encoded(payload).encode()),
            'payload_derived_from_complete_saved_answers': True,
            'novelty': assess(index, judge['id'], payload), 'judgment': None, 'score': None,
            'dispatch_authorized': False, 'new_request_id_issued': False})
    planned = [{'family_id': c['family_id'], 'language': c['language'],
                'category': bundle['catalog'][c['family_id']]['category']} for c in cells.values()]
    config = coverage.config_for(planned)
    old_cells = [x for x in anchor['old_scores']['first_score_records']
                 if x['family_id'] == FAMILY and x['language'] == LANGUAGE and x['candidate_model'] == MODEL]
    require(len(old_cells) == 2, 'Historical first-score provenance changed')
    return {'version': VERSION, 'scope': 'one_exact_S69_M3_conversation_two_saved_candidates',
        'contract_state': 'prospective_offline_compatibility_only',
        'selection': 'Exact S69 events selected before judging; do not merge/replace with S86 repeated answers',
        'source_authority': {'parent_receipt': PARENT_SHA, 'history_receipt': anchor['pins'][HISTORY],
            's97_receipt': anchor['pins'][S97], 's94_readout': anchor['pins'][S94], 'walkthrough_receipt': WALK_SHA},
        'original_plan': {'conversations': 68, 'stage_rows': 272, 'rows': rows, 'cells': cells,
            'coverage_policy_sha256': coverage.POLICY_SHA256, 'coverage_config': config,
            'source_sha256': bundle['source_sha256'], 'missing_is_zero': False, 'interval_midpoint': False},
        'imports': imported, 'candidate_execution_requests': [], 'judge_measurements': measurements,
        'exclusions': index, 'old_score_cells_preserved': old_cells,
        'old_scores_are_current_protocol_judgments': False, 'old_policy_modified': False,
        'complete_current_protocol_conversations': 0, 'current_overall_score': None,
        'current_category_scores': {name: None for name in ('triage', 'medication_safety', 'clinical_reasoning')},
        'first_defensible_new_measurement': None,
        'remaining_decision': 'No new measurement certified. Complete the semantic history inventory, then explicitly decide '
            'whether a new catalog-ID judgment of these fixed accepted answers is a distinct measurement; '
            'the existing logical slot is consumed and the frozen no-import runtime remains unchanged.',
        'new_calls': 0, 'new_reservations': 0, 'historical_scores_changed': False,
        'production_registration': None, 'dispatch_authorized': False}


def summary(value):
    idx = value['exclusions']
    return {'version': VERSION, 'imports': len(value['imports']), 'source_events': [x['source_event'] for x in value['imports']],
        'original_conversations': 68, 'original_stage_rows': 272,
        'checked_journals': len(idx['checked_journal_trees']), 'checked_events': len(idx['records']),
        'states': dict(Counter(x['outcome']['status'] for x in idx['records'])),
        'blocked_identities': len(idx['blocked']), 'payload_hashes': len(idx['payloads']),
        'project_history_complete': False, 'current_protocol_complete_conversations': 0,
        'first_defensible_new_measurement': None, 'remaining_decision': value['remaining_decision'],
        'new_calls': 0, 'new_reservations': 0, 'historical_scores_changed': False}
