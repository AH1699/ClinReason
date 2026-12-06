"""Synthetic responses only; no substantive grading evidence."""
import base64
import json
import time
from companions.bank_v2_pilot_c2 import fixtures as previous
from .common import encoded
from . import tuple_contract


def envelope(request):
    value=previous.envelope(request)
    if request['kind']=='judge' and request['compiled_review']['compact_packet']['version']==tuple_contract.VERSION:
        message=value['choices'][0]['message']
        message['content']=encoded(tuple_contract.encode(json.loads(message['content']))).decode()
    return value


def send(request):
    now=time.time()
    return {'status':200,'raw_base64':base64.b64encode(encoded(envelope(request))).decode(),'complete':True,
            'started_at':now,'finished_at':time.time(),'elapsed_seconds':0,'simulation_only':True}
