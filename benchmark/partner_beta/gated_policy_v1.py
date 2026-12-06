"""Closed production admission, anchored history and practical estimate policy.

No credential discovery or network. Fixture profiles are not published prices.
The empty production trust registry cannot be populated by caller configuration.
"""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
import sqlite3
import tempfile

from . import controller_gemini_v2 as shared
from .budget import require, sha, encoded, ticks, dollars, CAP, safe

ROOT=shared.ROOT
VERSION='partner-beta-gated-v3'
RECEIPT='data/audit/partner_gemini_v2_controller_verified.json'
RECEIPT_HASH='b1e5a21031cfbdebef5fc6370e0b461d25b50a54554aa2d182d418b2b91dd778'
PRODUCTION_INTENTS=MappingProxyType({})
PRODUCTION_LEDGER=ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite'
BASE=shared.BASE
CODE=('benchmark/partner_beta/gated_policy_v1.py','benchmark/partner_beta/intent_ledger_v1.py',
      'benchmark/partner_beta/gated_http_v1.py','benchmark/partner_beta/gated_controller_v3.py',
      'scripts/partner_beta_gated_v3.py','config/partner_beta_gated_v3.example.json')


def timestamp(value):
    d=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(d.tzinfo is not None,'Timezone required')
    return d


def now():return datetime.now(timezone.utc)


def mock_location(path):
    p=safe(path)
    require(p.resolve()==p and p.is_relative_to(Path(tempfile.gettempdir()).resolve())
            and not p.is_relative_to(ROOT),'Writable fixture ledgers must be isolated temporary files')
    return p


def logical_id(job_id):
    # Independent of directory, process, unit/window, prices, expiry and caps.
    return sha({'measurement_contract':'frozen-partner-panel-v2','job_id':job_id})


def anchors():
    from scripts.partner_beta_evidence import verify_hashes,tree_hash
    require(shared.runner.digest(ROOT/RECEIPT)==RECEIPT_HASH,'Prior integration receipt changed')
    receipt=shared.runner.read(ROOT/RECEIPT);verify_hashes(ROOT,receipt['artifact_sha256'])
    verify_hashes(ROOT,receipt['preserved_receipts_sha256'])
    for path,r in receipt['rehearsals'].items():
        require(tree_hash(ROOT/path)==(r['tree']['files'],r['tree']['sha256']),'Prior rehearsal changed')
    sources=shared.protected_sources()
    sources.update({p:shared.runner.digest(ROOT/p) for p in (*CODE,RECEIPT,'data/audit/s94_window9_closed_readout.json')})
    require(tree_hash(ROOT/shared.v2.DIRECTORY)==(1659,'679453c154a0ccf5dddd43fd4ff577ad982787e436bcf0a40f3d216d97cd35e1'),'Closed real tree changed')
    require(shared.runner.digest(ROOT/shared.v2.REGISTRY)=='a8cb0c4ef055a3a492da5351a6b01356568bb7be1078143b21375bc4ec5a4100','Closed real ledger changed')
    m=shared.runner.read(ROOT/shared.v2.DIRECTORY/'manifest.json')
    with sqlite3.connect((ROOT/shared.v2.REGISTRY).as_uri()+'?mode=ro',uri=True) as db:
        rows=db.execute('SELECT id,state FROM requests ORDER BY position').fetchall()
    require(len(rows)==236 and all(s=='accepted' for _,s in rows),'Closed real results changed')
    blocked=set(m['prior_banned_ids'])|{i for i,_ in rows}
    blocked|={logical_id(r['id']) for r in m['rows']}|{logical_id(i) for i in m['saved_candidates']}
    excluded=shared.runner.read(ROOT/'data/audit/s94_window9_closed_readout.json')['excluded_unknown']
    require(len(excluded)==1 and excluded[0]['reason']=='source_470_unresolved_never_resend','Unknown470 changed')
    blocked.add(logical_id(excluded[0]['job_id']));blocked.add(excluded[0]['job_id'])
    return {'baseline_usd':dollars(BASE),'cap_usd':dollars(CAP),'historical_holds_usd':'23.000000',
            'original_5_hold_preserved':True,'unknown470':excluded,'blocked':sorted(blocked),'sources':sources,
            'real_registry_sha256':sources[shared.v2.REGISTRY]}


