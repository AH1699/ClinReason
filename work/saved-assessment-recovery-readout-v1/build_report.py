"""Finite saved-data report. No admission, closure, capture reconstruction or API.

This report is deliberately outside the original archive directory. It does not
authenticate that archive or supply a replacement permit/receipt.
"""
import hashlib
import json
from pathlib import Path
import socket
import sqlite3
import sys
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def deny_network(*args, **kwargs):
    raise AssertionError('This saved-data report cannot use network access')


socket.socket = socket.create_connection = deny_network
from benchmark.partner_beta import saved_assessment_readout as readout

UID = 'saved-assessment-discrimination-v1'
RID = 'eaa4e5ec2ab008b3a2e1b191ffbe73de9dce36ea8322680acac44ef7702a1d4a'
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'
SNAPSHOT = 'data/fixtures/saved_outcome_ack_real_v1/after_acknowledgement.sqlite'
PROPOSAL = 'data/proposals/saved_assessment_panel_v1.json'
ACK = 'data/audit/saved_outcome_ack_real_v1.json'
START = 'data/audit/saved_outcome_ack_real_v1_started.json'
PACKAGE = 'data/fixtures/shared_operator_v1/' + UID
ORIGIN = 'data/provenance/shared_operator_v1/' + UID
OUTPUT = 'reports/saved_assessment_discrimination_v1/RECOVERED_READOUT.json'


def digest(relative):
    with (ROOT / relative).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(relative):
    return json.loads((ROOT / relative).read_text())


ack, start, proposal = read(ACK), read(START), read(PROPOSAL)
expected = ack['verification']['after_ledger_sha256']
assert ack['passed'] and digest(LEDGER) == digest(SNAPSHOT) == expected
assert digest(PROPOSAL) == '9b4e98c1cef9ba461992920a2a750437c00ce3aaa3ec22f4b7242136fc79f5ff'
pins = start['immutable_sha256']
assert len(pins) == 571 and all(digest(path) == want for path, want in pins.items())
before_artifacts = {str(p.relative_to(ROOT)): digest(str(p.relative_to(ROOT)))
                    for directory in (PACKAGE, ORIGIN)
                    for p in (ROOT / directory).iterdir() if p.is_file()}
assert not (ROOT / ORIGIN / 'closed.json').exists()
assert not (ROOT / PACKAGE / 'closure.json').exists()

with sqlite3.connect((ROOT / SNAPSHOT).as_uri() + '?mode=ro&immutable=1', uri=True) as db:
    db.execute('PRAGMA query_only=ON')
    unit = json.loads(db.execute('SELECT data FROM units WHERE id=?', (UID,)).fetchone()[0])
    claims = [json.loads(row[0]) for row in db.execute('SELECT data FROM requests')]
    own = [row for row in claims if row['unit'] == UID]
    operations = [json.loads(row[0]) for row in db.execute('SELECT data FROM operations')]
    event_count = db.execute('SELECT count(*) FROM events').fetchone()[0]
    tail = db.execute('SELECT hash FROM events WHERE seq=462').fetchone()[0]
assert unit['state'] == 'running' and unit['closure'] is None
assert event_count == 462 and tail == 'a58f9df368b73dff496c0471a0e36610237748c3658fd882a4bd715d5de4cd59'
assert not any(row['state'] == 'pending_ack' for row in operations)
assert len(own) == 1 and own[0]['id'] == RID and own[0]['slot'] == 0 and own[0]['state'] == 'accepted'
claim = own[0]
raw = bytes.fromhex(claim['outcome']['raw_hex'])
raw_sha = hashlib.sha256(raw).hexdigest()
assert raw_sha == ack['verification']['raw_response_sha256']
response = json.loads(raw)
usage = response['usage']
assert response['status'] == 'completed' and response['model'] == 'gemini-3.8-flash'
assert (usage['total_input_tokens'], usage['total_output_tokens'], usage['total_thought_tokens'], usage['total_tokens']) == (5335, 1163, 0, 6498)
assert usage['total_input_tokens'] + usage['total_output_tokens'] + usage['total_thought_tokens'] == usage['total_tokens']
assert claim['exposure'] == 20872
token_estimate = (Decimal(5335) * Decimal('.75') + Decimal(1163) * Decimal('3.75')) / Decimal(1000000)
assert token_estimate == Decimal('.0083625')
events = [json.loads(line) for line in (ROOT / PACKAGE / 'exchange-events.jsonl').read_text().splitlines()]
actions = [e['body']['action'] for e in events]
assert actions == ['claimed', 'single_use_send_consumed', 'wire_entered']
assert all(e['body']['request_id'] == RID for e in events)

