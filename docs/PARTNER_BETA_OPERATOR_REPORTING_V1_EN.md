# Partner beta: atomic operator and offline reporting integration

This is an additive implementation checkpoint. Earlier plans, receipts, ledgers, closed units and scorecards remain historical records, not files to rewrite. The beta deadline remains November 12, 2026 at 8:24 p.m. New York / November 13 at 01:24 UTC.

## What this increment delivers

The public operator now resolves a storage/evidence binding and continues through the existing atomic-admission core and the existing candidate/judge controller. The default production resolver still refuses **before any file, database, credential or provider I/O**. Only tests and rehearsals enroll fictional profiles in isolated temporary stores.

The exercised path is:

`public run → resolver → current-liability evidence → project lock + atomic reserve → durable execution claim → shared candidate/judge controller → mocked HTTP → S36/S99 scorecards and closed replay`

There is no alternate demo scorer. The panel remains 34 families × two languages, with initial and update candidate/judge stages: 136 candidate stages + 136 Gemini-v2 judgments. Judges are not pooled. Overall and the three topic scores retain their original weights and complete-input requirements. Mock results demonstrate plumbing, not model performance.

The first full rehearsal completed before a default-resolver control-flow issue was corrected. Its output is preserved as pre-correction evidence, not the final delivery. The final receipt identifies the corrected-route rehearsal and its exact source, run and ledger hashes.

The corrected final rehearsal completed all **272/272 mocked requests**, with 68/68 complete point-score cells, no recovery calls and zero missing cells. It uses a fixed fixture clock and saved-byte evidence. Real evidence freshness/renewal and actual partner transport remain untested; the current evidence binding expires after five minutes and cannot silently renew itself.

## Money and duplicate protection

The current evidence chain derives **$28.823258 estimated/reserved exposure and $21.176742 available** under the original $50 additional-project cap. It includes **all $23 of existing holds, including the original $5**. No billing export is required. These are practical estimates/reserves, not invoices.

This work adds **$0 cost, $0 real reservations and zero provider requests**. All fixture costs and envelopes are explicitly simulated.

The atomic store retains the unit envelope. The child request store allocates within that envelope: project exposure is the current base plus each outer envelope **once**, not the base plus envelopes plus their child requests. A measured child overage is visible and stops further work; unknown outcomes retain the envelope. Completion does not release the retained envelope. A closed unit is never resumable even when its simulated arithmetic shows unused capacity.

The project lock spans execution. Stable logical/request identities, historical consumed and uncertain identities, frozen payload exclusions and the durable execution claim block repeats. A lost commit acknowledgement requires readback; it does not trigger a retry. Stale or changed evidence stops admission/dispatch. An unknown external ledger is rejected, not silently excluded from cost accounting.

**Production overlay enrollment is not done.** A future reviewed storage policy must register the project lock, exact outer ledger and its child allocation ledger. It must count the outer commitment once, verify the child linkage, retain unknown charges, and still detect unrelated/new ledgers. The present frozen 18-file ledger inventory must not be bypassed by filtering out unfamiliar files. The implementation tests cooperating writers and SQLite crash/commit scenarios; it does not claim power-loss durability, control of uncooperative external writers, live provider compatibility or an all-in billing guarantee.

## Scoring, missing data and comparisons

[Prospective reporting](../benchmark/partner_beta/prospective_reporting_v1.py) reuses the existing [missing-score mechanics](../benchmark/partner_beta/missing_reporting_v1.py) and [aligned finer-stage contract](../benchmark/partner_beta/finer_stage_contract_v3.py).

