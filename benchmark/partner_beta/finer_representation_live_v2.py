"""Single fresh owner-approved v2 diagnostic; v1 is immutable and never resumed.

Reuses only the frozen journal primitives; new paths, baseline, authority and
decoder are bound separately. No monkeypatch or reconfiguration of v1.
"""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from . import finer_representation_v2 as repair
from . import finer_pilot_live_v1 as journal
from .adapter import strict_json
from .budget import ticks,dollars,safe

p=repair.v1;ROOT=p.ROOT
PROPOSAL='data/proposals/finer_anchor_representation_v2_manifest.json'
PROPOSAL_SHA='7fb8e855dd7dd3600c0f4008168a089e15f5232e5867cdcfccad50b43ae71fbb'
OFFLINE_RECEIPT='data/audit/finer_representation_v2_offline_verified.json'
OFFLINE_SHA='5ebd7f29cfc10ae00b767033ccd6750305b23bdc0137e2ea8d007e0fd9148807'
EVIDENCE='data/audit/finer_representation_v2_execution_evidence.json'
MANIFEST='data/audit/finer_representation_v2_execution_manifest.json'
AUTHORITY='data/audit/finer_representation_v2_execution_admission.json'
DIRECTORY=ROOT/'work/finer-representation-v2'
REGISTRY=DIRECTORY/'exposure.sqlite'
BASE=ticks('28.724209');CAP=ticks('50');UNIT=ticks('6')
CODE=('benchmark/partner_beta/finer_representation_live_v2.py','scripts/finer_representation_live_v2.py')


