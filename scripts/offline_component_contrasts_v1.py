"""Print the offline contrast and score-availability example; no API or writes."""
import argparse
import json

from benchmark.partner_beta import offline_component_contrasts_v1 as report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    result = report.build()
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.language == 'json'
          else report.render(result, args.language))


if __name__ == '__main__':
    main()
