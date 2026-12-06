from pathlib import Path
from companions.bank_v2_pilot_c2.common import encoded, sha, digest, read, save, require, VerifiedSources, FIELDS, PROVIDERS
ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT/'work/bank-v2-pilot-round3-m2'
M1 = ROOT/'work/bank-v2-pilot-round3-m1'
PARENT = ROOT/'work/bank-v2-pilot-round2-m2-r1'
PRICE_DIR = WORK/'prices/observation-002'
