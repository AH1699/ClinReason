"""Eight independent rewrite reviews; preserves all closed units and holds."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import base64,http.client,json,math,sqlite3,sys,time
from . import unified_natural_native_v1 as prior
from . import actual_answer_native_v4 as preceding
from . import unified_draft_review_native_v1 as history
from . import actual_answer_review_carry_v4 as bridge
from .unified_epoch_store_v1 import FIELDS
from .practical_charge_carry_v1 import CarryEpochStore as EpochStore, POLICY_SHA, retained_exposure

old=prior.old;require=old.require;sha=old.sha;read=old.read;write_new=old.write_new
ROOT=prior.ROOT;BOOK=prior.BOOK;WORK=ROOT/'work/actual-answer-reviews-v4';RUN=WORK/'run'
UNIT='actual-answer-reviews-v4';HOLD=2000000;WINDOW=7200
BEFORE_HASH='cf8773eda9204945c68d2466a535b27ce4e900309e2bf12e5abdee6533d95483'
Transport=prior.Transport


def accepted_inputs():
    bank={}
    for p in sorted(preceding.RUN.glob('capture-*.json')):
        c=read(p)['capture'];e=c['evaluation']
        require(c['kind']=='candidate' and e['outcome']=='accepted' and e['can_continue'],'Exact saved candidate receipts')
        a=e['answer'];bank[a['slot_id']]=a
    require(len(bank)==8,'All eight saved answers, no recollection')
    return bank


def bundles():
    prices=read(WORK/'PRICE_EVIDENCE.json')
    return [bridge.prepare(preceding.design.build(),accepted_inputs(),old.panel.settings(),prices,prices['observed_at'])]


history_matches=history.history_matches


def history_inputs():
    yield from preceding.prior_payloads()
    for p in sorted(preceding.RUN.glob('request-*.json')):yield str(p.relative_to(ROOT)),read(p)['body']


def unsent_proof():
    require(old.binding.digest(BOOK)==BEFORE_HASH,'Changed predecessor book')
    closed=preceding.replay(preceding.RUN,BOOK)
    require(closed==read(preceding.WORK/'CLOSEOUT.json'),'Independent predecessor equality')
    snapshot=prior.book_snapshot(BOOK);a=json.loads(snapshot['tables']['epoch'][0]['authority'])
    require(all(u['state']=='closed' for u in snapshot['tables']['units']),'Active prior unit')
    require(sum(u['held'] for u in snapshot['tables']['units'])==18500000,'All old holds retained')
    rows=sorted((r for r in snapshot['tables']['requests'] if r['unit']==preceding.UNIT),key=lambda r:r['position'])
    require(len(rows)==16 and all(r['state']=='accepted' for r in rows[:8]),'Eight completed candidates preserved')
    require(all(r['state']=='not_dispatched' and r['cost'] is None and r['result_hash'] is None for r in rows[8:]),'Exactly eight unconsumed reviews')
    require(not any((preceding.RUN/f'request-{i:02d}.json').exists() or (preceding.RUN/f'capture-{i:02d}.json').exists() for i in range(8,16)),'No prior review dispatch body or receipt')
    require(read(preceding.RUN/'PREPARATION_STOP.json')=={'error_type':'ValueError','message':'Review exceeds frozen input scenario; no truncation','position':8},'Exact before-review preparation stop')
    bridge.lab.verify_originals(ROOT)
    selected=[];targets={}
    for bundle in bundles():
        for r in bundle['requests']:
            for f in FIELDS:require(r[f] not in a['blocked'][f] and all(x[f]!=r[f] for x in snapshot['tables']['requests']),'Consumed/uncertain identity')
            selected.append({k:r[k] for k in FIELDS})
        for v in bundle['accepted'].values():targets[v['answer_sha256']]={'answer_sha256':v['answer_sha256'],'text':v['text']}
    hits=[];sources={}
    for source,payload in history_inputs():
        sources[source]=sha(payload)
        for ident,witness in history_matches(payload,list(targets.values())).items():hits.append({'source':source,'answer_sha256':ident,**witness})
    require(len(selected)==8 and len(targets)==8 and not hits,'Saved targets unreviewed within indexed request inputs')
    return {'prior_closeout_sha256':sha(closed),'prior_book_sha256':snapshot['book_sha256'],'selected':selected,
            'history_sources':len(sources),'history_input_sha256':sources,'history_matches':hits,
            'history_complete':False,'never_dispatched_verified':True,'old_rejection_excluded':True,
            'completed_candidates_excluded':True,'original_unconsumed_positions':list(range(8,16)),
            'candidate_answer_hashes':sorted(targets),'provider_bodies_and_scoring_unchanged':True,'only_input_cost_scenario_increased':True}


def source_pins():
    pins=preceding.source_pins()
    paths=list(preceding.RUN.iterdir())+[preceding.WORK/'CLOSEOUT.json',preceding.WORK/'READY.json',
        WORK/'BEFORE.json',WORK/'DESIGN.json',WORK/'UNSENT_PROOF.json',WORK/'PRICE_EVIDENCE.json',WORK/'PLAN.md',
        ROOT/'benchmark/partner_beta/actual_answer_review_carry_v4.py',ROOT/'benchmark/partner_beta/actual_answer_review_native_v4.py',
        ROOT/'benchmark/partner_beta/actual_answer_review_analysis_v4.py',ROOT/'scripts/run_actual_answer_reviews_v4.py']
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
    require(len({r['review_token'] for b in prepared for r in b['requests']})==8,'Cross-bundle token collision')
    requests=[{k:r[k] for k in FIELDS}|{'quote_micro':r['quote_micro']} for b in prepared for r in b['requests']]
    require(len(requests)==8 and sum(r['quote_micro'] for r in requests)<=HOLD,'Fixed eight calls fit full hold')
    m={'version':UNIT,'bundles':prepared,'prior':before,'proof':proof,'source_pins':source_pins(),'test_only':False,'requests':requests,
       'spec':{'unit':UNIT,'maximum_calls':8,'hold_micro':HOLD,'started_at':now,'deadline':now+WINDOW,'evidence_expires_at':prices['expires_at'],
               'window_seconds':WINDOW,'charge_carry_policy_sha256':POLICY_SHA,'plan_sha256':sha(read(WORK/'DESIGN.json')),'requests_sha256':sha(requests)}}
    m['spec']['runtime_contract_sha256']=contract(m);m['manifest_sha256']=sha(m);return m


def check(m):
    require(m['spec']['charge_carry_policy_sha256']==POLICY_SHA,'Exact practical carry policy')
    v=dict(m);h=v.pop('manifest_sha256');require(sha(v)==h and m['version']==UNIT,'Manifest changed')
    require(m['spec']['unit']==UNIT and m['spec']['hold_micro']==HOLD and m['spec']['maximum_calls']==8 and m['spec']['requests_sha256']==sha(m['requests']),'Scope changed')
    require(m['spec']['runtime_contract_sha256']==contract(m),'Runtime contract changed')
    for b in m['bundles']:bridge.verify(b)
    req=[{k:r[k] for k in FIELDS}|{'quote_micro':r['quote_micro']} for b in m['bundles'] for r in b['requests']]
    require(req==m['requests'] and len(req)==8 and len({r['semantic'] for r in req})==8,'Request/order changed')
    require(m['spec']['window_seconds']==WINDOW and m['spec']['deadline']==m['spec']['started_at']+WINDOW and m['spec']['deadline']<=m['spec']['evidence_expires_at'],'Time bounds changed')
    require(m['proof']['never_dispatched_verified'] and not m['proof']['history_matches'] and m['proof']['old_rejection_excluded'],'Unsent/exclusion proof required')
    require([r['semantic'] for r in req]==[r['semantic'] for r in m['proof']['selected']],'No renamed semantic identities')


class Store(EpochStore):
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
    @contextmanager
    def transaction(self):
        with super().transaction() as db:self.assert_prior(db);yield db;self.assert_prior(db)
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
    hook({'phase':'admitted','new_hold_micro':HOLD,'maximum_calls':8})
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
        h=write_new(directory/f'capture-{pos:02d}.json',saved);e=c['evaluation'];account=e['accounting'];known=account is not None and not e['accounting_is_provisional']
        store.settle(r['id'],e['outcome'],account['estimate_micro'] if known else None,h,usage_consistent=known)
        hook({'phase':'settled','position':pos,'provider':r['provider'],'outcome':e['outcome'],'accounting_known':known})
        if not e['can_continue']:store.stop('provider_or_output_guard');break
    else:store.stop('planned_scope_complete')
    s=store.snapshot();require(next(u for u in s['state']['units'] if u['id']==UNIT)['state']=='closed','Incomplete run')
    write_new(directory/'CLOSED.json',s);return s


def replay(directory,book):
    directory=Path(directory);m=read(directory/'MANIFEST.json');check(m);store=Store(book,m);store.verify()
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Incomplete book journal');h=old.binding.digest(book)
    with sqlite3.connect(Path(book).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN');store.audit(db);store.assert_prior(db);state=store.state(db);exposure=retained_exposure(db);db.rollback()
    require(old.binding.digest(book)==h and read(directory/'CLOSED.json')['state']==state,'Closed state mismatch')
    u=next(u for u in state['units'] if u['id']==UNIT);require(u['state']=='closed' and json.loads(u['spec'])==m['spec'],'Closed admitted contract required')
    admitted=read(directory/'ADMITTED.json');require(admitted['manifest_sha256']==m['manifest_sha256'] and admitted['hold_micro']==HOLD and m['spec']['started_at']<=admitted['at']<m['spec']['deadline'],'Admission marker changed')
    rows=sorted((r for r in state['requests'] if r['unit']==UNIT),key=lambda r:r['position']);require(len(rows)==8,'Fixed denominator')
    captures=[];expected={'MANIFEST.json','ADMITTED.json','CLOSED.json'};known=0;tokens=Decimal('0')
    for row,(b,r) in zip(rows,[(b,r) for b in m['bundles'] for r in b['requests']]):
        require(all(row[k]==r[k] for k in FIELDS) and row['quote']==r['quote_micro'],'Request differs')
        p=directory/f"capture-{row['position']:02d}.json"
        if row['state']=='not_dispatched':require(not p.exists() and row['result_hash'] is None and row['cost'] is None,'Unsent has receipt/cost');continue
        require(row['state'] in ('accepted','rejected','unknown') and old.binding.digest(p)==row['result_hash'],'Incomplete/different receipt')
        expected.add(p.name);c=read(p)['capture'];require(c==bridge.capture(b,r['id'],c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Receipt replay mismatch')
        e=c['evaluation'];a=e['accounting'];is_known=a is not None and not e['accounting_is_provisional']
        require(row['state']==(e['outcome'] if is_known else 'unknown') and row['cost']==(a['estimate_micro'] if is_known else None),'Outcome/cost changed')
        if is_known:known+=a['estimate_micro'];tokens+=Decimal(a['token_estimate_usd'])
        captures.append(c)
    require({p.name for p in directory.iterdir()}==expected and known==u['known'],'Unexpected files/accounting')
    groups=[bridge.replay(b,[c for c in captures if c['bundle_sha256']==b['bundle_sha256']]) for b in m['bundles']]
    held=sum(u['held'] for u in state['units'])
    return {'version':UNIT+'-closeout','test_only':m['test_only'],'planned_requests':8,'request_outcomes':dict(Counter(r['state'] for r in rows)),
       'groups':groups,'retained_exposure':exposure,'planned_example_observations':16,'planned_critique_observations':56,'stop_reason':u['reason'],
       'known_conservative_estimate_micro':known,'token_price_estimate_usd':str(tokens),'unit_retained_micro':u['held'],'fresh_retained_micro':held,
       'fresh_available_micro':100000000-held,'actual_charges_unknown':True,'prior_rows_and_audit_prefix_equal':True,
       'historical_scores_changed':False,'drafts_adopted':False,'rubric_changed':False,'book_sha256':h,'manifest_sha256':m['manifest_sha256']}
