# Beta component work: fixed development probe

Follow-up: the [offline HTTPS integration](HTTPS_OBSERVATION_INTEGRATION_V1_EN.md)
is now tested. This original probe remains closed and uncertain; it was not resumed.

Updated November 10, 2026. This work does not depend on a partner API.

## What is ready offline

The [bilingual contrast example](../reports/offline_component_contrasts_v1/README_EN.md)
contains 14 pairs across English and Chinese, using 24 authored examples. It
separates observable functions instead of treating every mention as a point.
Supporting text, contrary text, conflict, omission, unclear interpretation and
missing review/capture stay distinct. These are development fixtures, not clinical
gold labels or new model measurements. No component count becomes a grade.

The existing scorecard continues to show overall and clinical-topic scores with
complete/planned counts. Missing scores are not zeros. Gemini's timing-excluded
TRIAGE-018 Chinese update remains missing; its broader overall and triage scores
remain withheld. Complete medication-safety and reasoning topics remain visible.
Different generation conditions do not support a model ranking. Quality dimensions
are not silently equated with clinical topics.

## The next bounded measurement

Use the already accepted synthetic English TRIAGE-019 initial answer as data.
Do not resend its original request or generate another candidate answer.

- A: unchanged S36 judge instructions.
- B: the unadopted component-evidence-rationale supplement, keeping the same labels,
  evidence rules, output schema and arithmetic.
- Judge: Gemini 3.8 Flash; order A1, B1, B2, A2; maximum four sequential attempts.
- Aim: inspect within-arm repeat agreement and whether rationales expose the
  original anchor boundary. Four observations cannot establish superiority,
  clinical correctness, score calibration or a new model ranking.

The original public packet and two request bodies remain byte-bound. There are
no retries, replacements, fallback, resume, new holdouts, category patch or scoring
adoption. Previously exposed confirmation remains exposed.

## Readiness and accounting

Eight new fake-file supplier tests and seven new fixed-installation tests passed.
They exercised exact metadata, no environment fallback, claim-before-key access,
the maintained HTTP path, fixed wire order, one-use storage and stop-on-uncertainty.
No real keys or network were used in those tests. Earlier sealed suites were not
rerun. Historical scorer, labels, ledgers and closeouts were not changed.

The existing local credential source is verified by exact file metadata. This
identifies a local capability, not a cloud account, paid balance or backend model
revision. The old enrollment stays closed. The new opaque supplier reads the key
only after the new owned coordinator has durably reserved an exact request; it
never stores the key in an artifact. The installation is restricted to this one
fixed unit and disappears from process memory afterward. Disk evidence remains
consumed, including after an interruption.

[Google's published Standard prices](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
were checked November 10: $0.75 per million text-input tokens and $3.75 per million
output tokens, including thinking, for the posted period through December 31.
The existing conservative scenario yields $1.876824 for four requests; the unit
reserves $2. This is an estimate with cushions, not an invoice or hard billing cap.

The preparation scan found $39.923258 estimated/reserved exposure against the
existing $50 additional budget, leaving $10.076742. A $2 admission would bring the
combined exposure to $41.923258, leaving $8.076742. Every old hold, including the
original $5, stays retained. The actual launch performs a fresh scan before any
reservation; this dated preparation figure is not itself a spending permit.

## Execution status

Offline acceptance is saved in
`data/audit/triage_probe_live_v1_offline_verified.json`. The fixed execution is
closed and independently replay-verified: `guard_or_transport_stop`, one consumed
unknown slot (A1), zero observed wire entries, no response, and zero accepted
judgments out of four. B1, B2 and A2 were not attempted. All four scores are missing,
not zero. Missing wire evidence alone is not a verified provider billing outcome.
The exact run name is `triage-component-probe-v1-four-slots` under
`data/fixtures/shared_operator_v1/`. Despite that inherited folder name, the
actual registration must say `real-project` and `fixture_transport_only=false`.

The saved ledger confirms $41.923258 estimated/reserved exposure and $8.076742
remaining. The new $2 outer reservation is retained in full; the $0.469206 unknown
request reserve is contained within it, not added twice. No usage-based charge
was measurable. No prior hold was released and no historical score was changed.
The closeout is `data/audit/triage_probe_live_v1_closeout.json`.

## Actual blocker and tested next step

The Mac's Python 3.9.6 standard HTTPS constructor uses a module-global class name
in its `super` call. The existing observation wrapper temporarily replaced that
global with a subclass, causing constructor recursion. Executing the exact
observer code offline reproduces `RecursionError` before any socket or request.
The original generic exception capture did not preserve the exception type, so
the actual journal remains unknown: this diagnosis does not rewrite it, release
money or justify resending A1.

A small per-instance observer is now tested offline: it leaves the standard
constructor global intact and does not create an alternative sender. Four new
compatibility checks pass; four readout checks also pass, including withholding
repeat agreement when a judgment is missing. The correction is **not yet installed**
in the sealed live path. Next is offline integration with preserved prior sources,
not restarting this closed unit. No new paid invocation, scoring/category adoption,
or partner-API dependency is introduced. No owner input is needed for that offline
engineering step.

Read-only closed replay:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.partner_beta.triage_probe_readout_v1
```

Its `new_provider_calls` and `new_cost_usd` refer to reading the saved report, not
proof that the original unknown attempt was unbillable. The report has no overall,
category or ranking score and no A/B comparison result.
