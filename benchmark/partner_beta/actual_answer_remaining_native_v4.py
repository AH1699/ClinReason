"""One bounded continuation of seven verified-unsent reviews; immutable originals."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import base64,http.client,json,math,sqlite3,sys,time
from . import unified_natural_native_v1 as prior
from . import actual_answer_review_native_v4 as preceding
from . import actual_answer_remaining_bridge_v4 as bridge
from .unified_epoch_store_v1 import FIELDS
from .practical_charge_carry_v1 import CarryEpochStore as EpochStore, POLICY_SHA, retained_exposure, delivery_state

old=prior.old;require=old.require;sha=old.sha;read=old.read;write_new=old.write_new
ROOT=prior.ROOT;BOOK=prior.BOOK;WORK=ROOT/'work/actual-answer-remaining-v4';RUN=WORK/'run'
UNIT='actual-answer-remaining-v4';HOLD=1500000;WINDOW=7200
BEFORE_HASH='9d8d14a100ac47eaba17b6780db5fcdeb7a5dfbee9170c5cb283a3f0906f23ce'
Transport=prior.Transport


def bundles():
    prices=read(WORK/'PRICE_EVIDENCE.json')
    original=read(preceding.RUN/'MANIFEST.json')['bundles'][0]
    return [bridge.prepare(original,read(WORK/'BEFORE.json'),prices,prices['observed_at'])]


def recovery_origins(bundle):
    return [{'attempt_id':r['id'],'attempt_semantic_alias':r['semantic'],'canonical_semantic':r['canonical_semantic'],
             'origin_request_id':r['origin_request_id'],'origin_position':r['origin_position'],
             'origin_unit':preceding.UNIT,'origin_identity':r['origin_identity']} for r in bundle['requests']]


def unsent_proof():
    require(old.binding.digest(BOOK)==BEFORE_HASH,'Changed predecessor book')
    closed=preceding.replay(preceding.RUN,BOOK)
    require(closed==read(preceding.WORK/'CLOSEOUT.json'),'Independent predecessor equality')
    snapshot=prior.book_snapshot(BOOK);a=json.loads(snapshot['tables']['epoch'][0]['authority'])
    require(all(u['state']=='closed' for u in snapshot['tables']['units']),'Active prior unit')
    require(sum(u['held'] for u in snapshot['tables']['units'])==20500000,'Exact retained exposure')
    original=read(preceding.RUN/'MANIFEST.json')['bundles'][0]
    selected=[]
    for r in original['requests'][2:]:
        row=next(x for x in snapshot['tables']['requests'] if x['id']==r['id'])
        require(row['unit']==preceding.UNIT and row['position'] in range(2,8) and row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None,'Only original never-dispatched rows')
        require(all(row[k]==r[k] for k in FIELDS),'Origin identity changed')
        require(not (preceding.RUN/f"capture-{row['position']:02d}.json").exists(),'Origin capture exists')
        require(all(r[k] not in a['blocked'][k] for k in FIELDS),'Inherited consumed/uncertain exclusion')
        selected.append({k:r[k] for k in FIELDS})
    excluded=original['requests'][1]
    require(next(x for x in snapshot['tables']['requests'] if x['id']==original['requests'][0]['id'])['state']=='accepted','Accepted first Google review protected')
    require(next(x for x in snapshot['tables']['requests'] if x['id']==excluded['id'])['state']=='unknown','Consumed charge-unknown origin preserved')
    for r in bundles()[0]['requests']:
        for f in FIELDS:require(r[f] not in a['blocked'][f] and all(x[f]!=r[f] for x in snapshot['tables']['requests']),'Attempt alias already registered/excluded')
    baseline=read(preceding.WORK/'UNSENT_PROOF.json')['history_input_sha256']
    sources={name:sha(payload) for name,payload in preceding.history_inputs()};require(sources==baseline,'Bound history changed')
    targets={a['answer_sha256']:{'answer_sha256':a['answer_sha256'],'text':a['text']} for r in original['requests'][2:] for a in original['host_only_maps'][r['id']].values()}
    hits=[]
    for r in original['requests'][:2]:
        require(not preceding.history_matches(r['body'],list(targets.values())),'Consumed response target overlaps recovery')
    return {'prior_closeout_sha256':sha(closed),'prior_book_sha256':snapshot['book_sha256'],'selected':selected,
        'history_sources':len(sources)+2,'history_matches':hits,'history_complete':False,'never_dispatched_verified':True,
        'old_rejection_excluded':True,'canonical_identity_link_required':True,'excluded_positions':[0,1],'remaining_original_positions':list(range(2,8))}


def source_pins():
    pins=preceding.source_pins()
    paths=list(preceding.RUN.iterdir())+[preceding.WORK/'CLOSEOUT.json',preceding.WORK/'READY.json',
        WORK/'BEFORE.json',WORK/'DESIGN.json',WORK/'UNSENT_PROOF.json',WORK/'PRICE_EVIDENCE.json',WORK/'PLAN.md',
        ROOT/'benchmark/partner_beta/received_overload_carry_v1.py',ROOT/'benchmark/partner_beta/actual_answer_remaining_bridge_v4.py',
        ROOT/'benchmark/partner_beta/actual_answer_remaining_native_v4.py',ROOT/'benchmark/partner_beta/actual_answer_remaining_analysis_v4.py',ROOT/'scripts/run_actual_answer_remaining_v4.py']
    for p in paths:pins[str(p.relative_to(ROOT))]=old.binding.digest(p)
    return pins


def contract(m):return sha({k:m[k] for k in ('bundles','prior','proof','source_pins','test_only')})


def prepare(now):
    require(not RUN.exists() and old.binding.digest(BOOK)==BEFORE_HASH,'Only first append from exact closed book')
    before=read(WORK/'BEFORE.json');require(prior.book_snapshot(BOOK)==before,'Prior book changed')
    proof=unsent_proof();require(proof==read(WORK/'UNSENT_PROOF.json'),'Unsent proof changed')
    prices=read(WORK/'PRICE_EVIDENCE.json');require(prices['observed_at']<=now and now+WINDOW<=prices['expires_at'],'Full time window must fit evidence')
    # Payloads and tokens remain fixed across preparation/admission timestamps.
    prepared=bundles()
    require(len({r['review_token'] for b in prepared for r in b['requests']})==6,'Cross-bundle token collision')
    requests=[{k:r[k] for k in FIELDS}|{'quote_micro':r['quote_micro']} for b in prepared for r in b['requests']]
    require(len(requests)==6 and sum(r['quote_micro'] for r in requests)<=HOLD,'Fixed seven calls fit full hold')
    m={'version':UNIT,'bundles':prepared,'prior':before,'proof':proof,'source_pins':source_pins(),'test_only':False,'requests':requests,
       'spec':{'unit':UNIT,'maximum_calls':6,'hold_micro':HOLD,'started_at':now,'deadline':now+WINDOW,'evidence_expires_at':prices['expires_at'],
               'window_seconds':WINDOW,'charge_carry_policy_sha256':POLICY_SHA,'recovery_origins':recovery_origins(prepared[0]),'plan_sha256':sha(read(WORK/'DESIGN.json')),'requests_sha256':sha(requests)}}
    m['spec']['runtime_contract_sha256']=contract(m);m['manifest_sha256']=sha(m);return m


def check(m):
    v=dict(m);h=v.pop('manifest_sha256');require(sha(v)==h and m['version']==UNIT,'Manifest changed')
    require(m['spec']['unit']==UNIT and m['spec']['hold_micro']==HOLD and m['spec']['maximum_calls']==6 and m['spec']['requests_sha256']==sha(m['requests']),'Scope changed')
    require(m['spec']['runtime_contract_sha256']==contract(m),'Runtime contract changed')
    for b in m['bundles']:bridge.verify(b)
    req=[{k:r[k] for k in FIELDS}|{'quote_micro':r['quote_micro']} for b in m['bundles'] for r in b['requests']]
    require(req==m['requests'] and len(req)==6 and len({r['semantic'] for r in req})==6,'Request/order changed')
    require(m['spec']['window_seconds']==WINDOW and m['spec']['deadline']==m['spec']['started_at']+WINDOW and m['spec']['deadline']<=m['spec']['evidence_expires_at'],'Time bounds changed')
    require(m['proof']['never_dispatched_verified'] and not m['proof']['history_matches'] and m['proof']['old_rejection_excluded'],'Unsent/exclusion proof required')
    require([r['canonical_semantic'] for r in m['bundles'][0]['requests']]==[r['semantic'] for r in m['proof']['selected']],'Canonical identities changed')
    require(m['spec']['charge_carry_policy_sha256']==POLICY_SHA,'Exact owner carry policy')
    require(m['spec']['recovery_origins']==recovery_origins(m['bundles'][0]),'Recovery edges changed')


from .received_overload_carry_v1 import ReceivedOverloadCarry, definite_overload

class Store(ReceivedOverloadCarry,EpochStore):
    def __init__(self,path,m,clock=time.time):
        check(m);self.m=deepcopy(m);super().__init__(path,json.loads(m['prior']['tables']['epoch'][0]['authority']),clock=clock)
    def create(self):raise ValueError('Existing book only')
    def verify(self):
        check(self.m)
        require(self.a['fresh_cap_micro']==100000000 and self.a['prior_retained_micro']==67420000 and self.a['older_separate_liabilities_usd']=='81.253258','Protected budgets changed')
        if self.m['test_only']:require(not self.path.resolve().is_relative_to(ROOT),'Disposable external test book only')
        else:
            require(sys.version_info[:3]==(3,11,13) and self.path.resolve()==BOOK.resolve(),'Exact native runtime/book')
            require(self.m['prior']['book_sha256']==BEFORE_HASH and self.m['prior']==read(WORK/'BEFORE.json') and self.m['proof']==read(WORK/'UNSENT_PROOF.json'),'Exact prior proof')
            require(self.m['spec']['plan_sha256']==sha(read(WORK/'DESIGN.json')),'Frozen design changed')
        require(self.path.exists(),'Missing book')
        for p,h in self.a['protected_files'].items():
            require(old.binding.digest(p)==h,'Inherited file changed')
            if p.endswith('.sqlite'):require(not any(Path(p+s).exists() for s in ('-wal','-journal')),'Old writer journal')
        old.binding.verify_files(ROOT,self.m['source_pins'])
    def state(self,db):
        v=super().state(db)
        for r in v['epoch']:r['authority']=sha(json.loads(r['authority']))
        return v
    def assert_prior(self,db):
        before=self.m['prior']['tables']
        for table in ('units','requests'):
            got=[dict(r) for r in db.execute('SELECT * FROM '+table+' WHERE '+('id' if table=='units' else 'unit')+' != ? ORDER BY 1',(UNIT,))]
            require(got==before[table],'Inherited rows/holds changed')
        got=[dict(r) for r in db.execute('SELECT * FROM events WHERE seq<=? ORDER BY seq',(len(before['events']),))]
        require(got==before['events'],'Inherited audit prefix changed')
    def assert_recovery_edges(self,db):
        """Atomic canonical-origin check, additional to legacy unique aliases."""
        edges=self.m['spec']['recovery_origins'];origins={e['canonical_semantic'] for e in edges}
        require(len(edges)==6 and len(origins)==6,'Distinct seven canonical reviews')
        for e in edges:
            row=db.execute('SELECT * FROM requests WHERE id=?',(e['origin_request_id'],)).fetchone()
            require(row and row['unit']==preceding.UNIT and row['position']==e['origin_position'] and row['position'] in range(2,8),'Wrong/consumed origin')
            require(row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None,'Origin was dispatched or uncertain')
            require(all(row[k]==e['origin_identity'][k] for k in FIELDS) and row['semantic']==e['canonical_semantic'],'Canonical origin changed')
            for k in FIELDS:require(row[k] not in self.a['blocked'][k],'Inherited exclusion')
        for u in db.execute('SELECT * FROM units'):
            spec=json.loads(u['spec'])
            if u['id']==UNIT:
                require(spec==self.m['spec'],'Admitted continuation contract changed')
            else:
                used={e['canonical_semantic'] for e in spec.get('recovery_origins',[])}
                require(not origins&used,'Canonical review has an earlier continuation; no resend')

    @contextmanager
    def transaction(self):
        with super().transaction() as db:
            self.assert_prior(db);self.assert_recovery_edges(db);yield db;self.assert_prior(db);self.assert_recovery_edges(db)
    def admit(self,spec,requests,**kwargs):
        require(spec==self.m['spec'] and requests==self.m['requests'] and old.binding.digest(self.path)==self.m['prior']['book_sha256'],'Exact first admission only')
        return super().admit(spec,requests,**kwargs)
    def stop(self,reason):
        require(UNIT in self.active_units,'Only owner')
        with self.transaction() as db:
            if db.execute('SELECT state FROM units WHERE id=?',(UNIT,)).fetchone()[0]=='running':self._close(db,UNIT,reason);self.event(db,'closed_by_guard')
    def not_sent(self,r):
        with self.transaction() as db:
            require(UNIT in self.active_units and db.execute('SELECT state FROM requests WHERE id=?',(r['id'],)).fetchone()[0]=='intent','Current intent only')
            db.execute("UPDATE requests SET state='not_dispatched' WHERE id=?",(r['id'],));self._close(db,UNIT,'time_limit_before_transport');self.event(db,'verified_no_transport')


def execute(store,transport,directory,hook=lambda v:None,monotonic=time.monotonic):
    require(type(store) is Store and store.owned,'Exact owned store')
    m=store.m
    if not m['test_only']:require(type(transport) is Transport and transport.factory is http.client.HTTPSConnection,'Exact native transport')
    directory=Path(directory);directory.mkdir();write_new(directory/'MANIFEST.json',m)
    wall=store.clock();mono=monotonic();start=mono;previous=(wall,mono)
    store.admit(m['spec'],m['requests']);write_new(directory/'ADMITTED.json',{'manifest_sha256':m['manifest_sha256'],'hold_micro':HOLD,'at':store.clock()})
    hook({'phase':'admitted','new_hold_micro':HOLD,'maximum_calls':6})
    ordered=[(b,r) for b in m['bundles'] for r in b['requests']]
    for pos,(b,r) in enumerate(ordered):
        wall=store.clock();mono=monotonic()
        if not all(math.isfinite(x) for x in (wall,mono)) or wall<previous[0] or mono<previous[1] or abs((wall-previous[0])-(mono-previous[1]))>5:store.stop('clock_inconsistent');break
        previous=(wall,mono)
        if wall>=m['spec']['deadline'] or mono-start>=WINDOW:store.stop('time_limit');break
        claim=store.claim(UNIT)
        if claim is None:break
        require(all(claim[k]==r[k] for k in FIELDS),'Claimed request mismatch')
        started={'wall':store.clock(),'monotonic':monotonic()}
        if started['wall']>=m['spec']['deadline'] or started['monotonic']-start>=WINDOW:store.not_sent(r);break
        if isinstance(transport,Transport):transport.authorize(r,{k:claim[k] for k in FIELDS})
        status=599;raw=b'';complete=False
        try:status,raw,complete=transport(r)
        except BaseException as e:
            if isinstance(e,http.client.IncompleteRead):raw=e.partial[:bridge.old.LIMIT+1]
        c=bridge.capture(b,r['id'],status,raw,complete);saved={'capture':c,'timing':{'start':started,'end':{'wall':store.clock(),'monotonic':monotonic()}}}
        saved['carried_definite_overload']=r['provider']=='minimax' and definite_overload(c)
        h=write_new(directory/f'capture-{pos:02d}.json',saved);e=c['evaluation'];account=e['accounting'];known=account is not None and not e['accounting_is_provisional']
        if saved['carried_definite_overload']:store.settle_received_overload(r['id'],c,h)
        else:store.settle(r['id'],e['outcome'],account['estimate_micro'] if known else None,h,usage_consistent=known)
        hook({'phase':'settled','position':pos,'provider':r['provider'],'outcome':e['outcome'],'accounting_known':known})
        if not e['can_continue'] and not saved['carried_definite_overload']:store.stop('provider_or_output_guard');break
    else:store.stop('planned_scope_complete')
    s=store.snapshot();require(next(u for u in s['state']['units'] if u['id']==UNIT)['state']=='closed','Incomplete run')
    write_new(directory/'CLOSED.json',s);return s


def replay(directory,book):
    directory=Path(directory);m=read(directory/'MANIFEST.json');check(m);store=Store(book,m);store.verify()
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Incomplete book journal');h=old.binding.digest(book)
    with sqlite3.connect(Path(book).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN');store.audit(db);store.assert_prior(db);store.assert_recovery_edges(db);state=store.state(db);exposure=retained_exposure(db);db.rollback()
    require(old.binding.digest(book)==h and read(directory/'CLOSED.json')['state']==state,'Closed state mismatch')
    u=next(u for u in state['units'] if u['id']==UNIT);require(u['state']=='closed' and json.loads(u['spec'])==m['spec'],'Closed admitted contract required')
    admitted=read(directory/'ADMITTED.json');require(admitted['manifest_sha256']==m['manifest_sha256'] and admitted['hold_micro']==HOLD and m['spec']['started_at']<=admitted['at']<m['spec']['deadline'],'Admission marker changed')
    rows=sorted((r for r in state['requests'] if r['unit']==UNIT),key=lambda r:r['position']);require(len(rows)==6,'Fixed denominator')
    captures=[];expected={'MANIFEST.json','ADMITTED.json','CLOSED.json'};known=0;tokens=Decimal('0')
    for row,(b,r) in zip(rows,[(b,r) for b in m['bundles'] for r in b['requests']]):
        require(all(row[k]==r[k] for k in FIELDS) and row['quote']==r['quote_micro'],'Request differs')
        p=directory/f"capture-{row['position']:02d}.json"
        if row['state']=='not_dispatched':require(not p.exists() and row['result_hash'] is None and row['cost'] is None,'Unsent has receipt/cost');continue
        require(row['state'] in ('accepted','rejected','unknown') and old.binding.digest(p)==row['result_hash'],'Incomplete/different receipt')
        expected.add(p.name);saved=read(p);c=saved['capture'];require(saved['carried_definite_overload']==(r['provider']=='minimax' and definite_overload(c)),'Overload carry marker changed');require(c==bridge.capture(b,r['id'],c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Receipt replay mismatch')
        e=c['evaluation'];a=e['accounting'];is_known=a is not None and not e['accounting_is_provisional']
        require(row['state']==(e['outcome'] if is_known else 'unknown') and row['cost']==(a['estimate_micro'] if is_known else None),'Outcome/cost changed')
        if is_known:known+=a['estimate_micro'];tokens+=Decimal(a['token_estimate_usd'])
        captures.append(c)
    require({p.name for p in directory.iterdir()}==expected and known==u['known'],'Unexpected files/accounting')
    groups=[bridge.replay(b,[c for c in captures if c['bundle_sha256']==b['bundle_sha256']]) for b in m['bundles']]
    held=sum(u['held'] for u in state['units'])
    return {'version':UNIT+'-closeout','test_only':m['test_only'],'planned_requests':6,'request_outcomes':dict(Counter(r['state'] for r in rows)),
       'canonical_recovery_origins':m['spec']['recovery_origins'],'groups':groups,'retained_exposure':exposure,'planned_example_observations':12,'planned_critique_observations':42,'original_planned_requests':8,'original_planned_example_observations':16,'original_planned_critique_observations':56,'stop_reason':u['reason'],
       'known_conservative_estimate_micro':known,'token_price_estimate_usd':str(tokens),'unit_retained_micro':u['held'],'fresh_retained_micro':held,
       'fresh_available_micro':100000000-held,'actual_charges_unknown':True,'prior_rows_and_audit_prefix_equal':True,
       'historical_scores_changed':False,'drafts_adopted':False,'rubric_changed':False,'book_sha256':h,'manifest_sha256':m['manifest_sha256']}
