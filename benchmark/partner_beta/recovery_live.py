"""Versioned, finite recovery executor. Original closed unit is never reopened.

Five stable attempt IDs append to the SAME budget. A permanent UNIQUE logical
claim prevents reminting/retries. Existing HTTPS capture and strict S36 decoders
are reused unchanged; the offline Rehearsal remains temporary-only.
"""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import json
import shutil
import sqlite3
import tempfile
import uuid

from . import recovery_plan as proof, five_live as prior, capture_import as imported
from . import forward_mock as forward, runner, live, adapter, transport
from .budget import Ledger, CAP, ALLOCATIONS, require, sha, encoded, ticks, dollars, utc
from benchmark.local_settings import read_setting

DIRECTORY = 'work/partner-beta-v1/reference-002-recovery-live-v1'
AUTHORITY = 'data/audit/partner_beta_recovery_live_authority_v1.json'
PRICES = 'data/audit/partner_beta_recovery_live_prices_v1.json'
READY = 'data/audit/partner_beta_recovery_live_ready_v1.json'
CODE = ('benchmark/partner_beta/recovery_live.py', 'scripts/partner_beta_recovery_live.py')
INPUTS = (*CODE, AUTHORITY, PRICES, proof.AUTHORITY,
          'benchmark/partner_beta/recovery_plan.py', 'data/audit/partner_beta_recovery_plan_v1.json',
          'data/audit/partner_beta_recovery_verification_v1.json')
TABLE = 'partner_beta_recovery_claims'
UNIT = 'partner_beta_recovery_live_v1'


def policy(root, *, current=True):
    a, p = runner.read(root / AUTHORITY), runner.read(root / PRICES)
    direct = runner.read(root / proof.AUTHORITY)
    require(a['native_user_message_id'] == direct['source_message_id'] == '01a1b121-fe5d-7b63-8a25-f522d7f7ce6b'
            and direct['cc_may_coordinate'] is True and direct['aggregate_cap_usd'] == a['aggregate_cap_usd'] == '50.000000'
            and a['maximum_calls'] == 5 and a['retries'] == 0 and not a['automatic_successor']
            and a['completed_initial_excluded'] == imported.REQUEST and not a['overshoot_authorized']
            and a['destinations'] == [prior.GOOGLE, prior.MINIMAX], 'Wrong conditional recovery authority')
    require(runner.digest(root / p['unchanged_estimate_source']) == p['unchanged_estimate_sha256']
            and tuple(p['per_job_commitment_usd']) == proof.AMOUNTS
            and not p['usage_releases_commitment'], 'Changed planning commitments')
    if current:
        now = datetime.now(timezone.utc)
        require(datetime.fromisoformat(p['reviewed_at']) <= now < datetime.fromisoformat(p['valid_until'])
                <= datetime.fromisoformat(a['operational_deadline_at'].replace('Z', '+00:00')), 'Evidence/authority expired')
    return a, p


def location(directory, root):
    return Path(directory).resolve() if directory else (root / DIRECTORY).resolve()


def prepare(root=runner.ROOT, *, directory=None, fixture=False):
    root = Path(root).resolve(); directory = location(directory, root)
    require((fixture and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(runner.ROOT))
            or (not fixture and root == runner.ROOT and directory == root / DIRECTORY), 'Wrong live/fixture location')
    require(not directory.exists(), 'Never replace recovery journal')
    plan = proof.inspect(root); policy(root)
    original, _, history, rows, sources = forward.source(root)
    old_manifest = runner.read(root / proof.CLOSED / 'manifest.json')
    sources.update(old_manifest['source_sha256'])
    for name in (*INPUTS, proof.CLOSEOUT): sources[name] = runner.digest(root / name)
    if not fixture:
        ready = runner.read(root / READY)
        require(ready['verified'] is True and ready['tests_passed'] >= 20 and ready['new_provider_requests'] == 0, 'Verified readiness required')
        for name, h in ready['source_sha256'].items(): require(runner.digest(root / name) == h, 'Readiness stale: ' + name)
        sources.update(ready['source_sha256'])
        sources[READY] = runner.digest(root / READY)
    origin = imported.accounting(root)
    m = {'version': UNIT, 'unit_id': str(uuid.uuid4()), 'created_at': utc(), 'fixture_only': fixture,
         'rows': rows, 'plan': plan, 'source_sha256': sources, 'imported_history_sha256': sha(history),
         'origin_requests': origin['requests'], 'origin_events': origin['events'],
         'old_unit_meta': origin['meta'][prior.UNIT], 'origin_ledger_sha256': origin['ledger_sha256'],
         'maximum_calls': 5, 'no_retry': True}
    runner.safe(directory / 'manifest.json'); directory.mkdir(mode=0o700)
    (directory / 'jobs').mkdir(mode=0o700)
    runner.write(directory / 'manifest.json', m)
    runner.write(directory / 'freeze.json', {'manifest_sha256': runner.digest(directory / 'manifest.json')})
    if fixture:
        shutil.copyfile(root / proof.LEDGER, directory / 'simulation-budget.sqlite')
        with sqlite3.connect(directory / 'simulation-budget.sqlite') as db:
            db.execute("UPDATE meta SET value='true' WHERE key='simulation'")
    return m


