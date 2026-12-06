"""Unsealed review-package paths and write-once helpers; no execution authority."""
from pathlib import Path
from companions.bank_v2_m5.admission import canonical, digest, require
from companions.bank_v2_m5.measurement_prices import save, file_hash
import json
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work/broader-bank-v2/m5-batch2-freeze-v1'
BANK=ROOT/'work/broader-bank-v2'
PRICE_DIR=WORK/'prices/observation-001'
def read(path):return json.loads(Path(path).read_bytes())
