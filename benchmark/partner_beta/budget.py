"""Durable aggregate maximum-commitment ledger, independent of old stop thresholds.

The ledger itself never sends a request. A reservation is not proof of delivery.
Unknown delivery/charges retain the FULL bound; only verified settlement releases it.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import sqlite3

CAP = 50_000_000
ALLOCATIONS = {'partner':25_000_000, 'reference':12_000_000, 'calibration':6_000_000, 'contingency':7_000_000}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def sha(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def ticks(value):
    require(type(value) in (str, int, Decimal), 'Money requires exact decimal, not float/bool')
    try:
        d = Decimal(value)
    except InvalidOperation:
        raise ValueError('Invalid money') from None
    require(d.is_finite() and 0 <= d <= 1000000, 'Invalid money')
    return int((d * 1000000).to_integral_value(rounding=ROUND_CEILING))


def dollars(value):
    return format(Decimal(value)/1000000, '.6f')


def safe(path):
    path = Path(path).absolute()
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'Symlink ledger path')
    if path.exists():
        require(path.is_file() and path.stat().st_nlink == 1, 'Nonregular or linked ledger')
    return path


class Ledger:
    def __init__(self, path):
        self.path = safe(path)
        require(self.path.exists(), 'Ledger does not exist')

    @classmethod
    def create(cls, path, *, baseline, simulation=False):
        path = safe(path)
        require(path.parent.is_dir(), 'Ledger parent missing')
        # Exclusive creation is intentional: a damaged/partial ledger cannot be reset.
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        db = sqlite3.connect(path)
        try:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('''
                CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE requests(id TEXT PRIMARY KEY, bucket TEXT NOT NULL,
                  payload_hash TEXT NOT NULL, bound INTEGER NOT NULL CHECK(bound>0),
                  state TEXT NOT NULL, actual INTEGER, evidence TEXT NOT NULL);
                CREATE TABLE events(seq INTEGER PRIMARY KEY, at TEXT NOT NULL,
                  request_id TEXT, action TEXT NOT NULL, details TEXT NOT NULL);
            ''')
            meta={'version':'partner-beta-hard-cap-v1','cap':CAP,'allocations':ALLOCATIONS,
                  'baseline':baseline,'simulation':simulation,'halted':False,
                  'paid_admission':False, 'created_at':utc()}
            db.executemany('INSERT INTO meta VALUES (?,?)',[(k,encoded(v)) for k,v in meta.items()])
            db.commit()
        finally:
            db.close()
        fd=os.open(path.parent,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return cls(path)

    @contextmanager
    def transaction(self):
        safe(self.path)
        db=sqlite3.connect(f'file:{self.path}?mode=rw',uri=True,timeout=10)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA trusted_schema=OFF')
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def meta(db):
        return {r['key']:json.loads(r['value']) for r in db.execute('SELECT * FROM meta')}

    @staticmethod
    def totals(db):
        used={k:0 for k in ALLOCATIONS}
        for r in db.execute('SELECT * FROM requests'):
            used[r['bucket']]+=r['actual'] if r['state']=='settled' else r['bound']
        return used

    @staticmethod
    def event(db, request_id, action, details):
        db.execute('INSERT INTO events(at,request_id,action,details) VALUES (?,?,?,?)',
                   (utc(),request_id,action,encoded(details)))

    def reserve(self, request_id, bucket, payload_hash, quote):
        require(isinstance(request_id,str) and request_id and len(request_id)<=250, 'Invalid identity')
        require(bucket in ALLOCATIONS, 'Unknown allocation')
        require(isinstance(payload_hash,str) and len(payload_hash)==64, 'Missing payload binding')
        amount=ticks(quote['maximum_usd'])
        require(amount>0, 'No assumed-free requests')
        require(quote['payload_sha256']==payload_hash, 'Quote payload changed')
        expiry=datetime.fromisoformat(quote['valid_until'])
        require(expiry.tzinfo is not None and datetime.now(timezone.utc)<expiry, 'Expired/naive quote')
        with self.transaction() as db:
            m=self.meta(db)
            require(m['version']=='partner-beta-hard-cap-v1' and m['cap']==CAP and m['allocations']==ALLOCATIONS, 'Budget policy changed')
            require(not m['halted'], 'Budget halted')
            require(m['baseline']['reconciled'] is True, 'Liability baseline unresolved')
            require(bool(quote['simulation'])==m['simulation'], 'Live/fixture budget mismatch')
            # No caller can enable live spending merely by supplying a quote.
            require(m['simulation'] or m['paid_admission'], 'Paid transport admission not established')
            if not m['simulation']:
                approved=m.get('admitted_quotes',{}).get(request_id)
                require(approved is not None and approved['quote_sha256']==sha(quote),'Exact request quote not admitted')
                require(datetime.now(timezone.utc)<datetime.fromisoformat(approved['authority_expires_at']),'Spending authority expired')
            require(quote.get('bound_evidence_sha256') and quote.get('covers_all_billable_components') is True, 'No validated complete bound')
            require(db.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone() is None, 'Duplicate request identity; reconcile, never resend')
            used=self.totals(db)
            liability=ticks(m['baseline'].get('ambiguous_liability_usd','0'))
            require(sum(used.values())+liability+amount<=CAP, 'Aggregate hard cap would be exceeded')
            require(used[bucket]+amount<=ALLOCATIONS[bucket], 'Allocation would be exceeded')
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',
                       (request_id,bucket,payload_hash,amount,'reserved',None,encoded(quote)))
            self.event(db,request_id,'reserved',{'bound_ticks':amount,'payload_sha256':payload_hash})

    def admit_quote(self, request_id, payload, profile, authority):
        """Admission is per exact request after complete proof, never a blanket bypass."""
        from .bounds import quote as calculate_quote
        require(profile.get('fixture_only') is not True,'Fixture proof cannot admit live spending')
        require(authority.get('owner_message_id')=='Sentinel_8047fe30af548191a56cfa7ae32006cc'
                and authority.get('incremental_aggregate_cap_usd')=='50.000000'
                and authority.get('overshoot_allowed') is False,'Wrong budget authority')
        expiry=datetime.fromisoformat(authority['operational_deadline_at'].replace('Z','+00:00'))
        require(expiry.tzinfo is not None and datetime.now(timezone.utc)<expiry,'Spending authority expired')
        require(profile.get('provider') in ('gemini','minimax') or
                authority.get('partner_action_time_access_confirmation')=={'endpoint':profile.get('endpoint'),'model':profile.get('model')},
                'Partner action-time access confirmation missing')
        endpoints={'gemini':('https://generativelanguage.googleapis.com/v1beta/interactions','google_api_key','gemini_interactions'),
                   'minimax':('https://api.minimax.io/v1/chat/completions','bearer','chat_completions')}
        if profile.get('provider') in endpoints:
            require((profile.get('endpoint'),profile.get('auth_style'),profile.get('api_shape'))==endpoints[profile['provider']],
                    'Provider endpoint/auth/shape outside existing authority')
        value=calculate_quote(payload,profile)
        with self.transaction() as db:
            m=self.meta(db)
            require(not m['simulation'] and not m['halted'] and m['baseline']['reconciled'], 'Budget not ready for live admission')
            require(m['baseline'].get('owner_message_id')==authority['owner_message_id'],'Baseline authority mismatch')
            require(m['baseline'].get('approval_at')==authority.get('owner_original_receipt_at'),'Budget approval boundary mismatch')
            require(not db.execute('SELECT 1 FROM requests WHERE id=?',(request_id,)).fetchone(),'Request already reserved')
            admitted=m.get('admitted_quotes',{})
            record={'quote_sha256':sha(value),'authority_sha256':sha(authority),'authority_expires_at':expiry.isoformat()}
            if request_id in admitted and admitted[request_id]!=record:
                # No request row exists: no reservation/send can have used this identity.
                # Renewing preflight evidence is not a replay of an attempted job.
                self.event(db,request_id,'unattempted_quote_renewed',{'previous':admitted[request_id],'new':record})
            admitted[request_id]=record
            db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',('admitted_quotes',encoded(admitted)))
            db.execute('UPDATE meta SET value=? WHERE key=?',(encoded(True),'paid_admission'))
            self.event(db,request_id,'exact_quote_admitted',record)
        return value

    def dispatched(self, request_id):
        with self.transaction() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone()
            require(row is not None and row['state']=='reserved', 'Not a fresh reservation')
            require(not self.meta(db)['halted'], 'Budget halted')
            quote=json.loads(row['evidence'])
            require(datetime.now(timezone.utc)<datetime.fromisoformat(quote['valid_until']), 'Quote expired before send')
            m=self.meta(db)
            if not m['simulation']:
                require(datetime.now(timezone.utc)<datetime.fromisoformat(m['admitted_quotes'][request_id]['authority_expires_at']), 'Authority expired before send')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(request_id,))
            self.event(db,request_id,'dispatch_intent',{})

    def unknown(self, request_id, reason):
        with self.transaction() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone()
            require(row is not None and row['state'] in ('reserved','dispatched'), 'Not an open commitment')
            db.execute("UPDATE requests SET state='unknown' WHERE id=?",(request_id,))
            self.event(db,request_id,'unknown_full_bound_retained',{'category':reason})

    def settle(self, request_id, actual_usd, *, reconciliation_sha256):
        amount=ticks(actual_usd)
        require(isinstance(reconciliation_sha256,str) and len(reconciliation_sha256)==64, 'Settlement evidence required')
        with self.transaction() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(request_id,)).fetchone()
            require(row is not None and row['state'] in ('dispatched','unknown'), 'No unsettled dispatched request')
            db.execute("UPDATE requests SET state='settled',actual=? WHERE id=?",(amount,request_id))
            self.event(db,request_id,'settled',{'actual_ticks':amount,'reconciliation_sha256':reconciliation_sha256})
            if amount>row['bound']:
                # Preserve adverse evidence; never hide the charge by rejecting its recording.
                db.execute('UPDATE meta SET value=? WHERE key=?',(encoded(True),'halted'))
                self.event(db,request_id,'bound_breach_halted',{'bound_ticks':row['bound'],'actual_ticks':amount})

    def snapshot(self):
        with self.transaction() as db:
            m=self.meta(db);used=self.totals(db)
            rows=[dict(r) for r in db.execute('SELECT id,bucket,bound,state,actual,payload_hash FROM requests ORDER BY id')]
            baseline=ticks(m['baseline'].get('ambiguous_liability_usd','0'))
            return {'version':m['version'],'simulation':m['simulation'],'paid_admission':m['paid_admission'],
                    'cap_usd':dollars(CAP),'committed_usd':dollars(sum(used.values())+baseline),
                    'remaining_usd':dollars(CAP-sum(used.values())-baseline),
                    'allocation_committed_usd':{k:dollars(v) for k,v in used.items()},
                    'actual_settled_usd':dollars(sum(r['actual'] for r in rows if r['state']=='settled')),
                    'settlement_interpretation':'Reconciled accounting amounts may be conservative usage-derived upper charges, not provider invoices',
                    'unresolved_reserved_usd':dollars(sum(r['bound'] for r in rows if r['state']!='settled')+baseline),
                    'halted':m['halted'],'baseline':m['baseline'],'requests':rows}
