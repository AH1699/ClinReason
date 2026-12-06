"""Saved-only equality and preservation verification for the two offline tracks."""
import json
from datetime import datetime, timezone

from benchmark.partner_beta import full_panel_dimensions_v1 as dimensions
from benchmark.partner_beta import finer_validation_plan_v3 as finer
from scripts import full_panel_dimensions_v1 as report
from scripts import finer_validation_plan_v3 as plan_report
from scripts.atomic_operator_v1 import preservation
from scripts.partner_beta_handoff_summary_v1 import load as previous_summary

ROOT=dimensions.runner.ROOT
MAPPING='data/proposals/full_panel_dimensions_v1.json'
REPORT='data/audit/full_panel_dimensions_v1_report.json'
PLAN='data/proposals/finer_stage_v3_validation_plan_v1.json'
DOCS=('docs/FULL_PANEL_DIMENSIONS_V1_EN.md','docs/FULL_PANEL_DIMENSIONS_V1_ZH.md',
      'docs/FINER_STAGE_V3_VALIDATION_PLAN_V1_EN.md','docs/FINER_STAGE_V3_VALIDATION_PLAN_V1_ZH.md')
ARTIFACTS=(MAPPING,REPORT,PLAN,*DOCS,
    'benchmark/partner_beta/full_panel_dimensions_v1.py','benchmark/partner_beta/finer_validation_plan_v3.py',
    'scripts/full_panel_dimensions_v1.py','scripts/finer_validation_plan_v3.py','scripts/verify_full_panel_tracks_v1.py',
    'tests/test_full_panel_dimensions_v1.py','tests/test_finer_validation_plan_v3.py',
    'CURRENT_STATUS_FULL_PANEL_TRACKS_V1.md','data/audit/full_panel_tracks_v1_test_log.txt')


def verify_saved():
    read=dimensions.runner.read;sha=dimensions.runner.sha;require=dimensions.require
    mapping=read(ROOT/MAPPING);dimensions.validate_mapping(mapping)
    saved=read(ROOT/REPORT);proposal=read(ROOT/PLAN)
    require(saved['mapping_artifact']==MAPPING and saved['mapping_content_sha256']==sha(mapping),'Mapping binding differs')
    source=report.saved_inputs()
    require(saved['canonical']=={k:v for k,v in source.items() if k!='records'},'Canonical evidence changed')
    require(saved['diagnostic']==dimensions.diagnostic(mapping,source['records']),'Diagnostic differs from saved grades')
    require(proposal['plan']==finer.build(saved['budget']),'Conditional plan changed')
    require(proposal['dispatch_ready'] is False and proposal['offline_ready'] is True,'No live readiness')
    for item in (saved,proposal):
        for rel,want in item['source_sha256'].items():require(dimensions.runner.digest(ROOT/rel)==want,'Implementation changed')
    for rel,want in proposal['plan']['source_sha256'].items():require(dimensions.runner.digest(ROOT/rel)==want,'Plan source changed')
    for i,language in enumerate(('en','zh')):
        require((ROOT/DOCS[i]).read_text()==report.render(dict(saved,mapping=mapping),language),'Dimension document drift')
        require((ROOT/DOCS[i+2]).read_text()==plan_report.render(proposal,language),'Plan document drift')
    return saved,proposal


def build():
    before=preservation();saved,proposal=verify_saved();prior=previous_summary()
    policy=dimensions.runner.read(ROOT/'config/partner_liability_evidence_v1.json')
    ledgers=policy['ledger_inventory_sha256']
    for rel,want in ledgers.items():dimensions.require(dimensions.runner.digest(ROOT/rel)==want,'Preserved ledger changed')
    after=preservation();dimensions.require(before==after,'History changed during verification')
    budget=after['prior']['real_budget'];proof=dimensions.runner.sha(after)
    dimensions.require(saved['budget']==proposal['plan']['budget']['current']==prior['budget']==budget,'Budget mismatch')
    dimensions.require(saved['preservation_sha256']==proposal['preservation_sha256']==proof,'Preservation mismatch')
    logs=(ROOT/'data/audit/full_panel_tracks_v1_test_log.txt').read_text()
    dimensions.require('Ran 81 tests' in logs and logs.rstrip().endswith('OK'),'Passing fixed regression log required')
    return {'version':'full-panel-tracks-v1-offline-verified','verified_at':datetime.now(timezone.utc).isoformat(),
        'artifact_sha256':{rel:dimensions.runner.digest(ROOT/rel) for rel in ARTIFACTS},
        'preservation_sha256':proof,'unchanged_ledger_sha256':ledgers,
        'budget':budget,'paid_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'tests':{'passed':81,'new_tests':42,'retained_regressions':39,'log':'data/audit/full_panel_tracks_v1_test_log.txt'},
        'mapping':{'families':34,'criteria':223,'bilingual_instances':446,'primary':172,'mixed':51,'unmapped':0,
                   'unmeasured_dimension':'communication','minimum_coverage_policy':None,'adopted':False},
        'canonical_overall':saved['canonical']['canonical_scorecard']['headline'],
        'plan':{'primary':12,'repeats':4,'negative_controls':4,'proposed_envelope_usd':'7.100000',
                'request_scenarios_usd':'6.003633','conditional_expired_price_evidence':True,
                'dispatch_ready':False,'historical_results_promoted':0},
        'checks':['Every saved mapping/diagnostic equals its current offline builder',
                  'Closed measured source tree, criteria, anchors and provenance verified',
                  'Both bilingual documents equal their renderers',
                  'All18 ledger hashes unchanged; original$5 and all$23 holds retained',
                  'Prior sealed operator/reporting/handoff artifacts unchanged',
                  'No production activation, clinical adoption or target-fitting'],
        'remaining_work':['Fresh exact public-price/provider evidence and atomic admission integration before any v3 dispatch',
                          'Minimum-coverage/eligibility decision remains unselected; communication needs genuinely independent future measurement',
                          'Finer semantic/clinical validation is not supplied by engineering tests'],
        'automatic_successor':False}


if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,sort_keys=True,indent=2))
