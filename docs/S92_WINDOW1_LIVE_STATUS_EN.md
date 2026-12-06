# S92 window 1 — closed status and historical live checkpoints

**Closed and raw-replay verified:** November 1, 1:39:02 a.m. New York EDT, at the one-hour boundary. 98/120 settled: 96 accepted, two rejected; no unsettled tail or new unknown charge. Monitoring $22.403213 includes $5 non-bounding reserves. Prior records unchanged. [Final saved-data readout](S92_WINDOW1_READOUT_EN.md). The original window cannot resume; [S93 exact 22-job tail](S93_EXACT_TAIL_APPROVAL_EN.md) is prepared offline but not approved. The completion follow-up was deleted after notification.

## Historical active checkpoint — November 1, 12:40:15 a.m. New York (EDT)

Window 1 was admitted at **12:38:54 a.m. EDT** (04:38:54 UTC). Five requests are settled and accepted: three Google and two MiniMax. Monitoring at this checkpoint is **$21.269467**, including the unchanged $5 unresolved-charge reserves; this is not a final bill or completed-run verification. Further work is in flight.

The next-request time boundary is **1:38:54 a.m. EDT** (05:38:54 UTC). The 120-request cap, 1,826 cumulative cap and $35 cumulative stop may stop the window earlier. A request already in flight may finish later. The exclusive claims are consumed; no second launch, resume or successor is permitted.

[Saved admission checkpoint](../data/audit/s92_window1_live_admission.json). The first request returned HTTP 200 and was accepted with estimated cost $0.013452. Both providers now have accepted saved results. Active status does not certify final integrity or completion; raw replay is required after closure.

## Historical launch checkpoint — approval and admission checks

The owner approved “approve for s92 window 1” in this chat. Approval was recorded at **November 1, 2026, 12:37:02 a.m. New York (EDT)** / 04:37:02 UTC. One launch invocation has been issued; this checkpoint does not yet confirm admission, a paid request, or completion.

- Run: `d7bbafe5-ebd8-44b8-8d7f-2d174029a05a`; approval: `f688603c-e365-4c98-ab13-876332749c85`.
- Fixed scope: 120 requests maximum (40 answer stages, 80 first judgments), 1,826 cumulative maximum.
- Stop between requests after one hour from admission, at $35 cumulative monitoring, or at approval/price expiry. An in-flight request may overrun time or cost.
- Starting monitoring: $21.225590 = $16.225590 known estimate + $5 unresolved-charge reserves. Reserves are not billing caps.
- Public benchmark materials to Google/MiniMax only. No private Xi’an records or raw purchased assets.
- No retry, fallback, resume, replacement jobs or next window. Windows 2–6 remain unapproved.
- S86/S91 successes, rejections and original unknown request 470 remain preserved; missing scores are not zero. No scoring changes or completed-calibration claim.

Protocol: `b40b7c5e9cb32b2a84f3b2efbec07699ab41add741b331d2b7098107f15c6046`. [Frozen scope](../config/broad_envelope_s92_frozen_v1.json), [readiness and costs](S92_FINITE_CONTINUATION_READINESS_EN.md), [offline verification](../data/audit/s92_offline_verification.json).

Saved journal: `work/s92-runs/d7bbafe5-ebd8-44b8-8d7f-2d174029a05a`. Supervisor records: `work/s92-launches/d7bbafe5-ebd8-44b8-8d7f-2d174029a05a`. These private ignored paths are append-only. A missing terminal report does not establish a failed request; a long in-flight request is not completion. Never restart the writer.

Read-only status, once the journal exists:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s92 status --directory work/s92-runs/d7bbafe5-ebd8-44b8-8d7f-2d174029a05a
```

After verified closure, use the same command with `replay` instead of `status`. Active metadata is not final verification.
