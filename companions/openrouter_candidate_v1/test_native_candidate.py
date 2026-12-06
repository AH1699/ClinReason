from pathlib import Path
from copy import deepcopy
import json,unittest
from . import native_candidate as n,bridge as b
from companions.knowledge_panel_v1.collection import software_envelope
ROOT=Path(__file__).resolve().parents[2]
B=json.loads((ROOT/'work/broader-panel-v1/BUDGET_DESIGN.json').read_text())
E=json.loads((ROOT/'work/boundary-acceptance-v1/PUBLIC_PRICE_OBSERVATION.json').read_text())
class NativeCandidates(unittest.TestCase):
 def requests(self):
  return [n.compile_request(p,{'id':p['model']+'/'+lang,'family':'unscored-smoke','language':lang},'Answer the supplied task.','Give the result.' if lang=='en' else '给出结果。',E,E['observed_at']+1) for p in B['candidate_profiles'][:3] for lang in ('en','zh-Hans')]
 def test_new_google_high_without_old_sampling_on_original_route(self):
  for r in self.requests():
   if r['provider']=='google':
    self.assertEqual(r['endpoint'],'https://generativelanguage.googleapis.com/v1beta/interactions');self.assertEqual(r['body']['generation_config'],{'max_output_tokens':16384,'thinking_level':'high'});self.assertFalse(r['body']['store'])
   else:self.assertEqual(r['endpoint'],'https://api.minimax.io/v1/chat/completions');self.assertEqual(r['body']['thinking'],{'type':'adaptive'})
 def test_all_six_capture_envelopes_and_reasoning_accounting(self):
  for r in self.requests():
   d=software_envelope(r);v=n.capture(r,200,b.encoded(d),True);self.assertEqual(v['evaluation']['outcome'],'accepted');self.assertTrue(v['evaluation']['can_continue']);self.assertEqual(v,n.capture(r,200,b.encoded(d),True))
 def test_missing_accounting_or_truncation_stays_unusable(self):
  r=self.requests()[0];d=software_envelope(r);d.pop('usage');v=n.capture(r,200,b.encoded(d),True);self.assertFalse(v['evaluation']['can_continue']);self.assertIsNone(v['evaluation']['accounting'])
  d=software_envelope(r);d['status']='in_progress';self.assertIsNone(n.capture(r,200,b.encoded(d),True)['evaluation']['answer'])
 def test_price_setting_and_payload_drift_block_compile(self):
  p=deepcopy(B['candidate_profiles'][0]);p['settings']['thinking_level']='low'
  with self.assertRaises(ValueError):n.compile_request(p,{'id':'s','family':'f','language':'en'},'s','p',E,E['observed_at'])
  p=deepcopy(B['candidate_profiles'][0]);p['rates_per_million']['prompt']='0.01'
  with self.assertRaises(ValueError):n.compile_request(p,{'id':'s','family':'f','language':'en'},'s','p',E,E['observed_at'])
if __name__=='__main__':unittest.main()
