"""One native launch or read-only replay; consumed units cannot be relaunched."""
import argparse
import http.client
import json
import time
from . import native as n, report, scorecard


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('launch','replay'));a=p.parse_args(argv)
    if a.command=='replay':
        print(json.dumps(n.replay(n.RUN,n.BOOK),ensure_ascii=False,indent=2));return
    proof=n.read(n.WORK/'NATIVE_READY.json')
    n.require(proof['native_tests_passed'] and proof['transport_mock_passed'] and proof['new_calls']==0,'Exact native offline proof')
    n.old.binding.verify_files(n.ROOT,proof['source_pins'])
    n.require(proof['source_pins']==n.source_pins(),'Runtime differs from tested frozen sources')
    m=n.prepare(time.time())
    n.require(m['spec']['requests_sha256']==proof['requests_sha256'] and m['spec']['plan_sha256']==proof['plan_sha256'],'Fixed scope changed')
    from benchmark.local_settings import read_setting
    def key(provider):
        return read_setting(n.ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
    store=n.Store(n.BOOK,m)
    try:
        with store.lease():
            n.require(not n.RUN.exists() and n.old.binding.digest(n.BOOK)==n.BEFORE_HASH,'Prior or competing writer')
            n.execute(store,n.Transport(http.client.HTTPSConnection,key),n.RUN,hook=lambda value:print(json.dumps(value),flush=True))
        closeout=n.replay(n.RUN,n.BOOK);n.write_new(n.WORK/'CLOSEOUT.json',closeout)
        analysis=report.analyze(m['plan'],closeout);n.write_new(n.WORK/'ANALYSIS.json',analysis)
        n.write_new(n.WORK/'SCORECARD.json',scorecard.build(m['plan'],analysis))
        print(json.dumps({k:v for k,v in closeout.items() if k not in ('records','review_outcomes','skips')},indent=2),flush=True)
    except BaseException as exc:
        n.write_new(n.WORK/'EXECUTOR_ERROR.json',{'type':type(exc).__name__,'no_retry_or_resume':True,
                    'message':'Inspect saved records. No inference of dispatch or final accounting from this marker.'})
        print(json.dumps({'phase':'executor_error','type':type(exc).__name__,'no_retry_or_resume':True}),flush=True)
        raise SystemExit(1)


if __name__=='__main__':main()
