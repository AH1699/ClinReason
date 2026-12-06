# S94 window 9 — live checkpoint after deadline renewal

**Historical checkpoint, superseded by the verified November 4 closeout.** W9 finished November 3 at 5:01:02 p.m. EST: 41 settled requests, 40 accepted, one rejected and one no-call skip. The study is no longer running. See [W9 closeout](S94_WINDOW9_CLOSED_READOUT_EN.md) and [whole-study findings](S94_FIXED_STUDY_CLOSEOUT_EN.md). The original snapshot below is retained, not a current instruction or reusable paid approval.

**The final original window was admitted at 4:27:43 p.m. New York EST on November 3, 2026. This is an active-run checkpoint, not a completed or calibrated benchmark.**

The owner explicitly extended the deadline to **6 p.m. EST** and instructed us to proceed. A new price-evidence/admission version preserves the original v1 and all eight source journals. Its 26 safeguard tests and exact 41-request offline rehearsal passed before the single launch.

## Limits and observed status

- Run: `98b9f45e-8e0d-4af5-9170-8c02b78a491a`; protocol: `bbf2124a056f0dab9aa3a7c411cb34baf5915b6c0ac0b430ed07e8e1bd285155`.
- One-hour between-request cutoff: **5:27:43 p.m. EST (22:27:43 UTC)**. Consent ends at **6 p.m. EST (23:00 UTC)**. Stop earlier at $35 monitored or an existing safety stop. An already-in-flight final request can overrun.
- Original ceiling: 42 new /2,348 cumulative; one known skip without refill leaves at most **41 new /2,341 cumulative** eligible.
- Starting accounting: 2,300 requests; $23.353910 known estimate +$5 non-bounding unresolved-charge reserves = **$28.353910 monitored**.
- At **4:28:13 p.m. EST**, saved status showed two reserved requests, one settlement and an unsettled tail. Last-settlement monitoring was **$28.365331**. No terminal report, abnormal record or supervisor exit was present. These are saved observations, not final verification or a guarantee of continued process liveness.
- Work remains 21 repeat judgments and 20 preplanned frozen-B sensitivity judgments: 21 Gemini 3.8 Flash /20 MiniMax M3. No new candidate generation, tuning, label/category change, retry, fallback, resume, replacement, refill or successor.

Earlier accepted results, rejections, skipped dependencies, excluded original470 and missing scores remain preserved. Confirmation is already exposed. Missing scores are not zero; reaching a target mean is not a completion gate; clinical review is still pending.

## Read-only inspection

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s94r5 status --directory work/s94-runs/98b9f45e-8e0d-4af5-9170-8c02b78a491a
```

After a confirmed closed run, replace `status` with `replay` for verification. Do not launch or resume another writer. A missing report or long in-flight request is not proof of failure. Whole-study synthesis and any further intervention remain separate decisions.

[Admission snapshot](../data/audit/s94_window9_live_admission.json) · [Renewal and public pricing](S94_WINDOW9_DEADLINE_RENEWAL_ENDED1800_EN.md) · [Prelaunch checks](../data/audit/s94_window9_renewal_prelaunch_verification.json) · [中文](S94_WINDOW9_LIVE_STATUS_ZH.md)
