"""Persisted private plan/ready fixtures; all network/key behavior is inert."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
import os
import io
import tempfile
from unittest.mock import patch

from benchmark.partner_beta import saved_judge_v2 as v
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from tests.saved_judge_fixtures_v1 import Harness as PreviousHarness, MemoryHistory


class Harness(PreviousHarness):
    def __init__(self, plan, source, *, test_only=True):
        super().__init__(plan,source)
        self.test_only=test_only
        # Frozen public evidence is not renewed by an offline test clock.
        self.time=datetime.fromisoformat(plan['price']['observed_at'])+timedelta(minutes=1)

    def __enter__(self):
        self.stack=ExitStack();self.root=Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root.chmod(0o700);self.directory=self.root/'store';self.directory.mkdir(mode=0o700)
        lock=self.root/'project.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        # This real JSON persistence sorts nested maps, reproducing the failed-v1 boundary.
        write_new(self.root/'plan.json',self.plan);self.plan=v.p.read(self.root/'plan.json')
        st=self.directory.stat()
        self.record={'version':v.VERSION,'plan':self.plan,'unit_id':'fictional-persisted-judge-unit',
            'implementation':v.sources(),'test_only':self.test_only,
            'storage':{'directory':str(self.directory),'device':st.st_dev,'inode':st.st_ino,'owner_uid':st.st_uid,
                'lock_path':str(lock),'lock_inode':list(v.prior.file_identity(lock))},
            'authorization':{'max_calls':12,'reserve_usd':'2.000000','cap_usd':'50.000000','unit_seconds':3600,
                'local_work_room_seconds':180,'no_successor':True,
                'not_before':(self.time-timedelta(minutes=1)).isoformat(),'valid_until':(self.time+timedelta(hours=1)).isoformat()},
            'account':{'endpoint':v.prior.ENDPOINT,'auth_style':'google_api_key','model':v.prior.refs.MODEL}}
        write_new(self.root/'ready.json',{'record':self.record,'plan_file_sha256':v.p.digest(self.root/'plan.json')})
        self.identity=v.p.sha(self.record)
        self.credential_path=self.root/'credentials.fixture'
        write_new(self.credential_path,{'no_real_credentials':True})
        self.binding={'registration_sha256':self.identity,'ready_path':str(self.root/'ready.json'),
            'ready_sha256':v.p.digest(self.root/'ready.json'),'plan_path':str(self.root/'plan.json'),
            'plan_sha256':v.p.digest(self.root/'plan.json'),'unit_id':self.record['unit_id'],
            'storage':deepcopy(self.record['storage']),'account':deepcopy(self.record['account']),
            'authorization':deepcopy(self.record['authorization']),'test_only':self.test_only,
            'credential_file':v.credential_identity(self.credential_path)}
        # Only trusted FILE METADATA is substituted. Real ProductionResolver,
        # loader, Runtime, credential function, guards and public entry execute.
        self.stack.enter_context(patch.object(v,'TRUSTED_BINDING',self.binding))
        self.resolver=v.ProductionResolver()
        self.stack.enter_context(patch.object(v,'evidence_reader',return_value=self.reader))
        self.stack.enter_context(patch.object(v,'now',side_effect=lambda:self.time))
        self.stack.enter_context(patch('http.client.HTTPSConnection',side_effect=self.connection))
        self.stack.enter_context(patch('socket.create_connection',side_effect=AssertionError('Real network forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=self.read_setting))
        self.stack.enter_context(patch.object(v.prior,'run_authorized',side_effect=AssertionError('No v1 live rerun')))
        self.stack.enter_context(patch.object(v.failed,'run',side_effect=AssertionError('No failed unit restart')))
        self.wire=[];self.markers=[]
        return self

    def read_setting(self,path,name,*,environ,secret):
        assert Path(path)==self.credential_path and name=='GEMINI_API_KEY' and environ=={} and secret is True
        return self.credential(self.record['account'])

    def connection(self,*args,**kwargs):
        conn=super().connection(*args,**kwargs);request=conn.request
        def observed(method,path,body,headers):
            self.wire.append(body)
            return request(method,path,body,headers)
        conn.request=observed
        return conn

    def run(self):
        # With a production-shaped false test flag, inert journal events must
        # not be presented to the operator as a real paid admission.
        output=io.StringIO()
        try:
            with redirect_stdout(output):return v.run_authorized(self.identity)
        finally:self.markers.append(output.getvalue())
