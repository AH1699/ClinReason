"""Targeted saved-source eligibility assessment; no unit, runtime or sending.

An independently pinned closeout authenticates this exact source. Hash absence
in retained exclusions is NOT a new finite-history or admission certificate.
"""
import json
from pathlib import Path
import sqlite3

from benchmark.partner_beta import quote_saved_readout_v1 as checked_read
from benchmark.partner_beta import semantic_unit_v1 as semantic
from benchmark.partner_beta import semantic_quote_provider_v3 as codec

ROOT=checked_read.ROOT
CLOSEOUT='data/audit/semantic_native_v1_closeout.json'
CLOSEOUT_SHA='b72a049d1e30ba9297acd0b88c4770f390761231d966d164a8aa71ca9b85bf10'
UID='semantic-development-unit-v1-001'
REGISTER='data/audit/real_history_protocol_lookup_v1_requests.json'
REGISTER_SHA='b4c6be10077cd4805540200d78e8e2a1f172af8638842aaa9a66958c45304ef7'
require=codec.q.require
sha=checked_read.sha


def load(relative,digest):
    return json.loads(checked_read.checked(ROOT/relative,digest))


def build():
    proof=load(CLOSEOUT,CLOSEOUT_SHA);ref=proof['archive']
    require(proof['closed_verified'] and ref['run_id']==UID,'Exact closed source required')
    folder=ROOT/'data/fixtures/shared_operator_v1'/UID
    origin=ROOT/'data/provenance/shared_operator_v1'/UID
    require(ref['directory']==str(folder),'Original archive location changed')
    blobs={n:checked_read.checked(folder/n,h) for n,h in ref['artifact_sha256'].items()}
    registration=json.loads(blobs['registration.json']);closure=json.loads(blobs['closure.json'])
    origin_reg=checked_read.checked(origin/'registration.json',ref['origin']['registration_sha256'])
    origin_closed=load(str((origin/'closed.json').relative_to(ROOT)),ref['origin']['closure_index_sha256'])
    require(origin_reg==blobs['registration.json'] and origin_closed['artifact_sha256']==ref['artifact_sha256'] and
            registration['domain']=='real-project' and registration['fixture_transport_only'] is False and
            registration['before_claim'] and registration['no_resume'] and closure['known_operator_closed'] and
            closure['automatic_resume'] is False,'Original source/origin/known closure changed')
    for name,digest in ref['source_sha256'].items():checked_read.checked(ROOT/name,digest)
    # A current budget statement is made only if the existing ledger still
    # matches this closeout. It is never opened for SQL by this assessment.
    checked_read.checked(ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite',proof['actual_ledger_sha256_before_and_after'])
    dbpath=folder/'execution.sqlite'
    require(not any(Path(str(dbpath)+s).exists() for s in ('-wal','-shm','-journal')),'Unresolved source sidecar')
    with sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Corrupt source archive')
        tables={t:{rid:json.loads(data) for rid,data in db.execute('SELECT id,data FROM '+t)} for t in ('units','requests')}
    plan=registration['plan'];unit=tables['units'][UID];m=plan['manifest']
    own=sorted((r for r in tables['requests'].values() if r['unit']==UID),key=lambda r:r['slot'])
    require(unit['state']=='closed' and unit['plan']==plan and unit['closure']==sha(codec.encoded(closure)) and
            closure['request_sha256']=={r['id']:sha(codec.encoded(r)) for r in own} and
            [(r['slot'],r['state']) for r in own]==[(0,'accepted'),(1,'rejected')] and
            [r['kind'] for r in m['rows']]==['candidate','review_google','review_minimax'],
            'Exact original accepted/rejected/unattempted source changed')
    events=[json.loads(line) for line in blobs['exchange-events.jsonl'].splitlines()]
    require({e['body']['request_id'] for e in events}=={r['id'] for r in own},'Unattempted slot has exchange activity')
    candidate=own[0];old_google=own[1]
    accepted,_,_,_=semantic.evaluate(m,m['rows'][0],candidate['context'],
        {'raw':bytes.fromhex(candidate['outcome']['raw_hex']),'http_status':candidate['outcome']['http_status']})
    require(accepted==candidate['value'] and type(accepted['text']) is str,'Source answer/codec mismatch')
    answer=accepted['text'];task=m['semantic_task'];planned=m['rows'][2]
    item=json.loads(codec.encoded(semantic.anchors.template(task['criterion_id'],task['language'],answer)))
    reviewer=plan['model_identities']['review_minimax'];account=plan['accounts']['review_minimax']
    proposed=codec.compose(item,reviewer,account['provider'],account['model'],mode='prompt_only',
                           max_output_tokens=m['semantic_settings']['review_minimax']['generation']['max_output_tokens'])
    # Preserve the OLD intended semantic/logical identity; the new wire hash
    # is additional evidence, never an excuse to manufacture novelty.
    ids={'logical':semantic.p.logical_id(planned['id']),'semantic':semantic.identity(plan,planned),
         'payload':sha(codec.encoded(proposed['body']))}
    old_ctx=semantic.context(plan,planned,{m['rows'][0]['id']:candidate})
    old_payload=sha(codec.encoded(old_ctx['payload']))
    meta=json.loads(registration['metadata_json']);h=plan['new_grant']['history_source']
    history=load(h['path'],h['sha256'])
    for n,digest in history['sources_sha256'].items():checked_read.checked(ROOT/n,digest)
    register=load(REGISTER,REGISTER_SHA)
    sets={key:set(meta['history']['blocked_'+key])|set(history['blocked_'+key]) for key in ('logical','semantic','payload')}
    for row in tables['requests'].values():
        for key,field in (('logical','logical'),('semantic','semantic'),('payload','payload_sha256')):sets[key].add(row[field])
    # The register is read only for an EXACT payload/semantic/logical match,
    # not another source-universe scan or inferred semantic equivalence.
    matching=[]
    for row in register['records']:
        ident=row['identity']
        logical={semantic.p.logical_id(x) for x in ident.get('supported_logical_aliases',[])}
        if ident.get('canonical_payload_sha256') in (ids['payload'],old_payload) or \
                ident.get('semantic_sha256')==ids['semantic'] or ids['logical'] in logical:
            matching.append(row['record_id'])
    intersections={key:ids[key] in sets[key] for key in ids}
    for n,digest in ref['artifact_sha256'].items():checked_read.checked(folder/n,digest)
    return {'version':'saved-minimax-quote-review-assessment-v1','original_unit':UID,
        'source':{'independent_closeout':CLOSEOUT,'closeout_sha256':CLOSEOUT_SHA,
                  'registration_sha256':ref['origin']['registration_sha256'],
                  'closure_index_sha256':ref['origin']['closure_index_sha256'],
                  'execution_sha256':ref['artifact_sha256']['execution.sqlite'],
                  'candidate_request_id':candidate['id'],'answer_sha256':sha(answer.encode()),
                  'raw_outcome_sha256':sha(bytes.fromhex(candidate['outcome']['raw_hex'])),
                  'answer_characters':len(answer),'accepted_immutable_source':True},
        'intended_work':{'role':'review_minimax','model':account['model'],'reviewer_id':reviewer,
            'task_sha256':sha(codec.encoded(task)),'definition_sha256':item['definition_sha256'],
            'original_job_id':planned['id'],'preserved_original_identity':{k:ids[k] for k in ('logical','semantic')},
            'hypothetical_original_v1_review_payload_sha256':old_payload,'qv3_body_sha256':proposed['body_sha256'],
            'original_review_payload_dispatched':False,
            'wire_change_is_novelty':False,'purpose':'one targeted feature review of an exposed accepted answer; no model comparison'},
        'original_status':{'candidate':'accepted','google_review':'rejected','minimax_review':'not_dispatched',
                           'minimax_claim_count':sum(r['slot']==2 for r in own),'minimax_exchange_events':0,
                           'google_raw_sha256':sha(bytes.fromhex(old_google['outcome']['raw_hex']))},
        'retained_exclusion_check':{'exact_intersections':intersections,'old_planned_payload_blocked':old_payload in sets['payload'],
            'matching_registered_representations':matching,'register_sha256':REGISTER_SHA,
            'history_source':h,'checked_set_counts':{k:len(v) for k,v in sets.items()},
            'global_or_new_scope_clearance':False,'exclusions_cleared':False},
        'assessment':('blocked_by_retained_exclusion' if any(intersections.values()) or matching or old_payload in sets['payload']
                      else 'original_work_unattempted_but_no_single_review_contract_or_installation'),
        'dispatch_eligible':False,'admitted':False,'new_unit_created':False,
        'concrete_policy_conflicts':[
            'semantic_unit_v1.validate requires candidate + Google review + MiniMax review, exactly3 rows; not a saved-answer single review.',
            'experimental_slots_v1.validate requires4 A/B slots and its own accepted scored-packet source; not this semantic-answer source.',
            'allowance_enforcement_v1.bound currently opts in only the semantic fresh-three-stage contract.',
            'SemanticSupplier is scoped to the already-closed native UID and cannot be reused for a new source-bound unit.',
            'The old finite-history proof covers the old fresh-response scope; exact-hash nonintersection alone does not bind a new one-review qv3 source grant.'],
        'minimal_next_mechanism':'A separately versioned one-review accepted-source grant preserving the old intended review identity, exact answer/origin, all exclusions, original cutover and latest closed parent; no new candidate or Google call.',
        'provider_calls':0,'credential_reads':0,'ledger_writes':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'budget_preserved':{'held':'2.000000','available':'48.000000','all_old_liabilities_and_original_five_hold_retained':True},
        'not_claimed':['fresh-response experiment','prospective clinical validation','independent two-review result',
                       'current price or supplier admission','permission to resume or send','clinical/general reliability']}


if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,sort_keys=True,indent=2))
