# Importing a second model without inventing new scores

The offline importer now authenticates **12 saved Gemini 3.5 Flash-Lite answers**
from six bilingual conversations. It preserves the actual Gemini settings and
the initial-to-update history. It also constructs the 12 new Gemini-primary v2
judge requests that would be needed to score those answers under the current
contract. None of those requests has been sent.

The [comparison readout](../reports/saved_import_v1/SAVED_ANSWERS_EN.md) shows the
existing MiniMax M3.1 Flash v2 results beside explicit missing Gemini v2 scores.
Historical S99 scores appear separately. Using the same judge model name does
not make an older evidence contract interchangeable with v2.

## Exactly which answers are imported

Each row contains two real saved answers, initial and update. The event links
point into the closed S74 run, not a new run or a recovery queue.

| Family | Language | Initial event | Update event |
|---|---|---|---|
| HC-MT-MEDSAFE-015 | en | [0108](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0108/reservation.json) | [0124](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0124/reservation.json) |
| HC-MT-MEDSAFE-015 | zh-Hans | [0109](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0109/reservation.json) | [0125](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0125/reservation.json) |
| HC-MT-REASON-019 | en | [0147](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0147/reservation.json) | [0163](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0163/reservation.json) |
| HC-MT-REASON-019 | zh-Hans | [0146](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0146/reservation.json) | [0162](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0162/reservation.json) |
| HC-MT-TRIAGE-024 | en | [0532](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0532/reservation.json) | [0548](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0548/reservation.json) |
| HC-MT-TRIAGE-024 | zh-Hans | [0533](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0533/reservation.json) | [0549](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0549/reservation.json) |

The full benchmark denominator remains **34 families, 68 conversations and 446
criterion-language instances**. The descriptive slice is three families, six
conversations and 36 criterion-language instances. It is not a second complete
measured model. No coverage cutoff or partial-score aggregation was adopted.

## What makes the import trustworthy

The fixed [source inventory](../config/saved_answer_import_v1_sources.json) binds
518 existing files. The S74 tree was checked against the S97a historical receipt.
For each selected event, the importer checks the reservation, historical request
trace, accepted result, raw bytes, byte count, HTTP 200, EOF and live status.
It reconstructs both the original historical request and the model-specific S85
request; their full contexts must agree. Update requests must use that exact
candidate’s accepted initial answer. Only decoder-visible answer text is forwarded.

S74’s reserved payload hash describes **file bytes**. The canonical JSON hash is
recorded separately. Even a whitespace-only change to the saved payload cannot
be excused by semantic JSON equality. Original raw captures remain in place.

The old partial-outcome helper and matcher are unchanged. The new compatibility
rule follows the adopted S99 model-specific conditions: Gemini uses Interactions
with standard tier, store=false, medium thinking and a 32768 output limit;
MiniMax keeps its own chat-completions settings. M3 and M3.1 Flash are not relabeled
as equivalent configurations. The judge contract, source cases, mapping and scorer
must still match exactly.

All 12 prospective judge contexts match the existing `gemini_primary_v2.context`
constructor. They use `gemini-3.8-flash`, Standard Interactions, store=false,
medium thinking, a 32768 cap and `gemini-primary-catalog-ids-v2`. Three separately
supplied planning payload hashes also match. No old S99 judgment was converted.

## How to inspect it locally

These commands only read saved sources and print results:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_answer_import_v1 report --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_answer_import_v1 report --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_answer_import_v1 requests
```

The last command prints the exact prospective requests, including public
synthetic case text, answers and rubrics. It does not submit them. No credentials,
network, database writer or production activation are part of this route.

## Verification and remaining work

**23 distinct focused tests passed:** 22 methods in 60.680 seconds, followed by
one independent all-12 constructor/hash regression in 21.473 seconds. This was
not a full repository suite. Tests cover source/request/capture tampering,
separate hash bases, initial/update dependencies, real model settings, exact v2
compatibility, unknown/consumed identities, fixture separation and the public
offline report/request routes. Mechanical judge fixtures test only the decoder;
they never enter the measured report.

Next, the exact source, payload and decoder bindings need integration into a
separately verified sequential controller. A real cross-unit consumed/unknown
inventory check and atomic claim are still required; the local prospective-ID
overlap check is neither. Fresh prices, conservative request exposure and budget
headroom must be checked before admission. A later unit of at most 12 judgments
within a proposed $2 envelope is only a plan, unreserved and not guaranteed to
finish. This increment neither admits that unit nor starts a successor.

New spending and reservations are **$0**. Estimated/reserved exposure remains
**$35.923258**, leaving **$14.076742** of the original $50. All historical $23 holds
(including the original $5) and the full latest $7.10 envelope remain. Child
costs stay inside that envelope; these estimates are not invoices.

The full baseline remains **96.65 overall**, with **98.21 triage, 96.96 medication
safety and 94.79 clinical reasoning**. Exposed confirmation stays exposed.
Clinical review, bilingual equivalence and partner endpoint access remain separate.

Implementation: [importer](../benchmark/partner_beta/saved_answer_import_v1.py),
[public command](../scripts/saved_answer_import_v1.py),
[tests](../tests/test_saved_answer_import_v1.py),
[passing log](../data/audit/saved_answer_import_v1_tests.txt),
[source-bound readout](../data/audit/saved_answer_import_v1_readout.json),
[preservation receipt](../data/audit/saved_answer_import_v1_verified.json).