- The canonical complete-input card is preserved separately. A conversation needs both candidate stages and both accepted judgments. Rejected, unknown, not-dispatched, dependency-blocked and absent-score states stay explicit; missing never becomes zero.
- The prospective path defaults to **policy unselected**. It emits language/topic denominators and reasons, but no provisional partial-data overall. An explicit fixture configuration can preview floors, interval handling and arithmetic; it cannot adopt a production policy. The proposed 90%-per-language rule remains unselected/unadopted.
- Comparisons use common complete case/language units, the original planned denominators, matching case versions and matching judge/scorer/settings. Candidate identity may differ; incompatible protocols do not become a ranking. The current operator self-comparison tests this interface only, not two distinct models.
- Current topic outputs remain triage, medication safety and clinical reasoning, weighted one-third each. Separately versioned quality-dimension mappings are descriptive proposals. A criterion has at most one primary allocation; secondary tags never add numeric credit. Mixed, unmapped and unsupported dimensions remain unmeasured. No dimension total or replacement overall is enabled.

The full operator report explicitly exposes `quality_dimensions.status = unmeasured_no_adopted_mapping`, null mapping version/dimension list/totals, its exact 34-family scope and separate topic-completeness counts. It does **not** apply the three-family finer-pilot mapping to all 34 families or invent a universal dimension list, even when all topic cells are complete.

## What the saved evidence actually says

The preserved canonical reference is MiniMax M3.1 Flash with Gemini 3.8 Flash judging: **96.65 overall**, triage **98.21** (14/14 language cells), medication safety **96.96** (26/26), and clinical reasoning **94.79** (28/28). These are existing engineering-reference observations, not new scores or clinical validation. There are 42 perfect scores among 68 cells. The earlier numerical score-distribution target was removed. **No numeric distribution target is adopted; saved results must not be fitted to one.** The goal is defensible scoring and useful discrimination, not a predetermined mean or spread.

The older finer pilot v1 has one rejected output and no accepted grades; its closed journal proves the remaining 15 requests were never dispatched. Its v2 successor has five accepted outputs, one rejection and ten proven never-dispatched requests. The six accepted primary ordinal points are one level 3 and five level 4. All four repeats in each closed pilot are explicitly marked not dispatched, not unknown delivery. Of 40 planned criterion-language-stage instances, only 10 have proposed five-level anchors; 30 remain unanchored. The mapping allocates 26 instances to one primary dimension and leaves 14 mixed/unallocated. These counts overlap missingness; they must not be summed as disjoint failure categories.

The new offline diagnostic exposes this coverage, distribution and repeatability evidence using the original protocol validators. It never upgrades old outputs into accepted v3 results. The aligned v3 contract currently has **zero live observations**. Calibration remains inconclusive; no scorer, anchors, thresholds or case populations were changed.

## Reproduce and inspect

Run from the repository root with `PYTHONDONTWRITEBYTECODE=1`:

```sh
python3 -m unittest tests.test_atomic_operator_v1 tests.test_atomic_admission_v1 tests.test_partner_liability_binding_v1 tests.test_partner_beta_gated_v3 tests.test_prospective_reporting_v1 tests.test_missing_reporting_v1 tests.test_finer_stage_contract_v3 -v
python3 -m scripts.atomic_operator_v1 rehearse
python3 -m scripts.prospective_beta_report_v1 --operator-artifacts /absolute/path/from/rehearsal
```

The rehearsal creates a new temporary artifact directory. It never resumes an existing unit. The reporting command verifies its bound artifacts and writes a new report to another temporary directory. The optional `--fixture-preview-policy` takes an explicit configuration for preview only. The default `run` command remains disabled.

See the [delivery receipt](../data/audit/partner_beta_operator_reporting_v1_verified.json) for the exact tested scope, corrected final artifact paths/hashes and preservation proof. The full repository suite and live partner integration are not claimed.

## Remaining decisions and next work

Partner endpoint/model/access, current price/account evidence and a reviewed production storage/credential binding are needed **later for live compatibility**, not for offline reporting progress. No production enrollment was created here. A same-protocol second model is needed for an actual model comparison. Clinical/language review, any partial-coverage policy adoption and any experimental scorer/mapping adoption remain separate methodological decisions.

The independent operator/reporting increment is complete when its receipt is verified. The next useful bounded work is partner-facing report packaging and regression/acceptance checks using saved evidence; no new calibration loop, paid pilot, new cases or publication is implied.
