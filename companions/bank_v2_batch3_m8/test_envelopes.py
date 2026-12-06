"""Negative classification and frozen wire transport through fake connections."""
import base64,hashlib
from unittest.mock import patch
from .test_runtime import Fixture
from . import transport,rate_limits as rate,launcher
from .common import *

class Envelopes(Fixture):
 def negative(self,status,raw,complete=True,outcome='unknown'):
  with self.rt.lease():
   s=self.spec();r=self.request(s);self.rt.claim(s['id'],r)
   cap={'status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':hashlib.sha256(raw).hexdigest(),'request_id':r['id'],'payload_sha256':r['payload_sha256']}
   self.assertEqual(self.rt.settle_http(r['id'],cap),outcome)
   self.assertNotIn(s['id'],self.rt.snapshot()['meta']['recovery_queue'])
   if outcome=='unknown':self.assertIn('UNKNOWN_delivery_or_accounting',self.rt.snapshot()['meta']['stop_reasons'])
   with self.assertRaises(ValueError):self.rt.claim(s['id'],r)
 def test_429_with_usage(self):self.negative(429,canonical({'error':{'code':429},'usage':{'total_tokens':0}}))
 def test_429_with_nested_usage(self):self.negative(429,canonical({'error':{'code':429,'extra':{'total_tokens':0}}}))
 def test_429_without_error_body(self):self.negative(429,canonical({'message':'rate limit'}))
 def test_429_non_json(self):self.negative(429,b'<html>rate limit</html>')
 def test_429_duplicate_json_key(self):self.negative(429,b'{"error":"rate","error":"other"}')
 def test_unreviewed_501_still_unknown(self):self.negative(501,canonical({'error':{'code':501}}))
 def test_incomplete_without_witness_still_unknown(self):self.negative(429,canonical({'error':{'code':429}}),False)
 def test_content_block_still_terminal_never_recover(self):self.negative(429,canonical({'error':{'code':'content_blocked'}}),outcome='provider_content_block')
 def test_native_transport_recovery_keeps_wire_and_new_witness(self):
  requests=[rate.recovery_request(self.request(self.spec('openrouter'))),rate.recovery_request(self.request(self.spec('minimax'))),rate.recovery_request(self.request(self.spec('google',unit=6)))]
  for request in requests:
   calls=[]
   class Response:
    status=429
    def read(self,n):return b'{"error":{"code":429}}'
    def getheader(self,k):return None
   class Connection:
    def __init__(self,*a,**k):pass
    def request(self,method,path,body,headers):calls.append((method,path,body))
    def getresponse(self):return Response()
    def close(self):pass
   with patch('http.client.HTTPSConnection',Connection),patch('companions.openrouter_candidate_v1.credentials.read_api_key',return_value='synthetic-only'),patch('benchmark.local_settings.read_setting',return_value='synthetic-only'):
    cap=transport.native_send(request)
   self.assertTrue(cap['complete']);self.assertEqual(cap['status'],429);self.assertEqual(len(calls),1)
   self.assertEqual(calls[0][2],base64.b64decode(request['wire_base64']))
   self.assertEqual(cap['transport_evidence']['id'],request['id'])
   self.assertTrue(cap['transport_evidence']['request_send_completed'])

if __name__=='__main__':
 import unittest;unittest.main()
