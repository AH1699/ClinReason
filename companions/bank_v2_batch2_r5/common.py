from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS, CAP
CAP_SOURCE = ROOT / 'work/broader-bank-v2/m5-batch2-native-r3'
PRIOR = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r4'
WORK = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r5'
DONOR = PRIOR / 'execution/batch2'
DONOR_SHA = 'cf0387084e092ba6c36f5986c427408679c8109b9d585f73153f88a9b7bc6177'
PROTECTED = 558050695
RELEASE = 314513257
RETAINED = PROTECTED - RELEASE
PHASE = 'batch2_original_flat_fallback_r5_rate_recovery'
NAMED_SLOT = 'B2-B2V2-REASONING-2-04-m4-en'
NAMED_ATTEMPT = '64f1a7e6cc47f89c6bfb5f8394509781ce166f7f647e8931f8569e83afd823e3'
HISTORICAL_KNOWN = 30048421

def package_minima(directory=WORK):
    return read(Path(directory) / 'BUDGET.json')['incremental_provider_hold_minimum_micro']
