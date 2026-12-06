"""Bounded, mock-only forward rehearsal; no paid/credential/send mode exists."""
import argparse
import json
from pathlib import Path
from benchmark.partner_beta import forward_mock as forward, runner


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('rehearse', 'continue-offline', 'status', 'report', 'plan'))
    parser.add_argument('--directory', type=Path, default=runner.ROOT / forward.DIRECTORY)
    parser.add_argument('--max-jobs', type=int, default=5)
    args = parser.parse_args()
    if args.action == 'plan': result = forward.plan()
    else:
        if args.action == 'rehearse': forward.initialize(args.directory)
        if args.action in ('rehearse', 'continue-offline'):
            result = forward.run(args.directory, max_jobs=args.max_jobs)
        else: result = forward.report(args.directory)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
