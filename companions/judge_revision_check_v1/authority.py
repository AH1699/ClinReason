from pathlib import Path
import json,sys
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS,require
from benchmark.partner_beta.unified_epoch_binding_v1 import digest
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'work/judge-revision-check-v1';BOOK=WORK/'authority.sqlite'
class Bootstrap(EpochStore):
 def verify(self):
  require(sys.version_info[:3]==(3,11,13),'Maintained runtime')
  require(self.a['fresh_cap_micro']==200000000 and self.a['prior_retained_micro']==598520000 and self.a['older_separate_liabilities_usd']=='81.253258','Owner fresh200; old598.52 protected')
  require(set(self.a['blocked'])==set(FIELDS),'All identity classes')
  if not self.a.get('simulation_only'):require(self.path.resolve()==BOOK.resolve() and self.a==json.loads((WORK/'FRESH_AUTHORITY.json').read_bytes()),'Exact authority')
  for p,h in self.a['protected_files'].items():
   require(digest(p)==h,'Protected history changed')
   if p.endswith('.sqlite'):require(not any(Path(p+s).exists() for s in ('-wal','-journal')),'Prior writer journal')
  require(len(set(self.a['shared_lock_paths']))>=2,'Shared ownership locks')
