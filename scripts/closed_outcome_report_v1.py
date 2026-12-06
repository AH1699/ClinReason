"""Read-only synthetic report entry; no live dispatch or admission command."""
import argparse
import json
from pathlib import Path
from benchmark.partner_beta import closed_outcome_report_v1 as adapter


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    synthetic = sub.add_parser('synthetic')
    for field in ('binding', 'outcomes', 'stored-scores'):
        synthetic.add_argument('--' + field, required=True)
    synthetic.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    real = sub.add_parser('report')
    real.add_argument('--run-id', required=True)
    args = parser.parse_args(argv)
    if args.command == 'report':
        return adapter.report(args.run_id)
    material = adapter.ClosedMaterial(*(Path(path).read_bytes() for path in
                                      (args.binding, args.outcomes, args.stored_scores)))
    value = adapter.synthetic_report(material)
    print(json.dumps(value, ensure_ascii=False) if args.language == 'json' else adapter.render(value, args.language))
    return value


if __name__ == '__main__':
    main()
