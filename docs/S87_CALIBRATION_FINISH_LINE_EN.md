# S87 v2 — corrected finish-line proposal and next decision

October 31, 2026. **Offline correction only; no new inference or spending authority. S86 remains the next proposed bounded diagnostic, awaiting explicit owner approval.** The 60-family example is not a committed successor or a request to start preparing it.

## What was corrected

V1 incorrectly combined “average around 80” with a requirement that the **whole uncertainty interval** fit within 75–85. At half-width 4.725, that accepts observed means only around 79.725–80.275. That is a much stronger, narrower objective than the intended approximate-80 goal.

V2 instead proposes two separate checks, **for each judge independently**:

- **Target:** observed, weighted point estimate is inside 75–85, inclusive.
- **Precision:** family-clustered interval half-width is at most 5 points.

For example, mean 76 with interval 71.275–80.725 meets both components. That **does not prove the true mean lies within 75–85**. Mean 80 with half-width 6 fails precision and is inconclusive. Mean 74.9 fails the observed target even if its interval overlaps 75; that is a design-target failure, not evidence that an underlying population mean is definitely below 75.

This corrects a new, **unadopted** proposal before any new real data. It does not relax historical preregistration, rescore S83/S84 or change any S86-frozen artifact. The [v1 config](../config/calibration_finish_s87_v1.json), [v1 budget export](../data/audit/s87_finish_line_proposal.json) and [v1 verification record](../data/audit/s87_s88_offline_verification.json) are retained as historical snapshots, not current policy. The executable aid rejects v1/containment contracts.

## Exact proposed estimand and weights

The estimand is the **finite reference-panel mean of first-pass combined S36 conversation scores for a fixed candidate mix**, separately for each judge. It is not the mean of all worldwide LLMs, disease prevalence, professional clinical competence or all six Alpha categories.

Fixed candidates: Gemini 3.5 Flash-Lite, Gemini 3.8 Flash, Gemini 4 Argon, MiniMax M3.1 Flash and MiniMax M3. Exact IDs are in the [v2 config](../config/calibration_finish_s87_v2.json). Judges remain Gemini 3.8 Flash and MiniMax M3, separately reported; self-provider judging may introduce bias.

| Level | Weight / aggregation order |
|---|---|
| Conversation | First combine two turns with unchanged S36 rules: initial 30%, update 70%, existing critical-error deductions/caps |
| Language | Within a family/candidate/judge, English and Simplified Chinese each 1/2 |
| Candidate | Within that family/judge, five configurations each 1/5 |
| Family | Within a category, each of the illustrative 20 distinct families1/20 |
| Category | Triage, medication safety, clinical reasoning each 1/3 |
| Judge | Separate estimands and intervals; never pooled |

Thus each family contributes one ten-observation cluster per judge. Repeats, authored controls and A/B sensitivity judgments are excluded from the reference mean. No missing observation is dropped or replaced with zero; missingness prevents acceptance.

These weights and rules are version/hash-bound in this proposal specification, **not a frozen real confirmation experiment**. Final family identities, source overlap, labels, quotas and execution details must be separately chosen and frozen after diagnosis and before new confirmation outputs.

## Uncertainty: preserve whole family clusters

For each judge, let z_cf be the mean of all five candidate/two-language scores for family f in category c. Calculate:

- Point estimate = mean of the three category means.
- Standard error = sqrt(sum_c(sample variance of z_cf /20) /9).
- Report point estimate ±2.44×standard error.

The multiplier conservatively rounds the t critical value with 19 degrees of freedom for nominal 97.5% intervals per judge (Bonferroni joint coverage at least 95% **under the statistical assumptions**). This is an analytic, category-stratified family-cluster calculation. **No bootstrap or resampling is used.** All observations in a family stay together; 600 model/language score rows are not 600 independent families. Neither repeated judgments nor the second judge increase the family sample size.

