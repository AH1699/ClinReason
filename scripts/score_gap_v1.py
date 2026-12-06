"""Read-only accepted criterion score-gap appendix; fixed saved evidence."""
import argparse,json
from benchmark.partner_beta import score_gap_v1 as gap


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args(argv);value=gap.build()
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2) if args.language=='json'
        else gap.render(value,args.language),end='\n' if args.language=='json' else '')


if __name__=='__main__':main()
