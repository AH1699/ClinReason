"""Offline one-time import/status/report of the exact captured reference answer."""
import argparse
import json
from benchmark.partner_beta import capture_import as importer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('import-once', 'status', 'report', 'next-request'))
    args = parser.parse_args()
    if args.action == 'import-once':
        result = importer.import_once()
    elif args.action == 'next-request':
        result = importer.context_for(1)
    elif args.action == 'status':
        result = importer.verify_import()[2]
    else:
        result = importer.report()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
