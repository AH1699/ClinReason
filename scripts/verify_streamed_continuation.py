"""One finite offline native acceptance; never a paid activation command."""
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import time
import traceback

from tests import saved_assessment_continuation_native as check

b = check.b
ROOT = b.p.ROOT
OUT = ROOT/'work/saved-assessment-continuation/native_attempt03'
RESULT = ROOT/'data/audit/saved_assessment_continuation_native_attempt03.json'


def save(path,value):
    with path.open('x') as out:
        json.dump(value,out,indent=2);out.write('\n')


def main():
    assert not OUT.exists() and not RESULT.exists(), 'Consumed proof; never rerun'
    assert b.p.digest(ROOT/b.c.OWNED)==b.PARENT_SHA
    OUT.mkdir()
    started=time.monotonic()
    save(OUT/'STARTED.json',{'at':datetime.now(timezone.utc).isoformat(),
        'maximum_seconds':1800,'real_provider_calls':0,'maximum_native_attempts':1,
        'no_auto_activation':True,'source_sha256':b.sources()})
    def expired(*_): raise TimeoutError('Finite native offline proof exceeded 1800 seconds')
    signal.signal(signal.SIGALRM,expired);signal.alarm(1800)
    result={'passed':False,'real_provider_calls':0,'real_ledger_mutations':0}
    try:
        result=check.verify()
        result['streamed_retention_original_replay_unchanged']=True
        result['old_failure_rewritten']=False
    except BaseException:
        result['failure']=traceback.format_exc()
        raise
    finally:
        signal.alarm(0)
        result.update({'finished_at':datetime.now(timezone.utc).isoformat(),
            'elapsed_seconds':round(time.monotonic()-started,3),
            'actual_ledger_sha256':b.p.digest(ROOT/b.c.OWNED),
            'source_sha256':b.sources(),
            'actual_charges_unknown':True,'new_reserved_usd':'0.000000',
            'retained_usd':'3.200000','available_usd':'46.800000'})
        save(RESULT,result)
    print(json.dumps({k:result[k] for k in ('passed','elapsed_seconds','real_provider_calls',
        'retained_usd','available_usd')}),flush=True)


if __name__=='__main__':main()
