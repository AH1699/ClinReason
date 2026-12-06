"""Narrow price-source successor; inherit the sealed 40-call V1 proof."""
import ast
from pathlib import Path
import shutil,tempfile,unittest
from unittest.mock import patch
from . import native as n, report
from companions.large_batch1_unit13_unsent_v1 import native as old

class PriceSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=n.read(n.WORK/'BOUNDARY_FIXTURE.json');cls.seed=Path(cls.fixture['book'])
        assert not cls.seed.resolve().is_relative_to(n.ROOT)
        assert n.old.binding.digest(cls.seed)==cls.fixture['book_sha256']
        cls.before=n.book_snapshot(cls.seed)
        cls.prices=n.read(n.design.PRICE);cls.oldprices=n.read(old.design.PRICE)
        cls.now=max(cls.oldprices['expires_at']-n.WINDOW+60,cls.prices['observed_at']+100)

    def test_unchanged_native_logic_and_wire_components(self):
        def definitions(path):
            result={}
            for node in ast.parse(path.read_text()).body:
                if isinstance(node,ast.FunctionDef):result[node.name]=ast.dump(node,include_attributes=False)
                elif isinstance(node,ast.ClassDef):
                    for child in node.body:
                        if isinstance(child,ast.FunctionDef):result[node.name+'.'+child.name]=ast.dump(child,include_attributes=False)
            return result
        a,b=definitions(Path(old.__file__)),definitions(Path(n.__file__))
        self.assertEqual(set(a),set(b))
        for name in a:
            if name!='source_pins':self.assertEqual(a[name],b[name],name)
        for name in ('collection.py','review.py','transport.py','prepare.py','runner.py'):
            self.assertEqual((Path(old.__file__).parent/name).read_bytes(),
                             (Path(n.__file__).parent/name).read_bytes(),name)

    def test_fresh_binding_expired_window_and_all40_exact_sources(self):
        self.assertEqual(n.design.PREP,n.ROOT/'work/large-batch1-price-renewal-v2')
        n.verify_price_binding(self.prices)
        with self.assertRaises(ValueError):n.verify_price_binding(self.oldprices)
        with self.assertRaises(ValueError):n.assemble(n.FIXED_PLAN,self.oldprices,self.before,self.now,{},test_only=True)
        m=n.assemble(n.FIXED_PLAN,self.prices,self.before,self.now,{},test_only=True)
        self.assertLess(self.oldprices['expires_at'],self.now+n.WINDOW)
        self.assertLessEqual(self.now+n.WINDOW,self.prices['expires_at'])
        source=n.read(n.WORK/'SOURCE_REQUESTS.json')['requests']
        self.assertEqual(len(source),40)
        for template,expected in zip(m['templates'],source):
            request=n.collection.request(n.FIXED_PLAN,template,n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
            self.assertEqual(request,expected)
        self.assertEqual(sum(t['quote_micro'] for t in m['templates']),7471360)
        self.assertEqual(n.HOLD,7480000)

    def test_new_price_atomic_admission_full_hold_and_preserved_history(self):
        with tempfile.TemporaryDirectory(prefix='clinreason-u13-price-successor-') as tmp:
            root=Path(tmp);book=root/'book.sqlite';shutil.copyfile(self.seed,book)
            now=[self.now];mono=[10.]
            m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(book),now[0],{},test_only=True)
            store=n.Store(book,m,clock=lambda:now[0]);before=n.old.binding.digest(book)
            def fail():raise RuntimeError('Disposable rollback')
            with store.lease(),self.assertRaises(RuntimeError):store.admit(m['spec'],m['requests'],before_commit=fail)
            self.assertEqual(n.old.binding.digest(book),before)
            def hook(event):
                if event['phase']=='admitted':now[0]+=n.WINDOW;mono[0]+=n.WINDOW
            def send(request):raise AssertionError('No provider/software response needed for price-bound admission')
            with patch('socket.socket',side_effect=AssertionError('Offline only')),store.lease():
                n.execute(store,send,root/'run',hook=hook,monotonic=lambda:mono[0])
            c=n.replay(root/'run',book)
            self.assertEqual(c['request_outcomes'],{'not_dispatched':40})
            self.assertEqual(c['fresh_retained_micro'],246890000)
            self.assertEqual(c['fresh_available_micro'],53110000)
            self.assertTrue(c['prior_rows_and_audit_prefix_equal'])
            self.assertEqual(c['accepted_answers'],n.FIXED_PLAN['inherited_answers'])
            self.assertEqual(report.build(c)['counts'],{'numeric':7,'missing':49})
            with store.lease(),self.assertRaises(ValueError):store.admit(m['spec'],m['requests'])

if __name__=='__main__':unittest.main()
