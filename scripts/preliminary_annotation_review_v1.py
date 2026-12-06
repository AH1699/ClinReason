"""Read-only display of a fixed preliminary review; no provider or scoring call."""
import argparse
import json

from benchmark.partner_beta import preliminary_annotation_review_v1 as review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    value = review.build()
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) if args.language == 'json'
          else review.render(value, args.language), end='\n' if args.language == 'json' else '')


if __name__ == '__main__': main()
