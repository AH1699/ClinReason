"""Explicit prepare/run/read-only report for the approved Gemini-primary version."""
import argparse
from benchmark.partner_beta import gemini_primary_v2 as u

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','report'));a=p.parse_args()
    r=getattr(u,a.command)()
    if a.command in ('run','report'):
        r={k:v for k,v in r.items() if k not in ('gemini_primary_scorecard','fixture_scorecard')}
        r['budget']=u.compact(r['budget'])
    print(u.encoded(r))

if __name__=='__main__':main()
