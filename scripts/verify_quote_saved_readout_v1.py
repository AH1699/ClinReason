"""Offline readout/regression verification. Default mode writes no reports.

--seal creates a first verification receipt and example reports exclusively.
It never activates a runner or modifies a ledger/archived execution record.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from benchmark.partner_beta import quote_saved_readout_v1 as r

OUTPUT=r.ROOT/'data/audit/quote_saved_readout_v1_verified.json'
REPORTS=r.ROOT/'reports/beta_quote_saved_v1'
ARTIFACTS=('benchmark/partner_beta/quote_saved_readout_v1.py','scripts/preserve_quote_archives_v1.py',
           'scripts/beta_quote_saved_v1.py','scripts/verify_quote_saved_readout_v1.py',
           'tests/test_quote_saved_readout_v1.py','docs/QUOTE_SAVED_READOUT_V1_EN.md',
           'docs/QUOTE_SAVED_READOUT_V1_ZH.md','CURRENT_STATUS_QUOTE_SAVED_READOUT_V1.md',
           'data/audit/quote_saved_readout_v1_copy.json')


def check(pins):
    for name,digest in pins.items():r.checked(r.ROOT/name,digest)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--seal',action='store_true')
    args=parser.parse_args()
    if args.seal and (OUTPUT.exists() or REPORTS.exists()):raise ValueError('Preserve existing verification/report artifacts')
    prior=r.receipt()
    pins={r.RECEIPT:r.RECEIPT_SHA,r.PAIR_SOURCE:r.PAIR_SHA,**prior['preserved_sha256'],**prior['artifact_sha256']}
    check(pins)
    if OUTPUT.exists():
        sealed=json.loads(OUTPUT.read_text())
        check(sealed['artifact_sha256']);check(sealed['copy_sha256'])
    copy_pins={}
    for scenario in r.SCENARIOS:
        for name,(_,digest) in r.expected_files(scenario,prior).items():
            copy_pins[str((r.COPY_ROOT/scenario/name).relative_to(r.ROOT))]=digest
        copy_pins[str((r.COPY_ROOT/scenario/'origin-registration.json').relative_to(r.ROOT))]=r.expected_files(scenario,prior)['registration.json'][1]
    check(copy_pins)
    connect=sqlite3.connect;sql_reads=[0];network_attempts=[0];path_open=Path.open
    def readonly_sql(database,*a,**kw):
        name=str(database)
        if not (kw.get('uri') and name.startswith(r.COPY_ROOT.as_uri()+'/') and name.endswith('?mode=ro&immutable=1')):
            raise AssertionError('Only immutable read-only durable fixture SQLite')
        path=Path(unquote(name[5:].split('?',1)[0]))
        if path.resolve()!=path or path.name!='execution.sqlite':raise AssertionError('Unexpected SQLite path')
        sql_reads[0]+=1;return connect(database,*a,**kw)
    def no_network(*a,**kw):
        network_attempts[0]+=1;raise AssertionError('No network in offline saved readout')
    def safe_open(path,*a,**kw):
        if any(p.startswith('.env') or p in ('.aws','.ssh') for p in Path(path).parts):
            raise AssertionError('Credential files are out of scope')
        return path_open(path,*a,**kw)
    with patch('sqlite3.connect',side_effect=readonly_sql),patch('socket.socket',side_effect=no_network), \
         patch('socket.getaddrinfo',side_effect=no_network),patch.object(Path,'open',safe_open):
        suite=unittest.TestLoader().loadTestsFromNames([
            'tests.test_quote_saved_readout_v1','tests.test_beta_saved_scores_v1','tests.test_semantic_terminal_readout_v1'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun!=18:raise ValueError('Saved readout checks failed; do not seal')
        values={s:r.build(s) for s in r.SCENARIOS}
    check(pins);check(copy_pins)
    if network_attempts[0]:raise AssertionError('Unexpected network attempt')
    if args.seal:
        REPORTS.mkdir()
        for name,content in (('unclear.json',json.dumps(values['unclear'],ensure_ascii=False,sort_keys=True,indent=2)+'\n'),
                             ('REPORT_EN.md',r.render(values['unclear'])),('REPORT_ZH.md',r.render(values['unclear'],'zh-Hans'))):
            with (REPORTS/name).open('x',encoding='utf-8') as stream:stream.write(content)
        artifacts=list(ARTIFACTS)+[str(p.relative_to(r.ROOT)) for p in sorted(REPORTS.iterdir())]
        value={'version':'quote-saved-readout-v1-verified','verified_at':datetime.now(timezone.utc).isoformat(),
               'tests_passed':result.testsRun,'new_saved_readout_tests':10,'old_readout_regressions':8,
               'six_existing_archives_read_without_runtime':True,'old_temporary_roots_required':False,
               'source_authentication':'Independent pinned integration receipt plus origin/source/archive bindings before interpretation',
               'archived_code_executed':False,'new_fixture_execution':False,'actual_runtime_registered':False,
               'readonly_copied_sql_connections':sql_reads[0],'network_attempts':network_attempts[0],
               'real_provider_calls':0,'actual_ledger_mutations':0,'new_spending_usd':'0.000000','new_reservations_usd':'0.000000',
               'budget_unchanged':{'new_epoch_held_usd':'2.000000','new_epoch_available_usd':'48.000000',
                                   'old_liabilities_and_original_five_dollar_hold_retained':True},
               'results':{s:{'coverage':v['coverage'],'review_coverage':v['observation']['comparison']['review_coverage'],
                            'records':{role:{k:row[k] for k in ('record_state','usage_state','wire_entered','decoded_state')}
                                       for role,row in v['observation']['records'].items()},
                            'fixture_only':v['fixture_only'],'provider_execution_established':False,
                            'overall_score':None,'category_scores':None,'ranking':None} for s,v in values.items()},
               'historical_score_changes':0,'old_google_repaired':False,'settlement_or_sending_authority_created':False,
               'preserved_sha256':pins,'copy_sha256':copy_pins,
               'artifact_sha256':{n:r.sha((r.ROOT/n).read_bytes()) for n in artifacts},
               'limitations':['Only six independently pinned inert archives, not arbitrary or live run migration.',
                   'Maintained pinned local codec/view sources remain required; no archived-code execution.',
                   'No live provider/schema/clinical/semantic validation or new grades.',
                   'Saved usage/exposure is software evidence, not actual billing or an invoice.',
                   'Readout is not adjudication, adoption, settlement or permission to send.']}
        with OUTPUT.open('x',encoding='utf-8') as stream:
            json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.write('\n')
    print(json.dumps({'tests_passed':result.testsRun,'preserved_files':len(pins),'durable_copies':len(copy_pins),
                      'provider_calls':0,'wrote_receipt':args.seal,
                      'receipt_sha256':r.sha(OUTPUT.read_bytes()) if OUTPUT.exists() else None},indent=2))


if __name__=='__main__':main()