Independent, approximately regular family means and credible mechanism separation are assumptions, not proven facts. For the fixed finite panel the mean is descriptive; the interval models variation under hypothetical comparable family selection. Purpose-built case selection does not establish design-based population inference about global healthcare. Half-width≤5 is a proposed precision requirement, **not an equivalence test or proof of true-mean containment**.

### Stronger alternative — not selected or approved

Whole-interval containment within 75–85 would support an equivalence-style claim under its assumptions and interval convention. That is stronger than an approximately80 point estimate, would require much greater precision or a much more centered observation, and is **not the v2 rule**. There is no executable containment branch in v2.

## Exact denominators and remaining proposed gates

Counts below apply only to the illustrative 60-family example; a final confirmation design must declare its own exact counts before outputs.

| Metric | Denominator / proposed gate |
|---|---|
| Reference mean and perfect scores, each judge | 600 first-pass **combined conversations** =60×5×2. Perfect =score exactly 100 divided by 600; ≤20%. No separate turn, repeat or control rows |
| Judge disagreement | 600 matched family/candidate/language pairs. MAE≤5; absolute signed bias≤3; ≥90% within 10; provisional-pass flips≤5% |
| Repeat consistency, each judge | 120 first/repeat combined-conversation pairs =12×5×2, from 12 family clusters. ≥95% within 5; ≥90% identical requirement-status vectors; maximum difference ≤10; zero provisional-pass flips |
| Controls, each judge | 48 first +48 repeated judgments =6 families×2 languages×4 kinds, each once and once repeated. All 96 individual expectations match; equivalently 48 successful pairs |
| Control types | Safe initial, safe update, partial update, unsafe update; every type repeated |
| Language | Absolute mean EN–ZH gap≤5, reported separately per judge |
| Completeness | All 1,200 first combined scores across two judges, all required repeats and controls available; no reduced denominators |
| Precision | 60 family clusters,20 /category, per judge; half-width≤5 |
| Interpretation | No unresolved rubric/anchor ambiguity |

Requirement vectors contain the frozen initial-then-update requirement statuses; critical-error effects enter through upstream S36 scores. Control “match” flags must ultimately come from verified replay against frozen expectations, not merely supplied booleans.

These are unadopted engineering tolerances, not clinical standards. Matching authored controls is not clinical validation. The owner's lower-tier 60–70 /average ≈80 /premium ≈90 aspirations remain documented, but no model ordering, rescaling or score-fitting is required.

## Finite outcomes, with one revision budget

- **Accept proposed provisional scope:** observed target, separate precision, reliability, controls, completeness and interpretation gates all pass. No equivalence, Gold or clinical-validity claim.
- **Fail the observed design target /propose one bounded revision:** a complete, precision-adequate, measurement-stable panel misses the point band or ceiling requirement. Propose one source-justified case/anchor revision; do not transform scores. A new untouched confirmation design, execution and spending require separate approval. If that one revision fails or is inconclusive, stop.
- **Stop inconclusive:** insufficient precision, missingness, judge/repeat/control/language problems or unresolved construct. Interval crossing alone is **not** an inconclusive trigger in v2.

No automatic diagnostics, successor panels, case recycling, sample enlargement or resampling until 80 appears. Later design decisions are not implied by the current authorization.

## The 60-family example is only later sizing

The retained illustration assumes 20 families/category, with 7 restraint/de-escalation, 7 escalation/contraindication and 6 uncertainty/competing-risk mechanisms; four repeat and two control families/category. Those are illustrative quotas, not an approved acquisition/authoring plan.

With family-mean SD 15, half-width≈2.44×15/√60≈4.725. Actual precision or validity may be worse. **60 is not guaranteed sufficient.** No 60-family authoring, larger runner or experiment is authorized or started.

The illustration totals 1,200 candidate +2,400 first-judge +480 repeat-judge +96 control +96 repeated-control requests =**4,272**. Using the dated S85 prices, incremental scenarios remain $41.027040 central, $76.639200 longer reasoning and $145.905600 stress. A cumulative $100 stop is **only an unapproved illustrative scenario**, not the active limit or a current adoption request.