def guard_anchor(anchor):
    require(anchor['baseline_usd']==dollars(BASE) and anchor['cap_usd']==dollars(CAP),'Baseline reset')
    for p,h in anchor['sources'].items():require(shared.runner.digest(ROOT/p)==h,'Anchored source/history changed: '+p)


def configuration(value):
    require(type(value) is dict and set(value)=={'version','mode','candidate','intent_cap_usd','unit_cap_usd',
            'intent_max_calls','unit_max_calls','unit_seconds','intent_seconds'},'Exact non-secret configuration required')
    require(value['version']==VERSION and value['mode']=='mock_http','Live configuration is not authority')
    c=shared.adapter.configuration(value['candidate'],fixture=True)
    require(c['endpoint'] is None and c['credentials_env'] is None and c['model'].startswith('fixture-'),'Only fictional candidate profile admitted')
    require(0<ticks(value['unit_cap_usd'])<=ticks(value['intent_cap_usd'])<=CAP-BASE,'Explicit unit/intent caps required')
    require(type(value['intent_max_calls']) is int and 1<=value['intent_max_calls']<=278
            and type(value['unit_max_calls']) is int and 1<=value['unit_max_calls']<=value['intent_max_calls'],'Request ceilings')
    require(type(value['unit_seconds']) is int and 240<value['unit_seconds']<=3600
            and type(value['intent_seconds']) is int and value['unit_seconds']<=value['intent_seconds']<=86400,'Explicit time limits')
    return deepcopy(value)


def validate_contract(m,binding,at,*,simulation):
    """Pure production-facing contract checks. Success grants NO dispatch authority.

    In production the binding must also be in the code-owned trusted registry;
    fictional test bindings cannot authenticate published prices or accounts.
    """
    require(type(simulation) is bool and m['fixture_only'] is simulation and binding['fixture_only'] is simulation,'Contract runtime mismatch')
    require(binding['manifest_sha256']==sha(m) and binding['anchor_sha256']==m['anchor_sha256']
            and binding['baseline_usd']==dollars(BASE) and binding['cap_usd']==dollars(CAP),'Exact intent/anchor/allowance binding')
    require(binding['authority_scope']=='existing_owner_project_authority','Project authority scope required')
    c=m['config']['adapter'];shared.adapter.configuration(c,fixture=simulation)
    require(simulation or c['endpoint'] is not None,'Actual candidate endpoint missing')
    require(m['version']==VERSION and m['judge_model']==shared.refs.MODEL and m['judge_endpoint']==shared.v2.five_live.GOOGLE
            and m['judge_contract']==shared.refs.VERSION and m['coverage_proposal_effective'] is False
            and m['max_recoveries']==6 and m['saved_answers_imported']==0,'Frozen judge/report scope')
    bundle=shared.runner.panel()
    require(shared.schedule(bundle,m['config'])==(m['cells'],m['rows']),'Exact case/model/settings scope')
    require(m['measurement_sha256']==sha({'candidate':c,'judge':shared.refs.VERSION,'panel':bundle['source_sha256']}),'Measurement binding changed')
    cfg=m['operator_config']
    require(cfg['candidate']==c and 0<ticks(cfg['unit_cap_usd'])<=ticks(cfg['intent_cap_usd'])<=CAP-BASE,'Unit/intent envelope missing')
    require(type(cfg['intent_max_calls']) is int and 1<=cfg['intent_max_calls']<=278
            and type(cfg['unit_max_calls']) is int and 1<=cfg['unit_max_calls']<=cfg['intent_max_calls'],'Bounded requests required')
    require(type(cfg['unit_seconds']) is int and max(240,c['timeout_seconds'])<cfg['unit_seconds']<=3600
            and type(cfg['intent_seconds']) is int and cfg['unit_seconds']<=cfg['intent_seconds']<=86400,'Bounded duration required')
    require(timestamp(m['deadline'])==timestamp(m['created_at'])+timedelta(seconds=cfg['intent_seconds']),'Intent expiry reset')
    price=m['prices'];account=m['account']
    require(binding['price_profile_sha256']==sha(price) and binding['account_sha256']==sha(account)
            and price['fixture_only'] is simulation and account['fixture_only'] is simulation,'Exact pricing/account binding')
    require(account['provider_ready'] is True and type(account['account_ref']) is str and bool(account['account_ref']),'Account not ready/bound')
    require(price['fees_uncertainty_addressed'] is True and binding['fees_uncertainty_addressed'] is True,'Fees/uncertainty envelope absent')
    for kind in ('candidate','judge_first'):
        require(type(price[kind]) is list and len(price[kind])==2 and all(type(x) is str and ticks(x)>0 for x in price[kind]),'Published-rate components missing')
    require(Decimal(price['reserve_multiplier']).is_finite() and Decimal(price['reserve_multiplier'])>=Decimal('1.30')
            and ticks(price['reserve_fee_usd'])>=ticks('0.10') and ticks(price['usage_fee_usd'])>=ticks('0.01'),'Practical fee/reserve margin missing')
    require(type(binding['published_price_evidence_sha256']) is str and len(binding['published_price_evidence_sha256'])==64,'Price evidence binding missing')
    if not simulation:
        require(price['source'].startswith('https://') and not price['source'].endswith('.invalid'),'Published price source missing')
    require(timestamp(m['created_at'])<=at<min(timestamp(m['deadline']),timestamp(price['expires_at']),timestamp(binding['valid_until']))
            and timestamp(price['observed_at'])<=at,'Contract/price/account evidence expired')
    require(binding['ledger_path']==str(PRODUCTION_LEDGER),'Project ledger binding changed')
    return {'contract_valid':True,'dispatch_authorized':False,'fixture_only':simulation}