def original_guard(db, ledger, m):
    meta = ledger.meta(db)
    require(meta['cap'] == CAP and meta['allocations'] == ALLOCATIONS and meta['paid_admission'] is False
            and meta['simulation'] == m['fixture_only'] and meta[prior.UNIT] == m['old_unit_meta'], 'Original budget/unit changed')
    require(meta['baseline']['approval_at'] == '2026-11-06T01:24:33Z' and meta['baseline']['reconciled'], 'Budget boundary drift')
    for r in m['origin_requests']:
        actual = db.execute('SELECT * FROM requests WHERE id=?', (r['id'],)).fetchone()
        require(actual is not None and dict(actual) == r, 'Original request row changed')
    for e in m['origin_events']:
        actual = db.execute('SELECT * FROM events WHERE seq=?', (e['seq'],)).fetchone()
        require(actual is not None and dict(actual) == e, 'Original audit event changed')
    return meta


def verify(root, directory):
    m = runner.read(directory / 'manifest.json')
    require(m['version'] == UNIT and m['maximum_calls'] == 5 and m['no_retry'] is True, 'Wrong recovery manifest')
    require(runner.digest(directory / 'manifest.json') == runner.read(directory / 'freeze.json')['manifest_sha256'], 'Recovery manifest changed')
    for name, h in m['source_sha256'].items(): require(runner.digest(root / name) == h, 'Frozen recovery source changed: ' + name)
    closeout = runner.read(root / proof.CLOSEOUT)
    require(proof.tree(root / proof.CLOSED) == closeout['run_tree']
            and proof.tree(root / imported.OVERLAY) == closeout['import_tree']
            and proof.tree(root / forward.DIRECTORY) == closeout['mock_tree'], 'Original archive changed')
    original, bundle, history, rows, _ = forward.source(root)
    require(rows == m['rows'] and sha(history) == m['imported_history_sha256'], 'Original jobs/history changed')
    ledger = RecoveryLedger(directory / 'simulation-budget.sqlite' if m['fixture_only'] else root / proof.LEDGER, root, directory, m)
    with ledger.transaction() as db: original_guard(db, ledger, m)
    return m, original, bundle, history, ledger


def quote(root, m, index, payload_hash, *, pending=False):
    a, p = policy(root)
    return {'policy': UNIT, 'maximum_usd': proof.AMOUNTS[index - 1], 'payload_sha256': payload_hash,
            'payload_pending': pending, 'valid_until': p['valid_until'], 'simulation': m['fixture_only'],
            'covers_all_billable_components': False, 'planning_not_contractual_maximum': True,
            'authority_sha256': sha(a), 'bound_evidence_sha256': sha(p)}


