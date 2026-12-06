"""Compare already saved inert archives; no run, enrollment or dispatch command."""
import argparse
import json
from benchmark.partner_beta import offline_comparison_v1 as c


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--left', choices=c.ALIASES, default='complete')
    parser.add_argument('--right', choices=c.ALIASES, default='interval')
    parser.add_argument('--left-receipt-sha256', help='Optional extra check against the independently pinned saved receipt')
    parser.add_argument('--right-receipt-sha256', help='Optional extra check against the independently pinned saved receipt')
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    value = c.compare(args.left, args.right, left_receipt_sha256=args.left_receipt_sha256,
                      right_receipt_sha256=args.right_receipt_sha256)
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) if args.language == 'json'
          else c.render(value, args.language), end='\n' if args.language == 'json' else '')
    return value


if __name__ == '__main__': main()
