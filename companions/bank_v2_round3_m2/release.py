"""Exclusive release overlay; never changes the closed donor or sends a request.

Intent alone credits zero. A committed registry transaction is the authority.
Every retry fails closed at the donor intent. Reconciliation is read-only.
"""
from contextlib import ExitStack
from pathlib import Path
from collections import defaultdict
import fcntl
import json
import os
import sqlite3
import time
from .common import ROOT, WORK, M1, PARENT, read, save, sha, digest, require, encoded


def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


class M2Lease:
    def __init__(self,paths):
        self.paths=sorted(str(Path(p).resolve()) for p in paths);self.active=False
        self.identity=sha({'paths':self.paths,'pid':os.getpid(),'at':time.time_ns()})
    def __enter__(self):
        require(not self.active and len(self.paths)==2 and len(set(self.paths))==2,'Both shared native capacity locks required')
        self.stack=ExitStack()
        try:
            for name in self.paths:
                stream=self.stack.enter_context(open(name,'a+b'))
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.active=True;self.started_at=time.time();return self
        except BaseException:self.stack.close();raise
    def __exit__(self,*args):self.active=False;self.stack.close()


def proof(root,proposal,protocol):
    root=Path(root);p=read(proposal);t=read(protocol)
    require(digest(proposal)==t['proposal_sha256'] and p['claim_id']==t['claim_id'],'Reviewed proposal/protocol binding')
    require(p['claim_id']=='round3-unsent-capacity-'+sha(p['claim_descriptor']),'Content-derived claim identity')
    require(p['state']=='PROPOSED_UNAPPLIED' and not p['active'],'Only the unchanged signed-off proposal')
    for path,h in p['proof_sources'].items():require(digest(root/path)==h,'Release source drift: '+path)
    book=root/p['donor_book_path'];book_hash=p['donor_closed_book_sha256']
    require(digest(book)==book_hash and not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Closed immutable donor')
    with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row
        rows=[dict(r) for r in db.execute('SELECT * FROM attempts')]
        slots=[dict(r) for r in db.execute('SELECT * FROM slots')]
        meta=dict(db.execute('SELECT * FROM meta').fetchone())
    require(len(rows)==p['closed_attempts'] and len(slots)==p['planned_slots'] and all(r['state'] in ('accepted','rejected','unknown','provider_content_block','transport_unknown') for r in rows),'Only terminal closed attempts')
    by_slot=defaultdict(list)
    for r in rows:by_slot[r['slot']].append(r)
    eligible={}
    for s in slots:
        attempts=by_slot[s['id']]
        for kind,allowed in [('first',not attempts),('E8_replacement',s['kind']=='judge' and not any(r['parent'] for r in attempts))]:
            if allowed:eligible[(s['id'],kind)]=(s['quote'],s['provider'])
    rs=p['reservations'];observed={(r['slot_id'],r['reservation_kind']):(r['amount_micro'],r['provider']) for r in rs}
    require(len(observed)==len(rs)==p['reservation_count'] and observed==eligible,'All and only proven-unsent reservation units')
    for r in rs:
        require(r['donor_closed_book_sha256']==book_hash and r['reservation_key_sha256']==sha({k:r[k] for k in ('donor_closed_book_sha256','slot_id','reservation_kind')}),'Reservation identity')
        attempts=by_slot[r['slot_id']]
        require(r['provenance']['first_attempt_ids']==[a['id'] for a in attempts if a['parent'] is None] and r['provenance']['replacement_attempt_ids']==[a['id'] for a in attempts if a['parent'] is not None],'Attempt provenance')
    amount=sum(r['amount_micro'] for r in rs);b=p['budget_micro'];retained=p['retained']
    require(amount==p['amount_micro']==p['claim_descriptor']['amount_micro'] and p['claim_descriptor']['donor_closed_book_sha256']==book_hash,'Amount and donor descriptor')
    require(sorted(r['reservation_key_sha256'] for r in rs)==p['claim_descriptor']['reservation_keys'],'All descriptor reservation keys')
    known=sum(r['cost'] for r in rows if r['cost'] is not None)
    uncertain=sum(r['quote'] for r in rows if r['cost'] is None)
    require(known==retained['donor_known_cost_micro'] and uncertain==retained['donor_unproven_full_reserves_micro'],'Sent and unproven cost retained in full')
    require(meta['held']==b['donor_commitment_before'] and meta['held']-amount==b['donor_commitment_after_if_applied']==known+uncertain,'Donor conservation')
    outside=retained['outside_protection_micro']
    require(outside+meta['held']==b['protected_before'] and outside+known+uncertain==b['protected_after_release_if_applied'],'Outside historical protection unchanged')
    require(b['cap']-b['protected_before']==b['uncommitted_before'] and b['uncommitted_before']+amount==b['uncommitted_after_release_if_applied'],'Available allowance conservation')
    require(digest(book)==book_hash,'Read-only donor recheck')
    expected_intent='work/bank-v2-pilot-capacity-transfers-v1/'+book_hash+'.json'
    require(t['exclusive_intent_path']==expected_intent and t['future_allocation_registry_path']=='work/bank-v2-pilot-capacity-transfers-v1/allocation-authority.sqlite','Same exclusive namespace as old transfer path')
    return p,t


SCHEMA=[
 'CREATE TABLE claims(claim_id TEXT PRIMARY KEY, donor TEXT NOT NULL UNIQUE, proposal TEXT NOT NULL, intent TEXT NOT NULL, receipt TEXT NOT NULL, receipt_sha256 TEXT NOT NULL)',
 'CREATE TABLE reservations(donor TEXT NOT NULL, slot TEXT NOT NULL, kind TEXT NOT NULL, claim_id TEXT NOT NULL REFERENCES claims(claim_id), amount INTEGER NOT NULL CHECK(amount>0), key TEXT NOT NULL UNIQUE, PRIMARY KEY(donor,slot,kind))',
 'CREATE TABLE entries(claim_id TEXT NOT NULL REFERENCES claims(claim_id), account TEXT NOT NULL, delta INTEGER NOT NULL, PRIMARY KEY(claim_id,account))']


def apply(root,proposal,protocol,authorization,receipt_path,lease,fault=lambda stage:None):
    require(lease.active,'Shared M2 lease required')
    root=Path(root);p,t=proof(root,proposal,protocol)
    require(authorization['disposition']=='release' and authorization['unpaid_M2_authorized'] is True and authorization['paid_go'] is False,'Only authorized unpaid release')
    require(authorization['proposal_sha256']==digest(proposal) and authorization['protocol_sha256']==digest(protocol),'Release authorization binding')
    require(sorted(str(Path(p).resolve()) for p in authorization['shared_lock_paths'])==lease.paths,'Actual shared lock identity')
    for path,h in authorization['source_hashes'].items():require(digest(root/path)==h,'Review/owner/test authority drift')
    intent_path=root/t['exclusive_intent_path'];registry=root/t['future_allocation_registry_path']
    require(not intent_path.exists(),'Existing donor claim: stop and reconcile, never retry')
    require(not Path(receipt_path).exists(),'Write-once release receipt')
    if registry.exists():
        with sqlite3.connect(registry.as_uri()+'?mode=ro',uri=True) as db:
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            require(not tables or tables=={'claims','reservations','entries'},'Unknown allocation registry schema')
            if tables:require(db.execute('SELECT COUNT(*) FROM claims').fetchone()[0]==0,'Prior allocation exists; reviewed aggregate reconciliation required')
    intent={'version':'exclusive-reservation-release-intent-v1','disposition':'release','donor_closed_book_sha256':p['donor_closed_book_sha256'],
        'claim_id':p['claim_id'],'proposal_sha256':digest(proposal),'authorization_sha256':sha(authorization),
        'reservation_keys':p['claim_descriptor']['reservation_keys'],'amount_micro':p['amount_micro'],
        'lease_id':lease.identity,'at':time.time(),'effect':'Intent alone credits zero; never overwrite/delete/retry.'}
    save(intent_path,intent);fsync_dir(intent_path.parent);fsync_dir(intent_path.parent.parent)
    fault('after_intent')
    receipt={'version':'committed-reservation-release-v1','state':'APPLIED','disposition':'release','claim_id':p['claim_id'],
        'donor_closed_book_sha256':p['donor_closed_book_sha256'],'proposal_sha256':digest(proposal),'protocol_sha256':digest(protocol),
        'intent_path':str(intent_path.relative_to(root)),'intent_sha256':digest(intent_path),'registry_path':str(registry.relative_to(root)),
        'amount_micro':p['amount_micro'],'reservation_keys':p['claim_descriptor']['reservation_keys'],
        'budget_micro':p['budget_micro'],'retained':p['retained'],'lease_id':lease.identity,
        'lease_paths':lease.paths,'lease_started_at':lease.started_at,'committed_at':time.time(),
        'authorization_sha256':sha(authorization),'paid_calls':0,'new_pilot_admitted':False,'donor_mutations':0}
    db=sqlite3.connect(registry,isolation_level=None)
    try:
        db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='claims'").fetchone():
            for statement in SCHEMA:db.execute(statement)
        db.execute('INSERT INTO claims VALUES(?,?,?,?,?,?)',(p['claim_id'],p['donor_closed_book_sha256'],digest(proposal),digest(intent_path),encoded(receipt).decode(),sha(receipt)))
        for r in p['reservations']:
            db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?)',(p['donor_closed_book_sha256'],r['slot_id'],r['reservation_kind'],p['claim_id'],r['amount_micro'],r['reservation_key_sha256']))
        db.executemany('INSERT INTO entries VALUES(?,?,?)',[(p['claim_id'],'donor_unused_capacity',-p['amount_micro']),(p['claim_id'],'available_allowance',p['amount_micro'])])
        fault('before_commit');db.execute('COMMIT');fault('after_commit')
    except BaseException:
        if db.in_transaction:db.execute('ROLLBACK')
        raise
    finally:db.close()
    fsync_dir(registry.parent)
    actual=reconcile(root,proposal,protocol)
    require(actual==receipt,'Committed registry independently reconciled')
    fault('before_receipt');save(receipt_path,receipt);fsync_dir(Path(receipt_path).parent)
    return receipt


