"""Never-sent-only JSON-journal donor adapter, appending the existing registry.

No application on import, preparation or launch. Future application needs its
own owner/review authorization and established shared lease. No sent margin.
"""
from collections import defaultdict
from pathlib import Path
import json,sqlite3,time
from .common import read,save,file_hash,require,digest,local,PROTECTED
from companions.bank_v2_m5 import release_registry as registry


def journal_proof(root,p):
 book=local(root,p['donor_book_path']);registry._closed(book)
 require(file_hash(book)==p['donor_closed_book_sha256'],'Donor pin')
 with registry._ro(book) as db:
  require({r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}=={'meta','slots','attempts','events'},'Exact JSON journal schema')
  require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Donor integrity')
  state={'meta':{},'slots':{},'attempts':{}};previous='0'*64;count=0
  for count,row in enumerate(db.execute('SELECT seq,previous,body,hash FROM events ORDER BY seq'),1):
   seq,prev,body,h=row;e=json.loads(body)
   require(seq==count==e['seq'] and prev==previous==e['previous'] and digest(e)==h,'Independent event replay')
   for name,delta in e['delta'].items():require(name in state,'Known table');state[name].update(delta)
   previous=h
  tables={n:{k:json.loads(v) for k,v in db.execute('SELECT * FROM '+n)} for n in state}
  require(count>0 and state==tables,'Journal equals tables')
 require(state['meta']['closed'] is True and all(a['outcome'] is not None for a in state['attempts'].values()),'Closed drained donor')
 plan=state['meta']['plan'];specs={s['id']:s for s in plan['slots']}
 require(digest(plan)==state['meta']['plan_hash'] and len(specs)==24 and plan['maximum_hold_micro']==4160544,'Exact closed measurement admission')
 require(all(s['kind']=='judge' and s['provider']=='minimax' and s['quote_micro']==86678 for s in specs.values()),'MiniMax 24 by two reservations only')
 held=plan['maximum_hold_micro'];by_slot=defaultdict(list)
 for a in state['attempts'].values():
  require(a['slot_id'] in specs and a['provider']=='minimax' and a['kind']=='judge','Attempt belongs to admitted slot')
  by_slot[a['slot_id']].append(a)
  if a['cost_micro'] is not None:
   require(type(a['cost_micro']) is int and 0<=a['cost_micro']<=86678,'Known bounded cost');held-=86678-a['cost_micro']
 require(held==state['meta']['held_micro'],'Independent hold conservation')
 eligible=[]
 for sid,s in sorted(specs.items()):
  attempts=by_slot[sid];first=[a for a in attempts if not a['replacement']];extra=[a for a in attempts if a['replacement']]
  require(len(first)==1 and len(extra)<=1,'Exactly one first; at most one E8')
  if not extra:
   key={'donor_closed_book_sha256':p['donor_closed_book_sha256'],'slot_id':sid,'reservation_kind':'E8_replacement'}
   eligible.append({**key,'reservation_key_sha256':digest(key),'amount_micro':86678,'provider':'minimax','first_attempt_ids':[first[0]['id']],'replacement_attempt_ids':[]})
 require(file_hash(book)==p['donor_closed_book_sha256'],'Donor stable during proof')
 return {'units':eligible,'amount_micro':sum(r['amount_micro'] for r in eligible),'retained_full_measurement_protection_micro':4160544-sum(r['amount_micro'] for r in eligible),'event_head':previous,'events':count}


def proof(root,proposal):
 p=read(proposal)
 require(p['state']=='PROPOSED_UNAPPLIED' and p['disposition']=='release' and p['adapter']=='measurement-json-journal-unsent-E8-v1','Reviewed release-only JSON adapter')
 require(p['actual_release_micro']==0 and p['registry_path']==registry.REGISTRY,'Proposal credits nothing')
 for rel,h in p['proof_sources'].items():require(file_hash(local(root,rel))==h,'Pinned donor/readout source drift')
 x=journal_proof(root,p)
 require(p['reservations']==x['units'] and p['amount_micro']==x['amount_micro'] and p['reservation_count']==len(x['units']),'All and only never-sent E8 units; no margins')
 require(p['retained_full_measurement_protection_micro']==x['retained_full_measurement_protection_micro'],'All sent reserve margins retained')
 desc=p['claim_descriptor'];require(desc['donor_closed_book_sha256']==p['donor_closed_book_sha256'] and desc['disposition']=='release' and desc['amount_micro']==p['amount_micro'] and desc['reservation_keys']==sorted(r['reservation_key_sha256'] for r in p['reservations']) and p['claim_id']=='batch2-unsent-E8-'+digest(desc),'Content-derived exclusive claim')
 b=p['budget_micro'];require(b['cap']==300000000 and b['protected_before']-p['amount_micro']==b['protected_after'] and b['uncommitted_before']+p['amount_micro']==b['uncommitted_after'] and b['protected_before']+b['uncommitted_before']==b['protected_after']+b['uncommitted_after']==b['cap'],'No cap mutation or double credit')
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
 receipt={'version':'committed-reservation-release-multidonor-v1','state':'APPLIED','disposition':'release','claim_id':p['claim_id'],'donor_closed_book_sha256':p['donor_closed_book_sha256'],'proposal_sha256':file_hash(proposal),'intent_path':str(intent_path.relative_to(root)),'intent_sha256':file_hash(intent_path),'registry_path':registry.REGISTRY,'registry_before_sha256':head,'prior_claim_ids':sorted(before['claim_amounts']),'prior_registry_rows_sha256':before['rows_sha256'],'amount_micro':p['amount_micro'],'reservation_keys':p['claim_descriptor']['reservation_keys'],'budget_micro':p['budget_micro'],'authorization_sha256':digest(a),'lease_id':lease.identity,'lease_paths':lease.paths,'committed_at':time.time(),'paid_calls':0,'donor_mutations':0,'retained_full_measurement_protection_micro':p['retained_full_measurement_protection_micro'],'sent_settlement_margin_released_micro':0}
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
 require(receipt['proposal_sha256']==file_hash(proposal) and receipt['budget_micro']==p['budget_micro'] and receipt['amount_micro']==p['amount_micro'] and receipt['retained_full_measurement_protection_micro']==p['retained_full_measurement_protection_micro'] and receipt['sent_settlement_margin_released_micro']==0,'Receipt/proof binding')
 actual={(r['slot'],r['kind'],r['amount'],r['key']) for r in audit['snapshot']['reservations'] if r['claim_id']==p['claim_id']}
 require(actual=={(r['slot_id'],r['reservation_kind'],r['amount_micro'],r['reservation_key_sha256']) for r in p['reservations']},'Exclusive unit set')
 require(file_hash(path)==head,'Registry stable during read');return receipt
