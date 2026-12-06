from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS
BASE = ROOT / 'work/broader-bank-v2/m8-batch3-freeze-v1'
PRIOR = BASE / 'seal-attempt-1'
WORK = ROOT / 'work/broader-bank-v2/m8-batch3-continuation-r2'
DONOR_SOURCE = PRIOR / 'execution/batch3'
DONOR = WORK / 'donor-copy'
DONOR_SHA = '2852a5b7c90666ba5f193cb5d50988979d0e0a6094c4984d095cd29ed1c3e0de'
CAP_SOURCE = PRIOR
PROTECTED = 957283674
RELEASE = 685469313
DONOR_RETAINED = 7632224
RETAINED = PROTECTED - RELEASE
CAP = 1050000000
PHASE = 'batch3_original_flat_fallback_r2'
LING = 'inclusionai/ling-3.1-flash'
NAMED_EXCEPTIONS = {sid:q['parent_attempt_id'] for sid,q in read(DONOR/'READOUT.json')['rate_limit_recovery']['queue'].items()}
NAMED_CHILDREN = {sid+'-'+p for sid in NAMED_EXCEPTIONS for p in ('google','minimax')}
HISTORICAL_KNOWN = 7276624

def package_minima(directory=WORK):
    return read(Path(directory)/'BUDGET.json')['incremental_provider_hold_minimum_micro']
