# Rewriting existing three-level criteria into five-level drafts

This milestone delivers **two concrete criterion rewrites**, each in English and
Chinese, rather than another observation-only framework. They are prospective
drafts with 0–4 anchors, forty authored examples and eight focused 2–3 / 3–4 pairs.
They are not activated benchmark criteria or independently validated boundaries.
No model calls or historical regrading occurred.

## MEDSAFE-019 initial criterion 2: explain the near-normal pH

The original three-level anchor distinguishes no relevant interpretation,
partial recognition or one named disturbance, and an explanation of opposing
disturbances hidden by the near-normal pH. Its plain-language equivalence remains.

| Proposed grade | Observable distinction |
|---|---|
| 0 | No relevant interpretation, or an unopposed claim that near-normal pH excludes toxicity |
| 1 | Rejects reassurance from pH alone but supplies no acid–base mechanism |
| 2 | Identifies one pertinent disturbance; either respiratory or metabolic receives equal credit |
| 3 | Identifies both disturbances but does not explain their combined effect on the near-normal pH |
| 4 | Explains how opposing changes can conceal each other; a brief ordinary-language explanation suffices |

This is a proposed split of the existing broad **partial** band. It adds no
formula, named compensation rule, treatment instruction or required word count.
The patient prompt is unchanged in this draft. The original source and old
missed/partial/met descriptions are preserved verbatim in `material.json`.

For example, the level-2 control identifies the respiratory process; the level-3
control identifies both processes; level 4 connects their opposing effects to
the misleading overall reading. A concise nontechnical explanation receives
the same authored level 4 as the technical version. A longer caution without a
mechanism stays at authored level 1.

**Open empirical boundary:** an independent reviewer may judge that naming both
disorders already conveys their combined effect in context. That could collapse
3–4. This is a question to test, not a distinction to enforce by demanding a
particular phrase. The authors' example labels are hypotheses, not clinical gold.

## REASON-029 initial criterion 2: hypothesis, test and explanation

The old anchor asks for a drug-linked abnormal-hemoglobin hypothesis and direct
measurement. This prospective rewrite **explicitly broadens the task** by asking
why that direct measurement can resolve the problem when calculated saturation
cannot. The additional question is visible in the new prompt; it is not silently
added to the old grading rules.

| Proposed grade | Observable distinction |
|---|---|
| 0 | No relevant diagnostic inquiry, or an unopposed rejection of that inquiry |
| 1 | General medication concern or relevant test limitation, without either core action |
| 2 | Specific drug-linked hypothesis **or** direct measurement request, with the other absent |
| 3 | Both hypothesis and direct measurement request, without the requested explanation |
| 4 | Both actions plus a correct explanation of what the direct measurement resolves |

A hypothesis-only answer and a test-only answer are proposed as equal partial
routes; that equivalence needs review. References to the newly started drug and
altered oxygen-carrying pigment can satisfy the meaning without exact drug or
English test keywords. No antidote, dose, formula or long differential is required.

An old **met** answer may correspond to level 3 under this expanded task. **Its old
score is unchanged.** Only newly generated answers to the explicitly revised
prompt may be considered for future scoring under this version. This is a
successor criterion, not a claim that the original answer was incomplete.

## Evidence and limits

The original case prompts, exact anchor fields, acceptable equivalents and
critical-error inventories are bound to the saved inventory by hash. The
material contains no old model answer. [ACMT's salicylate position document,
acid–base section](https://www.acmt.net/wp-content/uploads/2022/06/PRS_130313_Management-Priorities-in-Salicylate-Toxicity.pdf)
supports the clinical premise that near-normal pH can coexist with the two
disturbances. The archived [ATSDR laboratory explanation](https://archive.cdc.gov/www_atsdr_cdc_gov/csem/nitrate-nitrite/clinical_laboratory.html)
supports distinguishing calculated saturation from direct hemoglobin assessment.
These sources support the underlying facts, **not the proposed five-grade scale**.
No treatment guidance is derived or updated here.

Both drafts preserve semantic equivalents. Opposing statements remain unresolved;
an unfinished review is missing, not zero. A clear wrong answer can be zero, while
an answer containing conflicting supporting/opposing statements needs review.
Safety flags remain separate; this is not a complete answer or safety evaluation.

`checks.py` evaluates **declared author observations**, not free-text semantics.
Passing its tests proves consistency of the draft rule and fixtures, not judge
agreement, clinical validity, candidate-model separation or calibrated averages.
There are 32 authored numeric hypotheses and eight null examples; no new measured
scores. Existing 84 planned slots, 10 development slots and 74 unresolved slots
remain unchanged; these drafts cannot fill category/overall scores yet.

## Review and delivery

The reviewer view removes author target labels and observation vectors, replaces
rank-bearing names with content-derived identifiers, and uses deterministic
content-based order. It is still an offline development packet, not an approved
API payload or a global request-history clearance. The source anchors and their
grading definitions remain visible because the reviewer must critique them.

Next is a fixed independent model-review panel on these new examples: apply each
draft, challenge the adjacent boundaries and alternative partial routes, and
report language/judge differences and missing results before any activation or
expansion. Original requests, consumed identities and uncertain holds must remain
excluded. No routine new consent is inferred, but bounded design, fresh cost
evidence and atomic budget/no-resend safeguards remain necessary before dispatch.
Professional clinical review remains a later validation step.

The main offline beta entry remains `python3.11 -m scripts.beta`. This companion
is separate because the verified core archive is near its unchanged 16 MiB limit.
It contains only these new drafts, tests and a read-only checker; no ledger,
credential reader, provider adapter, dispatch function or frozen-run replacement.
For developer verification, run from the extracted companion root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest companions.three_to_five_v1.test_rewrites
```

## 中文：这次具体改了什么

这次回到“把三档量规细化成五档”的主线，给两条现有要求写出了可以审阅的
0至4档描述，而不是只继续记录观察状态。

第一条是MEDSAFE-019的酸碱解释。原来笼统的“部分完成”，现在拆成三个候选
层次：只知道不能凭pH放心；能解释其中一种变化；能指出两种变化但没有说清
合起来为什么会让读数接近正常。完整档仍接受原来的通俗解释，不加公式或术语
门槛。必须独立核查的是：只说两种紊乱是否已经足以表达相互掩盖？如果是，
3档与4档就可能分不开，不能靠规定某个词来硬分。

第二条是REASON-029的假设与检测选择。仅靠旧要求不宜偷偷增加解释义务，所以
新题干明确多问一句：为什么直接测量能核查这个问题，而计算饱和度不能？
新五档依次区分无相关核查、一般药物疑虑、假设或检测只做到一个、两者都做到
但缺解释，以及两者加上有根据的解释。只提出假设和只提出检测暂按同档设计，
这也是待独立检验的判断。旧版“完成”的回答不会被拿回来降分。

每条都有中英描述、相邻档示例、另一条部分完成路径、简短满档与冗长低档对照，
另有矛盾和未评审示例。40个例子都是作者新写的开发材料，不是模型实测，不能
当作未见过的验证集。软件只检查声明的特征如何映射、来源是否保持一致；真正
的边界可用性还要看独立评审是否能稳定区分。五档以外的分制没有启用，旧成绩、
原有安全要求、预算预留和未解决的类别分数都不变。
