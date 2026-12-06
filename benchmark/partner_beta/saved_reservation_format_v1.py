"""Pure S54/S57 metadata adapter for the maintained saved-history architecture.

No runner, filesystem, model, score, account, catalogue or transport interface.
Returned exclusions are declared evidence, not runtime authority or send permits.
"""
import re

VERSION = 'saved-s54-s57-reservation-metadata-v1'
HEX = re.compile(r'^[0-9a-f]{64}$')
TOKEN = re.compile(r'^[A-Za-z0-9_.:/+-]{1,180}$')
ROOTS = {
    's54': 'work/s54-runs/255d7614-dfe4-4e2e-bf74-520f61d2d58f',
    's57': 'work/s57-runs/cabdb831-7531-42f6-a476-623924e06362',
}
COUNTS = {'s54': 265, 's57': 325}
MAX_SEQUENCE = {'s54': 452, 's57': 324}
ROW_KEYS = {'block', 'candidate_model', 'family_id', 'kind', 'language', 'model',
            'profile', 'provider', 'repeat', 'sequence', 'stage'}
BASE = {'project_history_complete': False, 'runtime_adopted': False,
        'real_send_eligible': False, 'score_reused_or_recomputed': False,
        'account_id': None, 'account_identity_unresolved': True,
        'cross_account_block': True, 'wire_delivery_proven': False,
        'global_request_id': None, 'new_aliases': []}


def require(condition, message):
    if not condition: raise ValueError(message)


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def parse(path, value, file_sha256):
    source = next((s for s, root in ROOTS.items() if path.startswith(root + '/events/')), None)
    require(source is not None, 'Only the two fixed historical sources')
    tail = path.removeprefix(ROOTS[source] + '/events/')
    require(re.fullmatch(r'\d{4}/reservation\.json', tail) is not None, 'Exact event reservation path required')
    event = int(tail[:4])
    require(1 <= event <= COUNTS[source], 'Outside fixed event domain')
    require(isinstance(file_sha256, str) and HEX.fullmatch(file_sha256), 'Metadata file fingerprint required')
    require(isinstance(value, dict) and set(value) == {'row', 'skips', 'context_sha256', 'payload_sha256', 'delivery', 'retry'}, 'Unsupported reservation schema')
    require(value['delivery'] == 'reserved_before_transport' and value['retry'] is False,
            'Original delivery/retry declaration differs')
    require(isinstance(value['skips'], list) and len(value['skips']) <= MAX_SEQUENCE[source], 'Bounded source-local skips required')
    skips = []
    for item in value['skips']:
        require(isinstance(item, dict) and set(item) == {'sequence', 'status', 'reason'}, 'Unsupported skip schema')
        require(type(item['sequence']) is int and 1 <= item['sequence'] <= MAX_SEQUENCE[source], 'Invalid source-local skipped sequence')
        require(item['status'] == 'skipped' and token(item['reason']), 'Unsupported skip status/reason')
        skips.append({**item, 'scope': 'saved_source_sequence_only',
                      'global_unsent_proven': False, 'real_send_eligible': False})
    require(len({x['sequence'] for x in skips}) == len(skips), 'Duplicate source-local skip')
    row = value['row']
    out = {**BASE, 'version': VERSION, 'source': ROOTS[source], 'source_version': source,
           'metadata_record_path': path, 'metadata_file_sha256': file_sha256,
           'event_sequence': event, 'original_delivery': value['delivery'], 'original_retry': False,
           'reported_skips': skips, 'fingerprints': [], 'identity': None,
           'original_response_status': 'not_inspected_preserved_in_original_journal',
           'evidence_level': 'hash_bound_original_metadata_declared_request_not_wire_attestation',
           'unresolved': ['account_identity', 'wire_delivery_and_outcome_not_reconstructed',
                          'payload_bytes_not_read_or_verified', 'not_a_unique_paid_call_count']}
    if row is None:
        require(value['context_sha256'] is None and value['payload_sha256'] is None, 'Null-row marker with request hash')
        out.update(representation='original_null_row_traversal_marker',
                   source_local_semantics='writer_returns_before_transport_for_this_event',
                   qualifies_as_request=False, global_unsent_proven=False)
        return out
    require(isinstance(row, dict) and set(row) == ROW_KEYS, 'Unsupported row identity schema')
    require(type(row['sequence']) is int and 1 <= row['sequence'] <= MAX_SEQUENCE[source], 'Invalid original schedule sequence')
    require(type(row['repeat']) is bool and row['block'] in ('development', 'control'), 'Invalid repeat/block metadata')
    require(row['kind'] in ('candidate', 'judge') and row['stage'] in ('initial', 'update'), 'Invalid role/stage metadata')
    require(row['language'] in ('en', 'zh-Hans') and re.fullmatch(r'HC-MT-[A-Z]+-\d{3}', str(row['family_id'])), 'Invalid family/language metadata')
    require(token(row['provider']) and token(row['model']), 'Invalid recorded provider/model identity')
    require(all(row[k] is None or token(row[k]) for k in ('candidate_model', 'profile')), 'Invalid optional identity metadata')
    require(all(isinstance(value[k], str) and HEX.fullmatch(value[k]) for k in ('context_sha256', 'payload_sha256')), 'Non-null request requires declared hashes')
    require(row['sequence'] not in {s['sequence'] for s in skips}, 'Request also listed skipped in same event')
    out.update(representation='original_declared_request_reservation', qualifies_as_request=True,
               identity=dict(row), source_local_semantics='reservation_written_before_any_transport',
               global_unsent_proven=False,
               fingerprints=[
                   {'kind': 'declared_request_serialization_utf8_sorted_indent2_trailing_newline_sha256',
                    'sha256': value['payload_sha256'], 'payload_bytes_verified': False,
                    'raw_saved_payload_sha256': None, 'canonical_request_payload_sha256': None,
                    'producer_semantics': 'SHA256(guard._json_bytes(request.payload))',
                    'cross_account_block': True},
                   {'kind': 'declared_context_sha256_serialization_not_independently_expanded',
                    'sha256': value['context_sha256'], 'payload_bytes_verified': False,
                    'producer_semantics': 'panel.sha256_json(core.contexts[row.sequence])',
                    'cross_account_block': True}])
    return out


