# S94 window 8 — live admission checkpoint

Window 8 was specifically authorized by the owner and admitted on **November 3, 2026 at 12:47:03 a.m. New York EST** (2026-11-03T05:47:03.901078Z). The single existing supervisor launched one worker. This is an admission checkpoint, **not a completed-run report or calibration result**.

## Approved limits

- Original ceiling: 60 new requests /2,306 cumulative, starting at 2,246.
- Six known dependency skips remain unfilled: at most **54 eligible requests /2,300 cumulative**. The frozen 60-slot order is unchanged.
- Eligible work: 46 candidate-answer repeat judgments and eight control repeats; 29 Gemini 3.8 Flash and 25 MiniMax M3 calls. All repeats retain the saved first-request bytes.
- Public frozen prompts, saved answers, reference labels and judge instructions only. No private Xi’an records or purchased raw records.
- Starting known estimate **$22.566561** plus **$5 non-bounding unresolved-charge reserves** = **$27.566561 monitored**. The $35 stopping threshold is not a hard billing cap.
- Stop between requests after one hour, at the monitoring threshold, consent/evidence expiry or an existing safety stop. The one-hour cutoff is **November 3 at 1:47:03 a.m. EST** (2026-11-03T06:47:03.901078Z). Evidence/consent expiry remains November 3 at 1:48:19 p.m. EST (2026-11-03T18:48:19Z); it has not been extended.
- The owner accepts final-request time/cost overrun, unresolved charges, incomplete coverage and executor interruption. No retries, fallback, resume, replacement, refill or automatic successor. **W9 is not authorized.**

## Verified admission and early saved status

The fresh offline source replay verified all seven closed predecessors, no pending source request, the exact starting bank and six known skips. All 498 frozen file bindings and the original scope match. The existing launcher rechecked the retained readiness evidence before admission, then consumed the four exclusive claims. No frozen code, scoring rule, prior journal or result was changed.

At **2026-11-03T05:47:38.220537Z**, saved metadata showed **2 reserved requests, 1 settlement and one in-flight request**, with $27.574931 monitored at the last settlement. No terminal report, abnormal record or supervisor exit was present. These are partial observations, not final accounting; saved metadata alone does not prove continued process liveness. The outstanding request must not be treated as failed, free or zero-scored.

The inherited bank retains 1,102 accepted jobs, 27 rejected, excluded original470 and four prior no-call skips. Missing scores remain missing. Existing holds, pending qualified clinical/language review and already-exposed confirmation restrictions remain; no post-exposure tuning or fitting scores toward a mean of 80.

## Read-only follow-up

Run: `work/s94-runs/45a24086-91d4-4125-b146-6e3761e603fe`  
Supervisor: `work/s94-launches/45a24086-91d4-4125-b146-6e3761e603fe`

From the project root, inspect saved status only:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94r3 status --directory work/s94-runs/45a24086-91d4-4125-b146-6e3761e603fe
```

After a confirmed closed run, verify using the existing read-only `replay` command for the same directory. Do not restart the writer, retry a call or infer interruption from a long in-flight request. Close out accepted/rejected/skipped counts, missing scores, preserved results, known estimates and unresolved reserves before any separate W9 decision. Whole-study closeout and an explicit decision precede category implementation; visualization remains later.

[Admission snapshot](../data/audit/s94_window8_live_admission.json) · [Prelaunch verification](../data/audit/s94_window8_prelaunch_verification.json) · [Historical v1 ready packet](S94_WINDOW8_READY_FOR_APPROVAL_V1_EN.md) · [W7 closeout](S94_WINDOW7_CLOSED_READOUT_EN.md) · [中文](S94_WINDOW8_LIVE_STATUS_ZH.md)
