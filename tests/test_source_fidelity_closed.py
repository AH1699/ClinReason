"""Focused read-only archive-view identity tests; no native writer or API."""
from pathlib import Path
from types import SimpleNamespace
import unittest

from benchmark.partner_beta.source_fidelity_closed import _Views, denied


class ArchiveIdentityTests(unittest.TestCase):
    def setUp(self):
        self.values = dict(root=Path('/tmp/fixture'), owner=501, project_id='fixture',
                           metadata_json='metadata', plans_json='plans', source_json='sources')
        self.record = SimpleNamespace(**self.values, handles={})
        self.views = _Views(self.record)

    def test_requires_certified_identity_not_an_equivalent_copy(self):
        view = SimpleNamespace(**self.values)
        with self.assertRaisesRegex(ValueError, 'Uncertified'): self.views.resolve(view)
        self.views.certify(view)
        self.assertIs(self.views.resolve(view), self.record)
        with self.assertRaisesRegex(ValueError, 'Uncertified'):
            self.views.resolve(SimpleNamespace(**self.values))

    def test_rejects_changed_source_plan_owner_root_and_added_fields(self):
        for field in self.values:
            with self.subTest(field=field):
                view = SimpleNamespace(**self.values)
                setattr(view, field, 'changed')
                with self.assertRaisesRegex(ValueError, 'differs'): self.views.certify(view)
        view = SimpleNamespace(**self.values, extra=True)
        with self.assertRaisesRegex(ValueError, 'differs'): self.views.certify(view)

    def test_rechecks_both_view_and_installation_after_certification(self):
        view = SimpleNamespace(**self.values); self.views.certify(view)
        view.source_json = 'changed'
        with self.assertRaisesRegex(ValueError, 'changed'): self.views.resolve(view)
        view.source_json = self.values['source_json']; self.record.plans_json = 'changed'
        with self.assertRaisesRegex(ValueError, 'changed'): self.views.resolve(view)

    def test_no_action_through_denied_boundary(self):
        with self.assertRaises(PermissionError): denied()


if __name__ == '__main__': unittest.main()
