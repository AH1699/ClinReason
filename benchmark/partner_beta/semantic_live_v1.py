"""One fixed application-owned binding over the EXISTING maintained store.

Preparation/validation are offline. No generic enrollment, new ledger, alternate
sender, retries, successor or old-unit reopening. run() is separately sealed
after offline verification; imports and preparation do not activate it.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import timedelta
import hashlib
import os
from types import MappingProxyType

from . import semantic_scope_closure_v1 as scope
from . import semantic_suppliers_v1 as suppliers
from . import allowance_epoch_v1 as allowance
from . import allowance_enforcement_v1 as epoch

h, p, op, s = scope.h, scope.p, scope.op, scope.s
c = op.owned
VERSION = 'semantic-existing-owned-live-binding-v1'
SELF = 'benchmark/partner_beta/semantic_live_v1.py'
UID = suppliers.UID
PROJECT = 'ClinReason-triage-probe-v1'
PREFIX = 'data/audit/semantic_live_v1_'
READY = PREFIX+'ready.json'
OFFLINE = PREFIX+'offline_verified.json'
PUBLIC_PRICES = PREFIX+'public_prices.json'
OLD_LEDGER_SHA = 'b234701941fb142896ab8336ac2fec11ad378fe45fd3f6d584473f8e08536cf8'


def ref(name, value):
    return {'path': PREFIX+name+'.json', 'sha256': hashlib.sha256(p.encoded(value).encode()).hexdigest()}


def denied(*args, **kwargs):
    raise PermissionError('Read-only binding: no credentials or dispatch')


def pins():
    names = (SELF, scope.SELF, suppliers.SELF, 'benchmark/partner_beta/semantic_handoff_v1.py',
             'scripts/semantic_producer_mapping_v1.py', PUBLIC_PRICES)
    return {n: p.digest(p.ROOT/n) for n in names}


def materials(proof, handoff, snapshot, registration, sources, price, at):
    """Compile only the already-frozen task/settings into the maintained plan."""
    freeze = h.public_inputs()['values'][h.prep.FREEZE]
    p.require(proof['scope_complete'] and proof['handoff_sha256'] == p.sha(handoff) and
              registration['metadata_json'] == p.encoded(snapshot['metadata']) and
              p.sha(handoff['closed_parent']) == allowance.binding()['cutover_parent_sha256'], 'Exact closed cutover required')
    p.require(price['rates'] == {'candidate':['0.15','0.60'], 'review_google':['0.75','3.75'],
                                'review_minimax':['0.30','1.20']} and price['published_standard_rates'] is True,
              'Prepared rates changed; no automatic repricing')
    deadline = at+timedelta(hours=1)
    p.require(op.policy.timestamp(price['observed_at']) <= at < deadline <= op.policy.timestamp(price['valid_until']), 'Published prices expired')
    accounts = {r: {k: sources[r][k] for k in ('account_ref','provider','model','api_shape','supplier_handle')} for r in s.ROLES}
    for role in s.ROLES: accounts[role]['endpoint'] = sources[role]['profile']['endpoint']
    models = {r: a['provider']+'::'+a['model'] for r,a in accounts.items()}
    p.require(models == handoff['scope']['model_identities'] and sources == suppliers.sources(), 'Exact frozen suppliers required')
    prices = {'roles': price['rates'], 'observed_at': price['observed_at'], 'expires_at': price['valid_until'],
              'reserve_multiplier':'1.30','reserve_fee_usd':'0.10','usage_fee_usd':'0.01',
              'fees_uncertainty_addressed':True,'source_urls':price['source_urls']}
    m = {'semantic_version':s.VERSION, 'semantic_task':deepcopy(freeze['task']),
         'semantic_accounts':accounts, 'semantic_settings':deepcopy(handoff['runtime_settings']),
         'candidate_instruction':freeze['candidate_instruction'], 'review_instruction_sha256':s.REVIEW_SHA,
         'fixture_only':False, 'rows':[], 'cells':{}, 'created_at':at.isoformat(), 'deadline':deadline.isoformat(),
         'prices':prices, 'config':{'adapter':{'timeout_seconds':240,'max_response_bytes':2097152}},
         'operator_config':{'unit_max_calls':3,'intent_max_calls':3,'unit_cap_usd':'2.000000',
                            'intent_cap_usd':'2.000000','unit_seconds':3600}}
    plan = {'version':c.VERSION,'project_id':PROJECT,'run_id':UID,'manifest':m,'accounts':accounts,'model_identities':models,
            'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,'sources_sha256':op.sources(),
            'history_sha256':p.sha(snapshot['metadata']['history']),'coverage':deepcopy(s.COVERAGE),
            'new_grant':{'version':s.VERSION,'parent':deepcopy(handoff['closed_parent'])},
            'allowance_epoch':allowance.binding()}
    for role in s.ROLES:
        row = {'kind':role}; row.update(id='semantic__'+s.identity(plan,row), stage=freeze['task']['definition']['stage'],
            cell_id=freeze['task']['criterion_id'], model=accounts[role]['model'],
            dependencies=[] if role=='candidate' else [m['rows'][0]['id']]); m['rows'].append(row)
    m['measurement_sha256'] = p.sha({'task':m['semantic_task'],'roles':s.ROLES,'models':models,'protocol':s.VERSION})
    files = {'scope':proof, 'supplier_sources':sources,
             'route':{'models':models,'accounts':accounts,'freeze_sha256':p.digest(p.ROOT/h.prep.FREEZE),
                      'meaning':'Requested provider model IDs; not resolved backend revisions.'}}
    files['history'] = scope.history(proof,handoff,ref('scope',proof))
    role_refs = {k:ref(k,files[k]) for k in ('supplier_sources','route')}
    files['roles'] = {'version':s.VERSION,'domain':'real-project','accounts':accounts,'model_identities':models,
        'identity_meaning':'provider_qualified_requested_models_not_backend_revision',
        'sources_sha256':{v['path']:v['sha256'] for v in role_refs.values()},
        'binding_evidence':{r:{'account_supplier':role_refs['supplier_sources']['path'],
                              'model_route':role_refs['route']['path']} for r in s.ROLES}}
    files['prices'] = {'domain':'real-project','account_sha256':p.sha(accounts),'prices':prices,
                       'settings_sha256':p.sha(m['semantic_settings'])}
    files['cutover'] = {'version':epoch.VERSION,'domain':'real-project','project_id':PROJECT,
        'authority_sha256':allowance.AUTHORITY_SHA,'metadata_sha256':p.sha(snapshot['metadata']),
        'parent':deepcopy(handoff['closed_parent'])}
    plan['new_grant'].update(history_source=ref('history',files['history']),role_source=ref('roles',files['roles']))
    plan['published_price_evidence'] = ref('prices',files['prices']); plan['allowance_cutover'] = ref('cutover',files['cutover'])
    plan['binding'] = {'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
    files['authority'] = {'version':s.VERSION,'binding_sha256':s.binding(plan),'domain':'real-project',
                          'scope':'one_distinct_unit_no_resume_no_score_adoption'}
    plan['new_grant']['authority_source'] = ref('authority',files['authority'])
    candidate = s.context(plan,m['rows'][0],{})
    p.require(p.sha(candidate['payload']) == handoff['request_state']['candidate']['payload_sha256'], 'Frozen candidate drift')
    quotes = []
    sentinel = {m['rows'][0]['id']:{'value':{'text':'OFFLINE TEMPLATE ONLY; NOT A MODEL ANSWER'}}}
    for row in m['rows']:
        q = s.quote(m,row,s.context(plan,row,{} if row['kind']=='candidate' else sentinel))
        if row['kind'] != 'candidate': q['payload_sha256'] = None
        quotes.append(q)
    p.require(sum(op.policy.ticks(q['maximum_usd']) for q in quotes) <= 2000000, 'Frozen scenarios exceed envelope')
    return {'version':VERSION,'run_id':UID,'project_id':PROJECT,'plan':plan,'files':files,
            'old_registration_sha256':p.sha(registration),'metadata_json':registration['metadata_json'],
            'old_plans_json':registration['plans_json'],'installation_marks':registration['installation_marks'],
            'supplier_sources':sources,'installation_sources':pins(),'cutover_ledger_sha256':OLD_LEDGER_SHA,
            'quotes':quotes,'estimated_scenario_usd':op.policy.dollars(sum(op.policy.ticks(q['maximum_usd']) for q in quotes)),
            'outer_reservation_usd':'2.000000','no_score_adoption':True,'no_resume':True,
            'actual_admission':False,'provider_calls':0}


def record(ready, *, live=False):
    p.require(ready['version']==VERSION and ready['run_id']==UID and ready['project_id']==PROJECT,
              'Wrong fixed installation')
    handles = {a['supplier_handle']:denied for plan in c._load(ready['old_plans_json']).values()
               for a in plan['accounts'].values()}
    for role, source in ready['supplier_sources'].items():
        handles[source['supplier_handle']] = suppliers.SemanticSupplier(PROJECT,role,source) if live else denied
    plans = c._load(ready['old_plans_json']); p.require(UID not in plans, 'New unit already present')
    plans[UID] = ready['plan']
    return c._Installation(PROJECT,p.ROOT,os.getuid(),p.encoded(ready['installation_marks']),ready['metadata_json'],
        p.encoded(plans),p.encoded(op.sources()),MappingProxyType(handles),c._utc,'real-project')


def validate(ready, *, fresh=True):
    p.require(ready['installation_sources']==pins() and ready['plan']['sources_sha256']==op.sources() and
              ready['supplier_sources']==suppliers.sources(), 'Fixed implementation/supplier evidence changed')
    for name, value in ready['files'].items():
        r = ref(name,value); p.require(h.read(p.ROOT,r['path'],r['sha256'])==value, 'Independent material changed')
    rec = record(ready); c.validate_plan(rec,UID,ready['plan'],c._utc())
    if fresh:
        snapshot,parent,digest = h.prep.parent_snapshot()
        p.require(digest==OLD_LEDGER_SHA and parent==ready['plan']['new_grant']['parent'], 'Current parent changed')
        epoch.guard(rec,snapshot,ready['plan'],c._utc(),reserve=2000000)
    return rec


def prepare():
    """Write NEW offline artifacts once; no store/catalogue mutation or keys."""
    p.require(not (p.ROOT/READY).exists() and all(not (p.ROOT/(PREFIX+n+'.json')).exists()
        for n in ('scope','history','supplier_sources','route','roles','prices','cutover','authority')), 'No overwrite/reprepare')
    proof,handoff = scope.build(); snap,parent,digest = h.prep.parent_snapshot()
    old = h.prep.closed.live; registration = p.read(op.ORIGINS/old.UID/'registration.json')
    p.require(digest==OLD_LEDGER_SHA,'Actual closed store changed')
    ready = materials(proof,handoff,snap,registration,suppliers.sources(),p.read(p.ROOT/PUBLIC_PRICES),c._utc())
    for name,value in ready['files'].items(): op._new(p.ROOT/(PREFIX+name+'.json'),value)
    op._new(p.ROOT/READY,ready); validate(ready)
    return {'status':'offline_prepared_not_admitted','ready_sha256':p.digest(p.ROOT/READY),
            'estimated_scenario_usd':ready['estimated_scenario_usd'],'outer_reservation_usd':'2.000000',
            'deadline':ready['plan']['manifest']['deadline'],'paid_calls':0}


@contextmanager
def installed(ready, *, live=False, consumed=False):
    """Fixed in-memory binding, same owned file/inodes/metadata and old plan."""
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op._RUNNING, 'Cannot replace an active binding')
    rec = record(ready,live=live); entry = op._Entry(UID,rec,consumed=consumed)
    transport = op._TransportAuthority(PROJECT,UID,p.encoded(ready['plan']['accounts']),rec.handles,rec.source_json)
    before = c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS
    try:
        c._APPLICATION_INSTALLATIONS=MappingProxyType({PROJECT:rec})
        op._PRODUCTION_OPERATORS=MappingProxyType({(PROJECT,UID):entry})
        op._PRODUCTION_TRANSPORTS=MappingProxyType({(PROJECT,UID):transport})
        yield entry,transport
    finally:
        c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before


def accepted():
    from .semantic_live_v1_binding import READY_SHA, OFFLINE_SHA
    ready=h.read(p.ROOT,READY,READY_SHA); verified=h.read(p.ROOT,OFFLINE,OFFLINE_SHA)
    p.require(verified['ready_sha256']==READY_SHA and verified['status']=='offline_verified' and
              verified['installation_sources']==pins(), 'Offline acceptance changed')
    return ready


def run():
    ready=accepted()
    p.require(all(not target.exists() for target in op.paths(UID)), 'Consumed run cannot resume or repeat')
    validate(ready)
    proof,handoff=scope.build()
    p.require(proof==ready['files']['scope'], 'Independent finite closure changed')
    with installed(ready,live=True):
        return op.run(PROJECT,UID)


def replay():
    """Closed actual archive only; deny handles cannot call credentials/network."""
    from . import shared_archive_v1 as archive
    ready=accepted()
    with installed(ready,consumed=True):
        report=archive.report(UID)
        reference=archive.reference(UID)
        p.require(p.digest(p.ROOT/c.OWNED)==reference['artifact_sha256']['execution.sqlite'],
                  'Archive is not the latest current balance')
        return report
