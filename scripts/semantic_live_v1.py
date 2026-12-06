"""Fixed existing-runner semantic unit. No caller-selected payload/model/route."""
import argparse
import json
from benchmark.partner_beta import semantic_live_v1 as live


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('run','replay','save-report'))
    args=parser.parse_args()
    if args.action=='run': value=live.run()
    elif args.action=='replay': value=live.replay()
    else:
        from benchmark.partner_beta import semantic_result_report_v1 as report
        value=report.save()
    if args.action=='save-report':
        value={'execution':value['execution'],'allowance':value['allowance'],
               'observation_available':value['experimental']['observation']['available']}
    elif args.action=='run':
        value={k:value[k] for k in ('run_id','closed_verified','dispatches','planned_requests','terminal_reason',
                                  'request_states','missing_slots','budget','review_coverage')}
    print(json.dumps(value,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
