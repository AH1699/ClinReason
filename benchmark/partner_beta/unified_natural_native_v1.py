"""One append-only fresh collection in the existing authority book; no resume."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import base64
import http.client
import json
import math
import os
import sqlite3
import sys
import time
from urllib.parse import urlsplit

from . import unified_native_panel_v1 as old
from . import unified_natural_plan_v1 as design
from . import unified_natural_collection_v1 as collection
from . import unified_history_screen_v2 as screen
from .unified_epoch_store_v1 import EpochStore,FIELDS

bridge=old.bridge;sha=old.sha;require=old.require;read=old.read;write_new=old.write_new
ROOT=old.ROOT;BOOK=old.BOOK;WORK=ROOT/'work/unified-natural-native-v1';RUN=WORK/'run'
UNIT='unified-natural-native-v1';HOLD=5000000;WINDOW=14400
PLAN=ROOT/'work/unified-natural-inventory-v1/FINITE_COLLECTION_PLAN.json'
BEFORE_HASH='1b90989c23fc88250add46b9ed98e5ae8747658dc80ca38fe4c02cab06628201'


def book_snapshot(book):
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Unclosed book journal')
    before=old.binding.digest(book)
    with sqlite3.connect(Path(book).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        result={t:[dict(r) for r in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in ('epoch','units','requests','events')}
        db.rollback()
    require(old.binding.digest(book)==before,'Book changed during read-only snapshot')
    return {'book_sha256':before,'tables':result}


def source_pins():
    pins=old.source_pins()
    for path in [PLAN,WORK/'PRICE_EVIDENCE.json',WORK/'google-price-observation.json',WORK/'minimax-price-observation.json',WORK/'HISTORY_SCREEN.json',WORK/'BEFORE.json',
                 ROOT/'scripts/run_unified_natural_v1.py',ROOT/'benchmark/partner_beta/unified_natural_native_v1.py',
                 ROOT/'benchmark/partner_beta/unified_natural_collection_v1.py',ROOT/'benchmark/partner_beta/unified_natural_plan_v1.py',
                 ROOT/'benchmark/partner_beta/unified_history_screen_v2.py']:
        pins[str(path.relative_to(ROOT))]=old.binding.digest(path)
    return pins


def prior_payloads():
    index=read(ROOT/old.binding.RECHECK)
    for name,digest in index['source_payload_sha256'].items():
        p=ROOT/name;require(old.binding.digest(p)==digest,'Historical payload drift')
        yield name,read(p)
    book=ROOT/old.binding.CANONICAL
    require(old.binding.digest(book)==old.binding.PINS[old.binding.CANONICAL],'Prior canonical drift')
    with sqlite3.connect(book.as_uri()+'?mode=ro',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
                if r[0]=='requests' or r[0].startswith('cr_') and r[0].endswith('_requests')]
        for t in sorted(tables):
            require(t.replace('_','').isalnum(),'Unrecognized source table')
            for ident,raw in db.execute('SELECT id,request FROM "'+t+'" WHERE request IS NOT NULL'):
                yield old.binding.CANONICAL+':'+t+':'+ident,json.loads(raw)
        db.rollback()
    for b in read(old.RUN/'MANIFEST.json')['bundles']:
        for r in b['requests']:yield 'prior-native:'+r['id'],r['body']


def model_history_screen():
    def models(value):
        if isinstance(value,dict):
            for k,v in value.items():
                if k in ('model','candidate_model','judge_model') and v in design.MODELS:yield v
                yield from models(v)
        elif isinstance(value,list):
            for v in value:yield from models(v)
        elif isinstance(value,str) and value.lstrip().startswith(('{','[')):
            try:v=json.loads(value)
            except ValueError:return
            yield from models(v)
    hits=[];count=0
    for source,payload in prior_payloads():
        count+=1
        for m in set(models(payload)):hits.append({'source':source,'model':m})
    registry=read(ROOT/old.binding.REGISTRY)
    ids=[r['record_id'] for r in registry['records'] if any(m in json.dumps(r.get('identity',{})) for m in design.MODELS)]
    return {'format':'natural-model-history-screen-v1','models':list(design.MODELS),
            'registered_payloads_and_current_saved_requests':count,'payload_hits':hits,'registered_identity_hits':ids,
            'history_complete':False,'semantic_novelty_proven':False,'clear_within_bound_sources':not hits and not ids}


def target_screen(accepted):
    targets=[{'answer_sha256':a['answer_sha256'],'text':a['text']} for a in accepted.values()]
    require(len(targets)==16 and len({a['answer_sha256'] for a in targets})==16,'Duplicate new target text')
    hits=[];count=0
    for source,payload in prior_payloads():
        count+=1
        for ident,w in screen.matches(payload,targets).items():hits.append({'source':source,'answer_sha256':ident,**w})
    return {'targets':16,'sources_checked':count,'matches':hits,'history_complete':False,'clear':not hits}


def templates(plan,prices,now):
    rows=[]
    for slot in plan['candidate_slots']:
        q=collection.candidate_quote(slot['candidate_model'],prices)
        rows.append({'kind':'candidate','slot_id':slot['id'],'provider':'google',
                     'quote_micro':int(__import__('decimal').Decimal(q['conservative_reservation_scenario_usd'])*1000000)})
    for slot in plan['review_slots']:
        q=bridge.quote(old.panel.settings()[slot['judge']],prices,now)
        rows.append({'kind':'judge','slot_id':slot['candidate_slot']+'/'+slot['judge'],'provider':slot['judge'],
                     'quote_micro':int(__import__('decimal').Decimal(q['conservative_reservation_scenario_usd'])*1000000)})
    for pos,row in enumerate(rows):
        row['position']=pos
        for field in FIELDS:row[field]=sha({'pending_template_not_dispatched':UNIT,'field':field,'slot':row['slot_id']})
    require(len(rows)==40 and sum(r['quote_micro'] for r in rows)<=HOLD,'Full finite scope must fit hold')
    return rows


def contract(m):
    return sha({k:m[k] for k in ('plan','prices','prior','templates','source_pins','test_only')})


def prepare(now):
    require(old.binding.digest(BOOK)==BEFORE_HASH and not RUN.exists(),'Only first append from exact closed book')
    require(old.replay(old.RUN,BOOK)==read(old.WORK/'CLOSEOUT.json'),'Prior closed result must independently replay')
    plan=read(PLAN);current=design.build()
    require(all(plan[k]==v for k,v in current.items()),'Finite design changed')
    require(read(WORK/'HISTORY_SCREEN.json')['clear_within_bound_sources'],'Candidate model history exclusion')
    prior=read(WORK/'BEFORE.json');require(book_snapshot(BOOK)==prior,'Prior book changed')
    prices=read(WORK/'PRICE_EVIDENCE.json')
    require(prices['observed_at']<=now and now+WINDOW<=prices['expires_at'] and
            prices['expires_at']-prices['observed_at']<=86400,'Full window must fit current price evidence')
    rows=templates(plan,prices,now);planned=[{**{k:r[k] for k in FIELDS},'quote_micro':r['quote_micro']} for r in rows]
    m={'version':UNIT,'plan':plan,'prices':prices,'prior':prior,'templates':rows,'requests':planned,
       'spec':{'unit':UNIT,'hold_micro':HOLD,'maximum_calls':40,'started_at':now,'deadline':now+WINDOW,
               'evidence_expires_at':prices['expires_at'],'window_seconds':WINDOW,'plan_sha256':sha(plan),'requests_sha256':sha(planned)},
       'source_pins':source_pins(),'test_only':False,'no_resume_retry_refill_successor':True}
    m['spec']['runtime_contract_sha256']=contract(m)
    m['manifest_sha256']=sha(m);return m


def check(m):
    copy=dict(m);h=copy.pop('manifest_sha256');require(sha(copy)==h and m['version']==UNIT,'Manifest changed')
    require(m['spec']['unit']==UNIT and m['spec']['hold_micro']==HOLD and m['spec']['maximum_calls']==40 and
            m['spec']['requests_sha256']==sha(m['requests']) and m['spec']['plan_sha256']==sha(m['plan']),'Scope changed')
    require(m['templates']==templates(m['plan'],m['prices'],m['spec']['started_at']),'Template quote/order changed')
    require(m['requests']==[{**{k:r[k] for k in FIELDS},'quote_micro':r['quote_micro']} for r in m['templates']],'Template identities changed')
    require(m['no_resume_retry_refill_successor'] is True,'Scope restriction changed')
    require(m['spec']['runtime_contract_sha256']==contract(m),'Source/runtime contract not bound to admission')
    require(m['spec']['window_seconds']==WINDOW and m['spec']['deadline']==m['spec']['started_at']+WINDOW and
            m['spec']['deadline']<=m['prices']['expires_at']==m['spec']['evidence_expires_at'],'Exact time/evidence window')


class Store(EpochStore):
    def __init__(self,path,manifest,clock=time.time):
        check(manifest);self.m=deepcopy(manifest)
        a=json.loads(manifest['prior']['tables']['epoch'][0]['authority'])
        super().__init__(path,a,clock=clock)

    def create(self):raise ValueError('Existing book only; creating or resetting authority is forbidden')

    def verify(self):
        check(self.m)
        require(self.a['fresh_cap_micro']==100000000 and self.a['prior_retained_micro']==67420000 and
                self.a['older_separate_liabilities_usd']=='81.253258','Authority totals changed')
        if self.m['test_only']:
            require(not self.path.resolve().is_relative_to(ROOT),'Disposable test book outside project')
        else:
            require(sys.version_info[:3]==(3,11,13) and self.path.resolve()==BOOK.resolve(),'Exact native book/runtime required')
            require(self.m['prior']['book_sha256']==BEFORE_HASH and len(self.m['prior']['tables']['requests'])==24,'Exact predecessor required')
            require(self.m['plan']==read(PLAN) and self.m['prices']==read(WORK/'PRICE_EVIDENCE.json') and
                    self.m['prior']==read(WORK/'BEFORE.json'),'Exact frozen native inputs')
        require(self.path.exists(),'Missing existing book')
        for path,h in self.a['protected_files'].items():
            require(old.binding.digest(path)==h,'Inherited source changed')
            if path.endswith('.sqlite'):require(not any(Path(path+s).exists() for s in ('-wal','-journal')),'Prior writer journal present')
        old.binding.verify_files(ROOT,self.m['source_pins'])

    def state(self,db):
        result=super().state(db)
        for row in result['epoch']:row['authority']=sha(json.loads(row['authority']))
        return result

    def assert_prior(self,db):
        before=self.m['prior']['tables']
        require(json.loads(db.execute('SELECT authority FROM epoch').fetchone()[0])==self.a,'Authority must remain unchanged')
        for table in ('units','requests'):
            ids=[r['id'] for r in before[table]]
            got=[dict(r) for r in db.execute('SELECT * FROM '+table+' WHERE '+('id' if table=='units' else 'unit')+' != ? ORDER BY 1',(UNIT,))]
            require(got==before[table],'Prior unit, request or retained hold changed')
        got=[dict(r) for r in db.execute('SELECT * FROM events WHERE seq<=? ORDER BY seq',(len(before['events']),))]
        require(got==before['events'],'Prior event prefix changed')

    @contextmanager
    def transaction(self):
        with super().transaction() as db:
            self.assert_prior(db);yield db;self.assert_prior(db)

    def admit(self,spec,requests,**kwargs):
        require(spec==self.m['spec'] and requests==self.m['requests'],'Only exact finite append')
        require(old.binding.digest(self.path)==self.m['prior']['book_sha256'],'Existing book changed before admission')
        return super().admit(spec,requests,**kwargs)

    def claim_bound(self,position,request):
        require(UNIT in self.active_units,'No adoption or resume of a previous owner')
        with self.transaction() as db:
            u=db.execute('SELECT * FROM units WHERE id=?',(UNIT,)).fetchone()
            require(u and u['state']=='running' and not db.execute("SELECT 1 FROM requests WHERE unit=? AND state='intent'",(UNIT,)).fetchone(),'Closed or uncertain run')
            require(self.clock()<self.m['spec']['deadline'],'Deadline before claim')
            r=db.execute("SELECT * FROM requests WHERE unit=? AND state='pending' ORDER BY position LIMIT 1",(UNIT,)).fetchone()
            require(r and r['position']==position,'Original order only')
            template=self.m['templates'][position]
            require(all(r[k]==template[k] for k in FIELDS) and request['slot_id']==template['slot_id'] and
                    request['kind']==template['kind'] and request['provider']==template['provider'] and request['quote_micro']==r['quote'],
                    'Bound request differs from reserved template')
            require(bridge.digest(bridge.encoded(request['body']))==request['payload_sha256'],'Body hash mismatch')
            require(u['known']+r['quote']<=u['held'],'Remaining reserved scenario exhausted')
            for field in FIELDS:
                require(request[field] not in self.a['blocked'][field] and not db.execute(
                    'SELECT 1 FROM requests WHERE '+field+'=?',(request[field],)).fetchone(),'Consumed or uncertain request identity')
            db.execute("UPDATE requests SET id=?,logical=?,semantic=?,payload_sha256=?,state='intent' WHERE id=?",
                       (request['id'],request['logical'],request['semantic'],request['payload_sha256'],r['id']))
            self.event(db,'bound_identity_and_intent_before_dispatch')
        return {k:request[k] for k in FIELDS}

    def stop(self,reason):
        require(UNIT in self.active_units,'Only admitting owner may stop')
        with self.transaction() as db:
            u=db.execute('SELECT state FROM units WHERE id=?',(UNIT,)).fetchone()
            if u[0]=='running':self._close(db,UNIT,reason);self.event(db,'closed_by_guard')

    def not_sent(self,request):
        with self.transaction() as db:
            require(UNIT in self.active_units,'Only admitting owner')
            r=db.execute('SELECT state,unit FROM requests WHERE id=?',(request['id'],)).fetchone()
            require(r and r['state']=='intent' and r['unit']==UNIT,'Only current intent')
            db.execute("UPDATE requests SET state='not_dispatched' WHERE id=?",(request['id'],))
            self._close(db,UNIT,'time_limit_before_transport');self.event(db,'verified_no_transport')


class Transport:
    def __init__(self,connection_factory,key_reader):
        self.factory=connection_factory;self.keys=key_reader;self.used=set();self.allowed=None

    def authorize(self,request,claimed):
        require(self.allowed is None and claimed=={k:request[k] for k in FIELDS},'Exact claimed identity required')
        self.allowed=sha(request)

    def __call__(self,request):
        require(self.allowed==sha(request) and request['id'] not in self.used,'Unclaimed or duplicate dispatch')
        self.allowed=None;self.used.add(request['id']);provider=request['provider']
        url=urlsplit(bridge.ENDPOINTS[provider]);raw=base64.b64decode(request['request_bytes_base64'],validate=True)
        require(request['endpoint']==bridge.ENDPOINTS[provider] and raw==bridge.encoded(request['body']) and bridge.digest(raw)==request['payload_sha256'],'Exact body/endpoint required')
        key=self.keys(provider);require(type(key) is str and key and key.isascii() and not any(c.isspace() for c in key),'Credential unavailable')
        headers={'Content-Type':'application/json','x-goog-api-key' if provider=='google' else 'Authorization':key if provider=='google' else 'Bearer '+key}
        if provider=='google':headers['Api-Revision']='2026-05-20'
        conn=None
        try:
            with old.absolute_timeout(old.TIMEOUTS[provider]):
                conn=self.factory(url.hostname,timeout=old.TIMEOUTS[provider]);conn.request('POST',url.path,body=raw,headers=headers)
                response=conn.getresponse();data=response.read(bridge.LIMIT+1);length=response.getheader('Content-Length')
                complete=len(data)<=bridge.LIMIT and (length is None or length.isdecimal() and int(length)==len(data))
                return response.status,data,complete
        finally:
            key=None
            if conn is not None:conn.close()


def evaluate(request,bundle,status,raw,complete):
    return collection.candidate_capture(request,status,raw,complete) if request['kind']=='candidate' else bridge.capture(bundle,request['id'],status,raw,complete)


def execute(store,transport,directory,hook=lambda v:None,monotonic=time.monotonic):
    require(type(store) is Store and store.owned,'Exact store and exclusive lease')
    m=store.m
    if not m['test_only']:require(type(transport) is Transport and transport.factory is http.client.HTTPSConnection,'Native transport only')
    directory=Path(directory);directory.mkdir();write_new(directory/'MANIFEST.json',m)
    mono_start=monotonic();wall_start=store.clock();prev=(wall_start,mono_start)
    store.admit(m['spec'],m['requests']);write_new(directory/'ADMITTED.json',{'manifest_sha256':m['manifest_sha256'],'hold_micro':HOLD,'at':store.clock()})
    hook({'phase':'admitted','maximum_calls':40,'new_hold_micro':HOLD})
    accepted={};bundles=[];judge_requests=[]
    for position,template in enumerate(m['templates']):
        wall=store.clock();mono=monotonic()
        if not all(math.isfinite(v) for v in (wall,mono)) or wall<prev[0] or mono<prev[1] or abs((wall-prev[0])-(mono-prev[1]))>5:
            store.stop('clock_inconsistent');break
        prev=(wall,mono)
        if wall>=m['spec']['deadline'] or mono-mono_start>=WINDOW:store.stop('time_limit');break
        try:
            if position<16:
                slot=m['plan']['candidate_slots'][position]
                request=collection.candidate_request(slot,accepted,m['prices']);bundle=None
            else:
                if position==16:
                    history={'test_only':True,'clear':True} if m['test_only'] else target_screen(accepted)
                    write_new(directory/'TARGET_SCREEN.json',history)
                    require(history['clear'],'New answers overlap prior input targets')
                    bundles,judge_requests=collection.reviews(m['plan'],accepted,m['prices'],m['spec']['started_at'])
                    write_new(directory/'BUNDLES.json',bundles)
                request=judge_requests[position-16];bundle=next(b for b in bundles if b['bundle_sha256']==request['bundle_sha256'])
        except (ValueError,KeyError,TypeError,ArithmeticError) as e:
            write_new(directory/'PREPARATION_STOP.json',{'position':position,'error_type':type(e).__name__,'message':str(e)})
            store.stop('dependency_or_payload_guard');break
        write_new(directory/f'request-{position:02d}.json',request)
        try:claimed=store.claim_bound(position,request)
        except ValueError as e:
            write_new(directory/'PREPARATION_STOP.json',{'position':position,'phase':'before_claim_commit','error_type':type(e).__name__,'message':str(e)})
            store.stop('identity_or_admission_guard');break
        started={'wall':store.clock(),'monotonic':monotonic()}
        if started['wall']>=m['spec']['deadline'] or started['monotonic']-mono_start>=WINDOW:
            store.not_sent(request);break
        status=599;raw=b'';complete=False
        if isinstance(transport,Transport):transport.authorize(request,claimed)
        try:status,raw,complete=transport(request)
        except BaseException as e:
            if isinstance(e,http.client.IncompleteRead):raw=e.partial[:bridge.LIMIT+1]
        timing={'start':started,'end':{'wall':store.clock(),'monotonic':monotonic()}}
        capture=evaluate(request,bundle,status,raw,complete)
        digest=write_new(directory/f'capture-{position:02d}.json',{'capture':capture,'timing':timing})
        ev=capture['evaluation'];account=ev['accounting'];known=account is not None and not ev['accounting_is_provisional']
        store.settle(request['id'],ev['outcome'],account['estimate_micro'] if known else None,digest,usage_consistent=known)
        if request['kind']=='candidate' and ev['outcome']=='accepted':accepted[request['slot_id']]=ev['answer']
        hook({'phase':'settled','position':position,'kind':request['kind'],'provider':request['provider'],'outcome':ev['outcome'],'accounting_known':known})
        if not ev['can_continue']:store.stop('provider_or_output_guard');break
    else:store.stop('planned_scope_complete')
    snapshot=store.snapshot();require(next(u for u in snapshot['state']['units'] if u['id']==UNIT)['state']=='closed','No closeout for active unit')
    write_new(directory/'CLOSED.json',snapshot)
    return snapshot


def replay(directory,book):
    directory=Path(directory);m=read(directory/'MANIFEST.json');check(m)
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Active/incomplete writer')
    store=Store(book,m);store.verify();before=old.binding.digest(book)
    with sqlite3.connect(Path(book).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        store.audit(db);store.assert_prior(db);state=store.state(db);db.rollback()
    require(old.binding.digest(book)==before and read(directory/'CLOSED.json')['state']==state,'Closed state mismatch')
    u=next(u for u in state['units'] if u['id']==UNIT);require(u['state']=='closed','Unit is not closed')
    require(json.loads(u['spec'])==m['spec'],'Closed unit differs from admitted manifest contract')
    admitted=read(directory/'ADMITTED.json')
    require(admitted['manifest_sha256']==m['manifest_sha256'] and admitted['hold_micro']==HOLD and
            m['spec']['started_at']<=admitted['at']<m['spec']['deadline'],'Admission marker differs')
    rows=sorted((r for r in state['requests'] if r['unit']==UNIT),key=lambda r:r['position'])
    require(len(rows)==40 and all(r['state'] in ('accepted','rejected','unknown','not_dispatched') for r in rows),'Incomplete journal')
    accepted={};bundles=[];judges=[];captures=[];known=0;token=__import__('decimal').Decimal('0');outcomes=[];expected={'MANIFEST.json','ADMITTED.json','CLOSED.json'}
    for r in rows:
        pos=r['position'];request_file=directory/f'request-{pos:02d}.json';capture_file=directory/f'capture-{pos:02d}.json'
        require(r['quote']==m['templates'][pos]['quote_micro'],'Reserved quote differs')
        if not request_file.exists():
            require(r['state']=='not_dispatched' and r['result_hash'] is None and all(r[k]==m['templates'][pos][k] for k in FIELDS),'Missing dispatch body')
            continue
        expected.add(request_file.name);request=read(request_file)
        if pos<16:compiled=collection.candidate_request(m['plan']['candidate_slots'][pos],accepted,m['prices'])
        else:
            if not bundles:
                bundles,judges=collection.reviews(m['plan'],accepted,m['prices'],m['spec']['started_at'])
                require(read(directory/'BUNDLES.json')==bundles,'Review source/payload binding changed')
                expected.update({'BUNDLES.json','TARGET_SCREEN.json'})
                require(read(directory/'TARGET_SCREEN.json')['clear'],'Historical target exclusion')
            compiled=judges[pos-16]
        require(request==compiled,'Saved body or dependency changed')
        if all(r[k]==m['templates'][pos][k] for k in FIELDS):
            stop=read(directory/'PREPARATION_STOP.json')
            require(r['state']=='not_dispatched' and not capture_file.exists() and r['result_hash'] is None and
                    stop.get('phase')=='before_claim_commit' and stop['position']==pos,'Unclaimed body must have explicit guard stop')
            continue
        require(all(r[k]==request[k] for k in FIELDS),'Saved request identity changed')
        if r['state']=='not_dispatched':require(not capture_file.exists() and r['result_hash'] is None,'Unsent has no response');continue
        require(old.binding.digest(capture_file)==r['result_hash'],'Receipt hash mismatch');expected.add(capture_file.name)
        saved=read(capture_file);c=saved['capture'];raw=base64.b64decode(c['raw_base64'],validate=True)
        b=next((b for b in bundles if b['bundle_sha256']==request.get('bundle_sha256')),None)
        require(evaluate(request,b,c['http_status'],raw,c['complete'])==c,'Saved-byte interpretation mismatch')
        ev=c['evaluation'];account=ev['accounting'];is_known=account is not None and not ev['accounting_is_provisional']
        require(r['cost']==(account['estimate_micro'] if is_known else None) and r['state']==(ev['outcome'] if is_known else 'unknown'),'Accounting/state mismatch')
        if is_known:known+=account['estimate_micro'];token+=__import__('decimal').Decimal(account['token_estimate_usd'])
        if request['kind']=='candidate' and ev['outcome']=='accepted':accepted[request['slot_id']]=ev['answer']
        outcomes.append({'position':pos,'kind':request['kind'],'provider':request['provider'],'outcome':ev['outcome']})
        if request['kind']=='judge':captures.append(c)
    if (directory/'PREPARATION_STOP.json').exists():expected.add('PREPARATION_STOP.json')
    if (directory/'TARGET_SCREEN.json').exists():expected.add('TARGET_SCREEN.json')
    if (directory/'BUNDLES.json').exists():expected.add('BUNDLES.json')
    require({p.name for p in directory.iterdir()}==expected,'Unexpected or missing run files')
    require(known==u['known'],'Known usage estimate mismatch')
    results=[bridge.replay(b,[c for c in captures if c['bundle_sha256']==b['bundle_sha256']]) for b in bundles]
    require(all(x['collector']['result']['raw_overall']['score'] is None for x in results),'Incomplete overall must stay missing')
    return {'version':UNIT+'-closeout','test_only':m['test_only'],'planned_requests':40,
            'request_outcomes':dict(Counter(r['state'] for r in rows)),'observation_outcomes':outcomes,'accepted_candidates':len(accepted),
            'review_captures':len(captures),'groups':results,'planned_criterion_observations':112,'unreviewable_criterion_observations':80,
            'stop_reason':u['reason'],'unit_retained_micro':u['held'],'fresh_retained_micro':sum(x['held'] for x in state['units']),
            'fresh_available_micro':100000000-sum(x['held'] for x in state['units']),
            'new_known_conservative_estimate_micro':known,'new_token_price_estimate_usd':str(token),
            'actual_charges_unknown':True,'prior_rows_and_audit_prefix_equal':True,'historical_scores_changed':False,
            'book_sha256':before,'manifest_sha256':m['manifest_sha256']}
