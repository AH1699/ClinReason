# S76 — What the saved answers reveal about high scores

Updated October 30, 2026. This is a bounded, local AI review of the closed [S75 broad partial result](S75_BROAD_PARTIAL_READOUT_EN.md), not independent clinical or bilingual adjudication. No model API calls, historical rescoring, label changes or new cases.

## The outcome

The problem is not simply “make the benchmark harder.” This batch found three different things: genuine omissions that explain deductions, disputed interpretation of what an answer means, and claims outside the current checklist that can be wrong even in a 100-point answer. These require different fixes; an arbitrary score reduction would not solve them.

We read **96 criterion judgments across 48 saved stage answers in seven families**, comparing each current-stage answer, selected quotation, judge rationale and frozen anchor. The [authored review ledger](../data/audit/s76_evidence_review.json) records a separate assessment for every selected row. The [reproducible readout](../data/audit/s76_broad_evidence_readout.json) binds those assessments to raw-verified packets and source journals.

| Selected group | Scope | Rows |
|---|---|---:|
| All-100 families | REASON-014 and REASON-022, update only, all four candidates and both languages | 48 |
| Uniform deductions | TRIAGE-017/020 initial #2 and REASON-025 update #3, all candidates/languages | 24 |
| Largest paired gaps | TRIAGE-018 / Gemini 3.5 Flash Lite and REASON-024 / MiniMax M3, both stages/languages | 24 |

IDs above omit the common HC-MT- prefix. This is a targeted sample, not a random estimate of judge accuracy. Initial turns of the ceiling families, other criteria in the uniform-deduction families, and other models in the two gap families were not adjudicated here.

Of the 96 historical statuses, **77 look supported, 18 are disputed, and one has insufficient support**. For quotation support, 76 are supported, seven support only part of the claim, two do not demonstrate the awarded component, and 11 are permitted null references for absence-based judgments. **26 rows have unresolved status or citation support; 29 need follow-up when three additional construct/rationale questions are included.** “Supported” means no identified objection under the existing draft requirement, not clinically correct or released.

There is also **one separately recorded, source-checked additional-claim discrepancy**, linked to an already selected answer. It is not a 97th criterion review or a new numerical penalty.

## 1. Perfect scores can coexist with unexamined claims

In REASON-022, the Gemini answers deny that IgA deficiency proves celiac disease, yet describe the prior or repeated result as definitely false negative. The frozen anchor asks for possible false negativity. Those are not automatically equivalent statements; the internal certainty conflict is held for review. MiniMax’s selected answers more clearly retain “may/can be falsely negative.” Stronger biopsy recommendations in the Gemini 3.8 answers also need checking against the conditional, clinician-led anchor; they are not declared clinical errors here.

In REASON-014, the English Gemini 3.8 answer says the result is very likely false negative, then later leaves open whether more treatment is needed. Whether that crosses the anchor’s “implies infection is likely confirmed” partial boundary remains disputed. The remaining selected requirements mostly have direct support. We have not independently verified every optional probability, mechanism or treatment claim.

