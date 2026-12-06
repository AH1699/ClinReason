"""Read-only recovery proof and a TEMPORARY-LEDGER-ONLY protocol prototype.

No HTTP client, credential reader, live admission or dispatch entrypoint exists
here. claim_once() simulates the durable barrier BEFORE a possible future send;
it does not send. The closed unit, original identities and production ledger are
never reopened or written. A future executor must integrate this tested protocol.
"""
from contextlib import closing
from collections import Counter
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path
import sqlite3
import tempfile

from . import capture_import as imported, forward_mock as forward, runner
from .budget import Ledger, ALLOCATIONS, CAP, dollars, encoded, require, safe, sha, ticks

CLOSED = 'work/partner-beta-v1/reference-002-forward-live-v1'
CLOSEOUT = 'data/audit/partner_beta_five_live_closeout_v1.json'
CLOSEOUT_HASH = '22c405ce4a2bda054e6b6a29db7567ba6f55d1a552f4e423505273bcd262c461'
AUTHORITY = 'data/audit/partner_beta_recovery_authority_v1.json'
LEDGER = 'work/partner-beta-v1/budget.sqlite'
UNIT_ID = '96ef12e7-d3f7-48ec-a046-3872a32c79a4'
AMOUNTS = ('3.000000', '5.000000', '2.000000', '3.000000', '5.000000')
BUCKETS = ('reference', 'contingency', 'contingency', 'reference', 'calibration')
MODE = 'offline-recovery-protocol-v1'


def tree(folder):
    files = {}
    for path in sorted(folder.rglob('*')):
        require(not path.is_symlink(), 'Symlink in protected tree')
        if path.is_file(): files[str(path.relative_to(folder))] = runner.digest(safe(path))
    return {'files': len(files), 'sha256': sha(files)}


def attempt_id(logical_id):
    """Stable across plan versions/workers: never mint a fresh key for a retry."""
    require(logical_id != imported.REQUEST, 'Completed initial request is excluded')
    return sha({'recovery_of_closed_unit': UNIT_ID, 'original_request_id': logical_id})


def verify_never_dispatched(manifest, terminal, accounting):
    meta = accounting['meta']; entries = {r['id']: r for r in accounting['requests']}
    require(manifest['unit_id'] == UNIT_ID and manifest['fixture_only'] is False
            and terminal['unit_id'] == UNIT_ID
            and terminal['status'] == 'execution_approval_rejected_known_not_started', 'Wrong terminal/unit')
    require(meta['five_live_unit_v1'] == {'unit_id': UNIT_ID,
            'manifest_sha256': hashlib.sha256((encoded(manifest) + '\n').encode()).hexdigest(),
            'closed': True}, 'Closed state changed')
    require(meta['cap'] == CAP and meta['allocations'] == ALLOCATIONS
            and meta['simulation'] is False and meta['paid_admission'] is False
            and not meta['halted'] and meta['baseline']['reconciled'], 'Budget/admission changed')
    old = entries[imported.REQUEST]
    require(old['state'] == 'unknown' and old['bound'] == ticks('5')
            and old['actual'] is None, 'Do not release completed-call liability')
    require(len(manifest['rows']) == 5, 'Wrong scope')
    jobs = []
    for i, row in enumerate(manifest['rows'], 1):
        rid = forward.identity(row); events = [e for e in accounting['events'] if e['request_id'] == rid]
        require([e['action'] for e in events] == ['five_unit_planning_reserved',
                'five_closed_known_never_dispatched'], 'Attempted, bound, ambiguous or unexpected event')
        require(all(json.loads(e['details'])['unit_id'] == UNIT_ID for e in events), 'Wrong event provenance')
        require(json.loads(events[-1]['details'])['reason'] == terminal['status'], 'Wrong closure reason')
        item = entries[rid]
        require(item['state'] == 'settled' and item['actual'] == 0
                and item['bound'] == ticks(AMOUNTS[i - 1]) and item['bucket'] == BUCKETS[i - 1], 'Not a proven unsent zero closure')
        previous = json.loads(item['evidence'])
        ph = manifest['initial_payloads'].get(str(i))
        require(item['payload_hash'] == (ph or sha({'pending_real_update_for': rid}))
                and previous['payload_pending'] == (i > 3), 'Original payload binding changed')
        aid = attempt_id(rid)
        require(aid not in entries, 'Recovery identity already exists; no re-admission')
        jobs.append({'index': i, 'logical_request_id': rid, 'recovery_attempt_id': aid,
                     'job_id': row['id'], 'model': row['model'], 'stage': row['stage'],
                     'bucket': BUCKETS[i - 1], 'planning_commitment_usd': AMOUNTS[i - 1],
                     'payload_sha256': ph, 'payload_pending': i > 3,
                     'never_dispatched': True, 'closed_at_zero': True})
    return jobs


