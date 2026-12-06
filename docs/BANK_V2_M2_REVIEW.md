# Bank v2 M2 review (Claude), 26 November 2026

Reviewed: `work/bank-v2-pilot-m2/` (checkpoint, seal, plan, bank, requests, pass criteria, baseline, balance and price evidence) and `companions/bank_v2_pilot/`. Batch 1 data used for checks: `work/large-batch1-v1/BATCH1_REPORT.json` and unit captures, and the three explicit-JSON run supplements (`batch1-recovery-v1`, `batch1-backfill-reviews-v1`, `batch1-backfill-tail-v1`).

**Verdict: not yet ready for the paid go.** The preparation is sound and most of it is verified below. Four items need a short reviewed revision of the seal before launch. R1 follows the plan as written. R2–R4 need the owner's agreement because they change or add to approved rules. Keep this checkpoint and make the revision a new sealed version.

## 1. Verified

- **M1 edits.** COMMUNICATION-1-01 F2 now reads "'Desk duties only' is sufficient; naming the excluded duties is optional." The active weak letter (EN/ZH) authorizes unrestricted duties, and that new text is what `ANCHOR_INPUTS.json` sends. The old letter is kept as an unpaid level 2/3 boundary probe. The optional TRIAGE-1-06 wording is applied. M1 is closed.
- **Pilot bank.** All 12 families have the same prompts and rubrics as the signed-off M1 files. The system instruction is identical to bank v1. The bank is flagged development-only and not benchmark-eligible.
- **Candidate requests (72).** Each wire body decodes to the stored body and contains only the v1 system instruction and the family prompt. No rubric, review answer, family ID or authoring field reaches a candidate model. Settings match Batch 1: Opus and DeepSeek at reasoning effort high with a 16,384-token cap, Gemini 3.6 Flash at thinking level high, and single-provider routing with no fallbacks.
- **Anchor requests (96).** The exact authored answer text is on the wire for all 96. Nothing on the wire says reference, weak or expected level. The word hits are standard rubric and schema fields, plus one answer that says "Expected PaCO2". Family IDs and the rubric version string appear in both lanes alike, so judges cannot tell an anchor from a model answer.
- **Budget arithmetic.** $63.966024 first-attempt + $44.828160 replacement capacity = $108.794184. That splits into Google $72.544080, MiniMax $20.802720 and OpenRouter $15.447384. $155.215816 remains under the $300 cap after the $35.99 protected holds. The commitment is above the plan's ~$55 estimate only because it uses full token caps and includes all replacement capacity.
- **Spend forecast.** Batch 1 conservative cost per call averaged $0.033 for the Google judge, $0.019 for MiniMax, about $0.056 for Opus, about $0.025 for DeepSeek and $0.019 for Gemini 3.6 Flash. That gives about $8.70 for the pilot's first attempts, so the $9 forecast and the $13.50 stop are grounded in data.
- **P1–P6 rules (`PASS_CRITERIA.json`).** The rules are faithful to plan section 4.2 and the additions are sound: missing is never zero, P4 is a matched comparison with the original Batch 1 result as primary, P6 uses first attempts, and an anchor family with a missing review is unassessed. Accepted, with R3 added.
- **Runner.** I read the stop rule, the replacement path (one replacement, identical wire bytes, new identity, never after UNKNOWN), the capture path (a rejected review's grade is never extracted) and the balance guard. I reran `companions.bank_v2_pilot.test_runtime` myself on Python 3.9.6: 10/10 pass in 23 s, fixture metrics equal to Codex's (peak concurrency varies with timing, at most one call per provider). The run changed no M2 artifact.

## 2. Required before the go

### R1. Use the more reliable judge output contract (plan E8)

The plan says to choose the more reliable output contract. The pilot uses the explicit-JSON contract (`batch1-explicit-json-output-v1`), but the data favour the original Batch 1 contract (`output_reliability_v1`):

| Contract and sample | MiniMax rejected | Google rejected |
|---|---:|---:|
| Original, all Batch 1 reviews | 26 / 450 = 5.8% | 4 / 449 = 0.9% |
| Explicit-JSON, unselected backfill reviews | 6 / 43 = 14% | 1 / 44 = 2.3% |
| Explicit-JSON, recovery of earlier failures (selected) | 6 / 28 | 0 / 7 |

The explicit-JSON contract tightens the schema (exact inventory counts, at most 8 evidence IDs) and appends serialization text to the judge instruction, which explains the extra rejects. It also leaves the pilot on a different judge protocol from the original Batch 1 baseline that P4 uses as primary. The recovery supplement had to be reported separately for exactly this reason. Owner decision 3 also keeps the judge instructions unchanged.

**Fix:** use the original Batch 1 contract for both judges, with E8's one replacement on top. If there is a technical reason the pilot runner cannot use it, document that reason with numbers in the revision.

### R2. The E7 format stop would likely halt the pilot partway (owner decision)

The stop fires at 5 format rejects among a judge's last 50 physical reviews, replacements included. That threshold sits close to MiniMax's normal reject rate, and its rejects cluster:

- Replaying Batch 1's MiniMax sequence under the original contract, the rule first fires at review 70. The worst 50-review window held 7 rejects.
- Simulating 120 first-attempt MiniMax reviews plus replacements, the stop fires during the pilot about 52% of the time at a 5.8% reject rate and nearly 100% at 14%.

A stop closes the batch and leaves later units unsent. That damages P1–P5 for a problem E8 already handles.

**Proposed:** count **residual** failures instead: slots still rejected after their one replacement. Stop when a judge has 5 or more residual failures among its most recent 50 completed slots (or among fewer, early in the run). A broken contract (for example 50% rejects) still trips this within about 20 slots. P6 is unchanged and still reports the first-attempt rate.

### R3. Seal what a P6 failure means (owner decision)

MiniMax's baseline rate (5.8% under the original contract) is right at P6's 5% threshold, so P6 may fail whatever the authoring rules do. Add this to the sealed decision rule before launch: if P6 fails while P1–P5 pass, adopt the authoring rules as in section 4.3, and fix and re-measure the output contract before M5. A P6 failure alone does not trigger a re-pilot of the authoring rules.

### R4. Make the native balance check workable unattended (owner decision)

E10 currently needs a fresh 15-minute console receipt for Google and MiniMax at every unit boundary. That means the owner at six boundaries, which conflicts with auto-chaining (owner decision 8). Codex was right not to relax this on its own.

**Proposed:**
- At admission, the owner records Google project headroom (with any applicable credit) and MiniMax API credit, each with its observation time.
- Admission requires each figure to cover that provider's full pilot commitment: Google at least $72.55, MiniMax at least $20.81.
- At unit boundaries, these two providers are checked by arithmetic: admission observation minus conservative settled cost minus outstanding reserve must be at least zero. No new receipt is needed.
- Those API keys are not used for anything else during the run.
- OpenRouter keeps its automated 15-minute balance check at every boundary. Today's observation is $56.89 against a $15.45 commitment.

## 3. Timing

- Price evidence expires 27 November at 19:26 EST. The runner re-observes prices automatically at admission and at each unit boundary.
- Google judge prices double on 1 December. Any rate change requires a new quote and seal, and the transition itself expires the evidence. The pilot therefore has to finish before 1 December. Launch by 29 November to leave margin.

## 4. For M5 (not blocking the pilot)

- **Reservation mode.** Reserving the full ceiling at batch admission works for the pilot but not for Batch 2. At the pilot's quote rates, Batch 2 (504 answers, 1,008 reviews, replacement capacity) needs about $510, or about $800 after the 1 December Google price change, against $264 available. Batch 2 needs per-unit rolling reservation inside one batch admission (reserve each unit's ceiling at its boundary, with settled-usage release), or a higher cap. Decide and test this before the runtime freeze.
- **Rubric version string.** The rubric version "bank-v2-pilot-m1-authoring-draft" is visible to judges in both lanes. It is harmless for the pilot; give bank v2 a neutral version string.

