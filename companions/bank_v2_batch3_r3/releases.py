"""Exact never-sent proof and reviewed transactional release adapter; owner authority required."""
import json,sqlite3,time,shutil,tempfile
from pathlib import Path
from companions.bank_v2_m5 import release_registry as registry
from .common import *
from .reservations import donor_unused

def proof(root=ROOT,proposal=WORK/'RELEASE_PROPOSAL.json'):
    p=read(proposal);book=local(root,p['donor_book_path']);source=local(root,p['donor_source_book_path'])
    require(book!=source and file_hash(book)==file_hash(source)==DONOR_SHA,'Exact donor copy only')
    with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied integrity')
        meta={k:json.loads(v) for k,v in db.execute("SELECT k,v FROM meta WHERE k IN ('closed','plan','held_micro')")}
        attempts=[json.loads(v) for _,v in db.execute('SELECT id,v FROM attempts')]
    require(meta['closed'] and donor_unused(meta['plan'],attempts)==p['reservations'],'Exclusive exact allocation units')
    specs={s['id']:s for s in meta['plan']['slots']}
    known=sum(a['cost_micro'] or 0 for a in attempts);unproven=sum(specs[a['slot_id']]['quote_micro'] for a in attempts if a['cost_micro'] is None)
    require(meta['held_micro']-p['amount_micro']==known+unproven==DONOR_RETAINED,'Sent protection untouched')
    require(p['actual_release_micro']==0 and p['amount_micro']==RELEASE and p['reservation_count']==RESERVATION_COUNT,'Proposal only')
    from companions.bank_v2_batch3_r2.native import NativeRuntime as DonorRuntime
    require(DonorRuntime(book).verify_storage()['replay_equal'],'Copied donor replay and CAS integrity')
    for path,h in p['proof_sources'].items():require(file_hash(local(root,path))==h,'Donor proof source drift')
    desc={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(r['reservation_key_sha256'] for r in p['reservations'])}
    require(p['claim_descriptor']==desc and p['claim_id']=='batch3-r2-never-sent-'+digest(desc),'Exact exclusive release key')
    require(p['sent_settlement_margin_released_micro']==0 and p['retained_donor_protection_micro']==DONOR_RETAINED,'Sent protection')
    return p


