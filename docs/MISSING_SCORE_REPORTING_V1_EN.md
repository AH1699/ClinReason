# Missing scores and partner handoff

The prospective reporting mechanics are implemented offline. They can show exactly which planned units are complete, why others are missing, and whether two models have a comparable common subset. **No coverage threshold or new aggregation policy is active.** The completed Gemini-primary v2 baseline stays unchanged at 68/68 and 96.65.

## What the implementation does

[The isolated module](../benchmark/partner_beta/missing_reporting_v1.py) does not call models, write budgets, recover failures or regrade answers. It consumes an explicit planned family-language inventory and saved S36 conversation scores. Both candidate and judge results must be accepted in both stages; a partial conversation cannot contribute a score.

Each record retains case identity, language, candidate model, judge, protocol version, settings/scorer bindings and original safety/review flags. Missing reasons distinguish rejected output, unknown delivery, known not dispatched, dependency blocking, an absent record with delivery not inferred, and an absent saved aggregate. Missing values never become zero. Original intervals stay intervals; they are not replaced by midpoints or dropped to produce a point score.

The [pending configuration](../config/missing_reporting_v1.pending.json) deliberately contains **null** per-language minima, arithmetic and interval choices. Category weights stay one third each and languages one half each. `preview` returns inventories with numeric activation blocked unless an exact policy/run binding is trusted. The adoption registry ships empty. `fixture_only=True` permits clearly labelled offline demonstrations; it is not a production approval. No existing runner imports this module, and no new method has been applied to completed v2 scores.

## The one decision needed before activation

Adopt or revise **one prospective coverage-and-arithmetic bundle**, including interval handling and common-case comparison. The existing illustrative 90% proposal would mean:

| Category | Planned in each language | Illustrative minimum in each language |
|---|---:|---:|
| Triage | 7 | 7 |
| Medication safety | 13 | 12 |
| Clinical reasoning | 14 | 13 |

Under that proposed bundle, average complete valid conversation scores within each language, average the two languages equally, and combine categories equally only when every language/category meets its floor. Include original valid intervals as bounds. For comparisons, apply the same floors to the **common complete subset against the original planned denominator**. Label any partial-coverage result provisional and show counts, reasons, protocols and safety flags.

The 90% figure remains illustrative, not a validated cutoff. The implied minimum 64/68 is a consequence of six language/category floors, **not a 95% global gate**. Keeping 100% coverage is an alternative. There is no silent default or fallback to pooled-language eligibility. Choosing the exact bundle changes which future results receive a headline and therefore is a measurement decision, not routine call approval.

## Tests and use

The 24 focused fixture tests cover closed activation, null configuration, both-stage and candidate dependencies, per-language floors, no global percentage gate, equal language/category weighting, interval propagation, safety flags, original comparison denominators, protocol/case mismatch, duplicate records and input preservation. The fixture's 90% examples are demonstrations, not an adopted policy.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_missing_reporting_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_interpretation_v1 --check data/audit/beta_saved_interpretation_v1.json
```

For an integration, construct the normalized `planned`, `records` and `protocol` inputs, then call `preview`. Candidate settings bindings should cover equivalent sampling/output settings, excluding candidate model identity; model identity is labelled separately. `compare` keeps both model labels, checks compatible protocols, finds common complete units and preserves planned denominators. There is no rank or clinical pass claim. Live integration awaits an adopted policy binding and separately verified partner access; no caller-supplied approval flag can activate a policy.

## What is needed from the owner or partner

1. Decide the single coverage bundle above through CC before activating partial-coverage headlines. Ordinary authorized calls do not need repeated approval.
2. Provide the actual partner endpoint, exact model name/version, request/response API specification, authentication method, usage accounting, published prices/fees, limits and secure credential access. Do not put secret keys in chat or these documents. A confirmed access date and technical contact are useful; this task will not contact them itself.

Access target: **November 10, 2026, 22:00 UTC / 5:00 p.m. New York EST**. Beta handoff target: **November 13, 2026, 01:24 UTC / November 12, 8:24 p.m. EST**. After access, bind the gated runner to the real configuration and verify one bounded end-to-end flow within the remaining budget. Delayed access threatens live compatibility verification, not the saved report or offline reporting work.

No new paid calls, reservations or releases in this milestone. Exposure remains **$28.708905**, available **$21.291095** under the same $50 cap; all $23 historical holds, including the original $5, remain. These are conservative estimates and reserves, not invoices. The existing $50 authority remains the routine-call boundary; this reporting configuration does not add spending authority.

## Documentation pointer limitation

Both `CURRENT_STATUS.md` and `README.md` appear in retained audit/source bindings. Replacing the old status content—even with an archived copy—would break historical replay guards. They are preserved unchanged. Use [the current landing page](../CURRENT_STATUS_BETA_HANDOFF.md), [gated integration status](../CURRENT_STATUS_GATED_V3.md), and [v2 results](GEMINI_PRIMARY_V2_RESULT_EN.md). The old root status describes the earlier 30-call checkpoint and its balance, not today's totals. No frozen receipt or source guard was rewritten to hide that discrepancy.
