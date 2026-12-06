import unittest
from copy import deepcopy
from .common import *
from .native import NativeRuntime
from . import policy, preflight
from .prices import google_schedule
from companions.bank_v2_batch2_r3.test_prices import page
from unittest.mock import patch
from pathlib import Path
import tempfile


class Guards(unittest.TestCase):
    def test_post_december_argon_shapes_same_quote(self):
        self.assertEqual(google_schedule(page('$4.00','$20.00'))[0],google_schedule(page('$2.00 $4.00','$10.00 $20.00'))[0])
        with self.assertRaises(ValueError):google_schedule(page('$4.01','$20.00'))

    def test_memory_check_no_network_and_refusal(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            for free in (29,30,49):
                fake=lambda *a,**k:SimpleNamespace(returncode=0,stdout=f'System-wide memory free percentage: {free}%\n',stderr='')
                path=Path(tmp)/f'{free}.json'
                if free<30:
                    with self.assertRaises(ValueError):preflight.memory_check(path,run=fake)
                else:self.assertEqual(preflight.memory_check(path,run=fake)['free_percent'],free)

    def test_transport_and_generic_unknown_no_reset(self):
        seed=read(WORK/'SEED_STATE.json');plan=read(WORK/'PLAN.json')
        st={'meta':{'history':seed['history'],'plan':plan,'stop_reasons':[]},'attempts':{},'slots':seed['slots']}
        NativeRuntime._refresh(st);self.assertFalse(st['meta']['stop_reasons'])
        for n in (1,2):
            a={'id':str(n),'slot_id':'synthetic'+str(n),'kind':'candidate','provider':'minimax','outcome':'transport_unknown','replacement':False,'cost_micro':None,'transport_error':True,'completed_order':1326+n}
            st['attempts'][a['id']]=a;NativeRuntime._refresh(st)
        self.assertIn('three_new_transport_unknowns:minimax',st['meta']['stop_reasons'])
        st['attempts']={'x':{**a,'id':'x','outcome':'unknown'}};st['meta']['stop_reasons']=[]
        NativeRuntime._refresh(st);self.assertIn('UNKNOWN_delivery_or_accounting',st['meta']['stop_reasons'])

    def test_both_judge_guards_seven_and_latch(self):
        for provider in ('google','minimax'):
            rows=[]
            for i in range(7):
                first={'id':f'{i}a','slot_id':f's{i}','provider':provider,'kind':'judge','replacement':False,'outcome':'format_reject','completed_order':i*2+1,'cost_micro':1,'transport_error':False,'accepted_level':None}
                rows.extend([first,{**first,'id':f'{i}b','replacement':True,'completed_order':i*2+2}])
            self.assertFalse(policy.judge_pauses(rows[:-2])[provider]['pause_required'])
            self.assertTrue(policy.judge_pauses(rows)[provider]['pause_required'])
            extended=rows+[{**rows[0],'id':f'ok{i}','slot_id':f'ok{i}','outcome':'accepted','accepted_level':4,'completed_order':15+i} for i in range(50)]
            self.assertTrue(policy.judge_pauses(extended)[provider]['pause_required'])
            self.assertFalse(policy.judge_pauses(extended,{provider:14})[provider]['pause_required'])
            unavailable=[{**r,'outcome':'final_missing','replacement':False,'slot_id':f'u{i}'} for i,r in enumerate(rows[::2])]
            self.assertTrue(policy.judge_pauses(unavailable)[provider]['pause_required'])

    def test_fourth_coverage_loss_fixed36(self):
        plan=read(WORK/'PLAN.json');seed=read(WORK/'SEED_STATE.json');states=deepcopy(seed['slots'])
        key='inclusionai/ling-3.1-flash|zh-Hans';candidates=[s for s in plan['slots'] if s['kind']=='candidate' and s['model']=='inclusionai/ling-3.1-flash' and s['language']=='zh-Hans' and s['id'] in plan['sendable_slot_ids']]
        for i,s in enumerate(candidates[:2]):
            states[s['id']]['state']='lost'
            for child in plan['slots']:
                if child['parent_slot']==s['id']:states[child['id']]['state']='lost'
            row=policy.coverage(plan['slots'],states)[key];self.assertEqual(row['planned'],36);self.assertEqual(row['lost'],3+i);self.assertEqual(row['pause_required'],i==1)

    def test_missing_go_refuses_without_network(self):
        from .launcher import launch
        with patch.object(preflight,'run_preflight') as check,self.assertRaises(ValueError):launch(None)
        check.assert_not_called()

if __name__=='__main__':unittest.main()