def inspect(root=runner.ROOT):
    """Read saved local evidence only. Source proof fails closed on ANY drift."""
    root = Path(root).absolute(); before = runner.digest(safe(root / LEDGER))
    require(runner.digest(safe(root / CLOSEOUT)) == CLOSEOUT_HASH, 'Closeout anchor changed')
    closeout = runner.read(root / CLOSEOUT)
    for name, expected in closeout['artifact_sha256'].items():
        require(runner.digest(safe(root / name)) == expected, 'Closed artifact changed: ' + name)
    require(tree(root / CLOSED) == closeout['run_tree'], 'Closed journal changed or contains partial/extra files')
    require(not list((root / CLOSED / 'jobs').iterdir()), 'Job evidence exists; never infer unsent')
    m = runner.read(root / CLOSED / 'manifest.json')
    require(runner.digest(root / CLOSED / 'manifest.json') == closeout['manifest_sha256']
            == runner.read(root / CLOSED / 'freeze.json')['manifest_sha256'], 'Manifest drift')
    for name, expected in m['source_sha256'].items():
        require(runner.digest(safe(root / name)) == expected, 'Frozen source changed: ' + name)
    original, bundle, history, rows, _ = forward.source(root)
    require(m['rows'] == rows and sha(history) == m['imported_history_sha256'], 'Imported source changed')
    account = imported.accounting(root)
    jobs = verify_never_dispatched(m, runner.read(root / CLOSED / 'terminal.json'), account)
    require(account['ledger_sha256'] == before == closeout['accounting']['final_ledger_sha256'],
            'Ledger moved since closeout; reconcile before recovery')
    require(account['meta']['baseline']['approval_at'] == '2026-11-06T01:24:33Z', 'Do not reset budget boundary')
    require([e for e in account['events'] if e['request_id'] == imported.REQUEST]
            == closeout['original_request_events_unchanged'], 'Original dispatch events changed')
    for i in (1, 2, 3):
        require(sha(imported.context_for(i, root)['context']['payload']) == jobs[i - 1]['payload_sha256'], 'Payload drift')
    require(tree(root / imported.OVERLAY) == closeout['import_tree'], 'Import changed')
    require(tree(root / forward.DIRECTORY) == closeout['mock_tree'], 'Prior mock changed')
    authority = runner.read(root / AUTHORITY)
    require(authority['aggregate_cap_usd'] == '50.000000'
            and authority['phase'] == 'offline_recovery_only'
            and authority['cc_may_coordinate'] is True, 'Wrong current scope')
    balances = imported.budget_view(account)
    require(balances['open_commitments_usd'] == '5.000000' and balances['remaining_usd'] == '45.000000', 'Reconcile new liabilities')
    require(runner.digest(root / LEDGER) == before, 'Concurrent ledger change')
    return {'version': MODE, 'offline_only': True, 'new_provider_requests': 0,
        'credential_reads': 0, 'live_executor_implemented': False, 'paid_ready': False,
        'closed_unit_id': UNIT_ID, 'closeout_sha256': CLOSEOUT_HASH,
        'closed_tree': tree(root / CLOSED), 'ledger_sha256': before,
        'consumed_initial_request_id': imported.REQUEST, 'jobs': jobs,
        'budget': balances, 'proposed_new_reservation_usd': '18.000000',
        'proposed_aggregate_commitment_usd': '23.000000', 'proposed_available_usd': '27.000000',
        'protected_partner_headroom_usd': '25.000000',
        'estimate_status': 'cached practical planning; refresh before any live admission; not an enforced billing maximum',
        'preserved_source_files': len(m['source_sha256']), 'original_history_preserved': True,
        'authorization_sha256': runner.digest(root / AUTHORITY),
        'remaining_gates': ['Integrate a scoped live executor with the verified unique-claim and aggregate-ledger protocol.',
            'Refresh price evidence and validate cost exposure against the unchanged no-overrun USD50 authority.',
            'Recheck exact closed evidence and ledger under the live transaction before reserving.',
            'Bind final two payloads only to the accepted real update after inspection; never use fixture answers.']}


