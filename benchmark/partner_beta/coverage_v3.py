"""One next coverage unit, with an aggregate no-resend and exposure registry.

Reuses frozen practical-v2 pricing/usage, HTTPS capture, decoding and scoring.
Old journals are immutable ancestors, not reset budgets. No retry or successor.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
import sqlite3
import tempfile
import json

from . import practical_v2 as old
from . import runner, live, adapter, transport, five_live, forward_mock, capture_import
from .budget import require, sha, encoded, ticks, dollars, utc, CAP
from benchmark.local_settings import read_setting

VERSION='partner-beta-coverage-v3'
DIRECTORY='work/partner-beta-v3/coverage-001'
REGISTRY='work/partner-beta-spending-v3/aggregate.sqlite'
POLICY='data/audit/partner_beta_coverage_policy_v3.json'
READY='data/audit/partner_beta_coverage_ready_v3.json'
CLOSEOUT='data/audit/partner_beta_practical_closeout_v2.json'
CLOSEOUT_SHA='89de9384620a0031656c837e6b0b134f1bee11c932066fce3e94bafd50940798'
BASE=ticks('23.691346')
UNIT_CAP=ticks('3')
FAMILIES=('HC-MT-MEDSAFE-014','HC-MT-MEDSAFE-015','HC-MT-REASON-015',
          'HC-MT-REASON-019','HC-MT-TRIAGE-018','HC-MT-TRIAGE-019')
CODE=('benchmark/partner_beta/coverage_v3.py','scripts/partner_beta_coverage_v3.py')


def prior(root=runner.ROOT):
    require(runner.digest(root/CLOSEOUT)==CLOSEOUT_SHA,'Prior closeout changed')
    c=runner.read(root/CLOSEOUT)
    for f,h in c['artifact_sha256'].items():require(runner.digest(root/f)==h,'Prior artifact changed: '+f)
    r=old.report(root)
    require(r==runner.read(root/old.DIRECTORY/'report.json') and r['terminal_reason']=='complete_bounded_traversal'
            and r['budget']['total_estimated_reserved_usd']==dollars(BASE),'Prior budget/results not closed or changed')
    snapshot=old.history.verify_snapshot(root)
    original=runner.read(root/capture_import.REFERENCE/'manifest.json')
    outcomes={}
    for i,d in enumerate(snapshot['deliveries']):
        p=root/capture_import.CAPTURE if i==0 else root/old.history.RUN/'jobs'/f'{i:04d}'
        result=runner.read(p/'visible-answer.json') if i==0 else runner.read(p/'outcome.json')['result']
        outcomes[d['job_id']]={'job_id':d['job_id'],'status':'accepted','result':result}
    for p in sorted((root/old.DIRECTORY/'jobs').glob('*/outcome.json')):
        o=runner.read(p);outcomes[o['job_id']]=o
    banned=sorted({x['id'] for x in snapshot['accounting']['requests']} |
        {d['logical_id'] for d in snapshot['deliveries']} | {x['id'] for x in r['budget']['requests']})
    require(len(outcomes)==36 and len(banned)==41,'Prior consumed identities missing')
    return original, outcomes, banned, r


def select(original):
    indices=[i for i,r in enumerate(original['rows']) if original['cells'][r['cell_id']]['family_id'] in FAMILIES
             and (r['kind']=='candidate' or r['model']=='gemini-3.8-flash')]
    require(len(indices)==48,'Selection drift')
    return indices


def policy(root,current=False):
    p=runner.read(root/POLICY)
    require(p['native_owner_message_id']=='01a1b203-989b-7821-a990-d52b9f431a29'
            and p['base_exposure_usd']==dollars(BASE) and p['unit_cap_usd']==dollars(UNIT_CAP)
            and p['aggregate_cap_usd']=='50.000000' and p['families']==list(FAMILIES)
            and p['max_calls']==48 and p['no_retries'] and p['no_resume'] and not p['automatic_successor'], 'Policy changed')
    prices=old.policy(root,current=current)
    require(p['price_evidence']==old.POLICY and p['valid_until']==prices['valid_until'],'Price expiry changed')
    return p


def registry_path(root,directory,m):
    return directory.parent/'aggregate.sqlite' if m['fixture_only'] else root/REGISTRY


def source_guard(root,m):
    for f,h in m['source_sha256'].items():require(runner.digest(root/f)==h,'Frozen source/ancestor changed: '+f)
    old.old_guard(root)


def prepare(root=runner.ROOT,directory=None,fixture=False):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve();policy(root,True)
    require((fixture and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not fixture and directory==root/DIRECTORY and root==runner.ROOT),'Wrong location')
    require(not directory.exists(),'Never replace a unit')
    original,outcomes,banned,_=prior(root);indices=select(original)
    rows=[original['rows'][i] for i in indices]
    ids=[sha({'run_manifest':capture_import.MANIFEST_HASH,'job_id':r['id']}) for r in rows]
    require(not set(ids)&set(banned) and len(set(ids))==48,'Consumed logical ID selected')
    sources={**original['source_sha256'],**runner.read(root/CLOSEOUT)['artifact_sha256']}
    for f in (*CODE,POLICY,CLOSEOUT,old.history.SNAPSHOT,'data/audit/partner_beta_rejection_diagnosis_v3.json'):
        sources[f]=runner.digest(root/f)
    if not fixture:
        ready=runner.read(root/READY)
        require(ready['passed'] and ready['tests_passed']>=20 and ready['paid_calls']==0,'Offline readiness required')
        for f,h in ready['source_sha256'].items():require(runner.digest(root/f)==h,'Readiness stale')
        sources.update(ready['source_sha256']);sources[READY]=runner.digest(root/READY)
    m={'version':VERSION,'fixture_only':fixture,'created_at':utc(),'rows':rows,'original_indices':indices,
       'logical_ids':ids,'banned_ids':banned,'prior_outcomes_sha256':sha(outcomes),'source_sha256':sources,
       'candidate':original['candidate'],'cells':original['cells'],'base_exposure_usd':dollars(BASE),
       'original_manifest_sha256':capture_import.MANIFEST_HASH,'planned_all_jobs':408,'max_calls':48,
       'deferred_minimax_jobs_in_selected_families':24,'no_retry':True,'no_resume':True}
    rp=registry_path(root,directory,m)
    require(not rp.exists(),'Aggregate registry already exists; do not reset or use another directory')
    directory.mkdir(parents=True,mode=0o700);(directory/'jobs').mkdir(mode=0o700)
    rp.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    runner.write(directory/'manifest.json',m)
    runner.write(directory/'freeze.json',{'manifest_sha256':runner.digest(directory/'manifest.json')})
    Registry.create(rp,m)
    return {'prepared':True,'planned_calls':48,'base_exposure_usd':dollars(BASE),
            'new_unit_cap_usd':dollars(UNIT_CAP),'minimum_partner_headroom_usd':dollars(CAP-BASE-UNIT_CAP),'paid_calls':0}


class Registry(old.Exposure):
    def __init__(self,path,root,m,directory):
        super().__init__(path);self.root,self.m,self.directory=root,m,directory
        require(self.path==registry_path(root,directory,m),'Alternate aggregate registry forbidden')

    @classmethod
    def create(cls,path,m):
        old.Exposure.create(path,m)
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE prior_claims(id TEXT PRIMARY KEY)')
            db.executemany('INSERT INTO prior_claims VALUES (?)',[(i,) for i in m['banned_ids']])
            db.execute('INSERT INTO meta VALUES (?,?)',('base_exposure',str(BASE)))

    def guard(self,db,active=False):
        source_guard(self.root,self.m)
        meta={r['key']:r['value'] for r in db.execute('SELECT * FROM meta')}
        require(meta['manifest']==sha(self.m) and meta['base_exposure']==str(BASE),'Aggregate baseline or unit changed')
        require(sorted(r[0] for r in db.execute('SELECT id FROM prior_claims'))==self.m['banned_ids'],'Prior consumed IDs omitted')
        if active:
            require(meta['launched']=='true' and meta['closed']=='false','Not active')
            policy(self.root,True)
            a=runner.read(self.directory/'admission.json')
            deadline=min(datetime.fromisoformat(a['at'])+timedelta(hours=1),datetime.fromisoformat(policy(self.root)['valid_until']))
            require(a['deadline']==deadline.isoformat() and datetime.now(timezone.utc)<deadline,'Time cutoff')
        return meta

    def reserve(self,rid,pos,q):
        with self.tx() as db:
            self.guard(db,True)
            require(rid==self.m['logical_ids'][pos] and not db.execute('SELECT 1 FROM prior_claims WHERE id=?',(rid,)).fetchone(), 'Consumed/wrong original identity')
            require(not db.execute("SELECT 1 FROM requests WHERE state IN ('reserved','dispatched','unknown')").fetchone(),'Unresolved attempt')
            require(pos==db.execute('SELECT COUNT(*) FROM requests').fetchone()[0],'Unit order barrier')
            n=ticks(q['maximum_usd']);require(self.total(db)+n<=UNIT_CAP and BASE+self.total(db)+n<=CAP,'Aggregate/new-unit cap')
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',(rid,pos,q['payload_sha256'],n,'reserved',n,None))
            self.event(db,'reserved',rid,q)

    def dispatched(self,rid):
        with self.tx() as db:
            self.guard(db,True)
            r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r is not None and r['state']=='reserved' and r['id']==self.m['logical_ids'][r['position']],'Consumed attempt')
            require(self.total(db)<=UNIT_CAP and BASE+self.total(db)<=CAP,'Aggregate cap')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(rid,));self.event(db,'dispatch_intent',rid)

    def snapshot(self):
        # One read transaction avoids mixing rows and audit events from different instants.
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row;db.execute('BEGIN');self.guard(db)
            rows=[dict(r) for r in db.execute('SELECT * FROM requests ORDER BY position')]
            amounts={};prev='genesis';dispatches=0
            for row in db.execute('SELECT * FROM events ORDER BY seq'):
                e=dict(row);h=e.pop('hash');require(e['prev']==prev and sha(e)==h,'Event-chain drift');prev=h
                d=json.loads(e['details']);rid=e['request_id']
                if e['action']=='reserved':amounts[rid]=ticks(d['maximum_usd'])
                if e['action']=='usage_accounted_not_settled':amounts[rid]=ticks(d['exposure_usd'])
                if e['action']=='dispatch_intent':dispatches+=1
            require({r['id']:r['exposure'] for r in rows}==amounts,'Exposure rows disagree with append-only events')
            total=sum(amounts.values())
            return {'requests':rows,'old_retained_usd':'23.000000','prior_practical_exposure_usd':'0.691346',
                'base_exposure_usd':dollars(BASE),'unit_exposure_usd':dollars(total),
                'total_estimated_reserved_usd':dollars(BASE+total),'remaining_usd':dollars(max(0,CAP-BASE-total)),
                'unit_token_estimate_usd':dollars(sum(r['estimate'] or 0 for r in rows)),
                'invoice_verified':False,'journal_tail':prev,'dispatches':dispatches,
                'meta':{r['key']:r['value'] for r in db.execute('SELECT * FROM meta')}}


def verify(root,directory):
    m=runner.read(directory/'manifest.json')
    require((m['fixture_only'] and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not m['fixture_only'] and root==runner.ROOT and directory==root/DIRECTORY),'Wrong unit location')
    require(runner.digest(directory/'manifest.json')==runner.read(directory/'freeze.json')['manifest_sha256'],'Manifest changed')
    original=runner.read(root/capture_import.REFERENCE/'manifest.json');ix=select(original)
    require(m['version']==VERSION and m['original_indices']==ix and m['rows']==[original['rows'][i] for i in ix]
            and m['logical_ids']==[sha({'run_manifest':capture_import.MANIFEST_HASH,'job_id':r['id']}) for r in m['rows']]
            and m['max_calls']==48 and m['base_exposure_usd']==dollars(BASE),'Frozen scheduling/identity changed')
    source_guard(root,m)
    reg=Registry(registry_path(root,directory,m),root,m,directory);reg.snapshot()
    return m,reg


class Attempt(transport.HTTPSAttempt):
    def __init__(self,reg,root,directory,m,pos,ctx,*,factory=None):
        super().__init__(reg,connection_factory=factory)
        self.root,self.directory,self.m,self.pos,self.ctx=root,directory,m,pos,ctx

    def _reserve(self,rid,bucket,payload,profile,directory,credential,timeout,max_bytes):
        m,_=verify(self.root,self.directory);policy(self.root,True)
        require(m==self.m and m['fixture_only']==self.fixture and rid==m['logical_ids'][self.pos],'Wrong identity/mode')
        require(payload==self.ctx['payload'] and timeout==240 and max_bytes==2097152,'Changed request/capture limits')
        endpoint=five_live.GOOGLE if self.ctx['provider']=='gemini' else five_live.MINIMAX
        require(profile=={'endpoint':endpoint,'auth_style':'google_api_key' if self.ctx['provider']=='gemini' else 'bearer'},'Wrong destination')
        require(isinstance(credential,str) and credential and credential.isascii() and not any(c.isspace() for c in credential),'Invalid credential')
        require(Path(directory)==self.directory/'jobs'/f'{self.pos:04d}'/'transport' and not Path(directory).exists(),'Existing/wrong capture')
        require(not forward_mock.classification(self.ctx,candidate=m['rows'][self.pos]['kind']=='candidate')['heuristic_flags'],'Privacy flag')
        q=old.envelope(payload,self.ctx['model']);self.ledger.reserve(rid,self.pos,q)
        return urlsplit(endpoint),q,Path(directory)


def decoded(row,ctx,result,m):
    raw=None;value=None;bill=None;q=old.envelope(ctx['payload'],ctx['model'])
    try:raw=adapter.strict_json(result['raw'],2097152)
    except (ValueError,TypeError):pass
    if result['http_status']==200:
        try:value=live.decode(row,ctx,raw,m)
        except (ValueError,KeyError,TypeError,IndexError):pass
    try:bill=old.usage(raw,ctx['model'],q)
    except (ValueError,KeyError,TypeError,AttributeError):pass
    if bill is not None and result['http_status']!=200:bill['unexpected']=True
    return value,{'usage':bill,'reserve':q,'invoice_verified':False}


def run(root=runner.ROOT,directory=None,*,test_factory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve()
    with runner.writer_lock(directory):
        m,reg=verify(root,directory);p=policy(root,True)
        require(m['fixture_only']==(test_factory is not None),'Fixture/live mismatch')
        # Exactly one owner of this common registry and unit; never resume a launch.
        with reg.tx() as db:
            meta=reg.guard(db);require(meta['launched']=='false' and meta['closed']=='false','Already launched/closed; no resume')
            db.execute("UPDATE meta SET value='true' WHERE key='launched'");reg.event(db,'launch')
        start=datetime.now(timezone.utc);deadline=min(start+timedelta(hours=1),datetime.fromisoformat(p['valid_until']))
        runner.write(directory/'admission.json',{'at':start.isoformat(),'deadline':deadline.isoformat(),'maximum_calls':48,
            'base_exposure_usd':dollars(BASE),'unit_cap_usd':dollars(UNIT_CAP)})
        reason='complete_bounded_coverage';outcomes={};answers={}
        try:
            bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
            for pos,row in enumerate(m['rows']):
                verify(root,directory);policy(root,True)
                if datetime.now(timezone.utc)>=deadline:reason='time_cutoff';break
                if any(outcomes.get(d,{}).get('status')!='accepted' for d in row['dependencies']):reason='dependency_not_accepted';break
                a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
                ctx=runner.wire.context(root,bundle,m['cells'],row,a);q=old.envelope(ctx['payload'],ctx['model'])
                require(not forward_mock.classification(ctx,candidate=row['kind']=='candidate')['heuristic_flags'],'Privacy flag')
                snap=reg.snapshot();require(ticks(snap['unit_exposure_usd'])+ticks(q['maximum_usd'])<=UNIT_CAP,'Unit exposure limit')
                credential=('OFFLINE_FIXTURE_NOT_A_KEY' if m['fixture_only'] else read_setting(root/'.env.local',
                            'GEMINI_API_KEY' if ctx['provider']=='gemini' else 'MINIMAX_API_KEY',secret=True))
                job=directory/'jobs'/f'{pos:04d}';job.mkdir(mode=0o700);rid=m['logical_ids'][pos]
                runner.write(job/'request.json',{'row':row,'logical_id':rid,'context':ctx})
                endpoint=five_live.GOOGLE if ctx['provider']=='gemini' else five_live.MINIMAX
                route={'endpoint':endpoint,'auth_style':'google_api_key' if ctx['provider']=='gemini' else 'bearer'}
                factory=test_factory({'row':row,'context':ctx},m) if test_factory else None
                try:result=Attempt(reg,root,directory,m,pos,ctx,factory=factory).exchange(rid,'reference',ctx['payload'],route,job/'transport',credential=credential)
                finally:credential=None
                value,billing=decoded(row,ctx,result,m);bill=billing['usage']
                out={'job_id':row['id'],'logical_id':rid,'status':'accepted' if value is not None else 'rejected',
                     'result':value,'raw_sha256':runner.digest(job/'transport/raw.bin')}
                runner.write(job/'billing.json',billing);runner.write(job/'outcome.json',out)
                reg.finish(rid,out['status'],bill);outcomes[row['id']]=out
                if row['kind']=='candidate' and value is not None:answers[row['cell_id'],row['stage']]=value['text']
                print(encoded({'position':pos+1,'status':out['status'],
                    'budget':{k:v for k,v in reg.snapshot().items() if k not in ('requests','meta','journal_tail')}}),flush=True)
                if result['http_status']!=200:reason='provider_failure_no_retry';break
                if bill is None or bill['unexpected']:reason='usage_uncertain_or_unexpected';break
        except BaseException as exc:
            reason='interrupted_no_resume' if isinstance(exc,KeyboardInterrupt) else 'guard_or_transport_stop_no_retry'
        finally:
            with reg.tx() as db:
                db.execute("UPDATE meta SET value='true' WHERE key='closed'");reg.event(db,'closed',details={'reason':reason})
            runner.write(directory/'terminal.json',{'reason':reason,'at':utc(),'budget':reg.snapshot(),'no_resume':True})
        return report(root,directory)


def report(root=runner.ROOT,directory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve();m,reg=verify(root,directory)
    snap=reg.snapshot();original,outcomes,_,prior_report=prior(root)
    require(sha(outcomes)==m['prior_outcomes_sha256'],'Prior first results changed')
    bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
    answers={};recorded=0;new=[]
    for pos,row in enumerate(m['rows']):
        job=directory/'jobs'/f'{pos:04d}'
        if not (job/'outcome.json').exists():break
        require(all(outcomes.get(d,{}).get('status')=='accepted' for d in row['dependencies']),'Dependency mismatch')
        a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
        ctx=runner.wire.context(root,bundle,m['cells'],row,a);rid=m['logical_ids'][pos]
        cap=runner.read(job/'transport/capture.json');saved=runner.read(job/'transport/request.json')
        require(runner.read(job/'request.json')=={'row':row,'logical_id':rid,'context':ctx}
                and saved['request_id']==cap['request_id']==rid and saved['payload']==ctx['payload']
                and saved['endpoint']==(five_live.GOOGLE if ctx['provider']=='gemini' else five_live.MINIMAX)
                and saved['simulation_only']==cap['simulation_only']==m['fixture_only'] and cap['complete_body']
                and cap['raw_sha256']==runner.digest(job/'transport/raw.bin'),'Capture binding drift')
        value,billing=decoded(row,ctx,{'raw':(job/'transport/raw.bin').read_bytes(),'http_status':cap['http_status']},m)
        out={'job_id':row['id'],'logical_id':rid,'status':'accepted' if value is not None else 'rejected',
             'result':value,'raw_sha256':cap['raw_sha256']}
        require(runner.read(job/'outcome.json')==out and runner.read(job/'billing.json')==billing,'Saved result/usage drift')
        bill=billing['usage'];q=billing['reserve'];bound=ticks(q['maximum_usd'])
        exp=bound if bill is None else ticks(bill['estimated_and_reserved_usd'])
        if bill is None or bill['unexpected']:exp=max(bound,exp)
        require(snap['requests'][pos]=={'id':rid,'position':pos,'payload_hash':sha(ctx['payload']),'bound':bound,
              'state':out['status'],'exposure':exp,'estimate':None if bill is None else ticks(bill['token_estimate_usd'])},'Accounting mismatch')
        outcomes[row['id']]=out;new.append(out);recorded+=1
        if row['kind']=='candidate' and value is not None:answers[row['cell_id'],row['stage']]=value['text']
    require(not any((directory/'jobs'/f'{i:04d}'/'outcome.json').exists() for i in range(recorded,48)),'Noncontiguous outcomes')
    terminal=runner.read(directory/'terminal.json') if (directory/'terminal.json').exists() else None
    if terminal:require(terminal['budget']==snap and snap['meta']['closed']=='true','Incomplete terminal accounting')
    cards=runner.scorecards(m['cells'],outcomes,bundle,m['candidate']['model'])
    counts=dict(Counter(x['status'] for x in new))
    return {'version':VERSION,'fixture_only':m['fixture_only'],'terminal_reason':terminal['reason'] if terminal else None,
        'planned_new_calls':48,'new_dispatches':snap['dispatches'],'new_outcomes':counts,'recorded_new_jobs':recorded,
        'never_dispatched_in_unit':48-snap['dispatches'],'dispatched_without_validated_outcome':snap['dispatches']-recorded,
        'prior_dispatches_preserved':36,'prior_accepted_preserved':35,'prior_rejected_preserved':1,
        'reference_accepted_jobs':35+counts.get('accepted',0),'reference_planned_jobs':408,
        'reference_never_dispatched_jobs':372-snap['dispatches'],'budget':snap,
        'all_post_boundary_token_estimate_usd':dollars(ticks('0.375830')+ticks(snap['unit_token_estimate_usd'])),
        'measured_model_scores':None if m['fixture_only'] else cards,'fixture_arithmetic_only':cards if m['fixture_only'] else None,
        'deferred_minimax_jobs_in_selected_families':24,'clinical_validation':False,'partner_compatibility':False,
        'two_judge_calibration_complete':False,'scoring_changed':False,'automatic_successor':False}
