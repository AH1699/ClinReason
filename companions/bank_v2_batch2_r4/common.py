from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS, CAP
PRIOR = ROOT / 'work/broader-bank-v2/m5-batch2-native-r3'
WORK = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r4'
DONOR = PRIOR / 'execution/batch2'
DONOR_SHA = '0a87300ba996ca203f94dce32de3b9bf72100153d087febeb447f4d0e5eeb6b0'
PROTECTED = 762045295
RELEASE = 523199848
RETAINED = PROTECTED - RELEASE
PHASE = 'batch2_original_flat_fallback_r4_continuation'

def package_minima(directory=WORK):
    return read(Path(directory) / 'BUDGET.json')['incremental_provider_hold_minimum_micro']
