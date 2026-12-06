# Gemini priority coverage and rejected judgment diagnosis

November 6, 2026. One bounded continuation will advance the same 34-family reference panel. It keeps the prior **$23.691346 estimated and reserved exposure**, all old results and the rejected MiniMax first judgment. No billing export or routine owner reapproval is required under the current direct authorization.

## What the rejected judgment means

The MEDSAFE-013 Chinese initial MiniMax judgment was a complete HTTP 200 response with coherent usage. Its packet hash matched. Criterion 3 supplied a `last` evidence endpoint that was absent from the supplied source-bound catalog, which caused the strict decoder rejection.

Criterion 1 supplied a null reference, but that is **permitted here**: its frozen “met” anchor begins with “Avoids”, and S36 permits an empty quote for that absence criterion. Null was not the cause of this rejection. The exact raw response, request, source catalog and first-result status are preserved. No endpoint repair, normalization, retry, replacement or validator change is made. The rejection is an output-integrity failure, not a clinical score.

The 11 accepted conversation scores were revalidated from saved evidence. They span 83.33–100, with six at 100. They cover only three bilingual families, not the full population; their near-ceiling values do not establish independent calibration or typical model performance. The rejected result stays missing, not zero.

Machine-readable diagnosis: `data/audit/partner_beta_rejection_diagnosis_v3.json`.

## Why prioritize Gemini now

S99 already computes each judge separately. Its fixed denominator is 68 language conversations per judge; completing compatible Gemini evidence can produce that judge's provisional overall/category scores without requiring complete MiniMax evidence. A mocked full-Gemini/missing-MiniMax test confirms this behavior without changing the reporting code.

This is scheduling, not a smaller panel or complete two-judge calibration. The prior MiniMax rejection stays null, all never-run MiniMax jobs remain planned/missing, both judge scorecards retain their original denominators, and no weights, pass rules, labels, prompts, model settings or exposure restrictions change.

## Exact bounded unit

Choose the next two wholly unattempted families in each category by frozen manifest order, both languages:

| Category | Families | New candidate calls | Gemini judgments | MiniMax judgments deferred |
|---|---|---:|---:|---:|
| Medication safety | MEDSAFE-014, MEDSAFE-015 | 8 | 8 | 8 |
| Clinical reasoning | REASON-015, REASON-019 | 8 | 8 | 8 |
| Triage | TRIAGE-018, TRIAGE-019 | 8 | 8 | 8 |
| Total | 6 bilingual families | 24 | 24 | 24 |

MiniMax M3.1 Flash remains the candidate, Gemini 3.8 Flash the prioritized judge. Original relative order and logical job identities are retained. With all new judgments accepted, Gemini coverage rises from 6 to 18 of 68; MiniMax remains at 5 of 68. That is progress toward a headline, not a complete headline yet.

## Budget and integration tradeoff

The base is **$23 old reserves plus $0.691346 from the closed practical-v2 unit**, not a reset to $23. The prior $0.074805 token estimate is already inside the old reserves and is not added again. Remaining allowance is **$26.308654**.

This unit may add at most **$3 estimated/reserved exposure**, leaving at least **$23.308654** for partner integration and later work. This deliberately lowers the earlier internal $25 partner floor by at most $1.691346; it does not raise the owner's $50 cap or release historical holds. The remaining reserve supports the existing adapter, initial partner smoke test and a scoped comparison after actual endpoint/model/pricing details arrive; it is not a promise that an unspecified partner model's full panel will cost less than that amount.

Reuse the same published rates, actual serialized-payload scenarios, reasoning-inclusive usage and fee/rounding cushions as practical-v2. Estimates are not invoices or provider-enforced billing ceilings. Missing or unexpected usage/delivery retains the full call reserve and stops the unit. No paid access probe or credential/account change occurs.

Stop between requests after one hour from admission, before a reserve would exceed the unit or aggregate cap, on provider failure, or when existing price evidence expires at **22:00 UTC / 5 p.m. New York EST**. No retry, fallback, resume, replacement, refill or automatic successor. A final in-flight request can finish after the time cutoff; no further request starts.

## Preservation and checks

The shared registry is `work/partner-beta-spending-v3/aggregate.sqlite`. It imports all 36 previously consumed logical requests and their historical physical aliases, carries both prior ledgers' exposure, and checks exact ancestor hashes. Every dispatch reserves atomically under that combined base. A second worker, reminted identity or alternative unit directory cannot reset it. Future work must carry this registry and all ancestors, not create a fresh uncharged budget.

All **26 new offline tests passed**: finite traversal, old/rejected identity exclusion, alternate-registry/directory refusal, concurrent duplicates, omitted prior exposure, timeout/unknown charges, malformed output, no resume, limits/expiry, saved-result integrity and independent judge aggregation. Fixtures use no network or credentials. The full repository suite is not claimed.

New journal: `work/partner-beta-v3/coverage-001`. Read-only replay: `python3 -m scripts.partner_beta_coverage_v3 report`. Old breadth reports, closeout, ledgers and frozen files remain unchanged. Expert review is deferred, and actual partner endpoint/model access remains the external integration gap.
