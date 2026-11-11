"""One offline beta entry: saved scores, examples and local submission checks.

No provider, credential reader, runner or ledger writer is called here.
The submission preview lazily reuses frozen scoring code, never its API paths.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from scripts import beta_saved_scores_v1 as scores
from benchmark.partner_beta import item_diagnostics, criterion_trace, evidence_report

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE='reports/offline_component_contrasts_v1/report.json'
EXAMPLE_SHA='76f1159103df1ca2be9b0d43937e3d78138da21fd95be9c0ccb2d95051e26f8d'
CLOSEOUT='data/audit/accepted_review_v1_closeout.json'
CLOSEOUT_SHA='bfbe0187b99d3982fbfcccefb9fcd5594de5225b3975f053d6142e2aeee53321'
# Keep the original constants for historical runtime provenance. New native
# status evidence is optional in older portable packages, never a send permit.
CANONICAL_CLOSEOUT='data/audit/canonical_medsafe025_closeout.json'
CANONICAL_CLOSEOUT_SHA='1a82808093cf03f4286eb1b2c0b0dbf52894735ee86b835f44b7da481a89575c'


def checked(path,want):
    raw=(ROOT/path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=want:raise ValueError('Saved source hash mismatch: '+path)
    return json.loads(raw)


def status():
    saved=scores.build();closeout=checked(CLOSEOUT,CLOSEOUT_SHA);budget=closeout['allowance']
    latest=checked(CANONICAL_CLOSEOUT,CANONICAL_CLOSEOUT_SHA) if (ROOT/CANONICAL_CLOSEOUT).exists() else None
    financial=latest or closeout
    if latest:
        if not latest['closed_verified'] or latest['execution']['dispatches']!=4:
            raise ValueError('Canonical closeout is not the verified bounded run')
        budget=latest['allowance']
    ledger=ROOT/'work/partner-beta-project-ledger-v3/aggregate.sqlite'
    matches=ledger.is_file() and hashlib.sha256(ledger.read_bytes()).hexdigest()==financial['actual_ledger_sha256_before_and_after']
    value={'offline_beta':True,'partner_api_required':False,'partner_live_integration_performed':False,
        'historical_scores':saved['historical'],'missing_scores':saved['missing_scores'],
        'latest_bounded_review':{'planned':1,'dispatches':closeout['execution']['dispatches'],
            'states':closeout['execution']['request_states'],'determinate':closeout['execution']['review_coverage']['determinate'],
            'canonical_score':None,'old_unit_backfilled':False},
        'budget':{'recorded_at':financial['verified_at'],'estimated_reserved_usd':budget['new_estimated_reserved_usd'],
            'available_usd':budget['new_remaining_usd'],'additional_allowance_usd':budget['new_allowance_usd'],
            'local_ledger_matches_closed_snapshot':matches,'fresh_admission_check':False,'invoice_verified':False,
            'interpretation':'Latest verified closed snapshot; not spending authority. No live/account check.'},
        'links':{'scores':scores.SOURCE,'example':EXAMPLE,'criterion_trace':criterion_trace.SOURCE,
                 'review_closeout':CLOSEOUT,'workflow':'docs/BETA_WORKFLOW.md'},
        'ranking':None,'missing_is_zero':False,'provider_calls':0}
    if latest:
        value['latest_bounded_conversation']={
            'run_id':latest['run_id'],'task':latest['task'],'planned':latest['execution']['planned'],
            'dispatches':latest['execution']['dispatches'],'states':latest['execution']['request_states'],
            'missing':latest['execution']['missing'],'score':latest['score'],'cost':latest['cost'],
            'historical_scores_changed':False,'included_in_historical_category_means':False}
        value['links']['canonical_closeout']=CANONICAL_CLOSEOUT
    return value


def main(argv=None):
    if sys.version_info<(3,11):raise SystemExit('Use Python 3.11+; the maintained beta is tested with 3.11.13.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',nargs='?',default='status',choices=('status','scores','example','diagnostics','trace','report','comparisons','submission-template','submission','submission-packet','bundle'))
    parser.add_argument('--json',action='store_true');parser.add_argument('--language',choices=('en','zh-Hans'),default='en')
    parser.add_argument('--output-dir',help='report/bundle: create a new local output directory; never overwrite')
    parser.add_argument('--input',help='submission/packet only: read local JSON; never sends or imports into history')
    parser.add_argument('--family',help='submission-packet only: exact family ID')
    parser.add_argument('--stage',choices=('initial','update'),help='submission-packet only: visible answer stage')
    args=parser.parse_args(argv)
    if args.output_dir and args.command not in ('report','bundle'):parser.error('--output-dir is only supported by report or bundle')
    if args.command=='bundle' and not args.output_dir:parser.error('bundle requires --output-dir')
    if (args.command in ('submission','submission-packet')) != bool(args.input):parser.error('--input is required only for submission or submission-packet')
    if args.command=='submission-packet':
        if not args.family or not args.stage:parser.error('submission-packet requires --family and --stage')
    elif args.family or args.stage:parser.error('--family and --stage are only supported by submission-packet')
    if args.command=='scores':
        value=scores.build();text=scores.render(value,args.language)
    elif args.command=='example':
        value=checked(EXAMPLE,EXAMPLE_SHA)
        text='Offline authored examples only; no clinical validation, score adoption or provider calls. Use --json to inspect observable components.'
    elif args.command=='trace':
        value=criterion_trace.build();text=criterion_trace.render(value,args.language)
    elif args.command=='comparisons':
        from benchmark.partner_beta import category_comparisons
        value=category_comparisons.build();text=category_comparisons.render(value,args.language)
    elif args.command=='report':
        value=evidence_report.build();text=evidence_report.render(value,args.language)
        if args.output_dir:
            evidence_report.export(value,args.output_dir)
            text='Created offline report.json, REPORT_EN.md and REPORT_ZH.md in '+str(Path(args.output_dir).resolve())
    elif args.command=='diagnostics':
        value=item_diagnostics.build()
        text=(f'Saved first-score cells: {value["usable"]}/{value["planned"]}; missing {value["missing"]}. '
              f'{len(value["items"])} separate family/language/judge groups.\n'
              f'Stage judgments: {value["stage_coverage"]["status_counts"]["accepted"]}/{value["stage_coverage"]["planned"]} accepted; '
              f'{value["stage_coverage"]["accepted_without_full_score"]} accepted stages belong to incomplete conversations.\n'
              'Criterion counts use complete conversations only, not all accepted stages. '
              'Use trace for the TRIAGE-020 example; --json for details. No regrading or inferred anchor defects.')
    elif args.command in ('submission-template','submission','submission-packet'):
        from benchmark.partner_beta import submission_preview
        try:
            if args.command=='submission-template':
                value=submission_preview.template()
                text=json.dumps(value,ensure_ascii=False,indent=2)
            elif args.command=='submission':
                value=submission_preview.read_submission(args.input)
                text=submission_preview.render(value,args.language)
            else:
                with Path(args.input).open('rb') as stream:
                    raw=stream.read(submission_preview.MAX_BYTES+1)
                value=submission_preview.packet_for(submission_preview.decode(raw),args.family,args.language,args.stage)
                text=json.dumps(value,ensure_ascii=False,indent=2)
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
    elif args.command=='bundle':
        from benchmark.partner_beta import offline_bundle
        try:
            value=offline_bundle.build(args.output_dir)
        except (OSError,ValueError) as exc:
            parser.error(str(exc))
        text=(f'Created local-only offline bundle: {value["archive"]}\n'
              f'SHA256: {value["archive_sha256"]}\n'
              'No publication, provider calls or redistribution clearance. See the bundled bilingual README.')
    else:
        value=status();b=value['budget']
        bounded=value.get('latest_bounded_conversation')
        last=(f'Latest bounded conversation: {bounded["dispatches"]}/{bounded["planned"]} requests accepted; '
              f'provisional conversation score {bounded["score"]["conversation_score"]:g}/100. '
              'No overall/category score or ranking; historical scores and missingness are unchanged.' if bounded else
              'Single review: 1 dispatched, rejected; 0/1 usable. Historical scores and missingness are unchanged.')
        text=('Offline beta ready; partner API not required. Live partner integration not performed.\n'
              'Commands: scores | example | diagnostics | trace | report | comparisons | submission-template | submission | submission-packet | bundle (supports --json).\n'
              f'Latest closed additional-budget snapshot: ${b["estimated_reserved_usd"]} estimated/reserved; ${b["available_usd"]} available. '
              f'Local ledger matches: {b["local_ledger_matches_closed_snapshot"]}; this is not fresh admission.\n'
              +last)
    print(json.dumps(value,ensure_ascii=False,indent=2) if args.json else text)
    return value


if __name__=='__main__':main()