def admit(root=runner.ROOT, *, directory=None):
    root = Path(root); directory = location(directory, root)
    with runner.writer_lock(directory):
        m, _, _, _, ledger = verify(root, directory); policy(root)
        require(not (directory / 'terminal.json').exists(), 'Closed recovery')
        with ledger.transaction() as db:
            meta = original_guard(db, ledger, m)
            require(UNIT not in meta and not meta['halted'], 'Recovery already admitted/halted')
            # Recheck original zero closures and absence of ANY recovery row under the transaction.
            account = {'meta': {**meta, 'simulation': False},
                       'requests': [dict(x) for x in db.execute('SELECT * FROM requests')],
                       'events': [dict(x) for x in db.execute('SELECT * FROM events ORDER BY seq')]}
            require(proof.verify_never_dispatched(runner.read(root / proof.CLOSED / 'manifest.json'),
                    runner.read(root / proof.CLOSED / 'terminal.json'), account) == m['plan']['jobs'], 'Unsent proof changed')
            used = ledger.totals(db); additions = Counter()
            for bucket, amount in zip(proof.BUCKETS, proof.AMOUNTS): additions[bucket] += ticks(amount)
            total = sum(used.values()) + ticks(meta['baseline'].get('ambiguous_liability_usd', '0')) + ticks('18')
            require(total <= CAP and CAP - total >= ticks('25') and all(used[b] + additions[b] <= ALLOCATIONS[b] for b in ALLOCATIONS), 'Budget/headroom insufficient')
            db.execute(f'CREATE TABLE {TABLE}(logical_id TEXT PRIMARY KEY,attempt_id TEXT UNIQUE NOT NULL,position INTEGER UNIQUE NOT NULL,state TEXT NOT NULL,payload_hash TEXT)')
            quotes = meta.get('admitted_quotes', {})
            for j in m['plan']['jobs']:
                ix, rid, aid = j['index'], j['logical_request_id'], j['recovery_attempt_id']
                require(aid == proof.attempt_id(rid), 'Reminted attempt ID')
                ph = j['payload_sha256'] or sha({'pending_real_update_for': rid})
                q = quote(root, m, ix, ph, pending=ix > 3)
                db.execute(f'INSERT INTO {TABLE} VALUES (?,?,?,?,?)', (rid, aid, ix, 'reserved', j['payload_sha256']))
                db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)', (aid, j['bucket'], ph, ticks(proof.AMOUNTS[ix - 1]), 'reserved', None, encoded(q)))
                quotes[aid] = {'quote_sha256': sha(q), 'authority_sha256': q['authority_sha256'], 'authority_expires_at': q['valid_until']}
                ledger.event(db, aid, 'recovery_reserved', {'logical_request_id': rid, 'unit_id': m['unit_id'], 'amount_usd': q['maximum_usd']})
            db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)', ('admitted_quotes', encoded(quotes)))
            db.execute('INSERT INTO meta VALUES (?,?)', (UNIT, encoded({'unit_id': m['unit_id'], 'closed': False, 'manifest_sha256': runner.digest(directory / 'manifest.json')})))
        receipt = {'unit_id': m['unit_id'], 'at': utc(), 'new_commitment_usd': '18.000000', 'budget': ledger.snapshot(), 'new_provider_requests': 0}
        runner.write(directory / 'admission.json', receipt)
        return receipt


class RecoveryLedger(Ledger):
    def __init__(self, path, root, directory, manifest):
        super().__init__(path); self.root, self.directory, self.manifest = root, directory, manifest

    def dispatched(self, request_id):
        # Existing capture primitive calls this immediately before its single POST.
        policy(self.root)
        with self.transaction() as db:
            meta = original_guard(db, self, self.manifest)
            require(not meta['halted'] and not meta[UNIT]['closed'], 'Halted/closed recovery')
            row = db.execute(f'SELECT * FROM {TABLE} WHERE attempt_id=?', (request_id,)).fetchone()
            req = db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone()
            require(row is not None and row['state'] == 'bound' and req['state'] == 'reserved', 'Not a fresh exact bound claim')
            require(sum(self.totals(db).values()) + ticks(meta['baseline'].get('ambiguous_liability_usd','0')) <= CAP, 'Aggregate cap')
            db.execute(f"UPDATE {TABLE} SET state='dispatched' WHERE attempt_id=?", (request_id,))
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?", (request_id,))
            self.event(db, request_id, 'dispatch_intent', {'logical_request_id': row['logical_id'], 'unit_id': self.manifest['unit_id']})


