"""Test-only relocation of the ORIGINAL producer predicate, never admission.

Only the trusted installation lookup and expected root are relocated. Every
original metadata/plan/marks/account/transport/source/history comparison runs.
No application global root, actual registry, archive or stored domain changes.
The result is temporary-copy verification, never real-installation acceptance.
"""
from contextlib import contextmanager
from pathlib import Path
import tempfile
from types import FunctionType, MappingProxyType, SimpleNamespace
from unittest.mock import patch

from benchmark.partner_beta import action_observation_binding as b


def producer_for_copy(record, entry, transport):
    original = b.archive.producer_domain
    key = (record.project_id, b.UID)
    # Copies of namespaces are local to this one predicate, not module patches.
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
            all(handle is b.denied for handle in record.handles.values()) and
            registration['run_id'] == b.UID and registration['domain'] == 'real-project',
            'Exact denied-supplier temporary producer only')
        return relocated(registration)
    return verify


@contextmanager
def archive_copy(scope, entry):
    b.p.require(scope['copy_test'] and scope['record'] is entry.record,
                'Only the current temporary-copy fixture')
    key = (entry.record.project_id, b.UID)
    verify = producer_for_copy(entry.record, entry, b.op._PRODUCTION_TRANSPORTS[key])
    with patch.object(b.archive, 'producer_domain', verify):
        yield