def reconcile(root,proposal,protocol):
    """Read-only. Unknown/orphan intent never becomes a new credit or a retry."""
    root=Path(root);p,t=proof(root,proposal,protocol);intent_path=root/t['exclusive_intent_path'];registry=root/t['future_allocation_registry_path']
    require(intent_path.exists(),'No release intent')
    intent=read(intent_path)
    require(intent['claim_id']==p['claim_id'] and intent['proposal_sha256']==digest(proposal) and intent['disposition']=='release','Matching release intent required')
    if not registry.exists():return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
    require(not any(Path(str(registry)+s).exists() for s in ('-wal','-journal')),'Uncertain registry must close before reconciliation')
    with sqlite3.connect(registry.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='claims'").fetchone():return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
        row=db.execute('SELECT donor,proposal,intent,receipt,receipt_sha256 FROM claims WHERE claim_id=?',(p['claim_id'],)).fetchone()
        if row is None:return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
        receipt=json.loads(row[3]);require(row[:3]==(p['donor_closed_book_sha256'],digest(proposal),digest(intent_path)) and sha(receipt)==row[4],'Committed claim hash binding')
        rs=db.execute('SELECT donor,slot,kind,amount,key FROM reservations WHERE claim_id=?',(p['claim_id'],)).fetchall()
        expected={(r['donor_closed_book_sha256'],r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']}
        require(len(rs)==len(expected) and set(rs)==expected,'Each reservation consumed exactly once')
        entries=dict(db.execute('SELECT account,delta FROM entries WHERE claim_id=?',(p['claim_id'],)))
        require(entries=={'donor_unused_capacity':-p['amount_micro'],'available_allowance':p['amount_micro']},'Balanced debit and credit exactly once')
        require(receipt['amount_micro']==p['amount_micro'] and receipt['budget_micro']==p['budget_micro'] and receipt['retained']==p['retained'],'Receipt allocation conservation')
        require(receipt['disposition']=='release' and receipt['intent_sha256']==digest(intent_path) and receipt['authorization_sha256']==intent['authorization_sha256'],'Receipt/intent authority')
        require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Registry integrity')
    return receipt
