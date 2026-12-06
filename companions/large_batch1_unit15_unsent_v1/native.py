"""One fixed native broader unit. No resume, retry, refill or historical mutation."""
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import base64,http.client,json,math,sqlite3,sys,time
from . import plan as design, collection, review, duplicates
from benchmark.partner_beta import actual_answer_native_v4 as original

from .authority import BOOK
from benchmark.partner_beta.unified_epoch_store_v1 import FIELDS
from companions.authority_cap_v1.store import AuthorityCapStore as EpochStore, POLICY_SHA, retained_exposure
from benchmark.partner_beta.received_overload_carry_v1 import definite_overload
old=original.old;bridge=collection.wire;require=design.require;sha=design.sha;read=old.read;write_new=old.write_new
ROOT=design.ROOT;WORK=design.WORK;RUN=WORK/'run';PLAN=WORK/'DESIGN.json'
UNIT=design.VERSION;FIXED_PLAN=design.build();CALLS=FIXED_PLAN['maximum_new_calls'];HOLD=FIXED_PLAN['proposed_hold_micro'];WINDOW=FIXED_PLAN['window_seconds']
def before_hash():return read(WORK/'BEFORE.json')['book_sha256']
from .transport import Transport
from .compact_history import snapshot as book_snapshot, verify_prefix, audit_tail


def predecessor():
    return design.ORIGIN


def source_pins():
    previous=predecessor()
    pins=read(previous/'run/MANIFEST.json')['source_pins'].copy()
    paths=list((previous/'run').iterdir())+[previous/x for x in ('CLOSEOUT.json','REPORT.json','VERIFICATION.json','closed-book.sqlite','INSPECTION.json','AUDIT.json','OPERATOR_FINDINGS.json','FORMAL_PROGRESS.json')]
    paths+=list((ROOT/'companions/large_batch1_unit15_unsent_v1').glob('*.py'))
    paths+=[WORK/x for x in ('SCOPE.json','SOURCE_REQUESTS.json','SOURCE_PROOF.json','SOURCE_INHERITANCE.json','TESTS.log','TESTED_SOURCE.json','CHANGE.json','DESIGN.json','BEFORE.json','PREPARATION_PROOF.json')]
    paths += [design.PREP/'RENEWAL_PROOF.json', ROOT/'work/strict-transport-timeout-v1/TESTED_SOURCE.json']
    pins.update(read(ROOT/'work/strict-transport-timeout-v1/TESTED_SOURCE.json')['files'])
    pins.update(read(design.PREP/'RENEWAL_PROOF.json')['source_pins'])
    prior_proof=ROOT/'work/large-batch1-unit14-unsent-v1/TESTED_SOURCE.json'
    pins.update(read(prior_proof)['files'])
    paths += [prior_proof]
    for path in paths:pins[str(path.relative_to(ROOT))]=old.binding.digest(path)
    return pins


