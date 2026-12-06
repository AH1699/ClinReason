"""Small read-only ambiguity check for the two maintained live summaries."""
from pathlib import Path
import re,json
ROOT=Path(__file__).resolve().parents[1]
MARKER='<!-- HISTORY: snapshots, not current instructions -->'
def headings(text):
 fence=None
 for line in text.splitlines():
  m=re.match(r'^\s*(`{3,}|~{3,})',line)
  if m:
   if fence is None:fence=m[1][0]
   elif m[1][0]==fence:fence=None
   continue
  if fence is None and re.match(r'^#{1,6} ',line):yield line

def check(text):
 if text.count(MARKER)!=1:raise ValueError('One explicit live/history boundary required')
 live,history=text.split(MARKER)
 if len([h for h in headings(live) if h.startswith('# ')])!=1:raise ValueError('One live title required')
 if not live.startswith('# Current '):raise ValueError('Unambiguous current title required')
 hh=list(headings(history))
 if not hh or any(not re.match(r'^#{1,6} \[History\] ',h) for h in hh):raise ValueError('Historical heading can be mistaken for live instruction')
 return {'live_titles':1,'historical_headings':len(hh),'history_explicit':True}

def main():
 print(json.dumps({p:check((ROOT/p).read_text()) for p in ('STATUS.md','docs/BETA_WORKFLOW.md')},indent=2))
if __name__=='__main__':main()
