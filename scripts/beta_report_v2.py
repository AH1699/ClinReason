"""Print the maintained read-only report; no output files or model calls."""
import argparse
import json
from pathlib import Path

from benchmark.partner_beta import beta_report_v2 as report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--format', choices=('json', 'markdown'), default='markdown')
    parser.add_argument('--language', choices=('en', 'zh-Hans'), default='en')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--demo', action='store_true', help='Include authored wiring scenarios, not model results')
    source.add_argument('--observations', type=Path, help='JSON list of supplied item/reviewer/slot inputs; never treated as authenticated provider runs')
    args = parser.parse_args(); supplied = None
    if args.observations:
        if args.observations.is_symlink() or not args.observations.is_file() or args.observations.stat().st_size > 4*1024*1024:
            parser.error('Observations must be a regular JSON file no larger than 4 MiB')
        supplied = json.loads(args.observations.read_text())
    value = report.build(demo_language=args.language if args.demo else None, supplied=supplied)
    print(json.dumps(value, ensure_ascii=False, indent=2) if args.format == 'json' else report.render(value, args.language))


if __name__ == '__main__': main()