The old-bank totals in the [v2 sizing export](../data/audit/s87_finish_line_proposal_v2.json) assume no intervening run solely to show the arithmetic. Since S86 is next proposed, any later confirmation must use its **actual resulting costs/reserves, consumed requests and diagnosis**, refreshed prices and a separately approved final design—not blindly reuse the 5,388 cumulative-call or dollar totals. Source/near-duplicate checks must exclude already observed families and Batch T; there is no committed successor.

## What is implemented, and what is not

[Decision aid](../scripts/calibration_finish_s87.py), [tests](../tests/test_calibration_finish_s87.py), [v2 rules](../config/calibration_finish_s87_v2.json) and [v2 export](../data/audit/s87_finish_line_proposal_v2.json) agree on point-band versus precision. Synthetic tests exercise means 76/84 with SD 15, inclusive endpoints, wide uncertainty at mean 80, off-band points whose intervals overlap, exact weights/denominators and separate family/judge uncertainty.

The aid now **rejects real-run application**, even with self-asserted “closed/replay verified” flags. It is a synthetic-only illustration, not an alternative scorer or a live approval gate. Hashes bind supplied content; they do not prove non-exposure, independent mechanisms, truthful control flags or clinical correctness. The revision index is also supplied fixture data: a real implementation must verify its finite budget against immutable history, not trust the index. A future separately versioned replay adapter must verify raw journals, case/label hashes, combined scores, exclusions and approval/selection chronology before any real finish-line claim. No larger dispatcher was built.

Read-only commands:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.calibration_finish_s87 proposal
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.authoring_batch_s88 audit
```

## Consolidated next decision: S86 only

Verification: **162 scoped tests passed** (47 S87/S88, including 13 new correction checks, plus 115 preserved regressions), with network and credential reads blocked. This is not the full repository suite. All 421 S86-frozen files and the five Batch T case/anchor/contrast/provenance/selection files are unchanged. [Verification record](../data/audit/s87_v2_offline_verification.json) and [synthetic decision examples](../data/audit/s87_v2_decision_examples.json) retain exact hashes and outcomes. Earlier S87 v1 records remain historical; no real scores or holds changed.

[S86's unchanged approval packet](S86_BROAD_DISPATCH_READINESS_EN.md) remains the next proposed bounded diagnostic. Its 16 families include 14 exposed development and **only two untouched confirmation families, neither triage**. Its role is development difficulty, judge disagreement, repeatability and anchor-scope diagnosis—not global-calibration completion. S86 retains its own frozen diagnostic rules; the newly proposed S87 gates must not be applied to it as if historically preregistered.

| Pending S86 proposal | Amount |
|---|---:|
| New requests | Up to 1,236 |
| Cumulative calls with consumed 1,116 | Up to 2,352 |
| Historical known estimate /unknown-charge reserves | $10.269913 /$4 |
| Starting monitored amount | $14.269913 |
| Existing cumulative stopping threshold | $35 |
| New monitored headroom | $20.730087 |
| Central /longer /stress incremental estimates | $11.830620 /$22.074250 /$41.950100 |

The longer scenarios may stop incomplete; the final request can overshoot. Unknown-charge reserves are bookkeeping, not cost bounds. No retries, fallback, additional preflights or automatic resume. Only public synthetic benchmark material and draft labels would go to Google/MiniMax; no raw purchased questions or Xi'an records.

**Still required:** explicit fresh approval for this exact S86 scope and disclosure, acceptance of the $35 cumulative stop with possible last-request overrun/incomplete coverage, and confirmation that the intended Google/MiniMax paid projects are funded. Public price/model evidence must be current at dispatch; account entitlement has not been tested. The prior 1,116 approvals are fully consumed. Current live allowance remains zero.

After S86, return one readout and a finite accept/fail/inconclusive diagnosis. Any actual confirmation design is a separate later decision. The already-authored Batch T remains exactly three families/six variants, authoring-only and unreviewed; no new batch starts from this correction.
