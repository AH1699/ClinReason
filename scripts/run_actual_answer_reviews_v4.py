"""One fixed eight-review verified-unsent actual-answer review unit; no resume or successor."""
import argparse,http.client,json,time
from benchmark.partner_beta import actual_answer_review_native_v4 as r

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('launch','replay'));a=p.parse_args(argv)
    if a.command=='replay':print(json.dumps(r.replay(r.RUN,r.BOOK),ensure_ascii=False,indent=2));return
    proof=r.read(r.WORK/'READY.json');r.require(proof['native_tests_passed'] and proof['full8_http_rehearsal_passed'] and proof['new_calls']==0,'Exact offline proof')
    r.old.binding.verify_files(r.ROOT,proof['source_pins']);r.old.binding.verify_files(r.ROOT,proof['evidence_hashes'])
    r.require(proof['source_pins']==r.source_pins(),'Runtime differs from proof')
    m=r.prepare(time.time());r.require(m['spec']['requests_sha256']==proof['requests_sha256'] and m['spec']['plan_sha256']==proof['plan_sha256'],'Fixed measurement changed')
    from benchmark.local_settings import read_setting
    def key(p):return read_setting(r.ROOT/'.env.local','GEMINI_API_KEY' if p=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
    store=r.Store(r.BOOK,m)
    with store.lease():
        r.require(not r.RUN.exists() and r.old.binding.digest(r.BOOK)==r.BEFORE_HASH,'Prior/competing writer')
        r.execute(store,r.Transport(http.client.HTTPSConnection,key),r.RUN,hook=lambda v:print(json.dumps(v),flush=True))
    result=r.replay(r.RUN,r.BOOK);r.write_new(r.WORK/'CLOSEOUT.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='groups'},indent=2),flush=True)

if __name__=='__main__':main()
