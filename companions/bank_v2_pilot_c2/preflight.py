"""Read-only public pricing and provider-credit observations; never inference.

Native admission observations are bound once and then checked by arithmetic.
OpenRouter keeps its automated 15-minute observation at every boundary.
"""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING
from html.parser import HTMLParser
from pathlib import Path
import http.client
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from .common import ROOT, WORK, PROVIDERS, read, save, digest, require, sha

PUBLIC = {
 'google-pricing.txt':'https://aistudio.google.com/docs/pricing',
 'minimax-pricing.txt':'https://platform.minimax.io/docs/pricing/overview',
 'catalog-public.json':'https://openrouter.ai/api/v1/models',
 'deepseek-public.json':'https://openrouter.ai/api/v1/models/deepseek/deepseek-v4-pro-0813/endpoints',
 'opus-public.json':'https://openrouter.ai/api/v1/models/anthropic/claude-opus-5.5/endpoints',
}


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style'): self.skip=max(0,self.skip-1)
    def handle_data(self,text):
        if not self.skip: self.parts.append(text)


def refresh_public(directory):
    directory.mkdir(parents=True, exist_ok=False)
    def fetch(item):
        name,url=item; observed=time.time()
        result=subprocess.run(['curl','--fail','--location','--max-time','45','--silent','--show-error',url],capture_output=True,timeout=50)
        row={'url':url,'observed_at':observed,'exit_code':result.returncode}
        if result.returncode==0:
            if name.endswith('.json'): json.loads(result.stdout)
            (directory/name).write_bytes(result.stdout)
            row.update(sha256=digest(directory/name),bytes=len(result.stdout))
        else: row['failure']='public_fetch_failed'
        return name,row
    with ThreadPoolExecutor(max_workers=5) as pool: rows=dict(pool.map(fetch,PUBLIC.items()))
    save(directory/'PUBLIC_FETCH.json',{'sources':rows,'paid_calls':0,'authenticated_requests':0,
        'all_public_fetches_succeeded':all(r['exit_code']==0 for r in rows.values())})
    return bind_prices(directory)


