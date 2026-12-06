"""Prepare or verify the offline fixed pilot. No run command exists."""
import argparse
import json
from pathlib import Path
from benchmark.partner_beta import finer_pilot_v1 as p


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',type=Path)
    parser.add_argument('--summary',action='store_true')
    args=parser.parse_args();value=p.build()
    if args.check:
        p.require(value==p.read(args.check),'Frozen proposal changed')
        print(json.dumps({'verified':True,'manifest_sha256':p.digest(args.check),'paid_calls':0}))
    elif args.summary:
        print(json.dumps({k:value[k] for k in ('status','selection_inventory','call_counts','cost_plan')},indent=2))
    else:print(json.dumps(value,ensure_ascii=False,sort_keys=True))


if __name__=='__main__':main()
