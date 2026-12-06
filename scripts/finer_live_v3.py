"""The sole fixed authorized live unit; no retry, resume or successor command."""
import argparse
from benchmark.partner_beta import finer_live_v3 as live


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('run',))
    parser.parse_args(argv)
    live.run()


if __name__=='__main__':main()