def bind_prices(directory):
    fetch=read(directory/'PUBLIC_FETCH.json')
    require(fetch['all_public_fetches_succeeded'],'Incomplete public price observation')
    for name,row in fetch['sources'].items():
        require(row['url']==PUBLIC[name] and row['sha256']==digest(directory/name),'Price source drift')
    observed=min(r['observed_at'] for r in fetch['sources'].values())
    text=(directory/'google-pricing.txt').read_text(); rates={}; excerpts={}
    # Known published transitions are explicit, not renewed by changing a date.
    changes={'gemini-4-argon':datetime(2026,12,1,tzinfo=timezone.utc).timestamp(),
             'gemini-3.6-flash':datetime(2027,1,1,tzinfo=timezone.utc).timestamp()}
    for title,model in [('Gemini 4 Argon','gemini-4-argon'),('Gemini 3.6 Flash','gemini-3.6-flash')]:
        standard=text.split('## '+title,1)[1].split('tab title="Standard"',1)[1].split('{% /tab %}',1)[0]
        vals=[];excerpts[model]=[]
        for label in ('* Input price','* Output price'):
            section=standard.split(label,1)[1].split('---',1)[0]
            prices=re.findall(r'\$([0-9.]+)',section)
            require(len(prices)==2,'Unreviewed Google price schedule')
            vals.append(prices[0 if observed<changes[model] else 1]);excerpts[model].append(section.strip())
        rates[model]=vals
    parser=VisibleText();parser.feed((directory/'minimax-pricing.txt').read_text())
    visible=' '.join(' '.join(parser.parts).split())
    row='MiniMax-M3 ≤ 512k input tokens Permanent 50% off $0.60 $0.30 $2.40 $1.20 $0.12 $0.06'
    require(row in visible,'MiniMax published rate changed; inspect before binding')
    expires=min([observed+86400]+[t for t in changes.values() if t>observed])
    native={'observed_at':observed,'expires_at':expires,
        'google':{'url':PUBLIC['google-pricing.txt'],'source_sha256':digest(directory/'google-pricing.txt'),'rates_per_million_usd':rates},
        'minimax':{'url':PUBLIC['minimax-pricing.txt'],'source_sha256':digest(directory/'minimax-pricing.txt'),'rates_per_million_usd':{'MiniMax-M3':['0.30','1.20']}},
        'excerpts':{**excerpts,'MiniMax-M3':row}}
    prices={'evidence_kind':'saved_public_price_evidence','observed_at':observed,'expires_at':expires,'native_observation':native,'rates':{},'candidate_rates':{}}
    for provider,model in [('google','gemini-4-argon'),('minimax','MiniMax-M3')]:
        p=native[provider];a,b=p['rates_per_million_usd'][model]
        prices['rates'][provider]={'model':model,'input_rate_per_million_usd':a,'output_rate_per_million_usd':b,'source_url':p['url'],'source_sha256':p['source_sha256']}
    old=read(ROOT/'work/batch1-recovery-v1/prices/PROFILES.json')
    selected={p['model']:deepcopy(p) for p in old if p['model'] in ('gemini-3.6-flash','deepseek/deepseek-v4-pro-0813','anthropic/claude-opus-5.5')}
    native_profile=selected['gemini-3.6-flash'];a,b=rates[native_profile['model']]
    native_profile['rates_per_million']={'prompt':a,'completion':b}
    native_profile['conservative_quote_micro']=int(((Decimal(65536)*Decimal(a)+Decimal(16384)*Decimal(b))*Decimal('1.30')+10000).to_integral_value(rounding=ROUND_CEILING))
    catalog=read(directory/'catalog-public.json')['data']
    for name,model in [('deepseek','deepseek/deepseek-v4-pro-0813'),('opus','anthropic/claude-opus-5.5')]:
        p=selected[model];endpoint=read(directory/(name+'-public.json'))['data']
        require(endpoint['id']==model,'Pinned public model')
        e=next(x for x in endpoint['endpoints'] if x['tag']==p['provider_slug'])
        m=next(x for x in catalog if x['id']==model)
        require(m['canonical_slug']==p['canonical_model'] and e['provider_name']==p['provider_name'],'Pinned canonical/provider route')
        require(e['supported_parameters']==p['supported_parameters'] and e['quantization']==p['quantization'],'Route capability drift')
        require(m['reasoning']['supported_efforts']==p['supported_efforts'] and 'high' in p['supported_efforts'],'Reasoning capability drift')
        p['rates_per_million']={k:str(max(Decimal(x[k]) for x in [e['pricing']]+e['pricing'].get('overrides',[]) if k in x)*1000000) for k in ('prompt','completion')}
        p.update(observed_at=observed,expires_at=expires,evidence_file=str((directory/(name+'-public.json')).relative_to(ROOT)),
            evidence_sha256=digest(directory/(name+'-public.json')),catalog_file=str((directory/'catalog-public.json').relative_to(ROOT)),catalog_sha256=digest(directory/'catalog-public.json'))
    save(directory/'PRICE_EVIDENCE.json',prices);save(directory/'PROFILES.json',selected)
    return prices,selected


