"""Partner-beta foreground CLI. Live commands fail closed without reviewed proof."""
import argparse
import json
from pathlib import Path
from benchmark.partner_beta import runner
from benchmark.partner_beta import analysis
from benchmark.partner_beta import live
from benchmark.partner_beta import controller


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('rehearse','continue-offline','status','report','prepare-live','next-request',
                       'start-live','continue-live','rehearse-command','continue-command-fixture'))
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--max-fixture-calls',type=int)
    parser.add_argument('--candidate-config',type=Path,help='Non-secret provider/model configuration; prepare-live only')
    parser.add_argument('--profile-bundle',type=Path,help='Reviewed exact-request profiles or audited global envelopes; never keys')
    parser.add_argument('--max-jobs',type=int,help='Required bounded logical-job count,1..408; dependency skips consume positions')
    parser.add_argument('--max-seconds',type=int,help='Required between-request deadline,1..3600; in-flight request may finish later')
    parser.add_argument('--bucket',choices=('partner','reference','calibration','contingency'),default='reference')
    parser.add_argument('--dry-run',action='store_true',help='Prepare/proof-check only; never load credentials, reserve or send')
    parser.add_argument('--mock-fault',choices=('timeout','interrupt','missing_usage','malformed','rate_limit','release_unproven'))
    parser.add_argument('--mock-fault-job',type=int,default=0)
    args=parser.parse_args()
    if args.max_fixture_calls is not None and args.max_fixture_calls<1:
        parser.error('max-fixture-calls must be positive')
    commands=('start-live','continue-live','rehearse-command','continue-command-fixture')
    if args.dry_run and args.command not in commands:parser.error('--dry-run belongs to a bounded command')
    if args.mock_fault and args.command!='rehearse-command':parser.error('Mock faults only belong to a fresh command rehearsal')
    if args.command in commands:
        if args.max_jobs is None or args.max_seconds is None:parser.error('Specify --max-jobs and --max-seconds')
        if not 1<=args.max_jobs<=408 or not 1<=args.max_seconds<=3600:parser.error('Invalid job/time limits')
        fixture=args.command in ('rehearse-command','continue-command-fixture')
        if args.mock_fault and args.command!='rehearse-command':parser.error('Mock faults only belong to a fresh command rehearsal')
        if not fixture and not args.profile_bundle:parser.error('Live command requires --profile-bundle (empty template blocks safely)')
        if args.command in ('continue-live','continue-command-fixture') and args.candidate_config:
            parser.error('Continuation uses the frozen candidate, not a replacement config')
        bundle=runner.read(args.profile_bundle) if args.profile_bundle else {}
        if args.command in ('start-live','rehearse-command'):
            if not args.candidate_config:parser.error('Fresh command requires --candidate-config')
            candidate=runner.read(args.candidate_config);faults={}
            if args.mock_fault:
                rows=runner.schedule(runner.panel(),candidate['model'])[1]
                if not 0<=args.mock_fault_job<len(rows):parser.error('Mock fault job outside panel')
                faults[rows[args.mock_fault_job]['id']]=args.mock_fault
            live.initialize(args.directory,candidate,simulation=fixture,mock_faults=faults)
        result=controller.run(args.directory,bundle,max_jobs=args.max_jobs,max_seconds=args.max_seconds,
                              bucket=args.bucket,dry_run=args.dry_run,fixture=fixture)
        print(json.dumps(result,ensure_ascii=False,indent=2));return
    if args.command=='prepare-live':
        if not args.candidate_config:parser.error('prepare-live requires --candidate-config')
        candidate=runner.read(args.candidate_config)
        runner.require(set(candidate)<={'provider','model','adapter'},'Unknown or secret-bearing candidate configuration field')
        live.initialize(args.directory,candidate)
        print(json.dumps({'status':'prepared_offline_only','paid_calls':0,'directory':str(args.directory.absolute())}));return
    if args.command=='next-request':
        result=live.prepare(args.directory)
        # Public benchmark payload only; no credential discovery or account preflight.
        print(json.dumps(result,ensure_ascii=False,indent=2));return
    if args.command=='rehearse':runner.initialize(args.directory)
    if args.command in ('rehearse','continue-offline'):
        result=runner.execute(args.directory,runner.FixtureTransport(),limit=args.max_fixture_calls)
    elif args.command=='report':
        offline=runner.read(args.directory/'manifest.json')['mode']=='offline_fixture'
        result=runner.report(args.directory) if offline else live.report(args.directory)
        fixture=result['simulation_only']
        destination=args.directory if fixture else args.directory/'reports'/runner.sha(result)
        destination.mkdir(mode=0o700,parents=True,exist_ok=True)
        path=destination/('fixture-analysis.json' if fixture else 'prospective-analysis.json')
        if path.exists():
            runner.require(runner.read(path)==result,'Saved report differs; no overwrite')
        else:runner.write(path,result)
        for lang in ('EN','ZH'):
            text=analysis.render(result,lang);doc=destination/f'ANALYSIS_{lang}.md'
            if doc.exists():runner.require(doc.read_text()==text,'Saved analysis differs; no overwrite')
            else:
                from benchmark.run_guard_s37 import _write_exclusive
                _write_exclusive(doc,text.encode())
        result={'path':str(path.absolute()),'simulation_only':fixture,'report_written':True,'new_paid_calls':0}
    else:
        fixture=runner.read(args.directory/'manifest.json')['mode']=='offline_fixture'
        result=runner.status(args.directory) if fixture else live.report(args.directory)['status']
        if not fixture:result['controller']=controller.status(args.directory)
    if 'budget' in result:
        result['budget']={k:v for k,v in result['budget'].items() if k!='requests'}
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
