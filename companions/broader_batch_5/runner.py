import argparse,http.client,time,json
from . import native as n,report

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=('launch','replay'));a=p.parse_args()
 if a.command=='replay':print(json.dumps(n.replay(n.RUN,n.BOOK),ensure_ascii=False,indent=2));return
 proof=n.read(n.WORK/'READY.json');n.require(proof['native_tests_passed'] and proof['http_rehearsal_passed'] and proof['new_calls']==0,'Offline proof required')
 n.old.binding.verify_files(n.ROOT,proof['source_pins']);n.require(proof['source_pins']==n.source_pins(),'Untested change')
 m=n.prepare(time.time());n.require(m['spec']['plan_sha256']==proof['plan_sha256'],'Design changed')
 from benchmark.local_settings import read_setting
 def key(provider):return read_setting(n.ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
 store=n.Store(n.BOOK,m)
 try:
  with store.lease():
   n.require(not n.RUN.exists() and n.old.binding.digest(n.BOOK)==n.before_hash(),'Only first writer')
   n.execute(store,n.Transport(http.client.HTTPSConnection,key),n.RUN,hook=lambda v:print(json.dumps(v),flush=True))
  c=n.replay(n.RUN,n.BOOK);n.write_new(n.WORK/'CLOSEOUT.json',c);n.write_new(n.WORK/'REPORT.json',report.build(c))
  (n.WORK/'READOUT.md').write_text(report.render(report.build(c),c))
  print(json.dumps({k:v for k,v in c.items() if k not in ('records','accepted_answers','retained_exposure')},indent=2),flush=True)
 except BaseException as e:
  n.write_new(n.WORK/'EXECUTOR_ERROR.json',{'type':type(e).__name__,'no_retry_or_resume':True,'message':'Inspect saved records; marker alone does not establish dispatch or final accounting.'});raise SystemExit(1)
if __name__=='__main__':main()
