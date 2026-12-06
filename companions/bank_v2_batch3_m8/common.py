from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS
BASE = ROOT / 'work/broader-bank-v2/m8-batch3-freeze-v1'
WORK = BASE / 'seal-attempt-1'
PRIOR = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r6'
CAP_SOURCE = ROOT / 'work/broader-bank-v2/m5-batch2-native-r3'
DONOR_SOURCE = PRIOR / 'execution/batch2'
DONOR_SHA = '4ce1573fe2273de89ef0324dc854177ee94d6886bbd7c5082c378741718147fd'
PROTECTED = 316743285
RELEASE = 52561148
DONOR_RETAINED = 7218382
RETAINED = PROTECTED - RELEASE
PRIOR_CAP = 947203378
CAP = 1050000000
PHASE = 'batch3_original_flat_fallback_m8_v1'
NAMED_EXCEPTIONS = {}
NAMED_CHILDREN = set()
HISTORICAL_KNOWN = 0  # Historical protection is separate; Batch 3 starts a fresh cost stream.
def package_minima(directory=WORK):
    return read(Path(directory) / 'BUDGET.json')['incremental_provider_hold_minimum_micro']
