"""Offline-only build/check for the proposed representation repair; no run command."""
import argparse
import json
from pathlib import Path
from benchmark.partner_beta import finer_representation_v2 as p

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--check',type=Path);a.add_argument('--summary',action='store_true');args=a.parse_args()
    value=p.build()
    if args.check:
        p.v1.require(value==p.v1.read(args.check),'Frozen proposal drift')
        value={'verified':True,'sha256':p.v1.digest(args.check),'calls_sent':0,'live_authorized':False}
    elif args.summary:value={k:value[k] for k in ('version','status','call_plan','budget','historical_regression')}
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2 if args.summary else None))

if __name__=='__main__':main()
