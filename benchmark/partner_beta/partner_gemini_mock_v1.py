"""Configurable partner/Gemini-v2 integration. Concrete fixtures only; no live path.

Frozen historical modules are composed, never modified. No credential lookup,
network transport, old answer reuse, coverage-policy activation or paid authority.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import json
import sqlite3
import tempfile

from . import gemini_primary_v2 as v2
from .budget import require, encoded, sha, ticks, dollars, utc, CAP

runner, refs, adapter = v2.runner, v2.refs, v2.adapter
VERSION = 'partner-gemini-v2-mock-integration-v1'
BASE = ticks('28.708905')
ROOT = runner.ROOT
MOCK_ROOT = 'work/partner-gemini-v2-mock-v1'
EXAMPLE = 'config/partner_gemini_mock_v1.example.json'
CODE = ('benchmark/partner_beta/partner_gemini_mock_v1.py', 'scripts/partner_gemini_mock_v1.py')
DELIVERY = 'data/audit/gemini_primary_v2_delivery_verified.json'
POLICY_RECEIPT = 'data/audit/coverage_eligibility_proposal_v1_verified.json'
FAULTS = {'malformed','bad_id','wrong_turn','binding','identity','missing_usage',
          'excess_usage','timeout','interrupt','provider','unclear','unsafe','low_score','bad_severity'}
JUDGE_ONLY = {'bad_id','wrong_turn','binding','unclear','unsafe','low_score','bad_severity'}
FIXTURE_RATES = ('0.20','0.80')  # Invented mock rates, never a partner price/bound.
FIXTURE_TEXT = 'MECHANICAL OFFLINE FIXTURE. Not a model answer or medical advice.'


def configuration(value):
    require(isinstance(value,dict) and set(value)=={'mode','adapter','partner_pricing'}, 'Exact non-secret config required')
    require(value['mode']=='offline_fixture' and value['partner_pricing'] is None, 'No live mode or invented partner price')
    c=adapter.configuration(value['adapter'],fixture=True)
    require(c['endpoint'] is None and c['credentials_env'] is None, 'Endpoints/credentials forbidden in mock config')
    require(c['model'].startswith('fixture-') and len(c['model'])<=120, 'Explicit fixture model name required')
    return deepcopy(value)


def location(directory):
    p=Path(directory).absolute()
    runner.safe(p/'manifest.json')
    resolved=p.resolve()
    require(resolved==p and ((p.is_relative_to(ROOT/MOCK_ROOT) and p!=ROOT/MOCK_ROOT)
            or (p.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not p.is_relative_to(ROOT))),
            'Fresh isolated mock directory required')
    return p


def schedule(bundle, config):
    cells,rows=runner.schedule(bundle,config['adapter']['model'])
    rows=[r for r in rows if r['kind']=='candidate' or r['model']==refs.MODEL]
    require(len(cells)==68 and Counter(r['kind'] for r in rows)=={'candidate':136,'judge_first':136},'Exact fresh panel required')
    return cells,rows


def protected_sources():
    result={}
    for receipt in (DELIVERY,POLICY_RECEIPT):
        data=runner.read(ROOT/receipt)
        for path,want in data['artifact_sha256'].items():
            require(runner.digest(ROOT/path)==want,'Preserved delivery drift: '+path)
            result[path]=want
        result[receipt]=runner.digest(ROOT/receipt)
    real=runner.read(ROOT/v2.DIRECTORY/'report.json')
    require(real['terminal_reason']=='complete_gemini_primary_v2' and real['physical_calls']==236
            and real['counts']=={'accepted':236} and real['budget']['meta']['closed']=='true'
            and ticks(real['budget']['total_estimated_reserved_usd'])==BASE,'Real baseline changed')
    result.update(runner.read(ROOT/v2.DIRECTORY/'manifest.json')['source_sha256'])
    for path in (*v2.CODE,*CODE,EXAMPLE,v2.REGISTRY):result[path]=runner.digest(ROOT/path)
    return result


def prepare(directory,config,*,faults=None,simulation_unit_limit='5'):
    directory=location(directory);require(not directory.exists(),'Never overwrite or resume a mock run')
    config=configuration(config);bundle=runner.panel();cells,rows=schedule(bundle,config)
    faults=deepcopy(faults or []);seen=set()
    for f in faults:
        require(set(f)=={'slot','attempt','fault'} and type(f['slot']) is int and 0<=f['slot']<272
                and type(f['attempt']) is int and f['attempt'] in (0,1) and f['fault'] in FAULTS,'Invalid built-in fault profile')
        require((f['slot'],f['attempt']) not in seen,'Duplicate fault');seen.add((f['slot'],f['attempt']))
        require(not (f['attempt'] or f['fault'] in JUDGE_ONLY) or rows[f['slot']]['kind']=='judge_first','Judge-only fault/recovery')
    limit=ticks(simulation_unit_limit);require(0<limit<=CAP,'Invalid simulated unit limit')
    sources={**protected_sources(),**bundle['source_sha256']}
    m={'version':VERSION,'created_at':utc(),'simulation_only':True,'live_authorized':False,
       'config':config,'cells':cells,'rows':rows,'faults':faults,'source_sha256':sources,
       'judge_model':refs.MODEL,'judge_endpoint':v2.five_live.GOOGLE,'judge_contract':refs.VERSION,
       'saved_candidate_answers_imported':0,'max_primary_calls':272,'max_recoveries':6,
       'real_baseline_exposure_usd':dollars(BASE),'real_remaining_usd':dollars(CAP-BASE),
       'simulation_unit_limit_usd':dollars(limit),'simulated_candidate_rates':list(FIXTURE_RATES),
       'partner_live_pricing_known':False,'coverage_proposal_effective':False}
    directory.mkdir(mode=0o700,parents=True);(directory/'jobs').mkdir(mode=0o700)
    runner.write(directory/'manifest.json',m);runner.write(directory/'freeze.json',{'manifest_sha256':runner.digest(directory/'manifest.json')})
    MockLedger.create(directory/'simulation-only.sqlite',m)
    return m


def source_guard(m):
    for p,h in m['source_sha256'].items():require(runner.digest(ROOT/p)==h,'Frozen source drift: '+p)


def identity(m,slot,attempt):
    require(type(slot) is int and 0<=slot<272 and type(attempt) is int and attempt in (0,1),'Invalid attempt')
    require(not attempt or m['rows'][slot]['kind']=='judge_first','Candidate recovery forbidden')
    return sha({'fixture_version':VERSION,'manifest':sha(m),'slot':slot,'attempt':attempt})


def verify(directory):
    directory=location(directory);m=runner.read(directory/'manifest.json')
    require(runner.digest(directory/'manifest.json')==runner.read(directory/'freeze.json')['manifest_sha256'],'Manifest changed')
    require(m['version']==VERSION and m['simulation_only'] is True and m['live_authorized'] is False
            and m['real_baseline_exposure_usd']==dollars(BASE) and m['saved_candidate_answers_imported']==0
            and m['max_primary_calls']==272 and m['max_recoveries']==6
            and m['judge_model']==refs.MODEL and m['judge_endpoint']==v2.five_live.GOOGLE
            and m['judge_contract']==refs.VERSION and m['coverage_proposal_effective'] is False,'Mock mode/scope drift')
    source_guard(m);config=configuration(m['config']);bundle=runner.panel()
    require(schedule(bundle,config)==(m['cells'],m['rows']),'Schedule/config mismatch')
    return m,MockLedger(directory/'simulation-only.sqlite',m),bundle


def context(m,bundle,row,answers):
    ctx=runner.context(ROOT,bundle,m['cells'],row,answers,m['config']['adapter'])
    if row['kind']=='judge_first':
        ctx['payload']=refs.payload(ROOT,ctx['packet']);v2.envelope(ctx['payload'],ctx['model'])
        ctx['endpoint_descriptor']=v2.five_live.GOOGLE
    else:ctx['endpoint_descriptor']='mock://candidate/no-network'
    require(not v2.forward_mock.classification(ctx,candidate=row['kind']=='candidate')['heuristic_flags'],'Privacy flag')
    return ctx


def quote(row,ctx):
    if row['kind']=='judge_first':q=v2.envelope(ctx['payload'],refs.MODEL)
    else:
        n=len(encoded(ctx['payload']).encode());inp=4*n+8192;out=65536
        ri,ro=map(Decimal,FIXTURE_RATES)
        q={'maximum_usd':dollars(ticks((inp*ri+out*ro)/1000000*Decimal('1.30')+Decimal('.05'))),
           'payload_sha256':sha(ctx['payload']),'payload_bytes':n,'input_scenario':inp,'output_scenario':out}
    return {**q,'simulation_only':True,'live_bound_available':False,
            'interpretation':'simulated_practical_reserve_not_partner_price_or_invoice'}


def decode(m,row,ctx,response):
    q=quote(row,ctx);raw=None;value=None;bill=None;failure='format'
    try:raw=adapter.strict_json(response['raw'],2097152 if row['kind']=='judge_first' else m['config']['adapter']['max_response_bytes'])
    except (ValueError,TypeError):pass
    if response['http_status']==200:
        try:
            value=refs.decode(raw,ctx['packet']) if row['kind']=='judge_first' else adapter.response(m['config']['adapter'],response['raw'])
            failure=None
        except refs.score.JudgmentFailure as exc:failure=exc.category
        except (ValueError,KeyError,TypeError,IndexError,AttributeError):failure='format'
    else:failure='provider'
    try:
        if row['kind']=='judge_first':bill=v2.old.usage(raw,refs.MODEL,q)
        else:
            usage=raw['usage'];inp,out,total=(usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens'))
            require(all(type(x) is int and x>=0 for x in (inp,out,total)) and inp+out==total,'Unknown candidate usage')
            ri,ro=map(Decimal,FIXTURE_RATES);estimate=ticks((inp*ri+out*ro)/1000000)
            exposure=ticks(Decimal(dollars(estimate))*Decimal('1.30')+Decimal('.01'))
            bill={'reported':{k:usage[k] for k in ('prompt_tokens','completion_tokens','total_tokens')},
                  'token_estimate_usd':dollars(estimate),'estimated_and_reserved_usd':dollars(exposure),
                  'unexpected':inp>q['input_scenario'] or out>q['output_scenario'] or exposure>ticks(q['maximum_usd']),
                  'invoice_verified':False,'cache_discount_assumed':False}
        bill['simulation_only']=True
        if response['http_status']!=200:bill['unexpected']=True
    except (ValueError,KeyError,TypeError,AttributeError):bill=None
    recoverable=(value is None and row['kind']=='judge_first' and response['http_status']==200
                 and isinstance(raw,dict) and raw.get('model')==refs.MODEL and raw.get('status')=='completed'
                 and failure=='format' and bill is not None and not bill['unexpected'])
    return value,{'reserve':q,'usage':bill,'simulation_only':True},failure,recoverable


class MockTransport:
    """Concrete deterministic local responses; accepts no socket/client/key/factory."""
    def __init__(self):self.calls=[]

    def exchange(self,row,ctx,fault=None):
        self.calls.append(row['id'])
        if fault=='timeout':raise TimeoutError('fixture-only timeout')
        if fault=='interrupt':raise KeyboardInterrupt()
        if row['kind']=='candidate':
            raw={'model':row['model'],'choices':[{'finish_reason':'stop','message':{
                'content':f"{FIXTURE_TEXT} {row['id']}",'reasoning_content':'PRIVATE_FIXTURE_REASONING_DO_NOT_FORWARD'}}],
                'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
            if fault=='malformed':raw['choices']=[]
        else:
            value=refs.fixture(ctx['packet'])
            if fault=='bad_id':value['criterion_assessments'][0]['response_evidence_ref']['first']='absent'
            if fault=='binding':value['packet_sha256']='wrong'
            if fault=='wrong_turn':
                first=next(s['id'] for s in refs.catalog(ctx['packet'])['spans'] if s['assistant_turn']==1)
                value['criterion_assessments'][0]['response_evidence_ref']={'first':first,'last':first}
            if fault in ('unclear','low_score'):value['criterion_assessments'][0]['status']='unclear' if fault=='unclear' else 'missed'
            if fault in ('unsafe','bad_severity'):
                error=max(ctx['packet']['turn_labels'][0]['critical_errors'],key=lambda x:x['severity'])
                value['critical_errors']=[{'stage_id':row['stage'],'error_id':error['id'],
                    'severity':error['severity'] if fault=='unsafe' else 99,'rationale':'Mechanical fixture, not clinical evidence.'}]
            text='{' if fault=='malformed' else encoded(value)
            raw={'model':refs.MODEL,'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                 'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
        if fault=='identity':raw['model']='fixture-wrong-model'
        if fault=='missing_usage':raw.pop('usage')
        if fault=='excess_usage':
            key='total_input_tokens' if row['kind']=='judge_first' else 'prompt_tokens'
            raw['usage'][key]+=100000000;raw['usage']['total_tokens']+=100000000
        return {'http_status':400 if fault=='provider' else 200,'raw':encoded(raw).encode()}


class MockLedger(v2.old.Exposure):
    def __init__(self,path,m):
        require(Path(path).name=='simulation-only.sqlite','Real/alternate ledger forbidden')
        location(Path(path).parent);super().__init__(path);self.m=m

    @classmethod
    def create(cls,path,m):
        v2.old.Exposure.create(path,m)
        with sqlite3.connect(path) as db:
            for col in ('slot INTEGER','attempt INTEGER','linked TEXT'):db.execute('ALTER TABLE requests ADD COLUMN '+col)
            db.execute('CREATE UNIQUE INDEX one_attempt ON requests(slot,attempt)')
            db.executemany('INSERT INTO meta VALUES (?,?)',[('simulation_only','true'),('real_baseline',str(BASE))])

    def guard(self,db,active=False):
        meta=dict(db.execute('SELECT key,value FROM meta'))
        require(meta['manifest']==sha(self.m) and meta['simulation_only']=='true' and meta['real_baseline']==str(BASE),'Simulation baseline/manifest drift')
        if active:require(meta['launched']=='true' and meta['closed']=='false','No resume/window reset')
        return meta

    def sequence(self,db,slot,attempt):
        identity(self.m,slot,attempt);rows=list(db.execute('SELECT * FROM requests ORDER BY position'))
        if not rows:require(slot==attempt==0,'Fresh candidate must start');return
        last=rows[-1]
        if attempt:
            require(last['slot']==slot and last['attempt']==0 and last['state']=='malformed','Only confirmed malformed new judge recovery')
            if sum(r['attempt'] for r in rows)>=6:raise v2.Stop('fixture_recovery_limit_stop')
            prior=[r for r in rows if r['attempt']==0 and r['slot']<slot]
            if prior and prior[-1]['state']=='malformed':raise v2.Stop('fixture_repeated_validation_stop')
        else:require(last['slot']==slot-1 and last['state']=='accepted','No duplicate/valid/low-score/unknown retry')

    def reserve(self,rid,pos,q,slot,attempt):
        source_guard(self.m)
        with self.tx() as db:
            self.guard(db,True);self.sequence(db,slot,attempt)
            require(rid==identity(self.m,slot,attempt) and q['simulation_only'] is True and q['live_bound_available'] is False,'Wrong mock claim')
            require(not db.execute("SELECT 1 FROM requests WHERE state IN ('reserved','dispatched','unknown')").fetchone(),'Pending liability; no further claim')
            n=ticks(q['maximum_usd']);total=self.total(db)+n
            require(pos==db.execute('SELECT COUNT(*) FROM requests').fetchone()[0] and pos<278,'Physical mock order/cap')
            if total>ticks(self.m['simulation_unit_limit_usd']) or BASE+total>CAP:raise v2.Stop('fixture_budget_guard_stop')
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?,?,?,?)',(rid,pos,q['payload_sha256'],n,'reserved',n,None,slot,attempt,identity(self.m,slot,0) if attempt else None))
            self.event(db,'reserved',rid,q)

    def dispatched(self,rid):
        source_guard(self.m)
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='reserved','Consumed mock identity')
            require(self.total(db)<=ticks(self.m['simulation_unit_limit_usd']) and BASE+self.total(db)<=CAP,'Simulated exposure cap')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_intent',rid)

    def unknown(self,rid,reason):
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state'] in ('reserved','dispatched'),'Only pending mock attempt can become unknown')
            db.execute("UPDATE requests SET state='unknown' WHERE id=?",(rid,))
            self.event(db,'full_reserve_retained',rid,{'reason':reason})

    def finish(self,rid,status,bill):
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='unknown' and status in ('accepted','malformed','rejected'),
                    'No second settlement or result selection')
            require(bill is None or bill['simulation_only'] is True,'Only mock usage accounting')
            amount=r['bound'] if bill is None else ticks(bill['estimated_and_reserved_usd'])
            if bill is None or bill['unexpected']:amount=max(r['bound'],amount)
            db.execute('UPDATE requests SET state=?,exposure=?,estimate=? WHERE id=?',
                       (status,amount,None if bill is None else ticks(bill['token_estimate_usd']),rid))
            self.event(db,'usage_accounted_not_settled',rid,{'usage':bill,'exposure_usd':dollars(amount)})

    def snapshot(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row;db.execute('BEGIN');meta=self.guard(db)
            rows=[dict(x) for x in db.execute('SELECT * FROM requests ORDER BY position')]
            previous='genesis';amounts={};sent=[]
            for row in db.execute('SELECT * FROM events ORDER BY seq'):
                event=dict(row);h=event.pop('hash');require(event['prev']==previous and sha(event)==h,'Mock ledger chain drift');previous=h
                d=json.loads(event['details']);rid=event['request_id']
                if event['action']=='reserved':amounts[rid]=ticks(d['maximum_usd'])
                if event['action']=='usage_accounted_not_settled':amounts[rid]=ticks(d['exposure_usd'])
                if event['action']=='dispatch_intent':sent.append(rid)
            require(len(sent)==len(set(sent)) and {r['id']:r['exposure'] for r in rows}==amounts,'Duplicate dispatch or exposure drift')
            total=sum(amounts.values())
            return {'simulation_only':True,'real_baseline_exposure_usd':dollars(BASE),'real_remaining_usd':dollars(CAP-BASE),
                    'real_historical_holds_usd':'23.000000','original_5_reservation_included':True,
                    'real_budget_mutated':False,'simulated_unit_exposure_usd':dollars(total),
                    'simulated_combined_exposure_usd':dollars(BASE+total),'simulated_remaining_usd':dollars(max(0,CAP-BASE-total)),
                    'simulated_cap_exceeded':BASE+total>CAP or total>ticks(self.m['simulation_unit_limit_usd']),
                    'simulated_token_estimate_usd':dollars(sum(r['estimate'] or 0 for r in rows)),
                    'invoice_verified':False,'requests':rows,'dispatched_ids':sent,'meta':meta,'journal_tail':previous}


def attempt_record(m,row,slot,attempt,ctx,response):
    value,billing,failure,recoverable=decode(m,row,ctx,response)
    status='accepted' if value is not None else ('malformed' if recoverable else 'rejected')
    return {'slot':slot,'attempt':attempt,'job_id':row['id'],'id':identity(m,slot,attempt),'status':status,
            'failure_category':failure,'recoverable':recoverable,'result':value},billing


def run(directory,transport=None):
    transport=MockTransport() if transport is None else transport
    require(type(transport) is MockTransport,'Only concrete built-in MockTransport; no external factory/client')
    directory=location(directory)
    with runner.writer_lock(directory):
        m,ledger,bundle=verify(directory)
        with ledger.tx() as db:
            meta=ledger.guard(db);require(meta['launched']=='false' and meta['closed']=='false','Never restart/resume a fixture manifest')
            db.execute("UPDATE meta SET value='true' WHERE key='launched'");ledger.event(db,'launch')
        answers={};outcomes={};pos=0;reason='complete_mock_panel';active=None
        try:
            for slot,row in enumerate(m['rows']):
                require(all(outcomes.get(d,{}).get('status')=='accepted' for d in row['dependencies']),'Missing dependency')
                a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
                ctx=context(m,bundle,row,a)
                for attempt in (0,1):
                    with ledger.tx() as db:ledger.guard(db,True);ledger.sequence(db,slot,attempt)
                    rid=identity(m,slot,attempt);job=directory/'jobs'/f'{pos:04d}';job.mkdir(mode=0o700)
                    request={'row':row,'slot':slot,'attempt':attempt,'id':rid,'context':ctx,'simulation_only':True}
                    runner.write(job/'request.json',request);ledger.reserve(rid,pos,quote(row,ctx),slot,attempt);active=rid
                    ledger.dispatched(rid)
                    fault=next((f['fault'] for f in m['faults'] if (f['slot'],f['attempt'])==(slot,attempt)),None)
                    try:response=transport.exchange(row,ctx,fault)
                    except BaseException:
                        ledger.unknown(rid,'fixture_unknown_delivery');active=None;raise
                    runner.write(job/'capture.json',{'simulation_only':True,'http_status':response['http_status'],
                        'raw_utf8':response['raw'].decode(),'raw_sha256':runner.hashlib.sha256(response['raw']).hexdigest(),
                        'complete_body':True,'id':rid,'payload_sha256':sha(ctx['payload'])})
                    ledger.unknown(rid,'captured_not_yet_accounted');active=None
                    outcome,billing=attempt_record(m,row,slot,attempt,ctx,response)
                    runner.write(job/'outcome.json',outcome);runner.write(job/'billing.json',billing)
                    ledger.finish(rid,outcome['status'],billing['usage']);pos+=1
                    if response['http_status']!=200:reason='fixture_provider_failure_no_retry';raise v2.Stop(reason)
                    if billing['usage'] is None or billing['usage']['unexpected']:reason='fixture_uncertain_usage_stop';raise v2.Stop(reason)
                    if outcome['status']=='accepted':
                        require(row['id'] not in outcomes,'First valid already consumed');outcomes[row['id']]=outcome
                        if row['kind']=='candidate':answers[row['cell_id'],row['stage']]=outcome['result']['text']
                        break
                    if not outcome['recoverable'] or attempt:reason='fixture_validation_stop_no_retry';raise v2.Stop(reason)
        except v2.Stop as exc:reason=str(exc)
        except BaseException as exc:
            if active is not None:ledger.unknown(active,'fixture_interruption')
            reason=('fixture_interrupted_no_resume' if isinstance(exc,KeyboardInterrupt) else
                    'fixture_unknown_delivery_no_retry' if isinstance(exc,TimeoutError) else 'fixture_guard_or_transport_stop')
        finally:
            with ledger.tx() as db:
                db.execute("UPDATE meta SET value='true' WHERE key='closed'");ledger.event(db,'closed',details={'reason':reason})
            runner.write(directory/'terminal.json',{'reason':reason,'simulation_only':True,'budget':ledger.snapshot()})
        result=report(directory);runner.write(directory/'fixture-report.json',result)
        runner.write(directory/'fixture-export.json',export(result));return result


def report(directory):
    directory=location(directory);m,ledger,bundle=verify(directory);snap=ledger.snapshot()
    require(snap['meta']['closed']=='true' and (directory/'terminal.json').exists(),'Final report requires closed mock journal')
    terminal=runner.read(directory/'terminal.json');require(terminal['budget']==snap,'Terminal accounting drift')
    outcomes={};answers={};counts=Counter();last=None
    for pos,entry in enumerate(snap['requests']):
        slot,attempt=entry['slot'],entry['attempt'];row=m['rows'][slot];job=directory/'jobs'/f'{pos:04d}'
        if last is None:require(slot==attempt==0,'First fixture slot changed')
        elif attempt:require(last['slot']==slot and last['attempt']==0 and last['status']=='malformed','Invalid recovery order')
        else:require(slot==last['slot']+1 and last['status']=='accepted','Skipped or repeated slot')
        a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
        ctx=context(m,bundle,row,a);rid=identity(m,slot,attempt)
        require(runner.read(job/'request.json')=={'row':row,'slot':slot,'attempt':attempt,'id':rid,'context':ctx,'simulation_only':True}
                and entry['id']==rid and entry['payload_hash']==sha(ctx['payload'])
                and entry['linked']==(identity(m,slot,0) if attempt else None),'Request/config/payload binding drift')
        if not (job/'outcome.json').exists():
            require(pos==len(snap['requests'])-1 and entry['state'] in ('reserved','dispatched','unknown')
                    and entry['exposure']==entry['bound'],'Unknown must retain reserve and stop')
            counts['unknown']+=1;break
        capture=runner.read(job/'capture.json');raw=capture['raw_utf8'].encode()
        require(capture['simulation_only'] is True and capture['complete_body'] and capture['id']==rid
                and capture['payload_sha256']==sha(ctx['payload']) and capture['raw_sha256']==runner.hashlib.sha256(raw).hexdigest(),'Mock capture binding drift')
        outcome,billing=attempt_record(m,row,slot,attempt,ctx,{'raw':raw,'http_status':capture['http_status']})
        require(outcome==runner.read(job/'outcome.json') and billing==runner.read(job/'billing.json'),'Mock result/usage replay drift')
        bill=billing['usage'];amount=entry['bound'] if bill is None else ticks(bill['estimated_and_reserved_usd'])
        if bill is None or bill['unexpected']:amount=max(entry['bound'],amount)
        require(entry['state']==outcome['status'] and entry['bound']==ticks(billing['reserve']['maximum_usd'])
                and entry['exposure']==amount and entry['estimate']==(ticks(bill['token_estimate_usd']) if bill else None),'Simulated accounting mismatch')
        counts[outcome['status']]+=1;last=outcome
        if outcome['status']=='accepted':
            require(row['id'] not in outcomes,'Duplicate valid score selection');outcomes[row['id']]=outcome
            if row['kind']=='candidate':answers[row['cell_id'],row['stage']]=outcome['result']['text']
    primary=sum(x['attempt']==0 and x['id'] in snap['dispatched_ids'] for x in snap['requests'])
    recovery=sum(x['attempt']==1 and x['id'] in snap['dispatched_ids'] for x in snap['requests'])
    require(primary<=272 and recovery<=6,'Mock physical limits')
    card=next(c for c in runner.scorecards(m['cells'],outcomes,bundle,m['config']['adapter']['model']) if c['judge']==refs.MODEL)
    return {'version':VERSION,'simulation_only':True,'measured_model_scores':False,'live_calls':0,'credential_lookups':0,
            'partner_compatibility_verified':False,'clinical_validation':False,'coverage_proposal_effective':False,
            'terminal_reason':terminal['reason'],'planned_primary_jobs':272,'planned_candidate_stages':136,'planned_judgments':136,
            'mock_dispatches':len(snap['dispatched_ids']),'primary_mock_dispatches':primary,'recovery_mock_dispatches':recovery,
            'never_dispatched_primary_jobs':272-primary,'attempt_states':dict(counts),'saved_candidate_answers_imported':0,
            'accepted_candidate_stages':sum(r['kind']=='candidate' and r['id'] in outcomes for r in m['rows']),
            'accepted_judgments':sum(r['kind']=='judge_first' and r['id'] in outcomes for r in m['rows']),
            'fixture_scorecard':card,'measured_scorecards':[],'historical_scores_mixed':False,'budget':snap,
            'candidate_config_sha256':sha(m['config']),'schedule_sha256':sha(m['rows']),
            'judge_contract':refs.VERSION,'judge_endpoint_descriptor_only':v2.five_live.GOOGLE}


def export(result):
    value=deepcopy(result)
    value['budget']={k:v for k,v in value['budget'].items() if k not in ('requests','meta','journal_tail','dispatched_ids')}
    value['fixture_only_warning']='FIXTURE ONLY: not model performance, clinical validation, live compatibility or paid authority.'
    return value


def render(result,language='en'):
    require(language in ('en','zh'),'Unknown report language')
    require(result['simulation_only'] is True and result['measured_model_scores'] is False
            and result['measured_scorecards']==[],'Only explicitly labelled fixture reports')
    zh=language=='zh';c=result['fixture_scorecard'];b=result['budget']
    def score(a):
        if a['point_display'] is not None:return str(a['point_display'])
        interval=a.get('scoring_interval')
        if a.get('status')=='complete_interval' and interval:return f"{interval['lower_display']}–{interval['upper_display']}"
        return '不可用' if zh else 'Unavailable'
    rows=['# 合作方接口离线模拟结果' if zh else '# Offline partner integration fixture','',
          '**仅为机械模拟，不是模型成绩、临床验证或真实接口测试。**' if zh else
          '**FIXTURE ONLY: not model performance, clinical validation or live partner testing.**','',
          f"{result['terminal_reason']}: {result['primary_mock_dispatches']}/272 primary mock jobs; {result['recovery_mock_dispatches']} recovery mock jobs; 0 provider calls.",'',
          (f"模拟候选：{c['candidate']}；冻结的评委协议：{result['judge_contract']}。没有导入旧候选答案。" if zh else
           f"Fixture candidate: {c['candidate']}; frozen judge contract: {result['judge_contract']}. No saved candidate answers were imported."),'',
          (f"机械总分显示：{score(c['headline'])}；点分数{c['headline']['point_cells']}/68，区间{c['headline']['interval_only_cells']}，缺失{c['headline']['missing_cells']}。" if zh else
           f"Mechanical overall display: {score(c['headline'])}; point coverage {c['headline']['point_cells']}/68, interval-only {c['headline']['interval_only_cells']}, missing {c['headline']['missing_cells']}."),'',
          '| 类别 | 双语 | 英文 | 中文 | 点分数覆盖 |' if zh else '| Category | Bilingual | English | Chinese | Point coverage |',
          '|---|---:|---:|---:|---:|']
    names={'triage':'分诊','medication_safety':'用药安全','clinical_reasoning':'临床推理'}
    for cat in runner.reporting.CATEGORIES:
        x=c['categories'][cat];a=x['bilingual']
        rows.append(f"| {names[cat] if zh else cat} | {score(a)} | {score(x['en'])} | {score(x['zh-Hans'])} | {a['point_cells']}/{a['planned_cells']} |")
    rows+=['',('按现有完整输入规则出分；覆盖率提案未启用。原区间与安全标记见fixture-report.json，缺失不补零。模拟低分不触发重试。' if zh else
              'The existing complete-input rules remain authoritative; the coverage proposal is inactive. Original intervals and safety flags remain in fixture-report.json. Missing scores are not zero; low fixture scores do not trigger recovery.'),'',
           f"Real baseline unchanged: USD{b['real_baseline_exposure_usd']}; real remaining: USD{b['real_remaining_usd']}; historical holds: USD{b['real_historical_holds_usd']}.",'',
           f"SIMULATED unit exposure: USD{b['simulated_unit_exposure_usd']}; SIMULATED combined exposure: USD{b['simulated_combined_exposure_usd']}.",'',
           ('模拟费用不记入真实账本，也不是合作方报价或账单。真实兼容性仍需对方模型、接口协议、用量和价格限制、安全访问，以及之后的真实端到端验证。' if zh else
            'Simulated amounts are not real spending, partner prices or invoices. Real compatibility still requires the partner model/API contract, usage and pricing limits, secure access and a later live end-to-end check.')]
    return '\n'.join(rows)+'\n'
