"""Finite five-job production recovery; never reopens the original writer."""
import argparse
import json
from benchmark.partner_beta import recovery_live as unit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','admit','step-once','inspect-update','report','close-unsent'))
    parser.add_argument('--visible-text-sha256')
    args=parser.parse_args()
    if args.action=='prepare':result=unit.prepare()
    elif args.action=='admit':result=unit.admit()
    elif args.action=='step-once':result=unit.step()
    elif args.action=='inspect-update':result=unit.inspect_update(expected_text_sha256=args.visible_text_sha256)
    elif args.action=='close-unsent':result=unit.close(reason='execution_review_denied_before_process_start')
    else:result=unit.report()
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
