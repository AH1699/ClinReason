# Broad test readiness and live run handoff

Live update: the approved $35-threshold run closed at request 55 on Google HTTP 503 with unknown cost. See [the saved result](S70_BROAD_TEST_RESULT_EN.md). The preparation results below remain the earlier offline checkpoint, not current live-run status or reusable approval.

The broad-test runner is built, and its full schedule has completed an offline rehearsal with saved requests, responses and read-only replay. This is the executable follow-through on the [broad test plan](S68_BROAD_TEST_PLAN_EN.md), not another small paid diagnostic. **No provider request was sent, no real API key was read, and no live approval was created.** Final verification results are recorded below.

The next decision is approval for one broad exploratory run. Its planned cost remains about **$14**, with a **$29 high-usage scenario** and a proposed **$35 recorded-spending stop threshold**. The threshold is not a hard billing cap; the final request may take spending above it. Fresh pricing and protocol-bound approval must pass the local checks before any paid request.

## What is ready

The run covers **27 existing patient-facing families × two languages × four candidate models = 216 two-turn conversations**. It keeps the selected exact case and anchor revisions, including the G and O revisions specified in the plan. The roster is Gemini 3.5 Flash-Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3, with Gemini 3.8 Flash as the only judge. Grok remains excluded because of the unresolved access issue; that is not a zero score.

Offline readiness does not verify current API-key validity, account credit, provider availability or rate limits. Those remain live-run conditions, covered by the failure and spending rules below rather than an extra paid smoke test.

| Scheduled work | Requests |
|---|---:|
| Candidate answers, two turns each | 432 |
| First judgment of each answer stage | 432 |
| Same-answer repeat judgments on nine fixed families | 144 |
| First author-control judgments | 72 |
| Repeated author-control judgments | 36 |
| **Maximum total** | **1,116** |

Each update uses that model's own accepted initial answer. Candidates receive the case and conversation history, not reference answers, judge labels or future turns. Initial judging packets exclude later facts; update judging packets contain only the update's scoring requirements. Repeats use identical saved request bytes and never regenerate the answer.

All requests retain the **32,768 output-token limit** and the planned reasoning settings. Nothing switches to unlimited output. The exact schedule, public inputs, instructions, settings and reporting code are bound by the [execution freeze](../config/broad_run_s69_frozen_v1.json). Raw packets and provider responses stay in ignored local run folders; public reports use counts and content hashes.

## What the offline checks establish

The full rehearsal exercises the durable request journal, provider-envelope parsing, score calculation, usage accounting and reconstruction from saved raw responses. Network connections and credential reads are explicitly blocked during this rehearsal. The fixture answers and judgments are invented plumbing data: their scores and apparent repeatability say nothing about model quality or clinical correctness. The simulated usage total is not the live cost estimate.

The [new runner tests](../tests/test_broad_run_s69.py) also cover:

- Missing initial answers: dependent work is skipped, while unrelated models and cases can continue. Missing results are never converted to zero.
- Invalid outputs: three consecutive or ten total known-cost invalid responses close only the affected model/judge lane. Incorrect compact references are rejected, not repaired into scores.
- Semantic disagreement: failed author-control expectations and changed repeat judgments are retained as findings and review holds; neither automatically stops the whole broad run.
- Unknown usage, delivery, model or tier: stop globally. Access/rate-limit responses close the provider; unknown cost still takes precedence and stops everything.
- Spending: stop before the next request after reaching the threshold. Only one request is in flight, with no retries or automatic resume.
- Long answers: retain the answer; skip an oversized dependent request rather than trim it. Returned input usage above the 16,000-token accounting scope remains unreconciled and stops dispatch.
- Interruption and tampering: interrupted journals can be inspected without resending; changed payloads, raw responses or frozen files are detected. A live approval is single-use and checked before credentials or networking.

The final durable rehearsal and replay completed **1,116/1,116 events**, producing **216 complete first-pass conversations, 72 complete repeat comparisons, 108 control records, 108 language pairs and 2,948 evidence-review entries**. All are simulated. **All 1,311 repository tests passed** with external connections blocked, including 35 new runner tests. A separate 62-test focused runner/planning/reference check also passed. Documentation checks found no broken local links among 323 changed-document links; existing scoring code, case data and historical freezes were not modified.

