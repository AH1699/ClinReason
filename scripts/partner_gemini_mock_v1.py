"""Mock-only partner/Gemini-v2 CLI. No live, resume, credentials or network command."""
import argparse
from pathlib import Path
from benchmark.partner_beta import partner_gemini_mock_v1 as u


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('rehearse','report','export','analysis'))
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--candidate-config',type=Path)
    p.add_argument('--fixture-faults',type=Path,help='Non-secret built-in fixture profiles only')
    p.add_argument('--simulation-unit-limit',default='5')
    p.add_argument('--language',choices=('en','zh'),default='en')
    a=p.parse_args()
    if a.command=='rehearse':
        if not a.candidate_config:p.error('rehearse requires a non-secret fixture candidate config')
        u.prepare(a.directory,u.runner.read(a.candidate_config),
                  faults=u.runner.read(a.fixture_faults) if a.fixture_faults else None,
                  simulation_unit_limit=a.simulation_unit_limit)
        r=u.run(a.directory)
    else:
        if a.candidate_config or a.fixture_faults:p.error('Saved report cannot replace frozen config/faults')
        r=u.report(a.directory)
    if a.command=='analysis':print(u.render(r,a.language));return
    out=u.export(r)
    if a.command!='export':
        out={k:v for k,v in out.items() if k!='fixture_scorecard'}
        out['fixture_point_coverage']=r['fixture_scorecard']['headline']['point_cells']
    print(u.encoded(out))


if __name__=='__main__':main()