def replay(root=runner.ROOT, *, directory=None):
    root = Path(root); directory = location(directory, root)
    m, original, bundle, history, ledger = verify(root, directory)
    outcomes = {history['job_id']: {'job_id': history['job_id'], 'status': 'accepted', 'result': {'text': history['text']}}}
    answers = {'initial': history['text']}
    with ledger.transaction() as db:
        meta = ledger.meta(db)
        claims = {r['position']: dict(r) for r in db.execute(f'SELECT * FROM {TABLE}')} if UNIT in meta else {}
        requests = {r['id']: dict(r) for r in db.execute('SELECT * FROM requests')}
    require({p.name for p in (directory / 'jobs').iterdir()} <= {f'{i:04d}' for i in range(1,6)}, 'Extra job files')
    cur = {'status': 'complete'}
    for ix, row in enumerate(m['rows'], 1):
        job = directory / 'jobs' / f'{ix:04d}'; j = m['plan']['jobs'][ix - 1]
        rid, aid = j['logical_request_id'], j['recovery_attempt_id']; claim = claims.get(ix)
        blocked = any(outcomes[d]['status'] != 'accepted' for d in row['dependencies'])
        ctx = None if blocked else runner.wire.context(root, bundle, original['cells'], row, answers)
        if (job / 'outcome.json').exists():
            o = runner.read(job / 'outcome.json')
            require(o['job_id'] == row['id'] and o['logical_id'] == rid and o['attempt_id'] == aid, 'Outcome identity changed')
            if o['status'] == 'unknown': outcomes[row['id']] = o; cur = {'status': 'uncertain_no_retry'}; break
            require(claim is not None and claim['state'] == o['status'], 'Outcome/claim incomplete; no automatic resume')
            if o['status'] == 'skipped': require(blocked and requests[aid]['actual'] == 0, 'Unjustified skip')
            else:
                require(not blocked, 'Missing accepted dependency')
                req = runner.read(job / 'request.json'); cap = runner.read(job / 'transport/capture.json')
                raw_path = job / 'transport/raw.bin'
                require(req == {'row': row, 'logical_id': rid, 'attempt_id': aid, 'context': ctx, 'fixture_only': m['fixture_only']}, 'Request context drift')
                saved = runner.read(job / 'transport/request.json')
                require(saved['payload'] == ctx['payload'] and saved['request_id'] == cap['request_id'] == aid
                        and saved['endpoint'] == (prior.GOOGLE if ctx['provider']=='gemini' else prior.MINIMAX)
                        and saved['simulation_only'] == cap['simulation_only'] == m['fixture_only']
                        and cap['complete_body'] and o['raw_sha256'] == cap['raw_sha256'] == runner.digest(raw_path), 'Capture binding drift')
                require(requests[aid]['state'] == 'unknown' and requests[aid]['actual'] is None
                        and requests[aid]['bound'] >= ticks(proof.AMOUNTS[ix-1])
                        and requests[aid]['payload_hash'] == claim['payload_hash'] == sha(ctx['payload']), 'Liability/payload drift')
                raw = None; value = None; usage = None
                try: raw = adapter.strict_json(raw_path.read_bytes(),2097152)
                except (ValueError,TypeError): pass
                if cap['http_status'] == 200:
                    try: value = live.decode(row,ctx,raw,original)
                    except (ValueError,KeyError,TypeError,IndexError): pass
                try: usage = prior.usage(raw,ctx['model'],root)
                except (ValueError,KeyError,TypeError,AttributeError): pass
                require(o['result'] == value and (o['status']=='accepted') == (value is not None), 'Decoded result drift')
                require(runner.read(job / 'billing.json')['usage'] == usage, 'Usage drift')
            outcomes[row['id']] = o
            if row['kind']=='candidate' and o['status']=='accepted': answers['update'] = o['result']['text']
            continue
        if job.exists() or (claim and claim['state'] != 'reserved'):
            cur = {'status': 'partial_or_claimed_no_retry'}; break
        cur = {'status': 'dependency_skip' if blocked else 'ready', 'index': ix, 'row': row, 'logical_id': rid,
               'request_id': aid, 'context': ctx, 'job_directory': str(job)}; break
    if cur['status']!='complete': require(not any((directory/'jobs'/f'{i:04d}').exists() for i in range(ix+1,6)), 'Journal gap')
    return m, original, bundle, outcomes, cur, ledger


