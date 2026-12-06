"""Read-only appendix for all nonperfect cases in the sealed measured reference."""
import argparse
import json
from benchmark.partner_beta import case_attention_v1 as a


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args(argv); value=a.build_saved()
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')) if args.language=='json' else a.render(value,args.language),end='\n' if args.language=='json' else '')


if __name__=='__main__': main()