def fixture_binding(m):
    return {'fixture_only':True,'manifest_sha256':sha(m),'anchor_sha256':m['anchor_sha256'],
            'baseline_usd':dollars(BASE),'cap_usd':dollars(CAP),'authority_scope':'existing_owner_project_authority',
            'price_profile_sha256':sha(m['prices']),'account_sha256':sha(m['account']),
            'published_price_evidence_sha256':sha({'fictional_test_prices':m['prices']}),
            'fees_uncertainty_addressed':True,'valid_until':m['deadline'],'ledger_path':str(PRODUCTION_LEDGER)}


def validate_storage_binding(path,binding,*,simulation):
    require(binding['fixture_only'] is simulation and binding['ledger_path']==str(PRODUCTION_LEDGER),'Exact storage domain required')
    return mock_location(path) if simulation else (safe(path) if safe(path)==PRODUCTION_LEDGER else require(False,'Wrong production ledger path'))


def fixture_prices(at):
    return {'fixture_only':True,'observed_at':at.isoformat(),'expires_at':(at+timedelta(hours=24)).isoformat(),
            'candidate':['0.20','0.80'],'judge_first':['0.75','3.75'],'reserve_multiplier':'1.30',
            'reserve_fee_usd':'0.10','usage_fee_usd':'0.01','fees_uncertainty_addressed':True,
            'source':'fictional-offline-profile-not-current-published-prices'}


def manifest(config,anchor,at=None):
    config=configuration(config);at=at or now();bundle=shared.runner.panel()
    shared_config={'adapter':config['candidate']}
    cells,rows=shared.schedule(bundle,shared_config)
    measurement={'candidate':config['candidate'],'judge':shared.refs.VERSION,'panel':bundle['source_sha256']}
    return {'version':VERSION,'fixture_only':True,'config':shared_config,'operator_config':config,
            'cells':cells,'rows':rows,'anchor_sha256':sha(anchor),'measurement_sha256':sha(measurement),
            'created_at':at.isoformat(),'deadline':(at+timedelta(seconds=config['intent_seconds'])).isoformat(),
            'prices':fixture_prices(at),'account':{'fixture_only':True,'provider_ready':True,'account_ref':'fictional-account'},
            'judge_model':shared.refs.MODEL,'judge_endpoint':shared.v2.five_live.GOOGLE,'judge_contract':shared.refs.VERSION,
            'coverage_proposal_effective':False,'max_recoveries':6,'saved_answers_imported':0}


