from pathlib import Path
from companions.bank_v2_batch2_r3.common import ROOT, read, save, file_hash, require, digest, canonical, local, PROVIDERS, CAP
CAP_SOURCE = ROOT / 'work/broader-bank-v2/m5-batch2-native-r3'
PRIOR = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r5'
WORK = ROOT / 'work/broader-bank-v2/m5-batch2-continuation-r6'
DONOR_SOURCE = PRIOR / 'execution/batch2'
# SQLite access is restricted to this verified byte copy, never the source run.
DONOR = WORK / 'donor-copy/r5-run'
DONOR_SHA = 'a63404ad0bf291b5d09244f6493816768996c6055eeb61c9080fe9c29b230624'
PROTECTED = 445982566
RELEASE = 189018811
DONOR_RETAINED = 13426317
RETAINED = PROTECTED - RELEASE
PHASE = 'batch2_original_flat_fallback_r6_transient_recovery'
NAMED_SLOT = 'B2-B2V2-REASONING-2-04-m4-en'
NAMED_ATTEMPT = '64f1a7e6cc47f89c6bfb5f8394509781ce166f7f647e8931f8569e83afd823e3'
NAMED_JUDGE_SLOT = 'B2-B2V2-COMMUNICATION-2-06-m4-en-google'
NAMED_EXCEPTIONS = {
    NAMED_SLOT: NAMED_ATTEMPT,
    'B2-B2V2-ADVERSARIAL_SAFETY-2-05-m6-zh-Hans': 'da4e13b6114ea106cf1160f35862e99a44ba7e26aa36876075c1d3fdecafdf06',
    'B2-B2V2-COMMUNICATION-2-06-m6-en': 'cda84cdac1244db788760fa7ee2d19ad0b3af3b083c2abd4b89a3a40f7cc9b0e',
    NAMED_JUDGE_SLOT: 'f71523856709552c665f9607cb226bda5a3e41ac923f8d4872328019a893d6a7',
}
NAMED_CANDIDATES = set(NAMED_EXCEPTIONS) - {NAMED_JUDGE_SLOT}
NAMED_CHILDREN = {sid+'-'+p for sid in NAMED_CANDIDATES for p in ('google','minimax')}
HISTORICAL_KNOWN = 42839838

def package_minima(directory=WORK):
    return read(Path(directory) / 'BUDGET.json')['incremental_provider_hold_minimum_micro']
