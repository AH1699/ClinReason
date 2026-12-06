"""Synthetic transport only; fixture scores carry no substantive judgment."""
import base64
import os
import time
from .common import encoded
from companions.output_reliability_v1.collection import software_envelope


def envelope(r):
    if r['provider']!='openrouter':return software_envelope(r,4)
    return {'id':'disposable-'+r['id'],'model':r['model'],'provider':r['profile']['provider_name'],
        'openrouter_metadata':{'requested':r['model'],'attempt':1,'is_byok':False,
            'endpoints':{'available':[{'selected':True,'model':r['profile']['canonical_model'],'provider':r['profile']['provider_name']}]}},
        'usage':{'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'cost':0,
            'completion_tokens_details':{'reasoning_tokens':10}},
        'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'Disposable software answer '+r['id']+'.'}}]}


def send(r):
    at=time.time();tick=time.monotonic();data=envelope(r)
    # Two deterministic initial format failures, then valid replacements.
    if r['kind']=='judge' and not r.get('replacement_of') and r['slot_id'] in ('bank-v2-anchor/PILOTV2-KNOWLEDGE-1-06/weak/zh-Hans/google','bank-v2-anchor/PILOTV2-KNOWLEDGE-1-01/reference/zh-Hans/minimax'):
        if r['provider']=='google':data['steps'][0]['content'][0]['text']='{"invalid_shape":true}'
        else:data['choices'][0]['message']['content']='{"invalid_shape":true}'
    time.sleep(.003)
    return {'status':200,'raw_base64':base64.b64encode(encoded(data)).decode(),'complete':True,
        'started_at':at,'finished_at':time.time(),'elapsed_seconds':time.monotonic()-tick,
        'simulation_only':True,'pid':os.getpid()}
