# Broad-test continuation: ready for approval

**Subsequent execution:** The owner approved these terms and accepted overrun. [S72 records the live continuation](S72_BROAD_CONTINUATION_EN.md). The following is the preserved offline readiness record, not a second authorization or the current live result.

S71 implements the offline recovery requested after [S70 stopped on Google HTTP 503](S70_BROAD_TEST_RESULT_EN.md). **No new paid calls have been made.** The original 54 accepted responses are reused, not regenerated; the eight existing complete scores are unchanged. The original run stays closed, and its consumed approval cannot authorize this continuation.

## What you would approve

Continue the same broad Google/MiniMax panel, with **at most 1,061 new requests** and the **same cumulative $35 stopping threshold**. This is one continuation of the broad test, not another small diagnostic. All new requests, including retries, count against the allowance. The original 55 attempts plus these 1,061 cannot exceed the original **1,116 total-attempt ceiling**.

The first new request would retry the failed Chinese update for `HC-MT-MEDSAFE-013` on Gemini 3.5 Flash-Lite, using its saved initial answer. Successful answers and judgments are not resent. Thereafter the original schedule continues without changing models, prompts, labels, output limits or scoring.

| Spending item at continuation start | USD |
|---|---:|
| Known usage estimate from S70 | 0.421722 |
| Planning reserve for its one unknown-charge error | 1.000000 |
| Starting monitored amount | **1.421722** |
| Headroom before the $35 stopping threshold | **33.578278** |

The shared boundary covers S70 and this S71 continuation, not all historical project experiments. New known usage estimates and new eligible-error reserves are added to it. **The reserve is not a known charge or a verified upper bound.** It is not released when a retry succeeds. Actual billing remains unknown and may exceed $35 if reserves underestimate error charges, or because the final request crosses the threshold. This is not an account-level hard cap.

## Recovery rules

- Retry only a complete, captured HTTP 503 response. Use the same request bytes and the same model. Allow at most three attempts per logical job, including previous attempts; the failed S70 job has already used one.
- Wait at least 15 seconds after the first failure and 45 seconds after the second, measured from settlement for new calls. Send only one request at a time.
- Retain a **$1 reserve for every eligible unknown-charge 503**, including S70's error. Stop the whole continuation at five such errors in total—at most four more can occur—or when the $35 threshold or 1,116-attempt ceiling is reached.
- If a job exhausts its three attempts before a global stop, retain it as failed, skip jobs requiring its missing answer, and continue unrelated work. Never turn missing scores into zero.
- Do not retry access errors, rate limits, other HTTP errors, incomplete responses, timeouts, unknown delivery, unknown usage in a successful response, model-identity problems, invalid judge formatting or scoring disagreement. Existing provider/lane stop rules remain; unreserved unknown cost/delivery stops the whole run.
- A process interruption cannot be blindly resumed. One fresh approval is consumed before key access; a source claim prevents a second live continuation from spending independently against the same old balance. Interrupted or changed records require a new assessment.

## What the request ceiling means

There are 1,062 outstanding logical jobs when the failed job is included, but only 1,061 new attempts under the unchanged ceiling. With no additional failures, the rehearsal produces **216 complete first-pass conversation scores, all 108 control judgments, and 71 of 72 complete repeat-score pairs**. One final repeated-stage judgment remains missing. More failures or retries can leave more missing results. Completing every scheduled job would require separate approval for a larger request allowance; S71 does not assume that permission.

The planned denominator stays 216 conversations across 27 families, two languages and four candidates: Gemini 3.5 Flash-Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3. Gemini 3.8 Flash remains the judge; Grok stays excluded. The existing 32,768 output-token limits and reasoning settings remain unchanged. Xi'an records, purchased originals and local credentials are not sent.

## Verification and handoff

The [machine-readable readiness record](../data/audit/s71_broad_recovery_rehearsal.json) records the final protocol hash, source-journal hash, test results and full durable rehearsal. The source contains 552 unchanged files. Import reconstructs all 55 old attempts from their raw captures, carries forward 30 accepted candidate answers and 24 accepted judgments, and reproduces the eight complete scores. The continuation journal separately identifies source records, newly simulated/live records, physical attempts, logical jobs, known estimates and reserves.

The full continuation is rehearsed with API connections and credential access blocked, then reconstructed from saved raw fixture responses. **73 broad tests pass, including 22 new recovery tests; another 175 spending/transport/prior-runner regression tests pass.** This is not a new full-repository-suite claim. Fixture scores are not new measured model performance; fixture costs are not a live budget estimate. Tests cover delays, identical retry payloads, exhausted jobs, cumulative caps, incomplete errors, unknown usage, interrupted writers, changed inputs, approval reuse and source-claim reuse. Historical S69 code and the stopped S70 journal are not modified.

Implementation: [recovery/import logic](../scripts/broad_recovery_s71.py), [runner and replay](../scripts/broad_continue_s71.py), [tests](../tests/test_broad_recovery_s71.py), [frozen protocol](../config/broad_recovery_s71_frozen_v1.json). No live approval record is created by offline rehearsal. The next action is **fresh owner approval of these exact retry, reserve, spending and request terms**, followed by preflight. The current pricing verification expires for new dispatch at **2026-10-29 23:10:36 UTC**; after that, refresh public pricing and the prospective freeze before requesting/using bound approval. Do not edit the historical freeze.

After an approved continuation finishes or stops, reconstruct the combined run, report completion/missingness, examine criterion-level deductions, safety/revision observations, repeat differences, controls and English/Chinese discrepancies. Do not automatically open another diagnostic. All 348 review positions remain; clinical/bilingual review is deferred, not waived. Calibration is not finished, and the 60–70 / around 80 / around 90 aspirations remain diagnostics, never fitted targets. Case inventory remains 135 draft families / 270 variants toward at least 500 families; this recovery update adds no cases or clinical approvals.
