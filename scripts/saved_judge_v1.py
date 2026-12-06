"""Single sealed unit or read-only replay; no retry/resume CLI surface."""
import argparse
import json
from benchmark.partner_beta import saved_judge_live_v1 as live
from benchmark.partner_beta.saved_judge_report_v1 import render


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('run','replay'))
    parser.add_argument('--language',choices=('en','zh','json'),default='json')
    args=parser.parse_args()
    value=live.run() if args.command=='run' else live.replay()
    print(json.dumps(value,ensure_ascii=False,indent=2) if args.language=='json' or args.command=='run' else render(value,args.language))


if __name__=='__main__':main()
