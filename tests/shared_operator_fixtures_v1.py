"""Two exact fresh synthetic installations; no old test suite is invoked."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
import sqlite3

from benchmark.partner_beta import shared_operator_v1 as op
from tests import test_owned_coordinator_v1 as foundation


@contextmanager
def installed(snapshot):
    # Reuse the accepted private installer, NOT its tests or any stopped helper.
    # No unit is admitted by this installer. Final source/plan registration occurs
    # before the first claim; all files are under its new isolated temp root.
    op.p.require(not foundation.CONTEXT and not op._SYNTHETIC_OPERATORS,'Another test authority exists')
    foundation.CONTEXT={'snapshot':snapshot}
    env=None
    try:
        env=foundation.Environment('shared-join',reserves=('8.000000','2.000000'))
        op.p.require(env.ids==op.NAMES,'Exact new run identities')
        source=op.sources();plans=deepcopy(env.plans)
        for uid,plan in plans.items():
            plan['sources_sha256']=source
            plan['manifest']['operator_config']['unit_max_calls']=op.CEILINGS[uid]
            plan['binding']['manifest_sha256']=op.p.sha(plan['manifest'])
            plan['coverage']=op.coverage.plan_binding(uid,plan['manifest'])
        record=replace(env.record,plans_json=op.p.encoded(plans),source_json=op.p.encoded(source))
        env.plans=plans;env.record=record
        # Metadata is unchanged; no existing/consumed claim is adopted or reset.
        op.owned._ISOLATED_INSTALLATIONS[env.project]=record
        for uid in op.NAMES:op._SYNTHETIC_OPERATORS[uid]=op._Entry(uid,record)
        yield env
    finally:
        for uid in op.NAMES:op._SYNTHETIC_OPERATORS.pop(uid,None)
        if env is not None:op.owned._ISOLATED_INSTALLATIONS.pop(env.project,None)
        foundation.CONTEXT=None
