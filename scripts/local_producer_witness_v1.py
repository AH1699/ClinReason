"""Fixed local trusted-host producer and saved reader; no provider options."""
import argparse
import json
from benchmark.partner_beta import local_producer_witness_v1 as w


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run-inert');run.add_argument('--name',required=True)
    report=sub.add_parser('report');report.add_argument('--name',required=True);report.add_argument('--archive')
    for child in (run,report):child.add_argument('--language',choices=('en','zh','json'),default='en')
    pair=sub.add_parser('compare');pair.add_argument('--left',required=True);pair.add_argument('--right',required=True)
    args=parser.parse_args(argv)
    if args.command=='run-inert':value=w.run_inert(args.name)
    elif args.command=='report':value=w.report(args.name,args.archive)
    else:value=w.compare(args.left,args.right)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2) if args.command=='compare' or args.language=='json'
          else w.render(value,args.language))
    return value


if __name__=='__main__':main()