def supplement(records, parent_hash):
    require(len(records) == sum(COUNTS.values()), 'Exactly 590 fixed metadata entries required')
    require(len({r['metadata_record_path'] for r in records}) == len(records), 'Duplicate source metadata path')
    requests = [r for r in records if r['qualifies_as_request']]
    markers = [r for r in records if not r['qualifies_as_request']]
    return {**BASE, 'version': VERSION,
            'status': 'specific_s54_s57_format_gap_mapped_not_global_history_adoption',
            'parent_coverage_sha256': parent_hash, 'records': records,
            'source_counts': {s: sum(r['source_version'] == s for r in records) for s in ROOTS},
            'declared_request_records': len(requests), 'null_row_markers': len(markers),
            'reported_skip_references': sum(len(r['reported_skips']) for r in records),
            'exact_source_qualified_context_blocks': [
                {'metadata_record_path': r['metadata_record_path'], 'source': r['source'],
                 'identity': r['identity'], 'cross_account_block': True,
                 'global_request_id': None, 'new_aliases': []} for r in requests],
            'declared_typed_payload_blocks': [
                {'metadata_record_path': r['metadata_record_path'], **r['fingerprints'][0]} for r in requests],
            'counts_are_not_unique_paid_requests': True, 'new_calls': 0,
            'new_cost_usd': '0.000000', 'old_exclusions_replaced': False,
            'old_scores_or_outcomes_changed': False, 'holds_released': False}
