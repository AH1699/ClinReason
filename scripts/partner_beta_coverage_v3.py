"""One 48-call Gemini-priority coverage unit; no retries, resume or successor."""
import argparse
from benchmark.partner_beta import coverage_v3 as u

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','report'))
    a=p.parse_args();r=getattr(u,a.command)()
    if a.command=='run':
        u.runner.write(u.runner.ROOT/u.DIRECTORY/'report.json',r)
        r={k:v for k,v in r.items() if k not in ('measured_model_scores','fixture_arithmetic_only')}
    print(u.encoded(r))

if __name__=='__main__':main()
