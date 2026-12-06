"""Discover fixed saved beta evidence. No run ID, production or spending authority."""
import argparse
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ENTRY = 'BETA_START_HERE.md'
RECEIPTS = {
    'reports/score_gap_v2/verification.json':'2bdb844322ae2e8aa2af0f1841f02b71f234f60835c43bf17214a734119d0164',
    'data/audit/saved_extension_report_v2_verified.json':'1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d',
    'data/audit/s54_s57_format_mapping_v1_verified.json':'a37ff6b424a1205f7ba117d3c5498596aad75b5d00014b3405a450c87143fb41',
    'data/audit/coverage_policy_v1_verified.json':'3f83eac65289a0b43eb2f1d98db3231debf2b4968b96c4379b5dd95473ddfab1',
    'reports/offline_component_contrasts_v1/verification.json':'c652d408a77a8bd69005a8d898e3fe21db7a3f2c87dcadbf8b4087c67090fbd4',
    'data/audit/shared_operator_v1_correction_verified.json':'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe',
    'data/audit/owned_coordinator_v1_verified.json':'63c4fa4cb0fbab6e4e52d547787fa7ff5eab780b0f622aef8de5986e27a1ab0e',
    'data/audit/provider_installation_v6_verified.json':'5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787',
}
OBSERVED_AT = '2026-11-10T03:28:26.806922+00:00'
# Explicit installed-source update. Old receipts still authenticate the archived
# prior bytes; these exact new pins authenticate current CLOSED catalogue ASTs.
# Neither branch confers execution or financial authority.
INSTALLED_SOURCE_UPDATE = {
    'benchmark/partner_beta/shared_operator_v1.py': '256081ec96f679eff7f2c93142c4db29d4e44fcfe314d3198f83d50f4fef0c35',
    'benchmark/partner_beta/owned_coordinator_v1.py': 'bbd80e4b08e07607aea62a9a9f1d19bc75f773fe8b05a441dfabdda8f8dc14fa',
}
REMAINING = [
    'Verified actual provider/model/version/endpoint/alias routing, account, codec and secure supplier binding; unknown partner target is not configured.',
    'Authenticated relevant real-project history and consumed/uncertain exclusions. Current code requires complete history; no scoped-novelty alternative is adopted.',
    'Reviewed application-owned production installation and transport integration using the existing coordinator. Caller labels, paths or hashes cannot activate it.',
    'Fresh applicable prices, liabilities and bounded financial admission inside the same $50, retaining all holds; this recorded snapshot is not admission.',
    'Applicable disclosure authority for any third-party provider outside the existing Google/MiniMax scope.',
]


def require(ok, message):
    if not ok: raise ValueError(message)


def _read(name, expected):
    """Only code/receipt-selected relative paths, never caller-provided roots."""
    rel=Path(name)
    require(not rel.is_absolute() and '..' not in rel.parts and not any(p.startswith('.env') for p in rel.parts),
            'Invalid installed evidence path')
    path=ROOT/rel
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Linked evidence is not admitted')
    before=path.stat()
    require(path.is_file() and before.st_size<=33554432, 'Evidence type or size limit')
    raw=path.read_bytes(); after=path.stat()
    identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
    require(identity(before)==identity(after), 'Evidence changed while reading')
    require(hashlib.sha256(raw).hexdigest()==expected, 'Required saved evidence hash mismatch: '+name)
    return raw


def _empty_catalogue(raw, names):
    tree=ast.parse(raw)
    found={}
    for node in tree.body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in names:
                    v=node.value
                    found[target.id]=(isinstance(v,ast.Call) and isinstance(v.func,ast.Name) and
                        v.func.id=='MappingProxyType' and len(v.args)==1 and not v.keywords and
                        isinstance(v.args[0],ast.Dict) and not v.args[0].keys)
    require(set(found)==set(names) and all(found.values()), 'Production gate no longer matches saved closed state')


def _installed_source(path, prior_digest):
    if path not in INSTALLED_SOURCE_UPDATE:
        return _read(path,prior_digest)
    _read('data/audit/account_bound_experiment_v1_prior/'+path,prior_digest)
    return _read(path,INSTALLED_SOURCE_UPDATE[path])


