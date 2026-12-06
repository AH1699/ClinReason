"""Finite reference coverage under the owner's estimate-based spending policy.

Separate additive journal: historical ledgers, reserves and closed units are never
edited. Estimates are not invoices. A dispatch intent permanently consumes an ID;
this executor has no retry, resume, fallback, or successor command.
"""
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import os
import sqlite3
import tempfile

from . import runner, adapter, live, transport, five_live, forward_mock, capture_import
from . import settlement_readout_v1 as history
from .budget import require, encoded, sha, ticks, dollars, utc, CAP
from benchmark.local_settings import read_setting

VERSION = 'partner-beta-practical-v2'
POLICY = 'data/audit/partner_beta_practical_policy_v2.json'
READY = 'data/audit/partner_beta_practical_ready_v2.json'
DIRECTORY = 'work/partner-beta-v2/breadth-001'
CODE = ('benchmark/partner_beta/practical_v2.py', 'scripts/partner_beta_practical.py',
        'benchmark/partner_beta/five_live.py', 'benchmark/partner_beta/forward_mock.py',
        'benchmark/partner_beta/capture_import.py', 'benchmark/partner_beta/settlement_readout_v1.py',
        'benchmark/local_settings.py')
INDICES = tuple(range(6, 12)) + tuple(range(156, 168)) + tuple(range(324, 336))
OLD_HOLD = ticks('23')
UNIT_CAP = ticks('2')  # Retains at least $25 for the partner path.
RATES = {'gemini-3.8-flash': ('0.75', '3.75'), 'MiniMax-M3': ('0.60', '2.40'),
         'MiniMax-M3.1-Flash': ('0.15', '0.60')}


def policy(root, current=False):
    p = runner.read(root/POLICY)
    require(p['native_user_message_id'] == '01a1b203-989b-7821-a990-d52b9f431a29'
            and p['aggregate_cap_usd'] == '50.000000' and p['historical_hold_usd'] == '23.000000'
            and p['new_unit_cap_usd'] == '2.000000' and p['max_calls'] == 30
            and p['manifest_indices'] == list(INDICES) and p['no_retries'] is True
            and p['billing_exports_required'] is False and p['rates'] == {k:list(v) for k,v in RATES.items()},
            'Operational policy changed')
    if current:
        require(datetime.fromisoformat(p['reviewed_at']) <= datetime.now(timezone.utc)
                < datetime.fromisoformat(p['valid_until']), 'Price evidence expired')
    return p


def envelope(payload, model):
    five_live.validate_settings(payload, model)
    n = len(encoded(payload).encode())
    # Operational scenario, NOT a tokenizer theorem or provider billing ceiling.
    # Includes the entire serialized request, 4 tokens/byte and 8192 framing tokens.
    inp = 4*n + 8192
    # Deliberately above the unchanged 32768 generation setting, for reasoning and
    # reporting uncertainty. MiniMax completion includes reasoning; Google reports
    # thoughts separately. Neither an invoice nor a contractual bound is asserted.
    out = 131072 if model.startswith('gemini') else 65536
    ri, ro = map(Decimal, RATES[model])
    token = (inp*ri + out*ro)/1000000
    reserve = ticks(token*Decimal('1.30') + Decimal('0.10'))
    return {'maximum_usd': dollars(reserve), 'payload_sha256': sha(payload), 'payload_bytes': n,
            'input_scenario': inp, 'output_scenario': out,
            'interpretation': 'conservative_operational_reserve_not_invoice_or_hard_billing_bound'}


