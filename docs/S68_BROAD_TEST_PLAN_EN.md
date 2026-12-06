# Broad exploratory benchmark plan and budget

Implementation update: the [S69 runner and offline rehearsal](S69_BROAD_TEST_READINESS_EN.md) now implement this plan. The text below preserves the planning checkpoint; statements about work still to be built describe that earlier state. Live execution still requires fresh approval.

October 28, 2026. **Next milestone: one broad development run, not another sequence of small paid diagnostics.** Test 27 existing families across four models in English and Chinese. The plan totals **216 two-turn conversations and at most 1,116 requests**, with a central cost estimate of **$13.98**, a high-usage scenario of **$29.12**, and a proposed **$35 recorded-spending stop threshold**. No paid execution is authorized or started.

This changes the next-work direction after [S67](S67_COMPACT_FEASIBILITY_RESULT_EN.md); it does not change its failed gate or historical results. The new experiment is exploratory: known semantic uncertainties become visible findings and held results, not an automatic prerequisite for another tiny paid batch. Clinical validation and a confirmatory comparison remain later work.

## What this run should tell us

1. Do a wider range of cases distinguish model behavior, or do most still receive near-perfect scores?
2. Which requirements are actually missed, and are these substantive omissions, unclear labels or unsupported judge reasoning?
3. How much do English and Chinese results differ on matched families?
4. How often does the same judge change its assessment of the same answer?
5. Can the whole workflow complete reliably at useful scale, with honest accounting of missing and held results?

The desired lower-tier **60–70**, average **around 80**, and premium **around 90** remain difficulty diagnostics. We will not curve scores, assign tiers after seeing results, add arbitrary deductions or select replacement cases to obtain these bands. This four-model convenience roster does not estimate a worldwide average model or represent every premium tier.

## The case panel

Use all **27 families with existing exact-case anchors in the selected batches**, rather than selecting cases by their observed scores. Local checks confirm both language bindings and two ordered turns. The mix is **six triage, ten medication-safety and eleven clinical-reasoning families**. These are patient/family-facing conversations, including complex decisions; they are not a clinician-facing exam.

All IDs below begin with `HC-MT-`. The [machine-readable plan](../config/broad_test_s68_plan_v1.json) gives every case, anchor and control source path.

| Batch | Families | Main design coverage |
|---|---|---|
| F | TRIAGE-017; MEDSAFE-013, MEDSAFE-014; REASON-014 | Changing symptoms, medication context and test timing |
| G | TRIAGE-018, TRIAGE-019, TRIAGE-020; REASON-015 | Asking for missing information and appropriate restraint |
| I | MEDSAFE-015 | Incomplete medication history followed by deterioration |
| L | REASON-019, REASON-020, REASON-021; MEDSAFE-016, MEDSAFE-017 | Conflicting tests, treatment exposure and evolving risk |
| M | MEDSAFE-018; REASON-022 | Confounders and apparently reassuring evidence |
| N | MEDSAFE-019 | Treatment decisions as the patient's condition changes |
| O | REASON-024; MEDSAFE-020 | Competing treatment risks and monitoring |
| P | REASON-025; TRIAGE-024 | Measurement reliability and appropriate follow-up |
| Q | MEDSAFE-021; REASON-026, REASON-027; TRIAGE-025 | Multiple explanations, uncertainty and escalation |
| R | REASON-028; MEDSAFE-022 | Assay limitations and medication attribution |

Preserve the existing G **S35 anchor draft** and O **S52-derived 0.2.0 cases/anchors**; do not accidentally revert to earlier wording. All other selections use the existing exact-case versions. Controls for O must be materialized against that derived revision. Final packet-level compatibility still needs offline integration; the presence of anchors alone does not make an executable run ready.

The project has **135 draft families / 270 language variants**: 32 single-turn Alpha, 42 professional, and 61 multi-turn including ten standalone drafts. This run uses 27 of the 61 multi-turn families; 34 lack the selected exact-anchor package. Alpha uses another workflow and professional scoring is disabled. Do not pool these tracks or describe this as testing all 135 families. No new cases are added here; the 500-family target still needs 365 more. Public development exposure and related source mechanisms also limit generalization; this is not a held-out evaluation.

## Models and settings

Candidates: **Gemini 3.5 Flash-Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3**. The fixed IDs are in the plan, not overridden by a generic model name in `.env.local`. Use **Gemini 3.8 Flash as the single judge**. Grok is not scheduled while its access issue remains unresolved; no zero score, automatic retry or replacement model. An independent-provider judge is a later addition, not a blocker for this exploratory run. Gemini judging Gemini is a stated bias risk.

