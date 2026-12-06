"""Read-only verification receipt for a closed Gemini-primary v2 unit.

No transport, key lookup, spending, journal mutation, recovery or scoring changes.
Prints a receipt; saving it remains a separate reviewed documentation operation.
"""
import json
import sqlite3

from benchmark.partner_beta import gemini_primary_v2 as u
from scripts import gemini_primary_v2_summary as summary
from scripts.partner_beta_evidence import checkpoint, tree_hash


def exposure_history(events, budget):
    amounts, phases, dispatched = {}, {}, set()
    peak = pilot_peak = 0
    for event in events:
        action, rid = event['action'], event['request_id']
        details = event['details']
        if isinstance(details, str):
            details = json.loads(details)
        if action == 'reserved':
            u.require(rid not in amounts, 'Duplicate reservation')
            u.require(details['phase'] in ('pilot', 'completion'), 'Unknown phase')
            amounts[rid] = u.ticks(details['maximum_usd'])
            phases[rid] = details['phase']
        elif action == 'usage_accounted_not_settled':
            u.require(rid in amounts, 'Usage without a retained reservation')
            amounts[rid] = u.ticks(details['exposure_usd'])
        elif action == 'dispatch_intent':
            u.require(rid in amounts and rid not in dispatched, 'Unreserved or duplicate dispatch')
            dispatched.add(rid)
        u.require(all(v >= 0 for v in amounts.values()), 'Negative exposure')
        peak = max(peak, sum(amounts.values()))
        pilot_peak = max(pilot_peak, sum(v for k, v in amounts.items() if phases[k] == 'pilot'))
    u.require(sum(amounts.values()) == u.ticks(budget['version_exposure_usd']), 'Final exposure mismatch')
    u.require(len(dispatched) == budget['dispatches'], 'Physical dispatch mismatch')
    base = u.ticks(budget['base_exposure_usd'])
    u.require(base == u.BASE, 'Inherited baseline omitted or changed')
    return {'version_exposure_peak_usd': u.dollars(peak),
            'pilot_exposure_peak_usd': u.dollars(pilot_peak),
            'project_exposure_peak_usd': u.dollars(base + peak),
            'pilot_estimated_reserved_cap_respected': pilot_peak <= u.PILOT_CAP,
            'version_estimated_reserved_cap_respected': peak <= u.VERSION_CAP,
            'project_estimated_reserved_cap_respected': base + peak <= u.CAP,
            'unique_dispatch_intents': len(dispatched), 'invoice_verified': False}


def validate_closed(report, saved_report):
    summary.build(report)
    u.require(report == saved_report, 'Saved report does not equal read-only replay')
    u.require(report['physical_calls'] <= 242 and report['primary_calls'] <= 236,
              'Request limit exceeded')
    u.require(sum(report['counts'].values()) + report['dispatched_without_validated_outcome']
              == report['physical_calls'], 'Outcome counts do not reconcile')
    actual_recoveries = report['physical_calls'] - report['primary_calls']
    u.require(0 <= actual_recoveries <= 6 and report['recoveries'] <= 6,
              'Recovery request limit exceeded')
    u.require(report['never_dispatched_primary_slots'] == 236 - report['primary_calls'],
              'Unsent inventory does not reconcile')
    u.require(report['saved_candidates_reused_without_resend'] == 36, 'Saved answers not preserved')
    return {'physical_calls': report['physical_calls'], 'primary_calls': report['primary_calls'],
            'recovery_calls_dispatched': actual_recoveries,
            'recovery_reservations_including_any_unsent': report['recoveries'],
            'accepted_malformed_rejected_counts': report['counts'],
            'dispatched_without_validated_outcome': report['dispatched_without_validated_outcome'],
            'never_dispatched_primary_slots': report['never_dispatched_primary_slots']}


def build(root=u.runner.ROOT):
    directory = root / u.DIRECTORY
    registry = root / u.REGISTRY
    u.require((directory / 'terminal.json').exists(), 'Run is not closed; no final verification')
    before = tree_hash(directory), u.runner.digest(registry)
    # This verifies all frozen source bindings, request/response identities,
    # packet membership, local scoring, usage accounting and ledger hash chains.
    report = u.report(root)
    counts = validate_closed(report, u.runner.read(directory / 'report.json'))
    old_checkpoint = checkpoint(root)
    prior_closeout = u.runner.read(root / u.CLOSEOUT)
    with sqlite3.connect(registry.as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        events = [dict(row) for row in db.execute('SELECT * FROM events ORDER BY seq')]
    history = exposure_history(events, report['budget'])
    after = tree_hash(directory), u.runner.digest(registry)
    u.require(before == after, 'Closed evidence changed during verification')
    budget = u.compact(report['budget'])
    token_total = u.ticks(prior_closeout['all_post_boundary_token_estimate_usd'])
    token_total += u.ticks(budget['version_token_estimate_usd'])
    paths = [u.AUTHORITY, u.EVIDENCE, u.READY, u.CLOSEOUT, u.REGISTRY,
             u.DIRECTORY + '/manifest.json', u.DIRECTORY + '/report.json',
             u.DIRECTORY + '/terminal.json',
             'scripts/gemini_primary_v2_summary.py', 'tests/test_gemini_primary_v2_summary.py',
             'scripts/gemini_primary_v2_closeout.py', 'tests/test_gemini_primary_v2_closeout.py']
    if (directory / 'pilot_passed.json').exists():
        paths.append(u.DIRECTORY + '/pilot_passed.json')
    card = report['gemini_primary_scorecard']
    return {'version': 'gemini-primary-v2-read-only-closeout', 'verified_at': u.utc(),
            'terminal_reason': report['terminal_reason'], 'counts': counts,
            'pilot_passed': report['pilot_passed'],
            'saved_candidates_reused_without_resend': 36,
            'new_valid_candidate_answers': report['new_valid_candidate_answers'],
            'valid_new_judgments': report['valid_new_judgments'],
            'budget': budget, 'exposure_history': history,
            'all_post_boundary_token_estimate_usd': u.dollars(token_total),
            'token_estimates_already_included_in_exposure': True,
            'historical_holds_preserved_usd': '23.000000',
            'original_5_usd_reservation_preserved': True,
            'no_historical_hold_released': True, 'invoice_verified': False,
            'candidate': card['candidate'], 'judge': card['judge'],
            'headline': card['headline'], 'categories': card['categories'],
            'frozen_scoring_formula_changed': False, 'historical_judges_pooled': False,
            'clinical_validation': False, 'partner_compatibility': False,
            'saved_report_equals_read_only_replay': True, 'closed_evidence_unchanged_by_replay': True,
            'historical_checkpoint_verified': True, 'historical_checkpoint_sha256': u.sha(old_checkpoint),
            'run_tree': {'files': after[0][0], 'sha256': after[0][1]},
            'artifact_sha256': {p: u.runner.digest(root / p) for p in paths},
            'automatic_successor': False}


if __name__ == '__main__':
    print(u.encoded(build()))