class RecoveryAttempt(transport.HTTPSAttempt):
    def __init__(self, ledger, root, directory, m, cur, *, connection_factory=None):
        super().__init__(ledger,connection_factory=connection_factory)
        self.root,self.directory,self.m,self.cur = root,directory,m,cur

    def _reserve(self, request_id, bucket, payload, profile, directory, credential, timeout, max_bytes):
        cur,m = self.cur,self.m; ix=cur['index']; endpoint=prior.GOOGLE if cur['context']['provider']=='gemini' else prior.MINIMAX
        require(self.fixture == m['fixture_only'] and request_id == cur['request_id'] == proof.attempt_id(cur['logical_id'])
                and bucket == proof.BUCKETS[ix-1] and payload == cur['context']['payload'], 'Wrong exact recovery attempt')
        require(profile == {'endpoint':endpoint,'auth_style':'google_api_key' if endpoint==prior.GOOGLE else 'bearer'}, 'Destination changed')
        require(isinstance(credential,str) and credential and credential.isascii() and not any(c.isspace() for c in credential), 'Credential invalid')
        require(timeout==240 and max_bytes==2097152, 'Capture limits changed')
        prior.validate_settings(payload,cur['row']['model'])
        require(not forward.classification(cur['context'],candidate=cur['row']['kind']=='candidate')['heuristic_flags'], 'Privacy flags')
        target=Path(directory).resolve(); runner.safe(target/'request.json')
        require(target==self.directory/'jobs'/f'{ix:04d}'/'transport' and not target.exists(), 'Existing/wrong capture')
        q=quote(self.root,m,ix,sha(payload))
        with self.ledger.transaction() as db:
            meta=original_guard(db,self.ledger,m)
            require(not meta['halted'] and meta[UNIT]['unit_id']==m['unit_id'] and not meta[UNIT]['closed'], 'Recovery not active')
            claim=db.execute(f'SELECT * FROM {TABLE} WHERE logical_id=?',(cur['logical_id'],)).fetchone()
            first=db.execute(f"SELECT * FROM {TABLE} WHERE state NOT IN ('accepted','rejected','skipped') ORDER BY position LIMIT 1").fetchone()
            require(claim is not None and claim['state']=='reserved' and first['logical_id']==cur['logical_id'], 'Already claimed/order barrier')
            require(claim['attempt_id']==request_id and claim['payload_hash'] in (None,sha(payload)), 'Payload/identity changed')
            req=db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone()
            require(req['state']=='reserved' and req['bound']==ticks(proof.AMOUNTS[ix-1]), 'Not a fresh reserved attempt')
            if ix<=3: require(m['plan']['jobs'][ix-1]['payload_sha256']==sha(payload), 'Prepared payload drift')
            if ix>3:
                update=runner.read(self.directory/'jobs/0003/outcome.json')
                require(update['status']=='accepted' and runner.read(self.directory/'update-review.json')['text_sha256']==sha(update['result']['text']), 'Uninspected actual update')
            require(sum(self.ledger.totals(db).values())+ticks(meta['baseline'].get('ambiguous_liability_usd','0'))<=CAP, 'Budget cap')
            db.execute(f"UPDATE {TABLE} SET state='bound',payload_hash=? WHERE logical_id=?",(sha(payload),cur['logical_id']))
            db.execute('UPDATE requests SET payload_hash=?,evidence=? WHERE id=?',(sha(payload),encoded(q),request_id))
            quotes=meta['admitted_quotes'];quotes[request_id]['quote_sha256']=sha(q)
            db.execute('UPDATE meta SET value=? WHERE key=?',(encoded(quotes),'admitted_quotes'))
            self.ledger.event(db,request_id,'recovery_attempt_bound',{'logical_request_id':cur['logical_id'],'payload_sha256':sha(payload)})
        return urlsplit(endpoint),q,target


def close(root=runner.ROOT, *, directory=None, reason):
    root=Path(root);directory=location(directory,root)
    m,_,_,_,ledger=verify(root,directory)
    require(not (directory/'terminal.json').exists(),'Already closed')
    with ledger.transaction() as db:
        meta=original_guard(db,ledger,m);unit=meta[UNIT];unit['closed']=True
        db.execute('UPDATE meta SET value=? WHERE key=?',(encoded(unit),UNIT))
        for claim in db.execute(f'SELECT * FROM {TABLE}').fetchall():
            if claim['state']=='reserved':
                sent=db.execute("SELECT 1 FROM events WHERE request_id=? AND action IN ('dispatch_intent','recovery_attempt_bound')",(claim['attempt_id'],)).fetchone()
                require(sent is None,'Cannot release possibly attempted claim')
                db.execute("UPDATE requests SET state='settled',actual=0 WHERE id=?",(claim['attempt_id'],))
                db.execute(f"UPDATE {TABLE} SET state='closed_unsent' WHERE logical_id=?",(claim['logical_id'],))
                ledger.event(db,claim['attempt_id'],'recovery_closed_known_unsent',{'reason':reason})
    t={'status':reason,'unit_id':m['unit_id'],'at':utc(),'budget':ledger.snapshot(),'automatic_retry':False}
    runner.write(directory/'terminal.json',t);return t


