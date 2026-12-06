"""Finite offline integration test and preservation receipt; no live entry."""
import io,json,sys,time,unittest
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_saved_answer_timing_v1 as tests
from tests import saved_answer_timing_fixtures_v1 as fixture

n=tests.n;p=n.p
LOG='data/audit/saved_answer_timing_v1_retest1.txt'
FAILED='data/audit/saved_answer_timing_v1_tests.txt'
FIRST='data/audit/saved_answer_timing_v1_first_attempt.json'
OBSERVED='data/audit/saved_answer_timing_v1_fixture.json'
RECEIPT='data/audit/saved_answer_timing_v1_verified.json'
FILES=('benchmark/partner_beta/saved_answer_timing_v1.py','tests/saved_answer_timing_fixtures_v1.py',
    'tests/test_saved_answer_timing_v1.py','scripts/verify_saved_answer_timing_v1.py')


class Tee:
    def __init__(self):self.saved=io.StringIO()
    def write(self,value):self.saved.write(value);sys.stdout.write(value);sys.stdout.flush()
    def flush(self):sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/f).exists() for f in (LOG,OBSERVED,RECEIPT)),
        'Existing or partial verification; preserve it, do not overwrite')
    first=p.read(p.ROOT/FIRST)
    p.require(first['verified'] is False and first['tests_run']==14 and first['failures']==1 and
        first['log']==FAILED and p.digest(p.ROOT/FAILED)==first['log_sha256'],
        'Preserve original failed attempt; one bounded corrected suite only')
    before=fixture.preservation();sources={f:p.digest(p.ROOT/f) for f in FILES}
    stream=Tee();suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.SavedTimingTests)
    start=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    seconds=time.monotonic()-start;new_text(p.ROOT/LOG,stream.saved.getvalue())
    if not result.wasSuccessful():raise SystemExit('Focused integration checks failed; log preserved, no verified receipt')
    p.require(result.testsRun==14 and not result.skipped,'Exact finite method inventory')
    observed=tests.RESULTS['persisted_two_stages']
    p.require(observed['selected_wire_count']==24 and observed['inert_http_calls']==2 and
        observed['states']==['accepted','accepted','not_sent'] and observed['real_calls']==0,
        'Actual persisted two-stage evidence required')
    p.require(fixture.OBSERVATIONS and all(not any(x['real_boundary_counts'].values()) for x in fixture.OBSERVATIONS),
        'Real network/credential callback encountered')
    p.require(n.TRUSTED_BINDING is None and n.PRODUCTION_ENABLED is False and n.e.TRUSTED_BINDING is None,
        'No live enrollment or leaked fixture binding')
    p.require(fixture.preservation()==before and sources=={f:p.digest(p.ROOT/f) for f in FILES},
        'Protected or implementation bytes changed')
    observation={'fixture_only':True,'historical_fixture_ledgers':22,'not_current_actual_liability_view':True,
        'persisted_path':observed,'all_private_fixture_boundaries':fixture.OBSERVATIONS,
        'real_calls':0,'new_real_cost_usd':'0.000000','new_real_reservations_usd':'0.000000'}
    write_new(p.ROOT/OBSERVED,observation)
    receipt={'version':'saved-answer-timing-v1-offline-verified',
        'native_turn':'01a1b935-3728-7613-a236-6be37c8dace5','offline_only':True,
        'protocol':n.protocol(),'artifact_sha256':{**sources,LOG:p.digest(p.ROOT/LOG),OBSERVED:p.digest(p.ROOT/OBSERVED),
            FAILED:p.digest(p.ROOT/FAILED),FIRST:p.digest(p.ROOT/FIRST)},
        'original_failed_attempt_preserved':True,'corrected_full_suite_attempt':2,
        'parent_receipt':{'path':fixture.PARENT,'sha256':fixture.PARENT_SHA},
        'inherited_protected_sha256':before['files'],'actual_ledger_inventory_sha256':before['ledgers'],
        'tests':{'distinct_methods':14,'seconds':round(seconds,3),'passed':True,
            'pre_suite_persisted_two_stage_smoke_methods':1,'all_selected_wire_equalities':24,
            'inert_http_stages_in_representative_path':2,'all_24_http_dispatches_claimed':False},
        'actual_persisted_registration_loader':True,'exact_metadata_roundtrip':True,
        'saved_answer_v2_decoder_and_journal':True,'all_test_context_real_callback_counts_zero':True,
        'historical_fixture_not_current_liability_view':True,'historical_exclusion_preserved':True,
        'scoring_or_coverage_policy_changed':False,'production_enabled':False,'future_explicit_live_binding_required':True,
        'cost':before['cost'],'real_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
        'holds_released':False,'no_successor':True}
    write_new(p.ROOT/RECEIPT,receipt);p.require(p.read(p.ROOT/RECEIPT)==receipt,'Receipt readback differs')
    print(json.dumps({'receipt':RECEIPT,'sha256':p.digest(p.ROOT/RECEIPT),'tests':14,
        'seconds':round(seconds,3),'artifacts':len(receipt['artifact_sha256']),
        'protected_files':len(before['files']),'actual_ledgers':len(before['ledgers']),
        'private_fixture_contexts':len(fixture.OBSERVATIONS),'real_calls':0,
        'exposure_usd':before['cost']['estimated_reserved_total_usd'],'remaining_usd':before['cost']['remaining_usd']}))


if __name__=='__main__':main()