def observe_router_credit():
    """Two documented GETs; retain sanitized balances, never key/label/account ID."""
    from companions.openrouter_candidate_v1.credentials import read_api_key
    key=read_api_key(); values=[]; receipts=[]
    try:
        for path in ('/api/v1/credits','/api/v1/key'):
            connection=http.client.HTTPSConnection('openrouter.ai',timeout=20)
            try:
                at=time.time(); connection.request('GET',path,headers={'Authorization':'Bearer '+key})
                response=connection.getresponse();raw=response.read(1048577)
                require(response.status==200 and len(raw)<=1048576,'Credit observation unavailable')
                d=json.loads(raw)['data'];receipts.append({'endpoint':'https://openrouter.ai'+path,'observed_at':at,'response_sha256':__import__('hashlib').sha256(raw).hexdigest()})
                if path.endswith('/credits'): values.append(Decimal(str(d['total_credits']))-Decimal(str(d['total_usage'])))
                elif d.get('limit_remaining') is not None: values.append(Decimal(str(d['limit_remaining'])))
            finally: connection.close()
        require(all(v.is_finite() for v in values),'Invalid balance')
        return {'provider':'openrouter','state':'observed','remaining_micro':int(min(values)*1000000),
                'observed_at':min(x['observed_at'] for x in receipts),'expires_at':min(x['observed_at'] for x in receipts)+900,
                'scope':'Account credits constrained by API-key limit; upstream provider solvency is not observable.', 'receipts':receipts,'paid_calls':0}
    finally: key=None


def guard(prices, router_balance, required_micro, now):
    require(prices['observed_at']<=now<prices['expires_at'],'price_evidence_expired')
    b=router_balance
    require(b['provider']=='openrouter' and b['state']=='observed'
        and b['observed_at']<=now<b['expires_at']<=b['observed_at']+900,'balance_unknown_or_expired:openrouter')
    require(type(b['remaining_micro']) is int and b['remaining_micro']>=required_micro,'low_balance:openrouter')
    return True


def admit_native_balances(observations,plan,now):
    require(set(observations)=={'google','minimax'},'One owner admission observation per native account')
    for provider,b in observations.items():
        require(b.get('provider')==provider and b.get('state')=='owner_observed'
            and b.get('observer')=='owner' and b.get('source'),'Bound owner observation required')
        require(type(b.get('observed_at')) in (int,float) and 0<=b['observed_at']<=now,'Owner observation time required')
        require(type(b.get('remaining_micro')) is int and b['remaining_micro']>=plan['maximum_hold_by_provider_micro'][provider]+plan.get('prior_known_cost_by_provider_micro',{}).get(provider,0)+plan.get('prior_unknown_reserve_by_provider_micro',{}).get(provider,0)+plan.get('prior_retained_capacity_by_provider_micro',{}).get(provider,0),
            'Admission balance must cover full batch commitment:'+provider)
    return {'plan_sha256':sha(plan),'admitted_at':now,'observations':deepcopy(observations),
        'owner_responsibility':'The observed allocation remains available to this batch; no competing spending against it.',
        'per_unit_console_receipts_required':False}


def remaining_capacity(plan,rows):
    required=dict(plan['maximum_hold_by_provider_micro'])
    for row in rows:
        if row['state'] in ('accepted','rejected'):
            require(type(row['cost']) is int and 0<=row['cost']<=row['quote'],'Valid conservative settled cost')
            required[row['provider']]-=row['quote']
    require(all(v>=0 for v in required.values()),'Outstanding reserve cannot be negative')
    return required


def native_arithmetic(admission,plan,rows):
    require(admission['plan_sha256']==sha(plan),'Admission balance belongs to this exact batch')
    required=remaining_capacity(plan,rows);result={}
    for provider in ('google','minimax'):
        observed=admission['observations'][provider]['remaining_micro']
        spent=plan.get('prior_known_cost_by_provider_micro',{}).get(provider,0)+sum(r['cost'] for r in rows if r['provider']==provider and r['state'] in ('accepted','rejected'))
        required[provider]+=plan.get('prior_unknown_reserve_by_provider_micro',{}).get(provider,0)+plan.get('prior_retained_capacity_by_provider_micro',{}).get(provider,0)
        margin=observed-spent-required[provider]
        result[provider]={'admission_observed_micro':observed,'conservative_settled_cost_micro':spent,
            'outstanding_reserve_micro':required[provider],'margin_micro':margin,'allowed':margin>=0}
    return result
