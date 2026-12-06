"""Offline acceptance: focused tests, current bindings, unchanged real ledger."""
import json
import time
import unittest
from benchmark.partner_beta import semantic_live_v1 as live


def main():
    p,op,c=live.p,live.op,live.c
    p.require(not (p.ROOT/live.OFFLINE).exists(),'Do not overwrite acceptance')
    before=p.digest(p.ROOT/c.OWNED); start=time.monotonic()
    names=('tests.test_semantic_scope_closure_v1','tests.test_semantic_live_v1','tests.test_semantic_result_report_v1')
    suite=unittest.TestLoader().loadTestsFromNames(names)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    p.require(result.wasSuccessful() and result.testsRun==14,'Focused offline verification failed')
    p.require(p.digest(p.ROOT/c.OWNED)==before==live.OLD_LEDGER_SHA and not c._APPLICATION_INSTALLATIONS and
              not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS,'Real installation/ledger changed')
    ready=p.read(p.ROOT/live.READY);live.validate(ready)
    artifacts=[live.SELF,live.scope.SELF,'benchmark/partner_beta/semantic_result_report_v1.py',
               'scripts/semantic_live_v1.py','scripts/verify_semantic_native_v1.py',
               'tests/test_semantic_scope_closure_v1.py','tests/test_semantic_live_v1.py','tests/test_semantic_result_report_v1.py',
               'docs/SEMANTIC_NATIVE_V1_EN.md','docs/SEMANTIC_NATIVE_V1_ZH.md',live.PUBLIC_PRICES,live.READY]
    artifacts += [live.PREFIX+n+'.json' for n in ready['files']]
    previous='data/audit/allowance_enforcement_v1_verified.json'
    seal=live.h.read(p.ROOT,previous,'240d958d14aaf96fdd3c1096a99d13b56d4b66df6b4698361be7bdf378f0f786')
    for name,digest in seal['artifact_sha256'].items():p.require(p.digest(p.ROOT/name)==digest,'Prior artifact changed: '+name)
    for row in seal['preserved_prior_bindings']:
        p.require(p.digest(p.ROOT/row['preserved_at'])==row['sha256'],'Prior generation changed: '+row['path'])
    value={'version':live.VERSION,'status':'offline_verified','ready_sha256':p.digest(p.ROOT/live.READY),
        'installation_sources':live.pins(),'artifact_sha256':{n:p.digest(p.ROOT/n) for n in artifacts},
        'previous_receipt':{'path':previous,'sha256':p.digest(p.ROOT/previous)},
        'prior_artifacts_checked':len(seal['artifact_sha256']),'prior_bindings_checked':len(seal['preserved_prior_bindings']),
        'tests':{'passed':result.testsRun,'failures':0,'errors':0,'seconds':round(time.monotonic()-start,3)},
        'actual_ledger_sha256':before,'paid_calls':0,'secret_reads':0,'new_reservations_usd':'0.000000',
        'actual_admission':False,'prior_estimated_reserved_usd':'41.923258',
        'new_epoch_estimated_reserved_usd':'0.000000','new_epoch_remaining_usd':'50.000000',
        'historical_scores_changed':False,'old_unknown_or_holds_released':False}
    op._new(p.ROOT/live.OFFLINE,value)
    print(json.dumps({'receipt':live.OFFLINE,'sha256':p.digest(p.ROOT/live.OFFLINE),'tests':value['tests']},indent=2))


if __name__=='__main__':main()
