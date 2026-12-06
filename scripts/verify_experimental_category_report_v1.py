"""One bounded saved-data report plus fifteen finite offline reporting checks."""
from copy import deepcopy
from datetime import datetime, timezone
import json
import time

from scripts.shadow_criterion_slice_v1 import Files, canonical, require, sha
from benchmark.partner_beta import experimental_category_report_v1 as report
from benchmark.partner_beta import coverage_policy_v1 as coverage

m = report.m
ROOT = coverage.ROOT
BASE = 'data/proposals/experimental_category_report_v1/'
TRIAL_BASE = 'data/proposals/complete_conversation_trial_v1/'
AUDIT = 'data/audit/experimental_category_report_v1_'
SCRIPT = 'scripts/verify_experimental_category_report_v1.py'
MODULE = 'benchmark/partner_beta/experimental_category_report_v1.py'
PINS = {
    TRIAL_BASE + 'readout.json': 'f7cdd70d1bc0dc70532f0d29c74ee587f734ec559da3152b7ee1c656666f808e',
    TRIAL_BASE + 'source_bindings.json': 'a14d96bd2d0948dc3b34a70b392439546a26962ba7eea4990cf2c4643632829e',
    TRIAL_BASE + 'plan.json': '703789cba3dd59caeba79baa484051b7cb4ab714a132f67538d047cb9092da16',
    TRIAL_BASE + 'freeze.json': 'ff29a2c14eb8011ff5aa53ab87e6c72e5cbc11dd2e10f0d46f9d25005502f3ee',
    'scripts/complete_conversation_trial_v1.py': '9159f362b8d933896d10c709659dd07e81b7f81169004aa5ee63807ba6717992',
    'data/proposals/complete_conversation_missing_v1/evidence.json': '97938b35840a6115b4c3ef6e345dbe436d5cfeef51fe82d5d93cc86b4faae316',
    'data/audit/complete_conversation_missing_v1_receipt.json': '50af2d71c2dd4105ceb7949ce51515667e2c81653500559f6632eb0a77d11ed7',
    'data/proposals/shadow_criterion_slice_v1/comparison.json': '5561546bc7d6b56e6235a2f0942b4fc386bfe5b9839863fb3df53d1b50586408',
    'benchmark/partner_beta/coverage_policy_v1.py': '946fcce3386f98129f5496d385978d3283a03b581b230bf2fa6e8a9215d74f65',
    'benchmark/partner_beta/missing_reporting_v1.py': '15f3cc2e7f6dfefe90924de49a9d9fcdd58254821e1f90cba161b792baed7232',
    'scripts/coverage_proposal_counts_v1.py': '9539fa74732b4f801ddea2663499ad3b9c4e79286756b2cf294454b9f32f47b6',
    'scripts/shadow_criterion_slice_v1.py': '3df282a0f6e55be6ebb367e341d60a39ab2b8c88540745f82dafc29c46a6b3b0',
    'benchmark/scoring_s36.py': 'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03',
    'benchmark/scoring_s26.py': '8b6d9b055c2ffb1b460b26b7d52c50d6734efcbb2d23c953ee7687ef432306b0',
    'BETA_START_HERE.md': 'f2b4187d7a6a3e3038e89e90ed4e39f388762b1358f5170ea71ebeaba939f1d3',
    'CURRENT_STATUS_SCORE_GAP_V2.md': '467fbf9bdaa4bd9e7f8db562162f0d5f76159f2dc33441382d4a03c1c6607f54',
    'reports/score_gap_v2/measured.json': '5becf54ffd5a042954152f3de81bd2413315a9c8b97de6902e497f028d5bc0c1',
}


