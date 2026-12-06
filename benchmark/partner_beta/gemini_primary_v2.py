"""One frozen Gemini-primary version, six-slot pilot then conditional completion.

Additive histories, atomic pre-send reservations, first-valid linked recovery.
No candidate retry, uncertain retry, score selection, resume or automatic successor.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import json
import sqlite3
import tempfile

from . import coverage_v3 as ancestor, gemini_primary_refs_v2 as refs
from . import runner, adapter, live, transport, five_live, forward_mock
from .budget import require, encoded, sha, ticks, dollars, utc, CAP
from benchmark.local_settings import read_setting

old = ancestor.old
VERSION = 'gemini-primary-v2'
DIRECTORY = 'work/partner-beta-gemini-v2/run-001'
REGISTRY = 'work/partner-beta-gemini-v2/spending.sqlite'
AUTHORITY = 'data/audit/gemini_primary_v2_authority.json'
EVIDENCE = 'data/audit/gemini_primary_v2_evidence.json'
READY = 'data/audit/gemini_primary_v2_ready.json'
CLOSEOUT = 'data/audit/partner_beta_coverage_closeout_v3.json'
BASE, VERSION_CAP, PILOT_CAP = ticks('24.571483'), ticks('5'), ticks('1')
CODE = ('benchmark/partner_beta/gemini_primary_v2.py',
        'benchmark/partner_beta/gemini_primary_refs_v2.py', 'scripts/gemini_primary_v2.py')


def policy(root, current=False):
    p, e = runner.read(root/AUTHORITY), runner.read(root/EVIDENCE)
    require(p['owner_message_id'] == 'Sentinel_e0f489ed4adc81918b24ec8e2563fcbf'
            and p['base_exposure_usd'] == dollars(BASE) and p['aggregate_cap_usd'] == '50.000000'
            and p['version_cap_usd'] == '5.000000' and p['pilot_cap_usd'] == '1.000000'
            and p['max_primary_calls'] == 236 and p['max_recovery_calls'] == 6
            and p['max_total_calls'] == 242 and p['maximum_duration_seconds'] == 21600,
            'Version authority mismatch')
    require(e['schema_support_established'] and e['pinned_endpoint'] == five_live.GOOGLE
            and e['pinned_model'] == refs.MODEL and e['rates_usd_per_million'] == {
                refs.MODEL:['0.75','3.75'],'MiniMax-M3.1-Flash':['0.15','0.60']}, 'Schema/price evidence mismatch')
    if current:
        require(datetime.fromisoformat(e['observed_at']) <= datetime.now(timezone.utc)
                < min(datetime.fromisoformat(e['valid_until']),datetime.fromisoformat(p['deadline'])),
                'Evidence or authority expired')
    return p, e


def inventory(root=runner.ROOT):
    closeout = runner.read(root/CLOSEOUT)
    for p, h in closeout['artifact_sha256'].items(): require(runner.digest(root/p) == h, 'Ancestor changed: '+p)
    r = ancestor.report(root)
    require(r == runner.read(root/ancestor.DIRECTORY/'report.json') and r['budget']['meta']['closed'] == 'true'
            and ticks(r['budget']['total_estimated_reserved_usd']) == BASE, 'Unclosed or changed budget')
    original, outcomes, banned, _ = ancestor.prior(root)
    banned = set(banned)
    for i in range(48):
        o = runner.read(root/ancestor.DIRECTORY/f'jobs/{i:04d}/outcome.json')
        require(o['job_id'] not in outcomes, 'Duplicate inherited result')
        outcomes[o['job_id']] = o; banned.add(o['logical_id'])
    saved = {x['id']: outcomes[x['id']] for x in original['rows'] if x['kind'] == 'candidate' and x['id'] in outcomes}
    require(len(saved) == 36 and all(o['status'] == 'accepted' for o in saved.values()), 'Saved inventory differs')
    rows = [x for x in original['rows'] if (x['kind'] == 'candidate' and x['id'] not in outcomes)
            or (x['kind'] == 'judge_first' and x['model'] == refs.MODEL)]
    require(Counter(x['kind'] for x in rows) == {'candidate':100,'judge_first':136}, 'Scope inventory differs')
    pilot = []
    # First saved family per category, English initial / Chinese update. No score-based choice.
    bundle = runner.panel(root)
    for cat in ('medication_safety','clinical_reasoning','triage'):
        for lang, stage in (('en','initial'),('zh-Hans','update')):
            eligible = [x for x in rows if x['kind'] == 'judge_first' and x['stage'] == stage
                        and original['cells'][x['cell_id']]['language'] == lang
                        and bundle['catalog'][original['cells'][x['cell_id']]['family_id']]['category'] == cat
                        and all(d in saved for d in x['dependencies'])]
            require(eligible, 'No saved pilot answer')
            pilot.append(eligible[0])
    selected = {r['id'] for r in pilot}
    rows = pilot + [r for r in rows if r['id'] not in selected]
    require(len(selected) == 6 and len(rows) == 236, 'Pilot selection duplicate')
    return original, rows, saved, sorted(banned), r


def identity(m, slot, attempt):
    row = m['rows'][slot]
    if row['kind'] == 'candidate':
        require(attempt == 0, 'Candidate recovery forbidden')
        return sha({'run_manifest':m['original_manifest_sha256'],'job_id':row['id']})
    require(attempt in (0,1), 'Only one recovery per judge')
    return sha({'protocol':VERSION,'manifest':sha(m),'job_id':row['id'],'validation_attempt':attempt})


def registry_path(root, directory, m):
    return directory.parent/'spending.sqlite' if m['fixture_only'] else root/REGISTRY


def prepare(root=runner.ROOT, directory=None, fixture=False):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve()
    require((fixture and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not fixture and root == runner.ROOT and directory == root/DIRECTORY), 'Wrong version location')
    require(not directory.exists(), 'Existing version cannot be replaced or resumed')
    policy(root, True); original, rows, saved, banned, prior = inventory(root)
    sources={**original['source_sha256'], **runner.read(root/CLOSEOUT)['artifact_sha256']}
    sources.update({p:runner.digest(root/p) for p in (*CODE,AUTHORITY,EVIDENCE,CLOSEOUT)})
    # Freeze the saved candidate captures and all prior new-version ancestors, not just summary counts.
    for rel in (ancestor.DIRECTORY,old.DIRECTORY,ancestor.capture_import.CAPTURE,
                'work/partner-beta-v1/reference-002-recovery-live-v1'):
        sources.update({str(p.relative_to(root)):runner.digest(p) for p in (root/rel).rglob('*') if p.is_file()})
    if not fixture:
        ready=runner.read(root/READY)
        require(ready['passed'] and ready['paid_calls']==0 and ready['tests_passed']>=25, 'Offline verification required')
        for p,h in ready['source_sha256'].items(): require(runner.digest(root/p)==h,'Readiness drift')
        sources.update(ready['source_sha256']);sources[READY]=runner.digest(root/READY)
    m={'version':VERSION,'created_at':utc(),'fixture_only':fixture,'source_sha256':sources,
       'original_manifest_sha256':ancestor.capture_import.MANIFEST_HASH,'candidate':original['candidate'],
       'cells':original['cells'],'rows':rows,'saved_candidates':saved,'saved_candidate_inventory_sha256':sha(saved),
       'prior_banned_ids':banned,'base_exposure_usd':dollars(BASE),'max_primary_calls':236,'max_recoveries':6,
       'pilot_ids':[x['id'] for x in rows[:6]],'prior_judge_scores_not_imported':True,
       'original_planned_families':34,'original_planned_language_cells':68,'original_planned_stage_judgments':136}
    require(not registry_path(root,directory,m).exists(), 'Aggregate version registry already exists')
    require(not any(identity(m,i,0) in banned for i,row in enumerate(rows) if row['kind']=='candidate'), 'Candidate already consumed')
    directory.mkdir(mode=0o700,parents=True);(directory/'jobs').mkdir(mode=0o700)
    runner.write(directory/'manifest.json',m);runner.write(directory/'freeze.json',{'manifest_sha256':runner.digest(directory/'manifest.json')})
    Registry.create(registry_path(root,directory,m),m)
    return {'prepared':True,'paid_calls':0,'saved_answers':36,'new_candidates':100,'new_judgments':136,'pilot_slots':6}


def source_guard(root,m):
    for p,h in m['source_sha256'].items(): require(runner.digest(root/p)==h,'Frozen source or ancestor drift: '+p)
    require(sha(m['saved_candidates'])==m['saved_candidate_inventory_sha256'],'Saved answer drift')


class Registry(old.Exposure):
    def __init__(self,path,root,m,directory):
        require(Path(path)==registry_path(root,directory,m),'Alternate aggregate registry forbidden')
        super().__init__(path);self.root,self.m,self.directory=root,m,directory

    @classmethod
    def create(cls,path,m):
        old.Exposure.create(path,m)
        with sqlite3.connect(path) as db:
            for definition in ('slot INTEGER','attempt INTEGER','phase TEXT','linked TEXT'):
                db.execute('ALTER TABLE requests ADD COLUMN '+definition)
            db.execute('CREATE UNIQUE INDEX one_attempt ON requests(slot,attempt)')
            db.execute('CREATE TABLE prior_claims(id TEXT PRIMARY KEY)')
            db.executemany('INSERT INTO prior_claims VALUES (?)',[(x,) for x in m['prior_banned_ids']])
            db.executemany('INSERT INTO meta VALUES (?,?)',[('base_exposure',str(BASE)),('pilot_passed','false')])

    def guard(self,db,active=False):
        source_guard(self.root,self.m)
        meta={x['key']:x['value'] for x in db.execute('SELECT * FROM meta')}
        require(meta['manifest']==sha(self.m) and meta['base_exposure']==str(BASE),'Aggregate base/manifest drift')
        require(sorted(x[0] for x in db.execute('SELECT id FROM prior_claims'))==self.m['prior_banned_ids'],'Prior identity omitted')
        if active:
            require(meta['launched']=='true' and meta['closed']=='false','Not active; no resume')
            p,e=policy(self.root,True);a=runner.read(self.directory/'admission.json')
            deadline=min(datetime.fromisoformat(a['at'])+timedelta(seconds=p['maximum_duration_seconds']),
                         datetime.fromisoformat(e['valid_until']),datetime.fromisoformat(p['deadline']))
            require(a['deadline']==deadline.isoformat() and datetime.now(timezone.utc)+timedelta(seconds=240)<deadline,'Deadline risk')
        return meta

    def reserve(self,rid,pos,q,slot,attempt):
        with self.tx() as db:
            meta=self.guard(db,True);self.validate_sequence(db,slot,attempt)
            require(rid==identity(self.m,slot,attempt) and not db.execute('SELECT 1 FROM prior_claims WHERE id=?',(rid,)).fetchone(),'Consumed/wrong identity')
            require(not db.execute("SELECT 1 FROM requests WHERE state IN ('reserved','dispatched','unknown')").fetchone(),'Uncertain prior delivery')
            count=db.execute('SELECT COUNT(*) FROM requests').fetchone()[0]
            require(pos==count and count<242,'Physical request limit/order')
            n=ticks(q['maximum_usd']);total=self.total(db)+n
            require(total<=VERSION_CAP and BASE+total<=CAP,'Version or project exposure limit')
            phase='pilot' if slot<6 else 'completion'
            pilot=db.execute("SELECT COALESCE(SUM(exposure),0) FROM requests WHERE phase='pilot'").fetchone()[0]
            require(phase!='pilot' or pilot+n<=PILOT_CAP,'Pilot exposure limit')
            require(phase=='pilot' or meta['pilot_passed']=='true','Pilot has not passed')
            linked=identity(self.m,slot,0) if attempt else None
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (rid,pos,q['payload_sha256'],n,'reserved',n,None,slot,attempt,phase,linked))
            self.event(db,'reserved',rid,{**q,'slot':slot,'attempt':attempt,'phase':phase,'linked':linked})

    def validate_sequence(self,db,slot,attempt):
        require(type(slot) is int and 0<=slot<236 and type(attempt) is int and attempt in (0,1),'Invalid slot/attempt')
        rows=list(db.execute('SELECT * FROM requests ORDER BY position'))
        if not rows:require(slot==0 and attempt==0,'Pilot must start first');return
        last=rows[-1]
        if attempt:
            require(self.m['rows'][slot]['kind']=='judge_first' and last['slot']==slot and last['attempt']==0
                    and last['state']=='malformed','Recovery only after delivered malformed judge')
            if sum(x['attempt'] for x in rows)>=6:raise Stop('global_recovery_limit')
            if slot<6 and sum(x['state']=='malformed' for x in rows)>1:raise Stop('repeated_pilot_validation_failure')
            prior=[x for x in rows if x['attempt']==0 and x['slot']<slot]
            if prior and prior[-1]['state']=='malformed':raise Stop('repeated_consecutive_validation_failure')
        else:require(last['slot']==slot-1 and last['state']=='accepted','Prior slot not accepted or duplicate first result')

    def dispatched(self,rid):
        with self.tx() as db:
            self.guard(db,True);r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='reserved' and rid==identity(self.m,r['slot'],r['attempt']),'Duplicate dispatch')
            require(self.total(db)<=VERSION_CAP and BASE+self.total(db)<=CAP,'Exposure cap')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_intent',rid)

    def pass_pilot(self):
        with self.tx() as db:
            meta=self.guard(db,True);rows=list(db.execute('SELECT * FROM requests'))
            require(meta['pilot_passed']=='false' and all(r['slot']<6 for r in rows)
                    and {r['slot'] for r in rows if r['state']=='accepted'}==set(range(6))
                    and sum(r['state']=='malformed' for r in rows)<=1 and self.total(db)<=PILOT_CAP,'Pilot failure')
            db.execute("UPDATE meta SET value='true' WHERE key='pilot_passed'");self.event(db,'pilot_passed')
        runner.write(self.directory/'pilot_passed.json',{'at':utc(),'accepted_slots':self.m['pilot_ids'],
                     'budget':self.snapshot(),'clinical_validation':False})

    def snapshot(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row;db.execute('BEGIN');meta=self.guard(db)
            rows=[dict(x) for x in db.execute('SELECT * FROM requests ORDER BY position')]
            prev='genesis';amounts={};events=0;passed=0;sent=[]
            for x in db.execute('SELECT * FROM events ORDER BY seq'):
                e=dict(x);h=e.pop('hash');require(e['prev']==prev and sha(e)==h,'Journal drift');prev=h
                d=json.loads(e['details']);rid=e['request_id']
                if e['action']=='reserved':amounts[rid]=ticks(d['maximum_usd'])
                if e['action']=='usage_accounted_not_settled':amounts[rid]=ticks(d['exposure_usd'])
                events+=e['action']=='dispatch_intent';passed+=e['action']=='pilot_passed'
                if e['action']=='dispatch_intent':sent.append(rid)
            require({x['id']:x['exposure'] for x in rows}==amounts,'Ledger/event exposure mismatch')
            require(passed==(1 if meta['pilot_passed']=='true' else 0),'Pilot state drift')
            total=sum(amounts.values());pilot=sum(r['exposure'] for r in rows if r['phase']=='pilot')
            require(len(sent)==len(set(sent)),'Duplicate dispatch intent')
            return {'requests':rows,'dispatches':events,'dispatched_ids':sent,'base_exposure_usd':dollars(BASE),'version_exposure_usd':dollars(total),
                    'pilot_exposure_usd':dollars(pilot),'total_estimated_reserved_usd':dollars(BASE+total),
                    'remaining_usd':dollars(max(0,CAP-BASE-total)),
                    'version_token_estimate_usd':dollars(sum(r['estimate'] or 0 for r in rows)),
                    'recoveries':sum(r['attempt'] for r in rows),'journal_tail':prev,'meta':meta,'invoice_verified':False}


def verify(root,directory):
    m=runner.read(directory/'manifest.json')
    require((m['fixture_only'] and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not m['fixture_only'] and root==runner.ROOT and directory==root/DIRECTORY),'Wrong version location')
    require(runner.digest(directory/'manifest.json')==runner.read(directory/'freeze.json')['manifest_sha256'],'Manifest drift')
    require(m['version']==VERSION and m['base_exposure_usd']==dollars(BASE) and len(m['rows'])==236
            and m['pilot_ids']==[r['id'] for r in m['rows'][:6]],'Protocol scope drift')
    reg=Registry(registry_path(root,directory,m),root,m,directory);reg.snapshot()
    return m,reg


def envelope(payload,model):
    five_live.validate_settings(payload,model)
    n=len(encoded(payload).encode());inp=4*n+8192;out=65536
    ri,ro=map(Decimal,old.RATES[model]);token=(inp*ri+out*ro)/1000000
    return {'maximum_usd':dollars(ticks(token*Decimal('1.30')+Decimal('0.05'))),'payload_sha256':sha(payload),
            'payload_bytes':n,'input_scenario':inp,'output_scenario':out,
            'interpretation':'conservative_payload_scenario_not_invoice_or_provider_billing_cap'}


def context(root,m,bundle,row,answers):
    ctx=runner.wire.context(root,bundle,m['cells'],row,answers)
    if row['kind']=='judge_first':ctx['payload']=refs.payload(root,ctx['packet'])
    envelope(ctx['payload'],ctx['model'])
    return ctx


class Attempt(transport.HTTPSAttempt):
    def __init__(self,reg,root,directory,m,pos,slot,attempt,ctx,*,factory=None):
        super().__init__(reg,connection_factory=factory)
        self.root,self.directory,self.m,self.pos,self.slot,self.attempt,self.ctx=root,directory,m,pos,slot,attempt,ctx

    def _reserve(self,rid,bucket,payload,profile,directory,credential,timeout,max_bytes):
        m,_=verify(self.root,self.directory);policy(self.root,True)
        require(m==self.m and m['fixture_only']==self.fixture and rid==identity(m,self.slot,self.attempt),'Identity/mode drift')
        require(payload==self.ctx['payload'] and timeout==240 and max_bytes==2097152,'Payload/transport changed')
        endpoint=five_live.GOOGLE if self.ctx['provider']=='gemini' else five_live.MINIMAX
        require(profile=={'endpoint':endpoint,'auth_style':'google_api_key' if self.ctx['provider']=='gemini' else 'bearer'},'Wrong provider route')
        require(isinstance(credential,str) and credential and credential.isascii() and not any(c.isspace() for c in credential),'Invalid credential')
        require(Path(directory)==self.directory/'jobs'/f'{self.pos:04d}'/'transport' and not Path(directory).exists(),'Capture exists/wrong path')
        require(not forward_mock.classification(self.ctx,candidate=m['rows'][self.slot]['kind']=='candidate')['heuristic_flags'],'Privacy flag')
        q=envelope(payload,self.ctx['model']);self.ledger.reserve(rid,self.pos,q,self.slot,self.attempt)
        return urlsplit(endpoint),q,Path(directory)


def decoded(row,ctx,result):
    raw=None;value=None;failure='format';q=envelope(ctx['payload'],ctx['model']);bill=None
    try:raw=adapter.strict_json(result['raw'],2097152)
    except (ValueError,TypeError):pass
    if result['http_status']==200:
        try:
            value=(refs.decode(raw,ctx['packet']) if row['kind']=='judge_first'
                   else runner.wire.workflow.decode_candidate(raw,ctx['provider'],ctx['model']))
            failure=None
        except refs.score.JudgmentFailure as exc:failure=exc.category
        except (ValueError,KeyError,TypeError,IndexError,AttributeError):failure='format'
    else:failure='provider'
    try:bill=old.usage(raw,ctx['model'],q)
    except (ValueError,KeyError,TypeError,AttributeError):pass
    if bill is not None and result['http_status']!=200:bill['unexpected']=True
    recoverable=(value is None and row['kind']=='judge_first' and result['http_status']==200
                 and isinstance(raw,dict) and raw.get('model')==refs.MODEL and raw.get('status')=='completed'
                 and failure=='format' and bill is not None and not bill['unexpected'])
    return value,{'usage':bill,'reserve':q,'invoice_verified':False},failure,recoverable


def initial_state(m):
    outcomes=deepcopy(m['saved_candidates']);answers={}
    for row in runner.read(runner.ROOT/ancestor.capture_import.REFERENCE/'manifest.json')['rows']:
        if row['id'] in outcomes:answers[row['cell_id'],row['stage']]=outcomes[row['id']]['result']['text']
    return outcomes,answers


class Stop(ValueError):pass


def run(root=runner.ROOT,directory=None,*,test_factory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve()
    with runner.writer_lock(directory):
        m,reg=verify(root,directory);p,e=policy(root,True)
        require(m['fixture_only']==(test_factory is not None),'Live/fixture mismatch')
        with reg.tx() as db:
            meta=reg.guard(db);require(meta['launched']=='false' and meta['closed']=='false','Already launched; no resume')
            db.execute("UPDATE meta SET value='true' WHERE key='launched'");reg.event(db,'launch')
        start=datetime.now(timezone.utc);deadline=min(start+timedelta(seconds=p['maximum_duration_seconds']),
                    datetime.fromisoformat(e['valid_until']),datetime.fromisoformat(p['deadline']))
        runner.write(directory/'admission.json',{'at':start.isoformat(),'deadline':deadline.isoformat(),
                     'base_exposure_usd':dollars(BASE),'pilot_cap_usd':'1.000000','version_cap_usd':'5.000000',
                     'maximum_primary_calls':236,'maximum_recoveries':6})
        print(encoded({'admitted':True,'at':start.isoformat(),'deadline':deadline.isoformat(),'max_calls':242}),flush=True)
        reason='complete_gemini_primary_v2';outcomes,answers=initial_state(m);pos=0
        try:
            bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
            for slot,row in enumerate(m['rows']):
                if slot==6:reg.pass_pilot();print(encoded({'pilot':'passed','budget':compact(reg.snapshot())}),flush=True)
                require(all(outcomes.get(d,{}).get('status')=='accepted' for d in row['dependencies']),'Dependency missing')
                a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
                ctx=context(root,m,bundle,row,a)
                require(not forward_mock.classification(ctx,candidate=row['kind']=='candidate')['heuristic_flags'],'Privacy flag')
                for attempt in (0,1):
                    # Preflight all frozen/budget/sequence rules before credential lookup and socket creation.
                    with reg.tx() as db:reg.guard(db,True);reg.validate_sequence(db,slot,attempt)
                    q=envelope(ctx['payload'],ctx['model']);snap=reg.snapshot()
                    if ticks(snap['version_exposure_usd'])+ticks(q['maximum_usd'])>VERSION_CAP:raise Stop('version_budget_admission_stop')
                    if slot<6 and ticks(snap['pilot_exposure_usd'])+ticks(q['maximum_usd'])>PILOT_CAP:raise Stop('pilot_budget_admission_stop')
                    key='OFFLINE_FIXTURE_NOT_A_KEY' if m['fixture_only'] else read_setting(root/'.env.local',
                        'GEMINI_API_KEY' if ctx['provider']=='gemini' else 'MINIMAX_API_KEY',secret=True)
                    job=directory/'jobs'/f'{pos:04d}';job.mkdir(mode=0o700);rid=identity(m,slot,attempt)
                    request={'row':row,'logical_id':rid,'slot':slot,'attempt':attempt,'context':ctx}
                    runner.write(job/'request.json',request)
                    route={'endpoint':five_live.GOOGLE if ctx['provider']=='gemini' else five_live.MINIMAX,
                           'auth_style':'google_api_key' if ctx['provider']=='gemini' else 'bearer'}
                    factory=test_factory(request,m) if test_factory else None
                    try:result=Attempt(reg,root,directory,m,pos,slot,attempt,ctx,factory=factory).exchange(rid,'reference',ctx['payload'],route,job/'transport',credential=key)
                    finally:key=None
                    value,billing,failure,recoverable=decoded(row,ctx,result);bill=billing['usage']
                    status='accepted' if value is not None else ('malformed' if recoverable else 'rejected')
                    out={'job_id':row['id'],'logical_id':rid,'slot':slot,'attempt':attempt,'status':status,
                         'result':value,'failure_category':failure,'recoverable':recoverable,'raw_sha256':runner.digest(job/'transport/raw.bin')}
                    runner.write(job/'billing.json',billing);runner.write(job/'outcome.json',out);reg.finish(rid,status,bill);pos+=1
                    print(encoded({'calls':pos,'slot':slot+1,'attempt':attempt,'status':status,'budget':compact(reg.snapshot())}),flush=True)
                    if result['http_status']!=200:raise Stop('provider_failure_no_retry')
                    if bill is None or bill['unexpected']:raise Stop('uncertain_usage_stop')
                    if value is not None:
                        require(row['id'] not in outcomes,'First valid already exists')
                        outcomes[row['id']]=out
                        if row['kind']=='candidate':answers[row['cell_id'],row['stage']]=value['text']
                        break
                    if not recoverable:raise Stop('nonrecoverable_validation_stop')
                    if attempt==1:raise Stop('validation_recovery_failed_stop')
        except Stop as exc:reason=str(exc)
        except BaseException as exc:reason='interrupted_no_resume' if isinstance(exc,KeyboardInterrupt) else 'guard_or_transport_stop_no_retry'
        finally:
            with reg.tx() as db:
                db.execute("UPDATE meta SET value='true' WHERE key='closed'");reg.event(db,'closed',details={'reason':reason})
            runner.write(directory/'terminal.json',{'at':utc(),'reason':reason,'budget':reg.snapshot(),'no_resume':True})
        result=report(root,directory);runner.write(directory/'report.json',result)
        return result


def compact(s):return {k:v for k,v in s.items() if k not in ('requests','meta','journal_tail','dispatched_ids')}


def report(root=runner.ROOT,directory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve();m,reg=verify(root,directory);s=reg.snapshot()
    outcomes,answers=initial_state(m);bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
    counts=Counter();recorded=0;last=None
    primary=sum(x['attempt']==0 and x['id'] in s['dispatched_ids'] for x in s['requests'])
    require(len(s['requests'])<=242 and s['recoveries']<=6,'Replay request limits exceeded')
    for pos,entry in enumerate(s['requests']):
        job=directory/'jobs'/f'{pos:04d}'
        if not (job/'outcome.json').exists():break
        slot,attempt=entry['slot'],entry['attempt'];row=m['rows'][slot]
        require(entry['position']==pos and entry['phase']==('pilot' if slot<6 else 'completion')
                and entry['linked']==(identity(m,slot,0) if attempt else None),'Attempt metadata drift')
        if last is None:require(slot==attempt==0,'Replay must begin with pilot')
        elif attempt:
            require(row['kind']=='judge_first' and last['slot']==slot and last['attempt']==0
                    and last['status']=='malformed','Illegal recovery or completed-slot resend')
        else:require(slot==last['slot']+1 and last['status']=='accepted','Replay sequence drift')
        require(all(outcomes.get(d,{}).get('status')=='accepted' for d in row['dependencies']),'Replay dependency drift')
        a={stage:answers[row['cell_id'],stage] for stage in runner.STAGES if (row['cell_id'],stage) in answers}
        ctx=context(root,m,bundle,row,a);rid=identity(m,slot,attempt)
        request={'row':row,'logical_id':rid,'slot':slot,'attempt':attempt,'context':ctx}
        require(runner.read(job/'request.json')==request and entry['id']==rid,'Replay identity/context drift')
        cap=runner.read(job/'transport/capture.json');sent=runner.read(job/'transport/request.json')
        require(sent['request_id']==cap['request_id']==rid and sent['payload']==ctx['payload'] and cap['complete_body']
                and cap['raw_sha256']==runner.digest(job/'transport/raw.bin')
                and cap['simulation_only']==sent['simulation_only']==m['fixture_only']
                and sent['endpoint']==(five_live.GOOGLE if ctx['provider']=='gemini' else five_live.MINIMAX),'Capture drift')
        value,billing,failure,recoverable=decoded(row,ctx,{'raw':(job/'transport/raw.bin').read_bytes(),'http_status':cap['http_status']})
        status='accepted' if value is not None else ('malformed' if recoverable else 'rejected')
        out={'job_id':row['id'],'logical_id':rid,'slot':slot,'attempt':attempt,'status':status,'result':value,
             'failure_category':failure,'recoverable':recoverable,'raw_sha256':cap['raw_sha256']}
        require(out==runner.read(job/'outcome.json') and billing==runner.read(job/'billing.json'),'Replayed result/usage drift')
        bill=billing['usage'];bound=ticks(billing['reserve']['maximum_usd'])
        exposure=bound if bill is None else ticks(bill['estimated_and_reserved_usd'])
        if bill is None or bill['unexpected']:exposure=max(bound,exposure)
        require(entry['exposure']==exposure and entry['bound']==bound and entry['state']==status
                and entry['payload_hash']==sha(ctx['payload']) and entry['estimate']==(ticks(bill['token_estimate_usd']) if bill else None),'Accounting drift')
        if value is not None:
            require(row['id'] not in outcomes,'Duplicate valid result')
            outcomes[row['id']]=out
            if row['kind']=='candidate':answers[row['cell_id'],row['stage']]=value['text']
        recorded+=1;counts[status]+=1;last=out
    require(not any((directory/'jobs'/f'{p:04d}/outcome.json').exists() for p in range(recorded,len(s['requests']))),'Noncontiguous outcomes')
    terminal=runner.read(directory/'terminal.json') if (directory/'terminal.json').exists() else None
    if terminal:require(terminal['budget']==s and s['meta']['closed']=='true','Terminal journal not reconciled')
    if s['meta']['pilot_passed']=='true':
        pilot=runner.read(directory/'pilot_passed.json')
        require(pilot['accepted_slots']==m['pilot_ids'] and all(i in outcomes for i in m['pilot_ids'])
                and pilot['budget']['meta']['pilot_passed']=='true','Pilot acceptance artifact drift')
    cards=runner.scorecards(m['cells'],outcomes,bundle,m['candidate']['model'])
    gemini=next(c for c in cards if c['judge']==refs.MODEL)
    return {'version':VERSION,'fixture_only':m['fixture_only'],'terminal_reason':terminal['reason'] if terminal else None,
            'pilot_passed':s['meta']['pilot_passed']=='true','physical_calls':s['dispatches'],'primary_calls':primary,
            'counts':dict(counts),'recoveries':s['recoveries'],'dispatched_without_validated_outcome':s['dispatches']-recorded,
            'planned_primary_calls':236,'never_dispatched_primary_slots':236-primary,'budget':s,
            'saved_candidates_reused_without_resend':36,'new_valid_candidate_answers':sum(x['kind']=='candidate' and x['id'] in outcomes for x in m['rows']),
            'valid_new_judgments':sum(x['kind']=='judge_first' and x['id'] in outcomes for x in m['rows']),
            'gemini_primary_scorecard':None if m['fixture_only'] else gemini,
            'fixture_scorecard':gemini if m['fixture_only'] else None,
            'historical_minimax_separate_source':CLOSEOUT,'historical_scores_mixed':False,
            'scoring_formula_changed':False,'clinical_validation':False,'partner_compatibility':False,'automatic_successor':False}