def apply(root,proposal,authorization,receipt_path,lease,fault=lambda stage:None):
 root=Path(root).resolve();p=proof(root,proposal);receipt_path=Path(receipt_path).resolve()
 require(lease.active and lease.root==root and lease.paths==sorted(str(local(root,s)) for s in registry.LOCKS),'Actual shared lease required')
 require(receipt_path.is_relative_to(root) and not receipt_path.exists(),'Write-once local receipt')
 intent_path=local(root,f'{registry.NAMESPACE}/{p["donor_closed_book_sha256"]}.json')
 require(not intent_path.exists(),'Existing exclusive donor intent: reconcile only, never retry')
 a=authorization
 require(a.get('release_application_authorized') is True and a.get('paid_calls_authorized') is False and a.get('disposition')=='release','Separate future release authorization')
 require(a.get('proposal_sha256')==file_hash(proposal) and a.get('shared_lock_paths')==lease.paths,'Authorization/proposal/lease binding')
 sources=a.get('review_source_hashes',{});require(sources and all(file_hash(local(root,f))==h for f,h in sources.items()),'Owner/review evidence pins')
 before=registry.inspect_registry(root);path=local(root,registry.REGISTRY);head=file_hash(path)
 require(a.get('registry_before_sha256')==head,'Exact observed registry head')
 require(sorted(before['claim_amounts'])==p['required_prior_claim_ids'],'Exact selected route and release order')
 require(not any(r['donor']==p['donor_closed_book_sha256'] for r in before['snapshot']['claims']),'Donor already consumed')
 require(not {r['key'] for r in before['snapshot']['reservations']}.intersection(p['claim_descriptor']['reservation_keys']),'Exclusive unit already claimed')
 intent={'version':'exclusive-reservation-release-intent-multidonor-v1','disposition':'release','donor_closed_book_sha256':p['donor_closed_book_sha256'],'claim_id':p['claim_id'],'proposal_sha256':file_hash(proposal),'authorization_sha256':digest(a),'registry_before_sha256':head,'prior_registry_rows_sha256':before['rows_sha256'],'reservation_keys':p['claim_descriptor']['reservation_keys'],'amount_micro':p['amount_micro'],'lease_id':lease.identity,'at':time.time(),'effect':'Intent credits zero; never delete or automatically retry.'}
 registry._write_once(intent_path,intent);fault('after_intent')
 receipt={'version':'committed-reservation-release-multidonor-v1','state':'APPLIED','disposition':'release','claim_id':p['claim_id'],'donor_closed_book_sha256':p['donor_closed_book_sha256'],'proposal_sha256':file_hash(proposal),'intent_path':str(intent_path.relative_to(root)),'intent_sha256':file_hash(intent_path),'registry_path':registry.REGISTRY,'registry_before_sha256':head,'prior_claim_ids':sorted(before['claim_amounts']),'prior_registry_rows_sha256':before['rows_sha256'],'amount_micro':p['amount_micro'],'reservation_keys':p['claim_descriptor']['reservation_keys'],'budget_micro':p['budget_micro'],'authorization_sha256':digest(a),'lease_id':lease.identity,'lease_paths':lease.paths,'committed_at':time.time(),'paid_calls':0,'donor_mutations':0,'retained_donor_protection_micro':p['retained_donor_protection_micro'],'sent_settlement_margin_released_micro':0}
 db=sqlite3.connect(path,isolation_level=None);db.row_factory=sqlite3.Row
 try:
  db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE');db.execute('PRAGMA foreign_keys=ON');db.execute('BEGIN IMMEDIATE')
  require(registry._verify_db(root,db)['rows_sha256']==before['rows_sha256'],'Registry changed under lease')
  db.execute('INSERT INTO claims VALUES(?,?,?,?,?,?)',(p['claim_id'],p['donor_closed_book_sha256'],file_hash(proposal),file_hash(intent_path),registry.encoded(receipt).decode(),digest(receipt)))
  for r in p['reservations']:db.execute('INSERT INTO reservations VALUES(?,?,?,?,?,?)',(r['donor_closed_book_sha256'],r['slot_id'],r['reservation_kind'],p['claim_id'],r['amount_micro'],r['reservation_key_sha256']))
  db.executemany('INSERT INTO entries VALUES(?,?,?)',[(p['claim_id'],'donor_unused_capacity',-p['amount_micro']),(p['claim_id'],'available_allowance',p['amount_micro'])])
  require(registry._verify_db(root,db)['total_released_micro']==before['total_released_micro']+p['amount_micro'],'Balanced registry append')
  fault('before_commit');db.execute('COMMIT');fault('after_commit')
 except BaseException:
  if db.in_transaction:db.execute('ROLLBACK')
  raise
 finally:db.close()
 registry._fsync_dir(path.parent);require(reconcile(root,proposal)==receipt,'Independent committed reconciliation');fault('before_receipt');registry._write_once(receipt_path,receipt);return receipt


def reconcile(root,proposal):
 p=proof(root,proposal);intent_path=local(root,f'{registry.NAMESPACE}/{p["donor_closed_book_sha256"]}.json');intent=read(intent_path)
 require(intent['proposal_sha256']==file_hash(proposal) and intent['claim_id']==p['claim_id'] and intent['disposition']=='release','Exclusive intent binding')
 path=local(root,registry.REGISTRY);head=file_hash(path)
 with tempfile.TemporaryDirectory(prefix='batch3-r3-registry-copy-') as tmp:
  copied=Path(tmp)/'registry.sqlite';shutil.copyfile(path,copied)
  require(file_hash(copied)==head==file_hash(path),'Stable registry byte copy')
  with registry._ro(copied) as db:audit=registry._verify_db(Path(root).resolve(),db)
 receipt=audit['receipts'].get(p['claim_id'])
 if receipt is None:
  require(head==intent['registry_before_sha256'],'Ambiguous orphan head; owner review required');return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
 require(receipt['proposal_sha256']==file_hash(proposal) and receipt['budget_micro']==p['budget_micro'] and receipt['amount_micro']==p['amount_micro'] and receipt['retained_donor_protection_micro']==p['retained_donor_protection_micro'] and receipt['sent_settlement_margin_released_micro']==0,'Receipt/proof binding')
 actual={(r['slot'],r['kind'],r['amount'],r['key']) for r in audit['snapshot']['reservations'] if r['claim_id']==p['claim_id']}
 require(actual=={(r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']},'Exclusive unit set')
 require(file_hash(path)==head,'Registry stable during read');return receipt
