"""Read-only closed broader-comparison report; no provider calls or key reads."""
import argparse,json
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta.saved_extension_report_v1 import render


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args();value=live.replay()
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2) if args.language=='json'
        else render(value,args.language),end='\n' if args.language=='json' else '')


if __name__=='__main__':main()
