"""Read-only identity adapter for the preserved source-fidelity archive.

The sealed live reader's failure remains reproducible. This adapter certifies
only the view created by the existing authenticated archive loader; it cannot
create a writer, read credentials, send, resume, or rewrite the old analysis.
"""
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from . import source_fidelity_live as live

VERSION = 'source-fidelity-read-only-closeout-v1'
SELF = 'benchmark/partner_beta/source_fidelity_closed.py'
FIELDS = ('root', 'owner', 'project_id', 'metadata_json', 'plans_json', 'source_json')


def denied(*args, **kwargs):
    raise PermissionError('Saved-data reader: writer, provider and credentials denied')


class _Views:
    def __init__(self, record):
        self.record = record
        self.expected = {key: getattr(record, key) for key in FIELDS}
        self.allowed = []

    def certify(self, view):
        live.p.require(type(view) is SimpleNamespace and vars(view) == self.expected,
                       'Archive view differs from authenticated installation')
        self.allowed.append(view)

    def resolve(self, view):
        live.p.require(any(view is item for item in self.allowed) and
                       type(view) is SimpleNamespace and vars(view) == self.expected and
                       all(getattr(self.record, key) == value for key, value in self.expected.items()),
                       'Uncertified or changed archive view')
        return self.record


def replay():
    folder = live.op.BASE / live.UID
    registration = live.p.read(folder / 'registration.json')
    plan = registration['plan']
    # No synthesis of a missing historical analysis.json, and no replacement of
    # its failed reader. Existing closed-origin and artifact checks stay intact.
    before = live.p.digest(live.p.ROOT / live.c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection',
                     'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=denied))
        for obj, name in ((live, 'activate'), (live.op, 'run'),
                          (live.op.JoinedStore, '__init__'), (live.c.OwnedCoordinator, '_write')):
            stack.enter_context(patch.object(obj, name, side_effect=denied))
        with live.installed(plan, replay=True) as scope, live.production_entry(scope, consumed=True):
            live.p.require(not scope['live'] and scope['store'] is None and
                           not live.op._RUNNING and not live.op._MUTEX.locked(),
                           'Read-only closed scope required')
            reference = live.archive.reference(live.UID)
            views = _Views(scope['record'])
            constructor = live.archive._ArchivedCoordinator.__init__

            def init(view, ref, saved):
                live.p.require(type(view) is live.archive._ArchivedCoordinator and
                               ref == reference and saved == registration,
                               'Only the original authenticated archive view')
                constructor(view, ref, saved)
                views.certify(view.record)

            def bound(record, supplied_plan):
                # The existing strict plan-membership and historical allowance
                # checks still run, with the exact authenticated installation.
                return live.bound(views.resolve(record), supplied_plan)

            with patch.object(live.archive._ArchivedCoordinator, '__init__', init), \
                 patch.object(live.epoch, 'bound', bound):
                result = live.report(live.UID)
            live.p.require(len(views.allowed) == 1, 'Exactly one authenticated archived projection')
    live.p.require(live.p.digest(live.p.ROOT / live.c.OWNED) == before,
                   'Read-only closeout changed actual ledger')
    return {'version': VERSION, 'reader_source_sha256': live.p.digest(live.p.ROOT / SELF),
            'sealed_reader_failure_preserved': True, 'archive_rewritten': False,
            'paid_calls': 0, 'new_reservations_usd': '0.000000',
            'ledger_sha256_before_after': before, 'report': result}


if __name__ == '__main__':
    import json
    print(json.dumps(replay(), ensure_ascii=False, sort_keys=True))
