"""One fixed calibration cycle on the existing owned coordinator and sender.

check() is read-only. activate() is the sole explicit paid entry, never called
by preparation, tests or reports. Prior implementations and closures are intact.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
from types import MappingProxyType, SimpleNamespace
from urllib.parse import urlsplit
from unittest.mock import patch

from . import text_review_live as previous
from . import calibration_transport as codec

local=codec.local
c,s,p,op,epoch,h=previous.c,previous.s,previous.p,previous.op,previous.epoch,previous.h
archive=previous.original.archive
VERSION,UID=codec.VERSION,codec.UID
SELF='benchmark/partner_beta/calibration_native.py'
CODEC='benchmark/partner_beta/calibration_transport.py'
CLOSEOUT='data/audit/four_text_reviews_closeout.json'
CLOSEOUT_SHA='38809f9af3f56ca99d96e5349f31ac0881f2fe7a55db6081e222edb97deb7cc1'
PARENT='data/fixtures/shared_operator_v1/'+previous.UID+'/execution.sqlite'
PARENT_SHA='82b8f3b720c872cc4eb0cccfdc9467e157a387f7f7c3503b61f2d5abe32b19a9'
ENVELOPE=30870000
_scope=None
_prior={}


def selected(plan):return plan.get('new_grant',{}).get('version')==VERSION
def denied(*a,**kw):raise PermissionError('Offline calibration: provider/credential/activation denied')


def fresh_material_check():
    """Inspect the retained original payloads, not just newly named run hashes."""
    inputs=previous.history.h.public_inputs();records=inputs['register']['records']
    targets=[previous.history.normalized(t) for f in local.design()['families']
             for language in f['facts'].values() for t in language.values()]
    count=0
    for r in records:
        kind=r['representation']
        if kind=='original_journal_attempt':payload=previous.history.prior.evidence(r,'/payload.json')
        elif kind in ('original_bank_attempt','initial_operational_attempt_partial_identity'):
            payload=previous.history.prior.evidence(r,'request.json',transport=True)['payload']
        else:continue
        p.require(p.sha(payload)==r['canonical_payload_sha256'] and payload['model']==r['identity']['model'],
                  'Original finite payload/model join changed')
        # Serialize nested JSON strings too; parsing the original input avoids
        # using JSON escape differences as evidence of new substantive material.
        values=[]
        def visit(v):
            if isinstance(v,dict):
                for x in v.values():visit(x)
            elif isinstance(v,list):
                for x in v:visit(x)
            elif isinstance(v,str):
                values.append(previous.history.normalized(v))
                if v.startswith(('{','[')):
                    try:visit(json.loads(v))
                    except (ValueError,RecursionError):pass
        visit(payload)
        p.require(not any(t in text for t in targets for text in values),'New fact block found in consumed original payload')
        count+=1
    p.require(len(records)==8177 and count==2939,'Finite original-payload inventory changed')
    return {'fact_blocks':8,'original_payloads_inspected':count,'registered_representations':len(records),
            'exact_normalized_fact_matches':0,'opaque_exclusions_retained':True,'global_novelty_proven':False}


@lru_cache(maxsize=1)
def _facts_json():
    p.require(p.digest(p.ROOT/CLOSEOUT)==CLOSEOUT_SHA,'Closed summary changed')
    closed=p.read(p.ROOT/CLOSEOUT)
    p.require(closed['closed_verified'] and closed['execution']['accepted']==4 and
              closed['actual_ledger_sha256_before_and_after']==PARENT_SHA,'Closed parent changed')
    pins={CLOSEOUT:CLOSEOUT_SHA}
    for name,sha in closed['archive_artifact_sha256'].items():
        path='data/fixtures/shared_operator_v1/'+previous.UID+'/'+name
        p.require(p.digest(p.ROOT/path)==sha,'Immutable previous archive changed');pins[path]=sha
    with sqlite3.connect((p.ROOT/PARENT).as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        meta=json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables={n:{k:json.loads(v) for k,v in db.execute('SELECT id,data FROM '+n)}
                for n in ('units','requests','operations')}
        events=list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    p.require(p.digest(p.ROOT/PARENT)==PARENT_SHA and len(tables['requests'])==13 and
              all(u['state'] in ('closed','closed_uncertain') and u['closure'] for u in tables['units'].values()),
              'Incomplete/changed current closed parent')
    old=previous.facts();blocked={k:set(v) for k,v in old['blocked'].items()}
    for r in tables['requests'].values():
        for k,field in zip(('blocked_logical','blocked_payload','blocked_semantic'),('logical','payload_sha256','semantic')):
            blocked[k].add(r[field])
    return p.encoded({'metadata':meta,'parent':{'tables':tables,'event_count':len(events),'journal_tail':events[-1][2],
            'combined_usd':closed['allowance']['combined_monitoring_usd']},
        'held_binding':h.binding(),'pins':{**old['pins'],**pins},
        'blocked':{k:sorted(v) for k,v in blocked.items()},'allowance':closed['allowance'],
        'fresh_material_check':fresh_material_check()})


def facts():
    # Cache immutable decoding, not admission. Every coordinator guard still
    # verifies all source file digests; caller mutation cannot change this text.
    return json.loads(_facts_json())


@lru_cache(maxsize=1)
def _previous_sources_json():return p.encoded(previous.sources())


def sources():
    return {**json.loads(_previous_sources_json()),**facts()['pins'],**{n:p.digest(p.ROOT/n) for n in
        (SELF,CODEC,codec.PRICE,local.SOURCE,'benchmark/partner_beta/interpretation_calibration.py')}}


def supplier_sources():
    old=previous.original.old.suppliers.sources();result={}
    for role,(provider,model) in codec.ROLES.items():
        v=deepcopy(old['review_google' if provider=='google' else 'review_minimax'])
        v.update(version=VERSION,run_id=UID,role=role,model=model,supplier_handle='calibration-v1-'+role)
        v['profile']['model']=model;v['source_sha256'].update({SELF:p.digest(p.ROOT/SELF),CODEC:p.digest(p.ROOT/CODEC)})
        result[role]=v
    return result


def build(at):
    fixed=facts();rate=codec.prices();d=local.design();src=sources()
    p.require(op.policy.timestamp(rate['observed_at'])<=at and at+timedelta(hours=1)<=op.policy.timestamp(rate['valid_until']),
              'Public price evidence expired or insufficient for one bounded hour')
    suppliers=supplier_sources();accounts={};settings={}
    for role,v in suppliers.items():
        accounts[role]={k:v[k] for k in ('provider','model','account_ref','api_shape','supplier_handle')}
        accounts[role]['endpoint']=v['profile']['endpoint']
        settings[role]={'generation':{'max_output_tokens':32768},'input_token_ceiling':65536,'billed_output_ceiling':32768}
    m={'semantic_version':s.VERSION,'calibration_version':VERSION,'rows':codec.rows(),'cells':{},
       'fixture_only':False,'created_at':at.isoformat(),'deadline':(at+timedelta(hours=1)).isoformat(),
       'semantic_accounts':accounts,'semantic_settings':settings,
       'measurement_sha256':p.sha({'design':local.SOURCE_SHA,'transport':src[CODEC]}),
       'config':{'adapter':{'timeout_seconds':240,'max_response_bytes':2097152}},
       'operator_config':{'unit_max_calls':96,'intent_max_calls':96,'unit_cap_usd':'30.870000',
                         'intent_cap_usd':'30.870000','unit_seconds':3600},
       'prices':{'roles':{r:rate['standard_rates'][v[1]] for r,v in codec.ROLES.items()},
           'observed_at':rate['observed_at'],'expires_at':rate['valid_until'],'source_urls':rate['source_urls'],
           'reserve_multiplier':'1.30','reserve_fee_usd':'0.10','usage_fee_usd':'0.01','fees_uncertainty_addressed':True}}
    previous_plan=fixed['parent']['tables']['units'][previous.UID]['plan']
    plan={'version':c.VERSION,'project_id':previous_plan['project_id'],'run_id':UID,'manifest':m,
          'accounts':accounts,'model_identities':{r:v[1] for r,v in codec.ROLES.items()},
          'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,
          'sources_sha256':src,'history_sha256':p.sha(fixed['metadata']['history']),'coverage':deepcopy(s.COVERAGE),
          'calibration_design_sha256':local.SOURCE_SHA,'supplier_sources':suppliers,
          'allowance_epoch':deepcopy(previous_plan['allowance_epoch']),
          'allowance_cutover':deepcopy(previous_plan['allowance_cutover']),h.FIELD:fixed['held_binding'],
          'new_grant':{'version':VERSION,'parent':fixed['parent']}}
    plan['binding']={'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
    return plan


def ensure(plan):
    p.require(selected(plan) and plan==build(op.policy.timestamp(plan['manifest']['created_at'])),
              'Exact fixed calibration design/transport/rates/parent required')


def identity(plan,row):
    if not selected(plan):return _prior['identity'](plan,row)
    p.require(row in plan['manifest']['rows'],'Unknown fixed calibration row')
    return row['id'].removeprefix('semantic__')


def context(plan,row,accepted):
    return codec.context(plan,row,accepted) if selected(plan) else _prior['context'](plan,row,accepted)


def evaluate(m,row,ctx,response):
    return codec.evaluate(m,row,ctx,response) if m.get('calibration_version')==VERSION else _prior['evaluate'](m,row,ctx,response)


def exclusions(record,plan):
    return facts()['blocked'] if selected(plan) else _prior['exclusions'](record,plan)


def bound(record,plan):
    # Historical bound() views are read-only. Preserve their source generations,
    # including when exercising a byte-identical journal in a temporary directory.
    view=SimpleNamespace(**record.__dict__) if not hasattr(record,'__dataclass_fields__') else replace(record)
    view=SimpleNamespace(**{**view.__dict__,'root':p.ROOT,'source_json':_previous_sources_json()})
    if not selected(plan):return _prior['bound'](view,plan)
    p.require(plan==c._load(record.plans_json).get(UID) and plan['sources_sha256']==c._load(record.source_json)==sources(),
              'Uninstalled calibration allowance binding')
    previous_plan=facts()['parent']['tables']['units'][previous.UID]['plan']
    result=_prior['bound'](view,previous_plan)
    p.require(plan['allowance_epoch']==previous_plan['allowance_epoch'] and
              plan['allowance_cutover']==previous_plan['allowance_cutover'] and
              plan['manifest']['operator_config']=={'unit_max_calls':96,'intent_max_calls':96,
                'unit_cap_usd':'30.870000','intent_cap_usd':'30.870000','unit_seconds':3600},
              'Only the exact fixed cycle and unchanged additional cap')
    return result


def decision(record,snapshot,plan,at,*,reserve=0):
    p.require(_scope is not None and record is _scope['record'] and plan==_scope['plan'] and
              plan[h.FIELD]==facts()['held_binding'],'No exact calibration installation')
    inherited=epoch.assessment(record,snapshot,plan)
    # Reuse the existing named-risk predicate with the COMPLETE latest parent;
    # the old named unknown and all four subsequent accepted reviews are retained.
    result=h._decision(snapshot,inherited,plan,facts()['parent'],h.RID)
    p.require(type(reserve) is int and reserve in (0,ENVELOPE) and
              at>=op.policy.timestamp(result['effective_at']) and not result['held_unknown_policy']['blocking_financial_uncertainty']
              and reserve<=op.policy.ticks(result['new_remaining_usd']),'Budget or new uncertainty blocks calibration')
    return result


def guard(record,snapshot,plan,at,*,reserve=0):
    if not selected(plan):return _prior['guard'](record,snapshot,plan,at,reserve=reserve)
    p.require(_scope is not None and _scope['store'].record is record and _scope['store']._transaction_open,
              'Calibration admission/send requires the existing owned transaction')
    result=decision(record,snapshot,plan,at,reserve=reserve)
    blocked=exclusions(record,plan)
    own={r['job_id']:r for r in snapshot['tables']['requests'].values() if r['unit']==UID}
    # Logical and semantic exclusions are knowable before dependent answers.
    # Exact payload exclusion is additionally checked by the unmodified claim,
    # dispatch and consume_send methods once context exists. No fake prior answers.
    for row in plan['manifest']['rows']:
        p.require(op.policy.logical_id(row['id']) not in blocked['blocked_logical'] and
                  identity(plan,row) not in blocked['blocked_semantic'],'Consumed historical identity')
        p.require(not any(r['unit']!=UID and (r['logical']==op.policy.logical_id(row['id']) or r['semantic']==identity(plan,row))
                  for r in snapshot['tables']['requests'].values()),'Foreign consumed/uncertain identity')
    return result


def validate(record,uid,plan,at):
    if not selected(plan):return _prior['validate'](record,uid,plan,at)
    p.require(_scope is not None and record is _scope['record'] and uid==UID and plan==_scope['plan'] and
              plan==c._load(record.plans_json).get(uid),'Exact installed calibration plan required')
    ensure(plan);m=plan['manifest']
    p.require(op.policy.timestamp(m['created_at'])<=at<op.policy.timestamp(m['deadline']) and at<op.policy.timestamp(m['prices']['expires_at']),
              'Fixed calibration window/price evidence expired')
    bound(record,plan)
    return plan


def capture(reg,connection,method,path,body,headers):
    if not selected(reg.plan):return _prior['capture'](reg,connection,method,path,body,headers)
    runtime=reg.runtime;op.bound_authority(runtime.entry,runtime.transport)
    p.require(runtime.mode=='production' and type(connection) is runtime.transport.connection_type is op._ORIGINAL_HTTPS,
              'Existing maintained HTTPS sender only')
    claim=reg.store.snapshot()['tables']['requests'][reg.pending_request];row=reg.manifest['rows'][claim['slot']]
    ctx=claim['context'];profile=s.profile(reg.manifest,row);rid=claim['id'];obs=reg.observations[rid]
    p.require(runtime._credential is not None and runtime._credential[0]==rid,'No scoped ephemeral credential')
    secret=runtime._credential[1];expected={'Content-Type':'application/json'}
    expected['x-goog-api-key' if ctx['provider']=='google' else 'Authorization']=secret if ctx['provider']=='google' else 'Bearer '+secret
    target=urlsplit(profile['endpoint'])
    p.require(claim['state']=='sent' and claim['account']==reg.plan['accounts'][row['kind']] and obs['wire'] is None and
        method=='POST' and path==target.path and headers==expected and body==p.encoded(ctx['payload']).encode() and
        claim['payload_sha256']==p.sha(ctx['payload']) and connection.observed_route==[{
            'host':target.hostname,'port':target.port or 443,'timeout':op.policy.request_limits(reg.manifest,row)['timeout_seconds']}],
        'Exact consumed claim/account/route/bytes required')
    public_headers=ctx['headers_without_auth']
    event={'method':method,'path':path,'profile':profile,'body_base64':base64.b64encode(body).decode(),
        'body_sha256':hashlib.sha256(body).hexdigest(),'headers_contract':'existing_secure_supplier_value_not_persisted',
        'account':claim['account'],'settings_sha256':p.sha(reg.manifest['config']['adapter']),
        'plan_sha256':p.sha(reg.plan),'source_sha256':p.sha(sources()),'calibration_headers':public_headers}
    obs['wire']=event;reg.event('wire_entered',rid,event);runtime._credential=None
    return runtime.transport.connection_type.request(connection,method,path,body=body,headers={**headers,**public_headers})


def exchanges(folder,registration,coordinator):
    observed=_prior['exchanges'](folder,registration,coordinator)
    if selected(registration['plan']):
        for rid,obs in observed.items():
            if obs['wire'] is not None:
                p.require(obs['wire']['calibration_headers']==coordinator['tables']['requests'][rid]['context']['headers_without_auth'],
                          'Archived API revision changed')
    return observed


def report(uid):
    if uid!=UID:return _prior['report'](uid)
    folder,m,_,snap,_,_,_,_=archive._load(archive.reference(uid))
    plan=p.read(folder/'registration.json')['plan'];ensure(plan)
    result=codec.readout(plan,snap['requests'])
    return {'version':VERSION,'run_id':uid,'closed_verified':True,'planned_requests':96,
        'accepted':sum(r['state']=='accepted' for r in snap['requests']),
        'rejected':sum(r['state']=='rejected' for r in snap['requests']),
        'unknown':sum(r['state']=='unknown' for r in snap['requests']),
        'not_dispatched':96-len(snap['requests']),'wire_entries':snap['dispatches'],
        'terminal_reason':p.read(folder/'closure.json')['terminal_reason'],'calibration':result,
        'provider_origin_verified_by_existing_archive':True,'clinical_validation':False,
        'budget':snap['owned_accounting'],'canonical_score':None,'category_score':None,'historical_scores_changed':False,
        'holds_released':False,'resume_supported':False,'new_replay_calls':0}


@contextmanager
def hooks(record,plan,*,live=False):
    global _scope,_prior
    p.require(_scope is None,'No nested calibration installation')
    _prior={k:getattr(obj,name) for k,obj,name in (
        ('identity',s,'identity'),('context',s,'context'),('evaluate',s,'evaluate'),('exclusions',s,'exclusions'),
        ('enabled',s,'enabled'),('validate',c,'validate_plan'),('semantic_validate',s,'validate'),
        ('bound',epoch,'bound'),('guard',epoch,'guard'),('capture',op.Registry,'capture_wire'),
        ('exchanges',archive,'exchanges'),('report',archive,'report'))}
    _scope={'record':record,'plan':plan,'live':live}
    try:
        with ExitStack() as stack:
            for obj,name,value in ((s,'enabled',lambda x:selected(x) or _prior['enabled'](x)),(s,'identity',identity),
                (s,'context',context),(s,'evaluate',evaluate),(s,'exclusions',exclusions),
                (s,'validate',lambda r,u,v,a:validate(r,u,v,a) if selected(v) else _prior['semantic_validate'](r,u,v,a)),
                (c,'validate_plan',validate),(epoch,'bound',bound),(epoch,'guard',guard),(op,'sources',sources),
                (op.Registry,'capture_wire',capture),(archive,'exchanges',exchanges),(archive,'report',report)):
                stack.enter_context(patch.object(obj,name,value))
            yield _scope
    finally:_scope=None


class Supplier:
    def __init__(self,role):self.role=role;self.source=supplier_sources()[role]
    def __repr__(self):return '<FixedCalibrationSupplier secret not cached>'
    def guard(self):
        runtime=op._RUNNING.get(UID)
        p.require(_scope and _scope['live'] and type(runtime) is op.Runtime and runtime.mode=='production' and
                  runtime.entry.record is _scope['record'],'No actual fixed calibration runtime')
        runtime.admit();reg=runtime.registry
        p.require(reg and reg.pending_request,'No pending claim before credential access')
        snap=runtime.store.snapshot();r=snap['tables']['requests'][reg.pending_request]
        p.require(r['unit']==UID and r['state']=='reserved' and r['account']==reg.plan['accounts'][self.role] and
            runtime.transport.supplier_handles[r['account']['supplier_handle']] is self and
            runtime.entry.record.handles[r['account']['supplier_handle']] is self and self.source==supplier_sources()[self.role],
            'Exact reserved role/source required')
        decision(runtime.entry.record,snap,reg.plan,runtime.entry.record.clock())
        s.carry_guard(snap,reg.plan,sending=r['id'])
        s.no_resend(runtime.entry.record,snap,reg.plan,reg.manifest['rows'][r['slot']],r['context'],sending=r['id'])
    def __call__(self,profile):return previous.original.old.suppliers._read_claimed(self.source,profile,self.guard)


@contextmanager
def installed(plan,*,live=False,replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT/c.OWNED)==PARENT_SHA and not (op.BASE/UID).exists() and not (op.ORIGINS/UID).exists(),
                  'Changed/consumed parent or origin; no resume/replacement')
    previous_plan=facts()['parent']['tables']['units'][previous.UID]['plan']
    with previous.installed(previous_plan,closed_replay=True) as base:
        old_record=base['record'];plans=c._load(old_record.plans_json)
        p.require(UID not in plans,'No existing calibration enrollment');plans[UID]=plan
        handles=dict(old_record.handles)
        for role,a in plan['accounts'].items():handles[a['supplier_handle']]=Supplier(role) if live else denied
        record=replace(old_record,plans_json=p.encoded(plans),source_json=p.encoded(sources()),handles=MappingProxyType(handles))
        before=c._APPLICATION_INSTALLATIONS
        try:
            c._APPLICATION_INSTALLATIONS=MappingProxyType({record.project_id:record})
            with hooks(record,plan,live=live) as scope:
                scope['store']=op.JoinedStore(record,c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snapshot=scope['store'].snapshot()
                    p.require(s.frozen_parent(snapshot)==facts()['parent'],'Current transactional parent changed')
                    validate(record,UID,plan,record.clock());decision(record,snapshot,plan,record.clock(),reserve=ENVELOPE)
                yield scope
        finally:c._APPLICATION_INSTALLATIONS=before


def check():
    before=p.digest(p.ROOT/c.OWNED);at=c._utc();plan=build(at)
    with ExitStack() as stack:
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name,side_effect=denied))
        with installed(plan) as scope:
            snap=scope['store'].snapshot();budget=decision(scope['record'],snap,plan,at,reserve=ENVELOPE)
            first=[r for r in plan['manifest']['rows'] if r['task']=='candidate' and r['stage']=='initial']
            for row in first:
                ctx=context(plan,row,{})
                s.no_resend(scope['record'],snap,plan,row,ctx);s.quote(plan['manifest'],row,ctx)
            p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS,'Preparation installed paid entry')
    p.require(p.digest(p.ROOT/c.OWNED)==before==PARENT_SHA,'Read-only check changed parent')
    return {'version':VERSION,'status':'ready_offline_not_activated','run_id':UID,'design_sha256':local.SOURCE_SHA,
        'checked_at':at.isoformat(),'price_valid_until':codec.prices()['valid_until'],'cost':codec.cost(),
        'existing_estimated_reserved_usd':budget['new_estimated_reserved_usd'],
        'estimated_reserved_if_admitted_usd':op.policy.dollars(op.policy.ticks(budget['new_estimated_reserved_usd'])+ENVELOPE),
        'remaining_if_admitted_usd':op.policy.dollars(op.policy.ticks(budget['new_remaining_usd'])-ENVELOPE),
        'current_remaining_usd':budget['new_remaining_usd'],'new_paid_calls':0,'new_reservation_usd':'0.000000',
        'original_requests_preserved':13,'named_unknown_held':True,'invoice_verified':False,
        'plan_sha256':p.sha(plan),'source_sha256':sources(),'account_or_provider_preflight':False,
        'parent_ledger_sha256':before,'initial_payloads_checked':len(first),'paid_activation_performed':False,
        'finite_material_check':facts()['fresh_material_check'],
        'activation_action':'Explicitly invoke this fixed cycle under standing authority after the current offline increment; fresh checks repeat before admission.'}


def activate():
    """Explicit future paid entry; never invoked by check(), import or tests."""
    plan=build(c._utc())
    with installed(plan,live=True) as scope:
        record=scope['record'];entry=op._Entry(UID,record)
        transport=op._TransportAuthority(record.project_id,UID,p.encoded(plan['accounts']),record.handles,record.source_json)
        before=op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS=MappingProxyType({(record.project_id,UID):entry})
            op._PRODUCTION_TRANSPORTS=MappingProxyType({(record.project_id,UID):transport})
            return op.run(record.project_id,UID)
        finally:
            p.require(not op._RUNNING and not op._MUTEX.locked(),'Writer still active')
            op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before


def replay():
    plan=p.read(op.BASE/UID/'registration.json')['plan']
    with installed(plan,replay=True) as scope:
        record=scope['record'];entry=op._Entry(UID,record,consumed=True)
        transport=op._TransportAuthority(record.project_id,UID,p.encoded(plan['accounts']),record.handles,record.source_json)
        before=op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS=MappingProxyType({(record.project_id,UID):entry})
            op._PRODUCTION_TRANSPORTS=MappingProxyType({(record.project_id,UID):transport})
            return report(UID)
        finally:op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before
