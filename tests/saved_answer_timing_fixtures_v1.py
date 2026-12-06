"""Persisted fictional enrollment, actual saved-answer guards, inert last seams."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
import http.client,os,socket,sqlite3,tempfile
from unittest.mock import patch
from benchmark import local_settings
from benchmark.partner_beta import saved_answer_timing_v1 as n
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from tests.saved_judge_fixtures_v1 import Harness as Previous
from tests.saved_extension_v1_fixtures import RecordingHistory

e=n.e
CONNECT=sqlite3.connect
OBSERVATIONS=[]
PARENT='data/audit/partner_beta_handoff_summary_v2_verified.json'
PARENT_SHA='a111de5effe63a2f99ffbaa8abff296e53a935b9a13f635929b5b8a9597bdc23'


def preservation():
    p=n.p;p.require(p.digest(p.ROOT/PARENT)==PARENT_SHA,'Current handoff seal changed')
    proof=p.read(p.ROOT/PARENT)
    pins={**proof['inherited_protected_sha256'],**proof['artifact_sha256'],PARENT:PARENT_SHA}
    p.require(all(p.digest(p.ROOT/f)==h for f,h in pins.items()),'Protected source changed')
    ledgers={f:p.digest(p.ROOT/f) for f in n.timing.base.atomic.liability.DiskEvidence().ledgers()}
    p.require(ledgers==proof['actual_ledger_inventory_sha256'],'Current real ledger changed')
    return {'files':pins,'ledgers':ledgers,'cost':proof['cost']}


def history_fixture():
    # Explicit historical 22-ledger context, not today's actual 24-ledger budget.
    guard=e.source.protected();recording=RecordingHistory()
    recording.inventory=tuple(sorted(guard['ledgers']))
    recording.ledgers=lambda:recording.inventory
    anchor,_=e.history.inspect(recording,e.now)
    return guard,recording,anchor


class Harness(Previous):
    def __init__(self,plan,recording,guard,*,allow=1):
        super().__init__(plan,recording);self.guard=guard;self.allow=allow
        self.time=datetime.fromisoformat(plan['price']['observed_at'])+timedelta(minutes=5)
        self.mono=10_000_000_000;self.transport_us=0;self.validation_us=0;self.decode_us=0
        self.clock_fault=None;self.source_fault=False;self.wire=[];self.attempts=[];self.sql_calls=0
        self.after_response=lambda:self.advance(self.transport_us)

    def advance(self,us):self.time+=timedelta(microseconds=us);self.mono+=us*1000

    def __enter__(self):
        self.stack=ExitStack();self.root=Path(self.stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-saved-timing-'))).resolve()
        self.root.chmod(0o700);self.directory=self.root/'store';self.directory.mkdir(mode=0o700)
        lock=self.root/'project.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        write_new(self.root/'plan.json',self.plan);self.plan=n.p.read(self.root/'plan.json');st=self.directory.stat()
        self.record={'version':n.VERSION,'plan':self.plan,'unit_id':'fictional-saved-answer-timing',
            'implementation':n.sources(),'test_only':True,'timing_protocol':n.protocol(),
            'storage':{'directory':str(self.directory),'device':st.st_dev,'inode':st.st_ino,'owner_uid':st.st_uid,
                'lock_path':str(lock),'lock_inode':list(e.old.file_identity(lock))},
            'authorization':{'max_calls':24,'reserve_usd':'2.000000','cap_usd':'50.000000',
                'minimum_remaining_usd':'10.000000','unit_seconds':7200,'local_work_room_seconds':180,
                'not_before':self.time.isoformat(),'valid_until':(self.time+timedelta(hours=2)).isoformat(),
                **{k:True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')}},
            'account':{'endpoint':e.old.ENDPOINT,'auth_style':'google_api_key','model':e.old.refs.MODEL}}
        write_new(self.root/'ready.json',{'record':self.record,'plan_file_sha256':n.p.digest(self.root/'plan.json')})
        self.identity=n.p.sha(self.record);self.credential_path=self.root/'credential.fixture'
        write_new(self.credential_path,{'fictional':True})  # No key value in this metadata marker.
        self.binding={'registration_sha256':self.identity,'unit_id':self.record['unit_id'],
            'ready_path':str(self.root/'ready.json'),'ready_sha256':n.p.digest(self.root/'ready.json'),
            'plan_path':str(self.root/'plan.json'),'plan_sha256':n.p.digest(self.root/'plan.json'),
            'storage':deepcopy(self.record['storage']),'authorization':deepcopy(self.record['authorization']),
            'account':deepcopy(self.record['account']),'test_only':True,'fixture_root':str(self.root),
            'credential_file':e.exact.verify(str(self.credential_path),e.exact.capture(self.credential_path))}
        self.stack.enter_context(patch.object(n,'TRUSTED_BINDING',self.binding))
        self.stack.enter_context(patch.object(n,'evidence_reader',return_value=self.reader))
        self.stack.enter_context(patch.object(e.source,'protected',return_value=self.guard))
        self.stack.enter_context(patch.object(n,'now',side_effect=lambda:self.time))
        self.stack.enter_context(patch.object(n.Runtime,'monotonic_ns',lambda rt:self.mono))
        self.stack.enter_context(patch.object(n,'offline_connection',side_effect=self.connection))
        self.stack.enter_context(patch.object(n,'offline_credential',side_effect=self.read_setting))
        attempt_init=n.HTTPAttempt.__init__
        def initialized(attempt,unit):
            attempt_init(attempt,unit);self.attempts.append(attempt);self.runtime=unit.rt;self.unit=unit
        self.stack.enter_context(patch.object(n.HTTPAttempt,'__init__',initialized))
        self.forbidden={}
        for obj,name in ((socket,'socket'),(socket,'create_connection'),(http.client,'HTTPSConnection'),(local_settings,'read_setting')):
            self.forbidden[name]=self.stack.enter_context(patch.object(obj,name,side_effect=AssertionError('No actual key/network')))
        self.stack.enter_context(patch.object(sqlite3,'connect',side_effect=self.connect))
        fresh=e.Runtime.fresh
        def observed(rt,*,before_dispatch=True):
            if not before_dispatch:self.advance(self.validation_us)
            return fresh(rt,before_dispatch=before_dispatch)
        self.stack.enter_context(patch.object(n.Runtime,'fresh',observed))
        decode=e.old.decode
        def decoded(*args):
            value=decode(*args);self.advance(self.decode_us);return value
        self.stack.enter_context(patch.object(e.old,'decode',decoded))
        sample=n.timing.Timing._sample
        def sampled(t):
            if set(t.points)=={'request_start'} and self.clock_fault:
                fault=self.clock_fault;self.clock_fault=None;wall,mono=self.time,self.mono
                try:
                    if fault=='missing':raise OSError('fixture-clock-unavailable')
                    if fault=='reverse':self.time=t.points['request_start'][0]-timedelta(microseconds=1)
                    if fault=='unzoned':self.time=self.time.replace(tzinfo=None)
                    if fault=='skew':self.time+=timedelta(seconds=2)
                    if fault=='mono':self.mono=True
                    return sample(t)
                finally:self.time,self.mono=wall,mono
            return sample(t)
        self.stack.enter_context(patch.object(n.Timing,'_sample',sampled))
        return self

    def connect(self,database,*args,**kwargs):
        raw=str(database).split('?')[0].removeprefix('file:');path=Path(raw).resolve()
        assert path.is_relative_to(self.root),'No actual ledger SQL access in fixture'
        self.sql_calls+=1;return CONNECT(database,*args,**kwargs)

    def read_setting(self,path,name,*,environ,secret):
        assert Path(path)==self.credential_path and name=='GEMINI_API_KEY' and environ=={} and secret is True
        if len(self.sent)>=self.allow:raise ValueError('Finite fixture stop; no refill')
        return self.credential(self.record['account'])

    def connection(self,*args,**kwargs):
        conn=super().connection(*args,**kwargs);request=conn.request
        def observed(method,path,body,headers):self.wire.append(body);return request(method,path,body,headers)
        conn.request=observed;return conn

    def run(self):return n.run_fixture(self.identity)

    def __exit__(self,*args):
        OBSERVATIONS.append({'real_boundary_counts':{k:v.call_count for k,v in self.forbidden.items()},
            'inert_http_calls':len(self.sent),'temporary_sql_calls':self.sql_calls})
        return super().__exit__(*args)
