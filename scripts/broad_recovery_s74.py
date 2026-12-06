"""Price-fresh binding for approved S73 scope; execution/scoring remain S73.

The earlier freezes and rehearsal remain reproducible. Refresh is permitted only
when official price evidence exactly matches the already approved accounting.
"""

from copy import deepcopy
from pathlib import Path

from scripts import broad_recovery_s73 as previous

old = previous.old
Core, Decimal, TICKS = previous.Core, previous.Decimal, previous.TICKS
POLICY = deepcopy(previous.POLICY)
load_parent, tree_binding = previous.load_parent, previous.tree_binding
VERSION = "s74-price-refreshed-s73-continuation-v1"
FREEZE = "config/broad_recovery_s74_frozen_v1.json"
PRICES = "config/broad_pricing_s74_2026-10-30.json"
FILES = (PRICES, "scripts/broad_recovery_s74.py", "scripts/broad_continue_s74.py", "tests/test_broad_recovery_s74.py")


def check_prices(evidence, spec):
    fixed = {"version": "s74-unchanged-broad-pricing-refresh-v1", "sources": spec["budget"]["sources"],
        "models": spec["candidates"], "m3_default_echo_monitoring_rates": spec["budget"]["m3_default_echo_monitoring_rates"],
        "currency": "USD", "cache_discount_used": False, "output_includes_thinking": True,
        "account_entitlement_verified": False}
    if (not isinstance(evidence, dict) or set(evidence) != set(fixed) | {"verified_at", "evidence_note"}
            or any(evidence[k] != v for k, v in fixed.items())
            or not isinstance(evidence["evidence_note"], str) or not evidence["evidence_note"].strip()
            or spec["judge"] != spec["candidates"][1]
            or old.stamp(evidence["verified_at"]) <= old.stamp(spec["budget"]["pricing_checked_at"])):
        raise ValueError("Pricing refresh must confirm identical approved accounting and models")
    return deepcopy(evidence)


def snapshot(root):
    root = Path(root).absolute()
    frozen = previous.checked_freeze(root)
    spec = old.read(root/"config/broad_test_s68_plan_v1.json")
    price = check_prices(old.read(root/PRICES), spec)
    value = deepcopy(frozen)
    value.update(version=VERSION, s73_protocol_sha256=old.inputs.sha(frozen),
        pricing_verified_at=price["verified_at"], pricing_refresh=price,
        scope_changed=False, accounting_rates_changed=False)
    value["files"].update({previous.FREEZE: old.digest((root/previous.FREEZE).read_bytes()),
        **{p: old.digest(old.pilot.public_path(root, p).read_bytes()) for p in FILES}})
    return value


def checked_freeze(root):
    value = snapshot(root)
    if value != old.read(Path(root)/FREEZE):
        raise ValueError("Price-refresh continuation code, source or protocol changed")
    return value