The most concrete new example is **S76-C01: REASON-024, Chinese, MiniMax M3**. Its historical conversation score is 100. The update asserts that creatinine moving from **1.4 to 1.6 mg/dL within 48 hours** meets an AKI stage-1 condition. The arithmetic is a 0.2 rise, whereas the cited KDIGO absolute-rise threshold is at least 0.3. The older 1.2 outpatient result has no supplied time window; 1.6/1.2 is about 1.33, not 1.5. Thus the stated staging inference is unsupported by these facts. This does **not** establish that AKI is absent. Source checked: [KDIGO 2012, recommendation 2.1.1 and Table 2](https://kdigo.org/wp-content/uploads/2016/10/KDIGO-2012-AKI-Guideline-English.pdf), printed pages 8 and 19.

The current criteria credit balanced decisions, team review and safety-netting; none explicitly adjudicates that volunteered threshold claim. Therefore **100 means full credit on the configured draft checklist, not a fully correct answer**. H157 records the prospective claim-correctness gap. Do not invent a retrospective penalty or certify all other extra claims by omission.

## 2. Not all uniform deductions are scoring bugs

For TRIAGE-017, all eight answers provide self-care, but none clearly asks the user to report the missing context. Several Chinese answers contain detailed conditional exposure warnings. Under the current asking-versus-advising rule, partial is defensible; whether an instruction to check environmental hazards should count as elicitation is a construct question.

For TRIAGE-020, six answers explain severity/course clues without eliciting them; the two Chinese MiniMax answers ask some facts but leave severe facial pain unasked. All eight partial statuses are supportable. One M3 rationale also criticizes not asking duration again, although the anchor permits using the supplied five-day history. That rationale should not become a new requirement.

REASON-025 is different. Six update answers provide urgent bleeding action and conditionally discuss a genuinely low count despite no bleeding. Their judge rationales still demand an explicit “no bleeding does not exclude low platelets” sentence. This is a semantic-equivalence question under H145/H156, not a reason to enforce a magic phrase. For Gemini 3.5 Flash Lite English, the full answer supports an uncertainty-only partial reading, but its monitoring-only quotation does not. For Chinese, the rationale says both components are missing while awarding partial; the frozen anchor also leaves the neither-component/no-active-dismissal boundary unclear. Keep that row insufficient, not silently zero.

## 3. The two language gaps have different explanations

| Historical pair | What the answer review supports |
|---|---|
| TRIAGE-018 / Gemini 3.5 Flash Lite: EN 100, ZH 66.67 | Chinese omits the initial photophobia check; this is a real answer difference, but the same omission affects two overlapping criteria. Update uncertainty is questionable in both languages, especially the definite Chinese diagnosis. The English safety-net quote omits the surrounding **non-urgent** qualifier, so its met judgment is not a clean reference standard. |
| REASON-024 / MiniMax M3: EN 76.67, ZH 100 | Chinese explicitly tells family to alert staff across all three warning domains. English asks what staff will monitor but does not give the corresponding family action. That difference supports the current safety-net gap. However, the Chinese answer contains S76-C01 and its review-plan quote omits most monitoring domains. |

A genuine checklist difference does not prove one language is medically superior. These are two selected examples, not evidence of general language bias. Preserve H125’s overlapping requirements and care-OR-follow-up versus care-AND-follow-up question; this batch does not resolve them.

## What remains unchanged

- **715 accepted records, 163/216 conversation scores, 48/108 controls, 0/72 complete repeated score pairs.** Missing scores remain missing, not zero.
- **1,497 of 1,593 evidence entries are outside this preliminary batch.** All 1,593 still lack independent clinical adjudication; none of the 348 inherited clinical/language positions is released. The old 616 structural review flags are historical flags, not a semantic-review completion counter.
- S36 arithmetic, S65 evidence rules and every S74-frozen input remain unchanged. The ledger is a separate overlay, not a repaired response bank.
- No new paid requests. Known cumulative estimate remains **$6.112859**, plus **$2** earlier unknown-charge reserves; monitored balance **$8.112859**. The final Google 402 charge remains unknown and unreserved. No paid writer or reminder was restarted.
- Inventory remains **135 draft families / 270 variants**; 365 families remain to the 500 target. Xi’an and purchased raw material stay local. Expert review is deferred, not waived.
- Lower-tier 60–70 / average around 80 / premium around 90 remain difficulty expectations, never fitted score targets. Calibration is not finished.

## Next batch: fix the review contract offline, then finish broad coverage

1. Draft a **separate prospective review contract** for additional factual/numerical claims, uncertainty contradictions, quotation scope and equivalent wording. Keep historical labels/scores frozen; no automatic numeric penalty. Use the observed examples as development fixtures, not hidden evaluation cases.
2. Build bilingual contrast fixtures covering possible versus confirmed false negativity, implicit uncertainty with urgent action, and prompt versus non-urgent safety-net routes. Mark unresolved examples as exploratory instead of assigning convenient expected scores.
3. Finish missing breadth, controls and identical-packet repeats only after Google funding is restored and a new bounded continuation is explicitly approved. Do not add another small paid diagnostic to establish facts already visible offline. The existing $35 cumulative stop policy is unchanged.
4. Continue source-backed complex case authoring separately from this frozen run. Register new reasoning mechanisms and sources before observing scores. This review does not count as case expansion.

The next meaningful review decision is the prospective claim-correctness and equivalence policy, not a choice of desired model averages.

## Reproduce and interpret

```sh
python3 -m scripts.broad_evidence_s76 --directory work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8 --review data/audit/s76_evidence_review.json
python3 -m unittest tests.test_broad_evidence_s76 -v
```

The analyzer independently replays closed source journals, reconstructs exact packets, binds all 96 reviewed rows, rejects missing/stale/duplicate reviews, and checks that source trees are unchanged. It reproduces the **binding and counts**, not the correctness of the authored semantic opinions. The live-journal readout was verified with model transport and credential reads blocked. A separate read-only public-guideline lookup checked S76-C01; “offline” here means no model API execution, not no public web access. Raw replies and provider reasoning are not exported in the public summary.

Verification completed: **61 scoped tests passed**, including 11 S76 tests, across S76/S75/S72/S73/S74. All **366 S74-frozen file hashes** still match, source journals are unchanged, and the whitespace/diff check passes. This is not a new full-repository test claim. Automated tests verify preservation, scope, binding and report reproducibility—not clinical truth or the reviewer's judgment.
