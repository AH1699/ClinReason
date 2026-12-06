"""Read-only correction inspection; real execution stays disabled."""
import argparse
import json
from benchmark.partner_beta import saved_judge_v2 as v


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('inspect','run'))
    args=parser.parse_args()
    value=v.inspect() if args.command=='inspect' else v.run_authorized('disabled-production')
    print(json.dumps(value,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
