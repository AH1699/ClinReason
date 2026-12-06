"""Persisted private plan/ready fixtures; all network/key behavior is inert."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import os
import tempfile
from unittest.mock import patch

from benchmark.partner_beta import saved_judge_v2 as v
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from tests.saved_judge_fixtures_v1 import Harness as PreviousHarness, MemoryHistory


class Harness(PreviousHarness):
    def __enter__(self):
        self.stack=ExitStack();self.root=Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root.chmod(0o700);self.directory=self.root/'store';self.directory.mkdir(mode=0o700)
        lock=self.root/'project.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        # This real JSON persistence sorts nested maps, reproducing the failed-v1 boundary.
        write_new(self.root/'plan.json',self.plan);self.plan=v.p.read(self.root/'plan.json')
        st=self.directory.stat()
        self.record={'version':v.VERSION,'plan':self.plan,'unit_id':'fictional-persisted-judge-unit',
            'implementation':v.sources(),'test_only':True,
            'storage':{'directory':str(self.directory),'device':st.st_dev,'inode':st.st_ino,'owner_uid':st.st_uid,
                'lock_path':str(lock),'lock_inode':list(v.prior.file_identity(lock))},
            'authorization':{'max_calls':12,'reserve_usd':'2.000000','cap_usd':'50.000000','unit_seconds':3600,
                'local_work_room_seconds':180,'no_successor':True,
                'not_before':(self.time-timedelta(minutes=1)).isoformat(),'valid_until':(self.time+timedelta(hours=1)).isoformat()},
            'account':{'endpoint':v.prior.ENDPOINT,'auth_style':'google_api_key','model':v.prior.refs.MODEL}}
        write_new(self.root/'ready.json',{'record':self.record,'plan_file_sha256':v.p.digest(self.root/'plan.json')})
        self.identity=v.p.sha(self.record)
        self.resolver=v.FixtureResolver(self.root/'ready.json',v.p.digest(self.root/'ready.json'))
        self.stack.enter_context(patch.object(v,'evidence_reader',return_value=self.reader))
        self.stack.enter_context(patch.object(v,'now',side_effect=lambda:self.time))
        self.stack.enter_context(patch.object(v,'secure_credential',side_effect=self.credential))
        self.stack.enter_context(patch('http.client.HTTPSConnection',side_effect=self.connection))
        self.stack.enter_context(patch('socket.create_connection',side_effect=AssertionError('Real network forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('Real key forbidden')))
        self.stack.enter_context(patch.object(v.prior,'run_authorized',side_effect=AssertionError('No v1 live rerun')))
        self.stack.enter_context(patch.object(v.failed,'run',side_effect=AssertionError('No failed unit restart')))
        self.wire=[]
        return self

    def connection(self,*args,**kwargs):
        conn=super().connection(*args,**kwargs);request=conn.request
        def observed(method,path,body,headers):
            self.wire.append(body)
            return request(method,path,body,headers)
        conn.request=observed
        return conn

    def run(self):return v.run_authorized(self.identity,runtime=self.resolver)
