"""Prospective multi-donor release overlay. No CLI, activation, or live mutation on import.

The existing claims/reservations/entries schema remains unchanged. New claims append;
legacy rows are never migrated or rewritten. An exclusive intent credits nothing.
After an ambiguous commit, use read-only reconciliation, never apply again.
"""
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
import fcntl
import hashlib
import json
import os
import sqlite3
import time

REGISTRY = 'work/bank-v2-pilot-capacity-transfers-v1/allocation-authority.sqlite'
NAMESPACE = 'work/bank-v2-pilot-capacity-transfers-v1'
LOCKS = ('work/compact-prospective-authority-v1/writer.lock',
         'work/partner-beta-project-ledger-v3/aggregate.lock')
SCHEMA = (
 'CREATE TABLE claims(claim_id TEXT PRIMARY KEY, donor TEXT NOT NULL UNIQUE, proposal TEXT NOT NULL, intent TEXT NOT NULL, receipt TEXT NOT NULL, receipt_sha256 TEXT NOT NULL)',
 'CREATE TABLE reservations(donor TEXT NOT NULL, slot TEXT NOT NULL, kind TEXT NOT NULL, claim_id TEXT NOT NULL REFERENCES claims(claim_id), amount INTEGER NOT NULL CHECK(amount>0), key TEXT NOT NULL UNIQUE, PRIMARY KEY(donor,slot,kind))',
 'CREATE TABLE entries(claim_id TEXT NOT NULL REFERENCES claims(claim_id), account TEXT NOT NULL, delta INTEGER NOT NULL, PRIMARY KEY(claim_id,account))')
TERMINAL = {'accepted','rejected','unknown','provider_content_block','transport_unknown'}


