"""Canonical local inert operator: execute, reopen, render and compare."""
import argparse
import json
from benchmark.partner_beta import canonical_runtime_v1 as runtime


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run-inert')
    run.add_argument('--name', required=True)
    run.add_argument('--transport', choices=('neutral', 'unclear', 'timeout'), default='neutral')
    run.add_argument('--maximum-requests', type=int, default=272)
    report = sub.add_parser('report')
    report.add_argument('--name', required=True)
    report.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    compare = sub.add_parser('compare')
    compare.add_argument('--left', required=True)
    compare.add_argument('--right', required=True)
    args = parser.parse_args(argv)
    if args.command == 'run-inert':
        value = runtime.execute(args.name, runtime.InertTransport(args.transport), maximum_requests=args.maximum_requests)
    elif args.command == 'compare':
        value = runtime.compare(args.left, args.right)
    else:
        value = runtime.report(args.name)
        if args.language != 'json':
            print(runtime.render(value, args.language))
            return value
    print(json.dumps(value, ensure_ascii=False))
    return value


if __name__ == '__main__':
    main()
