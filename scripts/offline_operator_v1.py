"""Run one inert benchmark and retain a verified bilingual analysis; no live mode."""
import argparse
import json
import sys
from benchmark.partner_beta import offline_operator_v1 as o


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run', help='new fixed local fixture, never resume')
    run.add_argument('--name', required=True); run.add_argument('--scenario', choices=tuple(o.SCENARIOS), default='complete')
    status = sub.add_parser('status', help='saved metadata; never infer process liveness')
    status.add_argument('--name', required=True); status.add_argument('--receipt-sha256')
    report = sub.add_parser('report', help='authenticate closed archive and analysis, read-only')
    report.add_argument('--name', required=True); report.add_argument('--receipt-sha256', required=True)
    report.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    if args.command == 'run':
        value = o.run(args.name, args.scenario, lambda n, total: print(f'Inert dispatch {n}/{total}', file=sys.stderr, flush=True))
    elif args.command == 'status': value = o.status(args.name, args.receipt_sha256)
    else:
        value = o.report(args.name, args.receipt_sha256)
        if args.language != 'json': print(o.render(value, args.language), end=''); return value
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))
    return value


if __name__ == '__main__': main()
