"""Established exclusive registry application, adapted to the closed Batch 2 donor.

No application on preparation/import. The functions require a separate future
owner instruction and the actual shared lease. The current package is proposal only.
"""
import json,sqlite3,time
from pathlib import Path
from .common import *
from companions.bank_v2_m5 import release_registry as registry


def journal_proof(root,p):
 book=local(root,p['donor_book_path']);source=local(root,p['donor_source_book_path'])
 require(book!=source and file_hash(book)==file_hash(source)==p['donor_closed_book_sha256']==DONOR_SHA,'Exact donor byte copy; never open source SQLite')
 from .storage import BlobStore,REF
 from .reservations import donor_unused
 store=BlobStore(book.parent);refs={}
 def collect(v):
  if isinstance(v,dict):
   if REF in v:refs[v[REF]]=v
   else:
    for child in v.values():collect(child)
  elif isinstance(v,list):
   for child in v:collect(child)
 with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied donor integrity')
  hashes={n:{} for n in ('meta','slots','attempts')};previous='0'*64;count=0
  for count,(seq,prev,body,h) in enumerate(db.execute('SELECT seq,previous,body,hash FROM events ORDER BY seq'),1):
   event=json.loads(body);collect(event);require(seq==count==event['seq'] and previous==prev==event['previous'] and digest(event)==h,'Copied donor event chain')
   for name,values in event['delta'].items():
    require(name in hashes,'Known donor table')
    for k,v in values.items():hashes[name][k]=digest(v)
   previous=h
  for name,expected in hashes.items():
   require(expected=={k:digest(json.loads(v)) for k,v in db.execute('SELECT * FROM '+name)},'Replay equals closed copy rows')
  meta={k:json.loads(v) for k,v in db.execute("SELECT k,v FROM meta WHERE k IN ('closed','plan','held_micro')")}
  require(meta['closed'] is True and count==822,'Exact closed donor')
  attempts=[{k:a[k] for k in ('slot_id','replacement','cost_micro','outcome','recovery')} for a in (json.loads(v) for _,v in db.execute('SELECT * FROM attempts'))]
 for ref in refs.values():store.verify(ref)
 rows=donor_unused(meta['plan'],attempts);specs={s['id']:s for s in meta['plan']['slots']}
 known=sum(a['cost_micro'] or 0 for a in attempts)
 uncertain=sum(specs[a['slot_id']]['quote_micro'] for a in attempts if a['cost_micro'] is None)
 held=meta['plan']['maximum_hold_micro']-sum(specs[a['slot_id']]['quote_micro']-a['cost_micro'] for a in attempts if a['cost_micro'] is not None)
 require(held==meta['held_micro']==202445128 and known==12791417 and uncertain==634900,'Conserve donor held/known/unproven amounts')
 require(held-RELEASE==known+uncertain==DONOR_RETAINED,'Never release sent costs, uncertain charges or settlement margins')
 require(file_hash(book)==file_hash(source)==DONOR_SHA,'Source and copy unchanged')
 return rows


def proof(root,proposal):
 p=read(proposal)
 require(p['state']=='PROPOSED_UNAPPLIED' and p['adapter']=='batch2-closed-cas-unused-recovery-reserves-v1' and p['disposition']=='release','Exact proposal route')
 require(p['actual_release_micro']==0 and p['registry_path']==registry.REGISTRY,'Proposal credits nothing')
 for rel,h in p['proof_sources'].items():require(file_hash(local(root,rel))==h,'Donor source changed')
 rows=journal_proof(root,p);require(rows==p['reservations'] and p['amount_micro']==RELEASE and p['reservation_count']==638,'Exact reservation set')
 require(p['retained_donor_protection_micro']==DONOR_RETAINED and p['sent_settlement_margin_released_micro']==0,'Known costs and unknown reserves protected')
 desc={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(r['reservation_key_sha256'] for r in rows)}
 require(desc==p['claim_descriptor'] and p['claim_id']=='batch2-r5-never-sent-'+digest(desc),'Exclusive content-derived claim')
 b=p['budget_micro'];require(b=={'cap':CAP,'protected_before':PROTECTED,'protected_after':RETAINED,'uncommitted_before':CAP-PROTECTED,'uncommitted_after':CAP-RETAINED},'Unchanged cap, proposed-only release arithmetic')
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
 path=local(root,registry.REGISTRY);head=file_hash(path);audit=registry.inspect_registry(root);receipt=audit['receipts'].get(p['claim_id'])
 if receipt is None:
  require(head==intent['registry_before_sha256'],'Ambiguous orphan head; owner review required');return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
 require(receipt['proposal_sha256']==file_hash(proposal) and receipt['budget_micro']==p['budget_micro'] and receipt['amount_micro']==p['amount_micro'] and receipt['retained_donor_protection_micro']==p['retained_donor_protection_micro'] and receipt['sent_settlement_margin_released_micro']==0,'Receipt/proof binding')
 actual={(r['slot'],r['kind'],r['amount'],r['key']) for r in audit['snapshot']['reservations'] if r['claim_id']==p['claim_id']}
 require(actual=={(r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']},'Exclusive unit set')
 require(file_hash(path)==head,'Registry stable during read');return receipt