def templates(plan,prices,now):
    slots=[('candidate',s) for s in plan['candidate_slots']]+[('judge',s) for s in plan['review_slots']]
    rows=[]
    for pos,(kind,s) in enumerate(slots):
        provider=s['provider'] if kind=='candidate' else s['judge']
        model=s['candidate_model'] if kind=='candidate' else collection.judges.settings()[provider]['model']
        q=collection.quote(kind,model,provider,prices,now)
        r={'position':pos,'kind':kind,'slot_id':s['id'],'provider':provider,
           'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000)}
        for field in FIELDS:r[field]=sha({'pending_template_not_dispatched':UNIT,'field':field,'slot':s['id']})
        rows.append(r)
    require(len(rows)==CALLS and sum(r['quote_micro'] for r in rows)<=HOLD,'Full fixed scope must fit hold')
    return rows


def contract(m):return sha({k:m[k] for k in ('plan','prices','prior','templates','source_pins','test_only')})


def assemble(plan,prices,before,now,pins,test_only=False):
    rows=templates(plan,prices,now);requests=[{**{k:r[k] for k in FIELDS},'quote_micro':r['quote_micro']} for r in rows]
    m={'version':UNIT,'plan':plan,'prices':prices,'prior':before,'templates':rows,'requests':requests,
       'source_pins':pins,'test_only':test_only,'no_resume_retry_refill_successor':True,
       'spec':{'unit':UNIT,'hold_micro':HOLD,'maximum_calls':CALLS,'started_at':now,'deadline':now+WINDOW,
               'evidence_expires_at':prices['expires_at'],'window_seconds':WINDOW,'charge_carry_policy_sha256':POLICY_SHA,
               'plan_sha256':sha(plan),'requests_sha256':sha(requests)}}
    m['spec']['recovery_origins']=no_resend_proof(m)['selected']
    m['spec']['runtime_contract_sha256']=contract(m);m['manifest_sha256']=sha(m);check(m);return m


def verify_price_binding(prices):
    design.verify_profiles()
    require(prices==read(design.PRICE),'Exact renewed price evidence')
    evidence=read(design.PREP/'NATIVE_OBSERVATION.json');require(prices['observed_at']==evidence['observed_at'],'Price observation timestamp differs')
    for group in ('rates','candidate_rates'):
        for rate in prices[group].values():
            provider='minimax' if rate['model']=='MiniMax-M3' else 'google'
            require(rate['source_sha256']==old.binding.digest(design.PREP/'NATIVE_OBSERVATION.json') and rate['source_url']==evidence[provider]['url'] and [rate['input_rate_per_million_usd'],rate['output_rate_per_million_usd']]==evidence[provider]['rates_per_million_usd'][rate['model']],'Published price binding differs')


def prepare(now):
    require(not RUN.exists() and old.binding.digest(BOOK)==before_hash(),'Exact first admission only')
    before=read(WORK/'BEFORE.json');require(book_snapshot(BOOK)==before,'Prior book changed')
    require(read(PLAN)==FIXED_PLAN and design.build()==FIXED_PLAN,'Fixed saved-answer plan')
    v=read(predecessor()/'VERIFICATION.json');require(v['closed_replay_equal'],'Verified predecessor closure')
    require(old.binding.digest(predecessor()/'closed-book.sqlite')==v['closed_book_sha256'],'Preserved old closed book')
    acceptance=read(ROOT/'work/output-reliability-v1/COMPATIBILITY_DECISION.json');require(acceptance['accepted'],'Accepted prospective scorer required')
    prior_inspection=read(predecessor()/'INSPECTION.json');require(prior_inspection['continuation_permitted'] and prior_inspection['all_actual_answers_reviews_rationales_invalids_inspected'],'Substantive predecessor inspection required')
    frozen=read(ROOT/'work/broader-bank-v1/FROZEN.json');old.binding.verify_files(ROOT,frozen['source_pins']);require(design.bank()['version']=='broader-bank-v1','Whole bank must be sealed before scored calls')
    prices=read(design.PRICE);verify_price_binding(prices)
    require(prices['observed_at']<=now and now+WINDOW<=prices['expires_at'],'Full window within evidence')
    require(all(p['observed_at']<=now and now+WINDOW<=p['expires_at'] for p in design.profiles() if 'provider_slug' in p),'Full router evidence window')
    m=assemble(FIXED_PLAN,prices,before,now,source_pins())
    require(no_resend_proof(m)==read(WORK/'PREPARATION_PROOF.json'),'Exact saved-source identity screen')
    return m

def no_resend_proof(m):
    prior=m['prior']['tables'];authority=json.loads(prior['epoch'][0]['authority'])
    require(all(u['state']=='closed' for u in prior['units']),'All previous writers closed')
    origin=read(design.ORIGIN/'run/MANIFEST.json');source=read(WORK/'SOURCE_REQUESTS.json')['requests'];proof=read(WORK/'SOURCE_PROOF.json')
    selected=[]
    require(len(m['templates'])==len(source)==29,'Exact29 never-dispatched reviews')
    for t,r,pos,edge in zip(m['templates'],source,design.POSITIONS,proof['selected']):
        oldt=origin['templates'][pos]
        matches=[x for x in prior['requests'] if x['unit']==origin['version'] and x['position']==pos]
        require(len(matches)==1,'Missing unique origin row');row=matches[0]
        require(row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None and all(row[f]==oldt[f] for f in FIELDS),'Origin was dispatched or bound')
        require(not any((design.ORIGIN/'run'/f'{prefix}-{pos:02d}.json').exists() for prefix in ('request','capture')),'Origin has request or capture')
        require(t['kind']==oldt['kind']=='judge' and t['slot_id']==oldt['slot_id']==r['slot_id'],'Original slot changed')
        expected={'origin_position':pos,'origin_unit':origin['version'],'origin_template_id':row['id'],'slot_id':t['slot_id'],'kind':'judge','identity':{f:r[f] for f in FIELDS}}
        require(edge==expected,'Source proof changed')
        for f in FIELDS:require(r[f] not in authority['blocked'][f] and not any(x[f]==r[f] for x in prior['requests']),'Consumed or uncertain identity')
        selected.append(expected)
    ids={e['origin_template_id'] for e in selected}
    for u in prior['units']:require(not ids & {e.get('origin_template_id') for e in json.loads(u['spec']).get('recovery_origins',[])},'Origin already continued')
    pairs=[]
    for i,r in enumerate(source):
        for j,oldr in enumerate(source[:i]):
            if any(r[f]==oldr[f] for f in FIELDS):
                require(all(r[k]==oldr[k] for k in duplicates.WIRE_FIELDS),'Partial recovery identity collision')
                pairs.append([design.POSITIONS[i],design.POSITIONS[j]])
                break
    require(pairs==proof['exact_future_duplicate_pairs'] and len(pairs)==10,'Exact pending duplicate groups; no skip permission before settlement')
    unknown=next(x for x in prior['requests'] if x['unit']==origin['version'] and x['position']==50)
    require(unknown['state']=='unknown' and all(unknown[f]==proof['unknown50_identity'][f] for f in FIELDS),'Protected UNKNOWN50 changed')
    return {'selected':selected,'book_sha256':m['prior']['book_sha256'],'all_units_closed':True,'unknown50_preserved':True,'new_candidates':0}


def check(m):
    require(m['plan']==FIXED_PLAN,'Fixed source-backed design')
    require(m['spec']['recovery_origins']==no_resend_proof(m)['selected'],'Exact unique recovery edges')
    v=dict(m);h=v.pop('manifest_sha256');require(sha(v)==h and m['version']==UNIT,'Manifest changed')
    spec=m['spec'];require(spec['unit']==UNIT and spec['hold_micro']==HOLD and spec['maximum_calls']==CALLS,'Scope changed')
    require(spec['charge_carry_policy_sha256']==POLICY_SHA and spec['plan_sha256']==sha(m['plan']),'Policy/design changed')
    require(m['templates']==templates(m['plan'],m['prices'],spec['started_at']),'Template order/quote changed')
    require(m['requests']==[{**{k:r[k] for k in FIELDS},'quote_micro':r['quote_micro']} for r in m['templates']] and spec['requests_sha256']==sha(m['requests']),'Request identities changed')
    require(spec['runtime_contract_sha256']==contract(m) and m['no_resume_retry_refill_successor'],'Runtime contract changed')
    require(spec['window_seconds']==WINDOW and spec['deadline']==spec['started_at']+WINDOW and spec['deadline']<=spec['evidence_expires_at']==m['prices']['expires_at'],'Time/evidence bound changed')


class Store(EpochStore):
    def __init__(self,path,manifest,clock=time.time):
        check(manifest);self.m=deepcopy(manifest)
        a=json.loads(manifest['prior']['tables']['epoch'][0]['authority'])
        super().__init__(path,a,clock=clock)

    def create(self):raise ValueError('Existing book only; creating or resetting authority is forbidden')

    def verify(self):
        check(self.m)
        require(self.a['fresh_cap_micro']==300000000 and self.a['prior_retained_micro']==710910000 and
                self.a['older_separate_liabilities_usd']=='81.253258','Authority totals changed')
        if self.m['test_only']:
            require(not self.path.resolve().is_relative_to(ROOT),'Disposable test book outside project')
        else:
            require(sys.version_info[:3]==(3,11,13) and self.path.resolve()==BOOK.resolve(),'Exact native book/runtime required')
            require(self.m['prior']['book_sha256']==before_hash(),'Exact predecessor required')
            require(self.m['plan']==read(PLAN) and self.m['prices']==read(design.PRICE) and
                    self.m['prior']==read(WORK/'BEFORE.json'),'Exact frozen native inputs')
        require(self.path.exists(),'Missing existing book')
        from .source_verification import verify_sources
        verify_sources(ROOT, self.a['protected_files'], self.m['source_pins'])

    def audit(self,db):
        audit_tail(db,self.m['prior']['event_prefix'],self.state(db))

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
        verify_prefix(db,self.m['prior']['event_prefix'])

    @contextmanager
    def transaction(self):
        with super().transaction() as db:
            self.assert_prior(db);yield db;self.assert_prior(db)

    def admit(self,spec,requests,**kwargs):
        require(spec==self.m['spec'] and requests==self.m['requests'],'Only exact finite append')
        held=sum(u['held'] for u in self.m['prior']['tables']['units'])
        require(held==278090000 and held+HOLD==283410000<=300000000,'Entire remaining Batch1 and recovery funded')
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
            exposure=next(x for x in retained_exposure(db,self.a)['units'] if x['unit']==UNIT)
            require(exposure['known_estimate_micro']+exposure['unresolved_reserve_inside_hold_micro']+r['quote']<=u['held'],'Protected unknown reserves cannot fund the next request')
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

    def skip(self,position,reason):
        require(reason in ('skip_provider_unavailable_no_refill','skip_missing_dependency_no_refill'),'Declared skip only')
        with self.transaction() as db:
            require(UNIT in self.active_units and db.execute('SELECT state FROM units WHERE id=?',(UNIT,)).fetchone()[0]=='running','Current writer only')
            require(not db.execute("SELECT 1 FROM requests WHERE unit=? AND state='intent'",(UNIT,)).fetchone(),'Unsettled intent')
            row=db.execute("SELECT * FROM requests WHERE unit=? AND state='pending' ORDER BY position LIMIT 1",(UNIT,)).fetchone()
            require(row and row['position']==position and all(row[k]==self.m['templates'][position][k] for k in FIELDS),'Original pending order only')
            db.execute("UPDATE requests SET state='not_dispatched' WHERE id=?",(row['id'],))
            self.event(db,reason)

    def carry_overload(self,request,capture,result_hash):
        require(request['kind']=='judge' and request['provider']=='minimax' and definite_overload(capture), 'Only complete recognized MiniMax overload')
        require(capture['request_id']==request['id'],'Exact result identity')
        with self.transaction() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(request['id'],)).fetchone()
            require(row and row['unit']==UNIT and UNIT in self.active_units and row['state']=='intent','Current unconsumed intent')
            require(self.m['templates'][row['position']]['provider']=='minimax','Declared provider')
            db.execute("UPDATE requests SET state='unknown',cost=NULL,result_hash=? WHERE id=?",(result_hash,request['id']))
            retained_exposure(db,self.a)
            self.event(db,'complete_overload_full_quote_carried_inside_hold_no_retry')


    def skip_completed_duplicate(self,position,request,evidence):
        """Keep original template unbound; never claim or transport the duplicate."""
        require(evidence['reason']==duplicates.REASON and request['kind']=='judge',
                'Only explicit exact completed judge duplicate')
        require(evidence['position']==position and evidence['slot_id']==request['slot_id']
                and evidence['identity']=={k:request[k] for k in FIELDS},'Exact duplicate binding')
        with self.transaction() as db:
            require(UNIT in self.active_units and db.execute('SELECT state FROM units WHERE id=?',(UNIT,)).fetchone()[0]=='running','Current writer only')
            require(self.clock()<self.m['spec']['deadline'],'Deadline before duplicate skip')
            require(not db.execute("SELECT 1 FROM requests WHERE unit=? AND state='intent'",(UNIT,)).fetchone(),'Unsettled intent')
            row=db.execute("SELECT * FROM requests WHERE unit=? AND state='pending' ORDER BY position LIMIT 1",(UNIT,)).fetchone()
            t=self.m['templates'][position]
            require(row and row['position']==position and all(row[k]==t[k] for k in FIELDS)
                    and t['kind']=='judge' and t['slot_id']==request['slot_id']
                    and t['provider']==request['provider'] and row['quote']==request['quote_micro'],
                    'Original pending duplicate template only')
            source_pos=evidence['source_position']
            require(0<=source_pos<position and self.m['templates'][source_pos]['kind']=='judge'
                    and self.m['templates'][source_pos]['slot_id']==evidence['source_slot_id'],
                    'Earlier current-unit judge source only')
            source=db.execute('SELECT * FROM requests WHERE unit=? AND position=?',(UNIT,source_pos)).fetchone()
            require(source and source['state'] in ('accepted','rejected')
                    and source['state']==evidence['source_state']
                    and source['cost']==evidence['source_cost_micro']
                    and type(source['cost']) is int and source['cost']>=0
                    and source['result_hash']==evidence['source_capture_sha256']
                    and all(source[k]==request[k] for k in FIELDS),
                    'Duplicate source must be exactly settled and accounted; UNKNOWN excluded')
            require(bridge.digest(bridge.encoded(request['body']))==request['payload_sha256'],
                    'Duplicate body hash mismatch')
            db.execute("UPDATE requests SET state='not_dispatched' WHERE id=?",(row['id'],))
            self.event(db,duplicates.REASON)


