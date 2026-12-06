"""Prospective clock tests in the existing private coordinator/HTTP harness."""
from datetime import timedelta
from unittest.mock import patch
from benchmark.partner_beta import transport_timing_v1 as n
from tests.failure_phase_fixtures_v1 import Harness as Previous,evidence_scope,summary,REAL_CONNECT


class Harness(Previous):
    def __init__(self,data,inventory,*,legacy=False):
        super().__init__(data,inventory);self.legacy_timing=legacy
        self.mono=10_000_000_000;self.transport_us=0;self.validation_us=0;self.decode_us=0
        self.clock_fault=None;self.source_drift=False;self.budget_fault=False;self.fresh_phases=[]
        self.fail[1]='credential'  # One exercised HTTP request; no broad fixture run.

    def advance(self,microseconds):
        self.now+=timedelta(microseconds=microseconds);self.mono+=microseconds*1000

    def __enter__(self):
        super().__enter__();h=self
        self.stack.enter_context(patch.object(n.base,'Runtime',n.prior.Runtime if self.legacy_timing else n.Runtime))
        parent=n.prior.HTTPAttempt if self.legacy_timing else n.HTTPAttempt
        class Observed(parent):
            def __init__(self,registry):
                super().__init__(registry);h.attempts.append(self);h.fresh_counts.append(0)
        self.stack.enter_context(patch.object(n.old,'HTTPAttempt',Observed))
        self.stack.enter_context(patch.object(n.Runtime,'monotonic_ns',lambda rt:h.mono))
        fresh=n.prior.boundary.Runtime.fresh
        def observed(rt,*args,**kwargs):
            phase=h.attempts[-1].registry.trace.phase if h.attempts else None
            if h.attempts:h.fresh_counts[-1]+=1;h.fresh_phases.append(phase)
            if phase=='post_response_guard':h.advance(h.validation_us)
            total=rt.outer_total
            if phase=='post_response_guard' and h.budget_fault:rt.outer_total+=1
            try:return fresh(rt,*args,**kwargs)
            finally:rt.outer_total=total
        self.stack.enter_context(patch.object(n.prior.Runtime,'fresh',observed))
        decoder=n.base.prior.decode
        def decode(*args):
            result=decoder(*args)
            if h.decode_us:h.advance(h.decode_us)
            return result
        self.stack.enter_context(patch.object(n.base.prior,'decode',decode))
        sample=n.Timing._sample
        def clock_sample(timing):
            capture=set(timing.points)=={'request_start'}
            if capture and h.clock_fault:
                fault=h.clock_fault;h.clock_fault=None
                if fault=='unavailable':raise OSError('fictional-clock-unavailable')
                wall,mono=h.now,h.mono
                try:
                    if fault=='wall_reverse':h.now=timing.points['request_start'][0]-timedelta(microseconds=1)
                    elif fault=='unzoned':h.now=h.now.replace(tzinfo=None)
                    elif fault=='wall_drift':h.now+=timedelta(seconds=2)
                    elif fault=='mono_reverse':h.mono=timing.points['request_start'][1]-1
                    elif fault=='mono_bool':h.mono=True
                    return sample(timing)
                finally:h.now,h.mono=wall,mono
            return sample(timing)
        self.stack.enter_context(patch.object(n.Timing,'_sample',clock_sample))
        original_read=None
        # Keep the concrete existing response implementation; the lower read
        # boundary advances fictional clocks instead of sleeping or networking.
        from tests.finer_production_fixtures_v1 import Response
        original_read=Response.read
        def read(response,limit):
            h.advance(h.transport_us)
            return original_read(response,limit)
        self.stack.enter_context(patch.object(Response,'read',read))
        return self
