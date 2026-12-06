"""Print saved-data-only five-call recovery evidence. No paid mode."""
import argparse
import json
from benchmark.partner_beta.recovery_plan import inspect


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('verify',))
    p.parse_args()
    print(json.dumps(inspect(), indent=2, ensure_ascii=False))


if __name__ == '__main__': main()