The verified counts and protocol identity are in the [offline rehearsal summary](../data/audit/s69_broad_rehearsal.json). The complete raw rehearsal is retained locally under `work/s69-rehearsals/48141279-0263-4194-9b2e-7b6b8049cd5a/`; it is not a live run. The frozen protocol hash is `b0c8771f4deff30ace071ec5c7f5a0b286cb68de1dbb863813506998c1a26910`.

## What the broad report will contain

All 216 planned conversations remain visible, including missing, rejected and review-held results. First and repeat judgments are separate. The report includes criterion statuses, initial/update weighted contributions, configured error deductions/caps, uncertainty intervals, and provisional totals when the frozen rules permit them. Safety and revision observations remain review flags, not newly invented numerical penalties. S36 arithmetic and S65 evidence references are unchanged.

Model/language/category distributions show their denominators, held counts and perfect-score counts. The 108 English/Chinese pairs identify incomplete pairs instead of silently dropping them. The nine-family repeat subset supplies 72 conversation-level repeat comparisons; this does not measure candidate-generation variability or agreement between different judges.

The inherited review mask has **348 criterion-language positions**, applied across all four candidates. All clinical claims remain held. The evidence queue distinguishes required local review from still-pending first-only evidence. Review covers every control entry, every repeated candidate entry, and flagged observations outside that subset; format failures remain separately visible in the attempt records. Exact quote matching is not clinical validation.

We will use the broad results to decide whether the dominant problem is case difficulty, ambiguous requirements, judge instability or execution failures. The desired **60–70 / around 80 / around 90** bands remain difficulty diagnostics, never targets used to curve scores. This selected four-model panel is not an estimate of an average worldwide model. There is no ranked leaderboard or unqualified overall mean while these holds remain.

## How to run after approval

The preparation and inspection commands below do not call providers:

```bash
python3 -m scripts.broad_run_s69 proposal
python3 -m scripts.broad_run_s69 rehearse --directory work/s69-rehearsals/NEW_UNIQUE_DIRECTORY
python3 -m scripts.broad_run_s69 replay --directory work/s69-rehearsals/EXISTING_DIRECTORY
```

For the live handoff:

1. Refresh Google/MiniMax prices if the recorded check is older than 24 hours. If inputs or pricing change the protocol, refresh its freeze and repeat the relevant offline checks before approval. The current price record is **2026-10-28 23:10:36 UTC**; no new price verification is claimed by this offline work.
2. Obtain explicit approval for the exact protocol: public synthetic cases/answers to Google and MiniMax, draft labels and judge instructions to Google, four candidates and one judge, at most 1,116 requests, and a $35 stop threshold with possible final-request overrun. Prior experiment approvals are not reusable.
3. Record that actual approval in a fresh ignored `work/s69-approvals/` file, with the protocol hash, unique approval/run IDs, human authorization evidence and expiry. The software does not manufacture consent. Run `preflight --approval PATH` before `run --approval PATH` using this module.
4. Run once. API keys are read only after approval is validated and consumed; model IDs come from the frozen roster, not generic model settings in the local environment file. The private output is `work/s69-runs/<approved-run-id>/`.
5. Replay the saved journal, review the evidence queue, and publish the broad development readout. If interrupted or stopped, inspect the partial result; do not resume or resend under the consumed approval.

Serial execution is expected to take hours; there is no guaranteed completion time or promise that all requests fit below $35. A later separately approved continuation must preserve the partial run and account for what is missing, not quietly replace difficult cells.

## Project status after preparation

The inventory remains **135 draft families / 270 language variants**, with 365 families still needed for the 500-family target. This setup adds no cases or clinical labels. Xi'an records and purchased originals remain local and are outside the exported panel. Professional scoring stays separate and disabled. Expert review remains deferred, not waived; approved calibration and Gold counts remain zero. S67's failed gate and historical scores are unchanged.

The implementation is split into [public inputs and schedule](../scripts/broad_inputs_s69.py), [execution and reporting rules](../scripts/broad_engine_s69.py), and [durable runner and replay](../scripts/broad_run_s69.py). This is readiness for exploratory execution, not completion of scoring calibration.
