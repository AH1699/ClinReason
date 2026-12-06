"""Read-only annotation comparison. Default: one explicitly synthetic example."""
import argparse
import json
from pathlib import Path

from benchmark.partner_beta import annotation_disagreement_v1 as a


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--example', default=None, help='Existing paired fixture ID, e.g. en/partial_unclear')
    choice.add_argument('--input', help='Local project JSON containing exactly left and right supplied-set envelopes')
    parser.add_argument('--language', choices=('en', 'zh', 'json'), default='en')
    args = parser.parse_args(argv)
    if args.input:
        path = Path(args.input).resolve()
        a.p.require(path.is_relative_to(a.p.ROOT) and path.suffix == '.json' and path.is_file()
                    and path.stat().st_size <= 4*1024*1024, 'Small local project JSON required')
        pair = json.loads(path.read_text())
        a.p.require(set(pair) == {'left', 'right'}, 'Input must contain exactly left and right')
        origin = 'supplied_annotations_independence_not_verified'
    else:
        name = args.example or ('zh-Hans/opposite_annotations' if args.language == 'zh' else 'en/opposite_annotations')
        pair = next((x for x in a.paired_examples() if x['id'] == name), None)
        a.p.require(pair is not None, 'Unknown synthetic fixture')
        origin = 'synthetic_self_authored_paired_fixture_not_independent_review'
    value = a.compare(pair['left'], pair['right'])
    if args.language == 'json':
        print(json.dumps({'origin': origin, 'comparison': value}, ensure_ascii=False, indent=2))
    else:
        print(('合成自编配对样例，不是独立评审。' if args.language == 'zh' else
               'Synthetic self-authored pair; not independent review.') if not args.input else
              ('传入标注，未核实评审独立性。' if args.language == 'zh' else 'Supplied annotations; reviewer independence unverified.'))
        print(a.render(value, args.language), end='')


if __name__ == '__main__': main()