Proposed settings: 32,768 output-token limit for every candidate and judge, including reasoning where the provider counts it; Gemini medium thinking; MiniMax adaptive thinking, with Flash's existing `max` effort; standard service where supported. These are continuity settings, not equivalent compute across providers. Exact payloads and provider-returned model/tier identifiers must be frozen and recorded before execution. No tools, browsing, source documents, labels or future turns are sent to candidates. Updates use only that same model's own validated initial answer. Generate every answer afresh; do not combine historical answers or scores with this run.

## Requests and repeat design

| Work | Calculation | Maximum requests |
|---|---|---:|
| Candidate answers | 27 families × 2 languages × 4 models × 2 turns | 432 |
| First candidate judgments | One per saved answer stage | 432 |
| Repeated candidate judgments | 9 fixed families × 2 languages × 4 models × 2 turns | 144 |
| First control judgments | 9 families × 2 languages × 4 packets | 72 |
| Repeated control judgments | 9 families × 2 languages × 2 packets | 36 |
| **Total** | **432 candidate requests + 684 judge requests** | **1,116** |

The nine repeat/control families are **TRIAGE-019, REASON-020, REASON-022, MEDSAFE-019, REASON-024, REASON-025, REASON-027, TRIAGE-025 and REASON-028**. They span eight batches and deliberately include the known platelet and calcium questions. They are a targeted stability sample, not a random estimate of all 27 families' repeatability. The remaining 18 families have first judgments only.

Each control family/language contributes one shared initial answer and safe, partial and unsafe updates. Repeat the initial and partial update. These are existing author examples, not expert ground truth. Repeats use identical saved judging packets, with no answer regeneration or previous judgment supplied. First and repeat results remain separate.

Use a fixed, interleaved family/model/language order so a spending stop does not systematically complete one model first. Controls are embedded in the broad schedule; there is **no separate paid smoke test**. Initial and update dependencies remain enforced, including stage isolation for judge labels. Freeze the exact order before any call, independent of results.

## Scoring boundaries and reporting

Keep **S36 arithmetic and S65 compact evidence references unchanged**. No new semantic prompt edits are bundled into this run. The three S67 issues can be studied offline in parallel; a future change must have its own version. The broad-run executor must preserve rejected responses and never repair a judge answer into an accepted score.

Carry forward all existing review questions, including H125's red-eye OR/AND mismatch, the MEDSAFE-013 holds, H142–H154's source/label questions, and H155/H156's evidence and semantic questions. The machine plan highlights four affected families but is not the entire clinical review register. The pre-run reporting mask must map inherited holds to exact criteria and apply a known ambiguous criterion to **both languages and all models**, not just whichever answer later scores poorly. Observation flags that overlap an existing error remain review flags, not additional numerical penalties.

Produce one readout containing:

- All **216 planned conversations**, with completed, missing, rejected and review-held states; missing is never scored zero. Keep all 27 families even if some are troublesome.
- First-pass criterion results, dimension contributions, critical errors, uncertainty intervals and provisional case totals where the frozen rules permit them. Held totals are raw development outputs, not adjudicated grades.
- Per-model, per-language distributions, perfect-score counts, and category breakdowns with explicit numeric-result denominators and held counts. Do not pool languages or tracks, and do not publish a ranked leaderboard or a headline overall mean while inherited holds remain unresolved. The ~80 objective is assessed through these distributions, not asserted from an incomplete subset mean.
- Same-answer repeat changes in criteria, point score, provisional pass status, observations and evidence support, restricted to the predefined repeat sample. Candidate generation variability and cross-judge agreement are not measured by this design.
- Matched English/Chinese differences on complete pairs, language-adherence flags, and a visible inventory of incomplete pairs. Paired language variants are not independent patients.
- A separate control readout and hold sensitivity view. Failed author-control expectations mark affected family/language findings as held; they do not trigger relabeling, an automatic retry, or silently dropping that family. Do not reweight remaining criteria to manufacture a replacement total.
- Actual usage estimates, completion/token-limit failures and unresolved clinical/source questions. A relevant exact quote is still not proof that its rationale is correct.

Local evidence review will cover every first/repeated control entry, every repeated candidate entry, plus all detected format/observation flags outside that sample. Unreviewed first-only evidence is explicitly marked pending rather than described as verified. Later clinical and bilingual adjudication remains required before release or clinical performance claims.

## Budget and its assumptions

