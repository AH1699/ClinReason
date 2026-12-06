"""Private persisted registration; real code with inert key/HTTP boundaries."""
from contextlib import ExitStack,redirect_stdout
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
import io,os,tempfile
from unittest.mock import patch
from benchmark.partner_beta import saved_extension_v1 as e
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from tests.saved_judge_fixtures_v1 import Harness as OldHarness,MemoryHistory


class RecordingHistory(e.history.DiskHistory):
    def __init__(self):self.data={};self.tables={};self.inventory=super().ledgers()
    def read(self,rel):
        result=super().read(rel);self.data[rel]=result;return result
    def rows(self,rel,expected):
        result=super().rows(rel,expected);self.tables[rel]=result;return result


class Harness(OldHarness):
    def __init__(self,plan,recording,guard,*,test_only=True):
        super().__init__(plan,recording);self.guard=guard;self.test_only=test_only
        self.time=datetime.fromisoformat(plan['price']['observed_at'])+timedelta(minutes=5)
    def __enter__(self):
        self.stack=ExitStack();self.root=Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root.chmod(0o700);self.directory=self.root/'store';self.directory.mkdir(mode=0o700)
        lock=self.root/'project.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        write_new(self.root/'plan.json',self.plan);self.plan=e.p.read(self.root/'plan.json');st=self.directory.stat()
        self.record={'version':e.VERSION,'plan':self.plan,'unit_id':'fictional-bounded-extension',
            'implementation':e.sources(),'test_only':self.test_only,
            'storage':{'directory':str(self.directory),'device':st.st_dev,'inode':st.st_ino,'owner_uid':st.st_uid,
                'lock_path':str(lock),'lock_inode':list(e.old.file_identity(lock))},
            'authorization':{'max_calls':len(self.plan['requests']),'reserve_usd':'2.000000','cap_usd':'50.000000',
                'minimum_remaining_usd':'10.000000','unit_seconds':7200,'local_work_room_seconds':180,
                'not_before':self.time.isoformat(),'valid_until':(self.time+timedelta(hours=2)).isoformat(),
                **{k:True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')}},
            'account':{'endpoint':e.old.ENDPOINT,'auth_style':'google_api_key','model':e.old.refs.MODEL}}
        write_new(self.root/'ready.json',{'record':self.record,'plan_file_sha256':e.p.digest(self.root/'plan.json')})
        self.identity=e.p.sha(self.record);self.credential_path=self.root/'credential.fixture'
        write_new(self.credential_path,{'fictional':True})
        self.binding={'registration_sha256':self.identity,'unit_id':self.record['unit_id'],
            'ready_path':str(self.root/'ready.json'),'ready_sha256':e.p.digest(self.root/'ready.json'),
            'plan_path':str(self.root/'plan.json'),'plan_sha256':e.p.digest(self.root/'plan.json'),
            'storage':deepcopy(self.record['storage']),'authorization':deepcopy(self.record['authorization']),
            'account':deepcopy(self.record['account']),'test_only':self.test_only,
            'credential_file':e.exact.verify(str(self.credential_path),e.exact.capture(self.credential_path))}
        self.stack.enter_context(patch.object(e,'TRUSTED_BINDING',self.binding))
        self.stack.enter_context(patch.object(e,'evidence_reader',return_value=self.reader))
        self.stack.enter_context(patch.object(e.source,'protected',return_value=self.guard))
        self.stack.enter_context(patch.object(e,'now',side_effect=lambda:self.time))
        self.stack.enter_context(patch('http.client.HTTPSConnection',side_effect=self.connection))
        self.stack.enter_context(patch('socket.create_connection',side_effect=AssertionError('No actual network')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=self.read_setting))
        self.stack.enter_context(patch.object(e.old,'run_authorized',side_effect=AssertionError('No previous executor')))
        self.wire=[];return self
    def read_setting(self,path,name,*,environ,secret):
        assert Path(path)==self.credential_path and name=='GEMINI_API_KEY' and environ=={} and secret is True
        return self.credential(self.record['account'])
    def connection(self,*args,**kwargs):
        connection=super().connection(*args,**kwargs);request=connection.request
        def observed(method,path,body,headers):self.wire.append(body);return request(method,path,body,headers)
        connection.request=observed;return connection
    def run(self):
        # Even test_only=False stays private and inert; never a measured artifact.
        with redirect_stdout(io.StringIO()):return e.run_authorized(self.identity)
