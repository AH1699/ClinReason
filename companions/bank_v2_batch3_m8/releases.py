"""Reviewed multi-donor apply transaction; Batch 3 donor proof and copy-only reconciliation.
The apply() transaction is byte-identical to revision 6. Only donor proof and
read-only reconciliation routing differ; intent/uniqueness/conservation stay intact.
"""
import json,sqlite3,time,shutil,tempfile
from pathlib import Path
from .common import *
from companions.bank_v2_m5 import release_registry as registry
from companions.bank_v2_batch2_r6.storage import BlobStore, REF

def inspect_registry_copy(root):
 source=local(root,registry.REGISTRY);registry._closed(source);before=file_hash(source)
 with tempfile.TemporaryDirectory(prefix='batch3-registry-read-') as d:
  copy=Path(d)/'registry.sqlite';shutil.copyfile(source,copy)
  require(file_hash(copy)==before==file_hash(source),'Stable byte copy of registry')
  with registry._ro(copy) as db:audit=registry._verify_db(root,db)
 require(file_hash(source)==before,'Stable registry during copy audit')
 return audit

def journal_proof(root,p):
 book=local(root,p['copy_book']);source=local(root,p['source_book'])
 require(book!=source and file_hash(book)==file_hash(source)==p['donor_closed_book_sha256']==DONOR_SHA,'Exact donor byte copy only')
 refs={}
 def collect(v):
  if isinstance(v,dict):
   if REF in v:refs[v[REF]]=v
   else:
    for x in v.values():collect(x)
  elif isinstance(v,list):
   for x in v:collect(x)
 with sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  require(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'Copied donor integrity')
  hashes={n:{} for n in ('meta','slots','attempts')};previous='0'*64;count=0
  for count,(seq,prev,body,h) in enumerate(db.execute('SELECT seq,previous,body,hash FROM events ORDER BY seq'),1):
   event=json.loads(body);collect(event);require(seq==count==event['seq'] and previous==prev==event['previous'] and digest(event)==h,'Copied donor event chain')
   for name,values in event['delta'].items():
    require(name in hashes,'Known donor table')
    for k,v in values.items():hashes[name][k]=digest(v)
   previous=h
  for name,expected in hashes.items():require(expected=={k:digest(json.loads(v)) for k,v in db.execute('SELECT * FROM '+name)},'Replay equals closed copy rows')
  meta={k:json.loads(v) for k,v in db.execute("SELECT k,v FROM meta WHERE k IN ('closed','plan','held_micro')")}
  require(meta['closed'] is True and count==428,'Exact closed revision-6 donor')
  attempts=[json.loads(v) for _,v in db.execute('SELECT * FROM attempts')]
 for ref in refs.values():BlobStore(source.parent).verify(ref) # Ordinary immutable-file reads, no source SQLite.
 plan=meta['plan'];specs={s['id']:s for s in plan['slots']};rows=[]
 def add(sid,kind,amount,provider):
  key={'donor_closed_book_sha256':DONOR_SHA,'slot_id':sid,'reservation_kind':kind}
  rows.append({**key,'reservation_key_sha256':digest(key),'amount_micro':amount,'provider':provider})
 for sid in sorted(plan['sendable_slot_ids']):
  s=specs[sid];named=sid in plan['named_recoveries'];add(sid,'named_recovery' if named else 'first',s['quote_micro'],s['provider'])
  if s['kind']=='judge' and not named:add(sid,'E8_replacement',s['quote_micro'],s['provider'])
 b=plan['recovery_budget']
 for provider,n in b['new_slot_recovery_maximum_counts'].items():
  for i in range(1,n+1):add(f'recovery-pool/{provider}/{i:02d}','first',b['maximum_single_recovery_quote_micro'][provider],provider)
 require(sum(r['amount_micro'] for r in rows)==plan['maximum_hold_micro']==106523997,'Complete donor reservation allocation')
 used=set()
 for a in attempts:
  require(a['outcome'] is not None and (not a['recovery'] or a['slot_id'] in plan['named_recoveries']),'Exact settled history, no unproven pool reuse')
  used.add((a['slot_id'],'named_recovery' if a['recovery'] else 'E8_replacement' if a['replacement'] else 'first'))
 require(len(used)==len(attempts)==211,'Every sent attempt protects one distinct reserve')
 unused=[r for r in rows if (r['slot_id'],r['reservation_kind']) not in used]
 known=sum(a['cost_micro'] or 0 for a in attempts);uncertain=sum(specs[a['slot_id']]['quote_micro'] for a in attempts if a['cost_micro'] is None)
 require(known==7131704 and uncertain==86678 and meta['held_micro']==59779530,'Exact known and full UNKNOWN protection')
 require(sum(r['amount_micro'] for r in unused)==RELEASE and meta['held_micro']-RELEASE==known+uncertain==DONOR_RETAINED,'No sent margins released')
 require(file_hash(book)==file_hash(source)==DONOR_SHA,'Source and copy unchanged')
 return unused

def proof(root,proposal):
 p=read(proposal);require(p['state']=='PROPOSED_NOT_APPLIED' and p['disposition']=='release' and p['release_application'] is False,'Exact reviewed proposal')
 rows=journal_proof(root,p);require(rows==p['units'] and len(rows)==p['reservation_count']==169 and p['amount_micro']==RELEASE,'All and only 169 reviewed units')
 require(p['retained_known_and_unknown_micro']==DONOR_RETAINED and p['sent_margin_release_micro']==0,'Retain all sent and UNKNOWN protection')
 require(all(r['reservation_kind'] in ('first','E8_replacement') for r in rows),'Reviewed registry schema, no new reservation kinds')
 before=read(WORK/'REGISTRY_BEFORE.json')
 desc={'donor_closed_book_sha256':DONOR_SHA,'disposition':'release','amount_micro':RELEASE,'reservation_keys':sorted(r['reservation_key_sha256'] for r in rows)}
 return {**p,'reservations':rows,'claim_descriptor':desc,'claim_id':'batch2-r6-never-sent-'+digest(desc),
  'required_prior_claim_ids':before['claim_ids'],'registry_path':registry.REGISTRY,'retained_donor_protection_micro':DONOR_RETAINED,
  'budget_micro':{'cap':PRIOR_CAP,'protected_before':PROTECTED,'protected_after':RETAINED,'uncommitted_before':PRIOR_CAP-PROTECTED,'uncommitted_after':PRIOR_CAP-RETAINED}}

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
 path=local(root,registry.REGISTRY);head=file_hash(path);audit=inspect_registry_copy(root);receipt=audit['receipts'].get(p['claim_id'])
 if receipt is None:
  require(head==intent['registry_before_sha256'],'Ambiguous orphan head; owner review required');return {'state':'INTENT_ONLY_NO_CREDIT','amount_micro':0}
 require(receipt['proposal_sha256']==file_hash(proposal) and receipt['budget_micro']==p['budget_micro'] and receipt['amount_micro']==p['amount_micro'] and receipt['retained_donor_protection_micro']==p['retained_donor_protection_micro'] and receipt['sent_settlement_margin_released_micro']==0,'Receipt/proof binding')
 actual={(r['slot'],r['kind'],r['amount'],r['key']) for r in audit['snapshot']['reservations'] if r['claim_id']==p['claim_id']}
 require(actual=={(r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']},'Exclusive unit set')
 require(file_hash(path)==head,'Registry stable during read');return receipt
