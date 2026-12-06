# Shared execution and saved-report join — offline acceptance plan

This extends the completed [observable scoring walkthrough](OFFLINE_SCORING_WALKTHROUGH_EN.md). That example separates evidence of individual answer behaviors from the existing arithmetic and from historical model results. It does not turn component counts into a new grade.

This document describes the frozen test plan, not a passing result. The additive acceptance receipt and closeout will record the outcome. No provider, partner API, secure supplier or real financial entry is authorized by this milestone.

## What this joins

The accepted `OwnedCoordinator` supplies storage and financial authority. A new registry/runtime adapter presents that coordinator to the existing `gated_controller_v3.execute_unit` and `gated_http_v1.HTTPAttempt`. It is not a wrapper around the old fixture runner or FixtureStore.

The same registry observes exact claim, single-use send, request bytes and response capture. Known closure binds the authoritative request rows, pre-claim plan and append-only exchange journal. A versioned archive reader verifies the original local producer, file identities, checksums, coordinator event history and closure before calling the existing pure scorer and report construction. It never enrolls the archive for execution.

The archive is authenticated within the existing trusted-local-host boundary. Hashes do not establish hostile-host attestation or a remote signature. Private installation files are retained for independent saved-data verification; runtime authority is removed after execution. Copying a directory or presenting caller-generated hashes does not create an accepted run.

## Fixed acceptance

One fail-fast invocation, exactly 20 declared tests, one temporary coordinator and two synthetic runs:

| Run | Planned panel | Maximum synthetic attempts | Expected fixture outcome |
|---|---|---:|---|
| `owned-shared-join-a` | 34 families, 68 conversations, 272 stages | 272 | 272 accepted; all conversations complete |
| `owned-shared-join-b` | Same original panel and order | 5 | Four accepted, one unknown; first conversation retains an interval, 67 missing |

The second run uses a distinct fictional candidate identity and original frozen settings. Slot 1 has the built-in `unclear` judge fixture; slot 4 has a synthetic timeout. There are no retries, replacement attempts or extra lifecycles for negative checks. Fictional outer envelopes of $8 and $2 live only in the isolated store, not the project budget.

The 20 tests also cover pre-claim refusal, concurrency, candidate-visible history, claim-before-fake-supplier ordering, account/byte binding, runtime cleanup, fresh-interpreter archive reopening, tamper refusal, no resume, missing/interval retention, unchanged category floors, original-denominator comparison and bilingual rendering. Temporary tampering is limited to newly created acceptance archives and their exact bytes are restored. It never touches historical files.

The panel, prompts, labels, judge, scorer, settings, order and stage visibility remain unchanged. Topic/language floors stay triage 7/7, medication safety 12/13, clinical reasoning 13/14 for both English and Simplified Chinese. Missing is not zero; a scoring interval is not a point estimate or confidence interval. No midpoint, denominator shrinkage, score targeting or post-exposure tuning is permitted.

An unexpected or material failure stops this acceptance. Preserve its start marker, output, temporary store and receipt; do not repair sources and rerun, start a replacement lifecycle or promote partial output as accepted evidence.

## Operator interface after a successful receipt

```sh
python3 -m scripts.shared_operator_v1 report owned-shared-join-a --language en
python3 -m scripts.shared_operator_v1 report owned-shared-join-b --language zh
python3 -m scripts.shared_operator_v1 compare owned-shared-join-a owned-shared-join-b
```

JSON is the default report language. Reports retain the existing canonical scorecard, topic/language aggregation, criterion diagnostics, stage safety, request states and missing reasons. The partial run cannot produce an overall score or eligible overall comparison. Simulated perfect scores are pipeline test inputs, not measured model performance.

## Exact readiness limits

The prospective real entry and runtime share the registry, coordinator and existing sender. Actual installation and transport catalogues remain empty; complete real-history exclusions, authenticated account/route/opaque supplier bindings and current price evidence are absent. None is manufactured by this test.

There is also an explicit **code gap**, separate from those activation requirements: real-domain archive/report admission and live-origin rendering/comparison are not implemented or accepted. `REAL_ARCHIVE_READY=False` blocks prospective real execution before any claim, even if a future installation were supplied. The current authenticated archive and renderer support only these synthetic runs. This milestone must not be described as end-to-end live beta readiness or partner compatibility.

Actual baseline before acceptance: $39.923258 estimated/reserved, $10.076742 remaining from the same $50 additional budget. The original $5 hold stays included; the $1.636413 child amount is already inside the $2 retained envelope. These are estimates, not invoices. Sources are refreshed read-only before and after; new actual calls, claims, cost, reservations and releases must all remain zero.