def usage(raw, model, q):
    u = raw.get('usage', {})
    keys = (('total_input_tokens','total_output_tokens','total_thought_tokens','total_tokens')
            if model.startswith('gemini') else ('prompt_tokens','completion_tokens','total_tokens'))
    require(all(type(u.get(k)) is int and u[k] >= 0 for k in keys), 'Missing/noninteger usage')
    inp = u[keys[0]]
    out = u[keys[1]] + (u[keys[2]] if model.startswith('gemini') else 0)
    require(inp+out == u[keys[-1]], 'Unexplained usage components')
    ri, ro = map(Decimal, RATES[model])
    estimate = ticks((inp*ri+out*ro)/1000000)
    # No cache/free-tier/credit discount is assumed. Retain 30% and one cent per
    # completed request for fees/rounding; missing/abnormal usage keeps full reserve.
    exposure = ticks(Decimal(dollars(estimate))*Decimal('1.30')+Decimal('0.01'))
    unexpected = inp > q['input_scenario'] or out > q['output_scenario'] or exposure > ticks(q['maximum_usd'])
    return {'reported': {k:u[k] for k in keys}, 'token_estimate_usd': dollars(estimate),
            'estimated_and_reserved_usd': dollars(exposure), 'unexpected': unexpected,
            'invoice_verified': False, 'cache_discount_assumed': False}


def old_guard(root):
    require(runner.digest(root/'work/partner-beta-v1/budget.sqlite') ==
            '3420e2042e22ad68d63e28097f52c25fce8e9ea0d90f14b9c344a47b59592184',
            'Historical budget changed; combined accounting needs review')


def prepare(root=runner.ROOT, directory=None, fixture=False):
    root = Path(root); directory = Path(directory or root/DIRECTORY).resolve()
    require((fixture and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not fixture and root == runner.ROOT and directory == root/DIRECTORY), 'Wrong journal location')
    require(not directory.exists(), 'Journal already exists; never replace or resume')
    p = policy(root, current=True); snapshot = history.verify_snapshot(root)
    original = runner.read(root/capture_import.REFERENCE/'manifest.json'); bundle = runner.panel(root)
    require(runner.schedule(bundle, original['candidate']['model']) == (original['cells'],original['rows']), 'Schedule drift')
    rows = [original['rows'][i] for i in INDICES]
    banned = {r['id'] for r in snapshot['accounting']['requests']} | {d['logical_id'] for d in snapshot['deliveries']}
    ids = [sha({'run_manifest':capture_import.MANIFEST_HASH,'job_id':r['id']}) for r in rows]
    require(len(set(ids)) == 30 and not (set(ids) & banned), 'Previously consumed request selected')
    sources = {**original['source_sha256'], **{x:runner.digest(root/x) for x in (*CODE,POLICY,history.SNAPSHOT)}}
    if not fixture:
        ready = runner.read(root/READY)
        require(ready['passed'] and ready['paid_calls'] == 0 and ready['tests_passed'] >= 15, 'Offline readiness required')
        for f,h in ready['source_sha256'].items(): require(runner.digest(root/f) == h, 'Readiness stale')
        sources.update(ready['source_sha256']); sources[READY] = runner.digest(root/READY)
    m = {'version':VERSION,'created_at':utc(),'fixture_only':fixture,'rows':rows,'logical_ids':ids,
         'original_indices':list(INDICES),'source_sha256':sources,'original_manifest_sha256':capture_import.MANIFEST_HASH,
         'candidate':original['candidate'],'cells':original['cells'],'max_calls':30,
         'prior_jobs_preserved':6,'no_retry':True,'no_resume':True,'historical_hold_usd':'23.000000'}
    directory.mkdir(mode=0o700, parents=True); (directory/'jobs').mkdir(mode=0o700)
    runner.write(directory/'manifest.json',m)
    runner.write(directory/'freeze.json',{'manifest_sha256':runner.digest(directory/'manifest.json')})
    Exposure.create(directory/'exposure.sqlite', m)
    return {'prepared':True,'planned':30,'new_provider_requests':0,'directory':str(directory)}


