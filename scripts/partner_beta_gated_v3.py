"""Gated public partner runner. Real execution is not admitted in this version."""
import argparse
from pathlib import Path
from benchmark.partner_beta import gated_controller_v3 as u


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('init-mock','unit-mock','rehearse','report','run'))
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--candidate-config',type=Path)
    parser.add_argument('--unit',default='unit-001')
    parser.add_argument('--faults',type=Path)
    parser.add_argument('--intent-digest')
    args=parser.parse_args(argv)
    if args.command=='run':
        # Deliberately before reading config/project/credentials or touching DB.
        print(u.encoded(u.compact(u.run_authorized(args.directory,args.intent_digest,args.unit))));return
    if args.intent_digest:parser.error('Production intent cannot authorize mock execution')
    if args.command in ('init-mock','rehearse'):
        if not args.candidate_config:parser.error('Explicit non-secret config required')
        iid=u.initialize(args.directory,u.p.shared.runner.read(args.candidate_config))
        if args.command=='init-mock':print(u.encoded({'intent':iid,'calls':0,'fixture_only':True}));return
    elif args.candidate_config:parser.error('Cannot replace a frozen configuration')
    if args.command in ('unit-mock','rehearse'):
        r=u.unit(args.directory,args.unit,faults=u.p.shared.runner.read(args.faults) if args.faults else None)
    else:
        if args.faults:parser.error('Replay cannot inject faults')
        r=u.report(args.directory)
    print(u.encoded(u.compact(r)))


if __name__=='__main__':main()
