"""Unit13 boundary proof against a copy of the verified Unit12 closed book.

Run only after the sole paid writer and all Unit12 closeout helpers finish.
No lock remapping, live-book read, provider call or test-time guard weakening.
"""
from copy import deepcopy
import ast
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from . import native as n, report, duplicates as d


class BoundaryTests(unittest.TestCase):
    def test_existing_claim_admission_outcome_and_decision_guards_unchanged(self):
        def definitions(path):
            root=ast.parse(path.read_text())
            out={}
            for node in root.body:
                if isinstance(node,ast.FunctionDef):out[node.name]=ast.dump(node,include_attributes=False)
                if isinstance(node,ast.ClassDef):
                    for child in node.body:
                        if isinstance(child,ast.FunctionDef):out[node.name+'.'+child.name]=ast.dump(child,include_attributes=False)
            return out
        old=definitions(n.ROOT/'companions/large_batch1_v8/native.py')
        new=definitions(Path(n.__file__))
        for name in old:
            if name not in ('source_pins','execute','replay'):
                self.assertEqual(old[name],new[name],name)

    def test_full_duplicate_run_atomic_guards_replay_tampering_fixed_coverage(self):
        self.assertEqual(n.design.INDEX,13)
        fixture=n.read(n.ROOT/'work/large-batch1-runtime-v9/BOUNDARY_FIXTURE.json')
        seed=Path(fixture['book'])
        self.assertFalse(seed.resolve().is_relative_to(n.ROOT))
        self.assertEqual(n.old.binding.digest(seed),fixture['book_sha256'])
        with tempfile.TemporaryDirectory(prefix='clinreason-v9-test-') as tmp:
            case=Path(tmp);book=case/'book.sqlite';shutil.copyfile(seed,book)
            prices=n.read(n.design.PRICE);now=max(prices['observed_at'],fixture['now'])+100
            mono=10.;sent=[]
            m=n.assemble(n.FIXED_PLAN,prices,n.book_snapshot(book),now,{},test_only=True)
            store=n.Store(book,m,clock=lambda:now)
            original_skip=n.Store.skip_completed_duplicate
            tested_bad=[]
            def checked_skip(self,position,request,evidence):
                if position==60:
                    variants=[]
                    for key,value in (('source_state','unknown'),('source_cost_micro',-1),
                                      ('source_capture_sha256','0'*64),('source_position',61),
                                      ('source_slot_id','wrong'),('position',61)):
                        bad=deepcopy(evidence);bad[key]=value;variants.append((key,bad,request))
                    bad=deepcopy(evidence);bad['source_position']=40
                    bad['source_slot_id']=m['templates'][40]['slot_id']
                    variants.append(('unsent_source',bad,request))
                    bad_request=deepcopy(request);bad_request['body']={'tampered':True}
                    variants.append(('changed_body',evidence,bad_request))
                    for key,bad,r in variants:
                        before=n.old.binding.digest(book)
                        with self_case.assertRaises(ValueError,msg=key):original_skip(self,position,r,bad)
                        self_case.assertEqual(n.old.binding.digest(book),before,key)
                        tested_bad.append(key)
                return original_skip(self,position,request,evidence)
            self_case=self
            def send(request):
                nonlocal now,mono
                sent.append(request);now+=.01;mono+=.01
                pos=next(t['position'] for t in m['templates'] if t['slot_id']==request['slot_id'])
                env=n.collection.software_envelope(request,level=3)
                text=None
                if request['kind']=='candidate' and pos>=14:
                    text='{"usable_units":24,"boxes":6,"review_status":"pending"}'
                if pos==57:text='{"invalid_review_fixture":true}'
                if text is not None:
                    if request['provider']=='google':env['steps'][0]['content'][0]['text']=text
                    else:env['choices'][0]['message']['content']=text
                return 200,n.bridge.encoded(env),True
            with patch('socket.socket',side_effect=AssertionError('No network in fixture')),patch.object(n.Store,'skip_completed_duplicate',checked_skip),store.lease():
                n.execute(store,send,case/'run',monotonic=lambda:mono)
            closed=n.replay(case/'run',book)
            self.assertEqual(closed['request_outcomes'],{'accepted':51,'rejected':1,'not_dispatched':32})
            self.assertEqual(len(sent),52)
            for field in n.FIELDS:self.assertEqual(len({r[field] for r in sent}),52,field)
            self.assertEqual(closed['accepted_new_candidates'],24)
            self.assertEqual(closed['accepted_review_packets'],27)
            self.assertEqual(closed['fresh_retained_micro'],239410000)
            self.assertEqual(closed['fresh_available_micro'],60590000)
            self.assertEqual(closed['unit_retained_micro'],14850000)
            self.assertTrue(closed['prior_rows_and_audit_prefix_equal'])
            duplicate_skips=[x for x in closed['skips'] if x['reason']==d.REASON]
            self.assertEqual(len(duplicate_skips),20)
            self.assertEqual(sum(x['source_state']=='rejected' for x in duplicate_skips),5)
            self.assertEqual(len(tested_bad),8)
            for s in duplicate_skips:
                for prefix in ('request','capture'):
                    self.assertFalse((case/'run'/f"{prefix}-{s['position']:02d}.json").exists())
                self.assertFalse(any(x['slot']['id']==s['slot_id'] for x in closed['records']))
            result=report.build(closed)
            self.assertEqual(result['counts'],{'numeric':27,'missing':29})
            self.assertEqual(len(result['pair_inventory']),28)
            self.assertEqual(sum(result['counts'].values()),56)
            target=case/'run/skip-60.json';raw=target.read_bytes()
            bad=n.read(target);bad['source_capture_sha256']='f'*64
            target.write_bytes(n.bridge.encoded(bad))
            with self.assertRaises(ValueError):n.replay(case/'run',book)
            target.write_bytes(raw)
            self.assertEqual(n.replay(case/'run',book),closed)
            before=n.old.binding.digest(book)
            with store.lease(),self.assertRaises(ValueError):store.admit(m['spec'],m['requests'])
            self.assertEqual(n.old.binding.digest(book),before)


if __name__=='__main__':unittest.main()
