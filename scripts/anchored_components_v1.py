"""Offline new-answer review templates and deterministic ordinal evaluation.

Prints JSON to stdout only. Does not open credentials, providers or run ledgers.
"""
import argparse
import json
from pathlib import Path

from benchmark.partner_beta import anchored_components_v1 as evaluator


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON field: '+key)
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    prepare = sub.add_parser('template', help='Create a blank review for a new answer')
    prepare.add_argument('--criterion', choices=evaluator.CRITERIA, required=True)
    prepare.add_argument('--language', choices=evaluator.LANGUAGES, required=True)
    prepare.add_argument('--answer-file', type=Path, required=True)
    prepare.add_argument('--reviewer', required=True)
    prepare.add_argument('--reviewer-kind', choices=('human', 'model', 'author'), required=True)
    grade = sub.add_parser('grade', help='Validate a reviewed input and apply existing ordinal anchors')
    grade.add_argument('--input', type=Path, required=True)
    demo = sub.add_parser('example', help='Print one editable, authored example input; not a model result')
    demo.add_argument('--language', choices=evaluator.LANGUAGES, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'example':
            value = evaluator.example(args.language)
        elif args.command == 'template':
            value = evaluator.template(args.criterion, args.language, args.answer_file.read_text(encoding='utf-8'))
            value['review'] = evaluator.review_template(value, args.reviewer, args.reviewer_kind)
        else:
            def bad_constant(value):
                raise ValueError('Non-JSON numeric constant: '+value)
            item = json.loads(args.input.read_text(encoding='utf-8'), object_pairs_hook=_unique,
                              parse_constant=bad_constant)
            value = evaluator.evaluate(item)
    except (ValueError, OSError, UnicodeError, TypeError) as exc:
        parser.exit(2, 'Offline review input rejected: '+str(exc)+'\n')
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    main()
