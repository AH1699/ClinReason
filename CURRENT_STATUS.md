# Current partner beta status

Latest policy and progress, November 6, 2026: [English](docs/PARTNER_BETA_PRACTICAL_PROGRESS_EN.md) · [中文](docs/PARTNER_BETA_PRACTICAL_PROGRESS_ZH.md).

The owner now permits routine Google/MiniMax synthetic benchmark calls under the same cumulative $50 allowance using conservative token-based estimates and reserves. Billing exports are not a prerequisite. The old $23 reserves and every closed run remain unchanged. New spending is tracked separately and added to those reserves; historical-only budget readouts are not current combined balances.

The bounded 30-call category/language coverage unit **finished**: 29 accepted results and one rejected MiniMax evidence reference. All six earlier results are preserved; no retries or resends. The closed journal is `work/partner-beta-v2/breadth-001`. Read the [English result](docs/PARTNER_BETA_BREADTH_RESULT_EN.md) or [中文结果](docs/PARTNER_BETA_BREADTH_RESULT_ZH.md). Do not restart it.

New token-cost estimate: **$0.301025**; all recorded token estimates since the authorization: **$0.375830** (not invoices). Combined estimated/reserved exposure: **$23.691346**; remaining: **$26.308654**. All $23 old reserves remain. Current reference coverage is **35/408 accepted jobs and 11/136 judge-specific conversation points**; one rejected judgment is retained, not counted as zero. Overall/category headlines are still unavailable.

The read-only summary command is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_summary_v2
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_summary_v2 --language zh
```

This summary preserves fixed denominators, separate judges and historical comparisons. Overall/category scores remain unavailable until their required coverage is complete. It never sends model requests.

The older README, runbooks, progress notes and settlement snapshots are frozen historical checkpoints. Their earlier billing-proof prerequisites or balances do not override the new owner authorization and additive accounting. They are intentionally preserved for audit rather than rewritten.
