"""Single measured-category admission; read-only replay; no retries or resume."""
import argparse,fcntl,json,time
from pathlib import Path
from benchmark.partner_beta import new_category_runtime_v1 as r

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['launch','replay']);parser.add_argument('--authority',type=Path);parser.add_argument('--prices',type=Path);args=parser.parse_args(argv)
    if args.command=='replay':print(json.dumps(r.replay(r.CANONICAL),ensure_ascii=False,indent=2));return
    r.require(args.authority and args.prices,'Explicit bounded packets required')
    ready=json.loads((r.WORK/'READY.json').read_text());authority=json.loads(args.authority.read_text());prices=json.loads(args.prices.read_text())
    r.require(ready['full24_mock_passed'] and ready['native_tests_passed'] and ready['pure_tests_passed'] and ready['real_admissions']==0 and ready['provider_calls']==0,'Offline proof missing')
    r.require(authority['ready_sha256']==r.sha(ready),'Readiness mismatch');r.verify_sources(ready['source_sha256'])
    r.require(r.file_sha(r.CANONICAL)==r.BASE_SHA,'Authority consumed or changed')
    m=r.make_manifest(time.time(),prices,authority,False)
    with (r.LEGACY.parent/'aggregate.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        from benchmark.partner_beta.new_category_transport_v1 import Transport
        from benchmark.local_settings import read_setting
        import http.client
        def key(provider):return read_setting(r.ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
        def hook(event,req):
            if event=='settled':print(json.dumps({'phase':event,'slot':req['row']['slot'],'kind':req['row']['kind'],'at':time.time()}),flush=True)
        result=r.execute(r.Store(r.CANONICAL,m),Transport(http.client.HTTPSConnection,key),hook=hook)
        with (r.CANONICAL.parent/'new-category-pilot-v1-closeout.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
        print(json.dumps({k:v for k,v in result.items() if k!='records'},ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
