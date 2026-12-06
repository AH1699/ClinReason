import json,sqlite3,unittest
from .store import retained_exposure
from benchmark.partner_beta.practical_charge_carry_v1 import retained_exposure as legacy
class CapTests(unittest.TestCase):
 def book(self,held,cap=200000000):
  db=sqlite3.connect(':memory:');db.row_factory=sqlite3.Row
  db.executescript('CREATE TABLE epoch(authority TEXT); CREATE TABLE units(id TEXT,held INTEGER,known INTEGER); CREATE TABLE requests(unit TEXT,state TEXT,quote INTEGER,cost INTEGER);')
  a={'fresh_cap_micro':cap,'protected':'unchanged'};db.execute('INSERT INTO epoch VALUES(?)',(json.dumps(a),));db.execute('INSERT INTO units VALUES(?,?,?)',('u',held,100))
  db.execute('INSERT INTO requests VALUES(?,?,?,?)',('u','accepted',1000,100));db.execute('INSERT INTO requests VALUES(?,?,?,?)',('u','unknown',286890,None));return db,a
 def test_actual_failure_boundary_and_old_comparison(self):
  for held in [98600000,100000000,116200000,133800000,200000000]:
   db,a=self.book(held)
   r=retained_exposure(db,a);self.assertEqual(r['available_micro'],200000000-held);self.assertEqual(r['units'][0]['unresolved_reserve_inside_hold_micro'],286890)
   if held<=100000000:
    old=legacy(db);self.assertEqual(r['units'],old['units']);self.assertEqual(r['retained_micro'],old['retained_micro'])
   else:
    with self.assertRaisesRegex(ValueError,'Existing exposure exceeds cap'):legacy(db)
   db.close()
 def test_above_authorized_cap_and_forged_authority_rejected(self):
  db,a=self.book(200000001)
  with self.assertRaises(ValueError):retained_exposure(db,a)
  with self.assertRaises(ValueError):retained_exposure(db,{**a,'fresh_cap_micro':300000000})
  db.close()
 def test_invalid_cap_and_per_hold_overrun_rejected(self):
  for cap in [True,0,-1,200000000.0,'200000000']:
   db,a=self.book(1000,cap)
   with self.assertRaises(ValueError):retained_exposure(db,a)
   db.close()
  db,a=self.book(286989)
  with self.assertRaises(ValueError):retained_exposure(db,a)
  db.close()
if __name__=='__main__':unittest.main()
