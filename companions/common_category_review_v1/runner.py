"""One bounded prospective review unit; no resume, retry or automatic successor."""
import argparse,http.client,json,time
from . import native as n, analysis

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('launch','replay'));a=p.parse_args()
 if a.command=='replay':print(json.dumps(n.replay(n.RUN,n.BOOK),ensure_ascii=False,indent=2));return
 proof=n.read(n.WORK/'READY.json');n.require(proof['native_tests_passed'] and proof['full24_http_rehearsal_passed'] and proof['new_calls']==0,'Exact offline proof')
 n.old.binding.verify_files(n.ROOT,proof['source_pins']);n.require(proof['source_pins']==n.source_pins(),'Untested source change')
 m=n.prepare(time.time());n.require(m['spec']['requests_sha256']==proof['requests_sha256'] and m['spec']['plan_sha256']==proof['plan_sha256'],'Design changed')
 from benchmark.local_settings import read_setting
 def key(provider):return read_setting(n.ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
 store=n.Store(n.BOOK,m)
 try:
  with store.lease():
   n.require(not n.RUN.exists() and n.old.binding.digest(n.BOOK)==n.BEFORE_HASH,'Existing or competing writer')
   n.execute(store,n.Transport(http.client.HTTPSConnection,key),n.RUN,hook=lambda v:print(json.dumps(v),flush=True))
  out=n.replay(n.RUN,n.BOOK);n.write_new(n.WORK/'CLOSEOUT.json',out);n.write_new(n.WORK/'ANALYSIS.json',analysis.analyze(out))
  print(json.dumps({k:v for k,v in out.items() if k!='groups'},indent=2),flush=True)
 except BaseException as e:
  n.write_new(n.WORK/'EXECUTOR_ERROR.json',{'type':type(e).__name__,'no_retry_or_resume':True,'message':'Inspect saved records; this marker alone does not establish dispatch or final accounting.'})
  raise SystemExit(1)
if __name__=='__main__':main()
