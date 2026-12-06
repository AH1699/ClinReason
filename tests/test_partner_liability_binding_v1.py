"""Memory-only liability mutation tests; no real ledger/credential writes."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import socket
import sqlite3
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import partner_liability_binding_v1 as b
from benchmark.partner_beta import gated_policy_v1 as gated
from benchmark.partner_beta import gated_controller_v3 as controller


NOW=datetime(2026,11,7,2,0,tzinfo=timezone.utc)


class MemoryEvidence:
    def __init__(self, data, inventory):
        self.data=deepcopy(data);self.inventory=tuple(inventory);self.hook=None;self.calls={}
    def read(self,rel):
        self.calls[rel]=self.calls.get(rel,0)+1
        if self.hook:self.hook(self,rel,self.calls[rel])
        if rel not in self.data:raise b.LiabilityError('Missing fixture evidence')
        return self.data[rel]
    def ledgers(self): return self.inventory


class LiabilityBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disk=b.DiskEvidence();policy_raw=disk.read(b.POLICY)
        policy=json.loads(policy_raw[0]);cls.saved={b.POLICY:policy_raw}
        cls.saved.update({rel:disk.read(rel) for rel in policy['evidence_sha256']})
        cls.inventory=disk.ledgers()

    def setUp(self):
        self.reader=MemoryEvidence(self.saved,self.inventory)
        for obj,name in ((socket,'socket'),(sqlite3,'connect')):
            guard=patch.object(obj,name,side_effect=AssertionError('No network or database connections'))
            guard.start();self.addCleanup(guard.stop)
        guard=patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials'))
        guard.start();self.addCleanup(guard.stop)

    def binding(self):return b.inspect(self.reader,NOW)

    def test_derives_both_deltas_once(self):
        x=b.collect(self.reader)['liabilities']
        self.assertEqual([c['exposure_usd'] for c in x['components']],['28.708905','0.015304','0.099049'])
        self.assertEqual(x['estimated_reserved_usd'],'28.823258')
        self.assertEqual(x['available_usd'],'21.176742')
        self.assertEqual(x['historical_holds_usd'],'23.000000')
        self.assertEqual(x['known_dispatch_identity_count'],243)
        self.assertTrue(x['original_5_hold_preserved'])
        self.assertFalse(x['invoice_claim']);self.assertFalse(x['billing_export_required'])

    def test_no_evergreen_current_amount_in_implementation(self):
        source=(b.ROOT/'benchmark/partner_beta/partner_liability_binding_v1.py').read_text()
        for value in ('28.708905','28.823258','21.176742'):
            self.assertNotIn(value,source)

    def test_fresh_binding_is_only_inspection(self):
        x=b.verify_binding(self.binding(),'28.823258',reader=self.reader,now=NOW)
        self.assertTrue(x['liabilities_verified']);self.assertFalse(x['production_authorized'])
        self.assertTrue(x['not_a_spend_permit']);self.assertEqual(x['reservation_created_usd'],'0.000000')

    def test_stale_fixture_base_rejected(self):
        with self.assertRaisesRegex(b.LiabilityError,'Stale fixture'):
            b.verify_binding(self.binding(),'28.708905',reader=self.reader,now=NOW)

    def test_each_missing_evidence_file_rejected(self):
        for rel in self.saved:
            r=MemoryEvidence(self.saved,self.inventory);r.data.pop(rel)
            with self.subTest(path=rel),self.assertRaises(b.LiabilityError):b.collect(r)

    def test_each_tampered_evidence_file_rejected(self):
        for rel in self.saved:
            r=MemoryEvidence(self.saved,self.inventory);raw,mark=r.data[rel];r.data[rel]=(raw+b' ',mark)
            with self.subTest(path=rel),self.assertRaises(b.LiabilityError):b.collect(r)

    def test_new_missing_or_sidecar_ledger_rejected(self):
        for inventory in (self.inventory[:-1], tuple(sorted((*self.inventory,'work/new/exposure.sqlite'))),
                          tuple(sorted((*self.inventory,'work/finer-representation-v2/exposure.sqlite-wal')))):
            self.reader.inventory=inventory
            with self.assertRaisesRegex(b.LiabilityError,'ledger'):b.collect(self.reader)

    def test_concurrent_metadata_change_between_snapshots_rejected(self):
        target=b.OVERLAYS[1][1]
        def hook(reader,rel,n):
            if rel==target and n==2:
                raw,mark=reader.data[rel];reader.data[rel]=(raw,(*mark[:-1],mark[-1]+1))
        self.reader.hook=hook
        with self.assertRaisesRegex(b.LiabilityError,'Concurrent'):b.collect(self.reader)

    def test_concurrent_content_change_rejected(self):
        target=b.OVERLAYS[1][1]
        def hook(reader,rel,n):
            if rel==target and n==2:
                raw,mark=reader.data[rel];reader.data[rel]=(raw+b' ',mark)
        self.reader.hook=hook
        with self.assertRaises(b.LiabilityError):b.collect(self.reader)

    def test_inventory_changed_during_read_rejected(self):
        def hook(reader,rel,n):
            if rel==b.BASE_TERMINAL:reader.inventory=tuple(sorted((*self.inventory,'work/new.sqlite')))
        self.reader.hook=hook
        with self.assertRaisesRegex(b.LiabilityError,'Concurrent'):b.collect(self.reader)

    def test_change_after_inspection_before_verification_rejected(self):
        token=self.binding();target=b.OVERLAYS[1][1]
        raw,mark=self.reader.data[target];self.reader.data[target]=(raw,(*mark[:-1],mark[-1]+1))
        with self.assertRaisesRegex(b.LiabilityError,'changed after'):b.verify_binding(token,'28.823258',reader=self.reader,now=NOW)

    def test_stale_future_and_wrong_duration_binding_rejected(self):
        token=self.binding()
        for when in (NOW-timedelta(seconds=1),NOW+timedelta(seconds=300),NOW+timedelta(days=1)):
            with self.assertRaises(b.LiabilityError):b.verify_binding(token,'28.823258',reader=self.reader,now=when)
        token['expires_at']=(NOW+timedelta(days=10)).isoformat()
        token['integrity_sha256']=b.p.sha({k:v for k,v in token.items() if k!='integrity_sha256'})
        with self.assertRaises(b.LiabilityError):b.verify_binding(token,'28.823258',reader=self.reader,now=NOW)

    def test_tampered_binding_with_or_without_rehashed_checksum_rejected(self):
        for rehash in (False,True):
            token=self.binding();token['inspection']['liabilities']['estimated_reserved_usd']='1.000000'
            if rehash:token['integrity_sha256']=b.p.sha({k:v for k,v in token.items() if k!='integrity_sha256'})
            with self.assertRaises(b.LiabilityError):b.verify_binding(token,'1.000000',reader=self.reader,now=NOW)

    def test_cap_arithmetic_is_conservative_and_creates_no_reserve(self):
        token=self.binding()
        result=b.verify_binding(token,'28.823258','21.176742',reader=self.reader,now=NOW)
        self.assertEqual(result['reservation_created_usd'],'0.000000')
        with self.assertRaisesRegex(b.LiabilityError,'exceed'):
            b.verify_binding(token,'28.823258','21.176743',reader=self.reader,now=NOW)
        for bad in (True,1,1.0,'-1.000000','NaN','1','1.0000001'):
            with self.assertRaises(b.LiabilityError):b.verify_binding(token,'28.823258',bad,reader=self.reader,now=NOW)

    def test_chain_mismatch_unclosed_duplicate_or_malformed_delta_rejected(self):
        policy,data,_,_=b._snapshot(self.reader)
        for kind in ('base','closed','fixture','delta','boolean_delta','duplicate','holds','unknown'):
            copied=deepcopy(data);run=copied[b.OVERLAYS[1][1]]
            if kind=='base':run['unit']['baseline_usd']='28.708905'
            if kind=='closed':run['unit']['closed']=False
            if kind=='fixture':run['unit']['fixture']=True
            if kind=='delta':run['requests'][0]['exposure']+=1
            if kind=='boolean_delta':run['requests'][0]['exposure']=True
            if kind=='duplicate':run['requests'][0]['id']=copied[b.OVERLAYS[0][1]]['requests'][0]['id']
            if kind=='holds':run['historical_holds_usd']='18.000000'
            if kind=='unknown':run['requests'][0]['state']='uncertain'
            with self.subTest(kind=kind),self.assertRaises(b.LiabilityError):b._derive(policy,copied)

    def test_dispatch_denies_before_read_credentials_reservation_callbacks(self):
        callback=Mock(side_effect=AssertionError('Should never run'))
        with patch.object(b,'collect',side_effect=AssertionError('No admission reads')):
            for fn in (b.admit,b.dispatch):
                with self.assertRaises(PermissionError):fn(credentials=callback,reserve=callback,dispatch=callback)
        callback.assert_not_called()

    def test_original_production_gate_and_fixture_base_unchanged(self):
        self.assertFalse(gated.PRODUCTION_INTENTS);self.assertFalse(controller.SECURE_CREDENTIAL_PROVIDERS)
        self.assertFalse(gated.PRODUCTION_LEDGER.exists())
        self.assertEqual(gated.BASE,28708905)  # Frozen controller uses integer micro-USD.

    def test_inventory_includes_ignored_legacy_database_without_adding_cost(self):
        x=b.collect(self.reader)
        self.assertEqual(x['ledger_files_guarded'],18)
        self.assertIn('work/benchmark.sqlite3',self.inventory)
        self.assertEqual(len(x['liabilities']['components']),3)

    def test_disk_evidence_rejects_secret_and_escape_paths(self):
        for rel in ('.env.local','../.env.local','/tmp/unknown'):
            with self.assertRaises(b.LiabilityError):b.DiskEvidence().read(rel)


if __name__ == '__main__':unittest.main()
