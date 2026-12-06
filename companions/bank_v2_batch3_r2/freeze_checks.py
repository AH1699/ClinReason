"""Offline real-file check after the owner-authorized release and seal."""
import time
from .common import *
from .preflight import verify_preparation,check_frozen_bindings
from companions.bank_v2_m5.release_registry import SharedLease

def check(root=ROOT,directory=WORK):
    require(not (Path(directory)/'OFFLINE_SEAL_CHECK.json').exists(),'Offline seal check is write-once')
    with SharedLease(root):
        prep,plan,bindings=verify_preparation(root,directory)
        result={**check_frozen_bindings(prep,plan,bindings,root,directory),
                'preparation_sha256':file_hash(directory/'EXECUTION_PREPARATION.json'),
                'checked_at':time.time(),'paid_calls':0,'network_calls':0}
        save(directory/'OFFLINE_SEAL_CHECK.json',result)
    return result

if __name__=='__main__':
    import json
    print(json.dumps(check()))
