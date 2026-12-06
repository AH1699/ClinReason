"""Finite synthetic equivalence against original frozen cost predicate."""
import unittest,json
from copy import deepcopy
from types import MappingProxyType
from benchmark.partner_beta import delta_accounting_input as bridge
from benchmark.partner_beta import saved_launchd_recovery as native

class AccountingEquivalence(unittest.TestCase):
    def setUp(self):
        self.old={'units':{'old':{'reserve':5860000}},'requests':{},'operations':{}}
        cp=bridge.view.cp
        self.cp=cp.ParentProjection('parent','context',b'{}',tuple((t,tuple((k,cp._encode(v)) for k,v in rows.items())) for t,rows in self.old.items()),(),native.UID)
        self.adapter=bridge.OfflineAccountingInput(self.cp)
        self.parent={'tables':deepcopy(self.old),'combined_usd':'87.113258'}
        self.unit={'reserve':2660000,'state':'admitted'}
        self.risk={'historic':'retained'}
        self.raw={'combined_usd':'89.773258','original_five_dollar_reservation_retained':True,
                  'financial_uncertainty':self.risk,'pending_acknowledgements':[]}
    def compare(self,*,unit=None,raw=None,extra=None):
        added={'units':{native.UID:deepcopy(unit or self.unit)},'requests':{},'operations':{}}
        if extra:extra(added)
        delta=bridge.view.Delta(self.cp,bridge.view._freeze(added),2,())
        full={t:{**deepcopy(self.old[t]),**deepcopy(added[t])} for t in self.old}
        raw=deepcopy(raw or self.raw)
        expected=native.simple_cost({'tables':full,'accounting':raw},self.parent,[],self.risk,'epoch')
        got=native.simple_cost(self.adapter.snapshot(delta,current_accounting=raw),self.parent,[],self.risk,'epoch')
        self.assertEqual(got,expected)
        return got
    def test_normal_hold_no_double_count(self):
        got=self.compare();self.assertEqual(got['new_estimated_reserved_usd'],'8.520000');self.assertEqual(got['new_remaining_usd'],'41.480000')
    def test_pending_ack_stays_blocking(self):
        got=self.compare(raw={**self.raw,'pending_acknowledgements':['admit:new']});self.assertIn('pending_acknowledgements',got['estimated_cost_policy']['blocking_reasons'])
    def test_new_financial_uncertainty_stays_blocking(self):
        got=self.compare(raw={**self.raw,'financial_uncertainty':{'changed':True}});self.assertIn('new_or_changed_financial_uncertainty',got['estimated_cost_policy']['blocking_reasons'])
    def test_consumed_unit_stays_blocking(self):
        got=self.compare(unit={**self.unit,'state':'closed'});self.assertIn('consumed_unit',got['estimated_cost_policy']['blocking_reasons'])
    def test_foreign_unit_stays_blocking(self):
        got=self.compare(extra=lambda d:d['units'].update({'foreign':{'reserve':1,'state':'admitted'}}),raw={**self.raw,'combined_usd':'89.773259'});self.assertIn('foreign_new_unit',got['estimated_cost_policy']['blocking_reasons'])
    def test_bad_native_accounting_refused(self):
        with self.assertRaisesRegex(ValueError,'accounting'):
            self.compare(raw={**self.raw,'combined_usd':'0.00'})
    def test_wrong_parent_refused(self):
        from dataclasses import replace
        delta=bridge.view.Delta(replace(self.cp,context_sha256='other'),{},0,())
        with self.assertRaisesRegex(ValueError,'Foreign parent'):
            self.adapter.snapshot(delta,current_accounting=self.raw)
    def test_parent_cache_cannot_be_mutated_by_consumer(self):
        delta=bridge.view.Delta(self.cp,{'units':{},'requests':{},'operations':{}},0,())
        first=self.adapter.snapshot(delta,current_accounting=self.raw);first['tables']['units']['old']['reserve']=0
        self.assertEqual(self.adapter.snapshot(delta,current_accounting=self.raw)['tables']['units']['old']['reserve'],5860000)
