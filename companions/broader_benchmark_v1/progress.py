"""Snapshot saved records only; never a process-liveness or final-verification claim."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def snapshot(batch, root=ROOT):
    work = Path(root) / f'work/broader-batch-{batch}'
    run = work / 'run'
    outcomes = Counter()
    token = Decimal(0)
    conservative_micro = 0
    known = 0
    for path in sorted(run.glob('capture-*.json')):
        value = json.loads(path.read_text())
        evaluation = (value.get('capture') or {}).get('evaluation')
        if not evaluation:
            outcomes['no_saved_evaluation'] += 1
            continue
        outcomes[evaluation['outcome']] += 1
        accounting = evaluation.get('accounting')
        if accounting and accounting.get('estimate_micro') is not None:
            known += 1
            conservative_micro += accounting['estimate_micro']
            token += Decimal(accounting['token_estimate_usd'])
    admitted = json.loads((run / 'ADMITTED.json').read_text()) if (run / 'ADMITTED.json').exists() else None
    return {'batch': batch, 'saved_capture_count': sum(outcomes.values()), 'saved_outcomes': dict(outcomes),
            'captures_with_cost_estimates': known, 'saved_token_estimate_usd': str(token),
            'saved_conservative_estimate_usd': str(Decimal(conservative_micro)/1000000),
            'admitted_hold_usd': str(Decimal(admitted['hold_micro'])/1000000) if admitted else None,
            'closed_record_present': (run/'CLOSED.json').exists(),
            'verification_present': (work/'VERIFICATION.json').exists(),
            'process_liveness_established': False, 'final_verification_claimed': False,
            'actual_charges_unknown': True, 'ledger_accessed': False}

if __name__ == '__main__':
    import sys
    print(json.dumps(snapshot(int(sys.argv[1])), indent=2))
