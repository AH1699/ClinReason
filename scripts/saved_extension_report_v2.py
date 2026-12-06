"""Read-only ordered comparison report; no keys, provider calls or enrollment."""
import argparse
from benchmark.partner_beta import saved_extension_report_v2 as report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--language',choices=('en','zh','json'),default='en')
    args=parser.parse_args();value=report.replay()
    print(report.dumps(value) if args.language=='json' else report.render(value,args.language),end='')


if __name__=='__main__':main()
