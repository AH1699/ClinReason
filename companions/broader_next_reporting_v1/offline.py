"""Read saved closed reports only. Never imports a writer or opens a ledger."""
from pathlib import Path
from hashlib import sha256
import json
from . import report
ROOT=Path(__file__).resolve().parents[2]
def digest(path):return sha256(path.read_bytes()).hexdigest()
def load():
 panel=json.loads((ROOT/'work/broader-next-v1/INTEGRATED_PANEL_DRAFT.json').read_bytes())
 entries=[]
 for i in range(1,6):
  w=ROOT/f'work/broader-next-batch-{i}'
  if not (w/'CLOSEOUT.json').exists():continue
  if not (w/'run/CLOSED.json').exists():raise ValueError('Closeout without saved closed state')
  raw=(w/'CLOSEOUT.json').read_bytes();c=json.loads(raw);sources={}
  for p in sorted((w/'run').glob('request-*.json')):
   r=json.loads(p.read_bytes())
   if r['kind']!='judge':continue
   cp=p.with_name(p.name.replace('request-','capture-'))
   refs={'request_path':str(p.relative_to(ROOT)),'request_sha256':digest(p),'request_id':r['id'],'payload_sha256':r['payload_sha256']}
   if cp.exists():refs.update(capture_path=str(cp.relative_to(ROOT)),capture_sha256=digest(cp))
   sources[r['slot_id']]=refs
  bundle={'batch':i,'closeout':c,'request_sources':sources,
          'source_refs':{'closeout':str((w/'CLOSEOUT.json').relative_to(ROOT))}}
  if (w/'VERIFICATION.json').exists():
   bundle.update(closeout_bytes=raw,verification=json.loads((w/'VERIFICATION.json').read_bytes()))
   bundle['source_refs'].update(verification=str((w/'VERIFICATION.json').relative_to(ROOT)),verification_sha256=digest(w/'VERIFICATION.json'))
  entries.append(bundle)
 return report.build(panel,entries)
