"""One-use installation/readiness, separate from the sole paid writer."""
import argparse, time
from . import native as n
from .authority import Bootstrap


def tested():
    proof = n.read(n.ROOT/'work/large-batch1-runtime-v2/TESTED_SOURCE.json')
    n.require(proof['tests_passed'] and proof['http_rehearsal_passed'], 'Native tests and exact HTTP rehearsal required')
    n.old.binding.verify_files(n.ROOT, proof['files'])
    n.require(proof['test_log_sha256'] == n.old.binding.digest(n.ROOT/'work/large-batch1-runtime-v2/TESTS.log'), 'Bound test log')
    n.design.verify_profiles()
    return proof


def install():
    tested()
    a = n.read(n.design.BASE/'FRESH_AUTHORITY.json')
    with Bootstrap(n.BOOK, a).lease() as store:
        n.require(not n.BOOK.exists(), 'New allowance may only be installed once')
        n.require(a['aggregate_planned_hold_micro'] <= a['fresh_cap_micro'], 'Whole milestone funded')
        store.create()
        n.write_new(n.design.BASE/'INSTALLATION.json', {'at':time.time(), 'book_sha256':n.old.binding.digest(n.BOOK),
                    'cap_micro':300000000, 'prior_retained_micro':710910000, 'old_holds_released':False, 'paid_calls':0})


def prepare():
    proof = tested()
    w = n.WORK
    n.require(not any((w/name).exists() for name in ('BEFORE.json','READY.json','run','LAUNCH_CLAIM.json','RUN_OWNER.json')), 'First preparation only')
    a = n.read(n.design.BASE/'FRESH_AUTHORITY.json')
    with Bootstrap(n.BOOK, a).lease():
        previous = n.predecessor()
        v = n.read(previous/'VERIFICATION.json')
        n.require(v['closed_replay_equal'] and v['report_equal'], 'Verified predecessor')
        i = n.read(previous/'INSPECTION.json')
        n.require(i['continuation_permitted'] and i['all_actual_answers_reviews_rationales_invalids_inspected'] and i['all_candidate_raw_envelopes_routing_usage_inspected'], 'Full substantive inspection required')
        for key, name in (('closeout_sha256','CLOSEOUT.json'),('verification_sha256','VERIFICATION.json'),('report_sha256','REPORT.json')):
            n.require(i[key] == n.old.binding.digest(previous/name), 'Inspection source changed')
        expected = n.read(n.design.BASE/'INSTALLATION.json')['book_sha256'] if n.design.INDEX == 1 else v['closed_book_sha256']
        n.require(n.old.binding.digest(n.BOOK) == expected, 'Exact unchanged predecessor book')
        before = n.book_snapshot(n.BOOK)
        n.require(all(u['state']=='closed' for u in before['tables']['units']), 'Sole writer: all predecessors closed')
        held = sum(u['held'] for u in before['tables']['units'])
        n.require(held == (n.design.INDEX-1)*n.HOLD, 'Exact sequence and retained holds')
        n.require(held + (16-n.design.INDEX)*n.HOLD <= a['fresh_cap_micro'], 'Entire remaining milestone must fit')
        prices = n.read(n.design.BASE/'PRICE_EVIDENCE.json'); n.verify_price_binding(prices); now = time.time()
        n.require(now+n.WINDOW <= prices['expires_at'], 'Full evidence window')
        m = n.assemble(n.FIXED_PLAN, prices, before, now, {})
        screen = n.no_resend_proof(m)
        n.write_new(w/'BEFORE.json', before); n.write_new(n.PLAN, n.FIXED_PLAN); n.write_new(w/'PREPARATION_PROOF.json', screen)
        m = n.prepare(now)
        n.write_new(w/'READY.json', {'native_tests_passed':True,'http_rehearsal_passed':True,'new_calls':0,
                    'source_pins':m['source_pins'],'plan_sha256':m['spec']['plan_sha256'],'test_log_sha256':proof['test_log_sha256'],'readiness_does_not_admit':True})
        summary = {'unit':n.UNIT,'calls':n.CALLS,'hold_micro':n.HOLD,'full_quote_micro':sum(t['quote_micro'] for t in m['templates']),
                   'source_pins':len(m['source_pins']),'retained_before_micro':held,'available_after_admission_micro':300000000-held-n.HOLD}
        n.write_new(w/'READY_SUMMARY.json',summary); print(summary,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('command', choices=('install','prepare')); args=parser.parse_args()
    install() if args.command == 'install' else prepare()
