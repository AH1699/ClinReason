"""Offline recovery/source/schema tests. Never opens a live ledger for writing."""
from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from benchmark.partner_beta import naturalistic_review_native_v1 as n
from benchmark.partner_beta import naturalistic_review_bridge_v1 as b
from benchmark.partner_beta import naturalistic_unsent_protocol_v2 as recovery
from benchmark.partner_beta import three_to_five_review_bridge_v2 as old_wire
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore

class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=n.read(n.RUN/'MANIFEST.json')['bundles'][0]
        cls.snapshot=n.read(n.WORK/'RECOVERY_SNAPSHOT.json')
        cls.packet=recovery.prepare(cls.bundle,cls.snapshot,[0])
    def test_exact_seven_unsent_positions_exclude_unknown_across_aliases(self):
        p=self.packet;self.assertEqual([r['origin_position'] for r in p['requests']],list(range(1,8)))
        self.assertEqual(p['original_planned_observations'],80);self.assertEqual(p['planned_observations'],70)
        self.assertEqual(p['permanently_missing_from_excluded_review'],10)
        original=self.bundle['requests'][0]
        self.assertNotIn(original['semantic'],[r['canonical_semantic'] for r in p['requests']])
        self.assertFalse(p['ready_for_paid_admission']);self.assertFalse(p['unblock_operation'])
    def test_changed_origin_state_cost_capture_or_existing_recovery_edge_blocks(self):
        ident=self.bundle['requests'][1]['id']
        for key,value in [('state','unknown'),('state','accepted'),('cost',0),('result_hash','x'*64)]:
            bad=deepcopy(self.snapshot);row=next(r for r in bad['tables']['requests'] if r['id']==ident);row[key]=value
            with self.assertRaises(ValueError):recovery.prepare(self.bundle,bad,[0])
        with self.assertRaises(ValueError):recovery.prepare(self.bundle,self.snapshot,[0,1])
        bad=deepcopy(self.snapshot);bad['tables']['units'].append({'id':'other','state':'closed','spec':json.dumps({'recovery_origins':[{'canonical_semantic':self.bundle['requests'][1]['semantic']}]})})
        with self.assertRaises(ValueError):recovery.prepare(self.bundle,bad,[0])
    def test_payloads_anchors_catalogues_and_order_unchanged_except_transport_binding(self):
        for r in self.packet['requests']:
            origin=self.bundle['requests'][r['origin_position']]
            p=deepcopy(r['packet']['payload']);p['review_token']=origin['review_token']
            self.assertEqual(p,origin['packet']['payload']);self.assertEqual(r['packet']['instruction'],origin['packet']['instruction'])
            for field in recovery.FIELDS:self.assertNotEqual(r[field],origin[field])
            self.assertEqual(r['canonical_semantic'],origin['semantic'])
            self.assertEqual(r['origin_identity'],{k:origin[k] for k in recovery.FIELDS})
    def test_native_google_shape_matches_prior_successful_structure(self):
        for r in self.packet['requests']:
            if r['judge']!='google':continue
            expected=old_wire.schema(r['review_token'])
            for x in expected['properties']['examples']['properties'].values():
                x['properties']['evidence_ids']=x['properties'].pop('quotes')
                x['required']=[k for k in x['required'] if k!='quotes']+['evidence_ids']
            expected['properties']['catalogue_sha256']={'type':'string'};expected['required'].append('catalogue_sha256')
            self.assertEqual(r['body']['response_format']['schema'],recovery.native_shape(expected))
            self.assertNotIn('ev-',json.dumps(r['body']['response_format']['schema']))
            self.assertIn('ev-',r['body']['input'])
    def test_valid_ids_still_resolve_and_wrong_or_cross_ids_fail_locally(self):
        for r in self.packet['requests']:
            data=b.software_envelope(r);wire=b.old.usage.original_wire._text(r['provider'],data)
            self.assertEqual(recovery.receipt(r,wire.encode())['state'],'accepted')
            v=json.loads(wire);v['examples']['e0']['evidence_ids']=v['examples']['e1']['evidence_ids']
            with self.assertRaises(ValueError):recovery.receipt(r,b.encoded(v))
            v=json.loads(wire);v['examples']['e0']['evidence_ids']=['unknown']
            with self.assertRaises(ValueError):recovery.receipt(r,b.encoded(v))
    def test_old_token_and_first_request_are_not_repaired(self):
        r=self.packet['requests'][0];origin=self.bundle['requests'][r['origin_position']]
        wire=b.old.usage.original_wire._text(origin['provider'],b.software_envelope(origin))
        with self.assertRaises(ValueError):recovery.receipt(r,wire.encode())
        with self.assertRaises(ValueError):recovery.receipt(self.bundle['requests'][0],b'{}')
    def test_existing_epoch_uncertainty_block_is_not_bypassed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);locks=[p/'a.lock',p/'b.lock']
            for lock in locks:lock.touch()
            authority={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{},'shared_lock_paths':[str(x) for x in locks],'blocked':{f:[] for f in recovery.FIELDS}}
            store=EpochStore(p/'test.sqlite',authority,clock=lambda:1000)
            request={f:n.sha(f) for f in recovery.FIELDS}|{'quote_micro':1000000}
            spec={'unit':'failed','hold_micro':1000000,'maximum_calls':1,'deadline':1100,'evidence_expires_at':1200,'window_seconds':100,'plan_sha256':n.sha('plan'),'requests_sha256':n.sha([request])}
            with store.lease():
                store.create();store.admit(spec,[request]);store.claim('failed');store.settle(request['id'],'unknown',None,n.sha('raw400'),usage_consistent=False)
                before=store.snapshot()
                with self.assertRaisesRegex(ValueError,'Epoch blocked'):store.admit({**spec,'unit':'distinct'},[request])
                self.assertEqual(store.snapshot(),before)
                self.assertEqual(before['new_held_micro'],1000000)
