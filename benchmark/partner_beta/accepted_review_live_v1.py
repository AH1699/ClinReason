"""Fixed accepted-source one-review binding; import/prepare never dispatch.

Uses the existing ledger, unchanged cutover and maintained op.run only. A new
verification seal is mandatory before the one-shot entry can be used.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import os
from types import MappingProxyType

from . import accepted_review_runner_v1 as r
from . import accepted_review_supplier_v1 as supplier
from . import semantic_live_v1 as old

p,c,s,op=r.p,r.c,r.s,r.op
UID=supplier.UID
PROJECT=old.PROJECT
SELF='benchmark/partner_beta/accepted_review_live_v1.py'
PREFIX='data/audit/accepted_review_v1_'
READY=PREFIX+'ready.json'
VERIFIED=PREFIX+'verified.json'
PRICES=PREFIX+'public_prices.json'
PARENT_SHA='cdadbdc6f5159c6b3b7762b7ad1370d8d8e364f882e70860458593f431f3a8cf'


def ref(name,value):return {'path':PREFIX+name+'.json','sha256':p.sha(value)}


def parent():
    p.require(p.digest(p.ROOT/c.OWNED)==PARENT_SHA,'Latest closed parent changed; no automatic rebinding')
    with old.installed(old.accepted(),consumed=True) as (entry,_):
        snapshot=op.JoinedStore(entry.record,c._APPLICATION_INSTALLATIONS).snapshot()
    p.require(p.digest(p.ROOT/c.OWNED)==PARENT_SHA,'Parent changed during read')
    return snapshot


def build(at=None):
    """New immutable proposal only; no real installation/admission or keys."""
    at=at or c._utc();facts=r.source.load();snap=parent()
    price=p.read(p.ROOT/PRICES)
    p.require(price['published_standard_rates'] and price['rates_per_million_tokens']==['0.30','1.20'] and
              price['model']=='MiniMax-M3' and price['service_tier']=='standard' and
              s.p.timestamp(price['observed_at'])<=at<at+timedelta(hours=1)<=s.p.timestamp(price['valid_until']),
              'Current published single-review price/window unavailable')
    original=p.read(op.ORIGINS/old.UID/'registration.json')
    source=supplier.source();account={k:source[k] for k in ('account_ref','provider','model','api_shape','supplier_handle')}
    account['endpoint']=source['profile']['endpoint'];accounts={r.ROLE:account}
    prices={'roles':{r.ROLE:price['rates_per_million_tokens']},'observed_at':price['observed_at'],'expires_at':price['valid_until'],
        'reserve_multiplier':'1.30','reserve_fee_usd':'0.10','usage_fee_usd':'0.01',
        'fees_uncertainty_addressed':True,'source_urls':price['source_urls']}
    m={'semantic_version':s.VERSION,'accepted_review_version':r.VERSION,'quote_contract_version':r.q.VERSION,
        'semantic_task':facts['task'],'semantic_accounts':accounts,'semantic_settings':{r.ROLE:facts['settings']},
        'rows':[{**facts['row'],'dependencies':[]}],'cells':{},'fixture_only':False,
        'created_at':at.isoformat(),'deadline':(at+timedelta(hours=1)).isoformat(),'prices':prices,
        'config':{'adapter':{'timeout_seconds':240,'max_response_bytes':2097152}},
        'operator_config':{'unit_max_calls':1,'intent_max_calls':1,'unit_cap_usd':'0.230000','intent_cap_usd':'0.230000','unit_seconds':3600}}
    plan={'version':c.VERSION,'project_id':PROJECT,'run_id':UID,'manifest':m,'accounts':accounts,
        'model_identities':{r.ROLE:facts['descriptor']['reviewer_id']},'data_scope':list(c.DATA_SCOPE),
        'retries':0,'fallback':False,'resume':False,'sources_sha256':op.sources(),
        'history_sha256':p.sha(snap['metadata']['history']),'coverage':deepcopy(s.COVERAGE),
        'accepted_source':facts['descriptor'],'quote_contract':r.q.descriptor(),
        'new_grant':{'version':r.VERSION,'parent':s.frozen_parent(snap)},
        'allowance_epoch':deepcopy(original['plan']['allowance_epoch']),
        'allowance_cutover':deepcopy(original['plan']['allowance_cutover'])}
    m['measurement_sha256']=p.sha(r.history_scope(plan))
    # Actual source scope is derived from the unchanged installed history plus
    # ALL closed parent requests. No block is deleted and no new UID is novelty.
    with old.installed(old.accepted(),consumed=True) as (entry,_):history=r.history_proof(entry.record,plan)
    files={'history':history,'supplier':source,'route':{'version':r.VERSION,'accounts':accounts,
        'models':plan['model_identities'],'public_price_source_sha256':p.digest(p.ROOT/PRICES),
        'accepted_source_sha256':p.sha(facts['descriptor'])}}
    role_refs={k:ref(k,files[k]) for k in ('supplier','route')}
    files['roles']={'version':r.VERSION,'domain':'real-project','accounts':accounts,'model_identities':plan['model_identities'],
        'identity_meaning':'provider_qualified_requested_models_not_backend_revision',
        'sources_sha256':{v['path']:v['sha256'] for v in role_refs.values()},
        'binding_evidence':{r.ROLE:{'account_supplier':role_refs['supplier']['path'],'model_route':role_refs['route']['path']}}}
    files['prices']={'domain':'real-project','account_sha256':p.sha(accounts),'prices':prices,'settings_sha256':p.sha(m['semantic_settings'])}
    plan['new_grant'].update(history_source=ref('history',history),role_source=ref('roles',files['roles']))
    plan['published_price_evidence']=ref('prices',files['prices'])
    plan['binding']={'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
    files['authority']={'version':r.VERSION,'binding_sha256':s.binding(plan),'domain':'real-project',
        'scope':'one_saved_source_review_no_resume_no_backfill_no_score_adoption'}
    plan['new_grant']['authority_source']=ref('authority',files['authority'])
    quote=s.quote(m,m['rows'][0],r.context(plan,m['rows'][0],{}))
    p.require(s.p.ticks(quote['maximum_usd'])<=230000,'Conservative estimate exceeds fixed envelope')
    p.require(snap['accounting']['allowance_epoch']['new_remaining_usd']=='48.000000','Current allowance changed')
    return {'version':r.VERSION,'run_id':UID,'project_id':PROJECT,'plan':plan,'files':files,
        'metadata_json':original['metadata_json'],'installation_marks':original['installation_marks'],
        'old_plans_json':p.encoded({**c._load(original['plans_json']),old.UID:original['plan']}),
        'source_json':p.encoded(op.sources()),'parent_ledger_sha256':PARENT_SHA,'supplier_source':source,
        'quote':quote,'outer_reservation_usd':'0.230000','remaining_after_reservation_usd':'47.770000',
        'latest_parent_not_original_cutover':p.sha(plan['new_grant']['parent'])!=plan['allowance_epoch']['cutover_parent_sha256'],
        'provider_calls':0,'actual_admission':False}


def record(ready,live=False):
    p.require(ready['version']==r.VERSION and ready['run_id']==UID and ready['project_id']==PROJECT,'Fixed one-review installation only')
    plans=c._load(ready['old_plans_json']);p.require(UID not in plans,'Consumed unit cannot reopen');plans[UID]=ready['plan']
    handles={a['supplier_handle']:old.denied for plan in plans.values() for a in plan['accounts'].values()}
    handle=ready['plan']['accounts'][r.ROLE]['supplier_handle']
    handles[handle]=supplier.Supplier(PROJECT,ready['supplier_source']) if live else old.denied
    return c._Installation(PROJECT,p.ROOT,os.getuid(),p.encoded(ready['installation_marks']),ready['metadata_json'],
        p.encoded(plans),p.encoded(op.sources()),MappingProxyType(handles),c._utc,'real-project')


def validate(ready):
    p.require(ready['source_json']==p.encoded(op.sources()) and ready['supplier_source']==supplier.source(),
              'Frozen implementation or supplier metadata changed')
    for name,value in ready['files'].items():
        reference=ref(name,value);raw=c._read_file(p.ROOT,reference['path'])
        p.require(r.source.assessment.sha(raw)==reference['sha256'],'Frozen grant evidence changed')
    rec=record(ready);c.validate_plan(rec,UID,ready['plan'],c._utc())
    snapshot=parent();p.require(s.frozen_parent(snapshot)==ready['plan']['new_grant']['parent'],'Latest parent changed')
    s.carry_guard(snapshot,ready['plan']);old.epoch.guard(rec,snapshot,ready['plan'],c._utc(),reserve=230000)
    return rec


def prepare():
    p.require(not(p.ROOT/READY).exists() and not(p.ROOT/VERIFIED).exists(),'No overwrite or reprepare')
    ready=build()
    for name,value in ready['files'].items():op._new(p.ROOT/ref(name,value)['path'],value)
    op._new(p.ROOT/READY,ready);validate(ready)
    return ready


@contextmanager
def installed(ready,live=False,consumed=False):
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op._RUNNING,
              'Cannot replace active installation')
    rec=record(ready,live=live);entry=op._Entry(UID,rec,consumed=consumed)
    transport=op._TransportAuthority(PROJECT,UID,p.encoded(ready['plan']['accounts']),rec.handles,rec.source_json)
    before=c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS
    try:
        c._APPLICATION_INSTALLATIONS=MappingProxyType({PROJECT:rec})
        op._PRODUCTION_OPERATORS=MappingProxyType({(PROJECT,UID):entry})
        op._PRODUCTION_TRANSPORTS=MappingProxyType({(PROJECT,UID):transport})
        yield entry,transport
    finally:c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before


def run():
    from .accepted_review_v1_binding import VERIFIED_SHA,READY_SHA
    p.require(p.digest(p.ROOT/VERIFIED)==VERIFIED_SHA and p.digest(p.ROOT/READY)==READY_SHA,'Independent frozen acceptance changed')
    proof=p.read(p.ROOT/VERIFIED);ready=p.read(p.ROOT/READY)
    p.require(proof['ready_sha256']==READY_SHA and proof['status']=='offline_verified_no_admission','Missing offline acceptance')
    p.require(all(not path.exists() for path in (op.BASE/UID,op.ORIGINS/UID)),'Consumed origin: never resume')
    with r.active():
        validate(ready)
        with installed(ready,live=True):return op.run(PROJECT,UID)


def replay():
    ready=p.read(p.ROOT/READY)
    with r.active(),installed(ready,consumed=True):return r.archive.report(UID)
