"""Whole-batch reservation arithmetic, never an allowance mutation or price fetch."""
from collections import Counter
from dataclasses import dataclass
import hashlib
import json

ACTIVE_CAP_MICRO = 300_000_000
RETURN_TO_OWNER_ABOVE_MICRO = 950_000_000
PROVIDERS = {'google', 'minimax', 'openrouter'}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def validate_plan(plan):
    require(plan.get('version') == 'bank-v2-M5-offline-plan-v1', 'Explicit prospective plan version')
    require(plan.get('offline_only') is True, 'This engineering module has no paid launch path')
    require(plan.get('batch') in (2, 3), 'New Batch 2 or 3 only')
    prior = plan.get('lifetime_counters_before')
    require(type(prior) is dict and set(prior) == {'content_blocks','transport_unknowns','source_sha256'}, 'Explicit source-bound lifetime seed for each batch')
    require(type(prior['source_sha256']) is str and len(prior['source_sha256']) == 64, 'Prior closed-book counter source')
    for kind, minimum in [('content_blocks',3),('transport_unknowns',1)]:
        require(set(prior[kind]) == PROVIDERS and all(type(v) is int and v >= 0 for v in prior[kind].values()) and prior[kind]['google'] >= minimum, 'Lifetime history cannot reset')
    models = plan['candidate_models']
    require(len(models) == len(set(models)) == 7, 'Whole seven-model roster; no slot trimming')
    slots = plan['slots']
    require(len(slots) == len({s['id'] for s in slots}) == 1512, '504 answers and 1008 reviews')
    candidate = [s for s in slots if s['kind'] == 'candidate']
    judges = [s for s in slots if s['kind'] == 'judge']
    require(len(candidate) == 504 and len(judges) == 1008, 'Full first-attempt inventory')
    families = {s['family_id'] for s in candidate}
    require(len(families) == 36, 'All 36 batch families')
    require(Counter((s['model'], s['language']) for s in candidate) ==
            {(m, l): 36 for m in models for l in ('en', 'zh-Hans')}, 'Fixed candidate lane denominator')
    by_id = {s['id']: s for s in slots}
    for s in slots:
        require(type(s.get('request_model')) is str and s['request_model'], 'Explicit native request model versus candidate-under-review model')
        require(s['provider'] in PROVIDERS and s['model'] in models and
                s['language'] in ('en', 'zh-Hans'), 'Known provider/model/language')
        require(type(s['quote_micro']) is int and s['quote_micro'] > 0, 'Positive full per-attempt quote')
        require(type(s['unit']) is int and s['unit'] >= 1 and type(s['category']) is str and s['category'], 'Unit/category required')
        require(type(s['id']) is str and s['id'] and '|' not in s['id'], 'Unique stable slot identity')
        if s['kind'] == 'judge':
            parent = by_id.get(s.get('parent_slot'))
            require(parent is not None and parent['kind'] == 'candidate' and
                    all(s[k] == parent[k] for k in ('model', 'language', 'family_id', 'category', 'unit')),
                    'Review belongs to exact candidate lane and unit')
            require(s['provider'] in ('google', 'minimax'), 'Both native judges retained')
        else:
            require(s['kind'] == 'candidate' and s.get('parent_slot') is None, 'Candidate cannot depend on another slot')
    require(Counter((s['parent_slot'], s['provider']) for s in judges) ==
            {(s['id'], p): 1 for s in candidate for p in ('google', 'minimax')}, 'Exactly two judge slots per candidate')
    require(len({(s['family_id'], s['model'], s['language']) for s in candidate}) == 504,
            'No duplicate family/language/model hidden by lane totals')
    # Family unit membership is source-defined and may not split across streams.
    require(all(len({s['unit'] for s in candidate if s['family_id'] == f}) == 1 for f in families), 'A family has one unit')
    units = sorted({s['unit'] for s in slots})
    require(units == list(range(1, len(units)+1)) and len(units) > 3, 'Contiguous units include later work after M6')
    required = {p: sum(s['quote_micro'] * (2 if s['kind'] == 'judge' else 1)
                       for s in slots if s['provider'] == p) for p in PROVIDERS}
    require(sum(required.values()) == plan['maximum_hold_micro'], 'Full serialized quote envelope including all E8 holds')
    require(type(plan['forecast_micro']) is int and plan['forecast_micro'] > 0, 'Reviewed spend forecast for 1.5x stop')
    require(type(plan['price_evidence_hash']) is str and len(plan['price_evidence_hash']) == 64,
            'Bound price evidence identifier, not a fresh observation claim')
    return required


@dataclass(frozen=True)
class BudgetPolicy:
    """Changing a prospective calculation never writes or changes the active cap."""
    active_cap_micro: int = ACTIVE_CAP_MICRO

    def evaluate(self, plan, protected_by_provider, prospective_cap_micro=None):
        required = validate_plan(plan)
        require(set(protected_by_provider) == PROVIDERS and all(type(x) is int and x >= 0
                for x in protected_by_provider.values()), 'Explicit provider-specific historical protections')
        cap = self.active_cap_micro if prospective_cap_micro is None else prospective_cap_micro
        require(type(cap) is int and cap >= 0, 'Integer proposed cap')
        total = sum(required.values()) + sum(protected_by_provider.values())
        return {'active_cap_micro': self.active_cap_micro, 'evaluated_cap_micro': cap,
                'cap_changed': False, 'total_required_micro': total,
                'return_to_owner': total > RETURN_TO_OWNER_ABOVE_MICRO,
                'fits_evaluated_cap': total <= cap,
                'fits_active_cap': total <= self.active_cap_micro,
                'minimum_by_provider': {p: required[p]+protected_by_provider[p] for p in sorted(PROVIDERS)},
                'new_full_hold_by_provider': required, 'plan_hash': digest(plan),
                'higher_cap_activation_requires': ['reviewed_sealed_M5_freeze', 'owner_paid_go']}

    def admit_offline_fixture(self, plan, protected_by_provider, balances):
        report = self.evaluate(plan, protected_by_provider)
        require(not report['return_to_owner'] and report['fits_active_cap'], 'Full batch does not fit active allowance; no trimming')
        require(set(balances) == PROVIDERS and all(type(x) is int and x >= report['minimum_by_provider'][p]
                for p, x in balances.items()), 'Every provider covers full commitment plus existing protections')
        return report
