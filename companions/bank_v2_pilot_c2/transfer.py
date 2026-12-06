"""Single-use transfer of exact, still-unsent capacities from an immutable book.

The exclusive claim is an intent, effective only with its matching committed
admission. A crash after claim but before commit fails closed; never delete or
reuse the claim. The parent ledger is never rewritten.
"""
from pathlib import Path
import sqlite3
import os
from .common import ROOT,read,digest,sha,save,require


def validate(authority,plan):
    t=authority['capacity_transfer'];book=ROOT/t['source_book_path']
    require(digest(book)==t['source_book_sha256'],'Transfer source book drift')
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Transfer source must be closed')
    db=sqlite3.connect(book.as_uri()+'?mode=ro&immutable=1',uri=True);db.row_factory=sqlite3.Row
    try:
        rows=[dict(r) for r in db.execute('SELECT * FROM attempts')]
        slots={r['id']:dict(r) for r in db.execute('SELECT * FROM slots')}
        meta=dict(db.execute('SELECT * FROM meta').fetchone())
    finally:db.close()
    require(meta['stop'] and all(r['state']!='intent' for r in rows),'Stopped terminal source required')
    source_plan=read(book.parent.parent/'PLAN.json')
    source_authority=read(book.parent.parent/'AUTHORITY_PROPOSAL.json')
    require(meta['authority_hash']==sha(source_authority),'Source authority binding')
    require(t['untouched_older_protection_micro']==source_authority['protected_current_micro'],'Prior authority cannot be reduced')
    require(t['aggregate_before_micro']==source_authority['protected_current_micro']+meta['held'],'Original aggregate authority binding')
    require(meta['plan_hash']==sha(source_plan),'Source plan binding')
    require(plan['capacity_transfer_sha256']==sha(t),'Plan/authority transfer binding')
    require(set(t['permanently_missing_slots'])==set(source_plan['never_dispatch_slots']),'Permanent dependencies drifted')
    attempted={r['slot'] for r in rows};selected=plan['slots'];ids={s['id'] for s in selected}
    expected=[s for s in source_plan['slots'] if s['id'] not in attempted and s['id'] not in t['permanently_missing_slots']]
    require(selected==expected,'Exact source unsent complement required')
    require(len(ids)==len(selected) and ids==set(t['slot_capacity_micro']),'Exact transfer membership')
    require(not ids&attempted,'Attempted/uncertain slot cannot transfer capacity')
    require(not ids&set(t['permanently_missing_slots']),'Permanently unavailable dependent excluded')
    for s in selected:
        old=slots.get(s['id']);require(old and old['provider']==s['provider'] and old['kind']==s['kind'] and old['quote']==s['quote_micro'],'Exact parent reservation')
        require(t['slot_capacity_micro'][s['id']]==s['quote_micro']*(2 if s['kind']=='judge' else 1),'Exact untouched first/replacement capacity')
    by_provider={p:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in selected if s['provider']==p) for p in ('google','minimax','openrouter')}
    require(t['by_provider_micro']==plan['maximum_hold_by_provider_micro']==by_provider,'Provider transfer capacity binding')
    amount=sum(t['slot_capacity_micro'].values())
    require(amount==t['amount_micro']==plan['maximum_hold_micro'] and amount<=meta['held'],'Transfer amount drift')
    require(t['source_commitment_before_micro']==meta['held'] and t['source_commitment_after_micro']==meta['held']-amount,'Source allocation conservation')
    require(t['aggregate_before_micro']==authority['protected_current_micro']+amount==t['aggregate_after_micro'],'No new aggregate reserve or free allowance')
    require(authority['protected_current_micro']==t['untouched_older_protection_micro']+t['source_commitment_after_micro'],'All remaining protection retained')
    return t


def claim(authority,plan,target_book):
    t=validate(authority,plan);path=Path(t['exclusive_claim_path'])
    value={'version':'unsent-capacity-transfer-claim-v1','transfer_sha256':sha(t),
        'source_book_sha256':t['source_book_sha256'],'target_book':str(Path(target_book).resolve()),
        'plan_sha256':sha(plan),'amount_micro':t['amount_micro'],
        'effect':'Intent only; effective exclusively with matching committed C2 admission. Crash/uncertainty consumes claim without releasing parent capacity.'}
    h=save(path,value) # xb: one claim for this closed source book, under shared lease
    # Persist both the claim entry and a newly created registry directory before
    # the SQLite admission can commit. Unsupported fsync fails closed.
    for directory in (path.parent,path.parent.parent):
        fd=os.open(directory,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    return {'claim_path':str(path),'claim_sha256':h,'transfer_sha256':sha(t),'amount_micro':t['amount_micro']}


def replay(receipt,authority,plan,target_book):
    t=validate(authority,plan)
    require(receipt['claim_path']==t['exclusive_claim_path'] and receipt['claim_sha256']==digest(receipt['claim_path']),'Exclusive transfer claim changed')
    c=read(receipt['claim_path'])
    require(c['target_book']==str(Path(target_book).resolve()) and c['plan_sha256']==sha(plan),'Transfer bound to another admission')
    require(receipt['transfer_sha256']==c['transfer_sha256']==sha(t) and receipt['amount_micro']==c['amount_micro']==t['amount_micro'],'Transfer receipt mismatch')
    return True
