"""Print an offline beta walkthrough; no API key, provider call or saved-score write."""
import argparse
import json

from benchmark.partner_beta import offline_scoring_walkthrough as report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    parser.add_argument('--section', choices=('all', 'components', 'arithmetic', 'scores', 'coverage'), default='all')
    args = parser.parse_args(argv)
    result = report.build()
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.language == 'json'
          else report.render(result, args.language, args.section), end='\n' if args.language == 'json' else '')


if __name__ == '__main__':
    main()
