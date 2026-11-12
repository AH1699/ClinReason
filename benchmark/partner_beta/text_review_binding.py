"""Exact four-review binding exercised only on an ephemeral native-parent copy.

Uses the maintained coordinator and its transactions; no sender or real ledger
installation exists here. Copied metadata retains its original real-project
domain so original history can replay byte-for-byte. It is NOT application
authority: both application and normal isolated resolvers refuse this copy.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
from types import MappingProxyType
from unittest.mock import patch

from . import text_review_history as history
from . import exposure_review as original
from . import prospective_review as review

h, c, s, p, op, epoch = history.held, original.c, original.s, original.p, original.op, original.epoch
VERSION = 'four-authored-text-reviews-offline-binding-1'
UID = 'four-authored-text-reviews-v1'
ROLE = 'review_google'
SELF = 'benchmark/partner_beta/text_review_binding.py'
_copy = None
_prior = {}


def selected(plan):
    return plan.get('new_grant', {}).get('version') == VERSION


def denied(*args, **kwargs):
    raise PermissionError('Offline binding: no supplier, provider or real activation')


def identity(plan, row):
    if not selected(plan): return _prior['identity'](plan, row)
    rows = plan['manifest']['rows']
    p.require(row in rows, 'Exact original text-review row required')
    return plan['text_review_proposal']['rows'][rows.index(row)]['proposed_content_key']


def context(plan, row, accepted):
    if not selected(plan): return _prior['context'](plan, row, accepted)
    identity(plan, row)
    request = plan['text_review_proposal']['rows'][plan['manifest']['rows'].index(row)]['request']
    item = source_item(json.loads(request['body']['input'])['item'])
    return {'payload': deepcopy(request['body']), 'quote_request': deepcopy(request),
        'item': item, 'reviewer_id': history.proposal.REVIEWER, 'provider': 'google',
        'model': history.proposal.MODEL, 'endpoint_descriptor': request['endpoint']}


def source_item(saved):
    # JSON sorts object keys when the journal serializes context. The inherited
    # schema composer derives its required-feature ARRAY in definition order.
    # Reconstruct that original order from pinned definitions without changing
    # any value, quote, answer or frozen provider payload (including its array).
    d = saved['definition']
    item = review.q.anchors.template(d['criterion_id'], d['language'], saved['answer']['text'])
    p.require(review.wire.encoded(item) == review.wire.encoded(saved), 'Saved item differs from original frozen definitions')
    return item


def _copy_only(record):
    p.require(_copy is not None and _copy['record'] is record and
              c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
              record.root == _copy['root'] and record.root.is_relative_to(Path(tempfile.gettempdir()).resolve())
              and not record.root.is_relative_to(p.ROOT) and not c._APPLICATION_INSTALLATIONS and
              not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op._RUNNING,
              'Offline exact-parent copy only; real activation refused')
    p.require(all(handle is denied for handle in record.handles.values()), 'No supplier callbacks installed')


def _fresh(record):
    _copy_only(record)
    fixed = _copy['facts']
    p.require(p.sha({k: fixed[k] for k in ('proposal_sha256', 'parent', 'metadata', 'pins', 'blocked',
                                        'relations_sha256')}) == _copy['history_binding'],
              'Authenticated finite-history snapshot changed')
    p.require(p.digest(p.ROOT / c.OWNED) == history.LEDGER_SHA and h.binding() == fixed['held_binding'],
              'Native parent/retained risk changed; no stale admission')
    return fixed


def exclusions(record, plan):
    if not selected(plan): return _prior['exclusions'](record, plan)
    fixed = _fresh(record)
    p.require(plan['history_binding'] == _copy['history_binding'] and
              plan['new_grant']['parent'] == fixed['parent'], 'Finite history or current parent changed')
    return fixed['blocked']


def validate(record, uid, plan, at):
    if not selected(plan): return _prior['validate'](record, uid, plan, at)
    _fresh(record)
    p.require(uid == UID and plan == _copy['plan'] == c._load(record.plans_json).get(uid) and
              plan['sources_sha256'] == c._load(record.source_json), 'Exact installed four-review binding required')
    m = plan['manifest']
    p.require(op.policy.timestamp(m['created_at']) <= at < op.policy.timestamp(m['deadline']),
              'Bounded offline test window expired')
    p.require(plan['text_review_proposal'] == history.packet(), 'Blinded proposal/payload/settings changed')
    for row in m['rows']:
        ctx = context(plan, row, {})
        p.require(s.quote(m, row, ctx)['maximum_usd'] == '0.171885', 'Exact request exposure changed')
    return plan


def bound(record, plan):
    # Existing bound() is read-only but requires the original root/domain for
    # original allowance generations. This view is NEVER registered or returned
    # as a store, permit, writer or application authority.
    if _copy is None or record is not _copy['record']:
        return _prior['bound'](record, plan)
    _copy_only(record)
    view = replace(record, root=p.ROOT)
    if not selected(plan): return _prior['bound'](view, plan)
    p.require(plan == _copy['plan'], 'Uninstalled four-review epoch binding')
    prior_plan = _copy['facts']['parent']['tables']['units'][h.UID]['plan']
    authority, parent = _prior['bound'](view, prior_plan)
    p.require(plan['allowance_epoch'] == prior_plan['allowance_epoch'] and
              plan['allowance_cutover'] == prior_plan['allowance_cutover'] and
              plan['manifest']['operator_config'] == {
                  'unit_max_calls': 4, 'intent_max_calls': 4, 'unit_cap_usd': '0.720000',
                  'intent_cap_usd': '0.720000', 'unit_seconds': 3600},
              'Only the exact four-call/72-cent offline envelope is covered')
    return authority, parent


def assessment(record, snapshot, plan):
    result = _prior['assessment'](record, snapshot, plan)
    if _copy is not None and record is _copy['record']:
        result.update(actual_admission=False, execution_domain='offline_exact_native_parent_copy',
                      meaning='Copied journal arithmetic only; no real admission, reservation or delivery.')
    return result


def guard(record, snapshot, plan, at, *, reserve=0):
    if not selected(plan): return _prior['guard'](record, snapshot, plan, at, reserve=reserve)
    fixed = _fresh(record)
    p.require(_copy['store']._transaction_open, 'Four-review guard requires the maintained transaction')
    p.require(plan == _copy['plan'] and plan[h.FIELD] == fixed['held_binding'], 'Named retained-risk binding changed')
    inherited = epoch.assessment(record, snapshot, plan)
    assessment = h.assess_native(snapshot, inherited, plan)
    p.require(type(reserve) is int and reserve in (0, 720000) and
              at >= op.policy.timestamp(assessment['effective_at']) and
              not assessment['held_unknown_policy']['blocking_financial_uncertainty'] and
              reserve <= op.policy.ticks(assessment['new_remaining_usd']), 'Budget or additional uncertainty blocks work')
    # This hook is invoked INSIDE admission, claim, dispatch and consume_send's
    # existing transaction. It sees that transaction's reconstructed snapshot.
    # Check all remaining planned identities even before the outer hold commits.
    own = {r['job_id']: r for r in snapshot['tables']['requests'].values() if r['unit'] == UID}
    for row in plan['manifest']['rows']:
        current = own.get(row['id'])
        s.no_resend(record, snapshot, plan, row, context(plan, row, {}),
                    sending=current['id'] if current else None)
    _copy['checks'].append({'reserve': reserve, 'parent_tail': fixed['parent']['journal_tail'],
        'current_tail': snapshot['accounting']['journal_tail'], 'transaction_open': True,
        'own_states': [r['state'] for r in own.values()]})
    return assessment


def evaluate(m, row, ctx, response):
    if m.get('text_review_version') != VERSION: return _prior['evaluate'](m, row, ctx, response)
    result = review.evaluate(ctx['quote_request'], source_item(ctx['item']), ctx['reviewer_id'],
                             response['http_status'], response['raw'])
    bill = None
    if result['usage_model_attributable']:
        raw = review._strict(response['raw']); usage = raw['usage']
        inp = usage['total_input_tokens']; out = usage['total_output_tokens'] + usage['total_thought_tokens']
        token = (Decimal(inp)*Decimal('.75') + Decimal(out)*Decimal('3.75')) / 1000000
        amount = history.proposal.money(token*Decimal('1.30') + Decimal('.01'))
        bill = {'token_estimate_usd': history.proposal.money(token), 'estimated_reserved_usd': amount,
            'invoice_verified': False, 'unexpected': response['http_status'] != 200 or
            raw.get('fees_uncertain', False) is not False or inp > 32768 or out > 8192 or
            Decimal(amount) > Decimal('0.171885')}
    value = None if not result['machine_checkable'] else {
        'review': result['compiled_review'], 'component_result': result['finer_evaluation'],
        'observation_decode': result, 'adopted': False}
    return value, bill, None if value else 'prospective_observation_contract_rejected', False


def make_plan(facts, sources, at):
    prepared = history.packet(); previous = facts['parent']['tables']['units'][h.UID]['plan']
    # Saved non-secret route metadata only. No supplier factory or account call.
    google = facts['parent']['tables']['units']['semantic-development-unit-v1-001']['plan']['accounts'][ROLE]
    account = deepcopy(google); account['supplier_handle'] = 'offline-text-review-denied'
    p.require(account['provider'] == 'google' and account['model'] == history.proposal.MODEL and
              account['endpoint'] == prepared['rows'][0]['request']['endpoint'], 'Original Google route differs')
    history_binding = p.sha({k: facts[k] for k in ('proposal_sha256', 'parent', 'metadata', 'pins', 'blocked', 'relations_sha256')})
    rows = [{'id': 'semantic__'+r['proposed_content_key'], 'kind': ROLE, 'stage': 'initial',
             'cell_id': r['substantive_descriptor']['criterion_id'], 'model': history.proposal.MODEL,
             'dependencies': []} for r in prepared['rows']]
    m = {'semantic_version': s.VERSION, 'text_review_version': VERSION, 'rows': rows,
         'cells': {}, 'fixture_only': True, 'created_at': at.isoformat(), 'deadline': (at+timedelta(hours=1)).isoformat(),
         'semantic_accounts': {ROLE: account}, 'semantic_settings': {ROLE: {
             'generation': {'max_output_tokens': 8192, 'thinking_level': 'low'},
             'input_token_ceiling': 32768, 'billed_output_ceiling': 8192}},
         'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
         'operator_config': {'unit_max_calls': 4, 'intent_max_calls': 4,
             'unit_cap_usd': '0.720000', 'intent_cap_usd': '0.720000', 'unit_seconds': 3600},
         'prices': {'roles': {ROLE: ['0.75', '3.75']}, 'reserve_multiplier': '1.30',
             'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01', 'fees_uncertainty_addressed': True,
             'observed_at': prepared['public_price_evidence']['observed_at'],
             'expires_at': (at+timedelta(hours=1)).isoformat()}}
    plan = {'version': c.VERSION, 'project_id': facts['metadata']['project_id'], 'run_id': UID,
        'manifest': m, 'accounts': {ROLE: account}, 'model_identities': {ROLE: history.proposal.REVIEWER},
        'data_scope': list(c.DATA_SCOPE), 'retries': 0, 'fallback': False, 'resume': False,
        'sources_sha256': sources, 'history_sha256': p.sha(facts['metadata']['history']),
        'coverage': deepcopy(s.COVERAGE), 'text_review_proposal': prepared, 'history_binding': history_binding,
        h.FIELD: facts['held_binding'], 'allowance_epoch': deepcopy(previous['allowance_epoch']),
        'allowance_cutover': deepcopy(previous['allowance_cutover']),
        'new_grant': {'version': VERSION, 'parent': deepcopy(facts['parent'])}}
    plan['binding'] = {'manifest_sha256': p.sha(m), 'valid_until': m['deadline']}
    return plan, history_binding


@contextmanager
def offline_copy():
    """One byte-identical closed-parent copy; no real installation or transport.