def decision(m,template,accepted,outcomes):
    if template['kind']=='candidate':
        slot=next(s for s in m['plan']['candidate_slots'] if s['id']==template['slot_id'])
        if slot['dependency'] and slot['dependency'] not in accepted:return 'skip_missing_dependency_no_refill'
        return 'eligible_pending_native_guards'
    slot=next(s for s in m['plan']['review_slots'] if s['id']==template['slot_id'])
    return design.review_decision(m['plan'],slot,accepted,outcomes)


def outcome_state(request,capture):
    e=capture['evaluation'];a=e['accounting'];known=a is not None and not e['accounting_is_provisional']
    carried=request['kind']=='judge' and request['provider']=='minimax' and definite_overload(capture)
    if carried:return 'complete_overload_charge_unknown',True,known
    if not capture['complete']:return 'delivery_uncertain',False,known
    if not known or a['state']!='consistent_conservative_estimate':return 'usage_inconsistent',False,known
    if e['outcome']=='accepted' and e['can_continue']:return 'accepted',True,known
    # A completed, accounted response with invalid content is missing, not a retry.
    # Cost and envelope parsing must already have succeeded; any accounting issue stops.
    if e['outcome']=='rejected' and capture['http_status']==200:return 'rejected_known_charge',True,known
    return 'usage_inconsistent',False,known


