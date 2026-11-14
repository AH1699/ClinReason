"""Temporary-copy producer check with exactly one inert fixture handle.

The real archive producer predicate still runs. Only its expected root and
trusted installation lookup are relocated. All historical supplier handles
remain denied; the one new handle returns a fixed non-secret fixture value.
"""
from contextlib import contextmanager
from pathlib import Path
import tempfile
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from benchmark.partner_beta import record_completeness_live as b


def inert_supplier(profile):
    b.p.require(profile == b.s.profile(b._scope['plan']['manifest'], b.rows()[0]),
                'Exact inert fixture profile required')
    return 'INERT-TEST-ONLY'


@contextmanager
def archive_copy(scope, entry):
    record = scope['record']; key = (record.project_id, b.UID)
    b.p.require(scope['copy_test'] and record is entry.record, 'Only current temporary copy')
    transport = b.op._PRODUCTION_TRANSPORTS[key]
    handle_name = scope['plan']['accounts']['review_google']['supplier_handle']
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
            b.op._PRODUCTION_TRANSPORTS.get(key) is transport and
            handle_name in record.handles and all(
                handle is (inert_supplier if name == handle_name else b.denied)
                for name, handle in record.handles.items()) and
            registration['run_id'] == b.UID and registration['domain'] == 'real-project',
            'Exact isolated producer with one inert supplier only')
        return relocated(registration)
    with patch.object(b.archive, 'producer_domain', verify):
        yield
