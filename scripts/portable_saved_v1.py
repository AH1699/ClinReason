"""Validate/report anchored saved inputs at their original or relocated path."""
import argparse
import json
from benchmark.partner_beta import portable_saved_v1 as saved


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('catalog', help='List already-authenticated receipt identities; does not admit new ones')
    one = subs.add_parser('report')
    one.add_argument('--input', required=True)
    one.add_argument('--receipt-sha256', required=True)
    one.add_argument('--kind', choices=('fixture_archive', 'measured_readout'), default='fixture_archive')
    one.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    pair = subs.add_parser('compare', help='Compare two independently anchored fixture packages only')
    for side in ('left', 'right'):
        pair.add_argument('--'+side, required=True)
        pair.add_argument('--'+side+'-receipt-sha256', required=True)
    pair.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    if args.command == 'catalog': value = saved.catalog()
    elif args.command == 'report': value = saved.report(args.input, args.receipt_sha256, args.kind)
    else: value = saved.compare(args.left, args.right, args.left_receipt_sha256, args.right_receipt_sha256)
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) if args.command == 'catalog' or args.language == 'json'
          else saved.render(value, args.language))
    return value


if __name__ == '__main__': main()