def inspect_update(root=runner.ROOT, *, directory=None, expected_text_sha256):
    root=Path(root);directory=location(directory,root)
    m,_,_,outcomes,_,_=replay(root,directory=directory)
    o=outcomes[m['rows'][2]['id']]
    require(o['status']=='accepted' and sha(o['result']['text'])==expected_text_sha256,'Wrong accepted update')
    require(not forward.classification({'payload':o['result']},candidate=True)['heuristic_flags'],'Update needs private-data review')
    review={'text_sha256':expected_text_sha256,'at':utc(),'inspection':'Actual visible update inspected for in-scope synthetic content; no direct personal identifiers/private records observed','clinical_validation':False,'fixture_only':m['fixture_only']}
    runner.write(directory/'update-review.json',review);return review


def step(root=runner.ROOT, *, directory=None, test_factory=None):
    root=Path(root);directory=location(directory,root)
    with runner.writer_lock(directory):
        require(not (directory/'terminal.json').exists(),'Closed recovery; no retry')
        m,original,_,outcomes,cur,ledger=replay(root,directory=directory)
        require(m['fixture_only']==(test_factory is not None),'Fixture/live mismatch')
        require((directory/'admission.json').exists(),'Not admitted')
        if cur['status']=='complete':return close(root,directory=directory,reason='complete_five_job_traversal')
        if cur['status'] not in ('ready','dependency_skip'):return close(root,directory=directory,reason=cur['status'])
        ix,row=cur['index'],cur['row'];job=Path(cur['job_directory'])
        if cur['status']=='dependency_skip':
            job.mkdir(mode=0o700)
            out={'job_id':row['id'],'logical_id':cur['logical_id'],'attempt_id':cur['request_id'],'status':'skipped','result':None}
            runner.write(job/'outcome.json',out)
            with ledger.transaction() as db:
                original_guard(db,ledger,m)
                claim=db.execute(f'SELECT * FROM {TABLE} WHERE logical_id=?',(cur['logical_id'],)).fetchone()
                require(claim['state']=='reserved','Skip attempted claim')
                db.execute(f"UPDATE {TABLE} SET state='skipped' WHERE logical_id=?",(cur['logical_id'],))
                db.execute("UPDATE requests SET state='settled',actual=0 WHERE id=?",(cur['request_id'],))
                ledger.event(db,cur['request_id'],'dependency_skip_known_unsent',{})
            if ix==5:return close(root,directory=directory,reason='complete_with_dependency_skips')
            return {'status':'dependency_skipped','new_provider_requests':0}
        policy(root)
        if ix>3 and not (directory/'update-review.json').exists():return {'status':'awaiting_actual_update_inspection','new_provider_requests':0}
        ctx=cur['context'];prior.validate_settings(ctx['payload'],row['model'])
        require(not forward.classification(ctx,candidate=row['kind']=='candidate')['heuristic_flags'],'Privacy flags')
        if m['fixture_only']:credential='OFFLINE_FIXTURE_NOT_A_KEY'
        else:
            try:credential=read_setting(root/'.env.local','GEMINI_API_KEY' if ctx['provider']=='gemini' else 'MINIMAX_API_KEY',secret=True)
            except (ValueError,OSError):return close(root,directory=directory,reason='existing_credential_unavailable')
        endpoint=prior.GOOGLE if ctx['provider']=='gemini' else prior.MINIMAX
        route={'endpoint':endpoint,'auth_style':'google_api_key' if ctx['provider']=='gemini' else 'bearer'}
        job.mkdir(mode=0o700)
        runner.write(job/'request.json',{'row':row,'logical_id':cur['logical_id'],'attempt_id':cur['request_id'],'context':ctx,'fixture_only':m['fixture_only']})
        channel=RecoveryAttempt(ledger,root,directory,m,cur,connection_factory=test_factory(cur,m) if test_factory else None)
        try:result=channel.exchange(cur['request_id'],proof.BUCKETS[ix-1],ctx['payload'],route,job/'transport',credential=credential,timeout=240,max_bytes=2097152)
        except (ValueError,OSError,KeyboardInterrupt):
            runner.write(job/'outcome.json',{'job_id':row['id'],'logical_id':cur['logical_id'],'attempt_id':cur['request_id'],'status':'unknown','result':None})
            return close(root,directory=directory,reason='uncertain_or_interrupted_stop_no_retry')
        finally:credential=None
        raw=None;value=None;usage=None
        try:raw=adapter.strict_json(result['raw'],2097152)
        except (ValueError,TypeError):pass
        if result['http_status']==200:
            try:value=live.decode(row,ctx,raw,original)
            except (ValueError,KeyError,TypeError,IndexError):pass
        try:usage=prior.usage(raw,ctx['model'],root)
        except (ValueError,KeyError,TypeError,AttributeError):pass
        runner.write(job/'billing.json',{'usage':usage,'full_commitment_retained_usd':proof.AMOUNTS[ix-1],'invoice_verified':False})
        out={'job_id':row['id'],'logical_id':cur['logical_id'],'attempt_id':cur['request_id'],'status':'accepted' if value is not None else 'rejected','result':value,'raw_sha256':runner.digest(job/'transport/raw.bin')}
        runner.write(job/'outcome.json',out)
        with ledger.transaction() as db:
            original_guard(db,ledger,m)
            require(db.execute(f'SELECT state FROM {TABLE} WHERE attempt_id=?',(cur['request_id'],)).fetchone()[0]=='dispatched','No dispatch barrier')
            db.execute(f'UPDATE {TABLE} SET state=? WHERE attempt_id=?',(out['status'],cur['request_id']))
            ledger.event(db,cur['request_id'],'recovery_outcome_recorded',{'status':out['status'],'raw_sha256':out['raw_sha256']})
            if usage and Decimal(usage['token_estimate_before_fees_usd'])>Decimal(proof.AMOUNTS[ix-1]):
                amount=ticks(Decimal(usage['token_estimate_before_fees_usd'])+Decimal(prior.policy(root,current=False)[1]['models'][ctx['model']]['uncertainty_allowance_usd']))
                db.execute('UPDATE requests SET bound=MAX(bound,?) WHERE id=?',(amount,cur['request_id']))
                db.execute("UPDATE meta SET value='true' WHERE key='halted'")
                ledger.event(db,cur['request_id'],'unexpected_excess_liability_halt',{'retained_ticks':amount})
        if result['http_status'] in (401,402,403,429):return close(root,directory=directory,reason='provider_access_stop_no_retry')
        if usage is None or usage['unexpected']:return close(root,directory=directory,reason='unexpected_or_missing_usage_stop')
        if ix==5:return close(root,directory=directory,reason='complete_five_job_traversal')
        return {'status':out['status'],'job_index':ix,'token_estimate_before_fees_usd':usage['token_estimate_before_fees_usd'],'new_provider_requests':0 if m['fixture_only'] else 1}


