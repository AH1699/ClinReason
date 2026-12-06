import json
import shutil
import tempfile
import time
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from .common import *
from . import preflight,launcher
from companions.bank_v2_batch2_r3.test_prices import page


class Preflight(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.directory=self.root/'package';self.directory.mkdir()
        self.plan=read(WORK/'PLAN.json');self.bindings=read(WORK/'EXECUTION_BINDINGS.json');self.now=time.time()
        self.prep={'phase':PHASE,'state':'PREPARED_NOT_AUTHORIZED','confirmed_minimum_micro':package_minima(),'source_pins':{}}
        save(self.directory/'EXECUTION_PREPARATION.json',self.prep)
        for name in ('SEED_STATE.json',):shutil.copyfile(WORK/name,self.directory/name)
        save(self.root/'review.json',{'synthetic':'only'})
        self.frozen={'seal_sha256':'b'*64,'release_receipt_sha256':'c'*64,'cap_activation_sha256':'d'*64,'requote_sha256':'e'*64,'state':'PASS','cap_micro':CAP,'retained_after_release_micro':RETAINED}
        save(self.directory/'OFFLINE_SEAL_CHECK.json',{**self.frozen,'preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json')})
        self.go={'owner_go':True,'phase':PHASE,'contract_version':'source-evidence-flat-output-v1','owner_evidence':'Synthetic only','go_message_at':self.now,
            'execution_preparation_sha256':file_hash(self.directory/'EXECUTION_PREPARATION.json'),'plan_sha256':digest(self.plan),'donor_closed_book_sha256':DONOR_SHA,
            'rules_sha256':self.plan['rules_sha256'],'unit_membership_sha256':self.plan['unit_membership_sha256'],
            'batch3_recovery_confirmed':True,'owner_amendment_sha256':self.plan['owner_amendment_sha256'],
            'owner_balance_confirmation':True,'no_competing_spend':True,'confirmed_minimum_micro':{p:n for p,n in package_minima().items() if p!='openrouter'},'credit_amendment_sha256':self.plan['credit_amendment_sha256'],'cap_micro':CAP,
            'maximum_new_hold_micro':self.plan['maximum_hold_micro'],'retained_after_release_micro':RETAINED,
            'claude_check':True,'claude_evidence':{'path':'review.json','sha256':file_hash(self.root/'review.json')},**self.frozen}
        self.go_path=self.directory/'go.json';save(self.go_path,self.go)

    def test_go_minima_age_and_exact_bindings(self):
        with patch.object(preflight,'check_frozen_bindings',return_value=self.frozen):
            a=preflight.authorize(self.go,self.prep,self.plan,self.bindings,self.root,self.directory,self.now)
            self.assertEqual({p:r['remaining_micro'] for p,r in a['owner_observations'].items()},{p:n for p,n in package_minima().items() if p!='openrouter'})
            for key,value in [('go_message_at',self.now-21601),('rules_sha256','0'*64),('batch3_recovery_confirmed',False),('owner_amendment_sha256','0'*64),('no_competing_spend',False),('phase','batch2_original_flat_fallback_r3'),('confirmed_minimum_micro',{})]:
                with self.subTest(key=key),self.assertRaises(ValueError):preflight.authorize({**self.go,key:value},self.prep,self.plan,self.bindings,self.root,self.directory,self.now)

    def test_free_checks_memory_prices_credit_before_consumption(self):
        fresh=deepcopy(self.bindings['reference_prices']);fresh.update(observed_at=self.now-1,expires_at=self.now+600);events=[]
        def power(path):events.append('power');return {'AC_power':True,'lid_open':True}
        def memory(path):events.append('memory');return {'free_percent':49}
        def credentials(root):events.append('credentials')
        def observe(path):events.append('prices');return fresh,self.bindings['profiles']
        def credit():events.append('credit');return {'provider':'openrouter','state':'observed','remaining_micro':package_minima()['openrouter'],'observed_at':self.now,'expires_at':self.now+600}
        with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'check_frozen_bindings',return_value=self.frozen):
            r=preflight.run_preflight(self.root,self.directory,self.go_path,self.directory/'evidence',observe=observe,credit=credit,credentials=credentials,memory=memory,power=power)
        self.assertEqual(events,['power','memory','credentials','prices','credit']);self.assertFalse((self.directory/'execution').exists());self.assertEqual(r[3]['memory_observation']['free_percent'],49)

    def test_low_memory_no_network_or_consumption(self):
        def fail(path):raise ValueError('memory <30')
        with patch.object(preflight,'verify_preparation',return_value=(self.prep,self.plan,self.bindings)),patch.object(preflight,'check_frozen_bindings',return_value=self.frozen),patch.object(preflight,'observe_prices') as net,self.assertRaises(ValueError):
            preflight.run_preflight(self.root,self.directory,self.go_path,self.directory/'evidence',observe=net,memory=fail,power=lambda p:{})
        net.assert_not_called();self.assertFalse((self.directory/'execution').exists())

    def test_failed_launch_preflight_no_implicit_retry(self):
        with patch.object(preflight,'run_preflight',side_effect=ValueError('Synthetic free failure')),self.assertRaises(ValueError):launcher.launch(self.go_path,root=self.root,directory=self.directory)
        f=list((self.directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'));self.assertEqual(len(f),1);self.assertFalse(read(f[0])['go_consumed'])
        with patch.object(preflight,'run_preflight') as net,self.assertRaises(ValueError):launcher.launch(self.go_path,root=self.root,directory=self.directory)
        net.assert_not_called()

    def test_observer_saved_post_december_single_shape(self):
        # Real saved catalog/endpoint evidence, with only synthetic Argon text
        # and its file receipt replaced. No curl/network invocation.
        with tempfile.TemporaryDirectory(dir=WORK,prefix='saved-observer-test-') as tmp:
            path=Path(tmp)/'prices';shutil.copytree(CAP_SOURCE/'seal-attempt-2/prices',path)
            text=(path/'google-pricing.txt').read_text();section=text.split('id="gemini-4-argon"',1)[1].split('tab title="Standard"',1)[1].split('{% /tab %}',1)[0]
            import re
            updated=section
            for label,replacement in [('* Input price','$4.00'),('* Output price','$20.00')]:
                part=updated.split(label,1)[1].split('---',1)[0]
                updated=updated.replace(part,'\n'+replacement+'\n',1)
            (path/'google-pricing.txt').write_text(text.replace(section,updated,1))
            fetch=read(path/'PUBLIC_FETCH.json');fetch['sources']['google-pricing.txt']['sha256']=file_hash(path/'google-pricing.txt');(path/'PUBLIC_FETCH.json').write_bytes(canonical(fetch)+b'\n')
            with patch('subprocess.run',side_effect=AssertionError('No fetch')):
                prices,profiles=preflight.validate_post_fetch(path)
            self.assertEqual(prices['rates']['google']['input_rate_per_million_usd'],'4.00');self.assertEqual(prices['rates']['google']['output_rate_per_million_usd'],'20.00');self.assertEqual(len(profiles),7)

if __name__=='__main__':unittest.main()