def review_outcome(r,state,e):
    return {'slot_id':r['slot_id'],'judge':r['provider'],'state':state,'validation_error':e.get('validation_error'),'failure_kind':e.get('failure_kind'),'proposed_level_not_score':e.get('proposed_level_not_score')}


def execute(store,transport,directory,hook=lambda v:None,monotonic=time.monotonic):
    require(type(store) is Store and store.owned,'Exact exclusive native writer')
    m=store.m
    if not m['test_only']:require(type(transport) is Transport and transport.factory is http.client.HTTPSConnection,'Native transport only')
    directory=Path(directory);directory.mkdir();write_new(directory/'MANIFEST.json',m)
    start=monotonic();previous=(store.clock(),start)
    store.admit(m['spec'],m['requests']);write_new(directory/'ADMITTED.json',{'manifest_sha256':m['manifest_sha256'],'hold_micro':HOLD,'at':store.clock()})
    accepted=deepcopy(m['plan']['inherited_answers']);outcomes=[];completed_judges=[]
    hook({'phase':'admitted','maximum_calls':CALLS,'new_hold_micro':HOLD})
    for pos,template in enumerate(m['templates']):
        wall=store.clock();mono=monotonic()
        if not all(math.isfinite(x) for x in (wall,mono)) or wall<previous[0] or mono<previous[1] or abs((wall-previous[0])-(mono-previous[1]))>5:
            store.stop('clock_inconsistent');break
        previous=(wall,mono)
        if wall>=m['spec']['deadline'] or mono-start>=WINDOW:store.stop('time_limit');break
        try:
            d=decision(m,template,accepted,outcomes)
            if d=='stop_unit':store.stop('unresolved_prior_delivery');break
            if d.startswith('skip_'):
                store.skip(pos,d);write_new(directory/f'skip-{pos:02d}.json',{'position':pos,'slot_id':template['slot_id'],'reason':d})
                if template['kind']=='judge':outcomes.append({'slot_id':template['slot_id'],'judge':template['provider'],'state':'skipped_provider' if 'provider' in d else 'skipped_dependency'})
                hook({'phase':'skipped','position':pos,'reason':d});continue
            request=collection.request(m['plan'],template,accepted,m['prices'],m['spec']['started_at'])
            duplicate=duplicates.evidence(pos,request,completed_judges)
            if duplicate is not None:
                store.skip_completed_duplicate(pos,request,duplicate)
                write_new(directory/f'skip-{pos:02d}.json',duplicate)
                outcomes.append({'slot_id':template['slot_id'],'judge':template['provider'],
                                 'state':'skipped_exact_completed_duplicate'})
                hook({'phase':'skipped','position':pos,'reason':duplicates.REASON,
                      'source_position':duplicate['source_position']});continue
        except (ValueError,KeyError,TypeError,ArithmeticError) as e:
            write_new(directory/'PREPARATION_STOP.json',{'position':pos,'phase':'before_compilation','error_type':type(e).__name__,'message':str(e)})
            store.stop('dependency_or_payload_guard');break
        request_hash=write_new(directory/f'request-{pos:02d}.json',request)
        try:claimed=store.claim_bound(pos,request)
        except ValueError as e:
            write_new(directory/'PREPARATION_STOP.json',{'position':pos,'phase':'before_claim_commit','error_type':type(e).__name__,'message':str(e)})
            store.stop('identity_or_admission_guard');break
        started={'wall':store.clock(),'monotonic':monotonic()}
        if started['wall']>=m['spec']['deadline'] or started['monotonic']-start>=WINDOW:store.not_sent(request);break
        if isinstance(transport,Transport):transport.authorize(request,claimed)
        status=599;raw=b'';complete=False;transport_error=None
        try:status,raw,complete=transport(request)
        except BaseException as e:
            transport_error={'exception_type':type(e).__name__,'errno':getattr(e,'errno',None)}
            if isinstance(e,http.client.IncompleteRead):raw=e.partial[:bridge.LIMIT+1]
        c=collection.capture(request,status,raw,complete);state,proceed,known=outcome_state(request,c)
        saved={'capture':c,'decision_state':state,'transport_error':transport_error,'timing':{'start':started,'end':{'wall':store.clock(),'monotonic':monotonic()}}}
        h=write_new(directory/f'capture-{pos:02d}.json',saved);e=c['evaluation'];a=e['accounting']
        if state=='complete_overload_charge_unknown':store.carry_overload(request,c,h)
        else:store.settle(request['id'],e['outcome'],a['estimate_micro'] if known else None,h,usage_consistent=known)
        if request['kind']=='candidate' and state=='accepted':accepted[request['slot_id']]=e['answer']
        if request['kind']=='judge':
            outcomes.append(review_outcome(request,state,e))
            entry=duplicates.completed_entry(pos,request,saved,request_hash,h)
            if entry is not None:completed_judges.append(entry)
        hook({'phase':'settled','position':pos,'kind':request['kind'],'provider':request['provider'],'outcome':state,'accounting_known':known})
        if request['kind']=='candidate' and pos==0 and state!='accepted':store.stop('compatibility_check_failed');break
        if not proceed:store.stop('provider_or_accounting_guard');break
    else:store.stop('planned_scope_complete')
    s=store.snapshot();require(next(u for u in s['state']['units'] if u['id']==UNIT)['state']=='closed','Incomplete run')
    write_new(directory/'CLOSED.json',s);return s


