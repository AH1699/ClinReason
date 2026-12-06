"""One explicitly admitted fresh corrected batch; no retry or resume command."""
import argparse
import json
from benchmark.partner_beta import finer_representation_live_v2 as p

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('command',choices=['prepare','check','run','status','replay']);v=a.parse_args()
    if v.command=='prepare':out=p.execution_manifest()
    elif v.command=='check':
        authority,m=p.verify_authority();out={'admitted':True,'manifest_sha256':authority['manifest_sha256'],'new_calls':0,'new_reservations':0}
    elif v.command=='run':out=p.run()
    elif v.command=='replay':out=p.replay()
    else:out=p.journal.compact(p.Unit(p.REGISTRY,p.p.read(p.ROOT/p.MANIFEST)).snapshot())
    print(json.dumps(out,ensure_ascii=False,sort_keys=True))

if __name__=='__main__':main()