positions = readout.empty_positions(proposal)
positions['0'] = {'state': 'accepted', 'review': claim['value']['review']}
summary = readout.summarize(proposal, positions)
assert summary['answers'][0]['comparison']['reviews']['review_google']['evaluation'] == claim['value']['component_result']
assert summary['planned_positions'] == 14 and summary['record_states'] == {'accepted': 1, 'not_dispatched': 13}
assert all(p['cross_judge_relation'] == 'unavailable' for p in summary['same_language_pairs'])
rows = []
for planned in proposal['rows']:
    slot = planned['slot']; accepted = slot == 0
    rows.append({'slot': slot, 'answer_position': planned['answer_position_local_only'],
        'language': planned['item']['definition']['language'], 'judge': planned['reviewer_id'],
        'state': 'accepted' if accepted else 'not_dispatched',
        'request_id': RID if accepted else None,
        'saved_observation': claim['value']['component_result'] if accepted else None,
        'overall_score': None, 'category_scores': None})

report = {
    'version': 'saved-assessment-recovery-readout-1', 'unit_id': UID,
    'evidence_kind': 'recovered_saved_data_readout_not_original_capture_or_closed_archive',
    'source': {'ledger': LEDGER, 'snapshot': SNAPSHOT, 'ledger_sha256': expected,
        'event_count': event_count, 'event_tail_sha256': tail, 'proposal': PROPOSAL,
        'proposal_sha256': digest(PROPOSAL), 'acknowledgement': ACK,
        'acknowledgement_sha256': digest(ACK), 'raw_response_sha256': raw_sha,
        'original_exchange_actions': actions, 'original_artifact_sha256': before_artifacts},
    'unit_state': unit['state'], 'unit_closure': None, 'pending_acknowledgements': 0,
    'original_capture_present': False, 'original_return_token_recovered': False,
    'authenticated_archive': False, 'recovery_archive_created': False,
    'closure_assessment': {
        'existing_supported_route': False,
        'permit_boundary': 'Both close_known and close_uncertain require the original current exact unit permit. Reconciliation creates none; re-admission rejects the consumed unit identity.',
        'provenance_boundary': 'Original archive replay requires the original terminal capture sequence and producer closed seal; neither exists. Reconstructed response bytes cannot be labeled an original capture.',
        'scope_boundary': 'No bypass, replacement permit, modified journal, resume, remaining calls, successor or hold release is authorized by this assessment.',
        'initiating_exception': 'Unknown; original initiating exception was not retained.',
        'next_action': 'Keep the unit interrupted and all holds protected. Any future recovery-close implementation needs an explicit recovery-evidence type and independent offline validation; this report supplies no closure or execution authority.'},
    'counts': {'planned': 14, 'accepted': 1, 'rejected': 0, 'unknown': 0,
        'not_dispatched': 13, 'missing_observations': 13},
    'settings': proposal['settings'], 'coverage_by_language_and_judge': summary['coverage_by_language_and_judge'],
    'positions': rows, 'same_language_comparisons': {'planned_pairs_per_judge': proposal['decision']['pair_counts_per_judge'],
        'available_pairs_per_judge': {'review_google': 0, 'review_minimax': 0},
        'cross_judge_paired_answers_available': 0},
    'budget': {'allowance_usd': '50.000000', 'retained_usd': '3.200000', 'available_usd': '46.800000',
        'panel_hold_usd': '2.660000', 'prior_retained_usd': '0.540000', 'protected_original_hold_usd': '0.360000',
        'usage': usage, 'known_token_estimate_usd': str(token_estimate),
        'known_conservative_estimate_usd': '0.020872', 'estimate_already_inside_hold': True,
        'actual_charges': 'unknown', 'older_separate_exposure_usd': '81.253258',
        'older_unknown_a1_and_original_5_usd_hold_protected': True,
        'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000', 'released_usd': '0.000000'},
    'overall_score': None, 'category_scores': None, 'model_ranking': None,
    'adopted': False, 'historical_scores_changed': False, 'missing_is_zero': False,
    'clinical_validation': False, 'repeatability_established': False,
    'verification': {'stored_observation_reproduced_exactly': True, 'all_14_positions_explicit': True,
        'immutable_paths_checked': len(pins), 'original_artifacts_unchanged': True,
        'ledger_unchanged': True, 'network_denied': True,
        'source_modules': {p: digest(p) for p in (
            'benchmark/partner_beta/saved_assessment_readout.py',
            'benchmark/partner_beta/semantic_pair_view_v1.py',
            'benchmark/partner_beta/anchored_components_v2.py',
            'benchmark/partner_beta/shared_operator_v1.py',
            'benchmark/partner_beta/shared_archive_v1.py',
            'benchmark/partner_beta/owned_coordinator_v1.py',
            'benchmark/partner_beta/project_store_v5.py')}}}
assert digest(LEDGER) == digest(SNAPSHOT) == expected
assert all(digest(path) == want for path, want in pins.items())
assert all(digest(path) == want for path, want in before_artifacts.items())
payload = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
with (ROOT / OUTPUT).open('x') as stream:
    stream.write(payload)
print(json.dumps({'report': OUTPUT, 'sha256': digest(OUTPUT), 'counts': report['counts'],
                  'retained_usd': '3.200000', 'available_usd': '46.800000', 'new_calls': 0}))
