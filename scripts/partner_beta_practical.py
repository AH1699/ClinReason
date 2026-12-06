"""One finite estimate-budgeted unit. No automatic retry, resume or successor."""
import argparse
from benchmark.partner_beta import practical_v2 as u

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run','report'))
    a=p.parse_args();result=getattr(u,a.command)()
    if a.command=='run':
        u.runner.write(u.runner.ROOT/u.DIRECTORY/'report.json',result)
        result={k:v for k,v in result.items() if k not in ('measured_model_scores','fixture_arithmetic_only')}
    print(u.encoded(result))

if __name__=='__main__':main()
