# Beta progress: observable contrasts and score availability

November 9, 2026. Offline only. This increment reuses the completed walkthrough;
it does not repeat its acceptance suite, change scores, or contact a provider.

## What is ready

The [readable example](../reports/offline_component_contrasts_v1/README_EN.md)
contains seven controlled contrast pairs in each language, using 24 self-authored
answer/review examples around **one existing criterion**. These are development
fixtures, not 24 new benchmark cases or clinically validated answer labels.

The example distinguishes:

- Equal supported-component counts with different functions.
- Omission, explicit opposing text and contradiction.
- An observed omission versus an unreviewed or uncertain component.
- A complete answer versus an incomplete capture, even when the visible text is identical.
- A reviewed answer versus a missing review.

The three observable components retain exact original English/Chinese source
excerpts and answer citations. Annotations are supplied test inputs; this is not
an automatic semantic judge. No component count becomes a quality score, severity
order or five-level scale. Clinical/bilingual signoff remains deferred. Previously
exposed confirmation data is not relabelled as untouched validation.

## Category scores and missing scores

All 20 saved score cells remain exact, with the original scopes, protocols and
coverage rules. The broader 18-conversation view still shows MiniMax at 18/18 with
overall 95.83; Gemini remains 17/18, so overall and triage are withheld. Gemini's
complete medication-safety and clinical-reasoning topic scores remain 88.89 and
95.28. These are provisional historical results, not newly calibrated scores or
a general ranking. Clinical topics are not the same as quality dimensions.

The added availability view separates point scores, scoring intervals and
missing conversations. Those three counts sum to the original planned count.
A genuine zero is still an observed point. Hard-fail and review flags overlap the
observed counts; they are not extra conversations. Multiple missing reasons may
refer to one conversation and are not summed into multiple failures.

Seven synthetic coverage scenarios retain all six topic/language groups, original
per-language coverage floors, score bounds and missing reasons. Their constants
test mechanics, not model quality. Complete categories remain visible when a
different category is incomplete. No missing score becomes zero, no interval
becomes a midpoint, and no denominator is reduced to make coverage look complete.

## Run locally

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_component_contrasts_v1
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_component_contrasts_v1 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_component_contrasts_v1 --language json
```

This command only prints. It does not require keys, write scores, activate a
runtime or make a provider request. Saved outputs are in
`reports/offline_component_contrasts_v1/`; do not overwrite the verification record.

## Verification and budget

The focused new suite passed **23/23**, with no errors, failures or skips. An
actual JSON CLI execution passed; both language documents were rendered and read
back for review. The verifier took 66.749 seconds. The old acceptance suites and
unfinished hash-reader verification were not run.

Nine forbidden network, credential, database and model-call callbacks recorded
zero calls; the read-only filesystem/network audit recorded no violations.
Before/after preservation checks retained 2,399 earlier protected files, 42
additional accepted pins, all 24 ledgers, and 24 pending-reader/history files,
including all 12 archived failed-reader copies. These groups overlap; do not add
them as unique-file counts. The exact hashes and scope are in
[verification.json](../reports/offline_component_contrasts_v1/verification.json).

New calls, spending, reservations and releases: **zero**. The preserved estimate
plus reserves remains **$39.923258**, with **$10.076742** remaining in the same
$50 allowance. The original $5 reserve remains; the child $1.636413 remains
inside the retained outer $2, counted once. These are estimates, not invoices.

## Separate unfinished work and next steps

The newest direct owner request prioritizes offline scoring/reporting. The
separately approved historical hash-reader correction is **deferred and
incomplete**, not cancelled, accepted or silently retried. Its failed source
archive, edited reader/helper and correction plan are preserved. At inspection,
only the correction plan existed in its output namespace: no correction
preflight or verification outcome. This increment does not consume its bounded
verification allowance or expand its original 50-domain scope.

There is no blocker for this offline reporting path. Remaining work is distinct:

1. Use the contrast questions to draft evidence requirements for a future rubric
   proposal; do not assign new weights from component counts or target-fit to 80/90.
2. Continue the score explanation and category/missing-score views under existing
   arithmetic and coverage rules. Do not repair the historical missing score by
   formatting, imputation or resending.
3. Resume the separate, exact hash-reader correction/verification only as its own
   queued work item. Until verified, it cannot authorize history-based eligibility
   or live recovery. This local verification gap is independent of partner access.

No partner API is required for the first two items. No new clinical, global-history
completeness, runtime-readiness or calibration-completion claim is made.
