"""Two focused checks for the new answer binding and aggregate admission."""
from copy import deepcopy
from pathlib import Path
import tempfile,time,unittest
from companions.output_reliability_v1.review import fixture
from . import run as b


def fixtures():
    families={f['id']:f for f in b.read(b.BANK)['families']};prices=b.read(b.c.WORK/'prices/PRICE_EVIDENCE.json')
    result=[]
    for target in b.read(b.DEEP/'TARGETS.json'):
        text='Disposable software fixture; no substantive assessment.'
        answer=dict(slot_id=target['slot_id'],text=text,answer_sha256=b.collection.wire.digest(text.encode()),
            candidate_request_id=b.sha({'fixture':target['slot_id']}),state='accepted',family=target['family'],language=target['language'])
        for slot in target['review_slots']:
            result.append(b.compile_review(slot,families[target['family']],answer,prices,time.time()))
    return result


class ReviewTests(unittest.TestCase):
    def test_88_exact_bindings_and_oversize_rejection(self):
        requests=fixtures();self.assertEqual(len(requests),88)
        for r in requests:
            p=r['compiled_review']['compact_packet'];slot=r['compiled_review']['slot']
            family=next(f for f in b.read(b.BANK)['families'] if f['id']==slot['family'])
            rubric=family['rubrics'][slot['language']] if 'rubrics' in family else family['rubric']
            # The frozen compiler adds its established observation policy to
            # the raw bank anchor. Every original grading field stays exact.
            actual=p['parent']['host']['anchor']
            self.assertEqual({k:actual[k] for k in rubric['anchor']},rubric['anchor'])
            self.assertLessEqual(set(actual)-set(rubric['anchor']),{'observation_policy'})
            self.assertEqual(actual['observation_policy'],
                'Descriptive split only; atoms carry no points. Demonstrable answer contradictions make the relevant function incomplete and are graded numerically; unassessable input/rubric remains null.')
            self.assertEqual(p['parent']['host']['definition'],rubric['definition'])
            self.assertEqual(p['parent']['host']['context'],family['prompts'][slot['language']])
            reply=b.collection.wire.encoded(fixture(r['compiled_review']))
            self.assertEqual(b.protocol.validate(r['compiled_review'],reply)['level'],4)
        first=requests[0];slot=first['compiled_review']['slot'];family=next(f for f in b.read(b.BANK)['families'] if f['id']==slot['family'])
        answer=dict(slot_id=slot['answer_slots'][0],text='x'*100000,answer_sha256=b.collection.wire.digest(('x'*100000).encode()),
            candidate_request_id=b.sha('oversize'),state='accepted',family=slot['family'],language=slot['language'])
        with self.assertRaises(ValueError):b.compile_review(slot,family,answer,b.read(b.c.WORK/'prices/PRICE_EVIDENCE.json'),time.time())
        answer.update(text='fixture')
        with self.assertRaises(ValueError):b.compile_review(slot,family,answer,b.read(b.c.WORK/'prices/PRICE_EVIDENCE.json'),time.time())

    def test_atomic_aggregate_hold_and_known_reject_then_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('one.lock','two.lock'):(root/name).touch()
            authority=dict(simulation_only=True,fresh_cap_micro=300000000,prior_retained_micro=994320000,
                older_separate_liabilities_usd='81.253258',protected_files={},blocked={k:[] for k in b.FIELDS},
                shared_lock_paths=[str(root/n) for n in ('one.lock','two.lock')])
            now=time.time();base=dict(plan_sha256=b.sha('fixture'),deadline=now+60,window_seconds=60,
                evidence_expires_at=now+100,charge_carry_policy_sha256=b.POLICY_SHA)
            with b.Store(root/'fixture.sqlite',authority,simulation=True).lease() as store:
                store.create()
                for name,hold in [('prior-judges',4440000),('prior-candidates',5390000)]:
                    r={**{k:b.sha({name:k}) for k in b.FIELDS},'quote_micro':100}
                    store.admit({**base,'unit':name,'maximum_calls':1,'hold_micro':hold,'requests_sha256':b.sha([r])},[r])
                    row=store.claim(name);store.settle(row['id'],'accepted',10,b.sha(name));self.assertIsNone(store.claim(name))
                before=store.snapshot();requests=fixtures()
                spec={**base,'unit':b.UNIT,'maximum_calls':88,'hold_micro':16440000,'requests_sha256':b.sha(requests)}
                def fail():raise RuntimeError('atomic fixture')
                with self.assertRaises(RuntimeError):store.admit(spec,requests,before_commit=fail)
                self.assertEqual(before,store.snapshot())
                with self.assertRaises(ValueError):store.admit({**spec,'hold_micro':300000000},requests)
                self.assertEqual(before,store.snapshot())
                store.admit(spec,requests);first=store.claim(b.UNIT)
                store.settle(first['id'],'rejected',100,b.sha('known-format-reject'))
                second=store.claim(b.UNIT);self.assertEqual(second['position'],1)
                store.settle(second['id'],'unknown',None,b.sha('uncertain'),usage_consistent=False)
                after=store.snapshot();self.assertEqual(after['new_held_micro'],26270000)
                self.assertEqual(after['fresh_available_micro'],273730000)
                states=[r['state'] for r in after['state']['requests'] if r['unit']==b.UNIT]
                self.assertEqual(states.count('not_dispatched'),86)
                for table in ('units','requests'):
                    prior={r['id']:r for r in before['state'][table]}
                    self.assertTrue(all(prior[r['id']]==r for r in after['state'][table] if r['id'] in prior))


def main():
    attempt=1
    while (b.WORK/f'TESTS-attempt-{attempt:02d}.log').exists():attempt+=1
    path=b.WORK/f'TESTS-attempt-{attempt:02d}.log'
    with path.open('x') as f:result=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReviewTests))
    print(path.read_text(),flush=True)
    if not result.wasSuccessful():raise SystemExit(1)
    b.save(b.WORK/'TEST_PROOF.json',dict(passed=True,tests_run=result.testsRun,test_log=path.name,
        test_log_sha256=b.digest(path),source_pins=b.code_pins(),paid_calls=0))


if __name__=='__main__':main()
