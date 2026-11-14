"""Temporary-copy producer check; exactly two inert handles, no real keys."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_live as b


def inert_supplier(profile):
    b.p.require(any(profile == b.s.profile(b._scope['plan']['manifest'], row)
                    for row in b.rows()[:2]), 'Exact inert reviewer profile required')
    return 'INERT-TEST-ONLY'


@contextmanager
def archive_copy(scope, entry):
    record = scope['record']; key = (record.project_id, b.UID)
    b.p.require(scope['copy_test'] and record is entry.record, 'Only current temporary copy')
    transport = b.op._PRODUCTION_TRANSPORTS[key]
    names = {v['supplier_handle'] for v in scope['plan']['accounts'].values()}
    original = b.archive.producer_domain
    owned_view = SimpleNamespace(**{**vars(b.c), '_APPLICATION_INSTALLATIONS':
                                    MappingProxyType({record.project_id: record})})
    operator_view = SimpleNamespace(**{**vars(b.op), 'owned': owned_view})
    policy_view = SimpleNamespace(**{**vars(b.p), 'ROOT': record.root})
    relocated = FunctionType(original.__code__, {**original.__globals__,
        'owned': owned_view, 'op': operator_view, 'p': policy_view}, original.__name__)

    def verify(registration):
        b.p.require(record.root == record.root.resolve() and
            record.root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and
            not record.root.is_relative_to(b.p.ROOT) and
            b.c._ISOLATED_INSTALLATIONS.get(record.project_id) is record and
            b.op._PRODUCTION_OPERATORS.get(key) is entry and entry.record is record and
            b.op._PRODUCTION_TRANSPORTS.get(key) is transport and len(names) == 2 and
            names <= set(record.handles) and all(
                handle is (inert_supplier if name in names else b.denied)
                for name, handle in record.handles.items()) and
            registration['run_id'] == b.UID and registration['domain'] == 'real-project',
            'Exact isolated producer with two inert suppliers only')
        return relocated(registration)
    with patch.object(b.archive, 'producer_domain', verify):
        yield