def report(root=runner.ROOT, *, directory=None):
    root=Path(root);directory=location(directory,root)
    m,original,bundle,outcomes,cur,ledger=replay(root,directory=directory)
    forward_out=[outcomes[row['id']] for row in m['rows'] if row['id'] in outcomes]
    with ledger.transaction() as db:
        ids={j['recovery_attempt_id'] for j in m['plan']['jobs']}
        count=sum(x[0] in ids for x in db.execute("SELECT request_id FROM events WHERE action='dispatch_intent'"))
    cards=runner.scorecards(original['cells'],outcomes,bundle,original['candidate']['model'])
    fid=original['cells'][m['rows'][0]['cell_id']]['family_id']
    scores=[{'judge':c['judge'],'result':next(x for x in c['case_cells'] if x['family_id']==fid and x['language']=='en')} for c in cards]
    token_estimate=sum((Decimal(runner.read(p)['usage']['token_estimate_before_fees_usd']) for p in (directory/'jobs').glob('*/billing.json') if runner.read(p)['usage'] is not None),Decimal(0))
    return {'unit_id':m['unit_id'],'fixture_only':m['fixture_only'],'new_provider_requests':0 if m['fixture_only'] else count,
            'mock_requests':count if m['fixture_only'] else 0,'planned':5,'recorded':len(forward_out),'unreached':5-len(forward_out),
            'outcomes':dict(Counter(x['status'] for x in forward_out)),
            'terminal_status':runner.read(directory/'terminal.json')['status'] if (directory/'terminal.json').exists() else None,
            'current_state':cur['status'],'conversation_scores':None if m['fixture_only'] else scores,
            'fixture_arithmetic_only':scores if m['fixture_only'] else None,'budget':ledger.snapshot(),
            'known_new_token_estimate_before_fees_usd':format(token_estimate,'.6f'),'invoice_verified':False,
            'full_category_or_overall_available':False,'clinical_validation':False,'partner_compatibility':False}
