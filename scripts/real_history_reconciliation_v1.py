"""Bounded additive history inspection. Never an eligibility/runtime authority."""
from collections import Counter
from contextlib import ExitStack
import ast
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / 'data/audit/real_history_reconciliation_v1'
PLAN = Path(str(PREFIX) + '_plan.json')
PROFILE = ROOT / 'data/audit/shared_operator_v1_profile_closeout.json'
PROFILE_SHA = '6b539ac6daabd865792c3df5e9f2054350908ffb6a54df20bf1123023effd174'
CORRECTION = ROOT / 'data/audit/real_history_protocol_lookup_v1'
CORRECTION_PLAN = Path(str(CORRECTION) + '_plan.json')
FAILED_HISTORY = ROOT / 'data/audit/real_history_reconciliation_v1_failed_sources/manifest.json'
FAILED_HISTORY_SHA = 'd261f0adb56c10ae1abb2ffdf3da451bed9e66fb1bd5662abb83cd76df67fbcc'
QUARANTINE = 'work/partner-beta-v1/reference-002-forward-live-v1'
RECOVERY_BANK = 'work/partner-beta-v1/reference-002-recovery-live-v1'
# Independent existing closeouts, not a replacement for the old scoped register.
CLOSED_BANK_AUTHORITIES = {
    QUARANTINE: ('data/audit/partner_beta_five_live_closeout_v1.json',
        '22c405ce4a2bda054e6b6a29db7567ba6f55d1a552f4e423505273bcd262c461', 'run_tree'),
    RECOVERY_BANK: ('data/audit/partner_beta_recovery_live_closeout_v1.json',
        'c394a313d0e77aac22b09899e21985feeae2f517e5247407bea2bdc6e4fd74fe', 'new_run_tree'),
}
LOOKUP_HISTORY = ROOT / 'data/audit/real_history_protocol_lookup_v1_prior_sources/manifest.json'
LOOKUP_HISTORY_SHA = '385dee41192121142dfa46c0940b85642c731c2a7ee958f784076d14656a0388'

# Explicit original writer conventions, never selected by a matching hash.
# S62/S69/S86 delegate to standalone_rehearsal_s61.reservation (serialized
# guard._json_bytes). S71/74/80/82 retain broad_run_s69's convention. S91-94
# delegate to broad_recovery_s90.reservation (sha(payload object)).
FILE_RULES = {
    's62-standalone-live-v1': ('scripts/standalone_live_s62.py',),
    's69-broad-exploratory-v1': ('scripts/broad_run_s69.py', 'scripts/standalone_live_s62.py'),
    's71-broad-recovery-v1': ('scripts/broad_continue_s71.py', 'scripts/broad_recovery_s71.py', 'scripts/broad_run_s69.py'),
    's74-price-refreshed-s73-continuation-v1': ('scripts/broad_continue_s74.py', 'scripts/broad_recovery_s74.py',
        'scripts/broad_recovery_s73.py', 'scripts/broad_continue_s71.py', 'scripts/broad_run_s69.py'),
    's80-broad-credit-stop-continuation-v1': ('scripts/broad_continue_s80.py', 'scripts/broad_recovery_s80.py',
        'scripts/broad_continue_s74.py', 'scripts/broad_run_s69.py'),
    's82-broad-funded-continuation-v1': ('scripts/broad_continue_s82.py', 'scripts/broad_recovery_s82.py',
        'scripts/broad_continue_s80.py', 'scripts/broad_run_s69.py'),
    's86-durable-two-judge-v1': ('scripts/broad_run_s86.py', 'scripts/broad_run_s69.py', 'scripts/standalone_live_s62.py'),
}
CANONICAL_RULES = {
    's91-fixed120-single-use-v1': 'scripts/broad_window_s91.py',
    's92-finite-six-window-v1': 'scripts/broad_envelope_s92.py',
    's93-exact22-single-tail-v1': 'scripts/broad_tail_s93.py',
    's94-finite-nine-window-v1': 'scripts/broad_envelope_s94.py',
}

# Closed, explicit mapping for the already selected journals. A matching hash
# never selects a path or renewal. S94's manifest version stays the base version.
PROTOCOL_FREEZES = {}
for _journal, _freeze, _version, _window in (
    ('s62-runs/8c46c9b8-69fb-4008-9fd5-682e557b8483', 'standalone_live_s62', 's62-standalone-live-v1', None),
    ('s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce', 'broad_run_s69', 's69-broad-exploratory-v1', None),
    ('s71-runs/24722937-6820-49ef-824e-c9a67c6d526b', 'broad_recovery_s71', 's71-broad-recovery-v1', None),
    ('s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8', 'broad_recovery_s74', 's74-price-refreshed-s73-continuation-v1', None),
    ('s80-runs/d1ee9cab-151e-4cd1-886d-6f0a80c6bc8e', 'broad_recovery_s80', 's80-broad-credit-stop-continuation-v1', None),
    ('s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297', 'broad_recovery_s82', 's82-broad-funded-continuation-v1', None),
    ('s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e', 'broad_runner_s86', 's86-durable-two-judge-v1', None),
    ('s91-runs/7d597a0d-33a1-431f-a150-bd4229b785aa', 'broad_window_s91', 's91-fixed120-single-use-v1', None),
    ('s92-runs/d7bbafe5-ebd8-44b8-8d7f-2d174029a05a', 'broad_envelope_s92', 's92-finite-six-window-v1', None),
    ('s93-runs/80d5d98f-86bd-4af9-b781-f107a1c1a304', 'broad_tail_s93', 's93-exact22-single-tail-v1', None),
    ('s94-runs/44315779-f7e2-46f4-afd2-f9facf9ca21d', 'broad_envelope_s94', 's94-finite-nine-window-v1', 1),
    ('s94-runs/924409dc-579e-44eb-91d9-49aed72a2451', 'broad_envelope_s94', 's94-finite-nine-window-v1', 2),
    ('s94-runs/245b0cda-5396-4cb1-8261-c32848f74592', 'broad_envelope_s94', 's94-finite-nine-window-v1', 3),
    ('s94-runs/430d3ea5-da3f-4cb8-ad12-f0bf77dc1ebf', 'broad_envelope_s94', 's94-finite-nine-window-v1', 4),
    ('s94-runs/e94cc84f-c1f2-4be4-ab8f-a5e9d7587dc3', 'broad_envelope_s94', 's94-finite-nine-window-v1', 5),
    ('s94-runs/588f0e7b-86fb-4fb1-9b2e-8fb896e35fc7', 'broad_envelope_s94r1', 's94-window6-price-renewal-v1', 6),
    ('s94-runs/ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5', 'broad_envelope_s94r2', 's94-window7-mixed-source-admission-v1', 7),
    ('s94-runs/45a24086-91d4-4125-b146-6e3761e603fe', 'broad_envelope_s94r3', 's94-window8-mixed-source-admission-v1', 8),
    ('s94-runs/98b9f45e-8e0d-4af5-9170-8c02b78a491a', 'broad_envelope_s94r5', 's94-window9-deadline-renewal-v1', 9),
):
    PROTOCOL_FREEZES['work/'+_journal] = {'freeze_path': 'config/'+_freeze+'_frozen_v1.json',
        'freeze_version': _version, 'writer_version': 's94-finite-nine-window-v1' if _window else _version,
        'window_number': _window}


def strict_json(raw):
    assert type(raw) is bytes and len(raw) <= 67108864, 'Protocol JSON byte cap/type'
    def unique(items):
        result = {}
        for key, value in items:
            if key in result: raise ValueError('Ambiguous duplicate JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def verify_protocol_authority(source, manifest_raw, authenticated_manifest_sha256,
                              freeze_path, freeze_raw, writer_bytes, history_pins):
    """Manifest membership must already be authenticated by the frozen source tree.

    No discovery, caller-selected alternate freeze, whichever-hash fallback or
    dispatch authority. Pure byte validation permits isolated negative tests.
    """
    assert source in PROTOCOL_FREEZES, 'Undeclared journal authority'
    spec = PROTOCOL_FREEZES[source]
    assert freeze_path == spec['freeze_path'], 'Wrong explicit freeze path'
    assert sha(manifest_raw) == authenticated_manifest_sha256, 'Manifest byte membership mismatch'
    manifest, freeze = strict_json(manifest_raw), strict_json(freeze_raw)
    contract = reservation_hash_contract(manifest)
    assert contract['writer_version'] == spec['writer_version'], 'Declared manifest writer/version mismatch'
    assert freeze['version'] == spec['freeze_version'], 'Wrong explicit freeze version'
    protocol = sha(canonical(freeze))
    assert manifest['protocol_sha256'] == protocol, 'Manifest canonical protocol hash mismatch'
    assert manifest['approval']['protocol_sha256'] == protocol, 'Conflicting approval protocol'
    if 'snapshot' in manifest:
        assert canonical(manifest['snapshot']) == canonical(freeze), 'Snapshot and freeze conflict'
    if spec['window_number'] is not None:
        assert type(manifest['approval']['window_number']) is int and manifest['approval']['window_number'] == spec['window_number'], 'Wrong original window'
    files = freeze['files']
    assert isinstance(files, dict) and all(isinstance(n, str) and isinstance(h, str) and len(h) == 64 and
        set(h) <= set('0123456789abcdef') for n, h in files.items()), 'Invalid original frozen files map'
    expected = set(contract['writer_files'])
    assert set(writer_bytes) == expected, 'Missing or extra writer binding'
    inherited = {'scripts/standalone_rehearsal_s61.py', 'benchmark/run_guard_s37.py'}
    bindings = {}
    for name in sorted(expected):
        pin_map = 's61.files' if spec['writer_version'] == 's62-standalone-live-v1' and name in inherited else 'files'
        if pin_map == 's61.files':
            assert name not in files, 'Ambiguous top-level/inherited S62 pin'
            pin = freeze['s61']['files'].get(name)
        else: pin = files.get(name)
        assert isinstance(pin, str) and len(pin) == 64, 'Original writer pin absent'
        assert type(writer_bytes[name]) is bytes and sha(writer_bytes[name]) == pin, 'Writer pin/bytes mismatch'
        assert name not in history_pins or history_pins[name] == pin, 'Conflicting accepted writer authority'
        bindings[name] = {'file_sha256': pin, 'pin_map': pin_map}
    return {'source': source, 'manifest_sha256': authenticated_manifest_sha256,
        'writer_version': contract['writer_version'], 'payload_hash_kind': contract['kind'],
        'freeze_path': freeze_path, 'freeze_version': freeze['version'], 'freeze_file_sha256': sha(freeze_raw),
        'canonical_protocol_sha256': protocol, 'original_files_map_sha256': sha(canonical(files)),
        'writer_bindings': bindings, 'runtime_authority': False}