def execution_manifest():
    p.require(p.digest(ROOT/OFFLINE_RECEIPT)==OFFLINE_SHA and p.digest(ROOT/PROPOSAL)==PROPOSAL_SHA,'Offline proposal/receipt changed')
    for rel,h in p.read(ROOT/OFFLINE_RECEIPT)['artifact_sha256'].items():p.require(p.digest(ROOT/rel)==h,'Offline artifact changed')
    proposal=p.read(ROOT/PROPOSAL);p.require(proposal==repair.build(),'Corrected proposal drift')
    old=journal.replay()['budget']
    p.require(old['unit']['closed'] and old['dispatches']==1 and len(old['requests'])==1
        and old['requests'][0]['state']=='rejected' and old['aggregate_estimated_reserved_usd']==dollars(BASE),'Closed failed-call carry-forward changed')
    p.require(not (ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite').exists(),'Unreconciled concurrent project overlay')
    e=p.read(ROOT/EVIDENCE)
    p.require(e['model']=='gemini-3.8-flash' and e['input_usd_per_million']=='0.75'
        and e['output_including_thinking_usd_per_million']=='3.75' and e['tier']=='Standard','Price/profile mismatch')
    plan=deepcopy(p.read(ROOT/repair.V1_MANIFEST)['plan']);plan['version']=repair.VERSION
    plan['proposed_budget'].update(baseline_estimated_reserved_usd=dollars(BASE),baseline_available_usd=dollars(CAP-BASE))
    requests=deepcopy(proposal['requests'])
    for j in requests:
        p.require(j['proposed_cost']==p.cost_envelope(j['payload'],plan['proposed_budget']),'Exact request price/bytes mismatch')
    total=sum(ticks(j['proposed_cost']['proposed_request_reserve_usd']) for j in requests)
    p.require(total==ticks('5.516524') and total<=UNIT and BASE+UNIT<=CAP,'Budget envelope mismatch')
    p.require(not {r['id'] for r in old['requests']}&{j['request_id'] for j in requests},'Completed identity reused')
    return {'version':repair.VERSION,'purpose':'one_new_diagnostic_not_v1_continuation',
        'proposal_sha256':PROPOSAL_SHA,'offline_receipt_sha256':OFFLINE_SHA,
        'public_evidence_sha256':p.digest(ROOT/EVIDENCE),'implementation_sha256':{rel:p.digest(ROOT/rel) for rel in CODE},
        'packets':deepcopy(proposal['packets']),'requests':requests,'plan':plan,
        'linked_v1_terminal_sha256':p.digest(journal.DIRECTORY/'terminal.json'),
        'linked_v1_registry_sha256':p.digest(journal.REGISTRY),'prior_diagnostic_sends':1,'max_new_calls':16,'max_two_version_sends':17,
        'base_exposure_usd':dollars(BASE),'unit_cap_usd':dollars(UNIT),'aggregate_cap_usd':dollars(CAP),
        'request_scenario_sum_usd':dollars(total),'historical_holds_usd':'23.000000',
        'live_authority_from_manifest_alone':False,'v1_raw_result_promoted':False,'production_scoring_adopted':False}


def verify_authority():
    a=p.read(ROOT/AUTHORITY);m=p.read(ROOT/MANIFEST);e=p.read(ROOT/EVIDENCE)
    p.require(a['status']=='admitted_after_offline_checks' and a['specific_owner_decision']=='Sentinel_da8db885266c81918680ec52ca1bfbe8'
        and a['native_provider_authority']=='01a1b203-989b-7821-a990-d52b9f431a29'
        and a['scope']=='one_fresh_corrected_sixteen_call_diagnostic','Exact new owner authority missing')
    p.require(a['manifest_sha256']==p.digest(ROOT/MANIFEST) and m==execution_manifest(),'Execution binding drift')
    p.require(a['baseline_usd']==dollars(BASE) and a['unit_cap_usd']==dollars(UNIT)
        and a['aggregate_cap_usd']==dollars(CAP) and a['max_new_calls']==16 and a['max_two_version_sends']==17,'Budget/count drift')
    for rel,h in a['readiness_sha256'].items():p.require(p.digest(ROOT/rel)==h,'Readiness artifact drift: '+rel)
    p.require(journal.date(a['admitted_at'])<=journal.now()<min(journal.date(a['expires_at']),journal.date(e['valid_until'])),'Authority/price evidence expired')
    return a,m


def decode(m,j,status,body):
    value=None;bill=None;reason='format_or_provider';raw=None
    try:
        raw=strict_json(body,2097152);p.require(raw.get('model')=='gemini-3.8-flash','Exact identity')
        u=raw['usage'];keys=('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens')
        p.require(all(type(u.get(k)) is int and u[k]>=0 for k in keys),'Unknown usage')
        inp=u[keys[0]];out=u[keys[1]]+u[keys[2]]
        p.require(inp+out==u[keys[3]] and raw.get('fees_uncertain') is not True,'Unexplained usage/fees')
        token=(Decimal(inp)*Decimal('.75')+Decimal(out)*Decimal('3.75'))/1000000
        exposure=ticks(token*Decimal('1.30')+Decimal('.01'));q=j['proposed_cost']
        bill={'reported':{k:u[k] for k in keys},'token_estimate_usd':p.money(token),'estimated_reserved_usd':dollars(exposure),
            'invoice_verified':False,'unexpected':inp>q['input_scenario_tokens'] or out>q['output_scenario_tokens']
                or exposure>ticks(q['proposed_request_reserve_usd']) or status!=200}
    except (ValueError,KeyError,TypeError,AttributeError):pass
    try:
        p.require(status==200 and raw['model']=='gemini-3.8-flash' and raw['status']=='completed','Identity/completion')
        text=''.join(c['text'] for s in raw['steps'] if s.get('type')=='model_output' for c in s.get('content',[]) if c.get('type')=='text')
        packet=next(x for x in m['packets'] if x['packet_id']==j['packet_id'])
        value=repair.decode_text(text.encode(),packet['packet'],packet['supplements']);reason=None
    except (ValueError,KeyError,TypeError,AttributeError,StopIteration):pass
    if bill is None or bill['unexpected']:reason='unknown_or_unexpected_usage'
    return value,bill,reason


class Unit(journal.Unit):
    # Only immutable SQL/event/transition primitives are inherited. Admission,
    # storage, payloads and cumulative budget are separately bound below.
    def __init__(self,path,m,*,fixture=False):
        self.path=safe(path);self.m=m;self.fixture=fixture
        p.require(self.path.exists(),'No implicit initialization')
        p.require((fixture and self.path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not self.path.is_relative_to(ROOT))
            or (not fixture and self.path==REGISTRY),'Exact v2 registry required')

    @classmethod
    def create(cls,path,m,admission,*,fixture=False):
        path=safe(path)
        p.require((fixture and path.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not path.is_relative_to(ROOT))
            or (not fixture and path==REGISTRY),'Exact v2 registry required')
        if not fixture:
            a,actual=verify_authority();p.require(m==actual and admission==a,'Admission mismatch')
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        started=journal.now();deadline=min(started+timedelta(seconds=3600),journal.date(admission['expires_at']))
        with sqlite3.connect(path) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE requests(pos INTEGER PRIMARY KEY,id TEXT UNIQUE,data TEXT); CREATE TABLE events(seq INTEGER PRIMARY KEY,data TEXT,prev TEXT,hash TEXT);')
            meta={'manifest_sha256':p.sha(m),'admission':admission,'fixture':fixture,'closed':False,'stop_reason':None,
                'started_at':started.isoformat(),'deadline':deadline.isoformat(),'baseline_usd':dollars(BASE),'unit_cap_usd':dollars(UNIT),
                'prior_diagnostic_sends':1,'max_two_version_sends':17}
            db.execute('INSERT INTO meta VALUES (?,?)',('unit',p.encoded(meta)))
        unit=cls(path,m,fixture=fixture)
        with unit.transaction() as db:unit.event(db,'admitted',meta)
        return unit

    def reserve(self,pos):
        if not self.fixture:verify_authority()
        with self.transaction() as db:
            meta=self.meta(db);rows=self.records(db)
            p.require(meta['baseline_usd']==dollars(BASE) and not meta['closed']
                and journal.now()+timedelta(seconds=240)<journal.date(meta['deadline']),'Baseline/closed/deadline risk')
            p.require(type(pos) is int and pos==len(rows) and 0<=pos<16 and all(r['state']=='accepted' for r in rows),'Order/consumed/uncertain slot')
            j=self.m['requests'][pos];q=j['proposed_cost'];amount=ticks(q['proposed_request_reserve_usd'])
            p.require(p.sha(j['payload'])==j['payload_sha256'] and q==p.cost_envelope(j['payload'],self.m['plan']['proposed_budget']),'Payload/quote drift')
            total=sum(r['exposure'] for r in rows)+amount;p.require(total<=UNIT and BASE+total<=CAP,'Unit/aggregate exposure risk')
            r={'position':pos,'id':j['request_id'],'payload_sha256':j['payload_sha256'],'state':'reserved','exposure':amount,
                'billing':None,'value':None,'capture':None,'failure':None}
            db.execute('INSERT INTO requests VALUES (?,?,?)',(pos,r['id'],p.encoded(r)));self.event(db,'reserved',r)
        return r

    def snapshot(self):
        result=super().snapshot() # Verifies the unchanged immutable event grammar.
        p.require(result['unit']['baseline_usd']==dollars(BASE),'Failed v1 cost omitted')
        exposure=sum(r['exposure'] for r in result['requests'])
        monitored=BASE+(exposure if result['unit']['closed'] else max(UNIT,exposure))
        result.update(aggregate_estimated_reserved_usd=dollars(monitored),remaining_usd=dollars(max(0,CAP-monitored)),
            prior_diagnostic_sends=1,two_version_dispatches=1+result['dispatches'])
        return result


def exchange(unit,pos,*,factory=None,supplier=None):
    if not unit.fixture:
        verify_authority();p.require(factory is None and supplier is None,'Production injection forbidden')
    else:p.require(callable(factory) and callable(supplier),'Isolated fake transport required')
    unit.reserve(pos);j=unit.m['requests'][pos]
    try:
        if unit.fixture:key=supplier()
        else:
            from benchmark.local_settings import read_setting
            key=read_setting(ROOT/'.env.local','GEMINI_API_KEY',secret=True)
        p.require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
    except BaseException:
        unit.transition(pos,'not_sent',failure='known_pre_send_credential_failure');return False
    conn=None;raw=b'';status=None
    try:
        if not unit.fixture:verify_authority()
        unit.transition(pos,'dispatched')
        conn=(factory or http.client.HTTPSConnection)('generativelanguage.googleapis.com',port=443,timeout=240)
        conn.request('POST','/v1beta/interactions',body=p.encoded(j['payload']).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key})
        response=conn.getresponse();status=response.status;raw=response.read(2097153)
        p.require(len(raw)<=2097152 and getattr(response,'length',None) in (None,0),'Incomplete/oversized capture')
        capture={'http_status':status,'complete':True,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest()}
        value,bill,reason=decode(unit.m,j,status,raw)
        unit.transition(pos,'accepted' if reason is None else 'rejected',capture=capture,value=value,bill=bill,failure=reason)
        return reason is None
    except BaseException as exc:
        if isinstance(exc,http.client.IncompleteRead):raw=exc.partial
        row=unit.snapshot()['requests'][pos]
        if row['state'] in ('reserved','dispatched'):
            unit.transition(pos,'unknown' if row['state']=='dispatched' else 'not_sent',
                capture={'http_status':status,'complete':False,'raw_base64':base64.b64encode(raw[:2097152]).decode(),'raw_sha256':hashlib.sha256(raw[:2097152]).hexdigest()},failure='interrupted_or_uncertain_no_resend')
        return False
    finally:
        key=None
        if conn is not None:
            try:conn.close()
            except OSError:pass


def run():
    a,m=verify_authority();p.require(not DIRECTORY.exists(),'Single fresh batch already claimed; no resume/replacement')
    DIRECTORY.mkdir(mode=0o700);journal.write_new(DIRECTORY/'admission.json',a)
    unit=Unit.create(REGISTRY,m,a);reason='all_sixteen_completed'
    try:
        for pos in range(16):
            if not exchange(unit,pos):reason='first_failure_no_retry';break
    except BaseException:reason='guard_or_executor_interruption_no_resume'
    unit.close(reason);s=unit.snapshot();journal.write_new(DIRECTORY/'terminal.json',s)
    return journal.compact(s)


def readout(m,s):
    """New v2 judgments only; project representation for unchanged pure reports."""
    accepted={}
    for r in s['requests']:
        if r['state']!='accepted':continue
        j=m['requests'][r['position']];packet=next(x for x in m['packets'] if x['packet_id']==j['packet_id'])
        value=repair.validate(r['value'],packet['packet'],packet['supplements'])
        value['protocol']='finer-anchor-pilot-v1'
        for a in value['assessments']:
            if a['boundary_concern']=='none':a['boundary_concern']=''
        accepted[r['position']]=value
    bank={m['requests'][i]['packet_id']:v for i,v in accepted.items() if i<12}
    return {'budget':s,'ordinal_inventory':p.inventory(m['packets'],bank),'repeat_readout':p.repeat_readout(m,accepted),
        'judgment_contract':repair.VERSION,'report_projection':'in-memory exact no-concern representation only; stored v2 values untouched',
        'v1_historical_result_imported':False,'replay_api_calls':0}


def replay():
    m=p.read(ROOT/MANIFEST);s=Unit(REGISTRY,m).snapshot()
    p.require(s['unit']['closed'] and p.read(DIRECTORY/'terminal.json')==s,'Not a verified closed journal')
    for r in s['requests']:
        cap=r['capture']
        if cap is not None:
            body=base64.b64decode(cap['raw_base64']);p.require(hashlib.sha256(body).hexdigest()==cap['raw_sha256'],'Raw capture changed')
            if cap['complete']:
                value,bill,reason=decode(m,m['requests'][r['position']],cap['http_status'],body)
                p.require(value==r['value'] and bill==r['billing'] and reason==r['failure'],'Saved decode/accounting drift')
    return readout(m,s)
