"""One finite offline real-parent accounting comparison; no production hook."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import signal
import sqlite3
import time
import traceback
from types import MappingProxyType
from unittest.mock import patch

from benchmark.partner_beta import checkpoint_accounting_adapter as adapter
from benchmark.partner_beta import parent_projection_checkpoint as compact
from benchmark.partner_beta import saved_assessment_continuation as b

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/checkpoint-accounting-v1'
RESULT = ROOT/'data/audit/checkpoint_accounting_equivalence_v1.json'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False); stream.write('\n')


def run():
    began = time.monotonic(); actual = ROOT/b.c.OWNED
    assert sha(actual) == sha(ROOT/b.PARENT) == b.PARENT_SHA
    assert not OUT.exists() and not RESULT.exists(), 'One finite comparison only'
    assert not b.op._RUNNING and not b.op._MUTEX.locked()
    OUT.mkdir()
    save(OUT/'STARTED.json', {'at': datetime.now(timezone.utc).isoformat(),
        'maximum_seconds': 600, 'maximum_original_native_reads': 1,
        'no_production_hook_write_lifecycle_admission_or_call': True})
    def expired(*_): raise TimeoutError('Finite accounting comparison deadline')
    signal.signal(signal.SIGALRM, expired); signal.alarm(600)
    result = {'version': 'checkpoint-accounting-equivalence-1', 'state': 'incomplete',
        'native_activation_ready': False, 'original_event340_cause_established': False,
        'production_hook_installed': False, 'complete_atomic_admission_safety_proven': False}
    try:
        with ExitStack() as stack:
            denied = [stack.enter_context(patch(name, side_effect=b.denied)) for name in (
                'socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection.request',
                'benchmark.local_settings.read_setting', 'benchmark.partner_beta.semantic_suppliers_v1._read_claimed')]
            denied += [stack.enter_context(patch.object(b.c.OwnedCoordinator, '_write', side_effect=b.denied)),
                       stack.enter_context(patch.object(b.op, 'run', side_effect=b.denied))]
            plan = b.build(b.c._utc()); base = stack.enter_context(b.parent_catalogue())
            plans = b.c._load(base.plans_json); assert b.UID not in plans; plans[b.UID] = plan
            record = replace(base, plans_json=b.p.encoded(plans), source_json=b.p.encoded(b.sources()),
                handles=MappingProxyType({a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()}))
            stack.enter_context(patch.object(b.c, '_APPLICATION_INSTALLATIONS', MappingProxyType({record.project_id: record})))
            stack.enter_context(b.hooks(record, plan, base))
            original_read = b.c.OwnedCoordinator.snapshot; reads = []
            def capture(store):
                assert not reads, 'Do not repeat original parent validation'
                snap = original_read(store); reads.append(snap); return snap
            print('Obtaining the sole original native read-only accounting oracle.', flush=True)
            at = time.monotonic()
            with patch.object(b.c.OwnedCoordinator, 'snapshot', capture):
                store = b.op.JoinedStore(record, b.c._APPLICATION_INSTALLATIONS)
            assert len(reads) == 1; snapshot = reads[0]
            result['original_native_read_seconds'] = round(time.monotonic()-at, 3)
            assert len(snapshot['events']) == 462 and snapshot['tables'] == b.facts()['parent']['tables']
            cost = b.original_cost
            cutover = cost.previous.previous.facts()['parent']
            # Retain the complete authoritative map for later finite offline
            # comparisons; this data record is not an execution certificate.
            result['native_oracle'] = {'parent_sha256': b.PARENT_SHA,
                'metadata_sha256': b.p.sha(snapshot['metadata']),
                'accounting': deepcopy(snapshot['accounting']),
                'snapshot_from_original_reader': True}
            print('Native oracle passed; comparing unchanged cost and allowance functions.', flush=True)
            with store.locked():
                store.guard(); assert sha(actual) == b.PARENT_SHA
                with sqlite3.connect(actual.as_uri()+'?mode=ro', uri=True) as db:
                    db.execute('PRAGMA query_only=ON'); db.execute('PRAGMA trusted_schema=OFF'); db.execute('BEGIN')
                    context = b.p.sha({'metadata': record.metadata_json, 'sources': record.source_json,
                                      'plans': record.plans_json, 'marks': record.marks_json})
                    parent = compact.ParentProjection.bind_validated(db, snapshot,
                        parent_sha256=b.PARENT_SHA, context_sha256=context, allowed_new_unit=b.UID)
                    view = parent.read(db, parent_sha256=b.PARENT_SHA, context_sha256=context)
                    def recheck():
                        store.guard()
                        assert sha(actual) == sha(ROOT/b.PARENT) == b.PARENT_SHA
                    before = b.p.sha(snapshot['accounting'])
                    original_cost = cost.classify(snapshot, b.UID)
                    original_allowance = cost.allowance.assess(snapshot, cutover)
                    with adapter.accounting_snapshot(db, view, snapshot, recheck=recheck) as (adapted, lease):
                        adapted_cost = cost.classify(adapted, b.UID)
                        adapted_allowance = cost.allowance.assess(adapted, cutover)
                        body_reads = lease.body_reads
                    assert adapted_cost == original_cost and adapted_allowance == original_allowance
                    assert b.p.sha(snapshot['accounting']) == before
                    result['original_cost_result'] = original_cost
                    result['original_allowance_result_sha256'] = b.p.sha(original_allowance)
                    result['cost_and_allowance_exactly_equal'] = True
                    result['positive_comparison_original_body_reads'] = body_reads
                    result['raw_historical_parsing_still_occurs'] = True

                    # Counterfactuals are pure inputs, not altered historical
                    # records. Unknown/inconsistent charges cannot be cleared.
                    negatives = []
                    claim = next(r for r in snapshot['tables']['requests'].values() if r['unit'] == b.unsent.UID)
                    old_plan = snapshot['tables']['units'][b.unsent.UID]['plan']
                    m = old_plan['manifest']; row = m['rows'][claim['slot']]
                    original_response = json.loads(bytes.fromhex(claim['outcome']['raw_hex']))
                    for mode in ('unknown_usage', 'inconsistent_usage', 'unexpected_fee'):
                        response = deepcopy(original_response)
                        if mode == 'unknown_usage': response['usage']['unrecognized_counter'] = 0
                        elif mode == 'inconsistent_usage': response['usage']['total_tokens'] += 1
                        else: response['service_fee'] = 0
                        value, bill, failure, retry = b.previous.evaluate(m, row, claim['context'],
                            {'http_status': 200, 'raw': b.p.encoded(response).encode()})
                        assert not retry and (bill is None or bill['unexpected'])
                        if mode == 'inconsistent_usage': assert value is None and failure
                        scenario = {**snapshot, 'accounting': deepcopy(snapshot['accounting'])}
                        scenario['accounting']['financial_uncertainty']['offline_counterfactual'] = {
                            'reason': mode, 'settlement_proven': False, 'status': 'unresolved'}
                        expected = cost.classify(scenario, b.UID)
                        with adapter.accounting_snapshot(db, view, scenario, recheck=recheck) as (adapted, _):
                            observed = cost.classify(adapted, b.UID)
                        assert observed == expected and observed['estimated_cost_policy']['blocking_financial_uncertainty']
                        assert 'new_or_changed_financial_uncertainty' in observed['estimated_cost_policy']['blocking_reasons']
                        negatives.append({'case': mode, 'original_codec_stops': True,
                            'exact_accounting_agreement': True, 'blocked': True,
                            'existing_holds_and_risk_entries_retained': True,
                            'counterfactual_only_not_native_stored_state': True})

                    changed = {**snapshot, 'tables': {**snapshot['tables'], 'units': dict(snapshot['tables']['units'])}}
                    uid = next(iter(cost.facts()['parent']['tables']['units']))
                    changed['tables']['units'][uid] = {**snapshot['tables']['units'][uid],
                                                     'reserve': snapshot['tables']['units'][uid]['reserve']-1}
                    try: cost.classify(changed, b.UID)
                    except ValueError: original_rejected = True
                    else: raise AssertionError('Original changed-hold predicate did not reject')
                    try:
                        with adapter.accounting_snapshot(db, view, changed, recheck=recheck):
                            raise AssertionError('Changed inherited hold reached accounting')
                    except ValueError: pass
                    negatives.append({'case': 'changed_inherited_hold', 'original_rejected': original_rejected,
                                      'adapter_rejected_before_calculation': True})

                    real_digest = b.c.p.digest
                    target = ROOT/'benchmark/partner_beta/saved_assessment_continuation.py'
                    def changed_source(path):
                        return '0'*64 if Path(path) == target else real_digest(path)
                    with patch.object(b.c.p, 'digest', side_effect=changed_source):
                        try:
                            with adapter.accounting_snapshot(db, view, snapshot, recheck=recheck):
                                raise AssertionError('Changed native source accepted')
                        except ValueError: pass
                    negatives.append({'case': 'source_hash_mismatch', 'original_native_guard_rejected': True,
                                      'physical_source_file_modified': False})
                    result['negative_cases'] = negatives
                    assert not store.permits and db.total_changes == 0
                    db.rollback()
                assert sha(actual) == b.PARENT_SHA
            assert all(f.call_count == 0 for f in denied)
            result['state'] = 'offline_original_accounting_equivalence_passed_not_native_ready'
            result['same_original_global_lock_used'] = True
            result['original_full_parent_reads'] = 1
            result['remaining_requirements'] = [
                'Native reader integration and original exclusive atomic admission have not been implemented or proven.',
                'Authoritative fresh request/outcome/usage accounting remains a required native input; the adapter does not derive it from compact rows.',
                'All original history/no-resend, source/owner, plan/settings, price/time and retained-risk predicates must remain in the real path.',
                'OriginalBody references support pure cost/allowance parsing only; they do not masquerade as JournalBytes for unrelated prefix/archive consumers.',
                'The original continuation interrupted-parent exception is not added or widened by this adapter.',
            ]
    except BaseException as error:
        result['error_type'] = type(error).__name__; result['failure'] = traceback.format_exc()
        raise
    finally:
        signal.alarm(0)
        pins = json.loads((ROOT/'data/audit/saved_outcome_ack_real_v1_started.json').read_text())['immutable_sha256']
        result.update({'finished_at': datetime.now(timezone.utc).isoformat(),
            'elapsed_seconds': round(time.monotonic()-began, 3),
            'actual_ledger_sha256': sha(actual), 'parent_sha256': sha(ROOT/b.PARENT),
            'protected_sources_unchanged': all(sha(ROOT/n)==h for n,h in pins.items()),
            'source_sha256': {name: sha(ROOT/name) for name in (
                'benchmark/partner_beta/checkpoint_accounting_adapter.py',
                'benchmark/partner_beta/parent_projection_checkpoint.py',
                'scripts/prove_checkpoint_accounting_adapter.py', 'tests/test_checkpoint_accounting_adapter.py',
                'benchmark/partner_beta/estimated_cost_admission.py', 'benchmark/partner_beta/allowance_epoch_v1.py',
                'benchmark/partner_beta/allowance_20261113.py', 'benchmark/partner_beta/saved_assessment_accounting.py')},
            'real_provider_calls': 0, 'real_admissions': 0, 'real_ledger_mutations': 0,
            'new_estimated_cost_usd': '0.000000', 'new_reserved_usd': '0.000000',
            'retained_usd': '3.200000', 'available_usd': '46.800000',
            'prospective_new_cap_usd': '2.660000', 'actual_charges': 'unknown',
            'old_liabilities_and_holds_retained': True, 'holds_released': False,
            'historical_scores_changed': False})
        save(RESULT, result)
    assert result['actual_ledger_sha256'] == result['parent_sha256'] == b.PARENT_SHA
    assert result['protected_sources_unchanged']
    print(json.dumps({k: result[k] for k in ('state','elapsed_seconds','cost_and_allowance_exactly_equal',
        'native_activation_ready','retained_usd','available_usd')}))


if __name__ == '__main__':
    run()
