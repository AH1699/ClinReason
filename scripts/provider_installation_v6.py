"""Non-activated plan/preflight and saved account-wire inspection. No run command."""
import argparse
import json
from datetime import datetime, timezone
from benchmark.partner_beta import provider_installation_v6 as p


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    draft = commands.add_parser('plan'); draft.add_argument('--provider', choices=tuple(p.PLAN_IDS), required=True)
    saved = commands.add_parser('inspect-saved'); saved.add_argument('--run', required=True); saved.add_argument('--request-id', required=True)
    args = parser.parse_args(argv)
    if args.command == 'plan':
        snapshot = p.canonical.audit.current_snapshot()
        plan = p.prepare_plan(args.provider, snapshot)
        value = {'plan': plan, 'preflight': p.plan_blockers(plan, at=datetime.now(timezone.utc))}
    else: value = p.inspect_saved(args.run, args.request_id)
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
