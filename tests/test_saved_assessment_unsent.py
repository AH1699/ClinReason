"""Targeted read-only eligibility checks, not admission or transport proof."""
from copy import deepcopy
import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_unsent as scan


class UnsentSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proposal = json.loads((scan.ROOT/scan.PROPOSAL).read_text())
        snapshot = scan.ROOT/'data/fixtures/saved_outcome_ack_real_v1/after_acknowledgement.sqlite'
        with sqlite3.connect(snapshot.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            cls.unit = json.loads(db.execute('SELECT data FROM units WHERE id=?', (scan.UID,)).fetchone()[0])
            cls.requests = [json.loads(v) for v, in db.execute('SELECT data FROM requests')]
            cls.operations = [json.loads(v) for v, in db.execute('SELECT data FROM operations')]
            cls.history = json.loads(db.execute("SELECT value FROM meta WHERE key='project'").fetchone()[0])['history']
        cls.events = [json.loads(x) for x in (scan.ROOT/scan.EVENTS).read_text().splitlines()]

    def inputs(self):
        return deepcopy((self.proposal, self.unit, self.requests, self.operations, self.history, self.events))

    def test_exact_remaining_order_and_original_unit_independent_ids(self):
        args = self.inputs(); before = deepcopy(args); rows = scan.select(*args)
        self.assertEqual([r['original_slot'] for r in rows], list(range(1,14)))
        self.assertEqual(len({r['request_id'] for r in rows}),13)
        self.assertEqual(rows[0]['reviewer'],'minimax::MiniMax-M3')
        self.assertEqual(sum(r['reviewer']=='google::gemini-3.8-flash' for r in rows),6)
        self.assertEqual(sum(r['reviewer']=='minimax::MiniMax-M3' for r in rows),7)
        self.assertNotIn(scan.identities(self.proposal['rows'][0])['request_id'],{r['request_id'] for r in rows})
        self.assertEqual(args,before)

    def test_accepted_or_uncertain_new_claim_changes_the_fixed_unsent_set(self):
        for state in ('reserved','dispatched','sent','accepted','rejected','unknown'):
            args = self.inputs(); claim = deepcopy(next(x for x in args[2] if x['unit']==scan.UID))
            claim.update(slot=1,state=state);args[2].append(claim)
            with self.subTest(state=state),self.assertRaisesRegex(ValueError,'Changed or uncertain'):
                scan.select(*args)

    def test_foreign_unit_collision_blocks_each_identity_dimension(self):
        for field,key in (('logical','logical'),('semantic','semantic'),('payload_sha256','payload_sha256')):
            args=self.inputs();foreign=deepcopy(args[2][0]);foreign['unit']='another-unit'
            foreign[field]=scan.identities(self.proposal['rows'][1])[key];args[2].append(foreign)
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'no resend'):
                scan.select(*args)

    def test_historical_exclusion_is_not_removed_for_an_unsent_claim(self):
        for kind,key in (('logical','logical'),('semantic','semantic'),('payload','payload_sha256')):
            args=self.inputs();args[4]['blocked_'+kind].append(scan.identities(self.proposal['rows'][1])[key])
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'no resend'):
                scan.select(*args)

    def test_unclaimed_wire_or_pending_ack_is_not_assumed_unsent(self):
        args=self.inputs();event=deepcopy(args[5][-1]);event['body']['request_id']=scan.identities(self.proposal['rows'][1])['request_id'];args[5].append(event)
        with self.assertRaisesRegex(ValueError,'Unexpected exchange'):scan.select(*args)
        args=self.inputs();args[3][0]['state']='pending_ack'
        with self.assertRaisesRegex(ValueError,'Unresolved operation'):scan.select(*args)

    def test_payload_order_and_parent_hold_cannot_change(self):
        for mode in ('payload','order','release','close'):
            args=self.inputs()
            if mode=='payload':args[0]['rows'][1]['request']['body']['model']='different-model'
            if mode=='order':args[0]['rows'][1],args[0]['rows'][2]=args[0]['rows'][2],args[0]['rows'][1]
            if mode=='release':args[1]['reserve']=1
            if mode=='close':args[1]['state']='closed'
            with self.subTest(mode=mode),self.assertRaises(ValueError):scan.select(*args)

    def test_selection_needs_no_provider_key_connection_or_write(self):
        with patch('socket.socket',side_effect=AssertionError('No provider')), \
             patch('sqlite3.connect',side_effect=AssertionError('Pure selector')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            self.assertEqual(len(scan.select(*self.inputs())),13)


if __name__ == '__main__':
    unittest.main()
