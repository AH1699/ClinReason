from pathlib import Path
from companions.bank_v2_batch2_m5.common import ROOT,read,save,file_hash,require,digest,canonical
BASE=ROOT/'work/broader-bank-v2/m5-batch2-freeze-v1'
WORK=ROOT/'work/broader-bank-v2/m5-batch2-native-r3'
PROVIDERS=('google','minimax','openrouter')
PROTECTED=283964212
RELEASE=71425506
RETAINED=PROTECTED-RELEASE
CAP=947203378
PHASE='batch2_original_flat_fallback_r3'
REVIEW='docs/BANK_V2_BATCH2_FREEZE_CHECK_1.md'
REVIEW_SHA='f71e8302ae86a8e8c152a1d37aa2cc41a826b5b14f9d135b94af983394fb1d7e'
PRIOR_ACTIVATION='work/broader-bank-v2/m5-batch2-native-r2/CAP_ACTIVATION.json'
PRIOR_ACTIVATION_SHA='4b3da83d3c3dde3e8afb1a92dacbc4866c53b08e2fab0c1a96aff645dcb49b36'
MINIMA={'google':590433120,'minimax':93612240,'openrouter':50619312}

def local(root,rel):
 p=(Path(root).resolve()/rel).resolve();require(p.is_relative_to(Path(root).resolve()),'Path escapes workspace');return p
