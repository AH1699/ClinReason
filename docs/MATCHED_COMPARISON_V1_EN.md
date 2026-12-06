# Compare the same cases under the same protocol

The public offline comparison now takes two standardized outcome snapshots and
authenticates each through `partial_outcomes_v1.report`. It reuses the existing
missing-reporting comparison rather than introducing another scoring formula.

Different candidate model names are expected: the model is the comparison
subject. Judge, judge settings, candidate settings, scoring version, case/source
identities and provisional mapping must match exactly. Mixed fixture/measured
inputs and incompatible protocols are rejected. Comparing one subject to itself
is labelled a consistency check, not a model comparison.

## Run locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 saved-status
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 rehearse
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 verify
```

The Python entry point is
`benchmark.partner_beta.matched_comparison_v1.compare(left_snapshot, right_snapshot)`.
These are read-only/offline commands, with no credentials, network or ledger
access. `rehearse` creates in-memory mechanical evidence, not real model answers.
There is no arbitrary-upload trust shortcut and no live activation.

## Read the denominators first

The worked failure fixture has **68 planned conversations**, **67 complete on
each side**, and **66 complete in common**. A failed case on the left is not
necessarily the failed case on the right. The report lists original and common
counts for every topic and language; it preserves both original inventories and
their request states, scores, intervals and safety/review observations.

The mapped common-subset diagnostic keeps the original **446 criterion-language
units**. Only criteria from common complete conversations contribute observed
credit. Items excluded by comparison selection are labelled
`not_in_common_complete_subset`, not misreported as failed provider requests.
Their original delivery/judgment states remain in the adjacent original reports.

There is **no adopted partial overall, dimension difference or ranking**. The
minimum-coverage and partial-aggregation policy remains unselected. Single-primary
mapped credit stays diagnostic; mixed/unmapped items and unmeasured communication
remain distinct. Missingness may select easier or harder cases, so a matched
subset alone does not establish general model superiority. Scoring intervals
retain their bounds; they are not statistical confidence intervals.

## What is actually measured

Only one fully authenticated same-protocol measured candidate currently exists:
MiniMax M3.1 Flash judged by Gemini 3.8 Flash, with 68/68 complete conversations
and canonical overall 96.65. `saved-status` explicitly reports that a second
measured model is absent. Fixture success does not fill that gap, and older
different-protocol scores are not pooled into this comparison.

The 106-test focused suite passed: 18 new comparison tests plus 88 retained route
and reporting tests. The full repository suite and live provider compatibility
were not run. Both preceding seals and all 18 historical ledgers are preserved.

This increment made **0 paid calls**, incurred **$0 new cost** and added **$0
reservations**. Exposure remains **$28.823258**, leaving **$21.176742** of the
original additional $50. All $23 historical holds, including the original $5,
remain. Estimates are not invoices.

Next work is tracked in `DEVELOPMENT_QUEUE_UNBOUND.md`: keep the local operator
guide current, then resolve the concrete measured-input/production-binding gaps.
Clinical review and partner access remain deferred. No new policy adoption,
paid run, score fitting or automatic retry is implied by this implementation.