## Owner decisions (26 November 2026)

- R1–R3 approved as written.
- R4 approved in this form: the owner makes sure each provider account (Google spending headroom, MiniMax API credit, OpenRouter credit) covers that provider's full worst-case commitment for the whole batch, once at admission. No per-unit console checks. The runner checks native providers at boundaries by arithmetic (admission observation minus conservative settled cost minus outstanding reserve ≥ 0). OpenRouter keeps its automated check. The $300 internal allowance is separate and does not replace provider balances. Per-provider figures for Batches 2 and 3 are set at M5.

## 5. Next step

Codex makes a reviewed revision: R1 now, and R2–R4 once the owner agrees. It reruns the focused tests and preserves this checkpoint. The owner supplies the Google and MiniMax balance observations. Claude does a short check of the revision, and then the owner gives the go, before 29 November.

## Revision 1 check (Claude, 26 November 2026)

Reviewed `work/bank-v2-pilot-m2-r1/` and `companions/bank_v2_pilot_r1/`. **Signed off for the owner's go.**

- R1: all 96 anchor bodies now use the original Batch 1 contract (`output_reliability_v1`); none carries the explicit-JSON serialization text. The 72 candidate requests are byte-identical to the first preparation. E8 still makes one identical-wire replacement and never extracts a rejected grade.
- R2: the stop rule counts residual failures (5 or more among a judge's latest 50 completed slots, also early in the run). UNKNOWN, transport, spend and price stops are unchanged.
- R3: the P6-only exception is in the sealed decision rule; all thresholds and calculation rules are unchanged.
- R4: one owner observation per native account at admission, arithmetic at boundaries, automated OpenRouter checks every unit.
- Tests: I reran `companions.bank_v2_pilot_r1.test_runtime` (Python 3.9.6): 18/18 pass; no artifact changed.

At launch the owner must still give the actual Google and MiniMax figures, with observation times (at least $72.55 and $20.81). The run must finish before 1 December 00:00 UTC (30 November 19:00 EST).
