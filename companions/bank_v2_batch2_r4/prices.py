"""Bind saved fresh public GETs; full existing bounds, no account or paid call."""
from copy import deepcopy
from decimal import Decimal as D, ROUND_CEILING
from datetime import datetime, timezone
import re
from companions.bank_v2_batch2_m5.common import ROOT,PRICE_DIR,read,save,file_hash,require
from companions.bank_v2_pilot_c2.preflight import VisibleText

def quote(inp,out,ri,ro):return int(((D(inp)*D(ri)+D(out)*D(ro))*D('1.30')+10000).to_integral_value(rounding=ROUND_CEILING))

def google_schedule(text):
 gs={};excerpts={}
 for model in ('gemini-4-argon','gemini-3.6-flash','gemini-3.8-flash'):
  section=text.split('id="'+model+'"',1)[1].split('tab title="Standard"',1)[1].split('{% /tab %}',1)[0]
  numbers=[];excerpts[model]=[];shapes=[]
  for label in ('* Input price','* Output price'):
   part=section.split(label,1)[1].split('---',1)[0];values=re.findall(r'\$([0-9.]+)',part);shapes.append(len(values))
   if model=='gemini-4-argon':
    expected=['2.00','4.00'] if label=='* Input price' else ['10.00','20.00']
    require(values in (expected,[expected[1]]),'Unreviewed Argon standard schedule')
    numbers.append(values[-1])
   else:
    require(len(values)==2,'Unreviewed Google schedule');numbers.append(values[0])
   excerpts[model].append(part.strip())
  if model=='gemini-4-argon':require(shapes in ([1,1],[2,2]),'Both Argon rows must use the same reviewed shape')
  gs[model]=numbers
 require(gs=={'gemini-4-argon':['4.00','20.00'],'gemini-3.6-flash':['0.75','3.75'],'gemini-3.8-flash':['0.75','3.75']},'Published ceiling schedule changed')
 return gs,excerpts

def bind(directory=PRICE_DIR):
 fetch=read(directory/'PUBLIC_FETCH.json');require(fetch['all_succeeded'],'Every public price source required')
 for name,row in fetch['sources'].items():require(file_hash(directory/name)==row['sha256'],'Price file drift')
 observed=min(r['observed_at'] for r in fetch['sources'].values());expires=observed+86400
 profiles={p['model']:deepcopy(p) for p in read(ROOT/'work/batch1-recovery-v1/prices/PROFILES.json')}
 catalog={x['id']:x for x in read(directory/'catalog.json')['data']}
 for stem,model in [('opus','anthropic/claude-opus-5.5'),('deepseek','deepseek/deepseek-v4-pro-0813'),('glm','z-ai/glm-5.3-flash'),('ling','inclusionai/ling-3.1-flash')]:
  profile=profiles[model];data=read(directory/(stem+'.json'))['data'];require(data['id']==model,'Exact endpoint model')
  endpoint=next(e for e in data['endpoints'] if e['tag']==profile['provider_slug'])
  require(catalog[model]['canonical_slug']==profile['canonical_model'] and endpoint['provider_name']==profile['provider_name'] and endpoint['quantization']==profile['quantization'],'Canonical pinned route/capability drift')
  require(set(endpoint['supported_parameters'])==set(profile['supported_parameters']),'Route parameter drift')
  pr=endpoint['pricing'];discount=D(str(pr.get('discount',0)));require(0<=discount<1,'Valid advertised discount')
  rates={k:str(max([D(pr[k])/(1-discount)]+[D(v[k]) for v in pr.get('overrides',[]) if k in v])*1000000) for k in ('prompt','completion')}
  profile.update(rates_per_million=rates,observed_at=observed,expires_at=expires,evidence_file=str((directory/(stem+'.json')).relative_to(ROOT)),evidence_sha256=file_hash(directory/(stem+'.json')),catalog_file=str((directory/'catalog.json').relative_to(ROOT)),catalog_sha256=file_hash(directory/'catalog.json'))
  profile['conservative_quote_micro']=quote(profile['input_cap'],profile['completion_cap'],rates['prompt'],rates['completion'])
 gs,excerpts=google_schedule((directory/'google-pricing.txt').read_text())
 parser=VisibleText();parser.feed((directory/'minimax-pricing.txt').read_text());visible=' '.join(' '.join(parser.parts).split())
 require('MiniMax-M3 ≤ 512k input tokens Permanent 50% off $0.60 $0.30 $2.40 $1.20 $0.12 $0.06' in visible,'MiniMax schedule changed')
 native={'observed_at':observed,'expires_at':expires,'google':{'url':fetch['sources']['google-pricing.txt']['url'],'source_sha256':file_hash(directory/'google-pricing.txt'),'rates_per_million_usd':gs},'minimax':{'url':fetch['sources']['minimax-pricing.txt']['url'],'source_sha256':file_hash(directory/'minimax-pricing.txt'),'rates_per_million_usd':{'MiniMax-M3':['0.30','1.20']}}}
 for model in ('gemini-3.6-flash','gemini-3.8-flash','MiniMax-M3'):
  profile=profiles[model];provider='minimax' if model=='MiniMax-M3' else 'google';ri,ro=native[provider]['rates_per_million_usd'][model]
  profile['rates_per_million']={'prompt':ri,'completion':ro};profile['conservative_quote_micro']=quote(profile['input_cap'],profile['completion_cap_including_reasoning'],ri,ro)
 prices={'evidence_kind':'saved_public_price_evidence','observed_at':observed,'expires_at':expires,'native_observation':native,'rates':{},'selection':'Published post-1-December Argon ceiling; Flash schedule through 31 December; reverse OpenRouter promotions and use maximum schedule; no cache savings','public_excerpts':excerpts,'not_live_admission':True,'paid_calls':0}
 for provider,model in [('google','gemini-4-argon'),('minimax','MiniMax-M3')]:
  ri,ro=native[provider]['rates_per_million_usd'][model];prices['rates'][provider]={'model':model,'input_rate_per_million_usd':ri,'output_rate_per_million_usd':ro,'source_url':native[provider]['url'],'source_sha256':native[provider]['source_sha256']}
 return prices,profiles
