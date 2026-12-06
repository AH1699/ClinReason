"""One fixed four-slot installation; the maintained operator remains the sender.

Import and preparation are offline. run() requires the separately pinned ready
packet, a fresh project scan, a never-created owned store/origin, and the standing
owner-authorized finite scope. A consumed or interrupted installation is never
recreated, resumed, retried, or replaced by this module.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import sqlite3
from types import MappingProxyType

from . import shared_operator_v1 as op
from . import existing_google_supplier_v1 as supplier

c, p, x = op.owned, op.p, op.owned.experiments
VERSION = 'triage-probe-live-v1-fixed'
SELF = 'benchmark/partner_beta/triage_probe_live_v1.py'
PROJECT = 'ClinReason-triage-probe-v1'
UID = 'triage-component-probe-v1-four-slots'
PREP = 'data/proposals/triage_component_probe_preparation_v1.json'
PREP_SHA = '06a5570d484d9b39f526e59b849d689f7be9690d494a37ff78c01d634cf732f1'
PRICE = 'data/audit/triage_probe_live_v1_public_prices.json'
SOURCE = 'data/audit/triage_probe_live_v1_accepted_source.json'
AUTHORITY = 'data/audit/triage_probe_live_v1_authority.json'
READY = 'data/audit/triage_probe_live_v1_ready.json'
OFFLINE = 'data/audit/triage_probe_live_v1_offline_verified.json'
SUPPLIER_NAME = 'existing-local-gemini-key-for-fixed-triage-probe'
CAP = '2.000000'
MODEL_IDENTITIES = {'google::gemini-3.8-flash': 'google::gemini-3.8-flash',
                    'google::gemini-3.5-flash-lite': 'google::gemini-3.5-flash-lite'}


def _pinned(path, digest):
    raw = c._read_file(p.ROOT, path)
    p.require(hashlib.sha256(raw).hexdigest() == digest, 'Fixed source bytes changed: ' + path)
    return c.strict_json(raw, 64*1024*1024)


def source_pins():
    names = (SELF, 'benchmark/partner_beta/existing_google_supplier_v1.py',
             'benchmark/partner_beta/exact_file_metadata_v1.py', 'benchmark/local_settings.py',
             'benchmark/partner_beta/saved_judge_v2.py', 'benchmark/partner_beta/saved_judge_v1.py',
             PRICE, PREP, c.FINITE_HISTORY_PROOF, supplier.LEGACY)
    return {name:p.digest(p.ROOT/name) for name in names}


def build(snapshot, at, expires):
    """Compile nonsecret fixed data only; no installation, key read or spending."""
    c.baseline.historical_snapshot(snapshot)
    prep = _pinned(PREP, PREP_SHA)
    proof = _pinned(c.FINITE_HISTORY_PROOF, c.FINITE_HISTORY_SHA)
    existing = supplier.existing_source()
    evidence = p.read(p.ROOT/PRICE)
    p.require(evidence['provider'] == 'google' and evidence['model'] == supplier.PROFILE['model'] and
              evidence['standard_text_per_million_usd'] == ['0.75','3.75'] and
              datetime.fromisoformat(evidence['observed_at']) <= at < expires <=
              datetime.fromisoformat(evidence['valid_until']), 'Current public pricing does not support this fixed plan')
    first = prep['source']['first']
    original = _pinned(first['path']+'/payload.json', prep['source']['original_payload_raw_file_sha256'])
    p.require(first['status'] == 'accepted' and prep['source']['original_requests_remain_consumed'] is True,
              'Only the previously accepted source may be used as data')
    saved = {'status':'accepted','split':'development','packet':deepcopy(prep['source']['packet']),
             'case_identity':x.language_case_identity('HC-MT-TRIAGE-019','en'),
             'original_identity':{'family_id':'HC-MT-TRIAGE-019','language':'en','stage':'initial',
                'candidate_provider':'google','candidate_model':'gemini-3.5-flash-lite',
                'judge_provider':'google','judge_model':'gemini-3.8-flash','job_id':first['job_id'],'payload':original}}
    ids = x.original_identity(saved, MODEL_IDENTITIES, domain='real-project')
    saved['historical_semantic'] = ids['semantic']
    account = {'account_ref':existing['account_ref'], 'provider':'google',
               'endpoint':supplier.PROFILE['endpoint'], 'model':supplier.PROFILE['model'],
               'api_shape':'google_interactions', 'supplier_handle':SUPPLIER_NAME}
    accounts = {'judge_first':account}; models = {'judge_first':MODEL_IDENTITIES['google::gemini-3.8-flash']}
    basis = x.google_billed_basis()
    settings = {'generation':{'max_output_tokens':32768,'thinking_level':'medium'},
                'input_token_ceiling':50992, 'billed_output_ceiling':65536,
                'bound_evidence_sha256':p.sha(basis), 'billed_output_basis':basis}
    e = {'version':x.VERSION,'study_id':UID,
         'source':{'path':SOURCE,'sha256':p.sha(saved),'packet_sha256':p.sha(saved['packet']),
                   'answer_sha256':hashlib.sha256(saved['packet']['transcript'][-1]['content'].encode()).hexdigest(),
                   'historical_semantic':ids['semantic'],'original_logical':ids['logical'],'original_payload':ids['payload']},
         'settings':settings, 'source_reuse_policy':x.SOURCE_DATA_POLICY,
         'arms':{arm:hashlib.sha256(v['payload']['system_instruction'].encode()).hexdigest() for arm,v in prep['arms'].items()},
         'slot_schedule':['A1','B1','B2','A2'], 'account_sha256':p.sha(accounts),
         'model_identities':models,'maximum_usd':CAP,'expires_at':expires.isoformat(),'data_scope':list(c.DATA_SCOPE)}
    auth_fields = ('study_id','source','settings','arms','slot_schedule','account_sha256',
                   'model_identities','maximum_usd','expires_at','data_scope','source_reuse_policy')
    e['authorization'] = {key:deepcopy(e[key]) for key in auth_fields}
    e['authority_source'] = {'path':AUTHORITY,'sha256':p.sha(e['authorization'])}
    e['slots'] = []
    for sid in e['slot_schedule']:
        payload = deepcopy(prep['arms'][sid[0]]['payload'])
        p.require(p.sha(payload) == proof['wire_sha256'][sid[0]], 'Frozen wire changed')
        e['slots'].append({'slot_id':sid,'protocol':x.s36.VERSION if sid[0]=='A' else x.variant.VERSION,
            'wire_sha256':p.sha(payload),'settings_sha256':p.sha(settings),
            'context':{'packet':saved['packet'],'payload':payload,'model':account['model'],
                       'provider':'google','endpoint_descriptor':account['endpoint']}})
    e['grant_sha256'] = p.sha(e)
    history_sources = {c.FINITE_HISTORY_PROOF:c.FINITE_HISTORY_SHA, **proof['evidence_sha256']}
    records = {name:_pinned(name,digest) for name,digest in proof['evidence_sha256'].items()}
    history = {'version':c.VERSION,'domain':'real-project','complete':False,'sources_sha256':history_sources,
               **{key:sorted(values) for key,values in c._finite_history_blocks(proof,records).items()},
               'finite_scope':{'version':c.FINITE_HISTORY,'proof_sha256':c.FINITE_HISTORY_SHA,'grant_sha256':e['grant_sha256']}}
    rows = [{'id':'experiment__'+e['grant_sha256']+'__'+s['slot_id'],'kind':'judge_first','stage':'initial',
             'model':account['model'],'cell_id':saved['packet']['case_id'],'experiment_slot':i,'dependencies':[]}
            for i,s in enumerate(e['slots'])]
    prices = {'fixture_only':False,'observed_at':evidence['observed_at'],'expires_at':expires.isoformat(),
              'judge_first':evidence['standard_text_per_million_usd'],'reserve_multiplier':'1.30',
              'reserve_fee_usd':'0.10','usage_fee_usd':'0.01','fees_uncertainty_addressed':True,
              'source':evidence['pricing_url']}
    m = {'fixture_only':False,'rows':rows,'cells':{saved['packet']['case_id']:{'family_id':'HC-MT-TRIAGE-019','language':'en'}},
         'measurement_sha256':p.sha(e),'created_at':at.isoformat(),'deadline':expires.isoformat(),
         'prices':prices,'judge_model':account['model'],'judge_endpoint':account['endpoint'],
         'experimental_settings':settings,'experimental_profile':deepcopy(supplier.PROFILE),
         'config':{'adapter':{'model':'saved-not-generated','max_output_tokens':32768,
                             'timeout_seconds':240,'max_response_bytes':2097152}},
         'operator_config':{'unit_max_calls':4,'intent_max_calls':4,'unit_cap_usd':CAP,'intent_cap_usd':CAP,'unit_seconds':3600}}
    plan = {'version':c.VERSION,'project_id':PROJECT,'run_id':UID,'manifest':m,'accounts':accounts,'model_identities':models,
            'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,'sources_sha256':op.sources(),
            'history_sha256':p.sha(history),'experiment':e,
            'coverage':{'kind':'stage-experiment-no-headline','historical_scores_changed':False},
            'published_price_evidence':{'account_sha256':p.sha(account),'profile_sha256':p.sha(prices),'scope':'real-project',
                'bounds_sha256':settings['bound_evidence_sha256'],'source_url':evidence['pricing_url'],'evidence_sha256':p.digest(p.ROOT/PRICE)},
            'binding':{'manifest_sha256':p.sha(m),'valid_until':expires.isoformat()}}
    meta = {'version':c.VERSION,'project_id':PROJECT,'cap_usd':'50.000000','baseline_snapshot':deepcopy(snapshot),
            'history':history,'model_aliases':MODEL_IDENTITIES,
            'experimental_grants':{e['grant_sha256']:{k:v for k,v in e.items() if k!='grant_sha256'}}}
    total = sum(c.atomic.ticks(x.quote(m,r,x.context(plan,r))['maximum_usd']) for r in rows)
    p.require(total <= c.atomic.ticks(CAP) and c.atomic.ticks(snapshot['cost']['estimated_reserved_total_usd'])+c.atomic.ticks(CAP)<=50000000,
              'Conservative fixed probe would endanger project cap')
    return {'version':VERSION,'run_id':UID,'plan':plan,'metadata':meta,'credential_source':existing,
            'installation_sources':source_pins(),'accepted_source':saved,'authorization':e['authorization'],
            'planning_total_usd':c.atomic.money(total),'unit_ceiling_usd':CAP,
            'model_identity_meaning':'exact provider-qualified requested model IDs; not a resolved backend revision or invented alias',
            'native_admission_is_not_financial_admission':True,'paid_calls':0,'reservation_created_usd':'0.000000'}


def validate_materials(ready, at):
    p.require(ready['version']==VERSION and ready['run_id']==UID and
              ready['installation_sources']==source_pins() and ready['credential_source']==supplier.existing_source(),
              'Fixed installation/source capability changed')
    record = c._Installation(PROJECT,p.ROOT,os.getuid(),'{}',p.encoded(ready['metadata']),
        p.encoded({UID:ready['plan']}),p.encoded(op.sources()),
        MappingProxyType({SUPPLIER_NAME:lambda profile:(_ for _ in ()).throw(PermissionError('Validation only'))}),c._utc,'real-project')
    c.validate_plan(record,UID,ready['plan'],at)
    p.require(p.read(p.ROOT/SOURCE)==ready['accepted_source'] and p.read(p.ROOT/AUTHORITY)==ready['authorization'],
              'Independent source/authority material differs')
    return record


def prepare_files():
    """Generate new offline artifacts once. Does not install a live binding."""
    for path in (SOURCE,AUTHORITY,READY):
        p.require(not (p.ROOT/path).exists(), 'Offline artifact already exists; no replacement')
    at=c._utc();ready=build(c.baseline.current_snapshot(),at,at+timedelta(hours=6))
    for path,value in ((SOURCE,ready['accepted_source']),(AUTHORITY,ready['authorization']),(READY,ready)):
        op._new(p.ROOT/path,value)
    validate_materials(ready,c._utc())
    return {'status':'prepared_not_activated','ready_sha256':p.digest(p.ROOT/READY),
            'planning_total_usd':ready['planning_total_usd'],'unit_ceiling_usd':CAP,
            'baseline':ready['metadata']['baseline_snapshot']['cost'],
            'expires_at':ready['plan']['experiment']['expires_at'],'actual_paid_calls':0}


def _create_store(meta):
    """Exclusive first creation only. Any interruption leaves a consumed target."""
    directory = (p.ROOT/c.OWNED).parent
    p.require(not directory.exists() and directory.parent==directory.parent.resolve(), 'Owned target already exists; no resume/reset')
    directory.mkdir(mode=0o700)
    for name in (c.OWNED,c.LOCK):
        fd=os.open(p.ROOT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.close(fd)
    with sqlite3.connect(p.ROOT/c.OWNED) as db:
        db.executescript('PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL;'
            'CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);'
            'CREATE TABLE units(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
            'CREATE TABLE requests(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
            'CREATE TABLE operations(id TEXT PRIMARY KEY,data TEXT NOT NULL);'
            'CREATE TABLE events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL,hash TEXT NOT NULL);')
        db.execute('INSERT INTO meta VALUES (?,?)',('project',p.encoded(meta)))
    fd=os.open(directory,os.O_RDONLY);os.fsync(fd);os.close(fd)
    return {rel:op._marks(p.ROOT/rel) for rel in ('.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK)}


def run():
    """Explicit one-use entry. No caller payload, route, key, limit or fallback."""
    from .triage_probe_binding_v1 import READY_SHA, OFFLINE_SHA
    p.require(READY_SHA is not None and OFFLINE_SHA is not None, 'Fixed readiness acceptance not installed')
    ready=_pinned(READY,READY_SHA);accepted=_pinned(OFFLINE,OFFLINE_SHA)
    p.require(accepted['ready_sha256']==READY_SHA and accepted['status']=='offline_verified' and
              accepted['installation_sources']==source_pins(), 'Offline acceptance no longer matches')
    p.require(not c._APPLICATION_INSTALLATIONS and not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and
              not (p.ROOT/c.OWNED).parent.exists(), 'Existing installation cannot be replaced or resumed')
    for target in (op.BASE/UID,op.ORIGINS/UID):
        p.require(not target.exists(), 'Existing run origin consumed')
    validate_materials(ready,c._utc())
    fresh=c.baseline.current_snapshot()
    old=ready['metadata']['baseline_snapshot']
    p.require({k:v for k,v in fresh.items() if k not in ('observed_at','expires_at','snapshot_sha256')}==
              {k:v for k,v in old.items() if k not in ('observed_at','expires_at','snapshot_sha256')}, 'Liabilities changed; no stale admission')
    c.baseline.verify_current(fresh)
    meta=deepcopy(ready['metadata']);meta['baseline_snapshot']=fresh
    p.require(c.atomic.ticks(fresh['cost']['estimated_reserved_total_usd'])+c.atomic.ticks(CAP)<=50000000,'Project cap threatened')
    marks=_create_store(meta)
    handle=supplier.ExistingGoogleSupplier(PROJECT,UID,ready['credential_source'],
        {**ready['installation_sources'],READY:READY_SHA,OFFLINE:OFFLINE_SHA,SOURCE:p.digest(p.ROOT/SOURCE),AUTHORITY:p.digest(p.ROOT/AUTHORITY)})
    handles=MappingProxyType({SUPPLIER_NAME:handle})
    record=c._Installation(PROJECT,p.ROOT,os.getuid(),p.encoded(marks),p.encoded(meta),p.encoded({UID:ready['plan']}),
        p.encoded(op.sources()),handles,c._utc,'real-project')
    entry=op._Entry(UID,record);transport=op._TransportAuthority(PROJECT,UID,p.encoded(ready['plan']['accounts']),handles,record.source_json)
    # A fixed in-memory installation, not a persistent/general registration API.
    # Closed/interrupted disk targets remain consumed after these handles vanish.
    before=(c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS)
    try:
        c._APPLICATION_INSTALLATIONS=MappingProxyType({PROJECT:record})
        op._PRODUCTION_OPERATORS=MappingProxyType({(PROJECT,UID):entry})
        op._PRODUCTION_TRANSPORTS=MappingProxyType({(PROJECT,UID):transport})
        return op.run(PROJECT,UID)
    finally:
        c._APPLICATION_INSTALLATIONS,op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS=before
