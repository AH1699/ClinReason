from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from .test_runtime import Fixture
from . import launcher,preflight
from .common import *

class Boundaries(Fixture):
 def test_failed_resume_checks_pause_again_without_claim_or_close(self):
  count=[0]
  def boundary(*a,**kw):raise ValueError('Synthetic route mismatch')
  def waiter(rt,run,pause):
   count[0]+=1
   if count[0]>1:return None
   return {'owner_resume':True,'owner_evidence':'Synthetic only','message_at':self.now,'action':'resume','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
  with self.rt.lease(),ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=lambda r:self.fail('no send'),boundary=boundary,pause_waiter=waiter)
  self.assertTrue(r['paused']);self.assertFalse(r['closed']);self.assertEqual(r['pause']['reason'],'free_check_failed:resume');self.assertFalse(self.rt.snapshot()['attempts'])
 def test_passing_resume_checks_continue_same_run(self):
  count=[0];calls=[]
  def boundary(rt,path,**kw):
   count[0]+=1
   if count[0]==1:raise ValueError('Synthetic free check failure')
   e={'plan_sha256':digest(self.plan),'fresh_prices':self.admission['fresh_prices'],'at':self.now,'resume_pause_sha256':kw.get('resume_pause_sha256')};save(path/'BOUNDARY.json',e);rt.record_boundary(e);return e
  def waiter(rt,run,pause):return {'owner_resume':True,'owner_evidence':'Synthetic resume','message_at':self.now,'action':'resume','pause_sha256':digest(pause),'plan_sha256':digest(self.plan),'go_sha256':'a'*64}
  def send(r):calls.append(r['id']);return self.cap(r,{'error':'nonqualifying'},501)
  with self.rt.lease(),ThreadPoolExecutor(3) as pool:r=launcher.execute(self.rt,self.run,pool,send=send,boundary=boundary,pause_waiter=waiter)
  self.assertTrue(r['closed']);self.assertTrue(calls);self.assertEqual(count[0],2);self.assertIn('UNKNOWN_delivery_or_accounting',r['stop_reasons'])
 def test_power_lid_and_memory_fail_closed(self):
  for ac,lid in [(False,False),(True,False),(False,True),(True,True)]:
   def command(args,**kw):return SimpleNamespace(returncode=0,stdout=("Now drawing from 'AC Power'" if ac else "Now drawing from 'Battery Power'") if 'pmset' in args[0] else ('"AppleClamshellState" = No' if lid else '"AppleClamshellState" = Yes'),stderr='')
   path=self.root/f'power-{ac}-{lid}.json'
   if ac and lid:self.assertTrue(preflight.power_check(path,command)['lid_open'])
   else:
    with self.assertRaises(ValueError):preflight.power_check(path,command)
  for free in [29,30]:
   command=lambda *a,**kw:SimpleNamespace(returncode=0,stdout=f'System-wide memory free percentage: {free}%',stderr='')
   if free==29:
    with self.assertRaises(ValueError):preflight.memory_check(self.root/'memory29.json',command)
   else:self.assertEqual(preflight.memory_check(self.root/'memory30.json',command)['free_percent'],30)
