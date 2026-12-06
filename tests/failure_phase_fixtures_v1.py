"""Fictional temporary lower-boundary fixtures; no real network or credentials."""
from copy import deepcopy
from datetime import timedelta
import json
from unittest.mock import patch

from benchmark.partner_beta import failure_phase_v1 as n
from tests.finer_production_fixtures_v2 import BoundaryHarness as ExistingHarness
from tests.finer_production_fixtures_v1 import Connection as ExistingConnection, Response as ExistingResponse
from tests.finer_boundary_fixtures_v1 import evidence_scope
from tests.test_atomic_admission_v1 import REAL_CONNECT

OLD_ATTEMPT=n.old.HTTPAttempt
FRESH=n.Runtime.fresh
SECRET='FICTIONAL_SECRET_MARKER_not_a_key https://fake.invalid/?key=FICTIONAL body=FICTIONAL header=FICTIONAL'


class SecretNamedFixtureError(RuntimeError):
    def __str__(self):raise AssertionError('Exception formatting is forbidden in this fixture')
    def __repr__(self):raise AssertionError('Exception repr is forbidden in this fixture')


class Harness(ExistingHarness):
    def __init__(self,data,inventory,*,legacy=False):
        super().__init__(data,inventory)
        self.legacy=legacy;self.attempts=[];self.fresh_counts=[];self.guard_fault=None;self.guard_fired=False
        self.suppress_diagnostics=False
    def __enter__(self):
        super().__enter__()
        self.record['test_only']=True;self.identity=n.p.sha(self.record)
        self.stack.enter_context(patch.object(n.base,'Runtime',n.Runtime))
        h=self;parent=OLD_ATTEMPT if self.legacy else n.HTTPAttempt
        class ObservedAttempt(parent):
            def __init__(self,registry):
                super().__init__(registry);h.attempts.append(self);h.fresh_counts.append(0)
                if h.suppress_diagnostics and not h.legacy:self.registry.trace=None
        self.stack.enter_context(patch.object(n.old,'HTTPAttempt',ObservedAttempt))
        def fresh(rt,*args,**kwargs):
            if h.attempts:
                h.fresh_counts[-1]+=1
                trace=getattr(h.attempts[-1].registry,'trace',None)
                if trace and trace.phase==h.guard_fault and not h.guard_fired:
                    h.guard_fired=True;h.now+=timedelta(seconds=3361)
            return FRESH(rt,*args,**kwargs)
        self.stack.enter_context(patch.object(n.Runtime,'fresh',fresh))
        return self
    def connection(self,host,port,timeout):
        original=super().connection(host,port,timeout)
        replacement=Connection(self,original.pos);self.connections[-1]=replacement
        return replacement
    def rows(self):
        path=self.directory/'finer-execution.sqlite'
        if not path.exists():return []
        with REAL_CONNECT(path) as db:return [json.loads(r[0]) for r in db.execute('SELECT data FROM requests ORDER BY pos')]
    def claims(self):
        with REAL_CONNECT(self.directory/'claims.sqlite') as db:return [json.loads(r[0]) for r in db.execute('SELECT data FROM claims')]
    def deny_failure_write(self):
        # Real temporary SQLite failure at the state-write boundary, not a fake
        # transport result or replacement registry transition.
        with REAL_CONNECT(self.directory/'finer-execution.sqlite') as db:
            db.execute("CREATE TRIGGER fail_unknown BEFORE UPDATE ON requests WHEN NEW.data LIKE '%\"state\":\"unknown\"%' BEGIN SELECT RAISE(ABORT,'FICTIONAL_SECRET_MARKER_failure_write'); END")


class Connection(ExistingConnection):
    def request(self,*args,**kwargs):
        super().request(*args,**kwargs)
        if self.h.fail.get(self.pos)=='secret_request':raise SecretNamedFixtureError(SECRET)
    def getresponse(self):
        self.h.trigger('getresponse',self.pos)
        if self.h.fail.get(self.pos)=='getresponse':raise ConnectionError(SECRET)
        return Response(self.h,self.pos)
    def close(self):
        super().close()
        if getattr(self.h,'secret_close',False):raise SecretNamedFixtureError(SECRET)


class Response(ExistingResponse):
    def read(self,limit):
        if self.h.fail.get(self.pos)=='read_error':raise OSError(SECRET)
        return super().read(limit)


def summary(h,result=None):
    rows=h.rows();claims=h.claims()
    return {'fixture_only':True,'real_provider_calls':0,'real_credentials_read':False,
        'temporary_storage_only':True,'states':[r['state'] for r in rows],
        'diagnostics':[n.detail(r['failure']) for r in rows],
        'allocations':[r['exposure'] for r in rows],
        'dispatch_intents':sum(r['state'] in ('dispatched','accepted','rejected','unknown') for r in rows),
        'inert_http_requests':len(h.sent),'inert_connections':len(h.calls),
        'claim_states':[c['state'] for c in claims],'claim_reserves':[c['reserve'] for c in claims],
        'outer_retained_usd':None if result is None else result['budget']['outer_retained_reserve_usd'],
        'automatic_retry':False,'budget_is_real':False}