def reservation_hash_contract(manifest):
    if manifest.get('version') is not None:
        version = manifest['version']
        if version not in CANONICAL_RULES: raise ValueError('Unknown top-level writer/version; fail closed')
        return {'version_field': 'version', 'writer_version': version, 'kind': 'canonical_json',
            'writer_files': [CANONICAL_RULES[version], 'scripts/broad_window_s91.py',
                             'scripts/broad_recovery_s90.py', 'benchmark/provenance.py']}
    version = manifest.get('snapshot', {}).get('version')
    if version not in FILE_RULES: raise ValueError('Unknown snapshot writer/version; fail closed')
    return {'version_field': 'snapshot.version', 'writer_version': version, 'kind': 'saved_file_bytes',
        'writer_files': list(FILE_RULES[version]) + ['scripts/standalone_rehearsal_s61.py', 'benchmark/run_guard_s37.py']}


def verify_reservation_payload(raw, reservation, manifest):
    contract = reservation_hash_contract(manifest)
    assert type(raw) is bytes and len(raw) <= 67108864, 'Payload byte cap/type'
    payload = json.loads(raw); normalized = canonical(payload)
    expected = sha(raw) if contract['kind'] == 'saved_file_bytes' else sha(normalized)
    assert reservation.get('payload_sha256') == expected, 'Declared source-version payload hash mismatch'
    return {**contract, 'recorded_reservation_sha256': reservation['payload_sha256'],
            'file_sha256': sha(raw), 'file_bytes': len(raw), 'canonical_sha256': sha(normalized),
            'canonical_bytes': len(normalized)}


def sha(raw): return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def verify_closed_bank_membership(source, files, closeout_raw):
    """Exact two-source byte membership only; not budget or send authority."""
    assert source in CLOSED_BANK_AUTHORITIES, 'No declared closed-bank authority'
    path, digest, tree_field = CLOSED_BANK_AUTHORITIES[source]
    assert sha(closeout_raw) == digest, 'Closed-bank closeout anchor changed'
    closeout = strict_json(closeout_raw)
    assert closeout['run_directory'] == source, 'Closeout belongs to another bank'
    assert {'files':len(files),'sha256':sha(canonical(files))} == closeout[tree_field], 'Closed bank tree changed'
    assert files.get('manifest.json') == closeout['manifest_sha256'], 'Closed bank manifest changed'
    return {'authority':path,'authority_sha256':digest,'authority_pointer':'/'+tree_field,
            'byte_membership_authenticated':True,'binding_version':'closed-bank-source-binding-v1',
            'runtime_authority':False,'request_semantics_complete':False}


def verify_forward_recovery_links(original_manifest, recovery_manifest, recovery_closeout, records):
    """Join original logical IDs to later consumed attempts, without regrading.

    Caller must authenticate both bank trees first. Rows4/5 keep their original
    pending payloads; later payload bytes are never backfilled into that scope.
    """
    plan=recovery_manifest['plan']; rows=original_manifest['rows']; jobs=plan['jobs']
    assert original_manifest['version']=='partner-beta-five-live-v1' and recovery_manifest['version']=='partner_beta_recovery_live_v1'
    assert original_manifest['fixture_only'] is recovery_manifest['fixture_only'] is False
    assert recovery_manifest['rows']==rows and len(rows)==len(jobs)==len(recovery_closeout['request_records'])==5, 'Recovery schedule changed'
    assert plan['closed_unit_id']==original_manifest['unit_id'], 'Recovery points to another original unit'
    assert plan['closeout_sha256']==CLOSED_BANK_AUTHORITIES[QUARANTINE][1]
    assert recovery_manifest['old_unit_meta']=={'closed':True,'manifest_sha256':sha(canonical(original_manifest)+b'\n'),
        'unit_id':original_manifest['unit_id']}, 'Original closed-unit linkage changed'
    assert recovery_closeout['unit_id']==recovery_manifest['unit_id'] and recovery_closeout['run_directory']==RECOVERY_BANK
    assert recovery_closeout['old_unit_tree']==plan['closed_tree']
    bank=[r for r in records if r['source']==RECOVERY_BANK]
    assert len(bank)==5 and len({r['record_id'] for r in bank})==5, 'Missing or duplicate recovery record'
    by_id={r['record_id']:r for r in bank}; links=[]
    for ix,(row,job,closed) in enumerate(zip(rows,jobs,recovery_closeout['request_records']),1):
        # These are the original forward_mock.identity and recovery_plan.attempt_id
        # serialization contracts. No caller nonce or whichever-hash fallback.
        logical=sha(canonical({'run_manifest':original_manifest['original_manifest_sha256'],'job_id':row['id']}))
        attempt=sha(canonical({'recovery_of_closed_unit':original_manifest['unit_id'],'original_request_id':logical}))
        assert logical!=plan['consumed_initial_request_id'], 'Completed initial request cannot become recovery'
        assert job['index']==closed['index']==ix and job['job_id']==row['id']
        assert job['logical_request_id']==closed['original_logical_id']==logical
        assert job['recovery_attempt_id']==closed['attempt_id']==attempt
        pending=ix>3; declared=original_manifest['initial_payloads'].get(str(ix))
        assert job['payload_pending'] is pending and job['payload_sha256']==declared
        rec=by_id[RECOVERY_BANK+'/jobs/'+f'{ix:04d}']
        assert rec['identity']['job_id']==row['id'] and rec['identity']['stage']==row['stage'] and rec['identity']['model']==row['model']
        assert rec['logical_id']==logical and rec['recovery_attempt_id']==rec['transport_request_id']==attempt, 'Recovery attempt identity changed'
        assert rec['original_outcome_identity']=={'job_id':row['id'],'logical_id':logical,'attempt_id':attempt}, 'Recovery outcome identity changed'
        assert rec['transport_simulation_only'] is False and rec['original_state']==closed['status'], 'Recovery outcome/domain changed'
        assert rec['canonical_payload_sha256']==closed['payload_sha256'] and rec['canonical_payload_sha256'], 'Recovery payload binding changed'
        if not pending: assert rec['canonical_payload_sha256']==declared, 'Original materialized payload changed'
        assert rec['outcome_raw_sha256']==closed['raw_sha256']==rec['evidence_sha256']['jobs/'+f'{ix:04d}'+'/transport/raw.bin']
        links.append({'original_record_id':QUARANTINE+'#declared-row:'+str(ix),'recovery_record_id':rec['record_id'],
            'job_id':row['id'],'original_logical_id':logical,'recovery_attempt_id':attempt,
            'original_payload_pending':pending,'original_declared_payload_sha256':declared,
            'later_recovery_payload_sha256':rec['canonical_payload_sha256'],'later_recovery_state':rec['original_state'],
            'original_known_not_started_scope':QUARANTINE,'later_execution_scope':RECOVERY_BANK,
            'excluded_for_future_dispatch':True,'real_send_eligible':False,'new_measurement':False})
    return links


def read_json(path):
    assert path.stat().st_size <= 67108864, 'JSON size cap exceeded'
    return json.loads(path.read_bytes())


def emit(suffix, value):
    path = Path(str(PREFIX) + suffix)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        stream.write('\n')
    return path


def corrected_emit(suffix, value):
    path = Path(str(CORRECTION) + suffix)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False); stream.write('\n')
    return path


def discover():
    """One shallow filename inventory and schema-only inspection of exact 24 DBs."""
    assert sha(PROFILE.read_bytes()) == PROFILE_SHA
    plan = read_json(PLAN); caps = plan['caps']; prior = read_json(PROFILE)
    entries = sorted((ROOT / 'work').iterdir())
    roots = [p for p in entries if p.is_dir() and not p.is_symlink()]
    uninspected = []; inventory = []; seen = 0; child_dirs = 0
    for index, path in enumerate(entries):
        row = {'path': str(path.relative_to(ROOT)), 'type': 'symlink' if path.is_symlink() else 'directory' if path.is_dir() else 'file',
               'contents_inspected': False}
        if row['type'] == 'file': row['bytes'] = path.stat().st_size
        if row['type'] == 'directory':
            if roots.index(path) >= caps['work_top_level_roots']:
                uninspected.append({'path': row['path'], 'reason': 'top_level_root_cap'})
            else:
                children = []
                for child in sorted(path.iterdir()):
                    if seen >= caps['filename_metadata_entries'] or child_dirs >= caps['work_depth_two_directories']:
                        uninspected.append({'path': row['path'], 'from_child': child.name, 'reason': 'shallow_inventory_cap'})
                        break
                    seen += 1
                    kind = 'symlink' if child.is_symlink() else 'directory' if child.is_dir() else 'file'
                    child_dirs += kind == 'directory'
                    children.append({'name': child.name, 'type': kind})
                row['children'] = children
        inventory.append(row)
    ledger_map = prior['actual_budget']['actual_ledger_file_sha256']
    assert len(ledger_map) == caps['exact_immutable_ledgers'] == 24
    schemas = []; rows_total = 0
    for relative, expected in sorted(ledger_map.items()):
        path = ROOT / relative
        assert not path.is_symlink() and path.resolve() == path and sha(path.read_bytes()) == expected
        sidecars = [str(path) + x for x in ('-wal', '-shm', '-journal') if Path(str(path) + x).exists()]
        if sidecars:
            schemas.append({'path': relative, 'sha256': expected, 'uninspected_reason': 'sidecars_present', 'sidecars': sidecars})
            continue
        with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
            db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            tables = []
            for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
                assert name.replace('_', '').isalnum(), 'Unexpected SQL identifier'
                columns = [x[1] for x in db.execute('PRAGMA table_info("' + name + '")')]
                count = db.execute('SELECT COUNT(*) FROM "' + name + '"').fetchone()[0]
                rows_total += count
                tables.append({'table': name, 'columns': columns, 'rows': count})
        assert sha(path.read_bytes()) == expected
        schemas.append({'path': relative, 'sha256': expected, 'tables': tables, 'open_mode': 'ro_immutable_query_only'})
    value = {'plan_sha256': sha(PLAN.read_bytes()), 'source_authority': {'path': str(PROFILE.relative_to(ROOT)), 'sha256': PROFILE_SHA},
        'top_level_directories': len(roots), 'top_level_entries': len(entries), 'depth_two_directories': child_dirs,
        'filename_metadata_entries': seen, 'work_inventory': inventory, 'uninspected': uninspected,
        'ledger_schemas': schemas, 'ledger_row_count_total': rows_total,
        'ledger_data_rows_queried': 0, 'schema_only_not_request_reconciliation': True,
        'query_row_cap_would_be_exceeded': rows_total > caps['total_queried_ledger_rows'],
        'private_clinical_or_credential_contents_read': False, 'project_history_complete': False}
    out = emit('_discovery.json', value)
    print(json.dumps({k: v for k, v in value.items() if k not in ('work_inventory', 'ledger_schemas')}))
    print(str(out.relative_to(ROOT)))


