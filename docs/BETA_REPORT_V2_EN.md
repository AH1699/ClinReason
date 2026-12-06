# Beta report and refreshed allowance

The new local report puts three things in one place without mixing their meanings: saved overall/category scores, missing-score coverage, and separate finer-grained observations. No partner API is needed.

## Run it

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_report_v2
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_report_v2 --demo --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_report_v2 --demo --language zh-Hans
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_report_v2 --format json
```

These commands print only; they do not call a model or write a result bank. For supplied observations, use `--observations PATH` with a JSON list of `item`, `planned_reviewers`, and `slots` inputs accepted by the existing pair-view validator. A supplied file does not authenticate a provider run.

Readable examples: [English](../reports/beta_observations_v2/EXAMPLE_EN.md), [Chinese](../reports/beta_observations_v2/EXAMPLE_ZH.md). Default structured report: [saved JSON](../reports/beta_observations_v2/report.json).

## How to read the scores

The saved MiniMax overall score remains 95.83. Gemini's overall and triage scores remain withheld because the Chinese TRIAGE-018 update was rejected by a post-response time guard. That leaves 17/18 complete conversations and 105/108 accepted criterion positions—not three zero scores.

Both models have complete saved medication-safety and reasoning category scores. Each category shows its own complete/planned count. A missing triage result does not erase an already available medication-safety category, and an available category does not repair an unavailable overall score.

The historical conditions differ, so the report supplies no score difference, ranking or general superiority claim. The future 90% coverage policy is not applied retroactively even though 17/18 exceeds 90%. The aspiration for typical models around 80 remains a difficulty/calibration objective, not permission to rescale these results.

The three optional observation scenarios are authored examples for one development item, not three independent cases or new provider outputs. MEDSAFE-019 is outside this nine-family historical panel. The report explicitly says so. Proposed ordinal levels, uncertainty sets and qualifier observations do not become 0–100 category scores. Missing reviewers retain their positions; agreement is not clinical correctness.

## New allowance, old liabilities

The user's refreshed allowance is recorded in a new versioned [authority record](../data/proposals/project_allowance_20261110_v1.json), effective **2026-11-10 23:06:00 UTC**. Nothing in the old budget metadata or receipts was reset.

- Prior estimated/reserved exposure: **$41.923258**, retained separately.
- New prospective allowance: **$50.000000**.
- New-epoch spending/reservations at this checkpoint: **$0.000000**.
- New-epoch remaining allowance: **$50.000000**, not $58.076742.

Unknown A1, the original $5 hold and the old $2 outer reservation remain. The old $0.469206 child is inside that outer reservation, not another amount to add.

The new accounting guard requires exact epoch attribution for new units, rejects rewriting old liabilities or adding a new request under a closed old unit, and counts the larger of each new unit's outer reservation or child exposure. It rejects a new reservation that exceeds the new allowance or has uncovered uncertainty. Tests explicitly check that a proposed $40 reservation fits the fresh allowance rather than being limited to the old $8.08 remainder; that test creates no reservation.

This increment records authority and supplies an assessment hook; it does **not** reconfigure or activate the sealed writer. A genuine executing controller must enforce the epoch check in its atomic admission/send lifecycle. No paid unit was admitted here, because this report work requires no model calls. The refreshed allowance is not source/history clearance, a reservation, or a license to resend uncertain/completed requests. Balance checks, billing exports and duplicate routine consent are not prerequisites.

## Checkpoint

The new tests cover score preservation, fixed denominators, non-comparable protocols, reviewer gaps, supplied-input validation, both report languages, and the allowance cutover. All prior frozen artifacts and the actual ledger are preserved. See [verification](../data/audit/beta_report_v2_verified.json).

Next useful work is a genuinely admitted bounded observation unit using the prepared three-stage protocol and the new allowance binding, followed by importing authenticated results into the separate experimental section. Native runtime/history/account bindings must be real; a mocked integration or this report cannot stand in for them. No partner or funding decision blocks the offline reporting work.
