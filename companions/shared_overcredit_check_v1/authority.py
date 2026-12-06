"""Fresh $200 allowance with prior holds separate; immutable previous books, identities and holds."""
from pathlib import Path
import json,sys
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore,FIELDS,require
from benchmark.partner_beta.unified_epoch_binding_v1 import digest
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/'work/targeted-coverage-v1';BOOK=WORK/'authority.sqlite'
class Bootstrap(EpochStore):
 def verify(self):
  require(sys.version_info[:3]==(3,11,13),'Maintained runtime')
  require(self.a['fresh_cap_micro']==200000000 and self.a['prior_retained_micro']==414720000 and self.a['older_separate_liabilities_usd']=='81.253258','Approved200 capacity; all414.72 prior holds separate')
  require(set(self.a['blocked'])==set(FIELDS),'Historical identity classes')
  if not self.a.get('simulation_only'):require(self.path.resolve()==BOOK.resolve() and self.a==json.loads((WORK/'FRESH_AUTHORITY.json').read_bytes()),'Exact fresh authority')
  for p,h in self.a['protected_files'].items():
   require(digest(p)==h,'Protected history changed')
   if p.endswith('.sqlite'):require(not any(Path(p+s).exists() for s in ('-wal','-journal')),'Prior writer journal present')
  require(len(set(self.a['shared_lock_paths']))>=2,'Shared whole-run ownership')
def initialize():
 a=json.loads((WORK/'FRESH_AUTHORITY.json').read_bytes());s=Bootstrap(BOOK,a)
 with s.lease():s.create()
 return {'fresh_cap_micro':200000000,'retained_micro':0,'prior_retained_micro':414720000,'old_holds_released':False,'book_sha256':digest(BOOK)}
