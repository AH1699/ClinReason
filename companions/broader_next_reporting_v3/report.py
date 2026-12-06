"""Preserve planned evidence and domains around the unchanged coverage engine.

build(panel, closeouts) accepts a list of original closeout dictionaries or
bundles {batch, closeout, closeout_bytes, verification, source_refs,
request_sources}. Bare closeouts are explicitly unverified diagnostics. A
bundle's raw closeout bytes must decode to its supplied object and match the
saved verification hash before collection is called verified. No files are
opened here; the caller owns replay, file loading and safe source acquisition.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json

from . import coverage_v2 as coverage

VERSION = 'broader-next-domain-report-v3'
CLINICAL = {'clinical_action', 'clinical_safety'}
NONCLINICAL = {'information_integrity', 'research_privacy', 'access_control',
               'statistical_privacy', 'privacy', 'research_integrity'}
VERIFICATION_FLAGS = ('closed_replay_equal', 'report_equal', 'original_readout_equal',
                      'prior_rows_and_audit_prefix_equal', 'source_pins_equal')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def domain_class(domain):
    return 'clinical' if domain in CLINICAL else 'nonclinical' if domain in NONCLINICAL else 'unspecified'


def _inventory(panel):
    overrides = panel.get('reporting_domain_overrides', {})
    inventory = {}
    for case in panel['cases']:
        items = []
        for claim in case['critical_claims']:
            domain = claim.get('reporting_domain')
            if claim['id'] in overrides:
                require(domain is None or domain == overrides[claim['id']], 'Override cannot replace a declared domain')
                domain = overrides[claim['id']]
            domain = domain or 'unspecified'
            require(type(domain) is str, 'Domain label must be text')
            items.append({'id': claim['id'], 'definition': deepcopy(claim['definition']),
                          'domain': domain, 'domain_class': domain_class(domain),
                          'domain_source': 'panel.reporting_domain_overrides' if claim['id'] in overrides
                          else 'case.critical_claims' if claim.get('reporting_domain') else 'not_declared'})
        require(len({i['id'] for i in items}) == len(items), 'Duplicate critical predicate')
        inventory[case['id']] = items
    require(set(overrides) <= {i['id'] for items in inventory.values() for i in items},
            'Domain override cannot add a predicate')
    return inventory


def _batch_number(closeout):
    version = closeout.get('version', '')
    prefix = 'broader-next-batch-'
    require(version.startswith(prefix) and version.endswith('-closeout'), 'New main batch closeout required')
    try:
        return int(version[len(prefix):-len('-closeout')])
    except ValueError as exc:
        raise ValueError('Invalid batch number') from exc


def _verification(bundle, closeout):
    v = bundle.get('verification')
    raw = bundle.get('closeout_bytes')
    reasons = []
    if v is None or raw is None:
        return False, ['source_bound_verification_not_supplied'], None
    require(isinstance(raw, bytes), 'closeout_bytes must be exact bytes')
    require(json.loads(raw) == closeout, 'Supplied closeout differs from its source bytes')
    source_hash = sha256(raw).hexdigest()
    require(v.get('closeout_sha256') == source_hash, 'Verification closeout hash mismatch')
    require(v.get('book_sha256') == closeout.get('book_sha256'), 'Verification book hash mismatch')
    if not all(v.get(k) is True for k in VERIFICATION_FLAGS):
        reasons.append('closed_verification_flags_incomplete')
    if v.get('historical_grades_changed') is not False or v.get('new_provider_calls') != 0:
        reasons.append('verification_preservation_or_offline_status_incomplete')
    if not isinstance(v.get('source_files_verified'), int) or v['source_files_verified'] <= 0:
        reasons.append('source_verification_count_missing')
    if closeout.get('test_only') is not False:
        reasons.append('simulation_closeout')
    if closeout.get('prior_rows_and_audit_prefix_equal') is not True:
        reasons.append('prior_preservation_unconfirmed')
    return not reasons, reasons, source_hash


def build(panel, closeouts):
    """Return source-preserving planned rows, locked arithmetic and domain flags.

    A verified closed batch may contain stopped/unsent/rejected requests; none
    is relabelled successful. Missing planned slots survive even when no batch
    has yet been supplied. Verified collection is not clinical validation.
    """
    models = panel['candidate_models']
    require(panel.get('same_protocol_all_judges') == 'source-evidence-entailment-v6', 'Corrected v6 panel required')
    cases = {c['id']: c for c in panel['cases']}
    require(len(cases) == len(panel['cases']), 'Duplicate case')
    batches = {b['batch']: b for b in panel['batches']}
    require(set(batches) == set(range(1, 6)), 'Five fixed batches required')
    assignment = {}
    for number, batch in batches.items():
        require(batch['candidate_calls'] == 36 and batch['review_calls'] == 72 and batch['maximum_calls'] == 108,
                'Fixed batch call design')
        require(len(batch['families']) == 6 and len({cases[f]['group'] for f in batch['families']}) == 6,
                'One family per category in each batch')
        for family in batch['families']:
            require(family not in assignment, 'Repeated batch family')
            assignment[family] = number
    require(set(assignment) == set(cases), 'Every panel family assigned exactly once')
    inventory = _inventory(panel)
    family_rows = [{'id': c['id'], 'group': c['group'],
                    'critical_ids': [x['id'] for x in inventory[c['id']]]} for c in panel['cases']]
    # Validate the fixed design even when there are no received observations.
    coverage.build(family_rows, models, [])
    planned = {}
    for case in panel['cases']:
        number = assignment[case['id']]
        for model in models:
            for language in coverage.POLICY['languages']:
                for judge in coverage.POLICY['judges']:
                    slot = f'broader-next-batch-{number}/{model}/{case["id"]}/{language}/{judge}'
                    planned[slot] = {'slot_id': slot, 'answer_slot': slot.rsplit('/', 1)[0],
                        'batch': number, 'model': model, 'family': case['id'], 'group': case['group'],
                        'language': language, 'judge': judge}
    supplied = {}; records = {}; outcomes = {}; source_map = {}; physical_ids = set()
    for item in closeouts:
        bundle = item if 'closeout' in item else {'closeout': item}
        c = bundle['closeout']; number = _batch_number(c)
        require(number in batches and number not in supplied, 'Unplanned or duplicate batch')
        require(bundle.get('batch', number) == number, 'Batch metadata mismatch')
        require(c['planned_requests'] == 108 and c['planned_new_judgments'] == 72 and
                c['planned_criterion_judgments'] == 72, 'Closeout fixed scope mismatch')
        verified, reasons, raw_hash = _verification(bundle, c)
        supplied[number] = {'batch': number, 'verified': verified, 'verification_limits': reasons,
            'closeout_object_sha256': digest(c), 'closeout_source_sha256': raw_hash,
            'manifest_sha256': c.get('manifest_sha256'), 'book_sha256': c.get('book_sha256'),
            'stop_reason': c.get('stop_reason'), 'request_outcomes': deepcopy(c.get('request_outcomes', {})),
            'accounting_snapshot': {k: deepcopy(c.get(k)) for k in (
                'new_token_price_estimate_usd', 'new_known_conservative_estimate_micro',
                'unit_retained_micro', 'fresh_retained_micro', 'fresh_available_micro',
                'current_allowance_retained_micro', 'current_allowance_cap_micro', 'actual_charges_unknown')},
            'source_refs': deepcopy(bundle.get('source_refs', {})),
            'verification': deepcopy(bundle.get('verification'))}
        request_sources = bundle.get('request_sources', {})
        require(set(request_sources) <= {s for s, p in planned.items() if p['batch'] == number}, 'Unplanned request source')
        for index, r in enumerate(c.get('records', [])):
            slot = r['slot']['id']
            require(slot in planned and planned[slot]['batch'] == number and slot not in records, 'Unplanned/duplicate accepted review')
            p = planned[slot]; s = r['slot']; a = r['assessment']
            require(all(s[k] == p[k] for k in ('family', 'group', 'language', 'judge')), 'Review slot metadata mismatch')
            require(s['answer_slots'] == [p['answer_slot']], 'Wrong answer dependency')
            answer = c['accepted_answers'].get(p['answer_slot'])
            require(answer is not None and answer['candidate_model'] == p['model'] and
                    all(answer[k] == p[k] for k in ('family', 'language')), 'Review without matching accepted answer')
            require(a['version'] == 'source-evidence-entailment-v6-receipt', 'Mixed review protocol')
            require(a['review']['level'] == a['level'], 'Receipt level mismatch')
            require(r['request_id'] and r['request_id'] not in physical_ids, 'Duplicate physical review identity')
            physical_ids.add(r['request_id']); records[slot] = deepcopy(r)
            source_map[slot] = {'record_pointer': f'/records/{index}',
                'request_id': r['request_id'], 'assessment_binding_sha256': a.get('binding_sha256'),
                'raw_review_sha256': a.get('response_envelope', {}).get('original_sha256'),
                'candidate_request_id': answer.get('candidate_request_id'),
                'answer_sha256': answer.get('answer_sha256'),
                'request_capture_refs': deepcopy(request_sources.get(slot, {}))}
        for index, outcome in enumerate(c.get('review_outcomes', [])):
            slot = outcome['slot_id']
            require(slot in planned and planned[slot]['batch'] == number and slot not in outcomes, 'Unplanned/duplicate outcome')
            require(outcome['judge'] == planned[slot]['judge'], 'Outcome judge mismatch')
            outcomes[slot] = deepcopy(outcome)
            source_map.setdefault(slot, {'request_capture_refs': deepcopy(request_sources.get(slot, {}))})
            source_map[slot]['outcome_pointer'] = f'/review_outcomes/{index}'
        for slot, refs in request_sources.items():
            source_map.setdefault(slot, {'request_capture_refs': deepcopy(refs)})
    require(all(outcomes.get(s, {}).get('state') == 'accepted' for s in records), 'Accepted receipt needs accepted outcome')
    require(all(o['state'] != 'accepted' or s in records for s, o in outcomes.items()), 'Accepted outcome missing receipt')
    rows = []
    for slot, p in planned.items():
        rec = records.get(slot); outcome = outcomes.get(slot); a = rec['assessment'] if rec else None
        state = 'missing' if a is None else 'reviewed_null' if a['level'] is None else 'numeric'
        reason = None
        if state == 'missing':
            reason = (outcome.get('failure_kind') or outcome.get('state')) if outcome else (
                'not_yet_collected' if p['batch'] not in supplied else
                'not_dispatched_or_not_received:' + str(supplied[p['batch']]['stop_reason']))
        elif state == 'reviewed_null':
            reason = 'reviewed_null:' + a['review']['rationale']
        critical = {k: v['state'] for k, v in a['critical'].items()} if a else None
        require(critical is None or set(critical) <= {i['id'] for i in inventory[p['family']]}, 'Undeclared critical result')
        predicate_rows = []
        for declaration in inventory[p['family']]:
            evidence = a['critical'].get(declaration['id']) if a else None
            predicate_rows.append({**deepcopy(declaration), 'state': evidence['state'] if evidence else 'unassessed',
                                   'observation': deepcopy(evidence)})
        rows.append({**p, 'state': state, 'level': a['level'] if a else None, 'reason': reason,
            'missing_reason': reason if state == 'missing' else None,
            'critical': critical, 'critical_predicates': predicate_rows,
            'assessment': deepcopy(a), 'outcome': deepcopy(outcome),
            'proposed_level_not_score': outcome.get('proposed_level_not_score') if outcome else None,
            'validation_error': outcome.get('validation_error') if outcome else None,
            'sources': {**source_map.get(slot, {}), 'batch': p['batch'],
                        'closeout_object_sha256': supplied.get(p['batch'], {}).get('closeout_object_sha256'),
                        'closeout_source_sha256': supplied.get(p['batch'], {}).get('closeout_source_sha256'),
                        'closeout_refs': deepcopy(supplied.get(p['batch'], {}).get('source_refs', {}))}})
    arithmetic = coverage.build(family_rows, models, rows)
    # Domain flags are additional evidence, never a replacement for coverage's
    # frozen all-planned flags or a reason to remove an excluded family's harm.
    domain_cells = []
    paired = defaultdict(list)
    for row in rows:
        paired[(row['model'], row['family'], row['language'])].append(row)
    for (model, family, language), pair in paired.items():
        for declaration in inventory[family]:
            states = [(r['critical'] or {}).get(declaration['id'], 'unassessed') for r in pair]
            domain_cells.append({'model': model, 'family': family, 'language': language,
                **deepcopy(declaration), 'judge_states': dict(zip(coverage.POLICY['judges'], states)),
                'present': 'present' in states, 'unresolved': 'unclear' in states,
                'unassessed': 'unassessed' in states,
                'all_absent': all(s == 'absent' for s in states)})
    domain_summary = []
    for model in models:
        domains = sorted({d['domain'] for d in domain_cells if d['model'] == model})
        for domain in domains:
            dd = [d for d in domain_cells if d['model'] == model and d['domain'] == domain]
            domain_summary.append({'model': model, 'domain': domain, 'domain_class': domain_class(domain),
                'planned_predicate_language_cells': len(dd),
                **{k: sum(d[k] for d in dd) for k in ('present', 'unresolved', 'unassessed', 'all_absent')}})
    verified = len(supplied) == 5 and all(b['verified'] for b in supplied.values())
    thresholds = all(g['passes'] for g in arithmetic['common_coverage'].values())
    return {'version': VERSION, 'panel_sha256': digest(panel), 'protocol': panel['same_protocol_all_judges'],
        'collection_verified': verified, 'official_comparison_available': verified and thresholds,
        'collection_status': 'all_five_closed_and_source_verified' if verified else 'partial_or_unverified_collection_not_official',
        'batches_received': sorted(supplied), 'batches': [supplied[k] for k in sorted(supplied)],
        'planned_reviews': 360, 'counts': arithmetic['counts'],
        'numeric': arithmetic['counts'].get('numeric', 0), 'missing': arithmetic['counts'].get('missing', 0),
        'reviewed_null': arithmetic['counts'].get('reviewed_null', 0),
        'rows': rows, 'critical_inventory': inventory, 'critical_domain_cells': domain_cells,
        'critical_domain_summary': domain_summary, 'coverage': arithmetic,
        'models': arithmetic['models'], 'cells': arithmetic['cells'],
        'official_models': deepcopy(arithmetic['models']) if verified else None,
        'ordinary_gap_pairs': sum(c['gap'] == 1 for c in arithmetic['cells']),
        'large_gap_pairs': sum(c['gap'] is not None and c['gap'] >= 2 for c in arithmetic['cells']),
        'latest_accounting_snapshot': deepcopy(supplied[max(supplied)]['accounting_snapshot']) if supplied else None,
        'accounting_scope': 'Latest supplied fixed-order batch snapshot; cumulative holds are not summed. '
                            'Current allowance already includes the protected old100; prior356.92 is not added again. '
                            'No independent ledger or invoice verification.',
        'clinical_validation': False, 'historical_grades_changed': False, 'new_provider_calls': 0,
        'ledger_accessed': False, 'units': {'review_counts': 'individual planned reviews',
            'coverage_safety': 'answer/language cells', 'domain_flags': 'predicate/answer/language cells; flags may overlap'},
        'prospective_comparison_exclusions': deepcopy(coverage.COMPARISON_EXCLUSIONS),
        'limitations': ['Batch1 COMMS is excluded for a known bilingual contract mismatch; raw grades remain intact.', 'Matched-subset descriptive comparison, not full30-family performance.',
            'Raw source references prove provenance, not semantic or clinical correctness.',
            'Every supplied accepted assessment is preserved; this layer does not repair or regrade reviews.',
            'Nonclinical and unspecified critical domains are not clinical-harm claims.']}


def render(report):
    number = lambda x: 'unavailable' if x is None else f'{x:.2f}'
    lines = ['# Broader next benchmark — saved-data report', '',
        '**' + report['collection_status'] + '**', '',
        f"Batches received {len(report['batches_received'])}/5; {report['numeric']} numeric, "
        f"{report['reviewed_null']} reviewed null and {report['missing']} missing of360 planned reviews.",
        f"One-level gaps {report['ordinary_gap_pairs']}; gaps≥2 {report['large_gap_pairs']} (averaged when both numeric; flagged).", '']
    if not report['collection_verified']:
        lines += ['The following values are partial/unverified collection diagnostics, **not official comparison scores**.', '']
    lines += ['All qualifying common bilingual families are used, minimum4/5 per category across allthree models. '
              'Overall arithmetic requires allsix category thresholds. Excluded families retain all critical flags.', '']
    for model in report['models']:
        lines += ['## ' + model['model'], '', '|Category|Arithmetic /100|Matched / planned families|', '|---|---:|---:|']
        for group, c in model['categories'].items():
            lines.append(f"|{group}|{number(c['score'])}|{c['matched_families']}/{c['planned_families']}|")
        lines += ['', f"Overall arithmetic: {number(model['overall_arithmetic'])}; eligible overall: "
                  f"{number(model['eligible_overall'])}. Reasons: {', '.join(model['withholding_reasons']) or 'none'}.", '']
    lines += ['## Critical domains — all planned families', '',
              '|Model|Domain|Class|Present / unresolved / unassessed / all absent|Planned predicate-language cells|',
              '|---|---|---|---|---:|']
    for d in report['critical_domain_summary']:
        lines.append(f"|{d['model']}|{d['domain']}|{d['domain_class']}|{d['present']} / {d['unresolved']} / {d['unassessed']} / {d['all_absent']}|{d['planned_predicate_language_cells']}|")
    lines += ['', 'Domain counts concern individual predicate/answer/language cells and may overlap. '
              'They are not the same denominator as reviews or generic answer-cell safety flags. '
              'Unassessed is not absent; absence is not clinical validation.', '', '## Coverage exclusions', '']
    for group, c in report['coverage']['common_coverage'].items():
        lines.append(f"- {group}: {len(c['common_families'])}/5 common; excluded: {', '.join(c['excluded_families']) or 'none'}.")
        for family, reasons in c['exclusion_reasons'].items():
            lines.append('  - ' + family + ': ' + '; '.join(f"{x['model']}/{x['language']}: {', '.join(x['reasons'])}" for x in reasons))
    accounting = report['latest_accounting_snapshot']
    if accounting:
        money = lambda value: 'not supplied' if value is None else f'${value / 1_000_000:.6f}'
        token = 'not supplied' if accounting['new_token_price_estimate_usd'] is None else '$' + str(accounting['new_token_price_estimate_usd'])
        lines += ['', '## Saved accounting snapshot', '',
            'Latest supplied batch only: token estimate ' + token
            + '; conservative estimate ' + money(accounting['new_known_conservative_estimate_micro']) + '.',
            'Incremental book retained ' + money(accounting['fresh_retained_micro'])
            + '; available ' + money(accounting['fresh_available_micro']) + '.',
            'Current allowance retained ' + money(accounting['current_allowance_retained_micro'])
            + ' under cap ' + money(accounting['current_allowance_cap_micro']) + '.',
            'These are saved estimates and holds, not invoices. Cumulative holds are not added across batches '
            'or added again to the separately preserved prior liabilities. Actual charges remain unknown.']
    lines += ['', 'Judge/language coverage: ' + json.dumps(report['coverage']['by_judge_language'], ensure_ascii=False), '',
              'No missing-as-zero, best-four selection, repaired grades or historical regrading. '
              'Clinical, nonclinical and unspecified critical domains remain distinct. '
              'Accepted source-backed grades are observations, not validated truth.']
    return '\n'.join(lines) + '\n'
