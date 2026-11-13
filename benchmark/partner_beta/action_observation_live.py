"""One authorized action-observation batch over the verified existing runtime.

No new sender or key reader. check/replay are read-only; activate admits at most
one original public batch under the standing fresh-$50 authority and $0.18 hold.
The verified offline generation and every old unit remain unchanged.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
import json
import sys
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import action_observation_binding as prototype
from . import action_historical_artifacts as history_artifacts

c, s, p, op, epoch, h = prototype.c, prototype.s, prototype.p, prototype.op, prototype.epoch, prototype.h
archive, closed, latch, offline = prototype.archive, prototype.closed, prototype.latch, prototype.offline
batch, allowance = prototype.batch, prototype.allowance
JournalReadConnection = prototype.JournalReadConnection
VERSION = 'action-observation-live-1'
UID = prototype.UID
SELF = 'benchmark/partner_beta/action_observation_live.py'
AUTH = 'data/proposals/action_observation_live_authority_v1.json'
AUTH_SHA = 'e9a4f1737faa63bbe7fa26a1d0b39dd5e9df81d466e504ce1a09712a20ceb0e1'
OWNER = 'data/proposals/action_observation_owner_approval_v1.json'
OWNER_SHA = 'e0af9737cc3ea086cad27d29dbc1b069787a543c9d660a579a2f2cb05a5213c8'
PARENT_SHA = prototype.PARENT_SHA
ENVELOPE = prototype.ENVELOPE
_scope = None
_prior = {}
facts, denied, rows, parent_reference, journal_prefix = (
    prototype.facts, prototype.denied, prototype.rows, prototype.parent_reference, prototype.journal_prefix)


def authority():
    p.require(p.digest(p.ROOT / AUTH) == AUTH_SHA, 'Exact standing-authority binding changed')
    a = p.read(p.ROOT / AUTH)
    p.require(a['run_id'] == UID and a['proposal_sha256'] == batch.SPEC_SHA256 and
        a['allowance_sha256'] == allowance.AUTHORITY_SHA and a['maximum_requests'] == 1 and
        a['fixed_records'] == 8 and a['provider'] == 'google' and a['model'] == batch.MODEL and
        a['maximum_seconds'] == 3600 and a['maximum_outer_reservation_usd'] == '0.180000' and
        a['additional_project_cap_usd'] == '50.000000' and a['parent_ledger_sha256'] == PARENT_SHA and
        a['owner_standing_authority'] and a['no_retry_refill_resume_fallback_replacement_successor'] and
        a['preserve_all_holds_and_closed_or_uncertain_identities'] and
        a['fresh_atomic_source_budget_and_no_resend_checks_required'] and
        a['no_historical_regrading_or_score_adoption'], 'Only the exact one-batch scope')
    p.require(p.digest(p.ROOT / OWNER) == OWNER_SHA, 'Exact owner approval changed')
    owner = p.read(p.ROOT / OWNER)
    p.require(owner['run_id'] == UID and owner['owner_reply'] == 'Ok' and
        owner['exact_prepared_authority'] == {'path': AUTH, 'sha256': AUTH_SHA} and
        owner['bound_scope'] == {key: a[key] for key in owner['bound_scope']} and
        set(owner['bound_scope']) == {'maximum_requests', 'fixed_records', 'provider', 'model',
            'maximum_seconds', 'maximum_outer_reservation_usd', 'additional_project_cap_usd',
            'parent_ledger_sha256', 'proposal_sha256', 'allowance_sha256'} and
        owner['no_retry_refill_resume_fallback_replacement_successor'] and
        owner['no_historical_regrading_or_score_adoption'], 'Exact owner-approved scope required')
    return a


def sources():
    a = authority(); pins = prototype.sources()
    for field in ('offline_proof', 'public_prices'):
        ref = a[field]
        p.require(p.digest(p.ROOT / ref['path']) == ref['sha256'], 'Bound readiness/price evidence changed')
        pins[ref['path']] = ref['sha256']
    proof = p.read(p.ROOT / a['offline_proof']['path'])
    p.require(proof['state'] == 'offline_lifecycle_and_real_read_only_preflight_passed' and
              proof['native_lifecycle']['passed'] and proof['real_provider_calls'] == 0,
              'No verified offline correction')
    for name, digest in proof['implementation_sha256'].items():
        p.require(p.digest(p.ROOT / name) == digest, 'Verified offline implementation changed')
        pins[name] = digest
    pins.update({AUTH: AUTH_SHA, OWNER: OWNER_SHA, SELF: p.digest(p.ROOT / SELF),
                 **history_artifacts.sources()})
    p.require(c.OWNED not in pins, 'Mutable actual ledger must not be a frozen source')
    return pins


def suppliers():
    result = deepcopy(prototype.suppliers())
    for role, value in result.items():
        value.update(version=VERSION, supplier_handle=UID + '-guarded-' + role)
        value['source_sha256'].update({AUTH: AUTH_SHA, OWNER: OWNER_SHA, SELF: p.digest(p.ROOT / SELF)})
    return result


def build(at):
    a = authority(); original_rate = p.read(p.ROOT / a['public_prices']['path'])
    rate = p.read(p.ROOT / OWNER)['public_price_recheck']
    p.require({k: v for k, v in rate.items() if k != 'observed_at'} ==
              {k: v for k, v in original_rate.items() if k != 'observed_at'},
              'Price recheck cannot widen the prepared envelope or expiry')
    p.require(rate['model'] == batch.MODEL and rate['tier'] == 'standard' and
              rate['input_usd_per_million'] == '0.75' and
              rate['output_including_thinking_usd_per_million'] == '3.75' and
              op.policy.timestamp(rate['observed_at']) <= at and at + timedelta(hours=1) <=
              op.policy.timestamp(rate['planning_evidence_expires_at']), 'Bounded fresh public prices required')
    plan = prototype.build(at); source = suppliers(); accounts = {}
    for role, value in source.items():
        accounts[role] = {k: value[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')}
        accounts[role]['endpoint'] = value['profile']['endpoint']
    plan.update(sources_sha256=sources(), supplier_sources=source, accounts=accounts,
                offline_native_integration_only=False)
    plan['new_grant']['version'] = VERSION
    m = plan['manifest']; m['action_batch_version'] = VERSION; m['semantic_accounts'] = accounts
    m['prices'].update(observed_at=rate['observed_at'], expires_at=rate['planning_evidence_expires_at'],
                        source_urls=rate['sources'])
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan


def _reuse(function):
    value = FunctionType(function.__code__, globals(), function.__name__, function.__defaults__, function.__closure__)
    value.__kwdefaults__ = deepcopy(function.__kwdefaults__)
    return value


for _name in ('selected', 'context', 'evaluate', 'resolved_parent', 'carry_guard', 'ensure',
              'record_boundary', 'bound', 'decision', 'validate', 'identity', 'no_resend',
              'guard', 'capture', 'exchanges', 'observation_summary', 'report'):
    globals()[_name] = _reuse(getattr(prototype, _name))
codec = SimpleNamespace(rows=rows, context=context, evaluate=evaluate)
hooks = contextmanager(_reuse(prototype.hooks.__wrapped__))
production_entry = contextmanager(_reuse(prototype.production_entry.__wrapped__))


def production_record(record):
    record_boundary(record)
    p.require(record.root == p.ROOT and record.domain == 'real-project' and
              c._APPLICATION_INSTALLATIONS.get(record.project_id) is record and
              not _scope['copy_test'], 'Exact actual installation required; no temporary producer')


class Supplier:
    def __init__(self, role):
        p.require(role == 'review_google', 'Only the original Google batch')
        self.role = role; self.source = suppliers()[role]

    def __repr__(self):
        return '<ActionObservationSupplier; secret not cached>'

    guard = _reuse(prototype.previous.Supplier.guard)
    __call__ = _reuse(prototype.previous.previous.Supplier.__call__)


@contextmanager
def installed(plan, *, live=False, replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT / c.OWNED) == PARENT_SHA and not (op.BASE / UID).exists() and
                  not (op.ORIGINS / UID).exists(), 'Changed cutover or consumed origin; no resume')
    with history_artifacts.catalogue(), \
         prototype.previous.installed(facts()['registration']['plan'], replay=True) as old:
        base = old['record']; plans = c._load(base.plans_json)
        p.require(UID not in plans, 'Already installed'); plans[UID] = plan
        encoded = p.encoded(plans)
        p.require(len(encoded.encode()) <= 64 * 1024 * 1024, 'Catalogue exceeds original limit')
        handles = dict(base.handles)
        for role, account in plan['accounts'].items():
            handles[account['supplier_handle']] = Supplier(role) if live else denied
        record = replace(base, plans_json=encoded, source_json=p.encoded(sources()), handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, base) as scope:
                scope['live'] = live
                scope['store'] = None if replay else op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap = scope['store'].snapshot()
                    p.require(s.frozen_parent(snap) == facts()['parent'], 'Fresh complete parent differs')
                    validate(record, UID, plan, record.clock())
                    decision(record, snap, plan, record.clock(), reserve=ENVELOPE)
                yield scope


def check():
    before = p.digest(p.ROOT / c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(), 'Another writer is active')
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot()
            budget = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            row = rows()[0]; ctx = context(plan, row); no_resend(scope['record'], snap, plan, row, ctx)
            quote = s.quote(plan['manifest'], row, ctx)['maximum_usd']
            p.require(Decimal(quote) <= Decimal('.18'), 'Outer reservation insufficient')
            p.require(not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS,
                      'Read-only check must not install a paid entry')
    p.require(p.digest(p.ROOT / c.OWNED) == before == PARENT_SHA, 'Read-only preflight changed ledger')
    return {'version': VERSION, 'state': 'checked_not_admitted', 'checked_at': c._utc().isoformat(),
        'source_sha256': sources(), 'plan_sha256': p.sha(plan), 'parent_sha256': before,
        'planned_calls': 1, 'fixed_records': 8, 'outer_usd': '0.180000', 'quote_usd': quote,
        'budget': budget, 'new_reservations_usd': '0.000000', 'provider_calls': 0}


activate = _reuse(prototype.previous.previous.activate)
replay = _reuse(prototype.previous.previous.replay)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'activate', 'replay'), nargs='?', default='check')
    args = parser.parse_args()
    print(json.dumps(globals()[args.command](), ensure_ascii=False, sort_keys=True))
