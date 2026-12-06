"""Exact fixed seven-answer panel on the existing source-bound native writer.

No new sender or key reader. check/replay are read-only. Actual activation is
one-shot, requires its separate native proof, and retains every historical hold.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import lru_cache
import json
import sqlite3
import sys
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from . import record_completeness_live as previous
from . import record_completeness_timing as parent_timing
from . import saved_finer_pair_live as prior_fine
from . import estimated_cost_admission as carry
from . import estimated_cost_native as native_policy
from . import estimated_cost_progress as progress
from . import saved_assessment_accounting as accounting
from . import saved_assessment_context as context_binding
from . import saved_assessment_readout as readout
from scripts import prepare_saved_assessment_panel as proposal

prototype = previous.prototype
c, s, p, op, epoch, h = previous.c, previous.s, previous.p, previous.op, previous.epoch, previous.h
archive, closed, latch, offline = previous.archive, previous.closed, previous.latch, previous.offline
JournalReadConnection, JournalPrefix = previous.JournalReadConnection, previous.JournalPrefix
VERSION = 'saved-assessment-live-2'
UID = proposal.UID
SELF = 'benchmark/partner_beta/saved_assessment_live.py'
SOURCE = 'data/proposals/saved_assessment_panel_v1.json'
SOURCE_SHA = '9b4e98c1cef9ba461992920a2a750437c00ce3aaa3ec22f4b7242136fc79f5ff'
SCOPE = 'data/proposals/saved_assessment_native_scope_v2.json'
SCOPE_SHA = '1b1ae0571c397fc981fa38cab5be6aa656903ac0dce7e7dacea6d4fadc6b2226'
PARENT_DIR = proposal.ARCHIVE
PARENT_SHA = proposal.LEDGER_SHA
CLOSED = 'data/provenance/shared_operator_v1/record-completeness-bilingual-v1/closed.json'
CLOSED_SHA = '7107a7bc2f602034431811436542bdfd71e24cd231b3a710c3fc5fbc90e5964b'
CLOSEOUT = 'data/audit/record_completeness_live_closeout_v1.json'
CLOSEOUT_SHA = '07b1d1151d598c52fc7f3f53b079e3f18f7e9033723ef2c0ab8ebc3d332c8745'
PROOF = 'data/audit/saved_assessment_native_readiness_v2.json'
ENVELOPE, SECONDS = 2660000, 28800
_REAL_CLOCK = c._utc
_scope = None
_prior = {}
denied = previous.denied


def design(): return carry.checked(SOURCE, SOURCE_SHA)


def authority():
    a = carry.checked(SCOPE, SCOPE_SHA); carry.approval()
    p.require(a['unit_id'] == UID and a['proposal'] == {'path': SOURCE, 'sha256': SOURCE_SHA} and
              a['owner_authority'] == {'path': carry.APPROVAL, 'sha256': carry.APPROVAL_SHA} and
              a['maximum_calls'] == 14 and a['maximum_seconds'] == SECONDS and
              a['outer_hold_usd'] == '2.660000' and a['parent_ledger_sha256'] == PARENT_SHA and
              a['preserve_original_nine_unit_allowance_cutover'] and
              a['no_retry_fallback_resume_replacement_refill_successor'], 'Exact finite native scope required')
    return a


@lru_cache(maxsize=1)
def _facts_json():
    seal = carry.checked(CLOSED, CLOSED_SHA)
    closeout = carry.checked(CLOSEOUT, CLOSEOUT_SHA)
    pins = {**closeout['preservation']['protected_immutable_sha256'], **seal['source_sha256'],
            CLOSED: CLOSED_SHA, CLOSEOUT: CLOSEOUT_SHA}
    pins.update({PARENT_DIR+'/'+name: digest for name, digest in seal['artifact_sha256'].items()})
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT/path) == digest, 'Closed source changed: '+path)
    registration = carry.checked(PARENT_DIR+'/registration.json', seal['registration_sha256'])
    path = p.ROOT/PARENT_DIR/'execution.sqlite'
    p.require(p.digest(path) == PARENT_SHA, 'Exact complete closed parent required')
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF')
        metadata = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])
        tables = {name: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM '+name)}
                  for name in ('units', 'requests', 'operations')}
        events = list(db.execute('SELECT seq,hash FROM events ORDER BY seq'))
    p.require(len(tables['units']) == 12 and len(tables['requests']) == 28 and len(events) == 444 and
              all(u['state'] in ('closed', 'closed_uncertain') and u['closure'] for u in tables['units'].values()) and
              all(o['state'] == 'acknowledged' for o in tables['operations'].values()), 'Incomplete closed parent')
    blocked = {key: set(values) for key, values in previous.facts()['blocked'].items()}
    for r in tables['requests'].values():
        for key, field in zip(('blocked_logical', 'blocked_semantic', 'blocked_payload'),
                              ('logical', 'semantic', 'payload_sha256')):
            blocked[key].add(r[field])
    # Include the entire immediately preceding plan, not only completed claims.
    for row in registration['plan']['manifest']['rows']:
        blocked['blocked_logical'].add(op.policy.logical_id(row['id']))
        blocked['blocked_semantic'].add(row['id'].removeprefix('semantic__'))
        blocked['blocked_payload'].add(p.sha(previous.context(registration['plan'], row)['payload']))
    return p.encoded({'registration': registration, 'metadata': metadata, 'pins': pins,
        'parent': {'tables': tables, 'event_count': 444, 'journal_tail': events[-1][1], 'combined_usd': '81.793258'},
        'blocked': {k: sorted(v) for k, v in blocked.items()}, 'held_binding': h.binding()})


def facts(): return json.loads(_facts_json())


def sources():
    authority(); d = design(); pins = {**facts()['pins'], SOURCE: SOURCE_SHA, SCOPE: SCOPE_SHA}
    pins.update({k: v for k, v in d['sources_sha256'].items() if k != c.OWNED})
    for path, digest in pins.items():
        p.require(p.digest(p.ROOT/path) == digest, 'Panel source changed: '+path)
    for path in (SELF, context_binding.SELF, progress.SELF, carry.SELF, native_policy.SELF,
                 'benchmark/partner_beta/saved_assessment_accounting.py',
                 'benchmark/partner_beta/minimax_text_usage_projection.py',
                 'benchmark/partner_beta/google_text_usage_projection.py'):
        pins[path] = p.digest(p.ROOT/path)
    p.require(c.OWNED not in pins, 'Mutable ledger cannot be frozen source')
    return pins


def rows():
    return [{'id': 'semantic__'+r['proposed_content_key'], 'kind': r['role'], 'model': r['request']['model'],
        'dependencies': [], 'stage': 'initial', 'cell_id': r['answer_position_local_only'],
        'original_slot': r['slot']} for r in design()['rows']]


def context(plan, row, accepted=None):
    p.require(row in rows() and row in plan['manifest']['rows'], 'Exact original panel position required')
    source = design()['rows'][row['original_slot']]; request = source['request']; item = source['item']
    p.require(item == proposal.review.q.anchors.template(proposal.TARGET, item['definition']['language'],
              item['answer']['text']) and request == proposal.review.compose(item, source['reviewer_id'],
              request['provider'], request['model'], mode=request['mode'], max_output_tokens=request['max_output_tokens']),
              'Frozen answer/rubric/request differs')
    return {'payload': deepcopy(request['body']), 'quote_request': deepcopy(request), 'item': deepcopy(item),
        'reviewer_id': source['reviewer_id'], 'provider': request['provider'], 'model': request['model'],
        'endpoint_descriptor': request['endpoint'],
        'headers_without_auth': {k: v for k, v in request['headers_without_auth'].items() if k != 'Content-Type'}}


def evaluate(manifest, row, saved_context, response):
    # SQLite preserves JSON values but sorts object keys. Authenticate against
    # the unchanged source before restoring its insertion order for the frozen
    # decoder's schema-array recomposition. No response or wire repair occurs.
    expected = context({'manifest': manifest}, row)
    restored = context_binding.restore(saved_context, expected)
    return accounting.evaluate(manifest, row, restored, response)


codec = SimpleNamespace(rows=rows, context=context, evaluate=evaluate)


def suppliers():
    result = deepcopy(prior_fine.suppliers())
    for role, value in result.items():
        provider, model = proposal.REVIEWERS[role]
        p.require(value['provider'] == provider and value['model'] == model and
                  value['profile']['endpoint'] == proposal.review.wire.ENDPOINTS[provider], 'Original supplier route differs')
        value.update(version=VERSION, run_id=UID, supplier_handle=UID+'-guarded-'+role)
        value['source_sha256'].update({path: p.digest(p.ROOT/path) for path in (SELF, SOURCE, SCOPE, carry.APPROVAL)})
    return result


def parent_reference():
    return {'path': PARENT_DIR+'/execution.sqlite', 'sha256': PARENT_SHA,
            'parent_sha256': p.sha(facts()['parent']), 'closed_origin': CLOSED, 'closed_origin_sha256': CLOSED_SHA}


def build(at):
    rate = authority(); fixed = facts(); supp = suppliers(); deadline = at+timedelta(seconds=SECONDS)
    p.require(op.policy.timestamp(rate['observed_at']) <= at and deadline <= op.policy.timestamp(rate['expires_at']),
              'Full bounded window of fresh public prices required')
    accounts = {role: {**{k: v[k] for k in ('provider', 'model', 'account_ref', 'api_shape', 'supplier_handle')},
                      'endpoint': v['profile']['endpoint']} for role, v in supp.items()}
    m = {accounting.FIELD: accounting.VERSION, progress.FIELD: progress.binding(),
        'semantic_version': s.VERSION, 'action_batch_version': VERSION, 'rows': rows(), 'cells': {},
        'fixture_only': False, 'measurement_sha256': SOURCE_SHA, 'created_at': at.isoformat(),
        'deadline': deadline.isoformat(), 'semantic_accounts': accounts,
        'semantic_settings': {role: {'generation': {'max_output_tokens': limit},
            'input_token_ceiling': 32768, 'billed_output_ceiling': limit}
            for role, limit in (('review_google', 8192), ('review_minimax', 32768))},
        'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
        'operator_config': {'unit_max_calls': 14, 'intent_max_calls': 14,
            'unit_cap_usd': '2.660000', 'intent_cap_usd': '2.660000', 'unit_seconds': SECONDS},
        'prices': {'roles': rate['prices_per_million'], 'observed_at': rate['observed_at'],
            'expires_at': rate['expires_at'], 'source_urls': rate['source_urls'], 'reserve_multiplier': '1.30',
            'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01', 'fees_uncertainty_addressed': True}}
    plan = {'version': c.VERSION, 'project_id': fixed['registration']['plan']['project_id'], 'run_id': UID,
        'manifest': m, 'accounts': accounts, 'model_identities': {role: v['provider']+'::'+v['model'] for role, v in supp.items()},
        'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
        'sources_sha256': sources(), 'history_sha256': p.sha(fixed['metadata']['history']),
        'coverage': deepcopy(s.COVERAGE), 'supplier_sources': supp, 'allowance_epoch': carry.allowance.binding(),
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


for _name in ('selected', 'ensure', 'record_boundary', 'validate', 'resolved_parent',
              'identity', 'no_resend', 'guard', 'capture', 'exchanges', 'production_record', 'carry_guard', 'decision', 'report'):
    globals()[_name] = _reuse(getattr(previous, _name))


def bound(record, plan):
    if record is not _scope['record']:
        p.require(_scope.get('views') is not None, 'Uncertified archive view')
        record = _scope['views'].resolve(record)
    p.require(plan == _scope['installed_plans'].get(plan['run_id']), 'Uninstalled plan')
    if not selected(plan): return _prior['bound'](_scope['historical_record'], plan)
    record_boundary(record); ensure(plan); resolved_parent(plan)
    p.require(plan['allowance_epoch'] == carry.allowance.binding() and plan[carry.FIELD] == carry.binding(),
              'Original allowance and estimate authority changed')
    return carry.allowance.authority(), carry.previous.previous.facts()['parent']


def project(snapshot, parent):
    p.require(parent == facts()['parent'], 'Wrong complete current parent')
    result = carry.allowance.project(snapshot, carry.previous.previous.facts()['parent'])
    result['accounting']['allowance_epoch'] = carry.classify(snapshot, UID)
    return result


allowance = SimpleNamespace(project=project)


@lru_cache(maxsize=1)
def journal_prefix():
    return JournalPrefix.read(p.ROOT/PARENT_DIR/'execution.sqlite', PARENT_SHA, 444, facts()['parent']['journal_tail'])


def observation_summary(claims):
    d = design(); positions = readout.empty_positions(d); seen = set()
    for claim in claims:
        slot = claim['slot']
        p.require(type(slot) is int and 0 <= slot < 14 and slot not in seen and
                  claim['state'] in ('accepted', 'rejected', 'unknown'), 'Invalid terminal panel position')
        seen.add(slot); value = claim['value']
        if claim['state'] == 'accepted':
            item = {**deepcopy(d['rows'][slot]['item']), 'review': deepcopy(value['review'])}
            p.require(proposal.review.q.anchors.evaluate(item) == value['component_result'], 'Saved fine evaluation differs')
        positions[str(slot)] = {'state': claim['state'], 'review': deepcopy(value['review']) if claim['state'] == 'accepted' else None}
    return {'planned_requests': 14, 'accepted': sum(r['state'] == 'accepted' for r in claims),
        'rejected': sum(r['state'] == 'rejected' for r in claims), 'unknown': sum(r['state'] == 'unknown' for r in claims),
        'not_dispatched': 14-len(claims), 'observations': readout.summarize(d, positions),
        'known_token_estimate_usd': str(sum((Decimal(r['billing']['token_estimate_usd']) for r in claims if r['billing']), Decimal(0))),
        'known_padded_estimate_usd': str(sum((Decimal(r['billing']['estimated_reserved_usd']) for r in claims if r['billing']), Decimal(0))),
        'unclassified_or_unexpected_charge_requests': sum(r['billing'] is None or r['billing']['unexpected'] for r in claims),
        'overall_score': None, 'category_scores': None, 'historical_scores_changed': False, 'missing_is_zero': False}


_original_hooks = contextmanager(_reuse(prototype.hooks.__wrapped__))


@contextmanager
def hooks(record, plan, base, *, copy_test=False):
    with _original_hooks(record, plan, base, copy_test=copy_test) as scope:
        with native_policy.installed(sys.modules[__name__]), progress.installed(sys.modules[__name__]):
            yield scope


class Supplier:
    def __init__(self, role):
        p.require(role in proposal.REVIEWERS, 'Only the fixed two reviewer roles')
        self.role = role; self.source = suppliers()[role]
    def __repr__(self): return '<SavedAssessmentSupplier; secret not cached>'
    guard = _reuse(prior_fine.Supplier.guard)
    __call__ = _reuse(prior_fine.Supplier.__call__)


@contextmanager
def parent_catalogue():
    with parent_timing.installed(), previous.installed(facts()['registration']['plan'], replay=True) as old:
        yield old['record']


@contextmanager
def installed(plan, *, live=False, replay=False):
    ensure(plan)
    if not replay:
        p.require(p.digest(p.ROOT/c.OWNED) == PARENT_SHA and not (op.BASE/UID).exists() and
                  not (op.ORIGINS/UID).exists(), 'Changed parent or consumed origin; no resume')
    with parent_catalogue() as base:
        plans = c._load(base.plans_json); p.require(UID not in plans, 'Already installed'); plans[UID] = plan
        encoded = p.encoded(plans)
        p.require(len(encoded.encode()) <= 64*1024*1024, 'Catalogue exceeds frozen reader limit')
        handles = dict(base.handles)
        for role, account in plan['accounts'].items():
            handles[account['supplier_handle']] = Supplier(role) if live else denied
        record = replace(base, plans_json=encoded, source_json=p.encoded(sources()), handles=MappingProxyType(handles))
        with patch.object(c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})):
            with hooks(record, plan, base) as scope:
                scope['live'] = live; scope['store'] = None if replay else op.JoinedStore(record, c._APPLICATION_INSTALLATIONS)
                if not replay:
                    snap = scope['store'].snapshot()
                    p.require(snap['tables'] == facts()['parent']['tables'] and len(snap['events']) == 444, 'Current parent differs')
                    validate(record, UID, plan, record.clock()); decision(record, snap, plan, record.clock(), reserve=ENVELOPE)
                yield scope


_entry = contextmanager(_reuse(previous.production_entry.__wrapped__))


@contextmanager
def production_entry(scope, *, consumed=False):
    p.require(c._utc is _REAL_CLOCK and scope['record'].clock is _REAL_CLOCK,
              'Unchanged real clock required for this panel')
    with _entry(scope, consumed=consumed) as entry:
        yield entry


def check():
    before = p.digest(p.ROOT/c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        stack.enter_context(patch.object(c.OwnedCoordinator, '_write', side_effect=denied))
        p.require(not op._RUNNING and not op._MUTEX.locked(), 'Another writer active')
        plan = build(c._utc())
        with installed(plan) as scope:
            snap = scope['store'].snapshot(); budget = decision(scope['record'], snap, plan, scope['record'].clock(), reserve=ENVELOPE)
            quotes = []
            for row in rows():
                ctx = context(plan, row); no_resend(scope['record'], snap, plan, row, ctx)
                quotes.append(s.quote(plan['manifest'], row, ctx)['maximum_usd'])
            catalogue_bytes = len(scope['record'].plans_json.encode())
            p.require(sum(map(Decimal, quotes)) <= Decimal('2.66') and not op._PRODUCTION_OPERATORS and
                      not op._PRODUCTION_TRANSPORTS, 'Quote or read-only entry boundary differs')
    p.require(p.digest(p.ROOT/c.OWNED) == before == PARENT_SHA, 'Preflight mutated ledger')
    return {'version': VERSION, 'state': 'checked_not_admitted', 'checked_at': c._utc().isoformat(),
        'source_sha256': sources(), 'parent_sha256': before, 'plan_sha256': p.sha(plan), 'planned_calls': 14,
        'outer_usd': '2.660000', 'quote_total_usd': str(sum(map(Decimal, quotes))), 'budget': budget,
        'catalogue_bytes': catalogue_bytes, 'provider_calls': 0, 'new_reservations_usd': '0.000000'}


_activate = _reuse(previous._activate)
replay = _reuse(previous.replay)


def activate():
    proof = p.read(p.ROOT/PROOF)
    p.require(proof['native_lifecycle_passed'] and proof['read_only_preflight_passed'] and
              proof['source_sha256'] == sources() and proof['parent_sha256'] == PARENT_SHA and
              proof['real_provider_calls'] == 0 and proof['real_clock_used'] and
              proof['fixed_panel_sha256'] == SOURCE_SHA, 'Exact finite native readiness proof required')
    return _activate()


if __name__ == '__main__':
    p.require(len(sys.argv) == 2 and sys.argv[1] in ('check', 'activate', 'replay'), 'Choose exact operation')
    print(json.dumps(globals()[sys.argv[1]](), indent=2))