def replay(directory,book):
    directory=Path(directory);m=read(directory/'MANIFEST.json');check(m);store=Store(book,m);store.verify()
    require(not any(Path(str(book)+s).exists() for s in ('-wal','-journal')),'Incomplete writer journal')
    before=old.binding.digest(book)
    with sqlite3.connect(Path(book).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        store.audit(db);store.assert_prior(db);state=store.state(db);exposure=retained_exposure(db,store.a);db.rollback()
    require(old.binding.digest(book)==before and read(directory/'CLOSED.json')['state']==state,'Closed state differs')
    u=next(u for u in state['units'] if u['id']==UNIT);require(u['state']=='closed' and json.loads(u['spec'])==m['spec'],'Closed admitted contract')
    admitted=read(directory/'ADMITTED.json');require(admitted['manifest_sha256']==m['manifest_sha256'] and admitted['hold_micro']==HOLD and m['spec']['started_at']<=admitted['at']<m['spec']['deadline'],'Admission differs')
    rows=sorted((r for r in state['requests'] if r['unit']==UNIT),key=lambda r:r['position']);require(len(rows)==CALLS,'Fixed scope')
    accepted=deepcopy(m['plan']['inherited_answers']);outcomes=[];records=[];skips=[];known=0;token=Decimal('0');completed_judges=[]
    expected={'MANIFEST.json','ADMITTED.json','CLOSED.json'};stopped=False
    stop=read(directory/'PREPARATION_STOP.json') if (directory/'PREPARATION_STOP.json').exists() else None
    if stop:expected.add('PREPARATION_STOP.json')
    for row,t in zip(rows,m['templates']):
        pos=row['position'];rp=directory/f'request-{pos:02d}.json';cp=directory/f'capture-{pos:02d}.json';sp=directory/f'skip-{pos:02d}.json'
        require(row['quote']==t['quote_micro'] and row['state'] in ('accepted','rejected','unknown','not_dispatched'),'Incomplete or changed request')
        if sp.exists():
            require(not stopped and not rp.exists() and not cp.exists() and row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None and all(row[k]==t[k] for k in FIELDS),'Skip was sent/changed')
            d=decision(m,t,accepted,outcomes)
            duplicate=read(sp)['reason']==duplicates.REASON
            if duplicate:
                require(d=='eligible_pending_native_guards' and t['kind']=='judge','Duplicate bypassed other decision')
                r=collection.request(m['plan'],t,accepted,m['prices'],m['spec']['started_at'])
                proof=duplicates.evidence(pos,r,completed_judges)
                require(proof is not None and read(sp)==proof,'Duplicate skip lacks exact earlier completed receipt')
            else:
                require(d.startswith('skip_') and read(sp)=={'position':pos,'slot_id':t['slot_id'],'reason':d},'Skip lacks predeclared justification')
            expected.add(sp.name);skips.append(read(sp))
            if t['kind']=='judge':outcomes.append({'slot_id':t['slot_id'],'judge':t['provider'],'state':'skipped_exact_completed_duplicate' if duplicate else ('skipped_provider' if 'provider' in d else 'skipped_dependency')})
            continue
        if not rp.exists():
            require(row['state']=='not_dispatched' and row['cost'] is None and row['result_hash'] is None and not cp.exists() and all(row[k]==t[k] for k in FIELDS),'Missing dispatched request')
            stopped=True;continue
        require(not stopped,'Dispatch after terminal gap')
        require(decision(m,t,accepted,outcomes)=='eligible_pending_native_guards','Request dispatched despite skip/stop')
        r=read(rp);require(r==collection.request(m['plan'],t,accepted,m['prices'],m['spec']['started_at']),'Payload/source/lineage changed');expected.add(rp.name)
        if all(row[k]==t[k] for k in FIELDS):
            require(row['state']=='not_dispatched' and not cp.exists() and row['result_hash'] is None and stop and stop['position']==pos and stop['phase']=='before_claim_commit','Unclaimed body without guard stop')
            stopped=True;continue
        require(all(row[k]==r[k] for k in FIELDS),'Bound identity differs')
        if row['state']=='not_dispatched':
            require(not cp.exists() and row['result_hash'] is None and row['cost'] is None and u['reason']=='time_limit_before_transport','Unsent bound request without cutoff')
            stopped=True;continue
        require(cp.exists() and old.binding.digest(cp)==row['result_hash'],'Saved receipt changed');expected.add(cp.name)
        saved=read(cp);c=saved['capture'];require(c==collection.capture(r,c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Byte replay differs')
        decision_state,proceed,is_known=outcome_state(r,c);require(saved['decision_state']==decision_state,'Outcome classification changed')
        e=c['evaluation'];a=e['accounting'];require(row['state']==(e['outcome'] if is_known else 'unknown') and row['cost']==(a['estimate_micro'] if is_known else None),'Outcome/accounting differs')
        require(saved['timing']['start']['wall']<m['spec']['deadline'],'Request started beyond deadline')
        if is_known:known+=a['estimate_micro'];token+=Decimal(a['token_estimate_usd'])
        if r['kind']=='candidate' and decision_state=='accepted':accepted[r['slot_id']]=e['answer']
        if r['kind']=='judge':
            outcomes.append(review_outcome(r,decision_state,e))
            if decision_state=='accepted':records.append({'request_id':r['id'],'slot':r['compiled_review']['slot'],'model':r['model'],'host_map':r['compiled_review']['host_map'],'assessment':e['review_receipt']})
            entry=duplicates.completed_entry(pos,r,saved,old.binding.digest(rp),row['result_hash'])
            if entry is not None:completed_judges.append(entry)
        if r['kind']=='candidate' and pos==0 and decision_state!='accepted':stopped=True
        if not proceed:stopped=True
    require({p.name for p in directory.iterdir()}==expected and known==u['known'],'Unexpected records or cost mismatch')
    held=sum(u['held'] for u in state['units'])
    return {'version':UNIT+'-closeout','test_only':m['test_only'],'manifest_sha256':m['manifest_sha256'],'book_sha256':before,
        'planned_requests':CALLS,'request_outcomes':dict(Counter(r['state'] for r in rows)),'accepted_new_candidates':len(accepted)-len(m['plan']['inherited_answers']),
        'inherited_candidates_preserved':len(m['plan']['inherited_answers']),'accepted_review_packets':len(records),'accepted_answers':accepted,'records':records,'review_outcomes':outcomes,'skips':skips,
        'planned_criterion_judgments':m['plan']['coverage']['planned_criterion_judgments'],
        'planned_new_judgments':m['plan']['coverage']['new_judgments'],'category_scores':None,'overall_score':None,
        'new_known_conservative_estimate_micro':known,'new_token_price_estimate_usd':str(token),'retained_exposure':exposure,
        'unit_retained_micro':u['held'],'fresh_retained_micro':held,'fresh_available_micro':300000000-held,'current_allowance_retained_micro':held,'current_allowance_cap_micro':300000000,
        'actual_charges_unknown':True,'stop_reason':u['reason'],'prior_rows_and_audit_prefix_equal':True,
        'historical_scores_changed':False,'clinical_validation':False,'catalogue_adoption':False}

