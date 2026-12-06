"""Keep native balance arithmetic; cover the future router phase at first gate."""
from companions.bank_v2_pilot_c2.preflight import (
    refresh_public, observe_router_credit, guard, admit_native_balances, native_arithmetic,
)
from companions.bank_v2_pilot_c2 import preflight as previous


def remaining_capacity(plan,rows):
    result=previous.remaining_capacity(plan,rows)
    result['openrouter']+=plan.get('prior_retained_capacity_by_provider_micro',{}).get('openrouter',0)
    return result