def select():
    """Freeze source paths/authority references, not a completeness assertion."""
    discovered = read_json(Path(str(PREFIX) + '_discovery.json'))
    authority_path = 'data/audit/s97a_history_verification.json'
    older = read_json(ROOT / authority_path)
    sources = [{'path': n, 'kind': 'original_event_journal', 'tree_sha256': h,
                'authority': authority_path, 'authority_pointer': '/verified_named_journal_trees/' + n}
               for n, h in older['verified_named_journal_trees'].items()]
    for uid, h in older['snapshot_unchanged']['journal_trees'].items():
        sources.append({'path': 'work/s94-runs/' + uid, 'kind': 'original_event_journal',
            'tree_sha256': h, 'authority': authority_path, 'authority_pointer': '/snapshot_unchanged/journal_trees/' + uid})
    first = 'work/s94-runs/44315779-f7e2-46f4-afd2-f9facf9ca21d/manifest.json'
    chain = read_json(ROOT / first)['sources']
    anchors = {'s93': (chain['s93_tree_sha256'], '/sources/s93_tree_sha256'),
        's92': (chain['previous']['s92_tree_sha256'], '/sources/previous/s92_tree_sha256'),
        's91': (chain['previous']['previous']['s91_tree_sha256'], '/sources/previous/previous/s91_tree_sha256'),
        's86': (chain['previous']['previous']['source']['journal_tree_sha256'], '/sources/previous/previous/source/journal_tree_sha256')}
    for name, (h, pointer) in anchors.items():
        parent = next(x for x in discovered['work_inventory'] if x['path'] == 'work/' + name + '-runs')
        children = [x for x in parent['children'] if x['type'] == 'directory']
        assert len(children) == 1, 'Ambiguous original journal root'
        sources.append({'path': parent['path'] + '/' + children[0]['name'], 'kind': 'original_event_journal',
                        'tree_sha256': h, 'authority': first, 'authority_pointer': pointer})
    original = 'work/partner-beta-gemini-v2/run-001'
    sources.append({'path': original, 'kind': 'original_job_bank',
        'tree_sha256': '679453c154a0ccf5dddd43fd4ff577ad982787e436bcf0a40f3d216d97cd35e1',
        'tree_files': 1659, 'authority': str(PROFILE.relative_to(ROOT)), 'authority_pointer': '/preservation/original_candidate_tree'})
    manifest = read_json(ROOT / original / 'manifest.json')
    for name in ('work/partner-beta-v3/coverage-001', 'work/partner-beta-v2/breadth-001',
                 'work/partner-beta-v1/reference-002-forward-live-v1',
                 'work/partner-beta-v1/reference-002-recovery-live-v1',
                 'work/partner-beta-v1/reference-002-initial-operational-001'):
        pinned = {n[len(name)+1:]: h for n, h in manifest['source_sha256'].items() if n.startswith(name + '/')}
        sources.append({'path': name, 'kind': 'original_job_bank' if not name.endswith('operational-001') else 'initial_single_attempt',
                        'file_sha256': pinned, 'authority': original + '/manifest.json',
                        'authority_pointer': '/source_sha256', 'full_membership_not_assumed': True})
    for schema in discovered['ledger_schemas']:
        sources.append({'path': schema['path'], 'kind': 'ledger', 'sha256': schema['sha256'],
                        'authority': str(PROFILE.relative_to(ROOT)),
                        'authority_pointer': '/actual_budget/actual_ledger_file_sha256/' + schema['path']})
    v5 = 'data/fixtures/canonical_runtime_v5/final-project-snapshot.json'
    sources.append({'path': v5, 'kind': 'inherited_opaque_exclusions',
        'sha256': '5bc376eb785b9774136281dcb51eb811c6cae97b53e085c93df9fdb25815e506',
        'authority': 'data/audit/canonical_runtime_v5_verified.json', 'authority_pointer': '/artifact_sha256/' + v5})
    assert len(sources) <= read_json(PLAN)['caps']['detailed_source_domains']
    value = {'sources': sources, 'source_count': len(sources),
        'discovery_sha256': sha(Path(str(PREFIX) + '_discovery.json').read_bytes()),
        'authorities_sha256': {n: sha((ROOT / n).read_bytes()) for n in sorted({s['authority'] for s in sources})},
        'extraction': {
            'journals': 'direct numeric event directories; reservation row/context hash; payload raw and canonical hashes; result/transport original status only; no grading',
            'banks': 'direct jobs/request.json + outcome.json; whole envelope hash distinct from embedded payload canonical hash; transport payload separately if present; imported answers not new attempts',
            'ledgers': 'all requests/claims and existing opaque ID tables; response identity metadata only from benchmark.sqlite3; no credentials, config, score or raw answer fields exported',
            'unhandled_tables': 'inventory/count retained, not silently certified reconciled',
            'semantic': 'versioned role + provider/model/case/language/stage + full canonical payload; account/source context limitations remain explicit; hash matching only links representations',
            'closure': 'saved original terminal/report fields with byte provenance; presence alone never proves unsent or permits resume'},
        'project_history_complete': False, 'runtime_adoption': False}
    emit('_selection.json', value)
    print(json.dumps({'selected_domains': len(sources), 'kinds': dict(Counter(s['kind'] for s in sources)),
                      'no_runtime_authority': True}))


def identity(row, payload, provider=None, model=None):
    """Partial role-scoped equivalence, NOT complete account-bound eligibility."""
    job = row.get('id') or row.get('job_id')
    cell = row.get('cell_id', '').split('__')
    parts = (job or '').split('__')
    family = cell[0] if len(cell) >= 3 else next((x for x in parts if x.startswith('HC-')), None)
    language = cell[1] if len(cell) >= 3 else next((x for x in parts if x in ('en', 'zh-Hans')), None)
    stage = row.get('stage') or next((x for x in parts if x in ('initial', 'update')), None)
    kind = row.get('kind') or (parts[0] if len(parts) > 1 else None)
    role = 'candidate' if kind == 'candidate' else 'control_judge' if kind and 'control' in kind else 'judge' if kind and 'judge' in kind else None
    model = model or row.get('model') or (payload or {}).get('model')
    material = {'version': 'history-role-payload-v1', 'role': role, 'provider': provider, 'model': model,
                'family': family, 'language': language, 'stage': stage,
                'canonical_payload_sha256': sha(canonical(payload)) if payload is not None else None}
    aliases = [job] if job else []
    # Only the supported candidate suffix; never strip a judge-model suffix.
    if kind == 'candidate' and len(cell) >= 3 and stage and model:
        base = 'candidate__' + '__'.join(cell) + '__' + stage
        if job in (base, base + '__' + model): aliases = sorted({base, base + '__' + model})
    return {**material, 'semantic_sha256': sha(canonical(material)) if all(material.values()) else None,
            'job_id': job, 'kind': kind, 'supported_logical_aliases': aliases,
            'account_identity': None, 'account_bound_semantics_complete': False}


def settings(payload):
    if not isinstance(payload, dict): return None
    # Full canonical hash retains EVERY field. Display only explicit non-secret knobs.
    names = ('max_completion_tokens', 'max_output_tokens', 'max_tokens', 'temperature', 'top_p',
             'thinking', 'reasoning_effort', 'reasoning_split', 'service_tier', 'generationConfig')
    selected = {k: payload[k] for k in names if k in payload}
    return {'observed_knobs': selected, 'all_top_level_field_names': sorted(payload),
            'full_payload_including_context_sha256': sha(canonical(payload)),
            'omitted_field_is_not_assumed_default': True}


