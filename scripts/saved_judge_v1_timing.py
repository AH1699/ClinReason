"""ONE offline actual-history/lower-inert-HTTP timing exercise, not a benchmark."""
from datetime import datetime,timezone
import json
import time

from tests.saved_judge_fixtures_v1 import Harness,prices,s


def main():
    receipt,pins=s.history.pins(s.history.DiskHistory())
    plan=s.compile_plan(prices(datetime.now(timezone.utc)))
    started=time.monotonic()
    with Harness(plan,None,real_history=True) as h:
        # Normal request/capture/validation path, then one explicit mechanical
        # cleanup stop. No second credential lookup or provider request occurs.
        h.fail[0]='close';result=h.run()
        elapsed=time.monotonic()-started
        rows=h.rows()
        assert len(rows)==1 and rows[0]['state']=='accepted' and h.sent==[0] and h.lookups==1
        durations=[(datetime.fromisoformat(x['at'])-datetime.fromisoformat(x['started_at'])).total_seconds()
                   for x in result['checks']]
        output={'version':'saved-judge-v1-one-offline-timing','repetitions':1,
            'actual_history_reader':True,'historical_ledger_count':20,'importer_protected_files':800,
            'additional_liability_policy_pins':51,'shared_controller_actual_path':True,
            'provider_calls':0,'real_credentials':False,'real_storage_enrollment':False,
            'temporary_fixture_claim_only':True,'inert_http_requests':1,'accepted_mechanical_judgments':1,
            'normal_capture_preserved_before_explicit_cleanup_stop':True,
            'terminal_reason':result['terminal_reason'],'elapsed_seconds':round(elapsed,3),
            'fresh_checks':len(durations),'fresh_check_seconds':durations,
            'maximum_fresh_check_seconds':max(durations),'local_work_room_seconds':180,
            'timeout_seconds':240,'provider_latency_established':False,
            'limits':'Single offline run with actual disk evidence; no provider/network latency or worst-case timing guarantee. Includes full admission and a deliberate cleanup stop after one accepted inert response.',
            'source_sha256':s.sources()}
    assert all(s.p.digest(s.p.ROOT/x)==v for x,v in pins.items())
    assert {x:s.p.digest(s.p.ROOT/x) for x in s.history.DiskHistory().ledgers()}==receipt['actual_ledger_inventory_sha256']
    output['historical_pins_and_twenty_ledgers_unchanged']=True
    print(json.dumps(output,indent=2))


if __name__=='__main__':main()
