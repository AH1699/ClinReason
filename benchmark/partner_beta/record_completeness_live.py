"""One distinct eight-answer bilingual test using the existing owned coordinator/sender.

Only the two approved closed risks are carried without settlement. Original generations remain untouched.
check/replay are read-only; activation additionally requires saved offline proof.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import json
import sys
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import corrected_report_live as previous
from . import estimated_cost_admission as carry
from . import record_completeness_wire as batch
from . import estimated_cost_native as native_policy
from . import google_usage_accounting as accounting

prototype = previous.prototype
c, s, p, op, epoch, h = previous.c, previous.s, previous.p, previous.op, previous.epoch, previous.h
archive, closed, latch, offline = previous.archive, previous.closed, previous.latch, previous.offline
JournalReadConnection, JournalPrefix = prototype.JournalReadConnection, prototype.JournalPrefix
VERSION = 'record-completeness-live-1'
UID = 'record-completeness-bilingual-v1'
SELF = 'benchmark/partner_beta/record_completeness_live.py'
PARENT_DIR, PARENT_SHA = carry.ARCHIVE, carry.LEDGER_SHA
PRICE = 'data/proposals/record_completeness_public_readiness_v1.json'
PRICE_SHA = '8293ec801eadf3b889ca1e4d41020451534452b40e128b53dd6d35913dd119d7'
SCREEN = 'data/audit/record_completeness_history_screen_v1.json'
SCREEN_SHA = '1add3d6b8fe3044a351f121a0fdc58fa3a71339077a9da1a20f7d91714585f6b'
PROOF = 'data/audit/record_completeness_native_readiness_v1.json'
ENVELOPE = 180000
_scope = None
_prior = {}
denied = prototype.denied


@lru_cache(maxsize=1)
def _facts_json():
    fixed = carry.facts(); blocked = {k: set(v) for k, v in previous.facts()['blocked'].items()}
    for r in fixed['parent']['tables']['requests'].values():
        for key, field in zip(('blocked_logical', 'blocked_semantic', 'blocked_payload'),
                              ('logical', 'semantic', 'payload_sha256')):
            blocked[key].add(r[field])
    for row in fixed['registration']['plan']['manifest']['rows']:
        blocked['blocked_logical'].add(op.policy.logical_id(row['id']))
        blocked['blocked_semantic'].add(row['id'].removeprefix('semantic__'))
        blocked['blocked_payload'].add(p.sha(previous.context(fixed['registration']['plan'], row)['payload']))
    fixed.update(blocked={k: sorted(v) for k, v in blocked.items()}, held_binding=h.binding())
    return p.encoded(fixed)


def facts(): return json.loads(_facts_json())


def sources():
    pins = carry.sources()
    screen = carry.checked(SCREEN, SCREEN_SHA); carry.checked(PRICE, PRICE_SHA)
    p.require(screen['parent_ledger_sha256'] == PARENT_SHA and not screen['exact_normalized_answer_matches'] and
              not screen['normalized_payload_matches'] and screen['new_request_sha256'] == batch.compose()['body_sha256'],
              'Distinct scientific screen changed')
    pins.update({SCREEN: SCREEN_SHA, PRICE: PRICE_SHA, batch.SPEC_PATH: batch.SPEC_SHA256})
    for name in (SELF, 'benchmark/partner_beta/record_completeness_wire.py',
                 'benchmark/partner_beta/record_completeness.py', carry.SELF, native_policy.SELF,
                 accounting.SELF, 'benchmark/partner_beta/google_text_usage_projection.py'):
        pins[name] = p.digest(p.ROOT / name)
    p.require(c.OWNED not in pins, 'Mutable ledger cannot be a frozen source')
    return pins


def rows():
    d = batch.local.design()
    semantic = p.sha({'question': d['question'], 'facts': d['facts'], 'answers': d['answers'],
                     'components': d['components'], 'role': 'review_google', 'model': 'google::' + batch.MODEL})
    return [{'id': 'semantic__' + semantic, 'kind': 'review_google', 'model': batch.MODEL,
             'dependencies': [], 'stage': 'initial', 'cell_id': 'record-completeness-M42', 'original_slot': 0}]


def suppliers():
    source = deepcopy(previous.suppliers()['review_google'])
    p.require(source['provider'] == 'google' and source['model'] == batch.MODEL and
              source['profile']['endpoint'] == batch.wire.ENDPOINTS['google'], 'Original supplier route/model differs')
    source.update(version=VERSION, run_id=UID, supplier_handle=UID + '-guarded-google')
    source['source_sha256'].update({path: p.digest(p.ROOT / path) for path in
        (SELF, carry.SELF, native_policy.SELF, carry.APPROVAL, batch.SPEC_PATH, PRICE, 'benchmark/partner_beta/record_completeness_wire.py')})
    return {'review_google': source}


def parent_reference():
    return {'path': PARENT_DIR + '/execution.sqlite', 'sha256': PARENT_SHA,
            'parent_sha256': p.sha(facts()['parent']), 'closed_origin': carry.ORIGIN,
            'closed_origin_sha256': carry.ORIGIN_SHA}


def resolved_parent(plan):
    p.require(selected(plan) and plan['new_grant'].get('parent_reference') == parent_reference() and
              'parent' not in plan['new_grant'], 'Exact complete retained parent reference required')
    return facts()['parent']


def build(at):
    rate = carry.checked(PRICE, PRICE_SHA); carry.approval(); fixed = facts(); supp = suppliers()
    p.require(op.policy.timestamp(rate['observed_at']) <= at and at + timedelta(hours=1) <=
        op.policy.timestamp(rate['expires_at']) and rate['model'] == batch.MODEL and
        rate['endpoint'] == batch.wire.ENDPOINTS['google'] and rate['max_calls'] == 1 and
        rate['input_usd_per_million'] == '0.75' and rate['output_including_thinking_usd_per_million'] == '3.75',
        'One hour of exact fresh public evidence required')
    accounts = {role: {**{k: v[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')},
                       'endpoint': v['profile']['endpoint']} for role, v in supp.items()}
    m = {accounting.FIELD: accounting.binding(), 'semantic_version': s.VERSION, 'action_batch_version': VERSION, 'rows': rows(), 'cells': {},
        'fixture_only': False, 'measurement_sha256': batch.SPEC_SHA256, 'created_at': at.isoformat(),
        'deadline': (at + timedelta(hours=1)).isoformat(), 'semantic_accounts': accounts,
        'semantic_settings': {'review_google': {'generation': {'max_output_tokens': 8192},
            'input_token_ceiling': 32768, 'billed_output_ceiling': 8192}},
        'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
        'operator_config': {'unit_max_calls': 1, 'intent_max_calls': 1, 'unit_cap_usd': '0.180000',
            'intent_cap_usd': '0.180000', 'unit_seconds': 3600},
        'prices': {'roles': {'review_google': ['0.75', '3.75']}, 'observed_at': rate['observed_at'],
            'expires_at': rate['expires_at'], 'source_urls': rate['source_urls'], 'reserve_multiplier': '1.30',
            'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01', 'fees_uncertainty_addressed': True}}
    plan = {'version': c.VERSION, 'project_id': fixed['registration']['plan']['project_id'],
        'run_id': UID, 'manifest': m, 'accounts': accounts,
        'model_identities': {'review_google': 'google::' + batch.MODEL}, 'data_scope': list(c.DATA_SCOPE),
        'retries': 0, 'fallback': False, 'resume': False, 'sources_sha256': sources(),
        'history_sha256': p.sha(fixed['metadata']['history']), 'coverage': deepcopy(s.COVERAGE),
        'supplier_sources': supp, 'allowance_epoch': carry.allowance.binding(),
        'allowance_cutover': {'path': carry.allowance.AUTHORITY, 'sha256': carry.allowance.AUTHORITY_SHA},
        h.FIELD: fixed['held_binding'], carry.FIELD: carry.binding(),
        'new_grant': {'version': VERSION, 'parent_reference': parent_reference()},
        'owner_carry_approval_sha256': carry.APPROVAL_SHA}
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def _reuse(function):
    value = FunctionType(function.__code__, globals(), function.__name__, function.__defaults__, function.__closure__)
    value.__kwdefaults__ = deepcopy(function.__kwdefaults__)
    return value


for _name in ('selected', 'context', 'evaluate', 'ensure', 'record_boundary', 'validate',
              'observation_summary', 'report'):
    globals()[_name] = _reuse(getattr(prototype, _name))
for _name in ('identity', 'no_resend', 'guard', 'capture', 'exchanges', 'production_record'):
    globals()[_name] = _reuse(getattr(previous, _name))
evaluate = accounting.wrap(evaluate)
codec = SimpleNamespace(rows=rows, context=context, evaluate=evaluate)
production_entry = contextmanager(_reuse(previous.production_entry.__wrapped__))


@lru_cache(maxsize=1)
def journal_prefix():
    return JournalPrefix.read(p.ROOT / PARENT_DIR / 'execution.sqlite', PARENT_SHA, 423,
                              facts()['parent']['journal_tail'])


def bound(record, plan):
    if record is not _scope['record']:
        p.require(_scope.get('views') is not None, 'Uncertified archive view')
        record = _scope['views'].resolve(record)
    p.require(plan == _scope['installed_plans'].get(plan['run_id']), 'Uninstalled plan')
    if not selected(plan): return _prior['bound'](_scope['historical_record'], plan)
    record_boundary(record); ensure(plan)
    p.require(plan['allowance_epoch'] == carry.allowance.binding() and plan[carry.FIELD] == carry.binding(),
              'Exact same epoch and named approval required')
    resolved_parent(plan)
    return carry.allowance.authority(), previous.previous.facts()['parent']


def carry_guard(snapshot, plan, *, sending=None):
    if not selected(plan): return _prior['carry_guard'](snapshot, plan, sending=sending)
    p.require(_scope and plan == _scope['plan'], 'Uninstalled carry scope')
    journal_prefix().check(snapshot['events'])
    return carry.carry(snapshot, plan, sending=sending)


def decision(record, snapshot, plan, at, *, reserve=0):
    record_boundary(record); bound(record, plan); journal_prefix().check(snapshot['events'])
    p.require(plan == _scope['plan'] and type(reserve) is int and reserve in (0, ENVELOPE),
              'Only one finite original test reservation')
    result = carry.check(snapshot, UID, at, reserve=reserve)
    if not any(r['unit'] == UID and r['state'] in ('reserved', 'dispatched', 'sent')
               for r in snapshot['tables']['requests'].values()):
        carry_guard(snapshot, plan)
    return result


def project(snapshot, parent):
    p.require(parent == facts()['parent'], 'Wrong carry parent')
    result = carry.allowance.project(snapshot, previous.previous.facts()['parent'])
    # Reporting must retain new failures and permit closure; it never clears them.
    result['accounting']['allowance_epoch'] = carry.classify(snapshot, UID)
    return result


allowance = SimpleNamespace(project=project)
_original_hooks = contextmanager(_reuse(prototype.hooks.__wrapped__))


@contextmanager
def hooks(record, plan, base, *, copy_test=False):
    with _original_hooks(record, plan, base, copy_test=copy_test) as scope:
        with native_policy.installed(sys.modules[__name__]):
            yield scope


class Supplier:
    def __init__(self, role):
        p.require(role == 'review_google', 'Only one Google review')
        self.role = role; self.source = suppliers()[role]
    def __repr__(self): return '<RecordCompletenessSupplier; secret not cached>'
    guard = _reuse(previous.Supplier.guard)
    __call__ = _reuse(previous.Supplier.__call__)


@contextmanager
def installed(plan, *, live=False, replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT / c.OWNED) == PARENT_SHA and not (op.BASE / UID).exists() and
                  not (op.ORIGINS / UID).exists(), 'Changed parent or consumed origin; no resume')
    with previous.installed(facts()['registration']['plan'], replay=True) as old:
        base = old['record']; plans = c._load(base.plans_json)
        p.require(UID not in plans, 'Already installed'); plans[UID] = plan
        encoded = p.encoded(plans)
        p.require(len(encoded.encode()) <= 64 * 1024 * 1024, 'Catalogue exceeds original reader limit')
        handles = dict(base.handles)
        for role, account in plan['accounts'].items():
            handles[account['supplier_handle']] = Supplier(role) if live else denied
        record = replace(base, plans_json=encoded, source_json=p.encoded(sources()), handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, base) as scope:
                scope['live'] = live; scope['store'] = None if replay else op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap = scope['store'].snapshot()
                    p.require(snap['tables'] == facts()['parent']['tables'] and len(snap['events']) == 423,
                              'Current complete parent differs')
                    validate(record, UID, plan, record.clock())
                    decision(record, snap, plan, record.clock(), reserve=ENVELOPE)
                yield scope


def check():
    before = p.digest(p.ROOT / c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        stack.enter_context(patch.object(c.OwnedCoordinator, '_write', side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(), 'Another writer is active')
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot(); budget = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            row = rows()[0]; ctx = context(plan, row); no_resend(scope['record'], snap, plan, row, ctx)
            quote = s.quote(plan['manifest'], row, ctx)['maximum_usd']
            p.require(Decimal(quote) <= Decimal('.18') and not op._PRODUCTION_OPERATORS and
                      not op._PRODUCTION_TRANSPORTS, 'Quote/entry boundary differs')
    p.require(p.digest(p.ROOT / c.OWNED) == before == PARENT_SHA, 'Read-only preflight changed ledger')
    return {'version': VERSION, 'state': 'checked_not_admitted', 'checked_at': c._utc().isoformat(),
        'source_sha256': sources(), 'plan_sha256': p.sha(plan), 'parent_sha256': before,
        'planned_calls': 1, 'fixed_records': 8, 'outer_usd': '0.180000', 'quote_usd': quote,
        'budget': budget, 'new_reservations_usd': '0.000000', 'provider_calls': 0}


_activate = _reuse(previous._activate)
replay = _reuse(previous.replay)


def activate():
    proof = p.read(p.ROOT / PROOF)
    p.require(proof['native_lifecycle_passed'] is True and proof['read_only_preflight_passed'] is True and
              proof['source_sha256'] == sources() and proof['parent_sha256'] == PARENT_SHA and
              proof['real_provider_calls'] == 0, 'Exact offline readiness proof required')
    return _activate()


if __name__ == '__main__':
    p.require(len(sys.argv) == 2 and sys.argv[1] in ('check', 'activate', 'replay'), 'Choose exact operation')
    print(json.dumps(globals()[sys.argv[1]](), indent=2))
