from pathlib import Path
from companions.bank_v2_batch2_m5.common import ROOT,read,save,file_hash,require,digest,canonical
BASE=ROOT/'work/broader-bank-v2/m5-batch2-freeze-v1'
WORK=ROOT/'work/broader-bank-v2/m5-batch2-native-r2'
PROVIDERS=('google','minimax','openrouter')
PROTECTED=283964212
RELEASE=71425506
RETAINED=PROTECTED-RELEASE
CAP=947203378
PHASE='batch2_original_flat_fallback_r2'
REVIEW='docs/BANK_V2_BATCH2_NATIVE_R1_REVIEW.md'
REVIEW_SHA='84735858c08c0dddbece4e13e5d5d1ae1cd8c2371a79abe945f3a1c33d7f1eaf'
MINIMA={'google':590433120,'minimax':93612240,'openrouter':50619312}

def local(root,rel):
 p=(Path(root).resolve()/rel).resolve();require(p.is_relative_to(Path(root).resolve()),'Path escapes workspace');return p
