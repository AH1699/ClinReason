"""Read-only closed-call accounting. No settlement, release or dispatch command."""
import argparse
import json
from benchmark.partner_beta.settlement_readout_v1 import report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', help='Optional local additive journal; never grants trust or writes accounting')
    args=parser.parse_args()
    print(json.dumps(report(evidence=args.evidence),indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
