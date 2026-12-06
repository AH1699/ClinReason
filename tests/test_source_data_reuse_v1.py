"""Finite source/request boundary checks; no HTTP, supplier or actual store."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
import sqlite3
import unittest

from tests.test_account_bound_experiment_v1 import Environment, op, c, x, foundation

RESULTS = {}


def installed(e, *, reuse=True, status='accepted', bind_policy=True,
              collision=None, baseline_is_historical=False):
    """Test-only independent installation in an existing private fixture root.

    Never edits real history. Both original request identities and the source
    acceptance record remain independently pinned in the isolated evidence.
    """
    plan=e.plan; experiment=plan['experiment']; m=plan['manifest']
    meta=c._load(e.record.metadata_json); history=meta['history']
    saved=json.loads((e.root/experiment['source']['path']).read_text())
    saved['status']=status
    if baseline_is_historical:
        saved['original_identity']['payload']=deepcopy(experiment['slots'][0]['context']['payload'])
    original=x.original_identity(saved,meta['model_aliases'],domain=e.record.domain)
    path='data/audit/source-data-acceptance.json'
    foundation._write(e.root/path,saved)
    experiment['source'].update(path=path,sha256=op.p.sha(saved),original_logical=original['logical'],
                                original_payload=original['payload'],historical_semantic=original['semantic'])
    if reuse: experiment['source_reuse_policy']=x.SOURCE_DATA_POLICY
    fields=('study_id','source','settings','arms','slot_schedule','account_sha256','model_identities',
            'maximum_usd','expires_at','data_scope')
    if reuse and bind_policy: fields+=('source_reuse_policy',)
    experiment['authorization']={k:deepcopy(experiment[k]) for k in fields}
    authority='data/audit/source-data-authorization.json'
    foundation._write(e.root/authority,experiment['authorization'])
    experiment['authority_source']={'path':authority,'sha256':op.p.sha(experiment['authorization'])}
    experiment['grant_sha256']=op.p.sha({k:v for k,v in experiment.items() if k!='grant_sha256'})
    for slot,row in zip(experiment['slots'],m['rows']):
        row['id']='experiment__'+experiment['grant_sha256']+'__'+slot['slot_id']
    m['measurement_sha256']=op.p.sha(experiment)
    for kind in ('logical','payload','semantic'):
        history['blocked_'+kind].append(original[kind])
    if collision:
        row=m['rows'][0]
        value={'logical':c.policy.logical_id(row['id']),
               'payload':op.p.sha(x.context(plan,row)['payload']),
               'semantic':c.semantic_id(plan,row)}[collision]
        history['blocked_'+collision].append(value)
    proof='data/audit/source-data-exclusions.json'
    foundation._write(e.root/proof,{k:deepcopy(history[k]) for k in
        ('complete','blocked_logical','blocked_payload','blocked_semantic')})
    history['sources_sha256'][proof]=op.p.digest(e.root/proof)
    plan['history_sha256']=op.p.sha(history)
    plan['binding']['manifest_sha256']=op.p.sha(m)
    meta['experimental_grants']={experiment['grant_sha256']:
        {k:v for k,v in experiment.items() if k!='grant_sha256'}}
    e.record=replace(e.record,plans_json=op.p.encoded({e.uid:plan}),metadata_json=op.p.encoded(meta))
    with sqlite3.connect(e.root/c.OWNED) as db:
        db.execute('UPDATE meta SET value=? WHERE key=?',(e.record.metadata_json,'project'))
    c._ISOLATED_INSTALLATIONS[e.project]=e.record
    e.entry.record=e.record
    return e


class SourceDataTests(unittest.TestCase):
    def setUp(self): self.envs=[]
    def env(self,name,**kwargs):
        e=Environment('source-data-'+self._testMethodName+'-'+name)
        self.envs.append(e)
        return installed(e,**kwargs)
    def tearDown(self):
        RESULTS[self._testMethodName]={'isolated_roots':[str(e.root) for e in self.envs],
            'inert_http_calls':sum(e.http_calls for e in self.envs),
            'inert_supplier_calls':sum(e.supplier_calls for e in self.envs)}
        for e in self.envs: e.close()
    def test_01_explicit_source_reuse_preserves_history_and_consumption(self):
        e=self.env('accepted'); history=deepcopy(c._history(e.record))
        source=e.plan['experiment']['source']; row=e.plan['manifest']['rows'][0]
        self.assertTrue(x.source_data_reuse(e.plan))
        self.assertIn(source['original_logical'],history['blocked_logical'])
        self.assertIn(source['original_payload'],history['blocked_payload'])
        self.assertIn(source['historical_semantic'],history['blocked_semantic'])
        self.assertNotIn(op.p.sha(x.context(e.plan,row)['payload']),history['blocked_payload'])
        s,u=e.start(); request=s.claim(u,*e.args()); before=s.snapshot()
        with self.assertRaisesRegex(ValueError,'^Consumed operation identity; no replay$'):
            s.claim(u,*e.args())
        self.assertEqual(s.snapshot(),before)
        self.assertEqual(c._history(e.record),history)
        self.assertEqual(len(before['tables']['requests']),1)
        self.assertEqual(before['tables']['requests'][request.request_id]['state'],'reserved')
        self.assertEqual(before['accounting']['outer_usd'],'2.000000')
        self.assertTrue(before['accounting']['original_five_dollar_reservation_retained'])
    def test_02_default_uncertain_source_and_unbound_policy_deny(self):
        e=self.env('default',reuse=False);s,u=e.start()
        with self.assertRaisesRegex(ValueError,'^Historical completed/uncertain semantic source blocked$'):
            s.claim(u,*e.args())
        self.assertEqual(s.snapshot()['tables']['requests'],{})
        for status in ('unknown','rejected'):
            e=self.env(status,status=status)
            with self.assertRaisesRegex(ValueError,'^Accepted development answer/packet provenance changed$'):
                e.start()
        e=self.env('unbound',bind_policy=False)
        with self.assertRaisesRegex(ValueError,'^Authorization must bind substantive study scope$'):
            e.start()
    def test_03_new_request_logical_payload_semantic_collisions_deny(self):
        for kind in ('logical','payload','semantic'):
            e=self.env(kind,collision=kind);s,u=e.start();before=s.snapshot()
            with self.assertRaisesRegex(ValueError,'^Consumed/uncertain semantic identity or canonical payload; no duplicate$'):
                s.claim(u,*e.args())
            self.assertEqual(s.snapshot(),before)
            self.assertEqual(before['tables']['requests'],{})
    def test_04_baseline_wire_collision_provenance_and_discovery(self):
        e=self.env('same-wire',baseline_is_historical=True);s,u=e.start()
        self.assertEqual(e.plan['experiment']['source']['original_payload'],op.p.sha(e.args()[1]['payload']))
        before=s.snapshot()
        with self.assertRaisesRegex(ValueError,'^Consumed/uncertain semantic identity or canonical payload; no duplicate$'):
            s.claim(u,*e.args())
        self.assertEqual(s.snapshot(),before)
        e=self.env('source-drift')
        path=e.root/e.plan['experiment']['source']['path'];saved=json.loads(path.read_text())
        saved['status']='unknown';path.write_text(op.p.encoded(saved))
        with self.assertRaisesRegex(ValueError,'^Accepted development answer/packet provenance changed$'):
            e.start()
        from scripts.beta_status_v1 import status
        report=status()
        self.assertEqual(report['domains']['saved_measured']['unavailable_update']['criterion_positions'],3)
