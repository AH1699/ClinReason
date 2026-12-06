import time,unittest
from copy import deepcopy
from unittest.mock import patch
from .test_runtime import Fixture
from .test_preflight import Preflight
from .common import *
from . import credit,preflight

class AdmissionAdvisory(unittest.TestCase):
 def setUp(self):Preflight.setUp(self)
 def run_free(self,observer,prices=None):
  fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=self.now-1,expires_at=self.now+600)
  if prices:fresh.update(prices)
  with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'check_frozen_bindings',return_value=self.frozen):
   return preflight.run_preflight(self.root,self.directory,self.go_path,self.directory/'evidence',observe=lambda p:(fresh,self.bindings['profiles']),credit=observer,credentials=lambda r:None,memory=lambda p:{},power=lambda p:{})
 def test_low_credit_preflight_continues_and_saves_warning(self):
  r=self.run_free(lambda:{'provider':'openrouter','state':'observed','remaining_micro':1,'observed_at':self.now,'expires_at':self.now+600})
  self.assertIn('openrouter_credit_below_reserve',r[3]['credit_warnings']);self.assertTrue((self.directory/'evidence/PREFLIGHT_PASSED.json').exists());self.assertFalse((self.directory/'execution').exists());self.assertNotIn('openrouter',r[3]['owner_observations'])
 def test_unavailable_credit_preflight_continues(self):
  r=self.run_free(lambda:(_ for _ in ()).throw(OSError('synthetic network unavailability')))
  self.assertEqual(r[3]['credit_warnings'],['openrouter_credit_unavailable'])
 def test_expired_price_preflight_still_blocks(self):
  with self.assertRaises(ValueError):self.run_free(lambda:self.fail('must fail before account observation'),{'expires_at':self.now-1})
  self.assertFalse((self.directory/'evidence/PREFLIGHT_PASSED.json').exists())

class BoundaryAdvisory(Fixture):
 def test_low_unavailable_expired_boundary_warns_without_pause(self):
  fresh=deepcopy(self.admission['fresh_prices']);prep={'confirmed_minimum_micro':package_minima()}
  observers=[lambda:{'provider':'openrouter','state':'observed','remaining_micro':0,'observed_at':self.now,'expires_at':self.now+600},lambda:(_ for _ in ()).throw(OSError()),lambda:{'provider':'openrouter','state':'observed','remaining_micro':999999999,'observed_at':self.now-1000,'expires_at':self.now-100}]
  with self.rt.lease(),patch.object(preflight,'verify_preparation',return_value=(prep,self.plan,self.bindings)),patch.object(preflight,'check_credentials'):
   for i,observer in enumerate(observers):
    e=preflight.boundary(self.rt,self.root/f'boundary-{i}',observe=lambda d:(fresh,self.bindings['profiles']),credit=observer)
    self.assertTrue(e['credit_warnings']);self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()));self.assertFalse(self.rt.snapshot()['meta']['stop_reasons'])
   self.assertEqual(len(self.rt.report()['openrouter_credit_warnings']),3)
   self.assertEqual(self.rt.snapshot()['meta']['held_micro'],745209423)
 def test_expired_price_boundary_still_blocks(self):
  fresh=deepcopy(self.admission['fresh_prices']);fresh['expires_at']=self.now-1
  with self.rt.lease(),patch.object(preflight,'verify_preparation',return_value=({},self.plan,self.bindings)),self.assertRaises(ValueError):preflight.boundary(self.rt,self.root/'bad',observe=lambda d:(fresh,self.bindings['profiles']),credit=lambda:self.fail('No credit fetch'))
 def test_402_still_generic_unknown(self):
  with self.rt.lease():
   _,out=self.finish(self.spec('openrouter'),{'error':{'code':402,'message':'synthetic no credit'}},402)
  self.assertEqual(out,'unknown');self.assertIn('UNKNOWN_delivery_or_accounting',self.rt.snapshot()['meta']['stop_reasons'])
 def test_hold_not_owner_credit_bounds_openrouter_allocation(self):
  self.assertEqual(self.rt.report()['provider_allocations']['openrouter']['outstanding_current_reserve_micro'],55309941)
  with self.rt.lease(),self.rt._transaction() as (_,s):s['meta']['admission']['owner_observations'].pop('openrouter')
  self.assertIsNone(self.rt._dispatch_block(self.rt.snapshot()));self.assertEqual(self.rt.report()['provider_allocations']['openrouter']['outstanding_current_reserve_micro'],55309941)

class Comparison(unittest.TestCase):
 def test_malformed_credit_never_raises(self):
  for b in [None,{}, {'provider':'openrouter','state':'observed','remaining_micro':'invalid'}, {'provider':'openrouter','state':'observed','remaining_micro':10}]:self.assertTrue(credit.compare(b,100,time.time())['warnings'])
 def test_split_price_guard_remains_hard(self):
  with self.assertRaisesRegex(ValueError,'price_evidence_expired'):credit.price_freshness({'observed_at':1,'expires_at':2},3)
