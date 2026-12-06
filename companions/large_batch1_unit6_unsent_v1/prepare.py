"""One-use readiness for the exact saved unsent scope; no installation."""
import time
from . import native as n
from .authority import Bootstrap

def tested():
    proof=n.read(n.WORK/'TESTED_SOURCE.json')
    n.require(proof['tests_passed'] and proof['http_rehearsal_passed'],'Tests and exact HTTP rehearsal')
    n.old.binding.verify_files(n.ROOT,proof['files'])
    n.require(proof['test_log_sha256']==n.old.binding.digest(n.WORK/'TESTS.log'),'Bound test log')
    n.design.verify_profiles()
    return proof

def main():
    n.design.require_google_release()
    proof=tested(); w=n.WORK
    n.require(not any((w/x).exists() for x in ('BEFORE.json','READY.json','run','LAUNCH_CLAIM.json','RUN_OWNER.json')),'First readiness only')
    a=n.read(n.design.BASE/'FRESH_AUTHORITY.json')
    with Bootstrap(n.BOOK,a).lease():
        previous=n.predecessor();v=n.read(previous/'VERIFICATION.json');i=n.read(previous/'INSPECTION.json')
        n.require(v['closed_replay_equal'] and v['report_equal'],'Verified predecessor')
        n.require(i['continuation_permitted'] and i['all_actual_answers_reviews_rationales_invalids_inspected'] and i['all_candidate_raw_envelopes_routing_usage_inspected'],'Substantive inspection')
        for key,name in (('closeout_sha256','CLOSEOUT.json'),('verification_sha256','VERIFICATION.json'),('report_sha256','REPORT.json')):
            n.require(i[key]==n.old.binding.digest(previous/name),'Inspection source changed')
        n.require((previous/'AUDIT.json').is_file(),'Completed additive audit')
        n.require(n.old.binding.digest(n.BOOK)==v['closed_book_sha256'],'Exact predecessor book')
        before=n.book_snapshot(n.BOOK)
        n.require(all(u['state']=='closed' for u in before['tables']['units']),'All previous writers closed')
        held=sum(u['held'] for u in before['tables']['units'])
        n.require(held==129390000 and held+n.HOLD+133650000==269110000<=a['fresh_cap_micro'],'Whole remaining milestone funded')
        prices=n.read(n.design.PRICE);n.verify_price_binding(prices);now=time.time()
        n.require(now+n.WINDOW<=prices['expires_at'],'Full price window')
        m=n.assemble(n.FIXED_PLAN,prices,before,now,{})
        screen=n.no_resend_proof(m)
        n.write_new(w/'BEFORE.json',before);n.write_new(n.PLAN,n.FIXED_PLAN);n.write_new(w/'PREPARATION_PROOF.json',screen)
        m=n.prepare(now)
        n.write_new(w/'READY.json',{'native_tests_passed':True,'http_rehearsal_passed':True,'new_calls':0,'source_pins':m['source_pins'],'plan_sha256':m['spec']['plan_sha256'],'test_log_sha256':proof['test_log_sha256'],'readiness_does_not_admit':True})
        summary={'unit':n.UNIT,'calls':n.CALLS,'hold_micro':n.HOLD,'full_quote_micro':sum(t['quote_micro'] for t in m['templates']),'source_pins':len(m['source_pins']),'retained_before_micro':held,'available_after_admission_micro':300000000-held-n.HOLD}
        n.write_new(w/'READY_SUMMARY.json',summary);print(summary,flush=True)

if __name__=='__main__':main()
