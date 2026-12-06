# S94 window 7 — approved live status

The owner approved window 7 and confirmed Google and MiniMax are funded and ready. **Window 7 was admitted on November 2, 2026 at 9:16:02 p.m. New York EST (November 3, 02:16:02.737615 UTC).** Its one-hour between-request cutoff is November 2 at **10:16:02 p.m. EST** (03:16:02.737615 UTC). A final in-flight request may overrun that time. No retry, resume or successor is permitted.

Saved checkpoint at `2026-11-03T02:17:11.467187Z`: 2/60 requests settled, 3 event directories reserved, with an unsettled tail possible. Monitoring at the last settlement was $26.906831. No terminal or abnormal report was present. This is an active-run observation, not final verification; settlement is not automatically score acceptance. The [admission record](../data/audit/s94_window7_live_admission.json) preserves this snapshot.

## Approved scope and limits

- At most 60 new paid requests, starting at 2,186 cumulative and stopping at 2,246 maximum.
- 44 candidate-answer repeat judgments and 16 control repeats; 30 Gemini 3.8 Flash / 30 MiniMax M3.
- Original order and byte-identical saved repeat payloads; one additional dependency-blocked logical row is skipped without a call or refill.
- Starting monitoring: $26.883170 = $21.883170 known estimate + $5 non-bounding unresolved-charge reserves.
- Stop between requests after one hour from admission, at the unchanged $35 cumulative threshold, at approval/evidence expiry, or at an existing safety stop. Final in-flight cost/time overrun is accepted.
- Approval/evidence expires no later than November 3, 2026, 1:48:19 p.m. New York EST (18:48:19 UTC).
- Disclose only frozen public benchmark prompts, saved candidate answers, reference labels and judge instructions to Google and MiniMax; no private Xi’an or purchased raw records.
- No retries, fallback, resume, replacement, refill or automatic later window. Windows 8–9 are unapproved.

## Exact run

Run: `ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5`  
Protocol: `c9e112f8408e32d9466643e1f31a088002141951ec264d054576622f86474dfa`  
Approval observed: November 2, 2026, 9:09:06 p.m. New York EST (November 3, 02:09:06 UTC).

Run directory: `work/s94-runs/ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5`  
Supervisor: `work/s94-launches/ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5`

After a manifest exists, read saved status only:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94r2 status --directory work/s94-runs/ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5
```

Only after confirmed closure, use read-only raw replay:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94r2 replay --directory work/s94-runs/ca2f7f1a-38bd-4c08-88f2-d8185a48a9b5
```

Long in-flight requests or absent reports are not proof of failure/completion. Saved metadata does not prove process liveness. Never interrupt or restart the writer to obtain a status report.

## Interpretation and next step

Preserve the inherited 1,043 accepted jobs, 26 rejections, excluded original470 and three prior skips. First-score coverage starts at Gemini 159/160 and MiniMax 134/160; missing scores remain missing, never zero. All holds, frozen scoring and already-exposed confirmation restrictions remain. Mean 80 is not a gate; this run does not establish clinical validation.

Observe this window; after closure verify the raw records, accounting, missingness and repeat differences offline. No automatic next window. Category implementation remains deferred until whole-study closeout and explicit next-stage approval.

[Prelaunch verification](../data/audit/s94_window7_prelaunch_verification.json) · [Approved packet](S94_WINDOW7_READY_FOR_APPROVAL_V1_EN.md) · [中文](S94_WINDOW7_LIVE_STATUS_ZH.md)
