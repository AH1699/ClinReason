from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS
BASE = ROOT / 'work/broader-bank-v2/m8-batch3-freeze-v1'
M8 = BASE / 'seal-attempt-1'
PRIOR = ROOT / 'work/broader-bank-v2/m8-batch3-continuation-r2'
WORK = ROOT / 'work/broader-bank-v2/m8-batch3-continuation-r3'
DONOR_SOURCE = PRIOR / 'execution/batch3-r2'
DONOR = WORK / 'donor-copy'
DONOR_SHA = '4330ec892c9fff18628a85481f5b70624dbbb773b0e59bcd179c38dd49fc1ac6'
CAP_SOURCE = PRIOR
PROTECTED = 891271369
RELEASE = 616933088
DONOR_RETAINED = 2523920
RETAINED = PROTECTED - RELEASE
CAP = 1050000000
PHASE = 'batch3_original_flat_fallback_r3'
LING = 'inclusionai/ling-3.1-flash'
NAMED_EXCEPTIONS = {sid:q['parent_attempt_id'] for sid,q in read(DONOR/'READOUT.json')['rate_limit_recovery']['queue'].items()}
NAMED_CHILDREN = {sid+'-'+p for sid in NAMED_EXCEPTIONS for p in ('google','minimax')}
HISTORICAL_KNOWN = 9646774

def package_minima(directory=WORK):
    return read(Path(directory)/'BUDGET.json')['incremental_provider_hold_minimum_micro']

CURRENT_PART = 3
HISTORY_COUNT = 301
ORDINARY_COUNT = 1186
SENDABLE_COUNT = 1216
RESERVATION_COUNT = 2136
SAFETY_SLOT = 'B3-B3V2-KNOWLEDGE-3-02-m0-zh-Hans'
SAFETY_ATTEMPT = 'a0886479ed5f6f2d6217f6d749fd466e3ff16fceee6d60b95673172f3de0441c'
SAFETY_LABEL = 'blocked by provider safety filter'
