"""Inert lower-boundary measurement helpers; never a production enrollment."""
from contextlib import ExitStack,contextmanager
from copy import deepcopy
from time import perf_counter
from unittest.mock import patch
import json

from benchmark.partner_beta import finer_boundary_v1 as opt
from tests.finer_production_fixtures_v2 import BoundaryHarness
from tests.test_atomic_admission_v1 import saved_fixture_evidence

base=opt.base
BASE_RUNTIME=base.Runtime


def evidence_scope():
    data,_=saved_fixture_evidence()
    # The actual project now also has a CLOSED own coordinator. These fixtures
    # use the declared historical eighteen plus their OWN temporary coordinator.
    # This is never a live liability view or permission to omit a real claim.
    policy=json.loads(data[opt.liability.POLICY][0])
    return data,tuple(sorted(policy['ledger_inventory_sha256']))


@contextmanager
def runtime_choice(optimized):
    with patch.object(base,'Runtime',opt.Runtime if optimized else BASE_RUNTIME):yield


@contextmanager
def counted(h):
    counts={'snapshot_calls':0,'derive_calls':0,'historical_reader_calls':0,'historical_bytes_read':0,
            'inventory_calls':0,'fresh_calls':0}
    rawread=h.reader.read;rawledger=h.reader.ledgers
    snapshot=opt.liability._snapshot;derive=opt.liability._derive
    def read(rel):
        value=rawread(rel);counts['historical_reader_calls']+=1;counts['historical_bytes_read']+=len(value[0]);return value
    def ledgers():counts['inventory_calls']+=1;return rawledger()
    def snap(*a,**k):counts['snapshot_calls']+=1;return snapshot(*a,**k)
    def deriv(*a,**k):counts['derive_calls']+=1;return derive(*a,**k)
    with ExitStack() as stack:
        stack.enter_context(patch.object(h.reader,'read',side_effect=read))
        stack.enter_context(patch.object(h.reader,'ledgers',side_effect=ledgers))
        stack.enter_context(patch.object(opt.liability,'_snapshot',side_effect=snap))
        stack.enter_context(patch.object(opt.liability,'_derive',side_effect=deriv))
        yield counts


def measured_first_request(data,inventory,optimized,*,reader_setup=None):
    """Time an actual shared HTTPAttempt.exchange with only lower seams inert.

    Setup/admission and the planned second-slot credential failure are outside
    the measured interval. Both variants execute the same complete first slot,
    close the simulated unit and retain its envelope. No real ledger is opened RW.
    """
    with BoundaryHarness(data,inventory) as h,runtime_choice(optimized):
        if reader_setup:reader_setup(h)
        h.fail[1]='credential'
        exchange=base.old.HTTPAttempt.exchange;measurements=[]
        def measured(attempt,*args,**kw):
            slot=args[2]
            if slot!=0:return exchange(attempt,*args,**kw)
            with counted(h) as counts:
                fresh=attempt.runtime.fresh
                def boundary(*a,**k):counts['fresh_calls']+=1;return fresh(*a,**k)
                with patch.object(attempt.runtime,'fresh',side_effect=boundary):
                    start=perf_counter();row=exchange(attempt,*args,**kw);elapsed=perf_counter()-start
                measurements.append({'wall_seconds':elapsed,**counts,'state':row['state'],
                    'payload_sha256':row['payload_sha256'],'value_sha256':opt.p.sha(row['value']),
                    'billing':deepcopy(row['billing'])})
                return row
        with patch.object(base.old.HTTPAttempt,'exchange',measured):result=h.run()
        assert len(h.sent)==1 and len(measurements)==1
        assert [r['state'] for r in result['budget']['requests']]==['accepted','not_sent']
        return {**measurements[0],'optimized':optimized,'lower_http_sends':len(h.sent),
            'fixture_only':True,'provider_calls':0,'credential_source':'inert',
            'measurement_scope':'first complete shared HTTPAttempt.exchange only; setup/closure excluded',
            'simulated_outer_retained_usd':result['budget']['outer_retained_reserve_usd']}
