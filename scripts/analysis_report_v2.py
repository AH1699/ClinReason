"""Current integrated beta report; fixed saved evidence only, stdout only."""
import argparse
import json
from benchmark.partner_beta import analysis_report_v2 as a


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args(argv)
    report=a.build()
    print(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2) if args.language=='json'
          else a.render(report,args.language),end='\n' if args.language=='json' else '')


if __name__=='__main__':main()
