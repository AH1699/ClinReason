"""Seal the already-completed finite offline tests; no credentials or calls."""
from benchmark.partner_beta import saved_extension_v1 as e
from benchmark.partner_beta.finer_pilot_live_v1 import write_new


def main():
    guard=e.source.protected();plan=e.p.read(e.p.ROOT/e.PLAN)
    logs=('data/audit/saved_extension_v1_runtime_tests.txt','data/audit/saved_extension_v1_report_tests.txt')
    for path,count in zip(logs,(14,4)):
        text=(e.p.ROOT/path).read_text()
        e.p.require(f'Ran {count} tests in ' in text and text.endswith('OK\n'),'Original complete test output required')
    artifacts={*e.FILES,*logs,'benchmark/partner_beta/saved_extension_report_v1.py',
        'tests/test_saved_extension_v1.py','tests/saved_extension_v1_fixtures.py',
        'tests/test_saved_extension_report_v1.py','scripts/verify_saved_extension_offline_v1.py'}
    receipt={'version':'saved-extension-v1-offline-verified','offline_only':True,'provider_calls':0,
        'tests_passed':True,'runtime_tests':14,'report_tests':4,'runtime_test_seconds':'480.817',
        'report_test_seconds':'4.457','current_native_turn':'01a1b887-69ba-7122-a3ac-b6b87194ef72',
        'mechanical_fixtures_are_not_measurements':True,'scope':plan['import_snapshot']['selected'],
        'criterion_language_units':plan['import_snapshot']['criterion_language_units'],
        'artifact_sha256':{x:e.p.digest(e.p.ROOT/x) for x in sorted(artifacts)},
        'protected_sha256':guard['files'],'historical_ledger_sha256':guard['ledgers'],
        'budget':guard['budget'],'real_paid_claims':0,'historical_holds_released':False}
    path=e.p.ROOT/'data/audit/saved_extension_v1_offline_verified.json';write_new(path,receipt)
    print(e.p.encoded({'receipt':str(path.relative_to(e.p.ROOT)),'sha256':e.p.digest(path),
        'tests':18,'artifacts':len(receipt['artifact_sha256']),'protected_files':len(guard['files']),
        'historical_ledgers':len(guard['ledgers']),'budget':guard['budget']}))


if __name__=='__main__':main()