def status():
    require((ROOT/ENTRY).is_file() and not (ROOT/ENTRY).is_symlink(), 'Installed start page unavailable')
    receipts={name:json.loads(_read(name,digest)) for name,digest in RECEIPTS.items()}
    report=receipts['reports/score_gap_v2/verification.json']
    require(report['status']=='verified' and report['tests_run']==16 and report['tests_failed']==report['tests_unrun']==0,
            'Accepted report verification required')
    for name in ('MEASURED_EN.md','MEASURED_ZH.md','measured.json'):
        raw=_read('reports/score_gap_v2/'+name,report['artifact_sha256'][name])
        if name=='measured.json': measured=json.loads(raw)
    authority=receipts['data/audit/saved_extension_report_v2_verified.json']
    source='data/audit/saved_extension_report_v2_readout.json'
    accepted=json.loads(_read(source,authority['artifact_sha256'][source]))
    require(measured['accepted_comparison']['cumulative']==accepted['cumulative'] and
            measured['source_authority']['sha256']==authority['artifact_sha256'][source], 'Measured result authority differs')
    counts=measured['counts']; c=accepted['cumulative']
    require(counts['planned_conversations']==18 and counts['gemini_complete']==17 and counts['baseline_complete']==18 and
            counts['planned_criterion_positions']==108 and counts['gemini_accepted_criteria']==105 and
            counts['missing_criterion_positions']==3, 'Original inventory differs')
    require(measured['measurement']['comparison_conditions']['candidate_settings_identical'] is False and
            measured['measurement']['comparison_conditions']['design_compatibility_only'] is True and
            measured['measurement']['comparison_conditions']['numeric_comparison_eligible'] is False and
            measured['models']=={'baseline':'MiniMax-M3.1-Flash','candidate':'gemini-3.5-flash-lite','judge':'gemini-3.8-flash'},
            'Original measured model or compatibility restriction differs')
    missing=[x for x in measured['stages'] if x['state']!='accepted']
    require(len(missing)==1 and (missing[0]['family_id'],missing[0]['language'],missing[0]['stage'])==
            ('HC-MT-TRIAGE-018','zh-Hans','update') and
            json.loads(missing[0]['failure'])['phase']=='post_response_time_guard' and
            c['overall']['gemini']['point'] is None and c['categories']['triage']['gemini']['point'] is None,
            'Original missing-score restriction differs')
    for family in ('overall',):
        require(c[family]['gemini']['missing_is_not_zero'], 'Missing cannot become zero')
    policy_receipt=receipts['data/audit/coverage_policy_v1_verified.json']; policy=policy_receipt['policy']
    require(policy['version']=='future-coverage-90-v1' and policy['adopted_for_future_runs'] and not policy['historical_activation'],
            'Prospective policy domain differs')
    _read('benchmark/partner_beta/coverage_policy_v1.py',policy_receipt['artifact_sha256']['benchmark/partner_beta/coverage_policy_v1.py'])
    demo_receipt=receipts['reports/offline_component_contrasts_v1/verification.json']
    require(demo_receipt['passed'] and demo_receipt['tests_run']==23, 'Accepted demo verification required')
    for name in ('README_EN.md','README_ZH.md','report.json'):
        p='reports/offline_component_contrasts_v1/'+name
        raw=_read(p,demo_receipt['artifacts_sha256'][p])
        if name=='report.json': demo=json.loads(raw)
    require(not demo['runtime_adopted'] and not demo['contrasts']['feeds_scorer'] and not demo['new_scoring_policy'],
            'Demonstration was promoted')
    budget=receipts['data/audit/s54_s57_format_mapping_v1_verified.json']['actual_budget']
    require(budget['observed_at']==OBSERVED_AT and budget['cost']['estimated_reserved_total_usd']=='39.923258' and
            budget['cost']['remaining_usd']=='10.076742' and budget['cost']['original_five_dollar_reservation_retained'] and
            measured['budget']['last_verified_at']==OBSERVED_AT and measured['budget']['cost']==budget['cost'],
            'Recorded budget or timestamp differs')
    shared=receipts['data/audit/shared_operator_v1_correction_verified.json']
    require(shared['runtime_catalogues_empty'] and not shared['actual_installation_activated'], 'Recorded activation state differs')
    for path,receipt,names in (
        ('benchmark/partner_beta/shared_operator_v1.py',shared,('_PRODUCTION_OPERATORS','_PRODUCTION_TRANSPORTS')),
        ('benchmark/partner_beta/owned_coordinator_v1.py',receipts['data/audit/owned_coordinator_v1_verified.json'],('_APPLICATION_INSTALLATIONS',)),
        ('benchmark/partner_beta/provider_installation_v6.py',receipts['data/audit/provider_installation_v6_verified.json'],('_APPLICATION_INSTALLATIONS',))):
        _empty_catalogue(_installed_source(path,receipt['artifact_sha256'][path]),names)
    links={
        'start':ENTRY,'english':'reports/score_gap_v2/MEASURED_EN.md','chinese':'reports/score_gap_v2/MEASURED_ZH.md',
        'structured':'reports/score_gap_v2/measured.json','verification':'reports/score_gap_v2/verification.json'}
    return {
        'version':'beta-saved-discovery-v1','read_only':True,'partner_api_required':False,
        'installed_source_binding':'financial-uncertainty-stop-v1-closed-catalogues',
        'verification_scope':'fixed installed saved receipts and selected artifacts, not fresh runtime/account/history verification',
        'links':{k:str(ROOT/v) for k,v in links.items()},
        'domains':{
            'saved_measured':{'models':deepcopy(measured['models']),'counts':deepcopy(counts),
                'overall':deepcopy(c['overall']),'categories':deepcopy(c['categories']),
                'unavailable_update':{'family_id':'HC-MT-TRIAGE-018','language':'zh-Hans','stage':'update',
                    'reason':'original_post_response_time_guard_rejection','criterion_positions':3},
                'missing_is_zero':False,'eligible_ranking':False,'candidate_settings_identical':False,
                'compatibility':'design_only_numeric_comparison_eligible_false','same_provider_bias_measured':None,
                'clinical_validation':False,'bilingual_signoff':False,'confirmation_exposed':True},
            'prospective_adopted_policy':{'policy':deepcopy(policy),'applied_to_saved_comparison':False,
                'execution_authority':False,'receipt':str(ROOT/'data/audit/coverage_policy_v1_verified.json')},
            'synthetic_demonstration':{'measured_performance':False,'feeds_scorer':False,'pairs':14,'examples':24,
                'english':str(ROOT/'reports/offline_component_contrasts_v1/README_EN.md'),
                'chinese':str(ROOT/'reports/offline_component_contrasts_v1/README_ZH.md'),
                'verification':str(ROOT/'reports/offline_component_contrasts_v1/verification.json')}},
        'recorded_budget':{'observed_at':OBSERVED_AT,'estimated_reserved_usd':'39.923258','remaining_usd':'10.076742',
            'same_cap_usd':'50.000000','fresh':False,'spending_permission':False,'invoice_verified':False,
            'provider_balance_verified':False,'all_holds_retained':True,'original_five_dollar_hold_retained':True,
            'source':str(ROOT/'data/audit/s54_s57_format_mapping_v1_verified.json')},
        'production':{'activation':'closed','spending_permission':False,'prerequisites':list(REMAINING),
            'catalogue_check':'pinned source AST only; no runtime or provider activation'},
        'historical_checkpoint_warning':'CURRENT_STATUS.md is the November6 checkpoint; its $23.691346 is not the current combined total.',
        'new_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000','holds_released':False,
        'no_successor':True}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.parse_args(argv)  # No caller paths, flags or IDs can confer authority.
    try: value=status()
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print('Saved beta discovery unavailable: required evidence failed verification. '+type(exc).__name__,file=sys.stderr)
        return 2
    print(json.dumps(value,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__': raise SystemExit(main())
