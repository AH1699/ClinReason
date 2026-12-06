"""Offline bridge to the unchanged accounting checker; no authority or hooks.

Accounting values must still be supplied by an authoritative current evaluator.
This bridge neither derives nor certifies them. It preserves parent rows and
passes the same complete tables to the original checker without journal replay.
"""
from copy import deepcopy
from . import transaction_delta_view as view


def _plain(value):
    from collections.abc import Mapping
    if isinstance(value, Mapping):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [_plain(v) for v in value]
    return deepcopy(value)


class OfflineAccountingInput:
    """Decode immutable parent table JSON once; never register a native writer."""
    def __init__(self, checkpoint):
        view.cp.native.p.require(type(checkpoint) is view.cp.ParentProjection, 'Exact parent projection required')
        self._checkpoint = checkpoint
        self._parent = {table: {key: view.cp.native.strict_json(raw,64*1024*1024)
                               for key,raw in rows} for table,rows in checkpoint.rows}

    def snapshot(self, delta, *, current_accounting):
        view.cp.native.p.require(type(delta) is view.Delta and delta.parent is self._checkpoint,
                                'Foreign parent/delta accounting input')
        view.cp.native.p.require(type(current_accounting) is dict, 'Original current accounting required')
        bank={table:dict(rows) for table,rows in self._parent.items()}
        for table,rows in delta.rows.items():
            for key,value in rows.items():
                view.cp.native.p.require(key not in bank[table], 'Cannot overwrite inherited accounting row')
                bank[table][key]=_plain(value)
        result={'tables':bank,'accounting':deepcopy(current_accounting)}
        # Caller mutations must not corrupt a cached parent's subsequent use.
        return deepcopy(result)
