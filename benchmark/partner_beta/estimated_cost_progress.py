"""Future-only loop decision under the approved retained-risk estimate policy.

The original projection and its financial flags remain unchanged. This opt-in
adapter is not installed by import and cannot admit or dispatch work. A native
installation must bind it to the new finite plan and verify the complete path.
"""
from contextlib import contextmanager
from copy import deepcopy
from unittest.mock import patch

from . import estimated_cost_admission as policy
from . import shared_operator_v1 as operator

VERSION = 'estimated-cost-progress-1'
FIELD = 'estimated_cost_progress'
SELF = 'benchmark/partner_beta/estimated_cost_progress.py'
UID = 'saved-assessment-discrimination-v1'
SOURCE = 'benchmark/partner_beta/shared_operator_v1.py'
SOURCE_SHA = '803da026825fb0c3cd1ccd8aab867cc41262b0ff594c3923b2def9f55e436e81'
require = policy.p.require
_SNAPSHOT = operator.Registry.snapshot


def binding():
    require(policy.p.digest(policy.p.ROOT/SOURCE) == SOURCE_SHA, 'Original progress source changed')
    return {'version': VERSION, 'unit_id': UID, 'source_sha256': {
        SOURCE: SOURCE_SHA, SELF: policy.p.digest(policy.p.ROOT/SELF)}}


def project(original, snapshot, run_id, assessment):
    """Apply an already computed policy decision, retaining its original flag."""
    require(run_id == UID and original['owned_accounting'] == snapshot['accounting'],
            'One exact prospective snapshot required')
    unit = snapshot['tables']['units'].get(run_id)
    require(unit is not None and unit['state'] == 'running', 'Only active progress; closed history unchanged')
    decision = assessment['estimated_cost_policy']
    require(decision['original_uncertainty_retained'] is True and decision['hold_released'] is False and
            decision['actual_charges_unknown'] is True and
            type(decision['blocking_financial_uncertainty']) is bool and
            decision['blocking_financial_uncertainty'] == bool(decision['blocking_reasons']),
            'Exact conservative decision contract required')
    own = [r for r in snapshot['tables']['requests'].values() if r['unit'] == run_id]
    # This check is after a completed exchange, never permission to continue an
    # in-flight/uncertain/rejected request even if a caller mislabels policy.
    unfinished = any(r['state'] != 'accepted' for r in own)
    out = deepcopy(original)
    out['historical_projection_halted'] = original['halted']
    out['halted'] = decision['blocking_financial_uncertainty'] or unfinished
    out[FIELD] = deepcopy(decision)
    return out


@contextmanager
def installed(native):
    """Scoped native adapter; no implicit installation, old plans delegate."""
    expected = binding(); scope = native._scope
    require(scope is not None and native.UID == UID and native.selected(scope['plan']) and
            scope['plan']['manifest'].get(FIELD) == expected and
            native.carry is policy and operator.Registry.snapshot is _SNAPSHOT,
            'Exact new plan/scope and unchanged native method required')

    def snapshot(registry):
        if not native.selected(registry.plan):
            return _SNAPSHOT(registry)
        require(registry.uid == UID and registry.plan == scope['plan'] and
                registry.store.record is scope['record'] and
                operator._RUNNING.get(UID) is registry.runtime,
                'Unbound prospective progress')
        native.record_boundary(registry.store.record)
        snap = registry.store.snapshot()
        native.journal_prefix().check(snap['events'])
        rows = registry._requests(snap)
        original = operator.projection_snapshot(registry.registration, snap, rows, registry.closed)
        unit = snap['tables']['units'].get(UID)
        if registry.closed is not None or unit is None or unit['state'] != 'running':
            return original
        require(registry.plan.get(policy.FIELD) == policy.binding(), 'Estimate authority drift')
        return project(original, snap, UID, policy.classify(snap, UID))

    with patch.object(operator.Registry, 'snapshot', snapshot):
        yield
