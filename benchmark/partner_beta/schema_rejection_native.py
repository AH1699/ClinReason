"""Prospective native decision sites for the one owner-approved held risk.

Frozen functions/files and snapshots remain unchanged. Four exact source-pinned
functions are projected in memory, replacing only their financial-map predicate
with the same named policy. Every other statement and native guard is retained.
This does not catch a denial, clear a flag, settle a charge or confer a permit.
"""
import ast
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import hashlib
import inspect
import textwrap
from unittest.mock import patch

from . import owned_coordinator_v1 as c
from . import shared_operator_v1 as op

SELF = 'benchmark/partner_beta/schema_rejection_native.py'
SITE_SPECS = (
    (c.OwnedCoordinator, '_ready', 'plan', '8f11f351075597adfa335118c6b6b6533cb401da30996ae62e0324af98ef606a'),
    (c.OwnedCoordinator, '_advance', 'plan', 'd680ff212a561870a14571853c2dd9fe13fb1d8791cefe650b8c321c58fc2757'),
    (op.Runtime, 'credential_supplier', 'reg.plan', '5784f60108dd7b5a9d17b6b92a1c6cbed6f89e0ac53c72f2e2972ad6f931fec2'),
    (op.Registry, 'next_slot', 'self.plan', 'ba3f4f10905c6130659669145d65aa589cba816a151c1a1e95f4c55560fc2b18'),
)
_ORIGINALS = {(owner, name): getattr(owner, name) for owner, name, _, _ in SITE_SPECS}
_PATTERN = ast.dump(ast.parse("snap['accounting']['financial_uncertainty']", mode='eval').body)


def blocking(native, actor, snapshot, plan, site):
    if not native.selected(plan):
        return bool(snapshot['accounting']['financial_uncertainty'])
    scope = native._scope
    record = actor.record if isinstance(actor, c.OwnedCoordinator) else actor.store.record
    c.p.require(scope is not None and record is scope['record'] and plan == scope['plan'],
                'Named policy outside exact installed native scope')
    native.record_boundary(record)
    native.journal_prefix().check(snapshot['events'])
    c.p.require(plan.get(native.carry.FIELD) == native.carry.binding(), 'Named native approval changed')
    result = native.carry.classify(snapshot, native.UID)
    return result['schema_rejection_carry']['blocking_financial_uncertainty']


def project_function(owner, name, plan_expr, wanted, predicate):
    original = _ORIGINALS[owner, name]
    raw = textwrap.dedent(inspect.getsource(original))
    c.p.require(hashlib.sha256(raw.encode()).hexdigest() == wanted,
                'Named native source boundary changed: ' + name)
    tree = ast.parse(raw); original_tree = deepcopy(tree); replaced = []
    class Projection(ast.NodeTransformer):
        def visit_Subscript(self, node):
            if ast.dump(node) != _PATTERN: return self.generic_visit(node)
            replaced.append(node)
            return ast.copy_location(ast.Call(func=ast.Name(id='_named_financial_block', ctx=ast.Load()),
                args=[ast.Name(id='self', ctx=ast.Load()), ast.Name(id='snap', ctx=ast.Load()),
                      ast.parse(plan_expr, mode='eval').body, ast.Constant(owner.__name__ + '.' + name)],
                keywords=[]), node)
    tree = Projection().visit(tree)
    c.p.require(len(replaced) == 1, 'Exactly one financial predicate per named method')
    class Restore(ast.NodeTransformer):
        def visit_Call(self, node):
            if isinstance(node.func, ast.Name) and node.func.id == '_named_financial_block':
                return deepcopy(replaced[0])
            return self.generic_visit(node)
    c.p.require(ast.dump(Restore().visit(deepcopy(tree))) == ast.dump(original_tree),
                'Native projection changed another statement')
    namespace = dict(original.__globals__); namespace['_named_financial_block'] = predicate
    exec(compile(ast.fix_missing_locations(tree), inspect.getsourcefile(original), 'exec'), namespace)
    result = namespace[name]
    result.__defaults__, result.__kwdefaults__ = original.__defaults__, original.__kwdefaults__
    return result


@contextmanager
def installed(native):
    c.p.require(native._scope is not None and native.selected(native._scope['plan']),
                'Named policy requires installed distinct scope')
    def predicate(actor, snapshot, plan, site):
        return blocking(native, actor, snapshot, plan, site)
    with ExitStack() as stack:
        for owner, name, expression, digest in SITE_SPECS:
            c.p.require(getattr(owner, name) is _ORIGINALS[owner, name], 'Native method already substituted')
            stack.enter_context(patch.object(owner, name,
                project_function(owner, name, expression, digest, predicate)))
        yield
