"""Focused persisted-production-shaped regression, no real enrollment or calls."""
from copy import deepcopy
import base64
import hashlib
import json
import sqlite3
from datetime import timedelta
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_judge_v2 as v
from tests.saved_judge_fixtures_v1 import RecordingHistory
from tests.saved_judge_v2_fixtures import Harness

RESULTS={}


class SerializationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=v.reconcile();_,cls.plan=v.sealed_inputs()
        cls.reader=RecordingHistory()
        cls.anchor,_=v.prior.history.inspect(cls.reader,v.now)
    @classmethod
    def tearDownClass(cls):assert v.reconcile()==cls.before

    def h(self,plan=None,*,test_only=True):
        h=Harness(self.plan if plan is None else plan,self.reader,test_only=test_only)
        h.__enter__();self.addCleanup(h.__exit__,None,None,None);return h

    def test_production_default_denies_before_any_io(self):
        with patch.object(v,'sealed_inputs',side_effect=AssertionError('No file reads')), \
             patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')), \
             patch.object(v,'secure_credential',side_effect=AssertionError('No credential')):
            with self.assertRaises(PermissionError):v.run_authorized('unregistered')
        self.assertFalse(v.PRODUCTION_ENABLED)
        self.assertIsNone(v.TRUSTED_BINDING)
        self.assertFalse(hasattr(v,'FixtureResolver'))

    def test_reconciled_zero_admission_not_unknown_send(self):
        self.assertEqual(self.before['actual_new_provider_calls'],0)
        self.assertEqual(self.before['budget']['estimated_reserved_total_usd'],'35.923258')
        self.assertEqual(self.before['budget']['remaining_usd'],'14.076742')
        self.assertEqual(len(self.before['actual_ledger_inventory_sha256']),20)
        self.assertFalse(self.before['uncertain_send_to_recover'])

    def test_persisted_plan_and_ready_public_route_preserves_all_twelve_bytes(self):
        # This is the production-shaped registration flag too, not a separate
        # fixture-only runtime. All external seams still remain inert.
        h=self.h(test_only=False);loaded=h.resolver.registration(h.identity)
        self.assertIs(type(h.resolver),v.ProductionResolver)
        self.assertEqual(loaded['plan'],self.plan)
        # Prove the actual on-disk representation would trigger the old defect.
        self.assertTrue(all(v.prior.refs.payload(v.p.ROOT,j['packet'])!=j['payload'] for j in loaded['plan']['requests']))
        original=v.prior.saved.load_saved
        with patch.object(v.prior.saved,'load_saved',wraps=original) as constructor:
            result=h.run();self.assertEqual(constructor.call_count,1)
        self.assertEqual(h.sent,list(range(12)));self.assertEqual(result['terminal_reason'],'all_twelve_completed')
        self.assertEqual(h.wire,[v.p.encoded(j['payload']).encode() for j in self.plan['requests']])
        self.assertEqual([hashlib.sha256(x).hexdigest() for x in h.wire],
                         [x['wire_bytes_sha256'] for x in result['reconstitution']])
        self.assertFalse(result['test_only']);self.assertFalse(result['mechanical_fixture_only'])
        self.assertIsNone(result['actual_provider_calls'])
        self.assertEqual(h.lookups,12)
        for job,row in zip(self.plan['requests'],result['snapshot']['requests']):
            raw=base64.b64decode(row['capture']['raw_base64'],validate=True)
            value,bill,issue=v.prior.decode(self.plan,job,200,raw)
            self.assertIsNone(issue);self.assertEqual((value,bill),(row['value'],row['billing']))
        self.assertEqual(result['snapshot']['estimated_reserved_total_usd'],'37.923258')
        self.assertFalse(result['snapshot']['child_counted_twice'])
        self.assertEqual(result['snapshot']['unit']['registration'],loaded)
        self.assertEqual([x['candidate_source_identities'] for x in result['reconstitution']],
                         [x['candidate_source_identities'] for x in self.plan['requests']])
        before=(h.lookups,len(h.sent))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,len(h.sent)),before)
        RESULTS['persisted_twelve']={'accepted':12,'constructor_calls_per_initialization':1,
            'exact_wire_sha256':[hashlib.sha256(x).hexdigest() for x in h.wire],
            'original_input_sha256':[x['input_bytes_sha256'] for x in result['reconstitution']],
            'mechanical_fixture_only':True,'actual_provider_calls':0,'new_measurements':0,
            'real_production_resolver_loader_runtime_credential_code':True,'persisted_test_flag':False}

    def test_coherently_rebound_input_packet_source_and_order_tamper_rejected(self):
        def mutate(p,kind):
            j=p['requests'][0]
            if kind=='input':j['payload']['input']+=' '
            elif kind=='packet':j['packet']['scoring_stage']='update'
            elif kind=='model':j['payload']['model']='different-model'
            elif kind=='settings':j['payload']['generation_config']['max_output_tokens']=123
            elif kind=='row':j['row']['stage']='update'
            elif kind=='source_ids':j['candidate_source_identities']=['different-source']
            elif kind=='candidate':p['import_snapshot']['candidates'][0]['result']['text']+='changed'
            elif kind=='source_metadata':p['import_snapshot']['source_binding_sha256']='0'*64
            elif kind=='request_order':p['requests'][0],p['requests'][1]=p['requests'][1],p['requests'][0]
            elif kind=='criterion_order':
                # Changing list order is forbidden, unlike restoring JSON map representation.
                def reverse_list(x):
                    if isinstance(x,dict):
                        for value in x.values():
                            if isinstance(value,list) and len(value)>1:value.reverse();return True
                            if reverse_list(value):return True
                    return False
                self.assertTrue(reverse_list(j['packet']))
        for kind in ('input','packet','model','settings','row','source_ids','candidate','source_metadata','request_order','criterion_order'):
            with self.subTest(kind=kind):
                plan=deepcopy(self.plan);mutate(plan,kind)
                with Harness(plan,self.reader) as h:
                    with self.assertRaises(ValueError):h.run()
                    self.assertEqual((h.lookups,h.sent),(0,[]))

    def test_persisted_file_change_rejected_without_credential(self):
        for name in ('plan.json','ready.json'):
            with self.subTest(name=name),Harness(self.plan,self.reader) as h:
                path=h.root/name;path.write_bytes(path.read_bytes()+b' ')
                with self.assertRaises(ValueError):h.run()
                self.assertEqual((h.lookups,h.sent),(0,[]))

    def test_unknown_transport_preserves_full_claim_and_no_replay(self):
        h=self.h();h.fail[0]='request';result=h.run();row=h.rows()[0]
        self.assertEqual(h.sent,[0]);self.assertEqual(row['state'],'unknown')
        self.assertEqual(row['exposure'],v.prior.ticks(self.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')
        before=(h.lookups,len(h.sent))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,len(h.sent)),before)

    def test_current_unknown_identity_and_history_drift_still_excluded(self):
        anchor=deepcopy(self.anchor)
        anchor['identity_tokens'].append(v.p.sha(self.plan['requests'][0]['prospective_request_id']))
        with self.assertRaises(ValueError):v.prior.history.check_jobs(anchor,self.plan['requests'])
        h=self.h();h.after_constructor=lambda:setattr(h.reader,'bad',v.prior.history.PRIOR)
        result=h.run();self.assertEqual(h.sent,[])
        self.assertEqual(h.rows()[0]['state'],'unknown');self.assertEqual(result['snapshot']['dispatches'],1)

    def test_unknown_usage_retained_without_invented_score(self):
        h=self.h();h.fail[0]='usage';h.run();row=h.rows()[0]
        self.assertEqual(row['state'],'rejected');self.assertIsNone(row['billing'])
        self.assertEqual(row['exposure'],v.prior.ticks(self.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        self.assertEqual(h.sent,[0])

    def test_credential_identity_tamper_stops_before_lowest_read(self):
        h=self.h();h.credential_path.write_bytes(b'changed-fictional-placeholder')
        result=h.run()
        self.assertEqual((h.lookups,h.sent),(0,[]))
        self.assertEqual(h.rows()[0]['state'],'not_sent')
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')

    def test_untrusted_account_storage_or_authority_metadata_rejected(self):
        for field in ('account','storage','authorization'):
            with self.subTest(field=field),Harness(self.plan,self.reader) as h:
                if field=='account':h.binding[field]['model']='wrong-model'
                elif field=='storage':h.binding[field]['directory']=str(h.root/'different')
                else:h.binding[field]['max_calls']=13
                with self.assertRaises(ValueError):h.run()
                self.assertEqual((h.lookups,h.sent),(0,[]))

    def test_production_path_deadline_room_stops_before_claim(self):
        h=self.h();h.time+=timedelta(seconds=3300)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,h.sent),(0,[]))
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_production_path_current_added_ledger_blocks_before_claim(self):
        h=self.h();h.reader.extra=('work/unexpected.sqlite',)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((h.lookups,h.sent),(0,[]))
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_noncanonical_pinned_paths_rejected_before_storage_or_key(self):
        for field in ('ready','plan','directory','lock_path','credential'):
            with self.subTest(field=field),Harness(self.plan,self.reader) as h:
                # Canonical metadata is accepted by the same actual loader first.
                self.assertEqual(h.resolver.registration(h.identity),h.record)
                def alias(name):return str(h.root/'store')+'/../'+name
                if field in ('directory','lock_path'):
                    h.record['storage'][field]=alias('store' if field=='directory' else 'project.lock')
                    h.binding['storage']=deepcopy(h.record['storage'])
                    h.identity=v.p.sha(h.record);h.binding['registration_sha256']=h.identity
                    (h.root/'ready.json').write_text(v.p.encoded({'record':h.record,
                        'plan_file_sha256':v.p.digest(h.root/'plan.json')}))
                    h.binding['ready_sha256']=v.p.digest(h.root/'ready.json')
                elif field in ('ready','plan'):h.binding[field+'_path']=alias(field+'.json')
                else:h.binding['credential_file']['path']=alias('credentials.fixture')
                with self.assertRaises(ValueError):h.run()
                self.assertEqual((h.lookups,h.sent,h.constructed),(0,[],[]))
                self.assertEqual(list(h.directory.iterdir()),[])

    def test_delayed_credential_metadata_rechecks_room_before_lowest_read(self):
        h=self.h();original=v.credential_identity;delays=[]
        def delayed(path):
            value=original(path)
            self.assertEqual(path,h.credential_path)
            h.time+=timedelta(seconds=3300);delays.append(True)
            return value
        with patch.object(v,'credential_identity',side_effect=delayed):result=h.run()
        self.assertEqual(delays,[True])
        self.assertEqual((h.lookups,h.sent,h.constructed),(0,[],[]))
        self.assertEqual(h.rows()[0]['state'],'not_sent')
        self.assertEqual(result['snapshot']['outer_retained_reserve_usd'],'2.000000')


if __name__=='__main__':unittest.main()
