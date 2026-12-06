# S86 live diagnostic — admission and progress

**Superseded status, October 31:** the writer subsequently exited 137. See the [S89 partial readout](S89_INTERRUPTED_BROAD_READOUT_EN.md): 470 reserved /469 settled; request 470 remains uncertain. Do not restart this writer. The launch snapshot below is retained as history, not current running status.

Snapshot: **2026-10-31 16:09:18 UTC**. This is an active-run observation, not a final replay or completed calibration.

The owner approved the exact frozen diagnostic at **2026-10-31 15:58:14 UTC**, including public synthetic disclosure, possible incomplete coverage/final-request overrun and confirmation that the intended Google/MiniMax projects are funded. Funding is owner-attested; account balances and model entitlement were not independently checked. No extra preflight was sent.

Run `3f9f69d2-c2fb-4801-900d-daf7a670306e` started with its first durable reservation at **16:08:34.926296 UTC**. Execution turn: `01a192b0-6e2a-7863-9767-10f9c3e45081`. The expiring single-use approval is consumed; do not launch a second writer or resume this writer after a stop.

## Approved scope and limits

- Unchanged [S86 frozen protocol](../config/broad_runner_s86_frozen_v1.json): `2a6a7cb05ddc64c381c05d5e67b00ad565c9592759c73f9a9d12e60539f88a84`.
- 16 bilingual families: 14 development and two reserved confirmation; five candidates and two separately reported judges, as specified in the [readiness packet](S86_BROAD_DISPATCH_READINESS_EN.md).
- At most **1,236 new / 2,352 cumulative physical requests**. Original order; no retries, fallback, extra preflights or automatic restart/resume.
- **$35 cumulative stopping threshold**, not a hard charge ceiling. Starting monitoring: **$14.269913**, comprising $10.269913 known estimate and $4 historical unknown-charge reserves. New monitored headroom: $20.730087.
- Approval expires **2026-11-01 06:33:12 UTC**. Expiry or any frozen-input, provider, identity, accounting or budget stop must not be bypassed.
- Public synthetic benchmark material only. Xi’an/private records, raw purchased questions and Batch T remain excluded.

All 421 frozen files and the retained 1,236-exchange simulated rehearsal passed verification before dispatch. The closed S82 raw-record audit reproduced the saved S83 result (`b55ff9e1d4a997240dca95702e0f7f4eb4d19d6f6c8760b32e372ec43f0c10c9`). Simulated usage is not actual spending.

## Observed progress, not a final result

At the snapshot, six requests were reserved and five settled; the sixth was in flight. No terminal report existed. Settled known estimated spending was **$10.287085 cumulative**, with **$4 historical reserves**, for **$14.287085 settled monitoring**. There were no new recorded unknown-charge attempts. The in-flight request is not included in settled spending and must not be assumed free or failed.

The ignored local journal is `work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e`. Credentials and approval evidence remain private. This snapshot becomes stale as the writer advances; inspect saved non-secret metadata for current status. Do not mistake an in-flight request or absent terminal report for a finished run.

## Next step after completion or a genuine stop

Use the existing read-only replay on the closed journal, then make **one bounded per-judge diagnostic readout**: planned/completed/missing counts, held results, score distributions, controls, exact repeats and disagreement, development/confirmation separation, A/B sensitivity, known estimates and unknown-charge reserves. Preserve failures and missing scores; missing is not zero. Do not pool judges into a headline ranking or rescale scores to the desired bands.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_run_s86 replay --directory work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e
```

S87 v2 remains an unadopted synthetic-only finish-line proposal. This approval does not authorize its illustrative 60-family / 4,272-call / $100 successor, additional authoring or any further paid batch. The 348 historical hold instances and 56 new unreviewed language requirements remain unresolved; clinical validation and global calibration are not established.
