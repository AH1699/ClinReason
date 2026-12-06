"""New $300 epoch; previous books and holds remain immutable."""
import json, sys
from pathlib import Path
from benchmark.partner_beta.unified_epoch_store_v1 import EpochStore, FIELDS, require
from benchmark.partner_beta.unified_epoch_binding_v1 import digest
from .plan import ROOT, BASE
BOOK = BASE/'authority.sqlite'

class Bootstrap(EpochStore):
    def verify(self):
        require(sys.version_info[:3] == (3,11,13), 'Maintained runtime')
        require(self.a['fresh_cap_micro'] == 300000000 and self.a['prior_retained_micro'] == 710910000 and self.a['older_separate_liabilities_usd'] == '81.253258', 'Exact new cap and protected old holds')
        require(set(self.a['blocked']) == set(FIELDS), 'Complete blocked identities')
        if not self.a.get('simulation_only'):
            require(self.path.resolve() == BOOK.resolve() and self.a == json.loads((BASE/'FRESH_AUTHORITY.json').read_bytes()), 'Exact installed authority')
        for path, expected in self.a['protected_files'].items():
            require(digest(path) == expected, 'Protected history changed')
            if path.endswith('.sqlite'):
                require(not any(Path(path+suffix).exists() for suffix in ('-wal','-journal')), 'Prior writer journal present')
        require(len(set(self.a['shared_lock_paths'])) >= 2, 'Shared ownership locks')
