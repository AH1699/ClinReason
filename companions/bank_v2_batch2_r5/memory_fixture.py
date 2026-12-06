"""Disposable same-fixture 800-attempt runner-loop memory comparison.

No send, model, decoder, real run, or score generation. Separate fresh child
processes prepare and measure each version, so fixture construction RSS is not
mistaken for runner-loop RSS. The loop uses each revision's real snapshot,
dispatch-block and transactional persistence implementations.
"""
import argparse
import base64
import hashlib
import json
import resource
import sys
import time
from pathlib import Path
from .common import read, canonical, digest, PRIOR, ROOT

N=800

def runtime(version,path):
    if version==3:
        from companions.bank_v2_batch2_r3.native import NativeRuntime
    else:
        from companions.bank_v2_batch2_r4.native import NativeRuntime
    return NativeRuntime(path)


def prepare(version,path):
    rt=runtime(version,path);path.parent.mkdir(parents=True)
    plan=read(ROOT/'work/broader-bank-v2/m5-batch2-native-r3/PLAN.json')
    slots={s['id']:{'state':'accepted','reason':None,'level':4 if s['kind']=='judge' else None,'answer_sha256':None,'review_sha256':None} for s in plan['slots']}
    specs=[s for s in plan['slots'] if s['kind']=='judge'][:N]
    h=hashlib.sha256();requests=[]
    with rt.lease():
        with path.open('xb'):pass
        with rt._db() as db:db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE slots(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE attempts(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,body TEXT,hash TEXT);')
        with rt._transaction() as (_,s):
            s['meta']={'plan':plan,'plan_hash':digest(plan),'held_micro':plan['maximum_hold_micro'],'history':[],
                       'coverage_accepted':{},'judge_pause_acknowledged':{},'checkpoint_review':{'passed':True},
                       'closed':False,'pause':None,'stop_reasons':[],'input_bound_failure':None}
            s['slots']=slots
            for i,spec in enumerate(specs):
                # 32–64 KiB request bodies plus wire/compiled duplication and
                # 8–16 KiB raw review, representative of real flat-judge storage.
                body=('synthetic-'+str(i)+' ') * ((32768+(i%3)*16384)//len('synthetic-'+str(i)+' '))
                raw=canonical({'input':body,'model':'synthetic','ordinal':i});payload=hashlib.sha256(raw).hexdigest()
                request={'id':digest(['request',i]),'logical':digest(['logical',i]),'semantic':digest(['semantic',i]),
                         'payload_sha256':payload,'wire_base64':base64.b64encode(raw).decode(),
                         'body':{'input':body},'compiled_review':{'body':{'input':body},'host':{'answer':'a'*8192}},'provider':spec['provider'],'model':'synthetic'}
                row={'id':request['id'],'slot_id':spec['id'],'kind':'judge','provider':spec['provider'],
                     'outcome':'accepted','replacement':False,'cost_micro':1,'completed_order':i+1,'transport_error':False,
                     'request':request,'request_identity':{k:request[k] for k in ('id','logical','semantic','payload_sha256')},
                     'review_raw_base64':base64.b64encode(('synthetic review '+str(i)).ljust(8192+(i%2)*8192,'x').encode()).decode()}
                h.update(canonical(row));requests.append(len(canonical(request)));s['attempts'][row['id']]=row
    result={'attempts':N,'fixture_sha256':h.hexdigest(),'request_json_bytes_min':min(requests),'request_json_bytes_max':max(requests),
            'request_json_bytes_mean':sum(requests)/len(requests),'book_bytes':path.stat().st_size}
    (path.parent/'FIXTURE.json').write_text(json.dumps(result));return result


def measure(version,path):
    rt=runtime(version,path);start=time.monotonic()
    with rt.lease():
        for i in range(5):
            s=rt.snapshot();assert len(s['attempts'])==N
            assert rt._dispatch_block(s) is None
            # Match the executor's repeated slim snapshot and persistence pass.
            next_state=rt.snapshot();assert len(next_state['slots'])==1512
            del s,next_state
            with rt._transaction() as (_,state):state['meta']['synthetic_loop_iteration']=i
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result={**read(path.parent/'FIXTURE.json'),'revision':version,'loop_iterations':5,
            'loop_seconds':time.monotonic()-start,'peak_runner_rss_bytes':rss if sys.platform=='darwin' else rss*1024,
            'book_bytes':path.stat().st_size,'network_calls':0,'claims':0,'real_results_used':False}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--version',type=int,choices=[3,4],required=True);p.add_argument('--mode',choices=['prepare','measure'],required=True);p.add_argument('--book',type=Path,required=True);a=p.parse_args()
    print(json.dumps((prepare if a.mode=='prepare' else measure)(a.version,a.book)))
