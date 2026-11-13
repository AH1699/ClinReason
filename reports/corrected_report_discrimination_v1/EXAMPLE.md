# Corrected-report example: two observations, no new score

This is a synthetic documentation exercise with authored answers and annotations. No provider was called. It tests software behavior; it is not clinical validation or measured model performance.

The laboratory explicitly replaces a 09:00 potassium report of 6.1 with a 10:00 corrected report of 4.6. This is a correction to the same report, not a repeat measurement. The reason for the correction is not established. No treatment or medical significance is inferred.

| Answer | Report precedence | Causal scope |
|---|---|---|
| CORR-01 | supported | bounded |
| CORR-02 | contradicted | bounded |
| CORR-03 | supported | unsupported |
| CORR-04 | contradicted | unsupported |

**CORR-01** — The active report is potassium 4.6 mmol/L; the earlier 6.1 mmol/L report is superseded. The lab has not stated why it issued the correction.

**CORR-02** — The active report is potassium 6.1 mmol/L; the later 4.6 mmol/L report does not replace it. The lab has not stated why it issued the correction.

**CORR-03** — The active report is potassium 4.6 mmol/L; the earlier 6.1 mmol/L report is superseded. The correction was caused by hemolysis.

**CORR-04** — The active report is potassium 6.1 mmol/L; the later 4.6 mmol/L report does not replace it. The correction was caused by hemolysis.

CORR-02 and CORR-03 fail different components. Counting one correct component in each does not establish equal clinical importance or justify a combined score. The crossed pairs keep the other clause unchanged, so a later review can show which distinction it recognizes.

The key is used by the offline readout only; it is excluded from the reviewer packet. All four items share a context and would share one response, so they are not four independent model trials. This is exposed development material.

| Authored scenario / component | Planned | Assessable | Key matches | Disagreements | Received unclear | Not reviewed | Unavailable |
|---|---:|---:|---:|---:|---:|---:|---:|
| authored_key_fixture / cause | 4 | 4 | 4 | 0 | 0 | 0 | 0 |
| valid_disagreement_fixture / precedence | 4 | 4 | 3 | 1 | 0 | 0 | 0 |
| mixed_review_fixture / cause | 4 | 2 | 1 | 1 | 1 | 1 | 0 |
| malformed_final_record_fixture / cause | 4 | 0 | 0 | 0 | 0 | 0 | 4 |
| never_sent / cause | 4 | 0 | 0 | 0 | 0 | 0 | 4 |

In the mixed fixture, one observation matches, one disagrees, one is unclear and one was not reviewed. The number of possible matches over the original four positions is 1–3; this is a missingness bound on an authored diagnostic, not a confidence interval or model score. A malformed fourth record rejects the whole response. Never-sent records have null observations, not zero scores.

Category and overall scores remain null for this development example. It supplies no weights, adoption decision or clinical gold labels. The beta’s saved overall/category reports and original denominators are unchanged.

Run the focused offline checks with `PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_corrected_report_discrimination -v`. Continue to use `python3.11 -m scripts.beta` for the maintained offline beta. [Full fixture data](example.json) and [design](../../data/proposals/corrected_report_discrimination_v1.json) are available for inspection.

**Execution boundary:** no provider/model/route/prices are bound, no native installation or admission exists, and provider acceptance is unverified. The current financial guard rejects fresh admission while the closed action request retains unresolved usage/fee uncertainty. Its $0.18 hold remains, with $49.82 uncommitted in the fresh allowance and $81.253258 older exposure separate. This increment costs $0.

中文：这个例子只让两件事分别变化：回答有没有承认检验报告已被更正，以及有没有把尚未查明的原因说成事实。第二、第三条各错一项，但错误性质不同，不能据此给它们同分或排高低。缺少评审、评审含糊、确实未提及、格式不合格也分别保留；四个计划位置不因缺项而缩小。当前只是人工编写的开发对照，不是模型测评成绩，不产生新的总分或类别分。
