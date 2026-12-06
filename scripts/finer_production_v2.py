"""Offline verification of two bounded admission corrections. No live CLI."""
import argparse
from datetime import datetime,timezone
import json
import re
from benchmark.partner_beta import finer_production_v2 as n

PRIOR='data/audit/analysis_report_v1_verified.json'
PRIOR_SHA='5cfd7df3132f584fccba80cef3a5a182473960917a45677ae2597ff0b11b317b'
READOUT='data/audit/finer_production_v2_readout.json'
LOG='data/audit/finer_production_v2_tests.txt'
RECEIPT='data/audit/finer_production_v2_verified.json'
ARTIFACTS=('benchmark/partner_beta/finer_production_v2.py','scripts/finer_production_v2.py',
    'tests/finer_production_fixtures_v2.py','tests/test_finer_production_v2.py',
    'docs/FINER_PRODUCTION_V2_EN.md','docs/FINER_PRODUCTION_V2_ZH.md',READOUT,LOG)


def preserved():
    n.p.require(n.p.digest(n.p.ROOT/PRIOR)==PRIOR_SHA,'Renderer receipt changed')
    seal=n.p.read(n.p.ROOT/PRIOR)
    guards={PRIOR:PRIOR_SHA,**seal['protected_sha256'],**seal['artifact_sha256']}
    for path,sha in guards.items():n.p.require(n.p.digest(n.p.ROOT/path)==sha,'Preserved source changed: '+path)
    actual=n.atomic.liability.collect()['liabilities']
    n.p.require(actual==seal['budget'],'Historical liabilities changed')
    n.p.require(not n.PRODUCTION_ENABLED and not n.PRODUCTION_INTENTS and not n.STORAGE_BINDINGS
        and not n.SECURE_CREDENTIAL_PROVIDERS,'No real enrollment allowed in this increment')
    try:n.trusted_registration('default-disabled-check')
    except PermissionError:pass
    else:raise ValueError('Real resolver must deny unconditionally')
    return {'protected_sha256':guards,'budget':actual,'ledger_count':seal['ledger_count']}


def build():
    before=preserved();plan,evidence=n.prior.read_inputs()
    value={'version':n.VERSION,'implementation_sha256':n.sources(),'acceptance_contract':n.acceptance_contract(plan),
        'fixed_request_count':len(plan['requests']),'primary_count':12,'preplanned_repeats':4,'extra_preflight_calls':0,
        'real_schema_acceptance_verified':False,'provider_enforcement_verified':False,'clinical_adequacy_verified':False,
        'schema_unchanged':True,'scorer_unchanged':True,'new_real_calls':0,'new_real_reservation_usd':'0.000000',
        'new_real_cost_usd':'0.000000','production_enabled':False,'real_registrations':0,
        'own_ledger_contract':'One immutable trusted coordinator enrollment; historical liabilities plus all retained claims once, with child allocations inside the current envelope and excess visible. Unknown inventory/claims stop. No arbitrary external writer control.',
        'schema_acceptance_contract':'A separately authorized finite unit can use only its first already-planned request. Exact first accepted local outcome gates later fixed positions; per-payload observed request acceptance never proves enforcement, semantic adequacy or repeat consistency.',
        'preservation_sha256':n.p.sha(before),'budget':before['budget'],
        'remaining_real_requirements':['separate action-time authorized activation binding','fresh official provider/price evidence',
            'exact existing secure account integration','immutable stable coordinator enrollment and fresh inventory reconciliation',
            'finite consent/source/payload/time bindings and duplicate-state inspection'],
        'billing_export_required':False,'automatic_successor':False}
    n.p.require(before==preserved(),'History changed during verification')
    return value


def seal():
    before=preserved();value=build();n.p.require(n.p.read(n.p.ROOT/READOUT)==value,'Saved v2 readout differs')
    log=(n.p.ROOT/LOG).read_text();counts=re.findall(r'Ran (\d+) tests',log)
    n.p.require(len(counts)==1 and log.rstrip().endswith('OK') and 'FAILED' not in log,'Passing new focused tests required')
    n.p.require(before==preserved(),'Preservation changed')
    return {'version':n.VERSION+'-verified','verified_at_utc':datetime.now(timezone.utc).isoformat(),
        'artifact_sha256':{path:n.p.digest(n.p.ROOT/path) for path in ARTIFACTS},**before,
        'tests':{'new_focused_methods_passed':int(counts[0]),'old_suites_rerun':False,'log':LOG},
        'new_real_calls':0,'new_real_cost_usd':'0.000000','new_real_reservation_usd':'0.000000',
        'default_resolver_unconditionally_disabled':True,'real_registrations_empty':True,
        'frozen_payload_schema_validator_unchanged':True,'no_paid_admission':True}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('readout','seal','verify'),nargs='?',default='readout')
    args=parser.parse_args(argv)
    if args.command=='readout':value=build()
    elif args.command=='seal':value=seal()
    else:
        saved=n.p.read(n.p.ROOT/RECEIPT);fresh=seal()
        n.p.require({k:v for k,v in saved.items() if k!='verified_at_utc'}==
            {k:v for k,v in fresh.items() if k!='verified_at_utc'},'Receipt differs')
        value={'verified':True,'receipt_sha256':n.p.digest(n.p.ROOT/RECEIPT),'tests':fresh['tests'],
            'budget':fresh['budget'],'new_real_calls':0}
    print(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2))


if __name__=='__main__':main()
