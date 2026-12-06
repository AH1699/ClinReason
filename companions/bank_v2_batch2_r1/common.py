from pathlib import Path
from companions.bank_v2_batch2_m5.common import ROOT,read,save,file_hash,require,digest,canonical
BASE=ROOT/'work/broader-bank-v2/m5-batch2-freeze-v1'
WORK=ROOT/'work/broader-bank-v2/m5-batch2-native-r1'
PROVIDERS=('google','minimax','openrouter')
PROTECTED=283964212
RELEASE=71425506
RETAINED=PROTECTED-RELEASE
CAP=947203378
PHASE='batch2_original_flat_fallback_r1'
REVIEW='docs/BANK_V2_BATCH2_FREEZE_PROPOSAL_REVIEW.md'
REVIEW_SHA='5bfaa4d3a5c08c4a37f17558428d4035a0b4b2772996a81d5d499e43ec4e1e64'

def local(root,rel):
 p=(Path(root).resolve()/rel).resolve();require(p.is_relative_to(Path(root).resolve()),'Path escapes workspace');return p
