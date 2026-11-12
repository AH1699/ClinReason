"""One approved four-review activation over the maintained owned coordinator.

No general enrollment, retry or successor. Original generations are replayed
unchanged. The closed named unknown stays held; any new uncertainty stops work.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import text_review_binding as b

history, original, review = b.history, b.original, b.review
h, c, s, p, op, epoch = b.h, b.c, b.s, b.p, b.op, b.epoch
VERSION = 'four-authored-text-reviews-live-1'
UID, ROLE = b.UID, b.ROLE
SELF = 'benchmark/partner_beta/text_review_live.py'
AUTHORITY = 'data/proposals/four_text_reviews_live_authority.json'
FACTS = 'work/text-review-live/history.json'
READY = 'work/text-review-live/ready.json'
_scope = None
_prior = {}


def selected(plan): return plan.get('new_grant', {}).get('version') == VERSION


def authority():
    value = p.read(p.ROOT/AUTHORITY)
    p.require(value['run_id'] == UID and value['proposal_sha256'] == history.PACKET_SHA and
              value['approved_calls'] == 4 and value['outer_reservation_usd'] == '0.720000' and
              value['additional_project_cap_usd'] == '50.000000' and
              value['live_activation_approved'] is True and value['no_retry_resume_successor'] is True and
              value['public_price_evidence']['rates_per_million'] == ['0.75', '3.75'],
              'Exact owner-approved four-review authority required')
    return value


def facts():
    value = p.read(p.ROOT/FACTS)
    p.require(value['proposal_sha256'] == history.PACKET_SHA and
              value['parent'] == h.evidence()['parent'] and value['held_binding'] == h.binding() and
              c.OWNED not in value['pins'], 'Immutable closed history required, not a mutable ledger pin')
    for name, sha in value['pins'].items():
        p.require(p.digest(p.ROOT/name) == sha, 'Original history/source changed')
    return value


def sources():
    value = facts()
    return {**original.sources(), **value['pins'], **history.packet()['sources_sha256'],
            **{n: p.digest(p.ROOT/n) for n in (SELF, AUTHORITY, FACTS, b.SELF,
              'benchmark/partner_beta/text_review_history.py')}}


def supplier_source():
    value = deepcopy(original.old.suppliers.sources()[ROLE])
    value.update(version=VERSION, run_id=UID, supplier_handle='four-text-reviews-existing-google')
    value['source_sha256'][SELF] = p.digest(p.ROOT/SELF)
    return value


def build(at):
    fixed = facts(); src = sources(); auth = authority()
    price = auth['public_price_evidence']
    p.require(op.policy.timestamp(price['observed_at']) <= at and at+timedelta(hours=1) <=
              op.policy.timestamp(price['valid_until']), 'Public price evidence expired')
    plan, _ = b.make_plan(fixed, src, at)
    source = supplier_source()
    account = {k: source[k] for k in ('account_ref','provider','model','api_shape','supplier_handle')}
    account['endpoint'] = source['profile']['endpoint']
    m = plan['manifest']
    m.update(text_review_version=VERSION, fixture_only=False,
             measurement_sha256=p.sha({'proposal': history.PACKET_SHA, 'substantive_keys':
                 [r['proposed_content_key'] for r in history.packet()['rows']]}))
    m['semantic_accounts'] = {ROLE: account}
    m['prices'].update(observed_at=price['observed_at'], expires_at=price['valid_until'],
                       source_urls=price['source_urls'])
    plan.update(accounts={ROLE:account}, supplier_source=source,
                activation_authority={'path':AUTHORITY,'sha256':p.digest(p.ROOT/AUTHORITY)})
    plan['new_grant']['version'] = VERSION
    plan['binding'] = {'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
    return plan


def ensure(plan):
    p.require(selected(plan) and plan == build(op.policy.timestamp(plan['manifest']['created_at'])),
              'Exact approved frozen plan required')


def identity(plan, row):
    if not selected(plan): return _prior['identity'](plan,row)
    p.require(row in plan['manifest']['rows'], 'Exact original review row required')
    return plan['text_review_proposal']['rows'][plan['manifest']['rows'].index(row)]['proposed_content_key']


def context(plan,row,accepted):
    if not selected(plan): return _prior['context'](plan,row,accepted)
    identity(plan,row)
    request = plan['text_review_proposal']['rows'][plan['manifest']['rows'].index(row)]['request']
    item = b.source_item(json.loads(request['body']['input'])['item'])
    return {'payload':deepcopy(request['body']),'quote_request':deepcopy(request),'item':item,
            'reviewer_id':history.proposal.REVIEWER,'provider':'google','model':history.proposal.MODEL,
            'endpoint_descriptor':request['endpoint']}


def evaluate(m,row,ctx,response):
    if m.get('text_review_version') != VERSION: return _prior['evaluate'](m,row,ctx,response)
    return b.evaluate({**m,'text_review_version':b.VERSION},row,ctx,response)


def exclusions(record,plan):
    if not selected(plan): return _prior['exclusions'](record,plan)
    p.require(plan['new_grant']['parent'] == facts()['parent'], 'Original finite history changed')
    return facts()['blocked']


def bound(record,plan):
    if not selected(plan): return _prior['bound'](record,plan)
    # Also used by the read-only archived coordinator, which has no writer/keys.
    p.require(plan == c._load(record.plans_json).get(UID) and plan['sources_sha256'] ==
              c._load(record.source_json) == sources(), 'Uninstalled allowance binding')
    prior = facts()['parent']['tables']['units'][h.UID]['plan']
    result = _prior['bound'](record,prior)
    p.require(plan['allowance_epoch']==prior['allowance_epoch'] and
              plan['allowance_cutover']==prior['allowance_cutover'] and
              plan['manifest']['operator_config']=={'unit_max_calls':4,'intent_max_calls':4,
                'unit_cap_usd':'0.720000','intent_cap_usd':'0.720000','unit_seconds':3600},
              'Only the approved four-call envelope')
    return result


def decision(record,snapshot,plan,at,*,reserve=0):
    p.require(_scope is not None and record is _scope['record'] and
              plan == _scope['plan'] and plan[h.FIELD] == h.binding(), 'No exact live/copy installation')
    result = h.assess_native(snapshot,epoch.assessment(record,snapshot,plan),plan)
    p.require(type(reserve) is int and reserve in (0,720000) and
              at >= op.policy.timestamp(result['effective_at']) and
              not result['held_unknown_policy']['blocking_financial_uncertainty'] and
              reserve <= op.policy.ticks(result['new_remaining_usd']), 'Budget or new uncertainty blocks work')
    return result


def guard(record,snapshot,plan,at,*,reserve=0):
    if not selected(plan): return _prior['guard'](record,snapshot,plan,at,reserve=reserve)
    runtime=op._RUNNING.get(UID)
    store=runtime.store if runtime else _scope.get('store') if _scope else None
    p.require(store is not None and store.record is record and store._transaction_open,
              'Live reserve/send permission requires the owned transaction')
    result=decision(record,snapshot,plan,at,reserve=reserve)
    own={r['job_id']:r for r in snapshot['tables']['requests'].values() if r['unit']==UID}
    for row in plan['manifest']['rows']:
        claim=own.get(row['id'])
        s.no_resend(record,snapshot,plan,row,context(plan,row,{}),sending=claim['id'] if claim else None)
    return result


def validate(record,uid,plan,at):
    if not selected(plan): return _prior['validate'](record,uid,plan,at)
    p.require(_scope is not None and record is _scope['record'] and uid == UID and
              plan == _scope['plan'] == c._load(record.plans_json).get(uid), 'Exact installed live plan required')
    ensure(plan)
    m=plan['manifest']
    p.require(op.policy.timestamp(m['created_at']) <= at < op.policy.timestamp(m['deadline']) and
              at < op.policy.timestamp(m['prices']['expires_at']), 'Bounded review window expired')
    bound(record,plan)
    for row in m['rows']:
        p.require(s.quote(m,row,context(plan,row,{}))['maximum_usd']=='0.171885', 'Request quote changed')
    return plan


def compose(item,*args,**kwargs):
    return review.compose(b.source_item(item),*args,**kwargs)


_wire=SimpleNamespace(compose=compose,encoded=review.wire.encoded)
_capture=FunctionType(original.q.capture.__code__,{**original.q.capture.__globals__,
    'selected':selected,'ensure':ensure,'codec':_wire,'bindings':sources,'VERSION':VERSION})
_exchanges=FunctionType(original.q.exchanges.__code__,{**original.q.exchanges.__globals__,
    'selected':selected,'ensure':ensure,'VERSION':VERSION})


def capture(reg,*args): return _capture(reg,*args) if selected(reg.plan) else _prior['capture'](reg,*args)
def exchanges(folder,reg,snapshot):
    return _exchanges(folder,reg,snapshot) if selected(reg['plan']) else _prior['exchanges'](folder,reg,snapshot)


def report(uid):
    if uid != UID: return _prior['report'](uid)
    archive=original.archive
    folder,m,_,snap,_,_,_,_=archive._load(archive.reference(uid))
    rows=snap['requests']; plan=p.read(folder/'registration.json')['plan']; ensure(plan)
    observed=[]
    for slot,planned in enumerate(plan['text_review_proposal']['rows']):
        r=next((x for x in rows if x['slot']==slot),None)
        observed.append({'slot':slot,'language':planned['substantive_descriptor']['language'],
            'answer_sha256':planned['substantive_descriptor']['answer_sha256'],
            'state':r['state'] if r else 'not_dispatched',
            'review':r['value'] if r and r['state']=='accepted' else None,
            'failure':r['failure'] if r else None,'billing':r['billing'] if r else None})
    return {'version':VERSION,'run_id':uid,'closed_verified':True,'planned_requests':4,
        'accepted':sum(r['state']=='accepted' for r in rows),
        'rejected':sum(r['state']=='rejected' for r in rows),'unknown':sum(r['state']=='unknown' for r in rows),
        'not_dispatched':4-len(rows),'wire_entries':snap['dispatches'],
        'terminal_reason':p.read(folder/'closure.json')['terminal_reason'],'observations':observed,
        'budget':snap['owned_accounting'],'canonical_score':None,'category_scores':None,
        'missing_is_zero':False,'historical_scores_changed':False,'clinical_validation':False,
        'holds_released':False,'resume_supported':False,'replay_provider_calls':0,
        'scope':'Four independent text observations of existing exposed authored answers; no score adoption'}


class Supplier:
    def __init__(self): self.source=supplier_source()
    def __repr__(self): return '<FourTextReviewSupplier secret not cached>'
    def guard(self):
        runtime=op._RUNNING.get(UID)
        p.require(_scope and _scope['live'] and type(runtime) is op.Runtime and
                  runtime.mode=='production' and runtime.entry.record is _scope['record'], 'No exact live runtime')
        runtime.admit(); reg=runtime.registry
        p.require(reg is not None and selected(reg.plan) and reg.pending_request is not None,
                  'No pending exact review claim')
        snapshot=runtime.store.snapshot(); claim=snapshot['tables']['requests'][reg.pending_request]
        p.require(claim['unit']==UID and claim['state']=='reserved' and claim['account']==reg.plan['accounts'][ROLE] and
                  runtime.transport.supplier_handles[claim['account']['supplier_handle']] is self and
                  runtime.entry.record.handles[claim['account']['supplier_handle']] is self and
                  self.source==supplier_source(), 'Reserved owned Google supplier required')
        decision(runtime.entry.record,snapshot,reg.plan,runtime.entry.record.clock())
        s.carry_guard(snapshot,reg.plan,sending=claim['id'])
        s.no_resend(runtime.entry.record,snapshot,reg.plan,reg.manifest['rows'][claim['slot']],
                    claim['context'],sending=claim['id'])
    def __call__(self,profile): return original.old.suppliers._read_claimed(self.source,profile,self.guard)


@contextmanager
def hooks(record,plan,*,live=False):
    global _scope,_prior
    p.require(_scope is None,'No nested review installation')
    _prior={name:getattr(obj,attr) for name,obj,attr in (
        ('identity',s,'identity'),('context',s,'context'),('evaluate',s,'evaluate'),('exclusions',s,'exclusions'),
        ('enabled',s,'enabled'),('validate',c,'validate_plan'),('semantic_validate',s,'validate'),
        ('bound',epoch,'bound'),('guard',epoch,'guard'),('capture',op.Registry,'capture_wire'),
        ('exchanges',original.archive,'exchanges'),('report',original.archive,'report'))}
    _scope={'record':record,'plan':deepcopy(plan),'live':live}
    try:
        with ExitStack() as stack:
            for obj,name,value in ((s,'enabled',lambda v:selected(v) or _prior['enabled'](v)),
                (s,'identity',identity),(s,'context',context),(s,'evaluate',evaluate),(s,'exclusions',exclusions),
                (s,'validate',lambda r,u,v,a:validate(r,u,v,a) if selected(v) else _prior['semantic_validate'](r,u,v,a)),
                (c,'validate_plan',validate),(epoch,'bound',bound),(epoch,'guard',guard),(op,'sources',sources),
                (op.Registry,'capture_wire',capture),(original.archive,'exchanges',exchanges),(original.archive,'report',report)):
                stack.enter_context(patch.object(obj,name,value))
            yield _scope
    finally: _scope=None


@contextmanager
def installed(plan,*,live=False,closed_replay=False):
    ensure(plan)
    if not closed_replay:
        p.require(p.digest(p.ROOT/c.OWNED)==history.LEDGER_SHA and
                  not (op.BASE/UID).exists() and not (op.ORIGINS/UID).exists(), 'Consumed or changed parent; no resume')
    with original.active(), original.installed_reader(facts()['parent']['tables']['units'][h.UID]['plan'],guarded=False) as base:
        plans=c._load(base.plans_json);p.require(UID not in plans,'No replacement');plans[UID]=deepcopy(plan)
        handles=dict(base.handles);handles[plan['accounts'][ROLE]['supplier_handle']]=Supplier() if live else b.denied
        record=replace(base,plans_json=p.encoded(plans),source_json=p.encoded(sources()),handles=MappingProxyType(handles))
        before=c._APPLICATION_INSTALLATIONS
        try:
            c._APPLICATION_INSTALLATIONS=MappingProxyType({record.project_id:record})
            with hooks(record,plan,live=live) as scope:
                scope['store']=op.JoinedStore(record,c._APPLICATION_INSTALLATIONS)
                if not closed_replay:
                    snapshot=scope['store'].snapshot()
                    p.require(s.frozen_parent(snapshot)==facts()['parent'],'Fresh transactional parent differs')
                    validate(record,UID,plan,record.clock())
                    decision(record,snapshot,plan,record.clock(),reserve=720000)
                yield scope
        finally: c._APPLICATION_INSTALLATIONS=before


def run():
    plan=p.read(p.ROOT/READY)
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
    plan=p.read(p.ROOT/READY)
    with installed(plan,closed_replay=True) as scope:
        record=scope['record'];entry=op._Entry(UID,record,consumed=True)
        transport=op._TransportAuthority(record.project_id,UID,p.encoded(plan['accounts']),record.handles,record.source_json)
        before=op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS
        try:
            op._PRODUCTION_OPERATORS=MappingProxyType({(record.project_id,UID):entry})
            op._PRODUCTION_TRANSPORTS=MappingProxyType({(record.project_id,UID):transport})
            return report(UID)
        finally: op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before
