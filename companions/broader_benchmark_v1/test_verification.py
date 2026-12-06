import json, unittest
from types import SimpleNamespace
from .verification import check_report

class Tests(unittest.TestCase):
    def setUp(self):
        self.module = SimpleNamespace(build=lambda c: {'z': c['score'], 'a': 2}, render=lambda r,c: str(r))
        self.closeout = {'score': 3}
        self.original = self.module.build(self.closeout)
        self.saved = json.loads(json.dumps(self.original, sort_keys=True))
        self.text = self.module.render(self.original,self.closeout)
    def test_json_order_is_not_grade_or_readout_drift(self):
        self.assertNotEqual(self.module.render(self.saved,self.closeout),self.text)
        self.assertTrue(check_report(self.module,self.closeout,self.saved,self.text)['original_readout_equal'])
    def test_grade_and_readout_changes_are_not_normalized(self):
        with self.assertRaisesRegex(ValueError,'Saved report'):
            check_report(self.module,self.closeout,{'z':4,'a':2},self.text)
        with self.assertRaisesRegex(ValueError,'writer readout'):
            check_report(self.module,self.closeout,self.saved,self.text+'\n')
