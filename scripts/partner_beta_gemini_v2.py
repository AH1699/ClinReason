"""Versioned configurable partner runner; only built-in mock execution is admitted."""
import argparse
from pathlib import Path
from benchmark.partner_beta import controller_gemini_v2 as controller


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('plan','run-mock','report','export','analysis'))
    p.add_argument('--directory',type=Path)
    p.add_argument('--candidate-config',type=Path)
    p.add_argument('--fixture-faults',type=Path)
    p.add_argument('--simulation-unit-limit',default='5')
    p.add_argument('--language',choices=('en','zh'),default='en')
    a=p.parse_args(argv)
    if a.command=='plan':
        if not a.candidate_config or a.directory or a.fixture_faults:p.error('plan requires config only')
        print(controller.encoded(controller.plan(controller.runner.read(a.candidate_config))));return
    if not a.directory:p.error('saved run directory required')
    if a.command=='run-mock':
        if not a.candidate_config:p.error('run-mock requires non-secret fixture configuration')
        controller.prepare(a.directory,controller.runner.read(a.candidate_config),
                           faults=controller.runner.read(a.fixture_faults) if a.fixture_faults else None,
                           simulation_unit_limit=a.simulation_unit_limit)
        result=controller.run(a.directory)
    else:
        if a.candidate_config or a.fixture_faults:p.error('saved replay cannot replace configuration')
        result=controller.report(a.directory)
    if a.command=='analysis':print(controller.render(result,a.language));return
    out=controller.export(result)
    if a.command!='export':
        out.pop('fixture_scorecard')
        out['fixture_point_coverage']=result['fixture_scorecard']['headline']['point_cells']
    print(controller.encoded(out))


if __name__=='__main__':main()
