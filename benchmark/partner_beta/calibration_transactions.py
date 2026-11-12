"""Narrow transaction binding correction; no activation, resolver or sender.

The failed calibration_native generation stays byte-identical. A future source-
bound installation must explicitly include this correction; its existence does
not authorize another run or make the recorded attempt eligible to resume.
"""
from contextlib import contextmanager, ExitStack
from threading import get_ident
from unittest.mock import patch

from . import calibration_native as native


@contextmanager
def bind_writer(scope):
    """Use only the actual operator's latched store in its original transaction.

    Leaves budget/history/identity predicates unchanged and also checks the real
    SQLite connection's transaction state. No caller-supplied store is accepted.
    """
    n=native;op=n.op
    n.p.require(n._scope is scope and scope['store'].record is scope['record'],
                'Exact installed calibration scope required')
    preparation=scope['store'];record=scope['record'];thread=get_ident()
    original_init=op.Runtime.__init__;original_transaction=op.JoinedStore.transaction
    original_guard=n.epoch.guard
    latched=None;active=None

    def check(store, *, registered=True):
        n.p.require(latched is not None and get_ident()==thread and n._scope is scope and
            scope['record'] is record and op._MUTEX.locked(), 'No authoritative writer binding')
        runtime,entry,transport,writer,catalogue,path,lock,directory,authority=latched
        n.p.require(store is writer and type(store) is op.JoinedStore and runtime.store is writer and
            runtime.entry is entry and entry.record is record and entry.uid==n.UID and entry.consumed and
            runtime.transport is transport and store.record is record and store.catalogue is catalogue and
            catalogue.get(record.project_id) is record and store.store is store and store.key==record.project_id and
            store.path==path==record.root/n.c.OWNED and store.lock_path==lock==record.root/n.c.LOCK and
            store.directory==directory==path.parent and store.authority is authority,
            'Authoritative writer/store identity changed')
        if registered:n.p.require(op._RUNNING.get(n.UID) is runtime,'Writer runtime changed')
        op.bound_authority(entry,transport)
        store.guard()  # Existing ownership, inode, source and catalogue checks.

    def init(runtime,entry,store,transport=None):
        nonlocal latched
        original_init(runtime,entry,store,transport)
        if entry.uid!=n.UID:return
        n.p.require(latched is None and entry.record is record and store is not preparation and
                    type(store) is op.JoinedStore and transport is not None,
                    'Only one actual operator-created writer can bind')
        latched=(runtime,entry,transport,store,store.catalogue,store.path,store.lock_path,
                 store.directory,store.authority)
        check(store,registered=False)

    @contextmanager
    def transaction(store):
        nonlocal active
        check(store)
        n.p.require(active is None and scope['store'] is preparation and not store._transaction_open,
                    'Nested or changed transaction binding')
        with original_transaction(store) as db:
            n.p.require(db.in_transaction and store._transaction_open,'Original owned transaction did not open')
            active=(store,db);scope['store']=store
            try:
                yield db
                check(store)
                n.p.require(active==(store,db) and scope['store'] is store and db.in_transaction,
                            'Transaction binding changed before commit')
            finally:
                scope['store']=preparation;active=None

    def guard(r,snapshot,plan,at,*,reserve=0):
        if not n.selected(plan):return original_guard(r,snapshot,plan,at,reserve=reserve)
        n.p.require(active is not None,'Calibration guard requires authoritative owned transaction')
        store,db=active;check(store)
        n.p.require(r is record and scope['store'] is store and store._transaction_open and db.in_transaction,
                    'Calibration guard is outside the authoritative owned transaction')
        return original_guard(r,snapshot,plan,at,reserve=reserve)

    with ExitStack() as stack:
        stack.enter_context(patch.object(op.Runtime,'__init__',init))
        stack.enter_context(patch.object(op.JoinedStore,'transaction',transaction))
        stack.enter_context(patch.object(n.epoch,'guard',guard))
        try:yield
        finally:
            n.p.require(active is None and scope['store'] is preparation,
                        'Transaction still active on binding exit')