def require(condition, message):
    if not condition: raise ValueError(message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def sha(value): return hashlib.sha256(encoded(value)).hexdigest()
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return json.loads(Path(path).read_text())


def _local(root, relative):
    path = (Path(root).resolve()/relative).resolve()
    require(path.is_relative_to(Path(root).resolve()), 'Source escapes root')
    return path


def _closed(path):
    require(Path(path).is_file(), 'Closed SQLite file required')
    require(not any(Path(str(path)+s).exists() for s in ('-wal','-shm','-journal')),
            'SQLite sidecar: no implicit recovery or uncertain-commit credit')


def _ro(path):
    _closed(path)
    db = sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
    db.row_factory = sqlite3.Row
    return db


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def _write_once(path, value):
    path = Path(path)
    with path.open('xb') as f:
        f.write(encoded(value)+b'\n');f.flush();os.fsync(f.fileno())
    _fsync_dir(path.parent)


class SharedLease:
    """Both established native capacity locks, never an arbitrary look-alike lock."""
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.paths = sorted(str(_local(self.root,p)) for p in LOCKS)
        self.active = False
    def __enter__(self):
        require(not self.active, 'Lease already active')
        self.stack = ExitStack()
        try:
            for name in self.paths:
                path = Path(name);path.parent.mkdir(parents=True, exist_ok=True)
                stream = self.stack.enter_context(path.open('a+b'))
                fcntl.flock(stream, fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.active=True;self.started_at=time.time()
            self.identity=sha({'paths':self.paths,'pid':os.getpid(),'at':time.time_ns()})
            return self
        except BaseException:
            self.stack.close();raise
    def __exit__(self, *args):
        self.active=False;self.stack.close()


def _snapshot(db, claim_ids=None):
    result={}
    for table in ('claims','reservations','entries'):
        rows=[dict(row) for row in db.execute('SELECT * FROM '+table)]
        if claim_ids is not None: rows=[r for r in rows if r['claim_id'] in claim_ids]
        result[table]=sorted(rows,key=lambda r:encoded(r))
    return result


def _verify_db(root, db):
    tables=dict(db.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"))
    require(set(tables)=={'claims','reservations','entries'}, 'Unknown registry schema')
    for statement in SCHEMA:
        table=statement.split('(')[0].split()[-1]
        require(' '.join(tables[table].split())==' '.join(statement.split()),
                'Registry schema/constraints differ: '+table)
    require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok', 'Registry integrity')
    require(not db.execute('PRAGMA foreign_key_check').fetchall(), 'Registry orphan rows')
    snap=_snapshot(db);claim_ids={r['claim_id'] for r in snap['claims']}
    require(all(r['claim_id'] in claim_ids for t in ('reservations','entries') for r in snap[t]),
            'Orphan reservation or entry')
    amounts={};receipts={}
    for row in snap['claims']:
        cid=row['claim_id'];receipt=json.loads(row['receipt'])
        require(sha(receipt)==row['receipt_sha256'], 'Receipt hash drift')
        require(receipt['claim_id']==cid and receipt['donor_closed_book_sha256']==row['donor']
                and receipt['proposal_sha256']==row['proposal']
                and receipt['intent_sha256']==row['intent'], 'Claim/receipt binding')
        require(receipt['state']=='APPLIED' and receipt['disposition']=='release',
                'Unknown historical disposition; no automatic transfer interpretation')
        require(receipt['registry_path']==REGISTRY and receipt['intent_path']==f'{NAMESPACE}/{row["donor"]}.json',
                'Exclusive namespace mismatch')
        intent_path=_local(root,receipt['intent_path']);intent=read(intent_path)
        require(digest(intent_path)==row['intent'] and intent['claim_id']==cid
                and intent['disposition']=='release' and intent['proposal_sha256']==row['proposal'],
                'Intent binding drift')
        require(receipt['authorization_sha256']==intent['authorization_sha256'], 'Intent authority drift')
        require(receipt['amount_micro']==intent['amount_micro'] and receipt['reservation_keys']==intent['reservation_keys'],
                'Intent/receipt amount or reservations differ')
        reservations=[r for r in snap['reservations'] if r['claim_id']==cid]
        keys=[];amount=0
        for r in reservations:
            require(r['donor']==row['donor'] and r['kind'] in ('first','E8_replacement')
                    and type(r['amount']) is int and r['amount']>0, 'Reservation binding')
            expected=sha({'donor_closed_book_sha256':r['donor'],'slot_id':r['slot'],'reservation_kind':r['kind']})
            require(r['key']==expected, 'Reservation key drift')
            keys.append(r['key']);amount+=r['amount']
        require(len(keys)==len(set(keys)) and sorted(keys)==receipt['reservation_keys']
                and amount==receipt['amount_micro'] and amount>0, 'Reservation sum/identity drift')
        entries={r['account']:r['delta'] for r in snap['entries'] if r['claim_id']==cid}
        require(entries=={'donor_unused_capacity':-amount,'available_allowance':amount},
                'Exactly one balanced debit and credit per claim')
        if receipt['version']=='committed-reservation-release-multidonor-v1':
            prior=set(receipt['prior_claim_ids'])
            require(cid not in prior and prior<=claim_ids and len(prior)==len(receipt['prior_claim_ids']),
                    'Prior-claim chain mismatch')
            require(sha(_snapshot(db,prior))==receipt['prior_registry_rows_sha256'],
                    'Previous donor rows changed')
            budget=receipt['budget_micro']
            require(budget['protected_before']-amount==budget['protected_after']
                    and budget['uncommitted_before']+amount==budget['uncommitted_after']
                    and budget['cap']==budget['protected_before']+budget['uncommitted_before']
                    ==budget['protected_after']+budget['uncommitted_after'], 'Claim budget conservation')
        else:
            require(receipt['version']=='committed-reservation-release-v1', 'Unknown receipt version')
        amounts[cid]=amount;receipts[cid]=receipt
    return {'snapshot':snap,'rows_sha256':sha(snap),'claim_amounts':amounts,
            'total_released_micro':sum(amounts.values()),'receipts':receipts}


def inspect_registry(root):
    """Read-only aggregate audit. Amounts are historical credits, not a new balance."""
    root=Path(root).resolve();registry=_local(root,REGISTRY)
    with _ro(registry) as db:return _verify_db(root,db)


def proof(root, proposal, *, admission=False):
    """Validate immutable donor and all eligible units; admission also binds current head.

    After a commit the registry's bytes necessarily differ. Reconciliation instead
    verifies its committed receipt and the retained pre-append logical row hash.
    """
    root=Path(root).resolve();proposal=Path(proposal).resolve();p=read(proposal)
    require(p['state']=='PROPOSED_UNAPPLIED' and p['disposition']=='release'
            and p['actual_release_micro']==p['actual_transfer_micro']==p['ledger_mutations']==0,
            'Only the unapplied release proposal')
    require(p['registry_path']==REGISTRY and p['registry_observed_sha256']==p['proof_sources'][REGISTRY],
            'Reviewed registry head binding')
    require(p['claim_id'].endswith('-'+sha(p['claim_descriptor'])), 'Content-derived claim ID')
    for path,h in p['proof_sources'].items():
        if path==REGISTRY and not admission: continue
        require(digest(_local(root,path))==h, 'Source drift: '+path)
    book=_local(root,p['donor_book_path']);bookhash=p['donor_closed_book_sha256']
    require(digest(book)==bookhash and p['proof_sources'][p['donor_book_path']]==bookhash,'Donor source pin')
    with _ro(book) as db:
        require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Donor integrity')
        rows=[dict(r) for r in db.execute('SELECT * FROM attempts')]
        slots=[dict(r) for r in db.execute('SELECT * FROM slots')]
        metas=[dict(r) for r in db.execute('SELECT * FROM meta')]
    require(len(metas)==1 and all(r['state'] in TERMINAL for r in rows),'Donor has incomplete attempts')
    by_slot=defaultdict(list);slot_ids={s['id'] for s in slots}
    require(len(slot_ids)==len(slots),'Unique donor slots')
    for r in rows:
        require(r['slot'] in slot_ids and type(r['quote']) is int and r['quote']>0,
                'Attempt belongs to donor slot')
        require(r['cost'] is None or type(r['cost']) is int and 0<=r['cost']<=r['quote'],
                'Known costs must be accounted and within reserve')
        by_slot[r['slot']].append(r)
    eligible={}
    for slot in slots:
        require(type(slot['quote']) is int and slot['quote']>0,'Positive reservation quote')
        attempts=by_slot[slot['id']]
        require(all(a['quote']==slot['quote'] and a['provider']==slot['provider'] and a['kind']==slot['kind'] for a in attempts),
                'Attempt/slot reserve binding')
        for kind,allowed in [('first',not attempts),('E8_replacement',slot['kind']=='judge' and not any(a['parent'] is not None for a in attempts))]:
            if allowed:eligible[(slot['id'],kind)]=(slot['quote'],slot['provider'])
    rs=p['reservations'];observed={(r['slot_id'],r['reservation_kind']):(r['amount_micro'],r['provider']) for r in rs}
    require(len(observed)==len(rs)==p['reservation_count'] and observed==eligible,
            'All and only proven-unsent reservation units; sent/uncertain first reserves protected')
    for r in rs:
        key=sha({k:r[k] for k in ('donor_closed_book_sha256','slot_id','reservation_kind')})
        require(r['donor_closed_book_sha256']==bookhash and r['reservation_key_sha256']==key,'Reservation identity')
        attempts=by_slot[r['slot_id']]
        require(r['first_attempt_ids']==[a['id'] for a in attempts if a['parent'] is None]
                and r['replacement_attempt_ids']==[a['id'] for a in attempts if a['parent'] is not None],
                'Exact attempt provenance')
    amount=sum(r['amount_micro'] for r in rs);known=sum(r['cost'] for r in rows if r['cost'] is not None)
    uncertain=sum(r['quote'] for r in rows if r['cost'] is None);held=metas[0]['held']
    desc=p['claim_descriptor']
    require(amount==p['amount_micro']==desc['amount_micro'] and desc['disposition']=='release'
            and desc['donor_closed_book_sha256']==bookhash
            and desc['reservation_keys']==sorted(r['reservation_key_sha256'] for r in rs),'Claim descriptor')
    require(known==p['retained_round3_known_cost_micro'] and uncertain==p['retained_round3_unproven_reserve_micro']
            and held==amount+known+uncertain, 'Sent costs and full unproven reserves retained; donor conservation')
    outside=p['retained_outside_protection_micro'];before=outside+held;after=outside+known+uncertain
    require(after==p['protected_after_if_applied_micro'] and p['current_uncommitted_micro']+amount==p['uncommitted_after_if_applied_micro'],
            'Outside protection and available capacity conservation')
    require(digest(book)==bookhash,'Donor changed during read')
    return {'proposal':p,'proposal_sha256':digest(proposal),'known_micro':known,'uncertain_micro':uncertain,
            'budget_micro':{'cap':before+p['current_uncommitted_micro'],'protected_before':before,'protected_after':after,
                            'uncommitted_before':p['current_uncommitted_micro'],'uncommitted_after':p['uncommitted_after_if_applied_micro']}}


def apply_release(root, proposal, authorization, receipt_path, lease, fault=lambda stage:None):
    """Future explicitly authorized release; never used against production in engineering.

    The authorization must bind the later review, immutable proposal, native locks,
    and current registry head. It is not created by this module. A stale head or any
    existing donor intent fails closed before mutation. No automatic retry exists.
    """
    root=Path(root).resolve();receipt_path=Path(receipt_path).resolve()
    require(lease.active and lease.root==root and lease.paths==sorted(str(_local(root,p)) for p in LOCKS), 'Actual shared native lease required')
    require(receipt_path.is_relative_to(root),'Receipt escapes root')
    p=read(proposal);intent_path=_local(root,f'{NAMESPACE}/{p["donor_closed_book_sha256"]}.json')
    require(not intent_path.exists(),'Existing donor intent: reconcile only, never retry')
    require(not receipt_path.exists(),'Write-once receipt path already exists')
    require(authorization.get('release_application_authorized') is True and authorization.get('disposition')=='release'
            and authorization.get('paid_calls_authorized') is False,'Specific later release authorization required')
    require(authorization.get('proposal_sha256')==digest(proposal)
            and authorization.get('registry_before_sha256')==p['registry_observed_sha256']
            and authorization.get('shared_lock_paths')==lease.paths, 'Authority/head/lease binding')
    sources=authorization.get('review_source_hashes',{})
    require(sources and all(digest(_local(root,path))==h for path,h in sources.items()),'Bound review/owner evidence required')
    verified=proof(root,proposal,admission=True);registry=_local(root,REGISTRY)
    before=inspect_registry(root);before_hash=digest(registry)
    require(before_hash==p['registry_observed_sha256'],'Registry drift before transaction')
    require(all(r['donor']!=p['donor_closed_book_sha256'] for r in before['snapshot']['claims']),'Donor already consumed')
    existing_keys={r['key'] for r in before['snapshot']['reservations']}
    require(not existing_keys.intersection(p['claim_descriptor']['reservation_keys']),'Reservation already consumed')
    intent={'version':'exclusive-reservation-release-intent-multidonor-v1','disposition':'release',
            'donor_closed_book_sha256':p['donor_closed_book_sha256'],'claim_id':p['claim_id'],
            'proposal_sha256':digest(proposal),'authorization_sha256':sha(authorization),
            'registry_before_sha256':before_hash,'prior_registry_rows_sha256':before['rows_sha256'],
            'reservation_keys':p['claim_descriptor']['reservation_keys'],'amount_micro':p['amount_micro'],
            'lease_id':lease.identity,'at':time.time(),'effect':'Intent credits zero; no overwrite, deletion or retry.'}
    _write_once(intent_path,intent);fault('after_intent')
    receipt={'version':'committed-reservation-release-multidonor-v1','state':'APPLIED','disposition':'release',
             'claim_id':p['claim_id'],'donor_closed_book_sha256':p['donor_closed_book_sha256'],
             'proposal_sha256':digest(proposal),'intent_path':str(intent_path.relative_to(root)),
             'intent_sha256':digest(intent_path),'registry_path':REGISTRY,'registry_before_sha256':before_hash,
             'prior_claim_ids':sorted(before['claim_amounts']),'prior_registry_rows_sha256':before['rows_sha256'],
             'amount_micro':p['amount_micro'],'reservation_keys':p['claim_descriptor']['reservation_keys'],
             'budget_micro':verified['budget_micro'],
             'retained':{'donor_known_cost_micro':verified['known_micro'],'donor_unproven_full_reserves_micro':verified['uncertain_micro'],
                         'outside_protection_micro':p['retained_outside_protection_micro'],
                         'full_remeasure_ceiling_within_outside_micro':p['full_remeasure_ceiling_within_outside_micro']},
             'authorization_sha256':sha(authorization),'lease_id':lease.identity,'lease_paths':lease.paths,
             'lease_started_at':lease.started_at,'committed_at':time.time(),'paid_calls':0,'donor_mutations':0,'new_pilot_admitted':False}
    db=sqlite3.connect(registry,isolation_level=None);db.row_factory=sqlite3.Row
    try:
        db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        require(_verify_db(root,db)['rows_sha256']==before['rows_sha256'],'Registry changed under lease')
        db.execute('INSERT INTO claims VALUES(?,?,?,?,?,?)',(p['claim_id'],p['donor_closed_book_sha256'],digest(proposal),digest(intent_path),encoded(receipt).decode(),sha(receipt)))
        for r in p['reservations']:
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?)',(r['donor_closed_book_sha256'],r['slot_id'],r['reservation_kind'],p['claim_id'],r['amount_micro'],r['reservation_key_sha256']))
        db.executemany('INSERT INTO entries VALUES(?,?,?)',[(p['claim_id'],'donor_unused_capacity',-p['amount_micro']),(p['claim_id'],'available_allowance',p['amount_micro'])])
        after=_verify_db(root,db)
        require(after['total_released_micro']==before['total_released_micro']+p['amount_micro'],'Cross-donor conservation')
        fault('before_commit');db.execute('COMMIT');fault('after_commit')
    except BaseException:
        if db.in_transaction:db.execute('ROLLBACK')
        raise
    finally:db.close()
    _fsync_dir(registry.parent)
    require(reconcile_release(root,proposal)==receipt,'Committed state independent reconciliation')
    fault('before_receipt');_write_once(receipt_path,receipt)
    return receipt


def reconcile_release(root,proposal):
    """Read-only inspection: a missing claim yields zero; sidecars/ambiguity fail closed."""
    root=Path(root).resolve();verified=proof(root,proposal,admission=False);p=verified['proposal']
    intent_path=_local(root,f'{NAMESPACE}/{p["donor_closed_book_sha256"]}.json')
    require(intent_path.exists(),'No intent to reconcile')
    intent=read(intent_path)
    require(intent['claim_id']==p['claim_id'] and intent['proposal_sha256']==digest(proposal)
            and intent['disposition']=='release','Intent does not match claim')
    registry=_local(root,REGISTRY);before_hash=digest(registry);audit=inspect_registry(root)
    result=audit['receipts'].get(p['claim_id'])
    if result is None:
        require(before_hash==p['registry_observed_sha256'],'Orphan intent with changed head; review required')
        return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
    require(result['registry_before_sha256']==p['registry_observed_sha256']
            and result['amount_micro']==p['amount_micro'] and result['budget_micro']==verified['budget_micro'], 'Claim proof/receipt mismatch')
    expected={(r['donor_closed_book_sha256'],r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']}
    observed={(r['donor'],r['slot'],r['kind'],r['amount'],r['key']) for r in audit['snapshot']['reservations'] if r['claim_id']==p['claim_id']}
    require(observed==expected,'Committed reservation/proposal mismatch')
    require(result['retained']=={'donor_known_cost_micro':verified['known_micro'],
            'donor_unproven_full_reserves_micro':verified['uncertain_micro'],
            'outside_protection_micro':p['retained_outside_protection_micro'],
            'full_remeasure_ceiling_within_outside_micro':p['full_remeasure_ceiling_within_outside_micro']},
            'Committed protection differs from immutable donor proof')
    require(digest(registry)==before_hash,'Registry changed during read-only reconciliation')
    return result