The private copy is deleted on exit. No user-controlled path/plan/authority is
accepted. All inherited rows, IDs and metadata stay unchanged, rather than
being translated into synthetic identities that could hide a collision.
"""
    global _copy, _prior
    p.require(_copy is None and not c._ISOLATED_INSTALLATIONS and not c._APPLICATION_INSTALLATIONS
              and not op._RUNNING and not op._MUTEX.locked(), 'No concurrent installation')
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting', 'benchmark.partner_beta.shared_operator_v1.run'):
            stack.enter_context(patch(name, side_effect=denied))
        facts = history.inspect()
        temp = stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-four-review-copy-'))
        root = Path(temp).resolve(); meta = facts['metadata']; parent = facts['parent']
        copies = {**meta['baseline_snapshot']['actual_ledger_file_sha256'],
                  **meta['baseline_snapshot']['evidence_sha256'], **meta['history']['sources_sha256'],
                  c.OWNED: history.LEDGER_SHA}
        for unit in parent['tables']['units'].values():
            ref = unit['plan'].get('allowance_cutover')
            if ref: copies[ref['path']] = ref['sha256']
        for name, sha in copies.items():
            raw = c._read_file(p.ROOT, name)
            p.require(history.proposal.digest(raw) == sha, 'Copied immutable parent evidence differs')
            dest = root/name; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(raw)
        (root/c.LOCK).touch(exist_ok=False)
        stack.enter_context(original.active())
        _prior = {name: getattr(obj, attr) for name, obj, attr in (
            ('identity', s, 'identity'), ('context', s, 'context'), ('exclusions', s, 'exclusions'),
            ('enabled', s, 'enabled'), ('evaluate', s, 'evaluate'), ('validate', c, 'validate_plan'),
            ('semantic_validate', s, 'validate'), ('bound', epoch, 'bound'), ('guard', epoch, 'guard'),
            ('assessment', epoch, 'assessment'))}
        sources = {**op.sources(), **facts['pins'], SELF: p.digest(p.ROOT/SELF),
            'benchmark/partner_beta/text_review_history.py': p.digest(p.ROOT/'benchmark/partner_beta/text_review_history.py'),
            **history.packet()['sources_sha256']}
        at = [op.policy.timestamp(history.packet()['public_price_evidence']['observed_at']) + timedelta(seconds=1)]
        plan, hb = make_plan(facts, sources, at[0]); plans = {k: v['plan'] for k,v in parent['tables']['units'].items()}
        plans[UID] = plan
        marks = {n: op._marks(root if n == '.' else root/n) for n in ('.', str(Path(c.OWNED).parent), c.OWNED, c.LOCK)}
        handles = {a['supplier_handle']: denied for v in plans.values() for a in v['accounts'].values()}
        record = c._Installation(meta['project_id'], root, os.getuid(), p.encoded(marks), p.encoded(meta),
            p.encoded(plans), p.encoded(sources), MappingProxyType(handles), lambda: at[0], 'real-project')
        _copy = {'record': record, 'root': root, 'facts': facts, 'plan': deepcopy(plan), 'history_binding': hb,
                 'clock': at, 'checks': [], 'native_admission': False}
        c._ISOLATED_INSTALLATIONS[record.project_id] = record
        try:
            for obj, name, value in ((s, 'enabled', lambda plan: selected(plan) or _prior['enabled'](plan)),
                    (s, 'identity', identity), (s, 'context', context), (s, 'exclusions', exclusions),
                    (s, 'evaluate', evaluate), (c, 'validate_plan', validate),
                    (s, 'validate', lambda r,u,p,a: validate(r,u,p,a) if selected(p) else _prior['semantic_validate'](r,u,p,a)),
                    (epoch, 'bound', bound), (epoch, 'guard', guard), (epoch, 'assessment', assessment)):
                stack.enter_context(patch.object(obj, name, value))
            store = c.OwnedCoordinator(record, c._ISOLATED_INSTALLATIONS)
            _copy['store'] = store
            yield _copy
        finally:
            c._ISOLATED_INSTALLATIONS.pop(record.project_id, None)
            _copy = None
