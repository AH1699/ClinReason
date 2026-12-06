"""Source joins and fail-closed scope compilation; no provider or ledger writes."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from contextlib import ExitStack

from benchmark.partner_beta import semantic_scope_closure_v1 as x


class ClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.forbidden = [cls.stack.enter_context(patch(n,side_effect=AssertionError('Offline only')))
            for n in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting')]
        cls.before = x.p.digest(x.p.ROOT/x.op.owned.OWNED)
        cls.inputs = x.h.public_inputs()
        snap,parent,_ = x.h.prep.parent_snapshot()
        cls.handoff = x.h.assemble(cls.inputs,snap,parent,x.h.simulation_markers(cls.inputs))
        cls.mapping = x.mapping.build()
        cls.judges,cls.pins = x.original_judges(cls.inputs)
        cls.aliases = x.forward_aliases(cls.inputs)

    @classmethod
    def tearDownClass(cls):
        try:
            assert not any(v.call_count for v in cls.forbidden)
            assert x.p.digest(x.p.ROOT/x.op.owned.OWNED)==cls.before
            assert not x.op.owned._APPLICATION_INSTALLATIONS
        finally: cls.stack.close()

    def assemble(self, **changes):
        args = dict(inputs=self.inputs,handoff=self.handoff,producers=self.mapping,
                    judges=self.judges,aliases=self.aliases,extra_pins=self.pins)
        args.update(changes)
        return x.assemble(**args)

    def test_exact_closure_preserves_unknown_and_old_exclusions(self):
        proof=self.assemble()
        self.assertEqual(len(proof['source_closure']),50)
        self.assertEqual(sum(v['representations'] for v in proof['source_closure']),8177)
        self.assertEqual(dict(x.Counter(r['state'] for r in proof['exact_original_judge_joins'])),
                         {'rejected':3,'accepted':53,'unknown':1})
        self.assertFalse(proof['global_complete']); self.assertFalse(proof['real_admission'])
        history=x.history(proof,self.handoff,{'path':'data/audit/test-only.json','sha256':'0'*64})
        for key in x.h.BLOCK_KEYS:
            self.assertEqual(history[key],self.handoff['retained_exclusions'][key])

    def test_omitted_original_or_unbound_source_is_not_complete(self):
        with self.assertRaises(ValueError): self.assemble(judges=self.judges[:-1])
        changed=deepcopy(self.inputs); changed['sources']['sources'][0]['path']='work/not-authenticated'
        with self.assertRaisesRegex(ValueError,'No finite producer relation'): self.assemble(inputs=changed)

    def test_changed_task_or_context_not_covered(self):
        changed=deepcopy(self.handoff);changed['scope']['task']['language']='zh-Hans'
        with self.assertRaises(ValueError): self.assemble(handoff=changed)

    def test_original_payload_and_ID_are_not_interchangeable(self):
        receipt=x.h.read(x.p.ROOT,x.RECEIPT,x.RECEIPT_SHA)
        path=next(iter(x.JUDGES)); meta,rows=x.ledger(path,receipt['actual_ledger_inventory_sha256'][path])
        manifest=x.h.read(x.p.ROOT,x.JUDGES[path],receipt['inherited_protected_sha256'][x.JUDGES[path]])
        registered=[r for r in self.inputs['register']['records'] if r['source']==path]
        self.assertEqual(len(x.join_requests(path,meta,rows,manifest,registered)),1)
        altered=deepcopy(rows);altered[0][2]['payload_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'ID/payload'): x.join_requests(path,meta,altered,manifest,registered)
        with self.assertRaisesRegex(ValueError,'membership'): x.join_requests(path,meta,rows,manifest,[])

    def test_forward_alias_uses_original_contract_not_new_alias(self):
        self.assertEqual(len(self.aliases),4)
        self.assertTrue(all(r['family']=='HC-MT-MEDSAFE-013' and r['stage']=='update' for r in self.aliases))
        changed=deepcopy(self.inputs)
        item=next(r for r in changed['register']['records'] if r['record_id']==self.aliases[0]['record_id'])
        item['evidence']['row_id']='0'*64
        with self.assertRaisesRegex(ValueError,'Unresolved potentially matching'): x.forward_aliases(changed)


if __name__=='__main__': unittest.main()
