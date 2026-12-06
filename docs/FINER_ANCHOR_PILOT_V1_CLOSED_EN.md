# Finer-anchor pilot v1 — closed, technically inconclusive

Closed November 6, 2026, 8:00:50 p.m. EST / November 7, 01:00:50 UTC. The fixed design and all saved outputs are preserved. No retry, repair, resumption or successor was run.

## Outcome

| Item | Verified result |
|---|---:|
| Planned maximum requests | 16 |
| Dispatched / provider-completed | 1 / 1 |
| Accepted judgments | 0 |
| Rejected judgments | 1 |
| Never dispatched | 15 |
| Skipped/replaced/refilled | 0 |
| Repeat pairs available | 0 of 4 |

The first Google response was HTTP 200, exact model `gemini-3.8-flash`, status `completed`, with coherent usage. It failed the frozen output validator because the two graded rows set `boundary_concern` to the string `"none"`; the validator requires an empty string for a grade.

This exposes a contract inconsistency in **our interface**: the schema admitted a string and the prose did not explicitly spell out the required empty-string representation. The strict local rule then rejected a semantically “no concern” representation. It was not a provider outage, quota error or unknown charge. The controller correctly stopped instead of silently normalizing or retrying.

The raw response contains ordinal values 2 and 4, but neither is an accepted score. They do not establish that the finer scale discriminates better, that the existing 100s are wrong, or that the new clinical boundaries are valid. All 12 primary judgments remain missing from accepted-result reporting: 40 planned criterion instances, zero accepted ordinal points or intervals. Thirty instances also have unresolved anchors by design; those categories overlap and are not additive. None of the six conversations becomes numerically eligible. The four negative controls and four repeat requests were not reached.

## Budget closeout

Reported usage: **2,754 input + 537 output + 0 thought = 3,291 tokens**. At the frozen public prices, token estimate is **$0.004080**. Adding the agreed 30% and $0.01 cushion gives **$0.015304** estimated/reserved exposure for this call. This is not an invoice.

| Budget item | USD |
|---|---:|
| Prior aggregate, unchanged | 28.708905 |
| This unit's accounted exposure | 0.015304 |
| Current cumulative estimate and reserves | **28.724209** |
| Remaining within the same $50 | **21.275791** |
| Historical holds retained, included above | **23.000000** |
| New unknown-charge reserve | 0.000000 |

The new unit's unused $5.984696 capacity is no longer reserved after verified close. No historical hold, including the original $5, was released. Earlier estimates are not counted again. The old complete run, ledgers, scorer, frozen 34-family panel and exposed-confirmation restrictions remain unchanged.

## What happens next

The finer protocol stays experimental and closed. A future separately versioned interface could explicitly encode “no concern” consistently in both instructions/schema and validator, with fixtures for that representation **before** new evaluation. This is a prospective note, not a patch, approval, new run or normalization of this rejected result. No anchors will be tuned against this output.

Continue the stable full-coverage beta using canonical S36/v2: overall and three topic scores, explicit coverage, and same-version matched-case comparisons when another model has comparable results. Quality-dimension scores remain withheld where mapping/coverage is insufficient. Do not delay the beta for another finer-score cycle.

The real external dependency is partner endpoint/model/access information. The target remains November 10, 5 p.m. EST for access and November 12, 8:24 p.m. EST for beta. The separate partial-coverage cutoff remains inactive pending its policy decision; it is not required for the existing complete-input result. Clinical review stays deferred. The four-priority/two-held [expansion backlog](CASE_EXPANSION_BACKLOG_V1_EN.md) is separate from the fixed beta.

Evidence: [frozen design](FINER_ANCHOR_PILOT_V1_EN.md), [admission](../data/audit/finer_anchor_pilot_v1_admission.json), [saved-only replay](../data/audit/finer_anchor_pilot_v1_closed_replay.json), [terminal record](../work/finer-anchor-pilot-v1/terminal.json). Runtime guards and 93 offline tests passed before dispatch; this result is a live compatibility failure, not an offline test failure.