class Inspector:
    def __init__(self, selection, plan):
        self.selection = selection; self.caps = plan['caps']
        self.sources = []; self.records = []; self.gaps = []; self.imported = []; self.skips = []; self.recovery_links = []
        self.file_count = 1516; self.events = 0; self.bank_objects = 0; self.ledger_rows = 0
        self.file_maps = {}; self.opaque_ids = set(); self.opaque_payloads = set()

    def file_hashes(self, folder):
        result = {}
        for path in sorted(folder.rglob('*')):
            assert not path.is_symlink(), 'Symlink in selected source'
            if path.is_file():
                self.file_count += 1
                assert self.file_count <= self.caps['filename_metadata_entries'], 'Selected file inventory cap'
                result[str(path.relative_to(folder))] = sha(path.read_bytes())
        return result

    def bind_sources(self):
        for entry in self.selection['sources']:
            path = ROOT / entry['path']; assert path.resolve() == path and not path.is_symlink()
            item = {**entry, 'runtime_authority': False, 'request_semantics_complete': False}
            if path.is_file():
                assert sha(path.read_bytes()) == entry['sha256'], 'Changed selected file: ' + entry['path']
                item['byte_membership_authenticated'] = True
            else:
                files = self.file_hashes(path); self.file_maps[entry['path']] = files
                item['files'] = len(files); item['observed_tree_sha256'] = sha(canonical(files))
                if entry['path'] in CLOSED_BANK_AUTHORITIES:
                    # Preserve the prior selected authority as provenance; never
                    # rewrite the older incomplete selection or its receipt.
                    assert all(files.get(n)==h for n,h in entry.get('file_sha256',{}).items()), 'Changed prior selected member'
                    if 'tree_sha256' in entry: assert item['observed_tree_sha256']==entry['tree_sha256']
                    authority=CLOSED_BANK_AUTHORITIES[entry['path']][0]
                    item['prior_selected_authority']={k:entry[k] for k in ('authority','authority_pointer') if k in entry}
                    item.update(verify_closed_bank_membership(entry['path'],files,(ROOT/authority).read_bytes()))
                    item['unanchored_members']=[]
                elif 'tree_sha256' in entry:
                    assert item['observed_tree_sha256'] == entry['tree_sha256'], 'Changed original source tree: ' + entry['path']
                    if 'tree_files' in entry: assert len(files) == entry['tree_files']
                    item['byte_membership_authenticated'] = True
                else:
                    pinned = entry['file_sha256']
                    assert all(files.get(n) == h for n, h in pinned.items()), 'Changed pinned bank member'
                    item['byte_membership_authenticated'] = bool(pinned) and set(pinned) == set(files)
                    item['unanchored_members'] = sorted(set(files) - set(pinned))
                    if not item['byte_membership_authenticated']:
                        self.gaps.append({'source': entry['path'], 'reason': 'membership_not_fully_anchored', 'members': item['unanchored_members']})
                closure = {}
                for name in ('terminal.json', 'report.json'):
                    if name not in files: continue
                    doc = read_json(path / name)
                    closure[name] = {'sha256': files[name], 'observed_fields': {k: doc[k] for k in
                        ('terminal', 'reason', 'no_resume', 'resume_allowed', 'simulation_only', 'fixture_only', 'mode', 'unresolved_reservations') if k in doc}}
                item['closure_evidence'] = closure
                item['closure_interpretation'] = 'saved original fields only; no report replay, eligibility or unsent inference'
            self.sources.append(item)

    def append(self, record):
        record['real_send_eligible'] = False
        record['excluded_for_future_dispatch'] = True
        record['score_reused_or_recomputed'] = False
        self.records.append(record)

    def journal(self, source):
        folder = ROOT / source['path']; manifest = read_json(folder / 'manifest.json')
        source['reservation_hash_contract'] = reservation_hash_contract(manifest)
        events = folder / 'events'; members = sorted(events.iterdir()) if events.exists() else []
        files = self.file_maps[source['path']]
        declared = [x for x in members if x.is_dir() and x.name.isdigit()]
        unexpected = [x.name for x in members if x not in declared]
        if unexpected: self.gaps.append({'source': source['path'], 'reason': 'unclassified_event_members', 'members': unexpected})
        source['declared_event_members'] = len(declared); source['request_records'] = 0
        source['domain'] = 'original_live_journal' if manifest.get('mode') == 'live' else 'original_journal_domain_unresolved'
        for event in declared:
            self.events += 1; assert self.events <= self.caps['original_journal_events'], 'Event cap'
            relative = str(event.relative_to(folder)); evidence = {n: h for n, h in files.items() if n.startswith(relative + '/')}
            reserve = read_json(event / 'reservation.json') if (event / 'reservation.json').exists() else {}
            row = reserve.get('row', {}); result = read_json(event / 'result.json') if (event / 'result.json').exists() else None
            payload_path = event / 'payload.json'; raw = payload_path.read_bytes() if payload_path.exists() else None
            payload = json.loads(raw) if raw is not None else None
            attempts = sorted((event / 'transport').glob('*.attempt.json')) if (event / 'transport').is_dir() else []
            transport = [read_json(x) for x in attempts]
            contract = verify_reservation_payload(raw, reserve, manifest) if raw is not None and reserve.get('payload_sha256') else None
            if result:
                for name, h in result.get('capture_hashes', {}).items():
                    assert files.get(relative + '/transport/' + name) == h, 'Original capture binding changed'
            provider = transport[0].get('provider') if len(transport) == 1 else None
            model = transport[0].get('model') if len(transport) == 1 else None
            ident = identity(row, payload, provider, model)
            category = result.get('category') if result else None
            state = category or 'unknown_reserved_or_dispatched_no_result'
            if source['path'].startswith('work/s86-runs/') and event.name == '0470':
                assert result is None and row.get('id') == 'judge_first__HC-MT-MEDSAFE-019__en__gemini-3.8-flash__initial__MiniMax-M3'
                state = 'unknown470_blocked'
            rec = {'record_id': source['path'] + '/events/' + event.name, 'source': source['path'], 'representation': 'original_journal_attempt',
                'run_id': folder.name, 'event_id': event.name, 'identity': ident, 'original_state': state,
                'original_result_category': category, 'original_outcome': {k: result['outcome'][k] for k in ('status', 'category')
                    if isinstance(result.get('outcome'), dict) and k in result['outcome']} if result else None,
                'file_payload_sha256': sha(raw) if raw is not None else None, 'file_payload_bytes': len(raw) if raw is not None else None,
                'canonical_payload_sha256': sha(canonical(payload)) if payload is not None else None,
                'canonical_payload_bytes': len(canonical(payload)) if payload is not None else None,
                'original_context_sha256': reserve.get('context_sha256'), 'settings': settings(payload),
                'reservation_payload_hash_contract': contract,
                'protocol_sha256': manifest.get('protocol_sha256'), 'manifest_sha256': files.get('manifest.json'),
                'attempt_records': [{'file': str(x.relative_to(folder)), 'sha256': files[str(x.relative_to(folder))],
                    'delivery': d.get('delivery'), 'fixture_only': d.get('fixture_only'), 'sequence': d.get('sequence')}
                    for x, d in zip(attempts, transport)],
                'transport_attempt_presence_is_not_wire_delivery_proof': True,
                'evidence_sha256': evidence, 'unresolved': ['authenticated_account_identity_not_in_this_contract']}
            if not reserve or payload is None or ident['semantic_sha256'] is None or len(transport) != 1:
                rec['unresolved'].append('missing_or_ambiguous_request_identity_or_transport')
            self.append(rec); source['request_records'] += 1
            skipped = reserve.get('skipped_jobs', {})
            if isinstance(skipped, dict):
                for job, reason in skipped.items():
                    self.skips.append({'source': source['path'], 'event': event.name, 'job_id': job,
                        'reported_reason': reason, 'state': 'reported_dependency_or_no_call_skip',
                        'dispatch_absence_globally_verified': False, 'real_send_eligible': False})
        source['observed_event_members_accounted'] = source['request_records'] == len(declared) and not unexpected

    def bank(self, source):
        if source['path'] == QUARANTINE:
            self.closed_forward_bank(source); return
        folder = ROOT / source['path']; files = self.file_maps[source['path']]
        manifest = read_json(folder / 'manifest.json') if (folder / 'manifest.json').exists() else {}
        source['domain'] = 'original_bank_live_asserted_by_manifest' if manifest.get('fixture_only') is False else 'original_bank_domain_unresolved'
        jobs = sorted((folder / 'jobs').iterdir()) if (folder / 'jobs').is_dir() else []
        source['job_members'] = len(jobs); source['request_records'] = 0
        for job in jobs:
            request = job / 'request.json'
            if not job.is_dir() or not request.exists():
                self.gaps.append({'source': source['path'], 'reason': 'bank_member_without_known_request_schema', 'member': job.name}); continue
            self.bank_objects += 1; assert self.bank_objects <= self.caps['candidate_archive_metadata_objects']
            saved = read_json(request); ctx = saved.get('context', {}); payload = ctx.get('payload')
            out_path = job / 'outcome.json'; out = read_json(out_path) if out_path.exists() else {}
            ident = identity(saved.get('row', {}), payload, ctx.get('provider'), ctx.get('model'))
            wire_path = job / 'transport/request.json'; wire = read_json(wire_path) if wire_path.exists() else {}
            if payload is not None and 'payload' in wire: assert canonical(payload) == canonical(wire['payload']), 'Bank wire payload changed'
            rel = str(job.relative_to(folder)); evidence = {n: h for n, h in files.items() if n.startswith(rel + '/')}
            self.append({'record_id': source['path'] + '/' + rel, 'source': source['path'], 'representation': 'original_bank_attempt',
                'run_id': folder.name, 'event_id': job.name, 'identity': ident, 'original_state': out.get('status', 'unknown_request_no_outcome'),
                'original_request_envelope_sha256': files[str(request.relative_to(folder))],
                'file_payload_sha256': None, 'file_payload_hash_note': 'payload embedded in request envelope; do not label envelope hash as raw payload hash',
                'canonical_payload_sha256': sha(canonical(payload)) if payload is not None else None,
                'original_context_sha256': sha(canonical(ctx)) if ctx else None,
                'settings': settings(payload), 'attempt': saved.get('attempt'), 'logical_id': saved.get('logical_id'),
                'recovery_attempt_id':saved.get('attempt_id'),
                'original_outcome_identity':{k:out[k] for k in ('job_id','logical_id','attempt_id') if k in out},
                'outcome_raw_sha256':out.get('raw_sha256'),
                'transport_request_id': wire.get('request_id'), 'transport_simulation_only': wire.get('simulation_only'),
                'manifest_sha256': files.get('manifest.json'), 'evidence_sha256': evidence,
                'unresolved': ['authenticated_account_identity_not_in_this_contract'] + ([] if ident['semantic_sha256'] else ['incomplete_request_semantics'])})
            source['request_records'] += 1
        source['observed_job_members_accounted'] = source['request_records'] == len(jobs)
        for job, item in manifest.get('saved_candidates', {}).items():
            self.imported.append({'source': source['path'], 'job_id': job, 'status': item.get('status'),
                'visible_result_sha256': sha(canonical(item.get('result'))), 'representation': 'imported_answer_reference_not_new_attempt',
                'original_attempt_link_verified_here': False, 'real_send_eligible': False})

    def closed_forward_bank(self, source):
        assert source['path']==QUARANTINE and source['binding_version']=='closed-bank-source-binding-v1'
        folder=ROOT/QUARANTINE; files=self.file_maps[QUARANTINE]
        verify_closed_bank_membership(QUARANTINE,files,(ROOT/CLOSED_BANK_AUTHORITIES[QUARANTINE][0]).read_bytes())
        assert set(files)=={'admission.json','freeze.json','manifest.json','terminal.json','writer.lock'}
        assert not list((folder/'jobs').iterdir()), 'Original bank acquired job evidence'
        manifest=read_json(folder/'manifest.json'); admission=read_json(folder/'admission.json'); terminal=read_json(folder/'terminal.json')
        closeout=read_json(ROOT/CLOSED_BANK_AUTHORITIES[QUARANTINE][0])
        assert read_json(folder/'freeze.json')=={'manifest_sha256':files['manifest.json']}
        assert manifest['unit_id']==admission['unit_id']==terminal['unit_id']==closeout['unit_id']
        assert manifest['version']=='partner-beta-five-live-v1' and len(manifest['rows'])==5 and manifest['fixture_only'] is False
        assert terminal['status']==closeout['status']=='execution_approval_rejected_known_not_started'
        assert admission['new_requests_sent']==closeout['scope']['actual_new_provider_requests']==0
        assert closeout['execution_review']['process_started'] is False
        bound=manifest['initial_payloads']; assert set(bound)=={'1','2','3'}
        assert all(type(h) is str and len(h)==64 and set(h)<=set('0123456789abcdef') for h in bound.values())
        for ix,row in enumerate(manifest['rows'],1):
            h=bound.get(str(ix))
            self.append({'record_id':QUARANTINE+'#declared-row:'+str(ix),'source':QUARANTINE,
                'representation':'anchored_original_closed_declaration_not_later_execution','row_number':ix,
                'identity':identity(row,None,None,row.get('model')),'run_id':manifest['unit_id'],
                'original_state':'known_not_started_in_original_closed_unit_remains_blocked',
                'source_reported_terminal':terminal['status'],'original_known_not_started_scope_only':True,
                'declared_canonical_payload_sha256':h,'declared_payload_hash_contract':'five_live_v1.initial_payloads.1_based.canonical_json',
                'file_payload_sha256':None,'canonical_payload_sha256':None,'payload_bytes_available_in_this_bank':False,
                'payload_hash_gap':h is None,'payload_pending_in_original_unit':ix>3,'evidence_sha256':files,
                'external_membership_provenance':'sealed_five_live_closeout',
                'unresolved':['global_account_bound_history_not_established']+(['original_payload_pending_not_backfilled'] if ix>3 else ['declared_hash_not_payload_bytes_in_original_bank'])})
        source.update(domain='anchored_original_closed_unit_not_global_eligibility',request_records=5,declared_rows=5,
            bound_payload_hashes=3,payload_hash_gaps=2,observed_job_members_accounted=True,source_reported_known_not_started=True)

    def join_forward_recovery(self):
        selected={s['path']:s for s in self.sources}
        if QUARANTINE not in selected:return
        if RECOVERY_BANK not in selected:
            self.gaps.append({'source':QUARANTINE,'reason':'later_recovery_bank_not_bound_no_global_unsent_inference'});return
        for path in (QUARANTINE,RECOVERY_BANK):
            verify_closed_bank_membership(path,self.file_maps[path],(ROOT/CLOSED_BANK_AUTHORITIES[path][0]).read_bytes())
        original=read_json(ROOT/QUARANTINE/'manifest.json'); recovery=read_json(ROOT/RECOVERY_BANK/'manifest.json')
        closed=read_json(ROOT/CLOSED_BANK_AUTHORITIES[RECOVERY_BANK][0])
        links=verify_forward_recovery_links(original,recovery,closed,self.records)
        # Commit the join only after every bound row passed. Keep both scopes.
        by_id={r['record_id']:r for r in self.records}
        assert all(link['original_record_id'] in by_id for link in links), 'Original declarations missing'
        for link in links:
            by_id[link['original_record_id']]['later_recovery_record_id']=link['recovery_record_id']
            by_id[link['recovery_record_id']]['recovery_of_original_record_id']=link['original_record_id']
            self.opaque_ids.update((link['original_logical_id'],link['recovery_attempt_id']))
        self.opaque_ids.add(recovery['plan']['consumed_initial_request_id'])
        self.recovery_links=links

    def quarantine(self, source):
        """Self-consistent unanchored metadata is blocking evidence ONLY."""
        assert source['path'] == QUARANTINE and source['byte_membership_authenticated'] is False
        folder = ROOT / source['path']; files = self.file_maps[source['path']]
        assert set(files) == {'admission.json', 'freeze.json', 'manifest.json', 'terminal.json', 'writer.lock'}
        historical = read_json(Path(str(PREFIX) + '_failed_partial.json'))
        original = next(s for s in historical['sources_bound_before_failure'] if s['path'] == QUARANTINE)
        assert sha(canonical(files)) == original['observed_tree_sha256'], 'Quarantine bytes changed since failed source inventory'
        manifest = read_json(folder / 'manifest.json'); freeze = read_json(folder / 'freeze.json')
        admission = read_json(folder / 'admission.json'); terminal = read_json(folder / 'terminal.json')
        assert freeze == {'manifest_sha256': files['manifest.json']}, 'Quarantine internal freeze differs'
        assert manifest['unit_id'] == admission['unit_id'] == terminal['unit_id']
        assert manifest['version'] == 'partner-beta-five-live-v1' and len(manifest['rows']) == 5
        assert admission['new_requests_sent'] == 0 and terminal['status'] == 'execution_approval_rejected_known_not_started'
        code = 'benchmark/partner_beta/five_live.py'
        assert sha((ROOT / code).read_bytes()) == manifest['source_sha256'][code] == '979b4a2c1ebec29c0f784612eb61c0ab688a807f5e3fdd0b2d17407520c33fc4'
        # Original five_live.py binds str(i), i=1,2,3, to canonical object hashes;
        # later update judgments were not materialized. Do not build their payloads.
        bound = manifest['initial_payloads']; assert set(bound) == {'1', '2', '3'}
        assert all(isinstance(h, str) and len(h) == 64 and set(h) <= set('0123456789abcdef') for h in bound.values())
        for ix, row in enumerate(manifest['rows'], 1):
            h = bound.get(str(ix))
            self.append({'record_id': QUARANTINE + '#declared-row:' + str(ix), 'source': QUARANTINE,
                'representation': 'unanchored_declared_row_quarantine_not_execution', 'row_number': ix,
                'identity': identity(row, None, None, row.get('model')), 'run_id': manifest['unit_id'],
                'original_state': 'unanchored_declared_known_not_started_remains_blocked',
                'source_reported_admission': admission['status'], 'source_reported_new_requests_sent': 0,
                'source_reported_terminal': terminal['status'], 'source_report_is_not_send_eligibility_authority': True,
                'declared_canonical_payload_sha256': h, 'declared_payload_hash_contract': 'five_live_v1.initial_payloads.1_based.canonical_json',
                'file_payload_sha256': None, 'canonical_payload_sha256': None,
                'payload_bytes_available_in_this_bank': False, 'payload_hash_gap': h is None,
                'evidence_sha256': files, 'external_membership_provenance': 'unanchored',
                'unresolved': ['external_membership_unanchored', 'payload_bytes_not_in_bank'] + ([] if h else ['payload_hash_missing'])})
        source.update(domain='unanchored_blocking_metadata_not_execution_authority', request_records=5,
            declared_rows=5, bound_payload_hashes=3, payload_hash_gaps=2, observed_job_members_accounted=False,
            quarantine_not_runtime_authority=True, source_reported_known_not_started=True)

    def initial(self, source):
        folder = ROOT / source['path']; files = self.file_maps[source['path']]
        path = folder / 'transport/request.json'; saved = read_json(path) if path.exists() else {}
        payload = saved.get('payload'); terminal = read_json(folder / 'terminal.json') if (folder / 'terminal.json').exists() else {}
        self.append({'record_id': source['path'] + '/transport/request.json', 'source': source['path'],
            'representation': 'initial_operational_attempt_partial_identity', 'identity': identity({}, payload),
            'original_state': 'closed_terminal_present' if terminal else 'unknown_no_terminal',
            'terminal_reason': terminal.get('reason'), 'request_id': saved.get('request_id'),
            'original_request_envelope_sha256': files.get('transport/request.json'), 'file_payload_sha256': None,
            'canonical_payload_sha256': sha(canonical(payload)) if payload else None,
            'settings': settings(payload), 'evidence_sha256': files,
            'unresolved': ['role_context_account_and_original_status_not_fully_joined']})
        source['request_records'] = 1; source['domain'] = 'original_single_attempt_partial_context'

    def ledger(self, source):
        schema = next(x for x in read_json(Path(str(PREFIX) + '_discovery.json'))['ledger_schemas'] if x['path'] == source['path'])
        source['tables_accounting'] = []; source['request_records'] = 0
        source['domain'] = 'ledger_mixed_or_unresolved_not_automatically_live'
        path = ROOT / source['path']
        with sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True) as db:
            db.row_factory = sqlite3.Row; db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
            for table in schema['tables']:
                name = table['table']; columns = table['columns']
                if name in ('requests', 'claims', 'partner_beta_recovery_claims', 'banned', 'prior_claims'):
                    selected = columns
                elif name in ('model_responses', 'judge_outputs'):
                    selected = [c for c in columns if c != 'payload_json']
                else:
                    source['tables_accounting'].append({'table': name, 'rows': table['rows'], 'state': 'inventoried_not_request_reconciled'}); continue
                query = 'SELECT ' + ','.join('"' + n + '"' for n in selected) + ' FROM "' + name + '"'
                rows = db.execute(query).fetchall(); self.ledger_rows += len(rows)
                assert self.ledger_rows <= self.caps['total_queried_ledger_rows'], 'Ledger row cap'
                assert len(rows) == table['rows'], 'Ledger row membership changed'
                source['tables_accounting'].append({'table': name, 'rows': len(rows), 'state': 'identity_and_original_state_extracted'})
                for index, raw in enumerate(rows):
                    outer = dict(raw); data = json.loads(outer['data']) if isinstance(outer.get('data'), str) else {}
                    values = {**outer, **data}; ctx = values.get('context', {}); payload = ctx.get('payload')
                    rid = values.get('id') or values.get('request_id') or values.get('logical_id') or str(index)
                    job = values.get('job_id'); row = {'id': job} if job else {}
                    ident = identity(row, payload, ctx.get('provider') or values.get('provider') or values.get('judge_provider'),
                                     ctx.get('model') or values.get('model_id') or values.get('judge_model_id'))
                    inherited = name in ('banned', 'prior_claims')
                    if inherited: self.opaque_ids.add(str(rid))
                    for key in ('id', 'request_id', 'logical_id', 'logical', 'attempt_id'):
                        if values.get(key): self.opaque_ids.add(str(values[key]))
                    h = values.get('payload_sha256') or values.get('payload_hash')
                    if h: self.opaque_payloads.add(h)
                    safe_identity = {k: values[k] for k in ('id', 'request_id', 'logical_id', 'logical', 'attempt_id',
                        'run_id', 'unit_id', 'job_id', 'response_id', 'case_id', 'case_version', 'provider', 'model_id',
                        'model_version', 'judge_provider', 'judge_model_id', 'judge_model_version', 'judge_prompt_version',
                        'rubric_version', 'prompt_template_version', 'position', 'slot', 'attempt', 'fixture_only') if k in values}
                    self.append({'record_id': source['path'] + '#' + name + ':' + str(rid), 'source': source['path'],
                        'representation': 'opaque_exclusion' if inherited else 'ledger_row_identity', 'table': name,
                        'original_identity': safe_identity, 'identity': ident,
                        'original_state': values.get('state', 'opaque_excluded' if inherited else 'stored_output_status_not_joined'),
                        'row_content_sha256': sha(canonical(outer)), 'original_payload_hash': h,
                        'original_payload_hash_serialization': 'retained_as_recorded_not_assumed_file_or_canonical',
                        'canonical_payload_sha256': sha(canonical(payload)) if payload is not None else None,
                        'settings': settings(payload), 'evidence': {'ledger_sha256': source['sha256'], 'table': name, 'row_id': str(rid)},
                        'unresolved': ['ledger_event_context_and_live_vs_synthetic_source_not_fully_joined']})
                    source['request_records'] += 1
        assert sha(path.read_bytes()) == source['sha256'], 'Ledger changed during inspection'

    def extract(self):
        for source in self.sources:
            kind = source['kind']
            if kind == 'original_event_journal': self.journal(source)
            elif kind == 'original_job_bank': self.bank(source)
            elif kind == 'initial_single_attempt': self.initial(source)
            elif kind == 'ledger': self.ledger(source)
            elif kind == 'inherited_opaque_exclusions':
                snap = read_json(ROOT / source['path']); exclusions = snap['metadata']['history_exclusions']
                assert sha(canonical(exclusions)) == snap['metadata']['history_exclusions_sha256']
                self.v5 = exclusions; self.opaque_ids.update(exclusions['blocked']); self.opaque_payloads.update(exclusions['payloads'])
                source['blocked_ids'] = len(exclusions['blocked']); source['payload_hashes'] = len(exclusions['payloads'])
                source['domain'] = 'synthetic_snapshot_containing_historical_opaque_exclusions'
        self.join_forward_recovery()

    def products(self):
        groups = {}
        for field in ('file_payload_sha256', 'canonical_payload_sha256'):
            by_hash = {}
            for r in self.records:
                h = r.get(field)
                if h: by_hash.setdefault(h, []).append(r['record_id'])
            groups[field] = {h: ids for h, ids in sorted(by_hash.items()) if len(ids) > 1}
        semantic = {}
        for r in self.records:
            h = r['identity']['semantic_sha256']
            if h: semantic.setdefault(h, []).append(r['record_id'])
        groups['role_scoped_semantic_sha256'] = {h: ids for h, ids in sorted(semantic.items()) if len(ids) > 1}
        selected_roots = {s['path'] for s in self.sources}
        discovered = read_json(Path(str(PREFIX) + '_discovery.json'))
        uninspected = []
        for entry in discovered['work_inventory']:
            path = entry['path']; covered = [s for s in sorted(selected_roots) if s == path or s.startswith(path + '/')]
            reason = 'selected_children_only_other_members_not_semantically_reconciled' if covered else 'outside_selected_finite_source_domain'
            if 'xi_an' in path: reason = 'private_clinical_material_out_of_scope_no_content_read'
            uninspected.append({'path': path, 'type': entry['type'], 'selected_descendants': covered, 'reason': reason,
                                'project_membership_fully_reconciled': False})
        blocks = set(self.opaque_ids)
        for r in self.records:
            blocks.update(r['identity']['supported_logical_aliases'])
        skips = {sha(canonical({k: v for k, v in x.items() if k != 'event'})): {k: v for k, v in x.items() if k != 'event'} for x in self.skips}
        exclusion = {'status': 'INCOMPLETE_FAIL_CLOSED_NOT_RUNTIME_AUTHORITY', 'project_history_complete': False,
            'declared_domain_request_semantics_complete': False, 'runtime_adoption': False, 'real_send_eligible': False,
            'existing_v5_opaque_exclusions': self.v5, 'blocked_original_ids_and_supported_aliases': sorted(blocks),
            'preserved_opaque_payload_hashes_original_serialization': sorted(self.opaque_payloads),
            'file_payload_hashes': sorted({r['file_payload_sha256'] for r in self.records if r.get('file_payload_sha256')}),
            'canonical_payload_hashes': sorted({r['canonical_payload_sha256'] for r in self.records if r.get('canonical_payload_sha256')} |
                {r['declared_canonical_payload_sha256'] for r in self.records if r.get('declared_canonical_payload_sha256')}),
            'quarantined_declared_canonical_payload_hashes_not_payload_byte_verification': sorted({r['declared_canonical_payload_sha256']
                for r in self.records if r.get('declared_canonical_payload_sha256')}),
            'role_scoped_semantic_hashes': sorted(semantic), 'uncertain_requests_never_reusable': [r['record_id'] for r in self.records if 'unknown' in str(r['original_state']) or 'uncertain' in str(r['original_state'])],
            'duplicate_links': groups, 'duplicate_links_are_not_extra_measurements_or_outcome_selection': True,
            'unresolved_source_gaps': self.gaps, 'unresolved_request_ids': [r['record_id'] for r in self.records if r['unresolved']],
            'uninspected_workspace_scope': uninspected,
            'known_limits': ['shallow workspace membership only; no global journal inventory certificate',
                'ledger identity/status extraction is not event-chain/context reconciliation',
                'account identity not authenticated by role/payload semantic hashes',
                'imported candidates kept as references, original-attempt links not newly certified',
                'original protocol outcomes remain consumed; not upgraded to current catalog-ID grades',
                'reported no-call/dependency skips do not certify absence in every other source']}
        summary = {'status': exclusion['status'], 'selected_sources': len(self.sources),
            'authenticated_byte_memberships': sum(s['byte_membership_authenticated'] for s in self.sources),
            'original_journal_events': self.events, 'bank_metadata_objects': self.bank_objects,
            'ledger_rows_extracted': self.ledger_rows, 'record_representations': len(self.records),
            'record_counts_not_paid_calls_or_unique_measurements': True,
            'by_representation': dict(Counter(r['representation'] for r in self.records)),
            'by_original_state': dict(Counter(str(r['original_state']) for r in self.records)),
            'journal_states': dict(Counter(str(r['original_state']) for r in self.records if r['representation'] == 'original_journal_attempt')),
            'unresolved_requests': len(exclusion['unresolved_request_ids']), 'unresolved_source_gaps': len(self.gaps),
            'imported_answer_references': len(self.imported), 'source_scoped_reported_skip_identities': len(skips),
            'workspace_entries_not_globally_reconciled': len(uninspected),
            'duplicate_group_counts': {k: len(v) for k, v in groups.items()},
            'opaque_v5_ids_retained': len(self.v5['blocked']), 'opaque_v5_payloads_retained': len(self.v5['payloads']),
            'project_history_complete': False, 'runtime_adoption': False, 'new_cost_usd': '0.000000'}
        products = {'sources': {'sources': self.sources, 'discovery_sha256': self.selection['discovery_sha256'],
                            'project_history_complete': False},
                'requests': {'records': self.records, 'imported_answer_references': self.imported,
                             'recovery_links':self.recovery_links,
                             'reported_skips': sorted(skips.values(), key=lambda x: (x['source'], x['job_id']))},
                'exclusions': exclusion, 'summary': summary}
        for value in products.values(): value.update(project_history_complete=False, runtime_adopted=False)
        return products


