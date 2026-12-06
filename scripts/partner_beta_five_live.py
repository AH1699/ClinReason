"""Single approved finite unit; no retries, replacement runs or successor."""
import argparse
import json
from benchmark.partner_beta import five_live as unit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('prepare', 'admit', 'step-once', 'inspect-update', 'report'))
    p.add_argument('--visible-text-sha256')
    args = p.parse_args()
    if args.action == 'prepare': result = unit.prepare()
    elif args.action == 'admit': result = unit.admit()
    elif args.action == 'step-once': result = unit.step()
    elif args.action == 'inspect-update': result = unit.inspect_update(expected_text_sha256=args.visible_text_sha256)
    else: result = unit.report()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
