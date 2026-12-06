# S94 window 1 — live status

**Closed; this page preserves the historical launch snapshot.** All 60 requests settled and were accepted. See the [verified consolidated readout](S94_WINDOW1_CLOSED_READOUT_EN.md). The completion notification was delivered and its follow-up deleted. [Window 2](S94_WINDOW2_LIVE_STATUS_EN.md) was subsequently and separately approved; windows 3–9 remain unapproved.

Historical admission: November 1 at 12:28:12 p.m. New York EST (17:28:12.150567 UTC). The one-hour between-request cutoff was 1:28:12 p.m. EST (18:28:12.150567 UTC). The snapshots below are not final results.

The owner approved “S94 window 1” in response to the exact decision packet. One finite launcher started at **2026-11-01 17:26:57 UTC**. Run ID: `44315779-f7e2-46f4-afd2-f9facf9ca21d`.

The approved limit is **60 new paid Google/MiniMax requests, 1,886 cumulative maximum**, with the unchanged **$35 cumulative monitoring stop** and **one-hour between-request boundary from admission**. The final request can overrun time or cost. Scope completion or a safety condition may stop the run earlier.

At **17:29:06 UTC**, four requests were reserved and **three settled, all accepted**; one was in flight. Monitored spending at the last settlement was **$22.616543**, including the unchanged $5 unresolved-charge reserves. No terminal report or abnormal record was present. Exclusive single-use claims were verified. This snapshot neither certifies final completion nor proves liveness by itself. [Admission snapshot](../data/audit/s94_window1_live_admission.json).

Starting records remain **692 accepted, 17 rejected and excluded unknown original request 470**. Known estimated spending is **$17.591073**, with **$5 non-bounding unresolved-charge reserves**, totaling **$22.591073 monitored**. No final count or new score is claimed here. Missing scores must not be counted as zero.

The window covers 20 candidate stages, 36 first judgments and four first control judgments. Original order, dependency skipping without refill, model settings, scores, anchors and confirmation rules stay fixed. No private Xi'an or raw purchased records are sent.

No retry, fallback, resume, replacement or automatic next window. **Windows 2–9 remain unapproved.** Price evidence/approval expires no later than November 2, 16:07:23 UTC.

The owner requested a completion notice here. The read-only follow-up `clinreason-s94-window-1-completion` checks saved metadata every ten minutes, stays quiet during normal progress, and disables itself after one terminal notification. It cannot launch, resume, interrupt or spend.

Saved journal: `work/s94-runs/44315779-f7e2-46f4-afd2-f9facf9ca21d`. Supervisor: `work/s94-launches/44315779-f7e2-46f4-afd2-f9facf9ca21d`.

Use the existing read-only status command while active; only a genuinely closed journal may receive final replay verification:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94 status --directory work/s94-runs/44315779-f7e2-46f4-afd2-f9facf9ca21d
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94 replay --directory work/s94-runs/44315779-f7e2-46f4-afd2-f9facf9ca21d
```

[Readiness evidence and original terms](S94_FINITE_CONTINUATION_READINESS_EN.md). The old readiness packet is historical preparation, not authority for another window.
