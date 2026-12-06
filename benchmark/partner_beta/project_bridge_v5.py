"""Concrete project coordinator joined to the established controller/codecs.

Only isolated installation is presently available. The coordinator—not the
legacy operational mirror—owns shared project exposure and request identities.
No production installation, network transport or credential authority is added.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import tempfile
from urllib.parse import urlparse, unquote
from unittest.mock import patch

from . import canonical_runtime_v3 as old
from . import project_store_v5 as coordinator

p, g, proven = old.p, old.g, old.proven
atomic = old.audit.atomic
SELF = 'benchmark/partner_beta/project_bridge_v5.py'
RECEIPT = 'data/audit/canonical_runtime_v3_verified.json'
RECEIPT_SHA = '82ab0a515b1922d4bc5941469a2d116f201eea7cf6e32e8a975bf4eb82201c08'
FAILURE = 'data/audit/canonical_runtime_v4_failure_closeout.json'
FAILURE_SHA = '459fafacc7afab0096dd5876f574e88c2ecf1b8659b2c3eaee20868e2e630096'
ACCOUNTS = old.audit.ACCOUNTS
PROJECT_ID = 'isolated-canonical-project-v5'
ENVELOPES = {'project-v5-neutral': '2.000000', 'project-v5-unknown': '2.000000'}
CURRENT = {}
current_snapshot = old.audit.current_snapshot
historical_snapshot = old.audit.historical_snapshot
verify_current = old.audit.verify_current
deny_live = old.audit.deny_live
request_contract = old.audit.request_contract
outcomes = old.audit.outcomes
saved_storage = old.audit.saved_storage


def history():
    before = old.audit.history()
    p.require(p.digest(p.ROOT / RECEIPT) == RECEIPT_SHA, 'Canonical v3 receipt changed')
    p.require(p.digest(p.ROOT / FAILURE) == FAILURE_SHA, 'Sealed v4 failure changed')
    files = {**before['files'], **p.read(p.ROOT / RECEIPT)['artifact_sha256'], RECEIPT: RECEIPT_SHA,
             **p.read(p.ROOT / FAILURE)['artifact_sha256'], FAILURE: FAILURE_SHA}
    p.require(all(p.digest(p.ROOT / name) == sha for name, sha in files.items()), 'Inherited history changed')
    return {**before, 'files': files}


def reader_sources():
    p.require(p.digest(p.ROOT / RECEIPT) == RECEIPT_SHA, 'Canonical v3 receipt changed')
    p.require(p.digest(p.ROOT / FAILURE) == FAILURE_SHA, 'Sealed v4 failure changed')
    return old.audit.reader_sources()


def project():
    # Exact application-owned catalog lookup; no caller path or budget grant.
    return coordinator.ProjectResolver().resolve(PROJECT_ID)


def unit_envelope(name):
    p.require(name in ENVELOPES, 'No declared isolated benchmark unit')
    return ENVELOPES[name]


def contract(binding, registration):
    return {'version': coordinator.VERSION, 'project_identity': binding['project_identity'],
        'accounts': deepcopy(ACCOUNTS), 'transport': deepcopy(binding['transport']),
        'producer_sources': deepcopy(binding['producer_sources']), 'producer_binding_sha256': p.sha(binding),
        'history_exclusions_sha256': binding['project_history_sha256'],
        'registration': deepcopy(registration), 'operational_journal_is_mirror_not_extra_liability': True}


def context(runtime):
    value = CURRENT.get(runtime.store.key)
    p.require(value is not None and value['entry']['runtime'] is runtime, 'No exact active project bridge')
    value['store'].guard()
    return value


def reserve_project_then_mirror(store, unit, row, ctx, quote, mirror):
    """The durable project gate is first; a later mirror failure never unclaims.

    The project transaction has independently checked full eligibility. The
    controller mirror still runs its original defenses, in a separate lock scope.
    """
    permit = store.claim_request(unit, row, ctx, quote)
    rid = mirror()
    p.require(rid == permit.request_id, 'Project/mirror identity differs')
    return permit


class ProjectRegistry(old.audit.BoundRegistry):
    def reserve(self, iid, uid, slot, attempt, ctx):
        v = context(self.runtime); record = v['record']; row = record['manifest']['rows'][slot]
        p.require(attempt == 0, 'No retries or linked recovery in this finite unit')
        with self.connection() as db:
            p.require(ctx == self.context(record['manifest'], slot, db), 'Exact ordinary context required before project claim')
        quote = g.operator.p.quote(record['manifest'], row, ctx)
        mirror = super().reserve
        permit = reserve_project_then_mirror(v['store'], v['unit'], row, ctx, quote['maximum_usd'],
                                             lambda: mirror(iid, uid, slot, attempt, ctx))
        rid = permit.request_id
        v['requests'][rid] = permit
        return rid

    def dispatch(self, rid):
        v = context(self.runtime); permit = v['requests'].pop(rid)
        account = v['store'].snapshot()['tables']['requests'][rid]['account']
        send = v['store'].dispatch(permit, account)
        super().dispatch(rid)
        v['sends'][rid] = send

    def complete(self, rid, response, capture):
        row = super().complete(rid, response, capture)
        v = context(self.runtime); v['store'].outcome(v['unit'], row)
        return row

    def uncertain(self, rid, reason, capture=None):
        super().uncertain(rid, reason, capture)
        with self.connection() as db: row = self.get_request(rid, db)
        v = context(self.runtime); v['store'].outcome(v['unit'], row)


@contextmanager
def installed(entry, binding, regdir):
    p.require(not CURRENT, 'Another project bridge is active')
    store = project(); record = g.load_registration(binding['run_id'])
    material = contract(binding, record)
    permit = store.admit_unit(binding['run_id'], material, unit_envelope(binding['run_id']))
    store.start_unit(permit)
    value = {'entry': entry, 'record': record, 'store': store, 'unit': permit, 'requests': {}, 'sends': {}}
    key = entry['runtime'].store.key
    CURRENT[key] = value
    try:
        with old.audit.installed(entry, binding, regdir), patch.object(g.operator, 'Registry', ProjectRegistry):
            yield value
        # Finishing is delayed until canonical closure files have been copied.
        CURRENT['finished:' + binding['run_id']] = value
    finally:
        CURRENT.pop(key, None)


def before_send(entry, descriptor, row, wire):
    original = old.audit.before_send(entry, descriptor, row, wire)
    v = context(entry['runtime']); rid = original['request_id']
    claim = v['store'].consume_send(v['sends'].pop(rid), original['account'], wire)
    p.require(claim['payload_sha256'] == p.sha(row_context(entry['runtime'].path, rid)['payload']),
              'Wire/project payload differs')
    return original


def row_context(path, rid):
    with g.archive._readonly(path) as db:
        return json.loads(db.execute('SELECT data FROM requests WHERE id=?', (rid,)).fetchone()[0])['context']


def finish_project_unit(binding, folder):
    v = CURRENT.pop('finished:' + binding['run_id'])
    p.require(not v['requests'] and not v['sends'], 'Unconsumed bridge permits; no final report')
    v['store'].finish_unit(v['unit'], p.digest(folder / 'closure.json'))
    proven.write_new(folder / 'project-snapshot.json', v['store'].snapshot())


def saved_project(binding, registration, folder, events):
    snapshot = p.read(folder / 'project-snapshot.json')
    accounting = coordinator.ProjectStore.validate_snapshot(snapshot)
    p.require(accounting == snapshot['accounting'], 'Project snapshot arithmetic changed')
    meta = snapshot['metadata']; unit = snapshot['tables']['units'][binding['run_id']]
    expected = contract(binding, registration)
    p.require(meta['project_id'] == PROJECT_ID and meta['installation_id'] == binding['project_identity'] and
              meta['source_sha256'] == binding['producer_sources'] and unit['contract'] == expected and
              unit['state'] in ('closed', 'closed_uncertain') and unit['result_sha256'] == p.digest(folder / 'closure.json'),
              'Project closure/producer/account binding differs')
    own = {rid: value for rid, value in snapshot['tables']['requests'].items() if value['unit'] == binding['run_id']}
    with g.archive._readonly(folder / 'archive/execution.sqlite') as db:
        rows = [json.loads(r[0]) for r in db.execute('SELECT data FROM requests ORDER BY rowid')]
    p.require(set(own) == {r['id'] for r in rows} and len(events) == len(rows), 'Project and operational mirror differ')
    by_job = {event['job_id']: event for event in events}
    for row in rows:
        claim = own[row['id']]
        p.require(claim['outcome_sha256'] == p.sha(row) and claim['capture_sha256'] == p.sha(row['capture']) and
                  claim['state'] == row['state'] and claim['exposure'] == row['exposure'] and
                  claim['context_sha256'] == p.sha(row['context']) and claim.get('send_consumed') is True and
                  claim['wire_sha256'] == p.sha(by_job[row['job_id']]['wire']), 'Project request/outcome/wire mismatch')
    return {'version': coordinator.VERSION, 'accounting': accounting, 'unit_id': binding['run_id'],
        'unit_state': unit['state'], 'contract_sha256': p.sha(expected), 'request_count': len(own),
        'snapshot_sha256': p.digest(folder / 'project-snapshot.json'), 'historical_snapshot_not_current_headroom': True,
        'concrete_store_used': True, 'actual_project_activated': False, 'new_real_reservation_usd': '0.000000'}


@contextmanager
def offline(archive=None, writing=False):
    """Deny all network/settings; permit the exact installed coordinator only.

    The inherited temporary operational and immutable archive boundaries remain
    unchanged. No actual ledger path, generic caller directory or work tree is
    granted SQLite access.
    """
    counters = {'network_or_credentials': 0, 'private_fixture_sql': 0, 'readonly_archive_sql': 0, 'project_sql': 0}
    connect = sqlite3.connect
    def deny(*args, **kwargs):
        counters['network_or_credentials'] += 1
        raise AssertionError('No network/settings allowed in concrete-store acceptance')
    def sql(database, *args, **kwargs):
        raw = str(database); parsed = urlparse(raw)
        file = Path(unquote(parsed.path) if raw.startswith('file:') else raw).absolute()
        p.require(file == file.resolve() and not file.is_symlink(), 'SQL path alias denied')
        immutable = raw.startswith('file:') and parsed.query == 'mode=ro&immutable=1' and kwargs.get('uri') is True
        authority = coordinator._INSTALLATIONS.get(PROJECT_ID)
        if authority is not None and file == authority.directory / 'project.sqlite':
            p.require(writing and not file.is_relative_to(p.ROOT), 'Historical reader cannot resolve a live coordinator')
            counters['project_sql'] += 1
        elif archive is not None and file.parent == archive and file.name in ('admission.sqlite', 'execution.sqlite'):
            p.require(immutable, 'Exported journals are immutable read-only'); counters['readonly_archive_sql'] += 1
        else:
            temp = Path(tempfile.gettempdir()).resolve()
            relative = file.relative_to(temp) if file.is_relative_to(temp) else Path('.')
            private = relative.parts and relative.parts[0].startswith('clinreason-atomic-admission-v1-')
            generic = relative.parts and relative.parts[0].startswith('clinreason-generic-coverage-')
            p.require(writing and not file.is_relative_to(p.ROOT) and (private or (generic and immutable)),
                      'Only newly isolated operational SQL permitted')
            counters['private_fixture_sql'] += 1
        return connect(database, *args, **kwargs)
    with ExitStack() as stack:
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=deny))
        stack.enter_context(patch.object(sqlite3, 'connect', side_effect=sql))
        yield counters
