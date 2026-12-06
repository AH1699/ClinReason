"""Offline reviewer templates and ordinal grading for five proposed criteria."""
import argparse
import json
from pathlib import Path

from benchmark.partner_beta import anchored_components_v2 as evaluator
from scripts.anchored_components_v1 import _unique


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prepare = sub.add_parser('template')
    prepare.add_argument('--criterion', choices=evaluator.CRITERIA, required=True)
    prepare.add_argument('--language', choices=evaluator.LANGUAGES, required=True)
    prepare.add_argument('--answer-file', type=Path, required=True)
    prepare.add_argument('--reviewer', required=True)
    prepare.add_argument('--reviewer-kind', choices=('human', 'model', 'author'), required=True)
    grade = sub.add_parser('grade')
    grade.add_argument('--input', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'template':
            value = evaluator.template(args.criterion, args.language, args.answer_file.read_text(encoding='utf-8'))
            value['review'] = evaluator.review_template(value, args.reviewer, args.reviewer_kind)
        else:
            def invalid_constant(value):
                raise ValueError('Non-JSON numeric constant: '+value)
            value = evaluator.evaluate(json.loads(args.input.read_text(encoding='utf-8'),
                object_pairs_hook=_unique, parse_constant=invalid_constant))
    except (ValueError, OSError, UnicodeError, TypeError) as exc:
        parser.exit(2, 'Offline review input rejected: '+str(exc)+'\n')
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__': main()
