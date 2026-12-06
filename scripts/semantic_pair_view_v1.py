"""Offline component-pair examples and strict saved-review comparison (stdout)."""
import argparse
import json
from pathlib import Path

from benchmark.partner_beta import semantic_pair_view_v1 as view
from scripts.anchored_components_v1 import _unique


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    example = sub.add_parser('demo')
    example.add_argument('--language', choices=('en', 'zh-Hans'), default='en')
    saved = sub.add_parser('compare')
    saved.add_argument('--input', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'demo':
            value = view.demo(args.language)
        else:
            def invalid(value):
                raise ValueError('Non-JSON constant: '+value)
            payload = json.loads(args.input.read_text(encoding='utf-8'),
                                 object_pairs_hook=_unique, parse_constant=invalid)
            view.exact(payload, ('item', 'planned_reviewers', 'slots'), 'comparison input')
            value = view.compare(**payload)
    except (ValueError, OSError, UnicodeError, TypeError, KeyError) as exc:
        parser.exit(2, 'Offline comparison rejected: '+str(exc)+'\n')
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    main()