class Exposure:
    """Global journal for this finite new version; old journal stays read-only."""
    def __init__(self, path): self.path = runner.safe(path)

    @classmethod
    def create(cls, path, m):
        fd=os.open(runner.safe(path),os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with sqlite3.connect(path) as db:
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);'
                'CREATE TABLE requests(id TEXT PRIMARY KEY,position INTEGER UNIQUE,payload_hash TEXT,bound INTEGER,state TEXT,exposure INTEGER,estimate INTEGER);'
                'CREATE TABLE events(seq INTEGER PRIMARY KEY,at TEXT,action TEXT,request_id TEXT,details TEXT,prev TEXT,hash TEXT);')
            db.executemany('INSERT INTO meta VALUES (?,?)',[('manifest',sha(m)),('launched','false'),('closed','false')])

    @contextmanager
    def tx(self):
        db=sqlite3.connect(self.path,timeout=5);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE');yield db;db.commit()
        except BaseException: db.rollback();raise
        finally: db.close()

    def event(self,db,action,rid=None,details=None):
        prev=db.execute('SELECT seq,hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        item={'seq':prev['seq']+1 if prev else 1,'at':utc(),'action':action,'request_id':rid,
              'details':encoded(details or {}),'prev':prev['hash'] if prev else 'genesis'}
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(*item.values(),sha(item)))

    def total(self,db): return db.execute('SELECT COALESCE(SUM(exposure),0) FROM requests').fetchone()[0]

    def reserve(self,rid,pos,q):
        with self.tx() as db:
            require(db.execute("SELECT value FROM meta WHERE key='closed'").fetchone()[0]=='false','Closed journal')
            require(db.execute("SELECT value FROM meta WHERE key='launched'").fetchone()[0]=='true','Not launched')
            require(not db.execute("SELECT 1 FROM requests WHERE state IN ('reserved','dispatched','unknown')").fetchone(),'Unresolved attempt; stop')
            require(pos == db.execute('SELECT COUNT(*) FROM requests').fetchone()[0],'Original unit order required')
            n=ticks(q['maximum_usd']); total=self.total(db)+n
            require(total<=UNIT_CAP and OLD_HOLD+total<=CAP,'Estimated/reserved exposure cap')
            db.execute('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',(rid,pos,q['payload_sha256'],n,'reserved',n,None))
            self.event(db,'reserved',rid,q)

    def dispatched(self,rid):
        with self.tx() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(row is not None and row['state']=='reserved','Already consumed; no resend')
            require(self.total(db)<=UNIT_CAP and OLD_HOLD+self.total(db)<=CAP,'Exposure cap')
            db.execute("UPDATE requests SET state='dispatched' WHERE id=?",(rid,)); self.event(db,'dispatch_intent',rid)

    def unknown(self,rid,reason):
        with self.tx() as db:
            db.execute("UPDATE requests SET state='unknown' WHERE id=? AND state IN ('reserved','dispatched')",(rid,))
            self.event(db,'full_reserve_retained',rid,{'reason':reason})

    def finish(self,rid,status,bill):
        with self.tx() as db:
            r=db.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            require(r['state']=='unknown','Missing captured transport barrier')
            amount=r['bound'] if bill is None else ticks(bill['estimated_and_reserved_usd'])
            if bill is None or bill['unexpected']: amount=max(r['bound'],amount)
            db.execute('UPDATE requests SET state=?,exposure=?,estimate=? WHERE id=?',
                (status,amount,None if bill is None else ticks(bill['token_estimate_usd']),rid))
            self.event(db,'usage_accounted_not_settled',rid,{'usage':bill,'exposure_usd':dollars(amount)})

    def snapshot(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row
            rows=[dict(x) for x in db.execute('SELECT * FROM requests ORDER BY position')]
            prev='genesis';dispatches=0
            for e in db.execute('SELECT * FROM events ORDER BY seq'):
                item=dict(e); h=item.pop('hash');require(item['prev']==prev and sha(item)==h,'Journal chain drift');prev=h
                dispatches += item['action']=='dispatch_intent'
            exposure=sum(x['exposure'] for x in rows)
            return {'requests':rows,'old_retained_usd':dollars(OLD_HOLD),'new_estimated_reserved_usd':dollars(exposure),
                    'total_estimated_reserved_usd':dollars(OLD_HOLD+exposure),'remaining_usd':dollars(max(0,CAP-OLD_HOLD-exposure)),
                    'new_token_estimate_usd':dollars(sum(x['estimate'] or 0 for x in rows)),
                    'invoice_verified':False,'journal_tail':prev,'dispatches':dispatches,
                    'meta':{x['key']:x['value'] for x in db.execute('SELECT * FROM meta')}}


def verify(root,directory):
    m=runner.read(directory/'manifest.json')
    require((m['fixture_only'] and directory.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not directory.is_relative_to(root))
            or (not m['fixture_only'] and root==runner.ROOT and directory==root/DIRECTORY),'Wrong live/fixture location')
    require(runner.digest(directory/'manifest.json')==runner.read(directory/'freeze.json')['manifest_sha256'],'Manifest changed')
    require(m['version']==VERSION and m['original_indices']==list(INDICES) and m['max_calls']==30,'Unit scope changed')
    for f,h in m['source_sha256'].items():require(runner.digest(root/f)==h,'Frozen input changed: '+f)
    old_guard(root)
    require(Exposure(directory/'exposure.sqlite').snapshot()['meta']['manifest']==sha(m),'Accounting manifest mismatch')
    return m


class Attempt(transport.HTTPSAttempt):
    def __init__(self,ledger,root,directory,m,pos,ctx,*,factory=None):
        super().__init__(ledger,connection_factory=factory)
        self.root,self.directory,self.m,self.pos,self.ctx=root,directory,m,pos,ctx

    def _reserve(self,rid,bucket,payload,profile,directory,credential,timeout,max_bytes):
        m=verify(self.root,self.directory);policy(self.root,current=True)
        admission=runner.read(self.directory/'admission.json')
        expected_deadline=min(datetime.fromisoformat(admission['at'])+timedelta(hours=1),
                              datetime.fromisoformat(policy(self.root)['valid_until']))
        require(admission['deadline']==expected_deadline.isoformat() and datetime.now(timezone.utc)<expected_deadline,
                'Between-request time limit')
        require(m==self.m and self.fixture==m['fixture_only'] and rid==m['logical_ids'][self.pos], 'Attempt identity/mode changed')
        require(payload==self.ctx['payload'] and timeout==240 and max_bytes==2097152,'Attempt content changed')
        endpoint=five_live.GOOGLE if self.ctx['provider']=='gemini' else five_live.MINIMAX
        require(profile=={'endpoint':endpoint,'auth_style':'google_api_key' if self.ctx['provider']=='gemini' else 'bearer'},'Destination changed')
        require(isinstance(credential,str) and credential and credential.isascii() and not any(c.isspace() for c in credential),'Invalid credential')
        require(Path(directory)==self.directory/'jobs'/f'{self.pos:04d}'/'transport' and not Path(directory).exists(),'Existing capture')
        require(not forward_mock.classification(self.ctx,candidate=m['rows'][self.pos]['kind']=='candidate')['heuristic_flags'],'Privacy flag')
        q=envelope(payload,self.ctx['model']);self.ledger.reserve(rid,self.pos,q)
        return urlsplit(endpoint),q,Path(directory)


def run(root=runner.ROOT,directory=None,*,test_factory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve()
    with runner.writer_lock(directory):
        m=verify(root,directory);p=policy(root,current=True)
        require(m['fixture_only']==(test_factory is not None),'Fixture/live mismatch')
        ledger=Exposure(directory/'exposure.sqlite')
        with ledger.tx() as db:
            require(dict(db.execute('SELECT key,value FROM meta'))['launched']=='false','Already launched; no resume')
            db.execute("UPDATE meta SET value='true' WHERE key='launched'");ledger.event(db,'launch')
        started=datetime.now(timezone.utc); deadline=min(started+timedelta(hours=1),datetime.fromisoformat(p['valid_until']))
        runner.write(directory/'admission.json',{'at':started.isoformat(),'deadline':deadline.isoformat(),'maximum_calls':30})
        reason='complete_bounded_traversal';outcomes={};answers={};calls=0
        try:
            bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
            for pos,row in enumerate(m['rows']):
                verify(root,directory);policy(root,current=True)
                if datetime.now(timezone.utc)>=deadline:reason='time_limit';break
                if any(outcomes.get(d,{}).get('status')!='accepted' for d in row['dependencies']):
                    # Stop instead of replacement/refill; retain all original positions.
                    reason='dependency_not_accepted';break
                a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
                ctx=runner.wire.context(root,bundle,m['cells'],row,a);q=envelope(ctx['payload'],ctx['model'])
                require(not forward_mock.classification(ctx,candidate=row['kind']=='candidate')['heuristic_flags'],'Privacy flag')
                # Check before credential access; reservation checks again atomically.
                snap=ledger.snapshot();require(ticks(snap['new_estimated_reserved_usd'])+ticks(q['maximum_usd'])<=UNIT_CAP,'Unit exposure limit')
                credential=('OFFLINE_FIXTURE_NOT_A_KEY' if m['fixture_only'] else read_setting(root/'.env.local',
                            'GEMINI_API_KEY' if ctx['provider']=='gemini' else 'MINIMAX_API_KEY',secret=True))
                job=directory/'jobs'/f'{pos:04d}';job.mkdir(mode=0o700)
                rid=m['logical_ids'][pos];runner.write(job/'request.json',{'row':row,'logical_id':rid,'context':ctx})
                endpoint=five_live.GOOGLE if ctx['provider']=='gemini' else five_live.MINIMAX
                profile={'endpoint':endpoint,'auth_style':'google_api_key' if ctx['provider']=='gemini' else 'bearer'}
                factory=test_factory({'row':row,'context':ctx},m) if test_factory else None
                channel=Attempt(ledger,root,directory,m,pos,ctx,factory=factory)
                try: result=channel.exchange(rid,'reference',ctx['payload'],profile,job/'transport',credential=credential)
                finally: credential=None
                calls+=1;raw=None;value=None;bill=None
                try:raw=adapter.strict_json(result['raw'],2097152)
                except (ValueError,TypeError):pass
                if result['http_status']==200:
                    try:value=live.decode(row,ctx,raw,m)
                    except (ValueError,KeyError,TypeError,IndexError):pass
                try:bill=usage(raw,ctx['model'],q)
                except (ValueError,KeyError,TypeError,AttributeError):pass
                if bill is not None and result['http_status']!=200:bill['unexpected']=True
                out={'job_id':row['id'],'status':'accepted' if value is not None else 'rejected',
                     'result':value,'logical_id':rid,'raw_sha256':runner.digest(job/'transport/raw.bin')}
                runner.write(job/'billing.json',{'usage':bill,'reserve':q,'invoice_verified':False})
                runner.write(job/'outcome.json',out);ledger.finish(rid,out['status'],bill);outcomes[row['id']]=out
                if row['kind']=='candidate' and value is not None:answers[row['cell_id'],row['stage']]=value['text']
                print(encoded({'position':pos+1,'status':out['status'],'new_calls':calls,
                      'budget':{k:v for k,v in ledger.snapshot().items() if k not in ('requests','meta','journal_tail')}}),flush=True)
                if result['http_status']!=200:reason='provider_error_no_retry';break
                if bill is None or bill['unexpected']:reason='unresolved_or_unexpected_usage';break
        except BaseException as exc:
            # Never log raw exceptions: they can contain request or credential data.
            reason='interrupted_no_resume' if isinstance(exc,KeyboardInterrupt) else 'guard_or_transport_stop_no_retry'
        finally:
            with ledger.tx() as db:
                db.execute("UPDATE meta SET value='true' WHERE key='closed'");ledger.event(db,'closed',details={'reason':reason})
            runner.write(directory/'terminal.json',{'reason':reason,'at':utc(),'budget':ledger.snapshot(),'no_resume':True})
        return report(root,directory)


def report(root=runner.ROOT,directory=None):
    root=Path(root);directory=Path(directory or root/DIRECTORY).resolve();m=verify(root,directory)
    ledger=Exposure(directory/'exposure.sqlite');snap=ledger.snapshot();outcomes={};answers={}
    bundle=runner.panel(root);bundle['models'][m['candidate']['model']]={'provider':'minimax'}
    # Import only the six already-verified accepted old outcomes, never re-dispatch.
    _,ds=history.delivery(root)
    for i,d in enumerate(ds):
        folder=root/capture_import.CAPTURE if i==0 else root/history.RUN/'jobs'/f'{i:04d}'
        value=runner.read(folder/'visible-answer.json') if i==0 else runner.read(folder/'outcome.json')['result']
        outcomes[d['job_id']]={'job_id':d['job_id'],'status':'accepted','result':value}
    recorded=0
    for pos,row in enumerate(m['rows']):
        job=directory/'jobs'/f'{pos:04d}'
        if not (job/'outcome.json').exists():break
        require(all(outcomes.get(d,{}).get('status')=='accepted' for d in row['dependencies']),'Missing dependency')
        a={s:answers[row['cell_id'],s] for s in runner.STAGES if (row['cell_id'],s) in answers}
        ctx=runner.wire.context(root,bundle,m['cells'],row,a)
        req=runner.read(job/'request.json');out=runner.read(job/'outcome.json');cap=runner.read(job/'transport/capture.json')
        saved=runner.read(job/'transport/request.json');rid=m['logical_ids'][pos]
        require(req=={'row':row,'logical_id':rid,'context':ctx} and saved['payload']==ctx['payload']
                and saved['request_id']==cap['request_id']==rid and cap['complete_body']
                and saved['simulation_only']==cap['simulation_only']==m['fixture_only']
                and out['raw_sha256']==cap['raw_sha256']==runner.digest(job/'transport/raw.bin'),'Capture binding drift')
        raw=None;value=None;bill=None
        try:raw=adapter.strict_json((job/'transport/raw.bin').read_bytes(),2097152)
        except (ValueError,TypeError):pass
        if cap['http_status']==200:
            try:value=live.decode(row,ctx,raw,m)
            except (ValueError,KeyError,TypeError,IndexError):pass
        q=envelope(ctx['payload'],ctx['model'])
        try:bill=usage(raw,ctx['model'],q)
        except (ValueError,KeyError,TypeError,AttributeError):pass
        if bill is not None and cap['http_status']!=200:bill['unexpected']=True
        require(runner.read(job/'billing.json')=={'usage':bill,'reserve':q,'invoice_verified':False}
                and out=={'job_id':row['id'],'status':'accepted' if value is not None else 'rejected',
                    'result':value,'logical_id':rid,'raw_sha256':cap['raw_sha256']},'Decoded result/usage drift')
        account=snap['requests'][pos]
        bound=ticks(q['maximum_usd']);exposure=bound if bill is None else ticks(bill['estimated_and_reserved_usd'])
        if bill is None or bill['unexpected']:exposure=max(bound,exposure)
        require(account=={'id':rid,'position':pos,'payload_hash':sha(ctx['payload']),'bound':bound,'state':out['status'],
                         'exposure':exposure,'estimate':None if bill is None else ticks(bill['token_estimate_usd'])}, 'Accounting/result mismatch')
        outcomes[row['id']]=out;recorded+=1
        if row['kind']=='candidate' and value is not None:answers[row['cell_id'],row['stage']]=value['text']
    require(not any((directory/'jobs'/f'{i:04d}'/'outcome.json').exists() for i in range(recorded,len(m['rows']))),'Journal gap')
    cards=runner.scorecards(m['cells'],outcomes,bundle,m['candidate']['model'])
    terminal=runner.read(directory/'terminal.json') if (directory/'terminal.json').exists() else None
    if terminal:require(terminal['budget']==snap and snap['meta']['closed']=='true','Terminal/accounting mismatch')
    return {'version':VERSION,'fixture_only':m['fixture_only'],'terminal_reason':terminal['reason'] if terminal else None,
            'planned_new_jobs':30,'recorded_new_jobs':recorded,'new_dispatches':snap['dispatches'],
            'new_outcomes':dict(Counter(outcomes[r['id']]['status'] for r in m['rows'] if r['id'] in outcomes)),
            'unreached_jobs':30-recorded,'historical_accepted_preserved':6,'budget':snap,
            'measured_model_scores':None if m['fixture_only'] else cards,
            'fixture_arithmetic_only':cards if m['fixture_only'] else None,
            'clinical_validation':False,'partner_compatibility':False,'untouched_confirmation':False}
