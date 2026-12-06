"""Offline CLI: saved topic cards, component example or coverage mechanics."""
import argparse
import json

from benchmark.partner_beta import beta_scorecard_v1 as report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('saved', 'components', 'coverage-demo'), default='saved')
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    if args.mode == 'components': value = report.components.build()
    elif args.mode == 'coverage-demo': value = report.coverage_demo()
    else: value = report.load()
    if args.mode != 'saved' or args.language == 'json':
        print(json.dumps(value, ensure_ascii=False, indent=2))
    else:
        print(report.render(value, args.language), end='')


if __name__ == '__main__': main()
