"""Fresh owner allowance; previous books remain immutable and excluded."""
from pathlib import Path
import json,sys
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS,require
from benchmark.partner_beta.unified_epoch_binding_v1 import digest
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'work/comparable-panel-v1';BOOK=WORK/'authority.sqlite'
class Bootstrap(EpochStore):
 def verify(self):
  require(sys.version_info[:3]==(3,11,13),'Maintained runtime')
  require(self.a['fresh_cap_micro']==100000000 and self.a['prior_retained_micro']==158420000 and self.a['older_separate_liabilities_usd']=='81.253258','Separate new allowance and exact inherited holds')
  require(set(self.a['blocked'])==set(FIELDS),'All historical identity classes')
  if not self.a.get('simulation_only'):require(self.path.resolve()==BOOK.resolve() and self.a==json.loads((WORK/'FRESH_AUTHORITY.json').read_bytes()),'Exact native fresh authority')
  for p,h in self.a['protected_files'].items():
   require(digest(p)==h,'Previous book/source changed')
   if p.endswith('.sqlite'):require(not any(Path(p+s).exists() for s in ('-wal','-journal')),'Prior book has a writer journal')
  require(len(set(self.a['shared_lock_paths']))>=2,'Shared exclusive ownership')
def initialize():
 a=json.loads((WORK/'FRESH_AUTHORITY.json').read_bytes());s=Bootstrap(BOOK,a)
 with s.lease():s.create()
 return {'fresh_cap_micro':100000000,'new_held_micro':0,'prior_holds_micro':158420000,'older_separate_exposure_usd':'81.253258','old_holds_released':False,'book_sha256':digest(BOOK)}
