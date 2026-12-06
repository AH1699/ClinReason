"""Read sealed inert quote observations beside unchanged saved beta scores.

No partner API, runtime restoration, credential access, billing or sending.
"""
import argparse
import json
from benchmark.partner_beta import quote_saved_readout_v1 as reader


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario',choices=reader.SCENARIOS,default='unclear')
    parser.add_argument('--language',choices=('en','zh-Hans'),default='en')
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args();value=reader.build(args.scenario)
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2) if args.json else reader.render(value,args.language))


if __name__=='__main__':main()
