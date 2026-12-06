"""Run the single admitted diagnostic or replay its closed saved records."""
import argparse
import json
from benchmark.partner_beta import finer_pilot_live_v1 as p

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['run','replay','status']);v=a.parse_args()
    if v.command=='run':out=p.run()
    elif v.command=='replay':out=p.replay()
    else:out=p.compact(p.Unit(p.REGISTRY,p.p.read(p.ROOT/p.MANIFEST)).snapshot())
    print(json.dumps(out,ensure_ascii=False,sort_keys=True))

if __name__=='__main__':main()