class Rehearsal:
    """Disposable SQLite clone only. Simulates budget/claim/crash state, not APIs.

    Append-only linkage retains all six original request rows and their events.
    New accounting rows use deterministic ATTEMPT ids, while the unique claims
    table keys the ORIGINAL logical id. Standard Ledger totals see the new rows.
    No alternate identity can bypass a logical claim. The prototype is not a
    live transport: simulation is enforced at every mutating entrypoint.
    """
    def __init__(self, directory, plan):
        self.path = Path(directory).resolve() / 'simulation-budget.sqlite'
        require(self.path.name == 'simulation-budget.sqlite'
                and self.path.is_relative_to(Path(tempfile.gettempdir()).resolve())
                and not self.path.is_relative_to(runner.ROOT), 'Temporary simulation path required')
        self.ledger = Ledger(self.path)
        self.plan = plan
        require(plan['offline_only'] is True and len(plan['jobs']) == 5, 'Wrong rehearsal plan')

    @classmethod
    def clone(cls, directory, plan, root=runner.ROOT):
        directory = Path(directory).resolve()
        require(directory.is_relative_to(Path(tempfile.gettempdir()).resolve())
                and not directory.is_relative_to(runner.ROOT), 'No production clone destination')
        directory.mkdir(exist_ok=True)
        target = directory / 'simulation-budget.sqlite'
        require(not target.exists(), 'Never replace a rehearsal')
        source = safe(Path(root).absolute() / LEDGER)
        require(runner.digest(source) == plan['ledger_sha256'], 'Stale plan; no clone')
        with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as src:
            with closing(sqlite3.connect(target)) as dst:
                src.backup(dst)
                dst.execute("UPDATE meta SET value='true' WHERE key='simulation'")
                dst.execute('INSERT INTO meta VALUES (?,?)', ('offline_recovery_fixture', encoded(plan)))
                dst.row_factory = sqlite3.Row
                origin = {'requests': [dict(r) for r in dst.execute('SELECT * FROM requests ORDER BY id')],
                          'events': [dict(r) for r in dst.execute('SELECT * FROM events ORDER BY seq')]}
                dst.execute('INSERT INTO meta VALUES (?,?)', ('offline_recovery_origin', encoded(origin)))
                dst.commit()
        return cls(directory, plan)

    def _guard(self, db):
        m = self.ledger.meta(db)
        require(m['simulation'] is True and m.get('offline_recovery_fixture') == self.plan,
                'Fixture marker mismatch; production mutation forbidden')
        require(not m['halted'] and m['cap'] == CAP and m['allocations'] == ALLOCATIONS
                and m['paid_admission'] is False and m['five_live_unit_v1']['closed'] is True,
                'Wrong budget/closed state')
        origin = m['offline_recovery_origin']
        for r in origin['requests']:
            current = db.execute('SELECT * FROM requests WHERE id=?', (r['id'],)).fetchone()
            require(current is not None and dict(current) == r, 'Original request/liability changed')
        for event in origin['events']:
            current = db.execute('SELECT * FROM events WHERE seq=?', (event['seq'],)).fetchone()
            require(current is not None and dict(current) == event, 'Original audit event changed')
        return m

    def admit(self, *, expires_at):
        require(datetime.now(timezone.utc) < datetime.fromisoformat(expires_at), 'Expired fixture policy')
        with self.ledger.transaction() as db:
            m = self._guard(db)
            require('recovery_fixture_admitted' not in m, 'Single admission only')
            original = {'meta': {**m, 'simulation': False},
                        'requests': [dict(x) for x in db.execute('SELECT * FROM requests')],
                        'events': [dict(x) for x in db.execute('SELECT * FROM events ORDER BY seq')]}
            # Same evidence test under the write transaction (no time-of-check gap).
            manifest = runner.read(runner.ROOT / CLOSED / 'manifest.json')
            terminal = runner.read(runner.ROOT / CLOSED / 'terminal.json')
            require(verify_never_dispatched(manifest, terminal, original) == self.plan['jobs'], 'Plan changed')
            added = Counter()
            for j in self.plan['jobs']: added[j['bucket']] += ticks(j['planning_commitment_usd'])
            used = self.ledger.totals(db)
            total = sum(used.values()) + ticks(m['baseline'].get('ambiguous_liability_usd', '0')) + sum(added.values())
            require(total <= CAP and CAP - total >= ticks('25'), 'Aggregate cap or partner headroom')
            require(all(used[b] + added[b] <= ALLOCATIONS[b] for b in ALLOCATIONS), 'Allocation exceeded')
            db.execute('CREATE TABLE recovery_claims(logical_id TEXT PRIMARY KEY, attempt_id TEXT UNIQUE NOT NULL, position INTEGER UNIQUE NOT NULL, state TEXT NOT NULL, payload_hash TEXT, result_hash TEXT)')
            for j in self.plan['jobs']:
                aid = attempt_id(j['logical_request_id'])
                require(aid == j['recovery_attempt_id'], 'Cannot remint identities')
                db.execute('INSERT INTO recovery_claims VALUES (?,?,?,?,?,NULL)',
                    (j['logical_request_id'], aid, j['index'], 'reserved', j['payload_sha256']))
                quote = {'simulation': True, 'recovery_of': j['logical_request_id'], 'expires_at': expires_at}
                db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',
                    (aid, j['bucket'], j['payload_sha256'] or sha({'pending_real_update_for': j['logical_request_id']}),
                     ticks(j['planning_commitment_usd']), 'reserved', None, encoded(quote)))
                self.ledger.event(db, aid, 'offline_recovery_reserved', quote)
            db.execute('INSERT INTO meta VALUES (?,?)', ('recovery_fixture_admitted', encoded({'expires_at': expires_at})))
        return self.ledger.snapshot()

    def claim_once(self, logical_id, payload_hash):
        require(logical_id != imported.REQUEST, 'Completed initial request is excluded')
        require(isinstance(payload_hash, str) and len(payload_hash) == 64, 'Missing exact payload')
        with self.ledger.transaction() as db:
            m = self._guard(db)
            require(not m.get('recovery_fixture_stopped'), 'Uncertain attempt; no automatic continuation')
            require(datetime.now(timezone.utc) < datetime.fromisoformat(m['recovery_fixture_admitted']['expires_at']), 'Expired before claim')
            used = self.ledger.totals(db)
            require(sum(used.values()) + ticks(m['baseline'].get('ambiguous_liability_usd', '0')) <= CAP, 'Aggregate cap changed')
            r = db.execute('SELECT * FROM recovery_claims WHERE logical_id=?', (logical_id,)).fetchone()
            require(r is not None and r['state'] == 'reserved', 'Unknown/consumed logical request; no retry')
            pending = db.execute("SELECT * FROM recovery_claims WHERE state NOT IN ('accepted','rejected','skipped') ORDER BY position LIMIT 1").fetchone()
            require(pending['logical_id'] == logical_id, 'Original order or unfinished prior claim')
            if r['position'] > 3:
                update = db.execute('SELECT * FROM recovery_claims WHERE position=3').fetchone()
                require(update['state'] == 'accepted' and m.get('recovery_update_review') == update['result_hash'], 'Accepted inspected update required')
            require(r['payload_hash'] in (None, payload_hash), 'Prepared payload changed')
            db.execute("UPDATE recovery_claims SET state='claimed',payload_hash=? WHERE logical_id=?", (payload_hash, logical_id))
            db.execute("UPDATE requests SET state='dispatched',payload_hash=? WHERE id=?", (payload_hash, r['attempt_id']))
            self.ledger.event(db, r['attempt_id'], 'offline_dispatch_barrier', {'logical_id': logical_id, 'payload_hash': payload_hash})
            return r['attempt_id']  # NO NETWORK; durable barrier only.

    def record_fixture_result(self, logical_id, status, *, result_hash=None):
        require(status in ('accepted', 'rejected', 'unknown'), 'Fixture result status')
        if status == 'accepted': require(isinstance(result_hash, str) and len(result_hash) == 64, 'Result hash required')
        with self.ledger.transaction() as db:
            self._guard(db)
            r = db.execute('SELECT * FROM recovery_claims WHERE logical_id=?', (logical_id,)).fetchone()
            require(r is not None and r['state'] == 'claimed', 'No overwrite/replay of outcome')
            db.execute('UPDATE recovery_claims SET state=?,result_hash=? WHERE logical_id=?', (status, result_hash, logical_id))
            db.execute("UPDATE requests SET state='unknown' WHERE id=?", (r['attempt_id'],))
            self.ledger.event(db, r['attempt_id'], 'offline_fixture_result', {'status': status})
            if status == 'unknown':
                db.execute('INSERT INTO meta VALUES (?,?)', ('recovery_fixture_stopped', 'true'))
            if r['position'] == 3 and status == 'rejected':
                for dep in db.execute('SELECT * FROM recovery_claims WHERE position>3').fetchall():
                    require(dep['state'] == 'reserved', 'Dependent was already attempted')
                    db.execute("UPDATE recovery_claims SET state='skipped' WHERE logical_id=?", (dep['logical_id'],))
                    db.execute("UPDATE requests SET state='settled',actual=0 WHERE id=?", (dep['attempt_id'],))
                    self.ledger.event(db, dep['attempt_id'], 'offline_dependency_skip_never_sent', {})

    def inspect_fixture_update(self, result_hash):
        with self.ledger.transaction() as db:
            self._guard(db)
            r = db.execute('SELECT * FROM recovery_claims WHERE position=3').fetchone()
            require(r['state'] == 'accepted' and r['result_hash'] == result_hash, 'Wrong update review hash')
            db.execute('INSERT INTO meta VALUES (?,?)', ('recovery_update_review', encoded(result_hash)))