def prepare():
    plan = read_json(CORRECTION_PLAN)
    preflight = read_json(Path(str(CORRECTION) + '_preflight.json'))
    assert preflight['passed'] and preflight['source_sha256']['scripts/real_history_reconciliation_v1.py'] == sha(Path(__file__).read_bytes())
    contracts = []
    for source in read_json(Path(str(PREFIX) + '_selection.json'))['sources']:
        if source['kind'] != 'original_event_journal': continue
        path = ROOT / source['path'] / 'manifest.json'; contract = reservation_hash_contract(read_json(path))
        contracts.append({'source': source['path'], 'manifest_sha256': sha(path.read_bytes()), **contract,
                          'freeze_path': PROTOCOL_FREEZES[source['path']]['freeze_path'],
                          'freeze_file_sha256': sha((ROOT / PROTOCOL_FREEZES[source['path']]['freeze_path']).read_bytes()),
                          'writer_code_sha256': {n: sha((ROOT / n).read_bytes()) for n in contract['writer_files']}})
    corrected_emit('_writer_contracts.json', {'contracts': contracts, 'not_runtime_authority': True})
    corrected_emit('_verification_intent.json', {'native_turn': plan['native_turn'], 'checks': plan['checks'],
        'source_sha256': sha(Path(__file__).read_bytes()), 'plan_sha256': sha(CORRECTION_PLAN.read_bytes()),
        'selection_sha256': sha(Path(str(PREFIX) + '_selection.json').read_bytes()),
        'writer_contracts_sha256': sha(Path(str(CORRECTION) + '_writer_contracts.json').read_bytes()),
        'preflight_sha256': sha(Path(str(CORRECTION) + '_preflight.json').read_bytes()),
        'invocations': 1, 'no_retry_on_material_failure': True, 'no_lifecycles_or_spending': True})
    print('Finite 12-check invocation prepared; not executed.')