class Runtime:
    """One admission interface. No configured production intent is trusted yet."""
    def __init__(self,mode,*,clock=None,intent_digest=None):
        require(mode=='mock_http' or clock is None,'Production clock cannot be supplied by config')
        self.mode=mode;self.clock=clock or now;self.intent_digest=intent_digest

    def storage_path(self,path):
        self.admit()
        if self.mode=='mock_http':return mock_location(path)
        record=PRODUCTION_INTENTS[self.intent_digest]
        return validate_storage_binding(path,record,simulation=False)

    def admit(self,m=None):
        # This is first in every mutable public path, before even opening a DB.
        if self.mode!='mock_http':
            record=PRODUCTION_INTENTS.get(self.intent_digest)
            require(record is not None,'Live gate closed: no trusted exact run intent')
            # Reviewed records are code-owned, not JSON booleans or CLI flags.
            frozen=record['manifest']
            require(sha(frozen)==self.intent_digest and (m is None or m==frozen),'Exact authorized intent required')
            validate_contract(frozen,record,self.clock(),simulation=False)
            return
        require(type(self) is Runtime,'Runtime substitution forbidden')
        if m is not None:
            require(m['fixture_only'] is True and m['version']==VERSION,'Runtime/intent mode mismatch')
            configuration(m['operator_config'])
            require(m['judge_model']==shared.refs.MODEL and m['judge_endpoint']==shared.v2.five_live.GOOGLE
                    and m['judge_contract']==shared.refs.VERSION and m['max_recoveries']==6
                    and m['coverage_proposal_effective'] is False,'Frozen protocol changed')
            require(m['account']=={'fixture_only':True,'provider_ready':True,'account_ref':'fictional-account'},'Account binding missing')
            p=m['prices'];require(p==fixture_prices(timestamp(m['created_at'])),'Price/fees profile changed')
            t=self.clock();require(timestamp(m['created_at'])<=t<min(timestamp(m['deadline']),timestamp(p['expires_at'])),'Intent/evidence expired')
            validate_contract(m,fixture_binding(m),t,simulation=True)


def quote(m,row,ctx):
    p=m['prices'];inp=4*len(encoded(ctx['payload']).encode())+8192
    out=131072 if row['kind']=='judge_first' else 65536
    ri,ro=map(Decimal,p[row['kind']]);amount=ticks((inp*ri+out*ro)/1000000*Decimal(p['reserve_multiplier'])+Decimal(p['reserve_fee_usd']))
    return {'maximum_usd':dollars(amount),'payload_sha256':sha(ctx['payload']),
            'input_scenario':inp,'output_scenario':out,'price_sha256':sha(p),'fixture_only':m['fixture_only'],
            'invoice_verified':False,'interpretation':'practical_estimate_not_hard_billing_bound'}


def request_limits(m,row):
    return {'timeout_seconds':240,'max_response_bytes':2097152} if row['kind']=='judge_first' else {
        k:m['config']['adapter'][k] for k in ('timeout_seconds','max_response_bytes')}


def usage(m,row,raw,q):
    p=m['prices'];u=raw.get('usage',{})
    keys=('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens') if row['kind']=='judge_first' else ('prompt_tokens','completion_tokens','total_tokens')
    require(all(type(u.get(k)) is int and u[k]>=0 for k in keys),'Unknown usage')
    inp=u[keys[0]];out=u[keys[1]]+(u[keys[2]] if row['kind']=='judge_first' else 0)
    require(inp+out==u[keys[-1]] and raw.get('fees_uncertain') is not True,'Unknown usage components/fees')
    ri,ro=map(Decimal,p[row['kind']]);estimate=ticks((inp*ri+out*ro)/1000000)
    exposure=ticks(Decimal(dollars(estimate))*Decimal(p['reserve_multiplier'])+Decimal(p['usage_fee_usd']))
    return {'token_estimate_usd':dollars(estimate),'estimated_reserved_usd':dollars(exposure),
            'unexpected':inp>q['input_scenario'] or out>q['output_scenario'] or exposure>ticks(q['maximum_usd']),
            'invoice_verified':False,'fixture_only':m['fixture_only']}


def evaluate(m,row,ctx,response):
    # Shared frozen codec remains authoritative; replace only its fixture billing
    # profile with the exact intent-bound practical usage profile.
    value,_,failure,_=shared.decode(m,row,ctx,response)
    q=quote(m,row,ctx);raw=None;bill=None
    try:
        raw=shared.adapter.strict_json(response['raw'],request_limits(m,row)['max_response_bytes'])
        require(raw.get('model')==row['model'],'Response model has no attributable requested-model price')
        bill=usage(m,row,raw,q)
        if response['http_status']!=200:bill['unexpected']=True
    except (ValueError,KeyError,TypeError,AttributeError):pass
    recoverable=(value is None and row['kind']=='judge_first' and response['http_status']==200
                 and isinstance(raw,dict) and raw.get('model')==shared.refs.MODEL and raw.get('status')=='completed'
                 and failure=='format' and bill is not None and not bill['unexpected'])
    return value,bill,failure,recoverable
