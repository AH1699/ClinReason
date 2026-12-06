"""Read-only saved shared-operator reports; production run remains closed."""
import argparse
import json
from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    report=sub.add_parser('report');report.add_argument('run_id',choices=op.NAMES);report.add_argument('--language',choices=('json','en','zh'),default='json')
    compare=sub.add_parser('compare');compare.add_argument('left',choices=op.NAMES);compare.add_argument('right',choices=op.NAMES)
    run=sub.add_parser('run');run.add_argument('project_id');run.add_argument('run_id')
    args=parser.parse_args(argv)
    if args.command=='run':op.run(args.project_id,args.run_id)
    elif args.command=='compare':print(json.dumps(archive.compare(args.left,args.right),ensure_ascii=False))
    else:
        value=archive.report(args.run_id)
        print(json.dumps(value,ensure_ascii=False) if args.language=='json' else archive.render(value,args.language))


if __name__=='__main__':main()
