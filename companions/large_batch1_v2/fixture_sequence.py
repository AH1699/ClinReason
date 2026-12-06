"""Disposable mixed-runtime rehearsal; sockets and real workspace books forbidden."""
from pathlib import Path
from unittest.mock import patch
import argparse,json,importlib

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('runtime',choices=('v1','v2'));a=p.parse_args()
    n=importlib.import_module('companions.large_batch1_'+a.runtime+'.native')
    root=Path(a.directory).resolve();assert not root.is_relative_to(n.ROOT.resolve())
    prices=n.read(n.design.BASE/'PRICE_EVIDENCE.json');now=[prices['observed_at']+100];mono=[10.]
    book=root/'book.sqlite'
    with patch('socket.socket',side_effect=AssertionError('Disposable fixtures are offline')):
        if a.runtime=='v1':
            from companions.large_batch1_v1.authority import Bootstrap
            f=root/'protected';f.write_text('unchanged');locks=[root/'a.lock',root/'b.lock']
            for lock in locks:lock.touch()
            authority={'simulation_only':True,'fresh_cap_micro':300000000,'prior_retained_micro':710910000,
                'older_separate_liabilities_usd':'81.253258','protected_files':{str(f):n.old.binding.digest(f)},
                'shared_lock_paths':[str(x) for x in locks],'blocked':{key:[] for key in n.FIELDS}}
            with Bootstrap(book,authority,clock=lambda:now[0]).lease() as store:store.create()
        before=n.book_snapshot(book);m=n.assemble(n.FIXED_PLAN,prices,before,now[0],{},test_only=True)
        def send(request):
            now[0]+=.01;mono[0]+=.01
            return 200,n.bridge.encoded(n.collection.software_envelope(request,level=3)),True
        with n.Store(book,m,clock=lambda:now[0]).lease() as store:
            n.execute(store,send,root/a.runtime,monotonic=lambda:mono[0])
        result=n.replay(root/a.runtime,book)
        assert result['request_outcomes']=={'accepted':84}
        assert result['fresh_retained_micro']==(14850000 if a.runtime=='v1' else 29700000)
        print(json.dumps({'runtime':a.runtime,'accepted':84,'held':result['fresh_retained_micro'],'prior_preserved':result['prior_rows_and_audit_prefix_equal']}))
