"""Disposable future-unit sequence; no native readiness or network."""
import argparse,json
from pathlib import Path
from unittest.mock import patch
from . import native as n
from companions.large_batch1_v2 import native as original

def main():
 p=argparse.ArgumentParser();p.add_argument('directory');a=p.parse_args();root=Path(a.directory).resolve()
 assert not root.is_relative_to(n.ROOT.resolve())
 book=root/'book.sqlite';prices=n.read(n.design.BASE/'PRICE_EVIDENCE.json');now=[prices['observed_at']+100];mono=[10.]
 before=n.book_snapshot(book);m=n.assemble(n.FIXED_PLAN,prices,before,now[0],{},test_only=True)
 assert n.FIXED_PLAN==original.FIXED_PLAN
 assert m['templates']==original.templates(original.FIXED_PLAN,prices,now[0])
 n.no_resend_proof(m)
 seen=[];accepted={}
 def send(r):
  now[0]+=.01;mono[0]+=.01
  t=m['templates'][len(seen)];old=original.collection.request(original.FIXED_PLAN,t,accepted,prices,m['spec']['started_at'])
  assert r==old
  seen.append(r['id']);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3))
  capture=n.collection.capture(r,200,raw,True)
  if r['kind']=='candidate':accepted[r['slot_id']]=capture['evaluation']['answer']
  return 200,raw,True
 with patch('socket.socket',side_effect=AssertionError('Offline fixture only')):
  with n.Store(book,m,clock=lambda:now[0]).lease() as s:n.execute(s,send,root/f'unit-{n.design.INDEX:02d}',monotonic=lambda:mono[0])
 c=n.replay(root/f'unit-{n.design.INDEX:02d}',book)
 assert c['request_outcomes']=={'accepted':84} and len(set(seen))==84
 assert c['fresh_retained_micro']==n.design.INDEX*14850000+5700000
 assert c['prior_rows_and_audit_prefix_equal']
 print(json.dumps({'unit':n.design.INDEX,'accepted':84,'held':c['fresh_retained_micro'],'all84_requests_equal_original_v2':True,'prior_preserved':True}),flush=True)
if __name__=='__main__':main()
