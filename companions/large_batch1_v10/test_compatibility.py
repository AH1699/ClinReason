"""Offline preservation checks for the narrow budget/predecessor successor."""
import ast
import os
from pathlib import Path
import subprocess
import sys
import unittest
from . import native as n


class CompatibilityTests(unittest.TestCase):
    def test_unchanged_native_guards_and_execution(self):
        def definitions(path):
            result = {}
            for node in ast.parse(path.read_text()).body:
                if isinstance(node, ast.FunctionDef):
                    result[node.name] = ast.dump(node, include_attributes=False)
                if isinstance(node, ast.ClassDef):
                    for child in node.body:
                        if isinstance(child, ast.FunctionDef):
                            result[node.name + '.' + child.name] = ast.dump(child, include_attributes=False)
            return result
        old = definitions(n.ROOT/'companions/large_batch1_v9/native.py')
        new = definitions(Path(n.__file__))
        self.assertEqual(set(old), set(new))
        for name in old:
            if name not in ('source_pins', 'predecessor', 'Store.admit'):
                self.assertEqual(old[name], new[name], name)
        for name in ('collection.py', 'review.py', 'transport.py', 'duplicates.py'):
            self.assertEqual((n.ROOT/'companions/large_batch1_v9'/name).read_bytes(),
                             (Path(n.__file__).parent/name).read_bytes(), name)

    def test_both_plans_all168_wires_and_predecessors(self):
        code = '''from companions.large_batch1_v10 import native as new
from companions.large_batch1_v9 import native as old
assert new.FIXED_PLAN == old.FIXED_PLAN
p = new.read(new.design.PRICE); now = p['observed_at'] + 100
nt = new.templates(new.FIXED_PLAN, p, now); ot = old.templates(old.FIXED_PLAN, p, now)
assert nt == ot
answers = {}
for t in nt:
 r = new.collection.request(new.FIXED_PLAN, t, answers, p, now)
 assert r == old.collection.request(old.FIXED_PLAN, t, answers, p, now)
 if r['kind'] == 'candidate':
  c = new.collection.capture(r, 200, new.bridge.encoded(new.collection.software_envelope(r)), True)
  answers[r['slot_id']] = c['evaluation']['answer']
expected = new.ROOT/'work/large-batch1-unit13-unsent-v2' if new.design.INDEX == 14 else new.design.BASE/'unit-14'
assert new.predecessor() == expected
assert sum(t['quote_micro'] for t in nt) == 14848960
'''
        for unit in (14, 15):
            result = subprocess.run([sys.executable, '-c', code], cwd=n.ROOT,
                env={**os.environ, 'CLINREASON_BATCH1_UNIT': str(unit)}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
