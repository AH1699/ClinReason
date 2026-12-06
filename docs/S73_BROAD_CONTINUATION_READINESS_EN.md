# Continue the broad test without retrying the rejected judgment

Historical readiness checkpoint: offline preparation passed, and the owner subsequently approved these terms. [S74 records the active continuation](S74_APPROVED_BROAD_CONTINUATION_EN.md), using freshly reverified identical rates; this S73 freeze and its rehearsal stay unchanged. This follows the [verified S72 stop](S72_BROAD_CONTINUATION_EN.md), not a new small diagnostic. The goal remains the broad Google/MiniMax evidence readout, with all original scoring and review holds intact.

## What the offline check established

The failed Gemini judge request was reconstructed byte-for-byte from the verified candidate answers, frozen labels and S65 instructions. Its evidence chunks reconstruct both answers exactly, with unique IDs and matching packet hashes. The request is valid UTF-8/JSON and contains no unexpected control characters.

It was **16,733 bytes**. Four immediately preceding successful judgments for the same case and stage were **19,787, 19,517, 20,741 and 22,010 bytes**. All fixed settings and schema structure match; only the answer input and its required packet-hash binding differ. The 32,768 output-token limit stays unchanged.

These checks found **no demonstrated local defect**, but they do not prove provider acceptance or identify the cause of the generic HTTP 400. Google's [Interactions reference](https://ai.google.dev/api/interactions-api) documents the request format; its [structured-output documentation](https://ai.google.dev/gemini-api/docs/structured-output) warns that schema complexity can cause rejection. That general possibility does not establish the cause here, especially given the matched successful requests. We did not run a full independent JSON Schema validator or claim clinical validation.

## Proposed continuation terms

1. Preserve all **156 accepted records**, all **36 complete first-pass conversations**, raw failures and source receipts. The already rejected judgment remains missing; it is **not retried**. Continue the existing schedule, not a replacement panel.
2. Allow at most **958 new physical requests**, including any eligible 503 retries. Together with the 158 already sent, this preserves the original **1,116 cumulative request ceiling**.
3. Keep one **$35 cumulative stopping threshold**, including old known usage and unknown-charge reserves. Start monitoring at **$3.288808**: $1.288808 known estimate + $1 for the old 503 + a newly explicit $1 for the old 400. Remaining monitored headroom is **$31.711192**, not another $35 budget.
4. A new **completely received HTTP 400** leaves that job missing, adds a $1 unknown-charge reserve, skips tasks that require its success, and continues unrelated tasks. No 400 retry, replacement answer, schema weakening or model switch.
5. Complete HTTP 503s retain the existing limit of three attempts per job, with 15/45-second waits and a $1 reserve for each unknown-charge attempt. Successful retries do not remove reserves.
6. Stop the whole run at **five cumulative complete, unknown-charge 400/503 responses combined**, including the two already recorded. Thus at most three further such errors are tolerated before the stop. Other unknown usage/delivery, incomplete responses, authentication/access/rate errors and interruptions still stop execution. Only one request may be in flight.

Reserves are planning amounts, **not verified charges or upper bounds**. Actual billing may exceed them or the threshold, including from the final request. A new, single-use, source-bound approval must explicitly accept these terms. The original S71 approval cannot be reused. No background notification automation is requested.

## Rehearsal and remaining limits

The new runner and raw replay are separate from frozen S69/S71 code. Twenty targeted tests cover preservation, missing-not-zero handling, combined error limits, spending stops, identical 503 retries, interrupted writers, tampering and single-use approval. **All 1,365 repository tests passed** in 829.630 seconds. The full **958-request offline rehearsal and independent raw replay passed**, with credential/API connections blocked. These results are recorded in [the readiness evidence](../data/audit/s73_broad_recovery_rehearsal.json).

The rehearsal ID is `9db5a28a-878a-4417-a815-a1bb319e521e`; protocol `4cd52503be0fd18589b0e096b5399f4745b5680fcca0e342d3cd6f5cc1169f01` binds 361 frozen files. The 1,032-file S72 source tree and its 552-file S70 ancestor remain unchanged. The historical failed 400 still has exactly one attempt.

With no additional failures, the unchanged attempt ceiling allows **215/216 complete first-pass conversations, 108 control judgments and 71/72 complete repeat pairs**. One first-pass judgment is intentionally left missing; one final repeat-stage task remains outside the allowance. These are offline capacity results, not measured model performance or a promise of live completion. Further failures can leave more missing entries. All 216 conversations remain in the denominator.

The inherited pricing snapshot was verified October 28 at 23:10:36 UTC; the admission check requires it to be no more than 24 hours old at dispatch. Recheck pricing and bind any needed refreshed snapshot before a later approval/run; do not silently extend expiry or alter an old freeze.

## After approval and execution

First verify the combined raw journal, then analyze completion by model/language/category, criterion deductions, controls, repeat differences and ceiling effects together. Preserve any remaining missing cells and inspect evidence disagreements offline. Do not automatically start another paid diagnostic.

The 348 review positions, S36 scoring, S65 references, labels and historical scores stay unchanged. Inventory remains 135 draft families / 270 variants; expansion toward 500 continues separately from frozen test inputs. Xi'an records and purchased originals remain local. Clinical/bilingual review and hidden Gold are later mandatory gates; no rankings or headline averages are released. The desired 60–70 / around 80 / around 90 bands are diagnostic aspirations, not score-fitting rules.
