"""Read-only saved evidence plus optional CLOSED mocked operator artifacts.

Writes a new report only to an isolated temporary directory. No provider calls,
grades, score adoption, policy choice, real ledger or production enrollment.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import tempfile

from benchmark.partner_beta import prospective_reporting_v1 as r
from scripts.atomic_operator_v1 import preservation

ROOT=r.p.ROOT
SAVED='data/audit/beta_saved_interpretation_v1.json'


def historical():
    saved=r.p.shared.runner.read(ROOT/SAVED)
    # The preserved receipt chain binds every stored artifact and source. Keep
    # older protocol grades separate; never project them into accepted v3 data.
    runs=[]
    for directory,protocol in [('work/finer-anchor-pilot-v1','finer-anchor-pilot-v1'),
                               ('work/finer-representation-v2',r.finer.v2.VERSION)]:
        terminal=r.p.shared.runner.read(ROOT/directory/'terminal.json')
        r.missing.require(terminal['unit']['closed'] is True,'Closed diagnostic required')
        records={x['position']:{k:x[k] for k in ('state','value','payload_sha256')} for x in terminal['requests']}
        r.missing.require(terminal['planned']==16 and [x['position'] for x in terminal['requests']]==list(range(len(records)))
                          and terminal['dispatches']==len(records),'Closed sequential journal inventory changed')
        manifest=r.finer.v1.read(ROOT/('data/audit/finer_anchor_pilot_v1_manifest.json' if protocol=='finer-anchor-pilot-v1'
                                       else r.finer.TEMPLATE))
        # This closed, preserved journal proves the tail never reached dispatch.
        # The entirely unrun prospective v3 inventory remains not_observed.
        for pos in range(len(records),16):
            records[pos]={'state':'not_dispatched','value':None,'payload_sha256':manifest['requests'][pos]['payload_sha256']}
        runs.append({'source':directory,'terminal_sha256':r.p.shared.runner.digest(ROOT/directory/'terminal.json'),
                     'diagnostic':r.finer_diagnostics(records,protocol=protocol)})
    return {'canonical':{k:deepcopy(saved[k]) for k in ('candidate','judge','protocol','fixed_scope','saved_headline',
                'saved_categories','conversation_breakdown','comparison_eligibility','clinical_validation')},
            'canonical_source':SAVED,'canonical_source_sha256':r.p.shared.runner.digest(ROOT/SAVED),
            'closed_diagnostics_by_original_protocol':runs,'aligned_v3_readiness':r.finer_diagnostics({}),
            'historical_scores_changed':False,'historical_results_promoted':0}


def read_operator(directory,policy=None):
    directory=Path(directory).absolute()
    r.missing.require(directory.resolve()==directory and directory.is_relative_to(Path(tempfile.gettempdir()).resolve())
                      and not directory.is_relative_to(ROOT),'Read an isolated saved fixture artifact directory')
    summary=r.p.shared.runner.read(directory/'summary.json')
    required={'admission.sqlite','execution.sqlite','manifest.json','report.json','evidence-binding.json'}
    r.missing.require(set(summary['artifact_sha256'])==required,'Exact operator artifact set required')
    for rel,want in summary['artifact_sha256'].items():
        path=directory/rel
        r.missing.require(not path.is_symlink() and r.p.shared.runner.digest(path)==want,'Operator artifact changed: '+rel)
    for rel,want in summary['source_sha256'].items():
        r.missing.require(r.p.shared.runner.digest(ROOT/rel)==want,'Operator implementation changed: '+rel)
    report=r.p.shared.runner.read(directory/'report.json');manifest=r.p.shared.runner.read(directory/'manifest.json')
    bundle=r.p.shared.runner.panel()
    result=r.report_operator(report,manifest,bundle,policy,fixture_preview=policy is not None)
    # A self-comparison is an interface/denominator check, NOT a model ranking.
    comparison=r.compare_operators(report,manifest,report,manifest,bundle,policy,fixture_preview=policy is not None)
    return {'artifacts_sha256':deepcopy(summary['artifact_sha256']),'reporting':result,
            'comparison_interface_fixture':comparison,'comparison_uses_two_distinct_models':False}


def build(directory=None,policy=None):
    before=preservation()
    value={'version':r.VERSION,'role':'offline_interpretation_and_reporting_integration',
           'historical':historical(),'operator':read_operator(directory,policy) if directory else None,
           'cost':{'new_estimated_usd':'0.000000','new_reserved_usd':'0.000000',
                   'current':before['prior']['real_budget']},'provider_calls':0,
           'production_activation':False,'new_cases':0,'threshold_selected':False,
           'score_tuning':False,'partial_policy_adopted':False,'experimental_scorer_adopted':False}
    after=preservation();r.missing.require(before==after,'Saved history changed during report')
    value['preservation_sha256']=r.p.sha(after)
    value['source_sha256']={p:r.p.shared.runner.digest(ROOT/p) for p in
        ('benchmark/partner_beta/prospective_reporting_v1.py','scripts/prospective_beta_report_v1.py',
         'tests/test_prospective_reporting_v1.py','benchmark/partner_beta/missing_reporting_v1.py',
         'benchmark/partner_beta/finer_stage_contract_v3.py','config/finer_anchor_criteria_v1.json')}
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--operator-artifacts');parser.add_argument('--fixture-preview-policy')
    args=parser.parse_args()
    policy=r.p.shared.runner.read(Path(args.fixture_preview_policy)) if args.fixture_preview_policy else None
    result=build(args.operator_artifacts,policy)
    output=Path(tempfile.mkdtemp(prefix='clinreason-prospective-report-')).resolve()
    r.p.shared.runner.write(output/'report.json',result)
    print(json.dumps({'report':str(output/'report.json'),'sha256':r.p.shared.runner.digest(output/'report.json'),
                      'provider_calls':0,'cost':result['cost'],'source_sha256':result['source_sha256'],
                      'operator_included':result['operator'] is not None,'partial_policy_adopted':False,
                      'aligned_v3_accepted':result['historical']['aligned_v3_readiness']['accepted_primary_ordinal_points']},
                     indent=2,ensure_ascii=False,sort_keys=True))


if __name__=='__main__':main()
