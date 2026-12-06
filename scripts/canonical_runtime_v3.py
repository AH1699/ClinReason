"""Canonical v3 saved reader/comparison; no public live runner or budget override."""
import argparse
import json
from benchmark.partner_beta import canonical_runtime_v3 as c


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    show = sub.add_parser('report'); show.add_argument('--name', required=True)
    show.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    compare = sub.add_parser('compare'); compare.add_argument('--left', required=True); compare.add_argument('--right', required=True)
    sub.add_parser('current-budget')
    args = parser.parse_args(argv)
    if args.command == 'report':
        value = c.report(args.name)
        print(json.dumps(value, ensure_ascii=False, indent=2) if args.language == 'json' else c.render(value, args.language))
    else:
        value = c.compare(args.left, args.right) if args.command == 'compare' else c.audit.current_snapshot()
        print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

