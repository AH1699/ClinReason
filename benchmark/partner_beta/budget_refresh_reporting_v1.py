"""Portable source-bound grant-registration snapshot; never a live admission check."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/projections/budget_refresh_v1.json'
SOURCE_SHA='0fa0e405817455018bc8bd6faa00cbbf87cde347d612f35d3b1fce67edf2951a'
def build():
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Budget registration snapshot changed')
    return json.loads(raw)
def render(v,language='en'):
    title='## 新预算阶段（登记快照）' if language=='zh-Hans' else '## Fresh budget epoch (registration snapshot)'
    return title+'\n\n'+f"Effective {v['effective_at']}: fresh allowance ${v['fresh_allowance_usd']}; new reservations ${v['new_reservations_usd']}; available ${v['available_usd']}. Prior retained ${v['preceding_retained_usd']} plus separate older exposure ${v['older_separate_liabilities_usd']} remain protected. Actual charges unknown. No leftover rollover or hold release. This saved snapshot is not a fresh admission check; a paid runner for the new epoch is not installed.\n\n"
