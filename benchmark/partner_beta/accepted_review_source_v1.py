"""One immutable, previously accepted public answer; never current-run state.

This loader authenticates a CLOSED source, not a live ledger or authority to
send. The old MiniMax intent is retained, including its identity and exclusions.
"""
import json
from pathlib import Path
import sqlite3

from . import quote_runner_v1 as q
from scripts import assess_saved_minimax_review_v1 as assessment

p,s=q.p,q.s
VERSION='accepted-review-source-v1'
SELF='benchmark/partner_beta/accepted_review_source_v1.py'
RECEIPT='data/audit/quote_runner_v1_verified.json'
RECEIPT_SHA='ade1e2af34c7f0bfd9728595bb22925f59ea6c7e3dfefe5c6066cf74b8475536'


def load():
    # Independently pinned artifacts; no caller path or caller-supplied hashes.
    p.require(p.digest(p.ROOT/RECEIPT)==RECEIPT_SHA,'Source verification receipt changed')
    seal=p.read(p.ROOT/RECEIPT)
    for name,want in seal['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/name)==want,'Verified source-assessment implementation changed')
    proof=assessment.load(assessment.CLOSEOUT,assessment.CLOSEOUT_SHA);ref=proof['archive']
    folder=p.ROOT/'data/fixtures/shared_operator_v1'/assessment.UID
    origin=p.ROOT/'data/provenance/shared_operator_v1'/assessment.UID
    p.require(proof['closed_verified'] and ref['run_id']==assessment.UID and ref['directory']==str(folder),'Wrong source')
    blobs={name:assessment.checked_read.checked(folder/name,want) for name,want in ref['artifact_sha256'].items()}
    registration=json.loads(blobs['registration.json']);closure=json.loads(blobs['closure.json'])
    origin_reg=assessment.checked_read.checked(origin/'registration.json',ref['origin']['registration_sha256'])
    closed=assessment.load(str((origin/'closed.json').relative_to(p.ROOT)),ref['origin']['closure_index_sha256'])
    p.require(origin_reg==blobs['registration.json'] and closed['artifact_sha256']==ref['artifact_sha256'] and
              registration['domain']=='real-project' and not registration['fixture_transport_only'] and
              registration['before_claim'] and registration['no_resume'] and closure['known_operator_closed'] and
              closure['automatic_resume'] is False,'Original source/origin/closure changed')
    for name,want in ref['source_sha256'].items():assessment.checked_read.checked(p.ROOT/name,want)
    dbpath=folder/'execution.sqlite'
    p.require(not any(Path(str(dbpath)+suffix).exists() for suffix in ('-wal','-shm','-journal')),'Source sidecar')
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        p.require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Corrupt immutable source')
        tables={t:{k:json.loads(v) for k,v in db.execute('SELECT id,data FROM '+t)} for t in ('units','requests')}
    plan=registration['plan'];m=plan['manifest'];unit=tables['units'][assessment.UID]
    own=sorted((r for r in tables['requests'].values() if r['unit']==assessment.UID),key=lambda r:r['slot'])
    p.require(unit['state']=='closed' and unit['plan']==plan and unit['closure']==p.sha(closure) and
              closure['request_sha256']=={r['id']:p.sha(r) for r in own} and
              [(r['slot'],r['state']) for r in own]==[(0,'accepted'),(1,'rejected')],'Accepted source or unsent intent changed')
    events=[json.loads(line) for line in blobs['exchange-events.jsonl'].splitlines()]
    p.require({e['body']['request_id'] for e in events}=={r['id'] for r in own},'Unsent source review has exchange events')
    candidate=own[0];row=m['rows'][2]
    accepted,_,_,_=q._evaluate(m,m['rows'][0],candidate['context'],
        {'raw':bytes.fromhex(candidate['outcome']['raw_hex']),'http_status':candidate['outcome']['http_status']})
    p.require(accepted==candidate['value'] and row['kind']=='review_minimax','Original accepted answer differs')
    item=json.loads(p.encoded(s.anchors.template(m['semantic_task']['criterion_id'],m['semantic_task']['language'],accepted['text'])))
    request=q.codec.compose(item,plan['model_identities']['review_minimax'],'minimax','MiniMax-M3',mode='prompt_only',
        max_output_tokens=m['semantic_settings']['review_minimax']['generation']['max_output_tokens'])
    old_ctx=q._context(plan,row,{m['rows'][0]['id']:candidate})
    history_ref=plan['new_grant']['history_source'];history=assessment.load(history_ref['path'],history_ref['sha256'])
    for name,want in history['sources_sha256'].items():assessment.checked_read.checked(p.ROOT/name,want)
    meta=json.loads(registration['metadata_json']);blocks={}
    for key,field in (('logical','logical'),('semantic','semantic'),('payload','payload_sha256')):
        blocks[key]=set(meta['history']['blocked_'+key])|set(history['blocked_'+key])|{r[field] for r in tables['requests'].values()}
    ids={'logical':s.p.logical_id(row['id']),'semantic':row['id'].removeprefix('semantic__'),'payload':p.sha(request['body'])}
    register=assessment.load(assessment.REGISTER,assessment.REGISTER_SHA)
    old_payload=p.sha(old_ctx['payload'])
    for entry in register['records']:
        identity=entry['identity']
        p.require(not(identity.get('canonical_payload_sha256') in (ids['payload'],old_payload) or
                  identity.get('semantic_sha256')==ids['semantic'] or
                  ids['logical'] in {s.p.logical_id(x) for x in identity.get('supported_logical_aliases',[])}),
                  'Registered prior work blocks this original intent')
    p.require(not any(ids[k] in blocks[k] for k in ids) and old_payload not in blocks['payload'],'Retained exclusion blocks source review')
    descriptor={'version':VERSION,'origin_unit':assessment.UID,'candidate_request_id':candidate['id'],
        'closeout_sha256':assessment.CLOSEOUT_SHA,'origin':ref['origin'],'archive_sha256':ref['artifact_sha256'],
        'answer_sha256':assessment.sha(accepted['text'].encode()),'original_job_id':row['id'],
        'original_logical':ids['logical'],'original_semantic':ids['semantic'],'task_sha256':p.sha(m['semantic_task']),
        'definition_sha256':item['definition_sha256'],'reviewer_id':plan['model_identities']['review_minimax'],
        'qv3_body_sha256':request['body_sha256'],'original_unsent_payload_sha256':old_payload,
        'register_sha256':assessment.REGISTER_SHA,'minimax_claims':0,'minimax_exchange_events':0}
    for name,want in ref['artifact_sha256'].items():assessment.checked_read.checked(folder/name,want)
    return {'descriptor':descriptor,'item':item,'task':m['semantic_task'],'row':row,'request':request,
            'settings':m['semantic_settings']['review_minimax'],'blocked':{k:sorted(v) for k,v in blocks.items()}}
