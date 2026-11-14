"""Focused projection/routing tests; native transactions have a separate lane."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import schema_rejection_native as n


class NamedNativePolicyTests(unittest.TestCase):
    def fixture(self):
        record = object(); plan = {'run_id': 'distinct', 'binding': {'target': 'named'}}
        actor = SimpleNamespace(store=SimpleNamespace(record=record))
        snap = {'events': [], 'accounting': {'financial_uncertainty': {'named': {'status': 'unresolved'}}}}
        native = SimpleNamespace(selected=lambda p: p.get('run_id') == 'distinct', UID='distinct',
            _scope={'record': record, 'plan': plan}, record_boundary=Mock(),
            journal_prefix=Mock(return_value=SimpleNamespace(check=Mock())),
            carry=SimpleNamespace(FIELD='binding', binding=lambda: {'target':'named'},
                classify=Mock(return_value={'schema_rejection_carry': {'blocking_financial_uncertainty':False}})))
        return native, actor, snap, plan

    def test_four_exact_functions_project_only_one_predicate_each(self):
        for owner, name, expression, digest in n.SITE_SPECS:
            with self.subTest(name=name):
                result = n.project_function(owner, name, expression, digest, lambda *a: True)
                self.assertEqual(result.__defaults__, n._ORIGINALS[owner,name].__defaults__)
                self.assertIs(getattr(owner,name), n._ORIGINALS[owner,name])

    def test_changed_source_hash_denied(self):
        owner,name,expression,_ = n.SITE_SPECS[0]
        with self.assertRaisesRegex(ValueError, 'source boundary changed'):
            n.project_function(owner,name,expression,'changed',lambda *a: False)

    def test_original_plan_keeps_blanket_stop_without_using_named_policy(self):
        native,actor,snap,plan = self.fixture(); plan={'run_id':'historical'}
        self.assertTrue(n.blocking(native,actor,snap,plan,'test'))
        native.carry.classify.assert_not_called()

    def test_named_policy_retains_snapshot_and_obeys_classification(self):
        native,actor,snap,plan = self.fixture(); before=deepcopy(snap)
        self.assertFalse(n.blocking(native,actor,snap,plan,'test'))
        self.assertEqual(snap,before)
        native.carry.classify.assert_called_once_with(snap,'distinct')
        native.carry.classify.return_value['schema_rejection_carry']['blocking_financial_uncertainty']=True
        self.assertTrue(n.blocking(native,actor,snap,plan,'test'))

    def test_scope_binding_or_history_error_is_not_caught(self):
        for change in ('record','plan','binding','history'):
            native,actor,snap,plan=self.fixture()
            if change=='record': actor.store.record=object()
            if change=='plan': plan={**plan,'extra':True}
            if change=='binding': native.carry.binding=lambda:{'target':'changed'}
            if change=='history': native.journal_prefix.return_value.check.side_effect=ValueError('history')
            with self.subTest(change=change), self.assertRaises(ValueError):
                n.blocking(native,actor,snap,plan,'test')

    def test_projection_installed_only_in_scope_and_restored_after_error(self):
        native,*_=self.fixture()
        with self.assertRaisesRegex(RuntimeError,'test exit'):
            with n.installed(native):
                for owner,name,_,_ in n.SITE_SPECS:
                    self.assertIsNot(getattr(owner,name), n._ORIGINALS[owner,name])
                raise RuntimeError('test exit')
        for owner,name,_,_ in n.SITE_SPECS:
            self.assertIs(getattr(owner,name), n._ORIGINALS[owner,name])
        native._scope=None
        with self.assertRaises(ValueError):
            with n.installed(native): pass

    def test_preexisting_native_substitution_is_not_overwritten(self):
        native,*_=self.fixture(); owner,name,_,_=n.SITE_SPECS[0]
        with patch.object(owner,name,Mock()), self.assertRaisesRegex(ValueError,'already substituted'):
            with n.installed(native): pass


if __name__ == '__main__': unittest.main()