def verify():
    intent = read_json(Path(str(CORRECTION) + '_verification_intent.json'))
    assert intent['source_sha256'] == sha(Path(__file__).read_bytes()), 'Inspection source changed after declaration'
    assert not Path(str(CORRECTION) + '_started.json').exists(), 'Invocation consumed; no retry'
    assert intent['preflight_sha256'] == sha(Path(str(CORRECTION) + '_preflight.json').read_bytes())
    assert read_json(Path(str(CORRECTION) + '_preflight.json'))['passed'] is True
    corrected_emit('_started.json', {'intent_sha256': sha(Path(str(CORRECTION) + '_verification_intent.json').read_bytes()),
                          'native_turn': intent['native_turn'], 'no_automatic_retry': True})
    plan = read_json(CORRECTION_PLAN); selection = read_json(Path(str(PREFIX) + '_selection.json'))
    passed = []; error = None; products = {}; inspected = None; preservation = None; budget = None
    denied_counts = {}; import_counts = {}; score_count = None; sql_count = 0; reads = 0; active = [False]; violations = []; log = []
    begun = time.monotonic(); original_connect = sqlite3.connect
    ledger_map = read_json(PROFILE)['actual_budget']['actual_ledger_file_sha256']

    def audit(event, args):
        nonlocal reads
        if not active[0]: return
        if event == 'open':
            target = str(args[0]); mode = args[1] or ''; flags = args[2]
            if any(x in target for x in ('/.env', '/.codex/', '/.aws/', '/xi_an', 'credentials')):
                violations.append({'event': event, 'path': target}); raise AssertionError('Restricted content read')
            if any(x in mode for x in 'wax+') or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                violations.append({'event': event, 'path': target}); raise AssertionError('Unexpected write during read-only inspection')
            reads += 1
        if event in ('subprocess.Popen', 'os.system', 'os.rename', 'os.remove', 'os.mkdir', 'socket.connect', 'socket.bind'):
            violations.append({'event': event}); raise AssertionError('Forbidden side effect: ' + event)
        if event == 'import' and any(x in str(args[0]) for x in ('m3_import_compatibility_v1', 'local_producer_witness',
                'closed_outcome_report', 'direct_operator_v7', 'profile_shared_operator_v1')):
            violations.append({'event': event, 'module': str(args[0])}); raise AssertionError('Stopped module import')

    def scoped_connect(database, *args, **kwargs):
        nonlocal sql_count
        assert not args and kwargs == {'uri': True}, 'Unexpected SQL connection options'
        allowed = {(ROOT / n).as_uri() + '?mode=ro&immutable=1' for n in ledger_map}
        assert str(database) in allowed, 'Non-authorized SQL path or mode'
        sql_count += 1
        return original_connect(database, uri=True)

    def check(name):
        assert name == plan['checks'][len(passed)], 'Check ordering changed'
        passed.append(name); print('PASS ' + name, flush=True)
        log.append({'check': name, 'status': 'passed'})

    sys.addaudithook(audit)
    try:
        ast.parse(Path(__file__).read_text())
        with ExitStack() as stack:
            import_denied = {name: stack.enter_context(patch(name, side_effect=AssertionError('Import boundary ' + name)))
                for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
            active[0] = True
            from scripts import verify_shared_operator_v1 as accepted
            accepted.load_modules()
            import importlib
            module = importlib.import_module('scripts.real_history_reconciliation_v1')
            assert all(callable(getattr(module, n)) for n in ('identity', 'settings', 'discover', 'select', 'verify'))
            assert not any(m.call_count for m in import_denied.values())
            active[0] = False
        check('syntax_and_guarded_imports')
        with accepted.guards(reading=True) as (denied, ignored_sql), patch.object(sqlite3, 'connect', side_effect=scoped_connect), \
             patch('benchmark.scoring_s36.combine', side_effect=AssertionError('No rescoring')) as scorer:
            active[0] = True
            before = accepted.preservation()
            assert sha(LOOKUP_HISTORY.read_bytes()) == LOOKUP_HISTORY_SHA
            for item in read_json(LOOKUP_HISTORY)['entries']:
                assert sha((ROOT / item['archived']).read_bytes()) == item['sha256']
                if item['original'] != 'scripts/real_history_reconciliation_v1.py':
                    assert sha((ROOT / item['original']).read_bytes()) == item['sha256']
            assert sha(FAILED_HISTORY.read_bytes()) == FAILED_HISTORY_SHA
            original_history = read_json(FAILED_HISTORY)
            for item in original_history['entries']:
                assert sha((ROOT / item['archived']).read_bytes()) == item['sha256']
                if item['original'] != 'scripts/real_history_reconciliation_v1.py':
                    assert sha((ROOT / item['original']).read_bytes()) == item['sha256']
            assert sha(PROFILE.read_bytes()) == PROFILE_SHA
            proof = read_json(ROOT / 'data/audit/shared_operator_v1_correction_verified.json')
            assert sha((ROOT / 'data/audit/shared_operator_v1_correction_verified.json').read_bytes()) == 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'
            assert all(sha((ROOT / n).read_bytes()) == h for n, h in proof['artifact_sha256'].items())
            # This accepted source-specific authority is read-only; no stopped importer.
            from benchmark.partner_beta import provider_installation_v6 as inherited
            history = inherited.history()
            for name, h in selection['authorities_sha256'].items():
                assert sha((ROOT / name).read_bytes()) == h, 'Selection authority changed'
                if name.startswith('data/audit/') and name != str(PROFILE.relative_to(ROOT)):
                    assert history['files'].get(name) == h, 'Authority not in accepted source history: ' + name
            inspected = Inspector(selection, plan); inspected.bind_sources()
            contracts = read_json(Path(str(CORRECTION) + '_writer_contracts.json'))['contracts']
            assert intent['writer_contracts_sha256'] == sha(Path(str(CORRECTION) + '_writer_contracts.json').read_bytes())
            assert len(contracts) == 19 and sum(len(c['writer_code_sha256']) for c in contracts) == 83
            assert len({c['source'] for c in contracts}) == 19
            for contract in contracts:
                manifest_path = ROOT / contract['source'] / 'manifest.json'; manifest = read_json(manifest_path)
                assert sha(manifest_path.read_bytes()) == contract['manifest_sha256']
                assert all(contract[k] == v for k, v in reservation_hash_contract(manifest).items())
                freeze_path = contract['freeze_path']; frozen_path = ROOT / freeze_path
                assert frozen_path.resolve() == frozen_path and not frozen_path.is_symlink()
                assert sha(frozen_path.read_bytes()) == contract['freeze_file_sha256']
                writer_bytes = {name: (ROOT / name).read_bytes() for name in contract['writer_code_sha256']}
                assert all(sha(writer_bytes[n]) == h for n, h in contract['writer_code_sha256'].items())
                authority = verify_protocol_authority(contract['source'], manifest_path.read_bytes(),
                    inspected.file_maps[contract['source']]['manifest.json'], freeze_path,
                    frozen_path.read_bytes(), writer_bytes, history['files'])
                next(s for s in inspected.sources if s['path'] == contract['source'])['protocol_freeze_authority'] = authority
            check('source_authorities_and_membership')
            inspected.extract(); products = inspected.products()
            assert len(inspected.sources) == selection['source_count'] <= plan['caps']['detailed_source_domains']
            assert len([s for s in inspected.sources if s['kind'] == 'ledger']) == 24
            assert inspected.file_count <= plan['caps']['filename_metadata_entries']
            quarantined = [r for r in inspected.records if r['source'] == QUARANTINE]
            assert len(quarantined) == 5 and sum(r['payload_hash_gap'] for r in quarantined) == 2
            declared_hashes = {r['declared_canonical_payload_sha256'] for r in quarantined if r['declared_canonical_payload_sha256']}
            assert len(declared_hashes) == 3 and declared_hashes <= set(products['exclusions']['canonical_payload_hashes'])
            assert all(r['identity']['job_id'] in products['exclusions']['blocked_original_ids_and_supported_aliases'] for r in quarantined)
            assert all(r['real_send_eligible'] is False and r['external_membership_provenance'] == 'unanchored' for r in quarantined)
            products['summary']['quarantine'] = {'source': QUARANTINE, 'blocked_rows': 5, 'declared_canonical_hashes_retained': 3,
                'payload_hash_gaps': 2, 'membership_authenticated': False, 'no_send_authority_created': True}
            check('declared_caps_and_five_row_quarantine')
            records = {r['record_id']: r for r in inspected.records}
            a = records['work/s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce/events/0038']
            b = records['work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e/events/0326']
            assert a['original_state'] == b['original_state'] == 'accepted'
            assert a['file_payload_sha256'] == b['file_payload_sha256'] == '915e560da5a807d8a31f3178cdb54324c57563487cc570bfda4306e3f5585c03'
            assert a['canonical_payload_sha256'] == b['canonical_payload_sha256'] == '2053ee47dfce9d3f8d6fd9c0c90cd3460af6d32039930e6dac10aaad46a258af'
            assert a['file_payload_bytes'] == b['file_payload_bytes'] == 1480
            assert a['canonical_payload_bytes'] == b['canonical_payload_bytes'] == 1390
            assert a['identity']['semantic_sha256'] == b['identity']['semantic_sha256'] is not None
            update_ids = ['work/s69-runs/a1c8892f-070e-401b-8ebd-60c50ab38fce/events/0054',
                          'work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e/events/0356']
            assert all(records[x]['original_state'] == 'accepted' and records[x]['identity']['stage'] == 'update' for x in update_ids)
            products['summary']['required_m3_pair'] = {'initial_records': [a['record_id'], b['record_id']],
                'same_original_file_sha256': a['file_payload_sha256'], 'same_canonical_sha256': a['canonical_payload_sha256'],
                'accepted_updates_kept_separate': update_ids, 'old_grades_not_promoted': True}
            check('required_s69_s86_raw_and_canonical_identity')
            unknown = records['work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e/events/0470']
            assert unknown['original_state'] == 'unknown470_blocked' and unknown['real_send_eligible'] is False
            assert unknown['identity']['job_id'] in products['exclusions']['blocked_original_ids_and_supported_aliases']
            products['summary']['unknown470'] = {'record_id': unknown['record_id'], 'state': unknown['original_state'],
                                               'job_id': unknown['identity']['job_id'], 'held_uncertainty_released': False}
            check('required_unknown470_blocked')
            assert len(inspected.v5['blocked']) == 913 and len(inspected.v5['payloads']) == 260
            assert set(inspected.v5['blocked']) <= set(products['exclusions']['blocked_original_ids_and_supported_aliases'])
            assert set(inspected.v5['payloads']) <= set(products['exclusions']['preserved_opaque_payload_hashes_original_serialization'])
            assert a['file_payload_sha256'] not in inspected.v5['payloads'] and a['canonical_payload_sha256'] not in inspected.v5['payloads']
            products['summary']['v5_missing_m3_identities_now_recorded_not_runtime_adopted'] = {
                'supported_aliases_absent_from_v5': sorted(set(a['identity']['supported_logical_aliases']) - set(inspected.v5['blocked'])),
                'raw_and_canonical_payloads_absent_from_v5': True, 'historical_snapshot_unchanged': True}
            check('opaque_v5_exclusions_retained')
            sample = {'model': 'example', 'messages': [{'role': 'user', 'content': 'inert'}], 'temperature': 0}
            row = {'id': 'candidate__HC-MT-EXAMPLE__en__example__initial', 'cell_id': 'HC-MT-EXAMPLE__en__example', 'stage': 'initial', 'kind': 'candidate'}
            base = identity(row, sample, 'example', 'example')
            assert base['semantic_sha256'] == identity(row, json.loads(json.dumps(sample, indent=4)), 'example', 'example')['semantic_sha256']
            assert base['semantic_sha256'] != identity({**row, 'kind': 'judge_first'}, sample, 'example', 'example')['semantic_sha256']
            assert base['semantic_sha256'] != identity(row, {**sample, 'temperature': 1}, 'example', 'example')['semantic_sha256']
            assert base['semantic_sha256'] != identity(row, {**sample, 'messages': []}, 'example', 'example')['semantic_sha256']
            assert identity({**row, 'id': row['id'] + '__example'}, sample, 'example', 'example')['supported_logical_aliases'] == base['supported_logical_aliases']
            raw_example = json.dumps(sample, indent=2).encode(); compact_example = canonical(sample)
            raw_manifest = {'snapshot': {'version': 's62-standalone-live-v1'}}
            canonical_manifest = {'version': 's94-finite-nine-window-v1'}
            assert sha(raw_example) != sha(compact_example)
            assert verify_reservation_payload(raw_example, {'payload_sha256': sha(raw_example)}, raw_manifest)['kind'] == 'saved_file_bytes'
            assert verify_reservation_payload(raw_example, {'payload_sha256': sha(compact_example)}, canonical_manifest)['kind'] == 'canonical_json'
            negative = [(raw_manifest, sha(compact_example)), (canonical_manifest, sha(raw_example)),
                        ({'snapshot': {'version': 'unknown-writer'}}, sha(raw_example)),
                        ({'version': 'unknown-writer', 'snapshot': {'version': 's62-standalone-live-v1'}}, sha(raw_example))]
            for bad_manifest, bad_hash in negative:
                try: verify_reservation_payload(raw_example, {'payload_sha256': bad_hash}, bad_manifest)
                except (AssertionError, ValueError): pass
                else: raise AssertionError('Unknown version or mismatched typed hash accepted')
            observed_s62 = next(r for r in inspected.records if r['source'].startswith('work/s62-runs/'))
            observed_s94 = records['work/s94-runs/245b0cda-5396-4cb1-8261-c32848f74592/events/0001']
            assert observed_s62['reservation_payload_hash_contract']['kind'] == 'saved_file_bytes'
            assert observed_s94['reservation_payload_hash_contract']['kind'] == 'canonical_json'
            assert observed_s94['file_payload_sha256'] == 'b52ba59c90f004a1cfcc576e070b14e4885e13ff2d10c99cef14cdd3ef067a82'
            assert observed_s94['canonical_payload_sha256'] == '546e8381afaafb6e61e1aef54e4356530f335c8f531574268fcb70b87b50e85a'
            products['summary']['typed_reservation_hashes'] = dict(Counter(r['reservation_payload_hash_contract']['kind']
                for r in inspected.records if r.get('reservation_payload_hash_contract')))
            products['summary']['negative_hash_and_version_cases_rejected'] = 4
            check('typed_hash_contracts_negative_versions_and_role_semantics')
            assert len(records) == len(inspected.records), 'Duplicate representation IDs'
            assert all(r['excluded_for_future_dispatch'] and not r['real_send_eligible'] for r in inspected.records)
            assert a['record_id'] in products['exclusions']['duplicate_links']['file_payload_sha256'][a['file_payload_sha256']]
            assert b['record_id'] in products['exclusions']['duplicate_links']['file_payload_sha256'][a['file_payload_sha256']]
            assert all(not r['real_send_eligible'] for r in inspected.skips)
            check('states_and_duplicate_linking')
            assert products['summary']['project_history_complete'] is False and products['exclusions']['real_send_eligible'] is False
            assert all(v['project_history_complete'] is False and v['runtime_adopted'] is False for v in products.values())
            assert products['exclusions']['uninspected_workspace_scope'] and all(r['unresolved'] for r in inspected.records)
            assert not any((accepted.op._PRODUCTION_OPERATORS, accepted.op._PRODUCTION_TRANSPORTS,
                accepted.op._SYNTHETIC_OPERATORS, accepted.op._RUNNING, accepted.op.owned._APPLICATION_INSTALLATIONS,
                accepted.op.owned._ISOLATED_INSTALLATIONS))
            check('incomplete_scope_fails_closed')
            def safe(value):
                if isinstance(value, dict):
                    assert not set(value) & {'Authorization', 'x-goog-api-key', 'api_key', 'raw_hex', 'body_base64', 'headers', 'messages', 'text', 'content'}
                    for v in value.values(): safe(v)
                elif isinstance(value, list):
                    for v in value: safe(v)
            safe(products)
            check('no_secret_or_raw_header_exports')
            preservation = accepted.preservation(); budget = accepted.op.owned.baseline.current_snapshot()
            assert preservation == before and budget['actual_ledger_file_sha256'] == ledger_map
            assert budget['cost']['estimated_reserved_total_usd'] == '39.923258' and budget['cost']['remaining_usd'] == '10.076742'
            assert all(sha((ROOT / n).read_bytes()) == h for n, h in proof['artifact_sha256'].items())
            assert sha(PROFILE.read_bytes()) == PROFILE_SHA
            check('preservation_and_current_budget')
            assert all(sha(canonical(v)) == sha(canonical(json.loads(canonical(v)))) for v in products.values())
            assert not any(ignored_sql.values()) and sql_count == 24 and scorer.call_count == 0 and not violations
            denied_counts = {n: m.call_count for n, m in denied.items()}
            assert not any(denied_counts.values())
            assert not any(any(x in name for x in ('m3_import_compatibility_v1', 'local_producer_witness',
                'closed_outcome_report', 'direct_operator_v7', 'profile_shared_operator_v1')) for name in sys.modules)
            active[0] = False
            check('deterministic_artifact_consistency_and_no_side_effects')
    except BaseException as exc:
        active[0] = False
        error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
        log.append({'status': 'failed', 'error': error})
    finally:
        active[0] = False
        if 'denied' in locals(): denied_counts = {n: m.call_count for n, m in denied.items()}
        if 'import_denied' in locals(): import_counts = {n: m.call_count for n, m in import_denied.items()}
        if 'scorer' in locals(): score_count = scorer.call_count
    outputs = {}
    if error is None:
        for name, value in products.items():
            path = corrected_emit('_' + name + '.json', value); outputs[str(path.relative_to(ROOT))] = sha(path.read_bytes())
    else:
        # Partial rows never masquerade as the requested certified registers.
        path = corrected_emit('_failed_partial.json', {'status': 'STOPPED_INCOMPLETE', 'error': error,
            'sources_bound_before_failure': inspected.sources if inspected else [],
            'record_count_before_failure': len(inspected.records) if inspected else 0,
            'partial_record_identities_not_certified': [{k: r[k] for k in ('record_id', 'source', 'identity', 'original_state',
                'file_payload_sha256', 'canonical_payload_sha256', 'reservation_payload_hash_contract', 'real_send_eligible') if k in r}
                for r in inspected.records] if inspected else [],
            'project_history_complete': False, 'runtime_adopted': False})
        outputs[str(path.relative_to(ROOT))] = sha(path.read_bytes())
    log_path = corrected_emit('_verification_log.json', {'events': log, 'checks_unrun': plan['checks'][len(passed):],
        'main_forbidden_callbacks_observed': bool(denied_counts), 'main_forbidden_callbacks': denied_counts,
        'import_forbidden_callbacks': import_counts, 'scoring_callback_count': score_count,
        'immutable_sql_connections': sql_count, 'audit_violations': violations})
    outputs[str(log_path.relative_to(ROOT))] = sha(log_path.read_bytes())
    receipt = {'native_turn': plan['native_turn'], 'passed': error is None, 'checks_planned': plan['checks'],
        'checks_passed': passed, 'checks_unrun': plan['checks'][len(passed):], 'error': error,
        'status': 'COMPLETED_FINITE_INSPECTION_PROJECT_HISTORY_EXPLICITLY_INCOMPLETE' if error is None else 'STOPPED_FIRST_MATERIAL_FAILURE',
        'artifact_sha256': outputs, 'source_sha256': sha(Path(__file__).read_bytes()),
        'plan_sha256': sha(CORRECTION_PLAN.read_bytes()), 'selection_sha256': sha(Path(str(PREFIX) + '_selection.json').read_bytes()),
        'failed_source_history_sha256': FAILED_HISTORY_SHA, 'old_failure_not_relabelled': True,
        'prior_lookup_failure_archive_sha256': LOOKUP_HISTORY_SHA,
        'preservation': preservation, 'actual_budget': budget, 'seconds': time.monotonic() - begun,
        'immutable_sql_connections': sql_count, 'read_open_events': reads, 'forbidden_callbacks': denied_counts,
        'audit_violations': violations, 'new_calls': 0, 'new_lifecycles': 0,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'project_history_complete': False, 'runtime_adopted': False, 'automatic_successor': False}
    out = corrected_emit('_verified.json' if error is None else '_failed.json', receipt)
    print(json.dumps({'receipt': str(out.relative_to(ROOT)), 'sha256': sha(out.read_bytes()),
        'passed': error is None, 'checks_passed': len(passed), 'error': error,
        'summary': products.get('summary') if error is None else None}, ensure_ascii=False), flush=True)
    if error: raise SystemExit(1)


if __name__ == '__main__':
    if sys.argv[1:] == ['prepare']: prepare()
    elif sys.argv[1:] == ['verify']: verify()
    else: raise SystemExit('prepare | verify (frozen selection only; no discovery or selection rewrite)')
