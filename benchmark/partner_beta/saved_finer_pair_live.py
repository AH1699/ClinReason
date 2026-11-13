"""Exact four saved-answer reviews through the existing owned runtime.

No new sender, general grant, alternate route, retry or successor. Old source
generations/archives and the offline proposal stay intact. Routine consent is
the owner's standing authority as clarified by authorized CC, not a new gate.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import json
import sqlite3
import sys
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import source_fidelity_live as previous
from . import source_fidelity_closed as closed
from . import source_fidelity_transactions as latch
from scripts import prepare_saved_finer_pair as proposal

c, s, p, op, epoch, h = previous.c, previous.s, previous.p, previous.op, previous.epoch, previous.h
archive, offline = previous.archive, previous.offline
review, pair = proposal.review, proposal.pair
VERSION = 'saved-partial-tie-finer-live-v1'
UID = 'saved-partial-tie-finer-v1'
SELF = 'benchmark/partner_beta/saved_finer_pair_live.py'
SOURCE = 'data/proposals/saved_finer_pair_v1.json'
SOURCE_SHA = 'e6dcfba865b4c30eecffa0b3f48e69ba20ecf7c59319470324ec4d5878bc7432'
AUTH = 'data/proposals/saved_finer_pair_authority_v1.json'
PARENT_SHA = proposal.LEDGER_SHA
PARENT_DIR = 'data/fixtures/shared_operator_v1/' + previous.UID
CLOSED = 'data/provenance/shared_operator_v1/' + previous.UID + '/closed.json'
CLOSED_SHA = 'cf90b77b4e30f46471a92bb1c8dfc29d80b546bcd3ce50a68db1df7c63be4bc9'
ENVELOPE = 720000
_scope = None
_prior = {}
denied = previous.denied


def selected(plan): return plan.get('new_grant', {}).get('version') == VERSION
def design(): return proposal.checked(SOURCE, SOURCE_SHA)


@lru_cache(maxsize=1)
def _facts_json():
    seal = proposal.checked(CLOSED, CLOSED_SHA)
    pins = {CLOSED: CLOSED_SHA, **seal['source_sha256']}
    closeout_path='data/audit/source_fidelity_closeout_v1.json'
    pins[closeout_path]='87d90ae6900d969ce82d671bb29c9f482b8bc918f17afd9da74bfc6a9ea8d614'
    closeout=proposal.checked(closeout_path,pins[closeout_path])
    pins.update({PARENT_DIR+'/'+name: digest for name,digest in seal['artifact_sha256'].items()})
    registration = proposal.checked(PARENT_DIR+'/registration.json', seal['registration_sha256'])
    for name, digest in pins.items(): p.require(p.digest(p.ROOT/name) == digest, 'Closed parent/source changed')
    path = p.ROOT/PARENT_DIR/'execution.sqlite'
    p.require(p.digest(path) == PARENT_SHA, 'Wrong immutable latest parent')
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {name:{k:json.loads(v) for k,v in db.execute('SELECT id,data FROM '+name)}
                  for name in ('units','requests','operations')}
        events = list(db.execute('SELECT seq,body,hash FROM events ORDER BY seq'))
    p.require(len(tables['units']) == 8 and len(tables['requests']) == 22 and
        all(u['state'] in ('closed','closed_uncertain') and u['closure'] for u in tables['units'].values()),
        'Complete latest closed parent required')
    blocked = {k:set(v) for k,v in previous.facts()['blocked'].items()}
    for r in tables['requests'].values():
        for key,field in zip(('blocked_logical','blocked_payload','blocked_semantic'),('logical','payload_sha256','semantic')):
            blocked[key].add(r[field])
    # All sixteen old scientific slots remain consumed, including nine unsent.
    for row in registration['plan']['manifest']['rows']:
        blocked['blocked_logical'].add(op.policy.logical_id(row['id']))
        blocked['blocked_semantic'].add(row['id'].removeprefix('semantic__'))
        blocked['blocked_payload'].add(p.sha(previous.codec.context(registration['plan'],row)['payload']))
    return p.encoded({'registration':registration,'metadata':metadata,'pins':pins,
        'parent':{'tables':tables,'event_count':len(events),'journal_tail':events[-1][2],
                  'combined_usd':closeout['result']['report']['budget']['combined_usd']},
        'blocked':{k:sorted(v) for k,v in blocked.items()},'held_binding':h.binding()})


def facts(): return json.loads(_facts_json())


def authority():
    a = p.read(p.ROOT/AUTH)
    p.require(a['run_id'] == UID and a['proposal_sha256'] == SOURCE_SHA and
        a['maximum_requests'] == 4 and a['maximum_seconds'] == 3600 and
        a['maximum_outer_reservation_usd'] == '0.720000' and a['project_allowance_usd'] == '50.000000'
        and a['parent_ledger_sha256'] == PARENT_SHA and a['owner_standing_authority'] and
        a['no_retry_refill_resume_fallback_replacement_successor'] and a['preserve_all_holds'] and
        a['preserve_all_closed_and_uncertain_identities'] and a['require_fresh_atomic_checks'] and
        a['stop_on_automatic_approval_rejection_no_workaround'], 'Exact four-review scope required')
    return a


def sources():
    authority(); pins = dict(facts()['pins'])
    pins.update({k:v for k,v in design()['sources_sha256'].items() if k != c.OWNED})
    # The mutable real ledger is verified by the coordinator, never pinned to its old bytes after admission.
    p.require(c.OWNED not in pins, 'Mutable ledger cannot be a frozen source')
    for name,digest in pins.items(): p.require(p.digest(p.ROOT/name) == digest, 'Frozen source changed')
    pins.update({name:p.digest(p.ROOT/name) for name in (SELF,AUTH,SOURCE,closed.SELF,
        'benchmark/partner_beta/source_fidelity_transactions.py')})
    return pins


def rows():
    return [{'id':'semantic__'+r['proposed_content_key'],'kind':r['role'],'model':r['request']['model'],
             'dependencies':[],'stage':'initial','cell_id':r['answer_alias_local_only'],
             'original_slot':r['slot']} for r in design()['rows']]


def context(plan, row, accepted=None):
    p.require(row in rows() and row in plan['manifest']['rows'], 'Exact original saved-review slot required')
    source = design()['rows'][row['original_slot']]; request = source['request']
    item = review.q.anchors.template(proposal.TARGET,'en',source['item']['answer']['text'])
    p.require(item == source['item'] and request == review.compose(item,source['reviewer_id'],
        request['provider'],request['model'],mode=request['mode'],max_output_tokens=8192), 'Frozen payload differs')
    return {'payload':deepcopy(request['body']),'quote_request':request,'item':item,
        'reviewer_id':source['reviewer_id'],'provider':request['provider'],'model':request['model'],
        'endpoint_descriptor':request['endpoint'],
        'headers_without_auth':{k:v for k,v in request['headers_without_auth'].items() if k!='Content-Type'}}


def evaluate(m,row,ctx,response):
    item = review.q.anchors.template(proposal.TARGET,'en',ctx['item']['answer']['text'])
    result = review.evaluate(ctx['quote_request'],item,ctx['reviewer_id'],response['http_status'],response['raw'])
    bill = None
    if result['usage_model_attributable']:
        raw = review._strict(response['raw']); usage = review.wire._usage(ctx['provider'],raw)
        google = ctx['provider']=='google'
        inp = usage['total_input_tokens' if google else 'prompt_tokens']
        out = usage['total_output_tokens']+usage['total_thought_tokens'] if google else usage['completion_tokens']
        ri,ro = map(Decimal,m['prices']['roles'][row['kind']]); token = (inp*ri+out*ro)/1000000
        amount = proposal.money(token*Decimal('1.30')+Decimal('.01'))
        bill = {'token_estimate_usd':proposal.money(token),'estimated_reserved_usd':amount,
            'invoice_verified':False,'usage':usage,'unexpected':response['http_status']!=200 or
            raw.get('fees_uncertain',False) is not False or inp>32768 or out>8192 or
            Decimal(amount)>Decimal(s.quote(m,row,ctx)['maximum_usd']) or usage.get('total_tool_use_tokens',0)!=0}
    value = None if not result['machine_checkable'] else {'review':result['compiled_review'],
        'component_result':result['finer_evaluation'],'observation_decode':result,'adopted':False}
    return value,bill,None if value else 'prospective_observation_contract_rejected',False


codec = SimpleNamespace(VERSION=VERSION,rows=rows,context=context,evaluate=evaluate)


def suppliers():
    result = deepcopy(previous.suppliers())
    for role,value in result.items():
        provider,model = proposal.REVIEWERS[role]
        p.require(value['provider']==provider and value['model']==model and
            value['profile']['endpoint']==review.wire.ENDPOINTS[provider], 'Original supplier route/model differs')
        value.update(version=VERSION,run_id=UID,supplier_handle=UID+'-'+role)
        value['source_sha256'].update({name:p.digest(p.ROOT/name) for name in (SELF,AUTH,SOURCE)})
    return result


def build(at):
    a=authority(); fixed=facts(); old=fixed['registration']['plan']; supp=suppliers()
    p.require(op.policy.timestamp(a['price_observed_at'])<=at and at+timedelta(hours=1)<=
        op.policy.timestamp(a['price_valid_until']), 'One bounded hour of fresh public evidence required')
    accounts={role:{**{k:v[k] for k in ('provider','model','account_ref','api_shape','supplier_handle')},
                    'endpoint':v['profile']['endpoint']} for role,v in supp.items()}
    m={'semantic_version':s.VERSION,'saved_finer_version':VERSION,'rows':rows(),'cells':{},'fixture_only':False,
       'measurement_sha256':SOURCE_SHA,'created_at':at.isoformat(),'deadline':(at+timedelta(hours=1)).isoformat(),
       'semantic_accounts':accounts,'semantic_settings':{role:{'generation':{'max_output_tokens':8192},
           'input_token_ceiling':32768,'billed_output_ceiling':8192} for role in accounts},
       'config':{'adapter':{'timeout_seconds':240,'max_response_bytes':2097152}},
       'operator_config':{'unit_max_calls':4,'intent_max_calls':4,'unit_cap_usd':'0.720000',
           'intent_cap_usd':'0.720000','unit_seconds':3600},
       'prices':{'roles':a['prices_per_million'],'observed_at':a['price_observed_at'],
           'expires_at':a['price_valid_until'],'source_urls':a['price_urls'],'reserve_multiplier':'1.30',
           'reserve_fee_usd':'0.10','usage_fee_usd':'0.01','fees_uncertainty_addressed':True}}
    plan={'version':c.VERSION,'project_id':old['project_id'],'run_id':UID,'manifest':m,'accounts':accounts,
        'model_identities':{role:provider+'::'+model for role,(provider,model) in proposal.REVIEWERS.items()},
        'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,'sources_sha256':sources(),
        'history_sha256':p.sha(fixed['metadata']['history']),'coverage':deepcopy(s.COVERAGE),
        'supplier_sources':supp,'allowance_epoch':deepcopy(old['allowance_epoch']),
        'allowance_cutover':deepcopy(old['allowance_cutover']),h.FIELD:fixed['held_binding'],
        'new_grant':{'version':VERSION,'parent':fixed['parent']},'authority_sha256':p.digest(p.ROOT/AUTH),
        'saved_finer_proposal_sha256':SOURCE_SHA}
    plan['binding']={'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
    return plan


def ensure(plan):
    p.require(selected(plan) and plan==build(op.policy.timestamp(plan['manifest']['created_at'])), 'Exact saved-review plan required')


def no_resend(record,snap,plan,row,ctx,*,sending=None):
    if not selected(plan): return _prior['no_resend'](record,snap,plan,row,ctx,sending=sending)
    p.require(_scope and record is _scope['record'] and plan==_scope['plan'] and ctx==context(plan,row),
        'Changed or uninstalled saved-review task')
    blocked=facts()['blocked']; ids=(op.policy.logical_id(row['id']),identity(plan,row),p.sha(ctx['payload']))
    for key,value in zip(('blocked_logical','blocked_semantic','blocked_payload'),ids):
        p.require(value not in blocked[key], 'Consumed finite-history identity; no resend')
    for r in snap['tables']['requests'].values():
        if r['id']==sending:
            p.require(r['unit']==UID and r['job_id']==row['id'] and r['context']==ctx, 'Foreign sending exemption')
        else:
            p.require(not any(r[k]==v for k,v in zip(('logical','semantic','payload_sha256'),ids)),
                'Consumed/uncertain task or payload; no resend')


def bound(record,plan):
    p.require(_scope is not None, 'Uninstalled allowance scope')
    if record is not _scope['record']:
        p.require(_scope.get('views') is not None, 'Uncertified archived allowance view')
        record=_scope['views'].resolve(record)
    p.require(plan==_scope['installed_plans'].get(plan['run_id']), 'Uninstalled exact historical/current plan')
    base=_scope['historical_record']; old=facts()['registration']['plan']
    if not selected(plan): return _prior['bound'](base,plan)
    ensure(plan)
    p.require(plan['sources_sha256']==c._load(record.source_json) and plan['allowance_epoch']==old['allowance_epoch']
        and plan['allowance_cutover']==old['allowance_cutover'], 'Allowance or source binding changed')
    return _prior['bound'](base,old)


def _reuse(function):
    """Bind unchanged maintained predicates to this exact source/UID generation."""
    result=FunctionType(function.__code__,globals(),function.__name__,function.__defaults__,function.__closure__)
    result.__kwdefaults__=deepcopy(function.__kwdefaults__)
    return result


# These predicates/observer/latch remain the maintained code, not a second sender.
production_record=_reuse(previous.production_record)
decision=_reuse(previous.decision)
validate=_reuse(previous.validate)
identity=_reuse(previous.identity)
guard=_reuse(previous.guard)
capture=_reuse(previous.capture)
exchanges=_reuse(previous.exchanges)
production_entry=contextmanager(_reuse(previous.production_entry.__wrapped__))


class Supplier:
    def __init__(self,role): self.role=role; self.source=suppliers()[role]
    def __repr__(self): return '<SavedFinerPairSupplier; secret not cached>'
    guard=_reuse(previous.Supplier.guard)
    __call__=_reuse(previous.Supplier.__call__)


def report(uid):
    if uid!=UID:return _prior['report'](uid)
    registration=p.read(op.BASE/UID/'registration.json'); reference=archive.reference(uid)
    views=closed._Views(_scope['record']); original=archive._ArchivedCoordinator.__init__
    def init(view,ref,saved):
        p.require(type(view) is archive._ArchivedCoordinator and ref==reference and saved==registration,
            'Exact authenticated closed projection required')
        original(view,ref,saved);views.certify(view.record)
    _scope['views']=views
    try:
        with patch.object(archive._ArchivedCoordinator,'__init__',init):
            folder,_,_,snap,_,_,_,_=archive._load(reference)
        p.require(len(views.allowed)==1, 'One original archived projection required')
    finally:_scope['views']=None
    plan=registration['plan'];ensure(plan); claims=snap['requests']; comparisons={}
    reviewers={role:{'reviewer_id':provider+'::'+model,'reviewer_kind':'model'}
               for role,(provider,model) in proposal.REVIEWERS.items()}
    for sample in design()['samples_local_only']:
        slots={}
        for row in design()['rows']:
            if row['answer_alias_local_only']!=sample['alias']:continue
            claim=next((r for r in claims if r['slot']==row['slot']),None)
            state=claim['state'] if claim else 'not_dispatched'; item=None
            if state=='accepted':
                item=deepcopy(sample['item']);item['review']=claim['value']['review']
                p.require(review.q.anchors.evaluate(item)==claim['value']['component_result'], 'Saved ordinal interpreter differs')
            slots[row['role']]={'state':state,'item':item,'protocol':pair.PROTOCOL if state=='accepted' else None}
        comparisons[sample['alias']]=pair.compare(sample['item'],reviewers,slots)
    within={}
    for role in proposal.REVIEWERS:
        a,b=(comparisons[x]['reviews'][role]['evaluation'] for x in ('A','B'))
        available=a['state']==b['state']=='graded'
        within[role]={'state':('same_determinate_level' if a['level']==b['level'] else 'different_determinate_levels')
            if available else 'unresolved_or_missing','levels':[a['level'],b['level']],
            'direction':(0 if a['level']==b['level'] else 1 if a['level']>b['level'] else -1) if available else None}
    return {'version':VERSION,'run_id':UID,'closed_verified':True,'planned_requests':4,
        'accepted':sum(r['state']=='accepted' for r in claims),'rejected':sum(r['state']=='rejected' for r in claims),
        'unknown':sum(r['state']=='unknown' for r in claims),'not_dispatched':4-len(claims),
        'wire_entries':snap['dispatches'],'terminal_reason':p.read(folder/'closure.json')['terminal_reason'],
        'budget':snap['owned_accounting'],'answer_reviewer_comparisons':comparisons,'within_judge_answer_comparison':within,
        'historical_comparison_local_only':{v['alias']:v['historical_comparison_local_only'] for v in design()['samples_local_only']},
        'known_token_cost_estimate_usd':str(sum((Decimal(r['billing']['token_estimate_usd']) for r in claims if r['billing']),Decimal(0))),
        'known_fee_adjusted_estimate_usd':str(sum((Decimal(r['billing']['estimated_reserved_usd']) for r in claims if r['billing']),Decimal(0))),
        'unknown_charge_requests':sum(r['billing'] is None or r['billing']['unexpected'] for r in claims),
        'overall_score':None,'category_scores':None,'historical_scores_changed':False,'missing_is_zero':False,
        'clinical_validation':False,'repeat_reliability_established':False,'holds_released':False,'replay_calls':0}


@contextmanager
def hooks(record,plan,base,*,live=False):
    global _scope,_prior
    p.require(_scope is None, 'No nested saved-review installation')
    targets=[('identity',s,'identity'),('context',s,'context'),('evaluate',s,'evaluate'),
        ('enabled',s,'enabled'),('no_resend',s,'no_resend'),('validate',c,'validate_plan'),
        ('bound',epoch,'bound'),('guard',epoch,'guard'),('capture',op.Registry,'capture_wire'),
        ('exchanges',archive,'exchanges'),('report',archive,'report')]
    _prior={key:getattr(obj,name) for key,obj,name in targets}
    _scope={'record':record,'plan':plan,'live':live,'plans_json':record.plans_json,
        'installed_plans':c._load(record.plans_json),'historical_record':base}
    values={'identity':identity,'context':lambda v,r,a:context(v,r,a) if selected(v) else _prior['context'](v,r,a),
        'evaluate':lambda m,r,x,y:evaluate(m,r,x,y) if m.get('saved_finer_version')==VERSION else _prior['evaluate'](m,r,x,y),
        'enabled':lambda v:selected(v) or _prior['enabled'](v),'no_resend':no_resend,'validate':validate,
        'bound':bound,'guard':guard,'capture':capture,'exchanges':exchanges,'report':report}
    try:
        with ExitStack() as stack:
            for key,obj,name in targets:stack.enter_context(patch.object(obj,name,values[key]))
            stack.enter_context(patch.object(op,'sources',sources))
            yield _scope
    finally:_scope=None


@contextmanager
def installed(plan,*,live=False,replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT/c.OWNED)==PARENT_SHA and not (op.BASE/UID).exists() and not (op.ORIGINS/UID).exists(),
            'Changed parent or consumed origin; no resume')
    with previous.installed(facts()['registration']['plan'],replay=True) as old:
        base=old['record'];plans=c._load(base.plans_json);p.require(UID not in plans,'Already installed');plans[UID]=plan
        handles=dict(base.handles)
        for role,a in plan['accounts'].items():handles[a['supplier_handle']]=Supplier(role) if live else denied
        record=replace(base,plans_json=p.encoded(plans),source_json=p.encoded(sources()),handles=MappingProxyType(handles))
        with patch.object(c,'_APPLICATION_INSTALLATIONS',MappingProxyType({record.project_id:record})):
            with hooks(record,plan,base,live=live) as scope:
                scope['store']=None if replay else op.JoinedStore(record,c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap=scope['store'].snapshot();p.require(s.frozen_parent(snap)==facts()['parent'],'Fresh complete parent differs')
                    validate(record,UID,plan,record.clock());decision(record,snap,plan,record.clock(),reserve=ENVELOPE)
                yield scope


def check():
    before=p.digest(p.ROOT/c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name,side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(),'Another writer is active')
        p.require(proposal.build()==design(),'Fresh finite history/source/parent proposal differs')
        plan=build(c._utc())
        with installed(plan) as scope:
            snap=scope['store'].snapshot();budget=decision(scope['record'],snap,plan,scope['record'].clock(),reserve=ENVELOPE)
            quotes=[]
            for row in rows():
                ctx=context(plan,row);no_resend(scope['record'],snap,plan,row,ctx)
                quotes.append(s.quote(plan['manifest'],row,ctx)['maximum_usd'])
            p.require(sum(map(Decimal,quotes))<=Decimal('.72'),'Outer reserve insufficient')
            p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS,'Read-only check enabled paid entry')
    p.require(p.digest(p.ROOT/c.OWNED)==before==PARENT_SHA,'Read-only check changed ledger')
    return {'status':'checked_not_admitted','checked_at':c._utc().isoformat(),'source_sha256':sources(),
        'plan_sha256':p.sha(plan),'parent_sha256':before,'planned':4,'outer_reserve_usd':'0.720000',
        'quotes_usd':quotes,'current_exposure_usd':budget['new_estimated_reserved_usd'],
        'remaining_usd':budget['new_remaining_usd'],'paid_calls':0,'new_reservations':0}


activate=_reuse(previous.activate)
replay=_reuse(previous.replay)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('check','activate','replay'))
    args=parser.parse_args();print(json.dumps(globals()[args.command](),ensure_ascii=False,sort_keys=True))
