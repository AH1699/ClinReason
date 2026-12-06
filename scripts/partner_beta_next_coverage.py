"""Read-only next-cell planning. No grading, credentials, admission or transport.

Print a deterministic handoff, or verify its saved copy. This is not a runner
and intentionally fails if the closed-unit accounting/checkpoint has changed.
"""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal
import json

from benchmark.partner_beta import capture_import as capture, recovery_plan, runner
from benchmark.partner_beta.budget import require, sha

ARTIFACT = 'data/audit/partner_beta_next_coverage_v1.json'
CLOSEOUT = 'data/audit/partner_beta_recovery_live_closeout_v1.json'
CLOSEOUT_SHA = 'c394a313d0e77aac22b09899e21985feeae2f517e5247407bea2bdc6e4fd74fe'
PRICE = 'data/audit/partner_beta_recovery_live_prices_v1.json'


def money(value):
    return format(Decimal(value), '.6f')


def build(root=runner.ROOT):
    root = root.resolve()
    require(runner.digest(root / CLOSEOUT) == CLOSEOUT_SHA, 'Closeout changed')
    closeout = runner.read(root / CLOSEOUT)
    account = capture.accounting(root)  # SQLite mode=ro; never initializes a ledger.
    require(account['ledger_sha256'] == closeout['ledger_sha256'], 'Accounting changed; refresh planning explicitly')
    for path, expected in closeout['artifact_sha256'].items():
        require(runner.digest(root / path) == expected, 'Saved closeout evidence changed: ' + path)
    for path, key in [(closeout['run_directory'], 'new_run_tree'),
                      (recovery_plan.CLOSED, 'old_unit_tree'),
                      (capture.CAPTURE, 'original_capture_tree'),
                      (capture.OVERLAY, 'import_tree')]:
        require(recovery_plan.tree(root / path) == closeout[key], 'Protected tree changed: ' + path)
    meta = account['meta']
    require(meta['paid_admission'] is False and meta['partner_beta_recovery_live_v1']['closed']
            and meta['five_live_unit_v1']['closed'], 'A writer is not closed')
    manifest = runner.read(root / capture.REFERENCE / 'manifest.json')
    require(runner.digest(root / capture.REFERENCE / 'manifest.json') == capture.MANIFEST_HASH, 'Manifest changed')
    for path, expected in manifest['source_sha256'].items():
        require(runner.digest(root / path) == expected, 'Frozen source changed: ' + path)
    bundle = runner.panel(root)
    require(runner.schedule(bundle, manifest['candidate']['model']) == (manifest['cells'], manifest['rows']), 'Schedule changed')
    original = runner.read(root / capture.CAPTURE / 'terminal.json')
    records = closeout['request_records']
    completed_ids = {capture.REQUEST} | {r['original_logical_id'] for r in records}
    physical_ids = {capture.REQUEST} | {r['attempt_id'] for r in records}
    requests = {r['id']: r for r in account['requests']}
    dispatches = [e for e in account['events'] if e['action'] == 'dispatch_intent']
    require(Counter(e['request_id'] for e in dispatches) == Counter({r: 1 for r in physical_ids}), 'Unexpected/duplicate dispatch')
    require(len(completed_ids) == 6 and closeout['accepted'] == 5 and original['status'] == 'accepted_single_candidate_capture', 'Completed scope differs')
    logical = lambda row: sha({'run_manifest': capture.MANIFEST_HASH, 'job_id': row['id']})
    completed = {r['id'] for r in manifest['rows'] if logical(r) in completed_ids}
    require(len(completed) == 6, 'Completion overlay mismatch')
    first = next(r for r in manifest['rows'] if r['id'] not in completed)
    selected = [r for r in manifest['rows'] if r['cell_id'] == first['cell_id']]
    require(len(selected) == 6 and not any(r['id'] in completed for r in selected), 'First missing cell is partial; do not silently skip')
    require(selected == manifest['rows'][6:12], 'Unexpected next unit')
    seen = set()
    for row in selected:
        require(set(row['dependencies']) <= seen, 'Dependencies not earlier in the same unit')
        require(logical(row) not in requests, 'Previously reserved/attempted logical ID')
        seen.add(row['id'])
    # Existing per-model conservative commitments, not a new bill or permission.
    model_reserve = {r['model']: Decimal(r['full_commitment_usd']) for r in records}
    require(model_reserve == {'gemini-3.8-flash': Decimal(3), 'MiniMax-M3': Decimal(5), 'MiniMax-M3.1-Flash': Decimal(2)}, 'Planning reserve policy changed')
    next_reserve = sum(model_reserve[r['model']] for r in selected)
    committed = sum(Decimal(r['actual'] if r['state'] == 'settled' else r['bound']) / 1000000 for r in requests.values())
    allocations = {k: Decimal(v) / 1000000 for k, v in meta['allocations'].items()}
    used = {k: sum(Decimal(r['actual'] if r['state'] == 'settled' else r['bound']) / 1000000 for r in requests.values() if r['bucket'] == k) for k in allocations}
    cap = Decimal(meta['cap']) / 1000000
    require(committed == 23 and cap == 50 and used['partner'] == 0, 'Unexpected budget state')
    families = []
    for fid, entry in bundle['catalog'].items():
        langs = {}
        for lang in ('en', 'zh-Hans'):
            rows = [r for r in manifest['rows'] if manifest['cells'][r['cell_id']]['family_id'] == fid and manifest['cells'][r['cell_id']]['language'] == lang]
            done = sum(r['id'] in completed for r in rows)
            langs[lang] = {'accepted_api_jobs': done, 'remaining_api_jobs': 6-done,
                           'eligible_judge_points': sum(s['result']['eligible'] and s['result']['family_id'] == fid and s['result']['language'] == lang for s in closeout['conversation_scores'])}
        families.append({'family_id': fid, 'category': entry['category'], 'languages': langs})
    categories = {}
    for category in ('medication_safety', 'clinical_reasoning', 'triage'):
        subset = [f for f in families if f['category'] == category]
        categories[category] = {'families': len(subset), 'planned_api_jobs': len(subset)*12,
            'remaining_api_jobs': sum(x['remaining_api_jobs'] for f in subset for x in f['languages'].values()),
            'planned_judge_points': len(subset)*4,
            'eligible_judge_points': sum(x['eligible_judge_points'] for f in subset for x in f['languages'].values())}
    timings = []
    for event in dispatches:
        finish = [e for e in account['events'] if e['request_id'] == event['request_id'] and e['action'] == 'unknown_full_bound_retained']
        require(len(finish) == 1, 'Incomplete timing evidence')
        seconds = Decimal(str((datetime.fromisoformat(finish[0]['at']) - datetime.fromisoformat(event['at'])).total_seconds()))
        timings.append({'request_id': event['request_id'], 'dispatch_at': event['at'], 'capture_accounted_at': finish[0]['at'], 'seconds': money(seconds)})
    estimate = Decimal(original['token_estimate_before_tax_fees_usd']) + sum(Decimal(r['token_estimate_before_fees_usd']) for r in records)
    # Build only the first exact payload. Later live answers do not exist yet.
    bundle['models'][manifest['candidate']['model']] = {'provider': manifest['candidate']['provider']}
    initial = runner.wire.context(root, bundle, manifest['cells'], selected[0], {})
    require(initial['model'] == manifest['candidate']['model'], 'Candidate drift')
    prices = runner.read(root / PRICE)
    result = {
        'version': 'partner-beta-next-coverage-v1', 'mode': 'offline_plan_not_admission',
        'source_sha256': {capture.REFERENCE+'/manifest.json': capture.MANIFEST_HASH, CLOSEOUT: CLOSEOUT_SHA,
                         PRICE: runner.digest(root / PRICE), 'scripts/partner_beta_next_coverage.py': runner.digest(root / 'scripts/partner_beta_next_coverage.py')},
        'ledger_sha256': account['ledger_sha256'],
        'billing_disposition': {
            'checked_on': '2026-11-06', 'provider_verified_billed_usd': None, 'release_usd': '0.000000',
            'original_retained_usd': '5.000000', 'new_retained_usd': '18.000000',
            'observations': [
                'Saved six complete captures contain usage estimates, not authenticated settlement; no scoped invoice/settlement/reconciliation file found.',
                'Supported connector search surfaced no usable connected Google/MiniMax billing route; no connector installed or connected.',
                'Available in-app browser had no existing tabs; MiniMax required sign-in and Google AI Studio showed its public welcome page. Temporary read-only tabs closed; no login or agreement accepted.'
            ],
            'missing_evidence': 'Authenticated settled usage/bill attributable to these six requests, account/project and time windows, with currency, pricing tier, fees/taxes/credits and unrelated usage separated. An authorized read-only billing view or supplied provider export can resolve this; token estimates cannot.'},
        'secure_billing_access_check': {
            'services': ['MiniMax existing billing account', 'Google billing project used for Gemini calls'],
            'tool_discovery_auth_handoff_matches': 0,
            'available_browsers': ['Codex MCP Apps', 'ChatGPT in-app browser'],
            'connected_provider_app_tabs': 0,
            'iab_browser_capabilities': ['visibility', 'viewport'],
            'iab_tab_capabilities': ['pageAssets', 'webmcp'],
            'secure_auth_handoff_available': False, 'tool_returned_handoff_metadata': None,
            'ordinary_tab_markHandoff_is_not_authentication': True,
            'reason': 'No browserAuth/equivalent secure-auth method is exposed in this local tool environment. No usable authenticated provider session was available. No credentials or private browser/session stores were inspected.',
            'smallest_user_action': 'In the existing provider account, export settled usage/billing for the six calls or open an already signed-in billing page accessible to the task. MiniMax: Nov6 04:12 UTC and 14:19-14:24 UTC (four calls); Google: Nov6 14:18-14:23 UTC (two calls). Match project, models, provider IDs where present and captured usage. Supply no passwords, OTPs, cookies or API keys.'},
        'current_coverage': {'families': 34, 'family_language_cells': 68, 'complete_cells': 1,
            'planned_api_jobs': 408, 'accepted_api_jobs': 6, 'remaining_api_jobs': 402,
            'planned_judge_points': 136, 'eligible_judge_points': 2, 'missing_judge_points': 134,
            'category_and_overall_available': False, 'categories': categories, 'families_detail': families},
        'next_unit': {
            'selection_rule': 'First wholly unexecuted cell in frozen manifest order, using accepted capture/recovery overlay; stop if partially attempted. All six original rows, no score-based selection.',
            'cell_id': first['cell_id'], **manifest['cells'][first['cell_id']],
            'category': bundle['catalog'][manifest['cells'][first['cell_id']]['family_id']]['category'],
            'maximum_requests': 6, 'rows': [dict(r, original_logical_request_id=logical(r), planning_commitment_usd=money(model_reserve[r['model']])) for r in selected],
            'initial_payload_sha256': sha(initial['payload']), 'initial_payload_bytes': len(runner.encoded(initial['payload']).encode()),
            'dependent_live_payloads_available': False,
            'if_all_accepted': {'accepted_api_jobs_total': 12, 'remaining_api_jobs': 396, 'complete_cells': 2,
                                'fully_bilingual_families': 1, 'eligible_judge_points': 4, 'missing_judge_points': 132}},
        'budget': {'cap_usd': money(cap), 'committed_usd': money(committed), 'available_usd': money(cap-committed),
            'protected_partner_usd': money(allocations['partner']), 'nonpartner_headroom_usd': money(cap-committed-allocations['partner']),
            'partner_allocation_is_adjustable_internal_plan_not_owner_cap': True,
            'allocation_caps_usd': {k:money(v) for k,v in allocations.items()}, 'allocation_used_usd': {k:money(v) for k,v in used.items()},
            'six_call_planning_commitment_usd': money(next_reserve), 'if_reserved_now_committed_usd': money(committed+next_reserve),
            'if_reserved_now_available_usd': money(cap-committed-next_reserve), 'minimum_aggregate_release_needed_usd': money(next_reserve-(cap-committed-allocations['partner'])),
            'admissible_now': False, 'new_reservations': 0,
            'allocation_boundary': 'The reference bucket alone is capped at USD12, below a USD20 full-unit reservation. Any use of other nonpartner buckets must be explicitly supported by the execution policy and pass each bucket cap after reconciliation. No allocation transfer or calibration spend is authorized here.'},
        'reserve_options_not_adopted': {
            'maintain_partner_plan': 'Retain USD23 and protect USD25; only USD2 aggregate nonpartner headroom. Obtain evidenced reconciliation and a valid per-bucket plan before further reference admission.',
            'deliberate_reallocation_example': 'Moving USD19 of the internal partner allocation to reference would change caps to partner6/reference31/calibration6/contingency7. A USD20 reference reservation would then total USD43 committed and leave USD7 available, only USD6 earmarked for partner tests. This is arithmetic, not a recommendation or adopted allocation; it materially reduces partner test capacity and still needs current evidence/safe admission.',
            'request_specific_release_evidence': 'For each actual attempt: authenticated final charge inclusive of all components and attributable credits, or supported metered charges plus independently evidenced maximum residual fees/taxes/adjustments. Retain the resulting conservative liability; release only the excess over it with an additive reconciliation record. Reconcile only the proven subset if others remain unresolved.',
            'no_safe_partial_release_yet': 'No all-component charge/upper-liability evidence was available. Small token estimates, account balances or aggregate usage alone cannot justify partial release of USD5, USD3, USD5 or USD2 commitments.'},
        'breadth_tradeoff': {
            'beta_target_new_york': '2026-11-12T20:24:00-05:00',
            'recommended_immediate': 'Keep the frozen-order Chinese MEDSAFE013 six-call unit as the next proposal, after billing and admission dependencies. It creates the first live bilingual pair; it does not test another category.',
            'alternative_within_existing_population': [
                {'family_id': fid, 'language': 'en', 'category': category, 'api_jobs': 6,
                 'potential_judge_points': 2, 'original_manifest_indices_zero_based': [i for i,r in enumerate(manifest['rows']) if manifest['cells'][r['cell_id']]['family_id']==fid and manifest['cells'][r['cell_id']]['language']=='en']}
                for fid,category in [('HC-MT-TRIAGE-017','triage'),('HC-MT-REASON-014','clinical_reasoning')]],
            'benefit_and_cost': 'Each alternative adds first live evidence in an untested category for six jobs, but leaves the Chinese pair incomplete. Both alternatives together need 12 jobs and USD40 under simultaneous conservative reservations; USD23+40 exceeds the owner cap even if partner earmarking is removed. Stage finite units only after supported reconciliation, never assume they can be reserved together.',
            'recommended_later_decision': 'Before spending the remaining week on further medication families, explicitly decide whether to prioritize the first triage and reasoning cells for a cross-category checkpoint. If only one further unit fits before handoff, breadth may be more useful than bilingual pairing; accept the language gap explicitly.',
            'change_boundary': 'A category-first ordering would be a within-existing-population scheduling decision, not a new panel or rubric. It changes the current frozen traversal and therefore needs an explicit versioned scheduling decision preserving original identities/indices and historical manifest; no automatic reorder, new untouched-confirmation claim or score-driven selection.'},
        'planning_evidence': {'sample_cells': 1, 'sample_language': 'en', 'six_call_token_estimate_before_fees_usd': money(estimate),
            'same_cell_arithmetic_remaining_67_cells_usd': money(estimate*67), 'same_cell_arithmetic_full_68_cells_usd': money(estimate*68),
            'dispatch_to_capture_accounting_timings': timings, 'six_call_serial_observed_seconds': money(sum(Decimal(t['seconds']) for t in timings)),
            'five_call_recovery_elapsed_seconds': money(Decimal(str((datetime.fromisoformat(closeout['closed_at'])-datetime.fromisoformat(closeout['admission_at'])).total_seconds()))),
            'price_reviewed_at': prices['reviewed_at'], 'price_evidence_valid_until': prices['valid_until'],
            'uncertainty': 'Single English cell only. Chinese token counts, thinking, latency, other families and fees vary. Arithmetic extrapolation is not a quote, invoice, budget bound, elapsed-time guarantee or clinical calibration.'},
        'readiness': {'frozen_inputs_and_order_checked': True, 'six_unattempted_logical_ids_checked': True,
            'dependency_order_checked': True, 'initial_payload_built_offline': True, 'new_grading_or_rescoring': False,
            'closed_unit_and_history_unchanged': True, 'provider_calls': 0, 'credentials_read': 0,
            'paid_successor_ready': False,
            'next_external_dependencies': ['Supported billing settlement/reconciliation evidence', 'Partner endpoint/API shape, model, supported parameters, secure local credential, usage/billing terms and response/rate/timeout schema'],
            'dispatch_boundary': 'Planning only. Reuse existing runner/capture/claim controls in a separately scoped finite unit only after evidence and per-bucket budget checks pass and execution authority covers it. Closed recovery cannot advance; no reopening, retries, aliases, fallback, refill or automatic successor. Retain unknown-attempt commitments; inspect real dependent answers before binding judge payloads. Stop on access, provenance, billing or delivery uncertainty.',
            'scoring_boundary': 'S36/S99, A/B and exposed-confirmation restrictions unchanged. No tuning on two 100 scores, historical gap filling, imputed zeros, new panel or publication.'}}
    require(capture.accounting(root) == account, 'Read-only check raced with accounting change')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    result = build()
    if args.verify:
        require(runner.read(runner.ROOT / ARTIFACT) == result, 'Saved handoff does not reproduce')
        print(json.dumps({'verified': True, 'artifact': ARTIFACT, 'new_provider_calls': 0,
                          'new_reservations': 0, 'ledger_unchanged': True, 'paid_successor_ready': False}))
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
