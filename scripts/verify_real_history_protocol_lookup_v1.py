"""Single bounded protocol-authority correction: archive, preflight and closeout."""
from contextlib import ExitStack
from copy import deepcopy
import ast
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TURN = '01a1c357-0210-7a83-b534-6641b63abfc8'
PREFIX = 'data/audit/real_history_protocol_lookup_v1'
HISTORY = ROOT/'data/audit/real_history_protocol_lookup_v1_prior_sources'
PREVIOUS = 'data/audit/real_history_reconciliation_v1_correction_closeout.json'
PREVIOUS_SHA = '53483e266cfc1185f960d2b38e569f89de6ecce5312c23a28216a67e2b65df1b'
SELECTION = 'data/audit/real_history_reconciliation_v1_selection.json'
SELECTION_SHA = '4476044b66080094bc99ed306a6dd3ad3ee4d07cb8d63c7c8403965d6905c6a3'
READER = 'scripts/real_history_reconciliation_v1.py'
SELF = 'scripts/verify_real_history_protocol_lookup_v1.py'
CONTRAST = 'reports/offline_component_contrasts_v1/verification.json'
CONTRAST_SHA = 'c652d408a77a8bd69005a8d898e3fe21db7a3f2c87dcadbf8b4087c67090fbd4'
CHECKS = ('syntax_and_guarded_import', 'both_failed_archives_preserved',
          'nineteen_authenticated_journal_manifests', 'nineteen_protocol_freezes_eighty_three_writer_bindings',
          'inherited_s62_pins', 'declared_negative_authority_cases', 'no_side_effects_and_preservation')


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_bytes())
def write(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')


def archive():
    assert sha(ROOT/PREVIOUS) == PREVIOUS_SHA and not HISTORY.exists()
    previous = read(ROOT/PREVIOUS)
    pins = {**previous['artifact_sha256'], PREVIOUS: PREVIOUS_SHA}
    # Preserve the later additive status as well; no evidence is relabelled.
    status = 'CURRENT_STATUS_REAL_HISTORY_CORRECTION.md'
    pins[status] = sha(ROOT/status)
    old_mapping = 'data/audit/real_history_reconciliation_v1_failed_sources/manifest.json'
    assert sha(ROOT/old_mapping) == 'd261f0adb56c10ae1abb2ffdf3da451bed9e66fb1bd5662abb83cd76df67fbcc'
    for row in read(ROOT/old_mapping)['entries']:
        assert sha(ROOT/row['archived']) == row['sha256']
    assert all(sha(ROOT/n) == h for n, h in pins.items())
    HISTORY.mkdir(); entries = []
    for name, h in sorted(pins.items()):
        target = HISTORY/name; target.parent.mkdir(parents=True, exist_ok=True)
        with (ROOT/name).open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        assert sha(target) == sha(ROOT/name) == h
        entries.append({'original': name, 'archived': str(target.relative_to(ROOT)), 'sha256': h})
    write(HISTORY/'manifest.json', {'native_turn': TURN, 'previous_closeout_sha256': PREVIOUS_SHA,
          'entries': entries, 'earlier_twelve_copy_archive_unchanged': True,
          'prior_attempt_consumed_and_failed': True, 'failure_not_relabelled': True})
    print(json.dumps({'copies': len(entries), 'mapping_sha256': sha(HISTORY/'manifest.json')}))


def preserved_prior():
    mapping = read(HISTORY/'manifest.json')
    for row in mapping['entries']:
        assert sha(ROOT/row['archived']) == row['sha256']
        if row['original'] != READER:
            assert sha(ROOT/row['original']) == row['sha256']
    assert sha(ROOT/PREVIOUS) == PREVIOUS_SHA and sha(ROOT/CONTRAST) == CONTRAST_SHA
    contrast = read(ROOT/CONTRAST)
    for name, h in {**contrast['source_sha256'], **contrast['artifacts_sha256']}.items():
        assert sha(ROOT/name) == h
    for row in read(ROOT/'data/audit/real_history_reconciliation_v1_failed_sources/manifest.json')['entries']:
        assert sha(ROOT/row['archived']) == row['sha256']
    return {'copies': len(mapping['entries']), 'mapping_sha256': sha(HISTORY/'manifest.json'),
            'contrast_receipt_sha256': CONTRAST_SHA, 'earlier_failed_copies': 12}


def prepare():
    old_plan = read(ROOT/'data/audit/real_history_reconciliation_v1_correction_plan.json')
    plan = {**old_plan, 'native_turn': TURN, 'scope': 'one protocol-freeze authority lookup correction only',
            'preflight_checks': CHECKS, 'preflight_contracts': 19, 'preflight_writer_bindings': 83,
            'negative_cases': 176, 'prior_archive_sha256': sha(HISTORY/'manifest.json'),
            'lookup_selection': 'fixed journal/version/window to exact freeze path; never search by matching hash'}
    write(ROOT/(PREFIX+'_plan.json'), plan)
    write(ROOT/(PREFIX+'_preflight_intent.json'), {'native_turn': TURN, 'invocations': 1,
          'sources': {n: sha(ROOT/n) for n in (SELF, READER)}, 'selection_sha256': SELECTION_SHA,
          'plan_sha256': sha(ROOT/(PREFIX+'_plan.json')), 'checks': CHECKS,
          'source_boundary': 'same 19 journal manifests plus their fixed protocol freezes and 83 pinned writer bindings; no extraction'})


def preflight():
    intent = read(ROOT/(PREFIX+'_preflight_intent.json'))
    assert all(sha(ROOT/n) == h for n, h in intent['sources'].items())
    assert not (ROOT/(PREFIX+'_preflight_started.json')).exists()
    write(ROOT/(PREFIX+'_preflight_started.json'), {'native_turn': TURN, 'no_retry': True,
          'intent_sha256': sha(ROOT/(PREFIX+'_preflight_intent.json'))})
    passed, log, violations = [], [], []; active = [False]; mocks = {}; error = None
    closure, negative, prior = [], [], None
    started = time.monotonic()
    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            path, mode, flags = str(args[0]), args[1] or '', args[2]
            if any(x in path for x in ('/.env', '/.codex/', '/.aws/', '/xi_an', 'credentials')) or \
               any(x in mode for x in 'wax+') or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                violations.append({'event': event, 'path': path}); raise AssertionError('Preflight forbidden I/O')
        if event in ('subprocess.Popen', 'os.system', 'socket.connect', 'socket.bind', 'os.mkdir', 'os.remove', 'os.rename'):
            violations.append({'event': event}); raise AssertionError('Preflight side effect')
    def check(name):
        assert name == CHECKS[len(passed)]
        passed.append(name); print('PASS '+name, flush=True)
    sys.addaudithook(audit)
    try:
        active[0] = True
        with ExitStack() as stack:
            mocks = {n: stack.enter_context(patch(n, side_effect=AssertionError('Preflight '+n)))
                     for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
            for name in (SELF, READER): ast.parse((ROOT/name).read_text(), filename=name)
            m = importlib.import_module('scripts.real_history_reconciliation_v1')
            check(CHECKS[0]); prior = preserved_prior(); check(CHECKS[1])
            assert sha(ROOT/SELECTION) == SELECTION_SHA
            selection = read(ROOT/SELECTION); plan = read(ROOT/(PREFIX+'_plan.json'))
            journals = [x for x in selection['sources'] if x['kind'] == 'original_event_journal']
            assert len(journals) == 19 and set(m.PROTOCOL_FREEZES) == {x['path'] for x in journals}
            inspector = m.Inspector({**selection, 'sources': journals}, plan)
            inspector.bind_sources()
            assert all(x['byte_membership_authenticated'] for x in inspector.sources)
            check(CHECKS[2])
            prior_receipt = ROOT/'data/audit/provider_installation_v6_verified.json'
            assert sha(prior_receipt) == '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
            history_pins = read(prior_receipt)['inherited_protected_sha256']
            cases = []
            for source in journals:
                path = source['path']; raw = (ROOT/path/'manifest.json').read_bytes()
                bound = inspector.file_maps[path]['manifest.json']
                spec = m.PROTOCOL_FREEZES[path]; freeze_path = spec['freeze_path']
                freeze_raw = (ROOT/freeze_path).read_bytes()
                manifest = json.loads(raw); contract = m.reservation_hash_contract(manifest)
                writers = {n: (ROOT/n).read_bytes() for n in contract['writer_files']}
                result = m.verify_protocol_authority(path, raw, bound, freeze_path, freeze_raw, writers, history_pins)
                closure.append(result); cases.append((path, raw, bound, freeze_path, freeze_raw, writers))
            assert len(closure) == 19 and sum(len(x['writer_bindings']) for x in closure) == 83
            check(CHECKS[3])
            s62 = next(x for x in closure if x['writer_version'] == 's62-standalone-live-v1')
            assert sum(x['pin_map'] == 's61.files' for x in s62['writer_bindings'].values()) == 2
            check(CHECKS[4])
            # Synthetic mutations of already read bytes. No changed disk fixture or live request.
            for path, raw, bound, freeze_path, freeze_raw, writers in cases:
                mf = json.loads(raw); fr = json.loads(freeze_raw); first = next(iter(writers))
                changes = []
                bad = deepcopy(mf); bad['protocol_sha256'] = '0'*64
                changes.append(('manifest_protocol', m.canonical(bad), bound, freeze_path, freeze_raw, writers, {}))
                changes.append(('wrong_path', raw, bound, freeze_path+'/../wrong', freeze_raw, writers, {}))
                bad = deepcopy(fr); bad['version'] = 'wrong-version'
                changes.append(('freeze_version', raw, bound, freeze_path, m.canonical(bad), writers, {}))
                bad = deepcopy(fr); bad['files'][first] = '0'*64
                changes.append(('writer_pin', raw, bound, freeze_path, m.canonical(bad), writers, {}))
                changes.append(('writer_bytes', raw, bound, freeze_path, freeze_raw, {**writers, first: writers[first]+b'\n# changed'}, {}))
                changes.append(('conflicting_history', raw, bound, freeze_path, freeze_raw, writers, {first: '0'*64}))
                changes.append(('writer_set', raw, bound, freeze_path, freeze_raw, {n:b for n,b in writers.items() if n != first}, {}))
                changes.append(('wrong_manifest_bytes', raw+b' ', bound, freeze_path, freeze_raw, writers, {}))
                changes.append(('duplicate_json_key', raw, bound, freeze_path, b'{"version":1,"version":2}', writers, {}))
                for label, a, b, fp, f, w, hp in changes:
                    try: m.verify_protocol_authority(path, a, b, fp, f, w, hp)
                    except (AssertionError, ValueError): negative.append({'source': path, 'case': label, 'rejected': True})
                    else: raise AssertionError('Negative authority accepted: '+label)
            path, raw, bound, fp, fr, writers = next(x for x in cases if '/s62-runs/' in x[0])
            inherited = 'scripts/standalone_rehearsal_s61.py'
            for label in ('inherited_missing', 'inherited_conflict', 'inherited_duplicate'):
                bad = json.loads(fr)
                if label == 'inherited_missing': del bad['s61']['files'][inherited]
                elif label == 'inherited_conflict': bad['s61']['files'][inherited] = '0'*64
                else: bad['files'][inherited] = bad['s61']['files'][inherited]
                try: m.verify_protocol_authority(path, raw, bound, fp, m.canonical(bad), writers, {})
                except (AssertionError, ValueError): negative.append({'source': path, 'case': label, 'rejected': True})
                else: raise AssertionError('Inherited ambiguity accepted')
            # Explicit wrong journal/version mappings must not fall back to matching bytes.
            for changed_path in (path+'/renamed', 'work/s94-runs/not-declared'):
                try: m.verify_protocol_authority(changed_path, raw, bound, fp, fr, writers, {})
                except (AssertionError, ValueError): negative.append({'source': changed_path, 'case': 'undeclared_source', 'rejected': True})
                else: raise AssertionError('Unknown source accepted')
            assert len(negative) == plan['negative_cases'] == 176
            check(CHECKS[5])
            assert preserved_prior() == prior
            assert all(sha(ROOT/n) == h for n, h in intent['sources'].items())
            assert not violations and not any(x.call_count for x in mocks.values())
            check(CHECKS[6])
    except BaseException as exc:
        error = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally: active[0] = False
    result = {'native_turn': TURN, 'passed': error is None, 'checks_passed': passed,
              'checks_unrun': CHECKS[len(passed):], 'error': error, 'source_sha256': intent['sources'],
              'closure': closure, 'negative_cases': negative, 'preserved_prior': prior,
              'forbidden_callbacks': {n:x.call_count for n,x in mocks.items()}, 'violations': violations,
              'seconds': time.monotonic()-started, 'new_calls': 0, 'runtime_adopted': False,
              'project_history_complete': False, 'no_retry': True}
    output = ROOT/(PREFIX+('_preflight.json' if error is None else '_preflight_failed.json'))
    write(output, result)
    print(json.dumps({'receipt': str(output.relative_to(ROOT)), 'sha256': sha(output),
          'passed': result['passed'], 'checks_passed': len(passed), 'contracts': len(closure),
          'negative_cases': len(negative), 'error': error}))
    if error: raise SystemExit(1)


if __name__ == '__main__':
    {'archive': archive, 'prepare': prepare, 'preflight': preflight}[sys.argv[1]]()
