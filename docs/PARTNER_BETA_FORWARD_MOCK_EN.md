# Five-job forward workflow: offline-ready, not live-authorized

The new forward journal completed **all five mock jobs** for the existing English HC-MT-MEDSAFE-013 conversation. **43 scoped tests passed**: 22 new forward-workflow tests and 21 existing transport/controller checks. No paid request, credential read, real reservation or grading occurred.

The workflow starts with the real, already-imported MiniMax initial answer. It then rehearses the original sequence: Gemini initial judgment, MiniMax M3 initial judgment, MiniMax M3.1 Flash update, Gemini update judgment, MiniMax M3 update judgment. Every new answer and judgment in this rehearsal is a fixture. Any numbers in its report are **fixture arithmetic only**, not benchmark results. The real run still has one initial answer, no judgments and 136 missing judge-specific conversation points.

## What is ready

- Separate, versioned forward events preserve the archival journal and import receipts. New mock requests retain the five original request IDs; the consumed initial request is excluded.
- Saved payload/context and response hashes are checked before reuse. Only visible answer text becomes history.
- Clean, bounded mock batches can explicitly continue from unattempted jobs. Unknown attempts, partial jobs and interrupted/unclean invocations cannot silently resume or resend.
- A rejected update skips its two dependent judgments. A rejected judge does not block an independent update. Mock provider refusal stops without fallback.
- Partial reports distinguish imported real history, mock accepted/rejected/skipped/unknown jobs and attempts without a committed outcome. They never turn mocks or missing observations into actual scores.

The CLI has **no live, send, credential or paid-admission option**. Transport is an in-process mock using an isolated simulation ledger; it never resolves or contacts the provider endpoints. Actual accounting is unchanged: **$5 retained, $45 aggregate headroom, $7 reference-allocation headroom**. The $25 partner allocation is untouched.

## Prepared inputs and conditional costs

Only three real payloads exist: the two initial judgments and the candidate update. Their exact hashes, byte sizes, classification checks and cached-rate calculations are saved in the offline plan. The two update judgments have **null live payload hashes and costs** because the real update answer does not exist. A mock answer cannot fill those fields.

| Prepared request | Bytes | Requested-limit scenario | Expanded-envelope scenario |
| --- | ---: | ---: | ---: |
| Gemini 3.8 Flash initial judgment | 10,585 | $0.909312 | $1.032192 |
| MiniMax M3 initial judgment | 10,915 | $0.678644 | $3.116583 |
| MiniMax M3.1 Flash candidate update | 3,368 | $0.169661 | $0.779146 |

These are **conditional token-envelope calculations, not expected bills, all-in bounds or admitted quotes**. They use cached published rates and the entire model input allowance—not guessed tokens per byte. The requested-limit scenario assumes 32,768 covers thinking plus visible output. The expanded MiniMax scenario adds a planning allowance for potentially separate reasoning; that allowance is not a documented separate cap. Applicable account fees, taxes, rounding and remaining billing uncertainties are unverified. No uncertainty reserve was invented, and no five-request total was admitted. The prior $5 commitment is not a price for these jobs.

Inspected inputs are authored synthetic benchmark material and a model-generated answer, with scoring labels included only in judge payloads. No direct personal identifiers or private patient records were identified in the inspected content. The automated scan is limited, source licensing was not independently audited, and future generated update content remains unchecked. **This classification does not authorize disclosure.**

## How to inspect

From the project root, these commands are offline:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_forward_mock status
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_forward_mock report
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_forward_mock plan
```

Saved mock journal: `work/partner-beta-v1/reference-002-forward-mock-v1/`. It is separate from `reference-002` and the import. The original S36/S99 design, historical A/B/missingness, excluded request 470 and holds remain unchanged. No clinical-validation or partner-compatibility claim is made.

## Live boundary and next dependency

There is no executable paid continuation or automatic successor. **Explicit authorization for the five-job provider/model/destination/payload scope is missing**, and its scoped billing policy is unadmitted. Historical S94 approvals and the earlier one-shot request do not transfer to this scope. Both requirements must be resolved before any future paid dispatch; this offline work is not a workaround.

If later admitted, the same five dependencies—not a new panel—would yield at most two separate conversation-level scores. Full category/overall coverage would still require the rest of the reference schedule, with **407 actual requests currently unexecuted**. The one-week beta deadline remains November 12 at 8:24 p.m. New York time (November 13, 01:24 UTC).

[Verification receipt](../data/audit/partner_beta_forward_mock_verification_v1.json) · [Offline plan](../data/audit/partner_beta_forward_plan_v1.json) · [Mock report](../data/audit/partner_beta_forward_mock_report_v1.json)