def write_new(path, value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    with (ROOT / path).open('x', encoding='utf-8') as stream:
        stream.write(text)


def fixture_copy(bundle, binding):
    b, e = deepcopy(bundle), deepcopy(binding)
    b['domain'] = e['domain'] = report.DOMAINS[1]
    for row in b['records']:
        row['domain'] = report.DOMAINS[1]
        row['source']['kind'] = 'mechanical_copy_of_saved_not_new_judgment'
        e['sources'][row['identity']['conversation_id']]['kind'] = row['source']['kind']
    return b, e


def withhold(bundle, reason):
    outcome = bundle['records'][0]['outcome']
    outcome.update(withheld=True, withholding_reasons=[deepcopy(reason)], arithmetic_invoked=False)
    for key in ('point_score', 'criterion_score_interval', 'numeric_inputs', 'stage_credit_vectors',
                'hard_fail', 'independent_dimension_review', 'threshold_claim'):
        outcome[key] = None


def refused(call, message):
    try:
        call()
    except ValueError as error:
        require(str(error) == message, 'Unexpected rejection: ' + str(error))
        return message
    raise AssertionError('Invalid input accepted')


def legacy_fixture():
    protocol = {key: 'legacy-mechanical-fixture-v1' for key in m.PROTOCOL_FIELDS}
    protocol['version'] = report.SCORE_VERSION
    planned = []; records = []
    for category, values in zip(m.CATEGORIES, ((0, 100), (20, 40), (60, 80))):
        for language, value in zip(m.LANGUAGES, values):
            item = {'family_id': 'mechanical-' + category, 'language': language, 'category': category,
                    'case_hash': m.policy_hash({'fixture': category, 'language': language})}
            planned.append(item)
            records.append({**item, 'protocol': deepcopy(protocol),
                'stages': {stage: {'candidate': 'accepted', 'judge': 'accepted'} for stage in m.STAGES},
                'score': {'score_version': report.SCORE_VERSION, 'point_score': value,
                          'criterion_score_interval': [value, value], 'hard_fail': False, 'independent_dimension_review': []}})
    return planned, records, protocol


def check_trial_frame(value):
    require(value['planned'] == 4 and value['planned_stages'] == 8 and value['planned_criteria'] == 24, 'Trial denominator changed')
    require(value['overall'] is None and value['ranking'] is None and not value['numeric_comparison_eligible'], 'No trial aggregate')
    for candidate in value['candidates'].values():
        require(candidate['planned'] == 2 and candidate['overall'] is None, 'Per-candidate frame')
        for category, group in candidate['categories'].items():
            require(group['value'] is None and group['eligible'] is False and group['future_policy_applied'] is False, 'Category not eligible')
            require(all(g['planned'] == (1 if category == 'triage' else 0) for g in group['languages'].values()), 'No invented panel')


def run(files, results, examples, progress):
    plan = files.read(BASE + 'plan.json')
    for path, digest in PINS.items():
        files.raw(path, digest)
    files.raw(SCRIPT); files.raw(MODULE)
    readout = files.read(TRIAL_BASE + 'readout.json'); bindings = files.read(TRIAL_BASE + 'source_bindings.json')
    before = canonical([readout, bindings])
    source = {'kind': 'saved_experimental_trial', 'path': TRIAL_BASE + 'readout.json',
              'readout_sha256': PINS[TRIAL_BASE + 'readout.json'], 'bindings_path': TRIAL_BASE + 'source_bindings.json',
              'bindings_sha256': PINS[TRIAL_BASE + 'source_bindings.json'],
              'scorer_sha256': PINS['benchmark/scoring_s36.py'], 'trial_plan_sha256': PINS[TRIAL_BASE + 'plan.json']}
    bundle, binding = report.inputs(readout, bindings, source)
    natural = None; legacy_evidence = {}
    for name in plan['method_order']:
        progress['active_method'] = name
        require(time.monotonic() - files.started < 60, 'Time bound')
        b, e = fixture_copy(bundle, binding)
        detail = {}
        if name == 'accepted_four_outcomes':
            natural = report.trial_report(bundle, binding); check_trial_frame(natural)
            require([u['score']['point_score'] for u in natural['units']] == plan['expected']['natural_points'], 'Original points changed')
            for u, original in zip(natural['units'], readout['conversations']):
                require(u['saved_outcome_sha256'] == m.policy_hash(original), 'Complete saved outcome binding')
            detail = {'points': plan['expected']['natural_points'], 'original_plan_sha256': natural['original_plan_sha256']}
        elif name == 'mechanical_scored_zero':
            b['records'][0]['outcome'].update(point_score=0, criterion_score_interval=[0, 0])
            value = report.trial_report(b, e); check_trial_frame(value); unit = value['units'][0]
            require(unit['state'] == 'scored_zero' and unit['score_available'] and report.display_unit(unit) == '0.0', 'Zero lost')
            examples.append({'name': name, 'domain': b['domain'], 'state': unit['state'], 'display': report.display_unit(unit)})
            detail = {'unit': unit}
        elif name in ('criterion_review_reason', 'configured_error_review_reason', 'safety_review_reason', 'revision_review_reason'):
            reason = {'stage_slot_id': 'stage-01', 'kind': 'criterion_review', 'index': 1}
            if name == 'configured_error_review_reason':
                reason = {'stage_slot_id': 'stage-01', 'kind': 'error_review',
                          'error_id': e['plan'][0]['stage_slots']['stage-01']['configured_error']}
            elif name in ('safety_review_reason', 'revision_review_reason'):
                reason = {'stage_slot_id': 'stage-02', 'kind': 'observation_review', 'dimension': name.split('_')[0]}
            withhold(b, reason); value = report.trial_report(b, e); check_trial_frame(value); unit = value['units'][0]
            require(unit['state'] == 'semantic_review' and not unit['score_available'] and unit['reasons'] == [reason], 'Review reason lost')
            require(value['candidates']['candidate-a']['categories']['triage']['languages']['en']['reasons'][0]['reason'] == reason, 'Category reason lost')
            examples.append({'name': name, 'domain': b['domain'], 'state': unit['state'], 'display': report.display_unit(unit)})
            detail = {'unit': unit}
        elif name == 'both_stage_absences_grouped':
            detail['variants'] = []
            for slot in ('stage-01', 'stage-02'):
                b, e = fixture_copy(bundle, binding)
                reason = {'stage_slot_id': slot, 'kind': 'unavailable_or_unrun_stage'}
                withhold(b, reason); value = report.trial_report(b, e); check_trial_frame(value); unit = value['units'][0]
                require(unit['state'] == 'unavailable' and unit['reasons'] == [reason] and not unit['score_available'], 'Absence became review/zero')
                examples.append({'name': name + ':' + slot, 'domain': b['domain'], 'state': unit['state'], 'display': report.display_unit(unit)})
                detail['variants'].append(unit)
        elif name == 'legacy_zero_interval_unknown_absent':
            p, r, protocol = legacy_fixture()
            r[1]['score'].update(point_score=None, criterion_score_interval=[20, 100])
            r[2]['stages']['update']['judge'] = 'unknown'; r[2]['score'] = None
            r.pop()
            units = m.inventory(p, r, protocol); value = coverage.aggregate(units, coverage.config_for(p))
            require(value['planned'] == 6 and value['complete'] == 4 and value['missing'] == 2 and value['overall'] is None, 'Legacy frame')
            triage = value['categories']['triage']['value']
            require(triage['point_exact'] is None and triage['lower_exact'] == {'numerator': '10', 'denominator': '1'}
                    and triage['upper_exact'] == {'numerator': '50', 'denominator': '1'}, 'Interval midpoint/loss')
            require(any(u['reasons'] == ['update:judge:unknown'] for u in units)
                    and any(u['reasons'] == ['absent_record_delivery_not_inferred'] for u in units), 'Unknown/absence lost')
            for unit in units:
                if unit['score'] is None:
                    state = 'unknown_delivery' if 'unknown' in ' '.join(unit['reasons']) else 'absent_record'
                else:
                    low, _, point = m.bounds(unit['score'])
                    state = 'legacy_scoring_interval' if not point else 'scored_zero' if low == 0 else 'point'
                examples.append({'name': unit['family_id'] + ':' + unit['language'], 'domain': 'legacy_mechanical_fixture',
                                 'state': state, 'display': report.display_unit(unit)})
            detail = {'report': value, 'protocol': protocol, 'domain': 'legacy_mechanical_fixture',
                      'original_plan': p, 'input_records': r,
                      'fixture_source': {'path': SCRIPT, 'sha256': files.pins[SCRIPT], 'function': 'legacy_fixture'},
                      'unit_eligibility': [{'family_id': u['family_id'], 'language': u['language'],
                          'score_available': u['complete'], 'reasons': u['reasons'],
                          'category_eligible': value['categories'][u['category']]['eligible']} for u in units]}
            legacy_evidence['mixed_states'] = detail
        elif name == 'legacy_equal_language_topic_weights':
            p, r, protocol = legacy_fixture(); config = coverage.config_for(p)
            value = coverage.aggregate(m.inventory(p, r, protocol), config)
            require(config['language_weights'] == {l: '1/2' for l in m.LANGUAGES}
                    and config['category_weights'] == {c: '1/3' for c in m.CATEGORIES}, 'Weights changed')
            require(all(n == 1 for c in config['minimum_each_language'].values() for n in c.values()), 'Existing floor changed')
            require([value['categories'][c]['value']['point_exact'] for c in m.CATEGORIES] ==
                    [{'numerator': str(n), 'denominator': '1'} for n in (50, 30, 70)]
                    and value['overall']['point_exact'] == {'numerator': '50', 'denominator': '1'}, 'Original arithmetic')
            detail = {'config': config, 'report': value, 'domain': 'legacy_mechanical_fixture',
                      'protocol': protocol, 'original_plan': p, 'input_records': r,
                      'fixture_source': {'path': SCRIPT, 'sha256': files.pins[SCRIPT], 'function': 'legacy_fixture'}}
            legacy_evidence['equal_weights'] = detail
        elif name == 'legacy_fixed_common_denominators':
            p, r, protocol = legacy_fixture()
            value = m.compare(p, r, r[:-1], protocol, protocol, coverage.config_for(p), fixture_only=True)
            require(value['planned'] == 6 and value['matched_complete'] == 5 and not value['comparison_numeric_eligible'], 'Common denominator changed')
            require(all(value[k]['planned'] == 6 and value[k]['overall'] is None for k in ('left_common_subset', 'right_common_subset')), 'Common score filled')
            detail = {'report': value, 'domain': 'legacy_mechanical_fixture', 'protocol': protocol,
                      'original_plan': p, 'left_input_records': r, 'right_input_records': r[:-1],
                      'fixture_source': {'path': SCRIPT, 'sha256': files.pins[SCRIPT], 'function': 'legacy_fixture'}}
            legacy_evidence['common_subset'] = detail
        elif name == 'incompatible_protocol_refused':
            b['records'][0]['protocol']['trial'] = 'legacy'
            first = refused(lambda: report.trial_report(b, e), 'Incompatible experimental protocol')
            p, r, protocol = legacy_fixture(); r[0]['protocol']['judge'] = 'other'
            detail['errors'] = [first, refused(lambda: m.inventory(p, r, protocol), 'Mixed protocols forbidden')]
        elif name == 'incompatible_source_refused':
            b['records'][0]['source']['readout_sha256'] = '0' * 64
            detail['error'] = refused(lambda: report.trial_report(b, e), 'Incompatible source binding')
        elif name == 'original_plan_shrink_refused':
            b['planned'].pop()
            detail['error'] = refused(lambda: report.trial_report(b, e), 'Original experimental denominator differs')
        elif name == 'cross_domain_and_trial_interval_refused':
            b['records'][0]['domain'] = 'legacy_mechanical_fixture'
            first = refused(lambda: report.trial_report(b, e), 'Incompatible evidence domain')
            b, e = fixture_copy(bundle, binding)
            b['records'][0]['outcome'].update(point_score=None, criterion_score_interval=[20, 100])
            detail['errors'] = [first, refused(lambda: report.trial_report(b, e), 'Legacy interval is not a resolved trial point')]
        elif name == 'invalid_reason_reference_refused':
            withhold(b, {'stage_slot_id': 'foreign-stage', 'kind': 'criterion_review', 'index': 1})
            detail['error'] = refused(lambda: report.trial_report(b, e), 'Reason stage binding differs')
        else:
            raise AssertionError('Unplanned method')
        results.append({'method': name, 'passed': True, 'detail': detail})
        progress['active_method'] = None
    require(len(results) == 15 and canonical([readout, bindings]) == before, 'Method count/source preservation')
    natural['candidate_profiles'] = deepcopy(bindings['candidate_profiles'])
    natural['comparison_conditions'] = deepcopy(bindings['comparison_conditions'])
    natural['mechanical_examples'] = examples
    natural['legacy_fixture_evidence'] = legacy_evidence
    natural['cross_domain_aggregate'] = None
    en, zh = report.render(natural, examples, 'en'), report.render(natural, examples, 'zh-Hans')
    require('100.0' in en and 'WITHHELD' in en and 'interval; no point' in en and '未计划' in zh, 'Bilingual display')
    for path, digest in list(files.pins.items()):
        files.raw(path, digest)
    return natural, en, zh


def main():
    write_new(AUDIT + 'started.json', {'started_at': datetime.now(timezone.utc).isoformat(), 'one_pass': True})
    files = Files(); results = []; examples = []; error = None; hashes = {}; progress = {'active_method': None}
    try:
        mapping, en, zh = run(files, results, examples, progress)
        for name, value in (('mapping.json', mapping), ('README_EN.md', en), ('README_ZH.md', zh)):
            write_new(BASE + name, value)
            hashes[name] = sha((ROOT / (BASE + name)).read_bytes())
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    failed = int(error is not None and progress['active_method'] is not None)
    verification = {'version': report.VERSION, 'status': 'passed' if error is None else 'stopped_first_unexpected_failure',
        'methods_planned': 15, 'methods_passed': len(results), 'methods_not_passed': 15-len(results),
        'methods_failed': failed, 'methods_unrun': 15-len(results)-failed, 'active_method_on_stop': progress['active_method'],
        'error': error, 'results': results, 'seconds': round(time.monotonic()-files.started, 6),
        'selected_files': len(files.sizes), 'selected_bytes': sum(files.sizes.values()),
        'preserved_selected_sha256': files.pins if error is None else None, 'artifact_sha256': hashes,
        'conversation_score_recalculations': 0, 'semantic_reviews': 0, 'new_provider_calls': 0, 'financial_effect_usd': 0,
        'historical_scores_changed': False, 'production_adoption': False, 'successor_started': False}
    write_new(BASE + 'verification.json', verification)
    receipt = {k: v for k, v in verification.items() if k != 'results'}
    receipt['verification_sha256'] = sha((ROOT / (BASE + 'verification.json')).read_bytes())
    write_new(AUDIT + 'receipt.json', receipt)
    print(json.dumps({k: receipt[k] for k in ('status', 'methods_passed', 'methods_not_passed', 'error', 'seconds')}))
    if error:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