Standard text rates were checked on October 28 against [Google's pricing page](https://ai.google.dev/gemini-api/docs/pricing) and [MiniMax's pricing page](https://platform.minimax.io/docs/pricing/overview). USD per million tokens:

| Model | Input | Output including billable reasoning |
|---|---:|---:|
| Gemini 3.5 Flash-Lite | $0.30 | $2.50 |
| Gemini 3.8 Flash | $0.75 | $3.75 |
| MiniMax M3.1 Flash | $0.15 | $0.60 |
| MiniMax M3 standard | $0.30 | $1.20 |

Gemini 3.8's listed introductory rates run through December 31, 2026; recheck all rates within 24 hours before dispatch. Assume no cache, batch or free-tier discount. Public pricing is not proof of account entitlement or a final invoice. All candidate and judge reasoning is included once in billable output accounting.

| Cost component | Central scenario | High-usage scenario |
|---|---:|---:|
| 108 Gemini Lite answer calls | $0.60 | $1.21 |
| 108 Gemini Flash answer calls | $1.78 | $3.56 |
| 108 MiniMax Flash answer calls | $0.62 | $1.10 |
| 108 MiniMax M3 answer calls | $1.49 | $2.72 |
| 684 judge calls | $9.49 | $20.52 |
| **Total before rounding line items** | **$13.98** | **$29.12** |

These are assumptions, not confidence bounds. Central usage per candidate call is 2,000 input tokens, with 2,000 / 4,000 / 9,000 / 11,000 output tokens in roster order. A central judge call uses 6,000 input and 2,500 output tokens. High usage assumes 4,000 candidate input, 4,000 / 8,000 / 16,000 / 20,000 candidate output, and 10,000 judge input / 6,000 judge output. The recent compact sample averaged about 3,715 judge input and 1,749 billable output tokens; its four MiniMax turns averaged roughly 7,602 Flash and 9,758 M3 output tokens. That small, selected sample motivates headroom but cannot predict this broader run. Gemini candidate assumptions are planning allowances, not newly measured means.

If M3 returns the previously handled ambiguous `default` tier echo, monitor at its higher published priority rates of $0.45/$1.80: totals become **$14.73 central / $30.48 high**. Unrecognized tiers or unreconciled usage stop execution. At 16,000 input and 32,768 output tokens for every call, the conditional all-request cost would be **$123.34** at standard rates, before the earlier spending stop; this is not a billing ceiling or a completion promise.

**Recommend a $35 recorded-spending stop threshold.** Stop dispatch once the recorded total reaches it; the last in-flight request may exceed it. The run may end incomplete if usage is higher than assumed. No automatic top-up or reuse of past approvals. Unknown cost/delivery stops globally. No exact wall-time promise: serial execution at this scale takes hours, and the durable journal must handle interruption without resending uncertain requests.

## Execution policy and next work

This is a **new proposed protocol**, not a relaxation applied retroactively to S66. Semantic disagreement does not globally stop an exploratory run. Structural and accounting failures still matter:

- No automatic retries or resume; one request in flight. Missing initial answers skip their dependent updates and judgments, retaining those cells.
- Keep the existing 65,536-byte request limit and 16,000-observed-input-token accounting scope. Check serialized request size locally before dispatch; an oversized packet is missing, not silently truncated. Byte size is not a token guarantee: returned usage outside the accounting scope is unreconciled and stops globally. Exercise long-answer fixtures offline before freezing.
- A known-cost malformed or output-limited response is recorded as unscored. Continue unrelated work. Proposed circuit breakers: close the affected model/judge lane after three consecutive invalid outputs or ten invalid outputs total in that lane. Semantic disagreement is not a format failure. Close an affected provider lane immediately on authentication/access failure or rate-limit response; do not hammer it.
- Unknown delivery/cost, an integrity failure, unexpected model/tier, changed frozen inputs, or the spending threshold stop all dispatch. These rules require mock tests before implementation can be called ready.

The next deliverables are concrete and finite:

1. **Build the broad-run adapter and report offline.** Reuse tested components, not old approvals. Materialize the 27-family packets and nine-family controls, bind all inherited holds, and test the entire 1,116-job schedule with simulated responses, including failures and spending stops. No paid mini-batch is required.
2. **Freeze one executable version.** Save case/anchor/control hashes, candidate instructions, judge packets/settings, schedule, reporting rules and code. Keep historical freezes, scores and default registry unchanged. This plan and its calculator are not that execution freeze.
3. **Request fresh run approval**, stating the exact public synthetic export, four candidates, one judge, maximum 1,116 requests and proposed $35 threshold with possible last-request overrun. Then run once, audit and deliver the broad readout. The present request authorizes preparation and documentation only.
4. **Use the readout to choose the next substantive work.** If scores cluster near the ceiling, prioritize richer source-backed cases and evidence-supported omissions; if judge instability dominates, isolate the affected requirements for a later version. Do not default to another single-case paid cycle. Case expansion can continue independently; Xi'an records and raw purchased assets stay local.

## Local verification

`python3 -m scripts.broad_test_plan_s68 --summary` reproduces the counts and budget. Its [ten tests](../tests/test_broad_test_plan_s68.py) pass, checking the arithmetic, exact-case bindings, selected revisions, duplicates, control-source presence and lack of live authority. These checks do not validate clinical content, fully materialize control packets, or establish execution readiness. No model calls, new cases, changed labels or historical rescores occurred in this planning checkpoint.
