"""Synthetic process/fork regression tests for the prospective writer lease."""
import multiprocessing
from pathlib import Path
import tempfile
import unittest
from .runtime import OfflineRuntime
from .lease import SingleWriterLease
from .test_policy import plan, request


def try_recovery(path, output):
    runtime = OfflineRuntime(path)
    try:
        with runtime.lease():
            output.send(('recovered', runtime.recover_uncertain_intents()))
    except (OSError, ValueError) as error:
        output.send(('blocked', type(error).__name__))
    finally:
        output.close()


def fork_inherited_probe(runtime, output):
    try:
        outcomes = []
        try:
            runtime.recover_uncertain_intents()
            outcomes.append('unsafe_inherited_recovery')
        except ValueError:
            outcomes.append('inherited_blocked')
        try:
            with OfflineRuntime(runtime.path).lease():
                outcomes.append('unsafe_second_writer')
        except (OSError, ValueError):
            outcomes.append('second_writer_blocked')
        output.send(outcomes)
    finally:
        output.close()


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'book.sqlite'; self.plan = plan()
        self.runtime = OfflineRuntime.create(self.path, self.plan,
                    dict(google=0, minimax=0, openrouter=0),
                    dict(google=10_000_000, minimax=10_000_000, openrouter=10_000_000))
        self.req = request(self.plan, 'f0-m0-en')

    def child(self, start, target, *args):
        context = multiprocessing.get_context(start); parent, child = context.Pipe(duplex=False)
        process = context.Process(target=target, args=(*args, child)); process.start(); child.close()
        try:
            self.assertTrue(parent.poll(10), 'Child must report without blocking on the lease')
            result = parent.recv(); process.join(10)
            self.assertEqual(process.exitcode, 0)
            return result
        finally:
            if process.is_alive():
                process.terminate(); process.join(5)
            parent.close()

    def test_mutators_require_held_lease_but_readonly_verification_does_not(self):
        self.assertTrue(self.runtime.verify()['replay_equal'])
        for action in (lambda: self.runtime.claim('f0-m0-en', self.req),
                       self.runtime.recover_uncertain_intents, self.runtime.close):
            with self.assertRaisesRegex(ValueError, 'held writer lease'):
                action()
        self.assertEqual(self.runtime.snapshot()['attempts'], {})
        with self.runtime.lease():
            self.runtime.claim('f0-m0-en', self.req)
            clone = OfflineRuntime(self.path)
            self.assertIsNone(clone.snapshot()['attempts'][self.req['id']]['outcome'])
            with self.assertRaises(ValueError):
                clone.recover_uncertain_intents()
            with self.assertRaises((OSError, ValueError)):
                with clone.lease():
                    self.fail('Second writer admitted')
        with self.assertRaises(ValueError):
            self.runtime.recover_uncertain_intents()
        with OfflineRuntime(self.path).lease() as successor:
            self.assertEqual(successor.recover_uncertain_intents(), [self.req['id']])
            with self.assertRaises(ValueError):
                successor.claim('f0-m0-en', self.req)
        self.assertTrue(self.runtime.verify()['hold_conservation'])

    def test_second_process_cannot_recover_live_writer_and_successor_can(self):
        with self.runtime.lease():
            self.runtime.claim('f0-m0-en', self.req)
            held = self.runtime.report()['held_micro']
            self.assertEqual(self.child('spawn', try_recovery, self.path)[0], 'blocked')
            self.assertIsNone(self.runtime.snapshot()['attempts'][self.req['id']]['outcome'])
        result = self.child('spawn', try_recovery, self.path)
        self.assertEqual(result, ('recovered', [self.req['id']]))
        self.assertEqual(self.runtime.snapshot()['attempts'][self.req['id']]['outcome'], 'unknown')
        self.assertEqual(self.runtime.report()['held_micro'], held)
        self.assertTrue(self.runtime.verify()['hold_conservation'])

    def test_fork_child_never_inherits_authority_or_unlocks_parent(self):
        with self.runtime.lease():
            self.runtime.claim('f0-m0-en', self.req)
            self.assertEqual(self.child('fork', fork_inherited_probe, self.runtime),
                             ['inherited_blocked', 'second_writer_blocked'])
            # A separate process remains excluded after the fork child exits.
            self.assertEqual(self.child('spawn', try_recovery, self.path)[0], 'blocked')
            self.runtime.settle_known(self.req['id'], outcome='accepted', cost_micro=10,
                                      capture_sha256='e'*64, answer_text='Synthetic answer.')
        self.assertTrue(self.runtime.verify()['replay_equal'])

    def test_lease_identity_and_nonreentrant_context_fail_closed(self):
        with self.runtime.lease():
            with self.assertRaises(ValueError):
                with self.runtime.lease():
                    self.fail('Reentrant writer admitted')
        with SingleWriterLease(self.path) as held:
            moved = held.path.with_suffix('.moved')
            held.path.rename(moved); held.path.touch()
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                held.require_held()
        self.assertTrue(self.runtime.verify()['replay_equal'])


if __name__ == '__main__':
    unittest.main()
