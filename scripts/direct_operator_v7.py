"""Unaccepted operator draft; real mode absent. Do not run as a verified beta."""
import argparse
import json
from benchmark.partner_beta import direct_operator_v7 as d


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('run', 'report', 'compare'))
    parser.add_argument('run_id')
    parser.add_argument('other_run_id', nargs='?')
    args = parser.parse_args(argv)
    if args.action == 'compare':
        parser.error('compare requires two run IDs') if args.other_run_id is None else None
        value = d.compare(args.run_id, args.other_run_id)
    else:
        parser.error('only compare takes another run ID') if args.other_run_id is not None else None
        value = (d.run if args.action == 'run' else d.report)(args.run_id)
    print(json.dumps(value, ensure_ascii=False))


if __name__ == '__main__':
    main()
