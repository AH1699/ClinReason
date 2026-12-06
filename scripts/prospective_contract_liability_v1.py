"""Read-only CLI: inspect offline proposed payloads or saved liabilities."""
import argparse
import json
from benchmark.partner_beta import finer_stage_contract_v3 as contract
from benchmark.partner_beta import partner_liability_binding_v1 as liability


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('contract', 'liabilities'))
    args = parser.parse_args()
    result = contract.build() if args.command == 'contract' else liability.collect()
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
