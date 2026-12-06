# S93 — closed run and historical live checkpoints

**Completed and raw-replay verified:** November 1, 10:54:36 a.m. New York EST (15:54:36.636308 UTC), after 481.262 seconds. All 22 requests accepted; no new rejection, skip, unknown charge or incomplete tail. Launcher exit 0. Cumulative physical count 1,826; new estimate $0.187860; monitoring $22.591073 includes $5 non-bounding reserves. [Closed readout](S93_CLOSED_READOUT_EN.md). No successor, resume or retry is authorized.

## Historical active checkpoint — November 1, 10:46:54 a.m. New York EST

Admitted at **10:46:35 a.m. EST** (15:46:35.240078 UTC). The first request is accepted and saved; monitoring is **$22.417694**, including $5 unresolved-charge reserves. Exclusive claims verify. The one-hour between-request boundary is **11:46:35 a.m. EST** (16:46:35.240078 UTC). An in-flight request may finish later. This is an active snapshot, not final verification. [Saved admission](../data/audit/s93_live_admission.json).

## Historical launch-issued checkpoint — before admission confirmation

The owner approved “approve s93” in this chat. Approval was recorded November 1, 2026, at 10:44:57 a.m. New York EST (15:44:57.985713 UTC). One launch invocation has been issued. This checkpoint does not yet establish admission, a paid request or a completed result.

- Run: `80d5d98f-86bd-4af9-b781-f107a1c1a304`; approval: `e1bcfd0e-a636-4ba6-a263-ed368440a545`.
- Exact scope: at most 22 new paid Google/MiniMax requests, starting from 1,804 cumulative physical requests; maximum 1,826.
- Stop between requests after one hour from admission or at the $35 cumulative monitoring threshold, and on any existing earlier stop condition. Final-request cost/time overrun is accepted.
- Starting known estimate $17.403213 plus $5 non-bounding unknown-charge reserves = $22.403213 monitoring. No reserve or scenario is a hard billing cap.
- Public benchmark material only; no raw Xi’an/purchased records. Fixed model/judge mix, order, scoring and confirmation rules unchanged.
- No retries, fallback, resume, replacement jobs or automatic successor. Historical 670 accepted, 17 rejected and original unknown 470 remain preserved. Missing scores are not zero.
- Approval/public-price evidence expires no later than November 1, 11:00:19 p.m. New York EST (November 2, 04:00:19 UTC); the one-hour boundary will apply sooner.

Prelaunch checks reverified all 452 frozen bindings, the saved source state and the full offline rehearsal without reading keys or making paid calls. [Historical proposal](S93_EXACT_TAIL_APPROVAL_EN.md) and [offline evidence](../data/audit/s93_offline_verification.json) remain unchanged; the consumed live approval is separate and private.

The private journal is `work/s93-runs/80d5d98f-86bd-4af9-b781-f107a1c1a304`; supervisor records are `work/s93-launches/80d5d98f-86bd-4af9-b781-f107a1c1a304`. Do not restart the command. Read-only status once the journal exists:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_tail_s93 status --directory work/s93-runs/80d5d98f-86bd-4af9-b781-f107a1c1a304
```

After a confirmed closed run, use the same command with `replay` instead of `status`. An active status or missing terminal report is not final verification or proof of failure. Next: one saved-data offline readout, then stop at an owner decision. No further paid window is authorized.
