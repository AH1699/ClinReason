"""Compose the approved estimate policy at the four existing native gates.

No source rewrite or statement replacement: copy the already source-checked
projected function with a scoped predicate. Nonselected plans retain the exact
previous predicate; installation is nested and fully restored on exit.
"""
from contextlib import contextmanager, ExitStack
from types import FunctionType
from unittest.mock import patch

from . import schema_rejection_native as prior

SELF = 'benchmark/partner_beta/estimated_cost_native.py'
c = prior.c


def blocking(native, actor, snapshot, plan, site, previous_predicate):
    if not native.selected(plan):
        return previous_predicate(actor, snapshot, plan, site)
    scope = native._scope
    record = actor.record if isinstance(actor, c.OwnedCoordinator) else actor.store.record
    c.p.require(scope is not None and record is scope['record'] and plan == scope['plan'],
                'Estimate policy outside exact installed native scope')
    native.record_boundary(record); native.journal_prefix().check(snapshot['events'])
    c.p.require(plan.get(native.carry.FIELD) == native.carry.binding(), 'Estimated-cost approval changed')
    result = native.carry.classify(snapshot, native.UID)
    return result['estimated_cost_policy']['blocking_financial_uncertainty']


@contextmanager
def installed(native):
    c.p.require(native._scope is not None and native.selected(native._scope['plan']),
                'Estimate policy requires a bounded installed scope')
    with ExitStack() as stack:
        for owner, name, expression, digest in prior.SITE_SPECS:
            current = getattr(owner, name)
            expected = prior.project_function(owner, name, expression, digest, lambda *args: True)
            c.p.require(current.__code__ == expected.__code__ and
                        callable(current.__globals__.get('_named_financial_block')),
                        'Exact prior native projection required: ' + name)
            previous_predicate = current.__globals__['_named_financial_block']
            def predicate(actor, snapshot, plan, site, previous_predicate=previous_predicate):
                return blocking(native, actor, snapshot, plan, site, previous_predicate)
            namespace = {**current.__globals__, '_named_financial_block': predicate}
            if owner is c.OwnedCoordinator:
                # The prior projection copied module globals at its installation.
                # Both controller methods (including _advance's inner apply)
                # must see the currently installed validator, just as the original
                # module-backed methods do. The current validator delegates old
                # plans to their original handlers; no validation is bypassed.
                namespace['validate_plan'] = c.validate_plan
            projected = FunctionType(current.__code__, namespace, current.__name__,
                                     current.__defaults__, current.__closure__)
            projected.__kwdefaults__ = current.__kwdefaults__
            stack.enter_context(patch.object(owner, name, projected))
        yield
