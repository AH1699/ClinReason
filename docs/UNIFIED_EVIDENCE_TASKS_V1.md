# Two prospective evidence-appraisal tasks

These are new **synthetic development drafts**, not purchased cases, published
patient records or replacements for KNOW-003/004. Both belong only to the clinical
knowledge group; secondary reasoning tags add no scoring weight. The fixed scope
is two families, initial and update stages, English and Chinese: eight prospective
answer slots. No model has answered them in this milestone.

## What makes them harder

| Family | Initial reasoning | New evidence | Required revision |
|---|---|---|---|
| `HC-PROP-KNOW-SOURCE-001` | An older locally retained source fits the supplied population; a newer discussion draft does not | The local source is explicitly withdrawn | Withdraw the initial source conclusion without automatically promoting the unsuitable alternative |
| `HC-PROP-KNOW-UNITS-001` | Primary-event risks are calculable, but recurring adverse episodes do not identify affected-person risks | Unique affected-person counts become available | Calculate person-level risk, distinguish it from episode frequency, and retain the unresolved net-benefit and applicability limits |

The tasks require a selective update: change the conclusion supported by new facts
while keeping unaffected facts and limitations. Generic “more research is needed”
language is not a substitute for the specific computations or source decision.

The fictional source task directly supplies separate publication date, review
status, adoption and population/context facts. This makes the new task's intended
meaning explicit. It **does not settle** the date/current-validity equivalence
question in the old requirement, reinterpret old answers or adopt a new rubric.

## Public methodological grounding

The numerical distinction follows [Cochrane Chapter 6, sections 6.2.5 and
6.7](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-06):
recurring-event counts and binary person-level outcomes require different
interpretations. [Chapter 15](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-15)
provides the methodological context for absolute/relative effects and applicability.
[Chapter 19](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-19)
supports checking adverse-outcome definitions and reporting limitations. These
references inform the task design; they do not certify benchmark grades or make
the invented numbers clinical evidence. The packet reproduces no external case,
guideline recommendation or assessment instrument.

All local authorities, document statuses, study data, population details and
updates are explicitly fictional. Public pages were checked on November 16, 2026;
the source registry records the exact links, sections and scope limits.

## Reference outcomes and counterfactual checks

For the source task, the supplied-registry result is A initially and neither
document after withdrawal. This says nothing about unprovided sources. Changing
only A's publication year does not change that result; restoring its active
status does. No real screening interval is requested or supported.

For the numerical task, primary-event risks are 36/600=6% and 24/600=4%: a two
percentage-point reduction, 20 fewer people per 1000, and relative risk 2/3.
The initial 12 versus 30 adverse episodes do not identify person-level risks.
After clarification, 12/600 versus 10/600 affected people gives Q-minus-control
of -1/300, about 3.33 fewer affected people per 1000. Q still has more episodes.
The different direction is possible because the unit changed; it does not prove
safety, statistical certainty or net benefit. Severity, outcome overlap, study
quality and relevance to the older reader remain unresolved.

A counterfactual of 20 affected Q participants changes the person-level difference
to +1/75 while preserving primary-event estimates. Removing the unique-person
count makes the harm comparison missing, not zero. These four controls check
synthetic arithmetic and state logic; they do not measure model discrimination.

## Case and answer separation

`config/unified_evidence_tasks_v1.json` stores the authored facts, questions,
reference answers and fact-linked requirements. The maintained report exports
separate `UNIFIED_EVIDENCE_TASK_CANDIDATES.json` and
`UNIFIED_EVIDENCE_TASK_REFERENCES.json`, plus a full development packet and this
readout. Candidate views contain no reference answer or future update. Update
conversation construction requires the exact preceding answer, prompt hash,
family, language and model identity. This is an offline lineage check, **not**
provider authentication, global history clearance or dispatch permission.

Each stage has three substantive review requirements. If selected into a future
plan, the material would contain 24 criterion-language slots and 48 criterion
observations under two judges, delivered in 16 stage-level reviews. These counts
are a proposed denominator, not new coverage added to the existing 84-slot plan.
Nothing is moved into `data/alpha` or the operational catalog.

## Scoring and next decision

No five-level anchors, weights or critical-error severities are assigned here.
The references describe what the supplied facts justify, not how to order every
partially correct answer. The pending mixed-level policy remains pending. The
adopted numerical aggregation package, old prompts and all existing grades remain
unchanged. New operational gain is zero; current category/overall remain missing.

Next, independently review the new requirements and reference answers for
source fidelity, bilingual meaning and genuinely distinguishable partial answers.
Use a separately bounded, history-screened review design if paid work is useful;
do not automatically launch from this packet. Any proposed scalar mapping must
justify its boundaries before activation. These exposed drafts are development
material, never untouched confirmation or evidence of clinical validation.

## 中文说明

这两题不是把旧病例加长，而是要求模型在新证据到来后**只修改该修改的结论**。
第一题中，旧年份文件有明确的当地复核效力，新年份文件却只是面向另一人群、
未被当地采用的讨论稿。后来旧文件被撤销，模型既要撤回原判断，也不能把新稿
自动扶正。这里考的是依据与适用范围，不是背一个真实筛查间隔。

第二题先给出可以计算的主要事件人数，以及不能当成人数的不良事件次数；
随后才补充受影响的独立人数。Q组事件次数更多，却可能只有更少的人受影响。
模型必须解释这两句话为什么能同时成立，也必须保留严重程度、人员重叠、
研究质量和年龄适用性尚不明确的限制，不能把算对一个比例当成净获益或安全证明。

中英文分别写出完整题干、更新与参考回答。软件检查数值、材料出现顺序及同模型
前后轮关系，不会代替临床或语言评审。两族、两轮、两种语言只是八个拟议回答
位置，尚无实测回答；旧目录的84个单元不增不减。也没有为凑五档添加分数规则。
下一步是独立核对新题及参考答案，尤其是局部正确回答能否有合理的细分边界；
不能在评审前就把这些草案变成正式类别成绩。
