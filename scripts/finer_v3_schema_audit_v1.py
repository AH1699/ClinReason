"""Reproduce a saved-document schema audit; no network, model calls or run state."""
import argparse
from datetime import datetime, timezone
import json
import re

from benchmark.partner_beta import finer_v3_schema_audit_v1 as a
from scripts import archived_operator_report_v1 as prior

PRIOR_SHA = '49f0482da1a0883c9dc6b77ed36f7bdc8bb97f1219638dc1c164e9bf3fa2aac6'
READOUT = 'data/audit/finer_v3_schema_audit_v1_readout.json'
LOG = 'data/audit/finer_v3_schema_audit_v1_tests.txt'
RECEIPT = 'data/audit/finer_v3_schema_audit_v1_verified.json'
ARTIFACTS = ('benchmark/partner_beta/finer_v3_schema_audit_v1.py',
    'scripts/finer_v3_schema_audit_v1.py', 'tests/test_finer_v3_schema_audit_v1.py',
    'docs/FINER_V3_SCHEMA_AUDIT_V1_EN.md', 'docs/FINER_V3_SCHEMA_AUDIT_V1_ZH.md',
    a.OBSERVATIONS, READOUT, LOG)


def preserved():
    before = prior.preserved()
    receipt = a.checked(prior.RECEIPT, PRIOR_SHA)
    probes = a.checked(a.PROBES, a.PROBES_SHA)
    plan = a.checked(a.PLAN, a.PLAN_SHA)
    guards = {**before['artifact_sha256'], prior.RECEIPT: PRIOR_SHA, **receipt['artifact_sha256'],
        a.PLAN: a.PLAN_SHA, a.PROBES: a.PROBES_SHA, **probes['artifact_sha256'],
        **plan['source_sha256'], **plan['plan']['source_sha256']}
    # Preserve prior public observations; this audit is not their timestamp or
    # pricing renewal and does not make the conditional plan dispatch-ready.
    public = 'data/audit/finer_v3_public_evidence_v1.json'
    a.require(public in guards, 'Prior public evidence must already be bound')
    for path, expected in guards.items():
        a.require(a.digest(a.ROOT/path) == expected, 'Preserved evidence changed: '+path)
    return {**before, 'artifact_sha256': guards, 'prior_receipt_sha256': PRIOR_SHA}


def build():
    before = preserved();value = a.build();after = preserved()
    a.require(before == after, 'Historical evidence changed during audit')
    a.require(value['budget'] == after['budget'], 'Saved budget mismatch')
    return {**value, 'preservation_sha256': a.sha(after)}


def seal():
    before = preserved();value = build()
    a.require(a.read(a.ROOT/READOUT) == value, 'Readout differs from frozen schema inventory')
    log = (a.ROOT/LOG).read_text();counts = re.findall(r'Ran (\d+) tests', log)
    a.require(len(counts) == 1 and log.rstrip().endswith('OK') and 'FAILED' not in log, 'Passing new inventory test log required')
    after = preserved();a.require(before == after, 'Preservation drift')
    return {'version': a.VERSION+'-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {p: a.digest(a.ROOT/p) for p in ARTIFACTS}, 'preservation': after,
        'tests': {'new_inventory_methods_passed': int(counts[0]), 'full_repository_suite_run': False,
                  'old_1044_probes_rerun': False, 'log': LOG},
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'budget': after['budget'], 'schema_changed': False, 'price_refresh': False,
        'run_admission_created': False, 'production_enrollment': False, 'scoring_adopted': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('readout', 'summary', 'seal', 'verify'))
    args = parser.parse_args()
    if args.command == 'readout':
        value = build()
    elif args.command == 'summary':
        full = build();value = {k: v for k, v in full.items() if k != 'inventory'}
        value['inventory'] = {k: v for k, v in full['inventory'].items() if k != 'unique_schema_inventories'}
    elif args.command == 'seal':
        value = seal()
    else:
        saved = a.read(a.ROOT/RECEIPT);fresh = seal()
        a.require({k: v for k, v in saved.items() if k != 'verified_at_utc'} ==
                  {k: v for k, v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        value = {'verified': True, 'receipt_sha256': a.digest(a.ROOT/RECEIPT),
            'tests': fresh['tests'], 'budget': fresh['budget'], 'new_provider_calls': 0}
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
