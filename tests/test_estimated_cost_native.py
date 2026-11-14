"""Nested native predicate routing only, never a paid installation."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import estimated_cost_native as n
from tests.test_schema_rejection_native import NamedNativePolicyTests


class EstimatedNativeTests(unittest.TestCase):
    def fixture(self):
        old, actor, snap, oldplan = NamedNativePolicyTests().fixture()
        newplan={'run_id':'future','estimate_binding':{'exact':True}}
        native=SimpleNamespace(selected=lambda plan:plan.get('run_id')=='future',UID='future',
            _scope={'record':actor.store.record,'plan':newplan},record_boundary=Mock(),
            journal_prefix=Mock(return_value=SimpleNamespace(check=Mock())),
            carry=SimpleNamespace(FIELD='estimate_binding',binding=lambda:{'exact':True},
                classify=Mock(return_value={'estimated_cost_policy':{'blocking_financial_uncertainty':False}})))
        return old,native,actor,snap,oldplan,newplan

    def test_nested_functions_keep_code_and_restore_both_scopes(self):
        old,new,*_=self.fixture()
        with n.prior.installed(old):
            before={(owner,name):getattr(owner,name) for owner,name,_,_ in n.prior.SITE_SPECS}
            with n.installed(new):
                for key,fn in before.items():
                    current=getattr(*key);self.assertEqual(current.__code__,fn.__code__);self.assertIsNot(current,fn)
            for key,fn in before.items():self.assertIs(getattr(*key),fn)
        for key,fn in n.prior._ORIGINALS.items():self.assertIs(getattr(*key),fn)

    def test_prior_plan_uses_prior_predicate_and_new_plan_exact_policy(self):
        old,new,actor,snap,oldplan,newplan=self.fixture();before=deepcopy(snap);prior=Mock(return_value=True)
        self.assertTrue(n.blocking(new,actor,snap,oldplan,'test',prior));prior.assert_called_once()
        self.assertFalse(n.blocking(new,actor,snap,newplan,'test',prior))
        new.carry.classify.return_value['estimated_cost_policy']['blocking_financial_uncertainty']=True
        self.assertTrue(n.blocking(new,actor,snap,newplan,'test',prior));self.assertEqual(snap,before)

    def test_foreign_scope_or_missing_prior_projection_cannot_install(self):
        _,new,actor,snap,_,plan=self.fixture()
        with self.assertRaisesRegex(ValueError,'prior native projection'):
            with n.installed(new):pass
        new._scope=None
        with self.assertRaises(ValueError):n.blocking(new,actor,snap,plan,'test',Mock())

    def test_real_ready_calls_current_validator_before_budget_or_claim(self):
        old,new,*_=self.fixture()
        actor=object.__new__(n.c.OwnedCoordinator)
        actor.record=SimpleNamespace(plans_json='{"future":{"run_id":"future"}}',clock=lambda:'time')
        old_validator=Mock(side_effect=AssertionError('stale validator used'))
        current_validator=Mock(side_effect=ValueError('current validation reached'))
        with patch.object(n.c,'_history',return_value={}), patch.object(n.c,'validate_plan',old_validator):
            with n.prior.installed(old):
                with patch.object(n.c,'validate_plan',current_validator), n.installed(new):
                    with self.assertRaisesRegex(ValueError,'current validation reached'):
                        actor._ready({},'future',starting=True)
                    self.assertIs(n.c.OwnedCoordinator._advance.__globals__['validate_plan'],current_validator)
                old_validator.assert_not_called()
                current_validator.assert_called_once_with(actor.record,'future',{'run_id':'future'},'time')


if __name__ == '__main__':unittest.main()
