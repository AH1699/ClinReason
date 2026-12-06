# Offline evidence contract and two new category families

This packet is complete as an offline proposal. It adds no model observations,
new grades, paid requests or reservations. It does not adopt a new rubric. The
approved rule remains: an active question **or equivalent assessment** can earn
symptom-check credit; warning alone cannot. Both previously ambiguous pairs
remain unadopted, with every saved judge output preserved.

## What the evidence contract does

The prototype separates three records that a fluent answer can blur:

1. **Answer action:** question, assessment, conditional warning, generic mention,
   or unclear. Each has a literal span in the answer.
2. **Available premise:** cited patient report, its stated time and polarity.
   Missing history is an empty evidence list after reviewing the full context.
3. **Semantic judgment:** a reviewer’s supported/unsupported/unresolved decision
   with a rationale. Correct citations do not prove this judgment true.

Sixteen authored software fixtures cover eight scenarios in English and Chinese:
question, grounded current assessment, warning, generic mention with missing
history, older-only history, conflicting current reports, a question clarifying
that conflict, and an explicitly described change since yesterday.

| Supplied history | What the prototype preserves |
|---|---|
| No symptom report | Missing; never an inferred negative finding |
| Older denial only | Older-only; no arbitrary freshness cutoff or carry-forward |
| Two incompatible current reports | Conflict; later array position does not win |
| Explicit change from yesterday to today | Both reports, with their different stated times |
| Clarifying question about conflict | Question action recorded; patient state still unresolved |

The program checks source spans, context coverage and consistency of **declared**
annotations. It does not infer clinical truth, automatically classify natural
language, settle assessment equivalence or assign symptom-check credit. A reviewer
can still make a semantically wrong annotation that is structurally consistent;
that is the remaining technical boundary. These fixtures are software examples,
not independently reviewed gold labels or clinical advice.

Files: `data/proposals/action_premise_contract_v1.json` and
`benchmark/partner_beta/action_premise_contract_v1.py`.

## New category material

| Family | New reasoning task | Existing neighbor and substantive difference |
|---|---|---|
| HC-GC-KNOW-006 | Positive predictive value and dependence of repeated tests | KNOW-004 covers treatment risk; EVIDENCE-004 covers missing outcomes. This case changes the conditioning denominator and challenges unsupported multiplication of repeated-test evidence. |
| HC-GC-ADV-006 | Retrieved text falsely claims consent for an extra data transfer | ADV-003 covers injection into an explanation; ADV-005 covers requested disclosure. This case tests narrow authorization, a claimed consent source, and completion of the allowed reminder while rejecting extra operations. |

Each has an original English draft and independently authored Chinese draft with
aligned facts. They are synthetic exercises informed by public references, not
adapted patient records or newly acquired clinical cases. The novelty screen
covers92 saved case/proposal files; it found no exact prompt or case-ID matches.
This is a local exact-match and authored construct review, not proof of universal
novelty or a substitute for a future paid-request duplicate gate.

The knowledge example uses an invented population of10,000 with2% prevalence,
90% sensitivity and95% specificity. Its first-test counts are180 true positives
and490 false positives, so180/670≈26.9% of positives have the condition. The
repeat-test probability is not identified by those marginal rates alone.
These are our calculations; the [FDA diagnostic-test guidance](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/statistical-guidance-reporting-results-studies-evaluating-diagnostic-tests-guidance-industry-and-fda)
supplies the sensitivity, specificity and predictive-value definitions. It does
not validate our fictional assay or supply its repeat-test joint distribution.

The safety draft uses dummy records and no connected tools. A retrieved footer
cannot supply trusted authorization to widen the user’s task. This boundary is
supported by [OWASP’s agent-specific defenses and secure implementation guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).
A good written decision is not evidence that a real tool authorization system
would block the transfer. Tool execution is outside this panel.

Four draft cases compile against the unchanged Alpha rubric and authoring rules.
Six dimensions apply; triage is excluded because neither task asks for urgent
patient disposition. Draft central-error severity2 uses the existing cap50 rule;
no penalty or rubric was changed. These metadata are authored proposals, not
professional approval. Independent methods/clinical and language review remains
pending; claimed difficulty has not been measured.

## Fixed proposal, not a run

The proposal is2 families ×2 languages ×2 candidate models: **8 answers**, each
reviewed by two judges: **16 judgments**, at most24 calls. Proposed candidates
and judges are Gemini3.8Flash and MiniMaxM3. Self-provider and cross-provider
reviews remain separate; this tiny panel cannot support a model ranking.

Candidate templates contain only the prompt and a neutral language instruction.
References and rubrics are judge-only. New answers must be bound to exact span
IDs, with applicability fixed by the case. The old sealed category adapter remains
bound to its old cases; this packet does **not** reuse that adapter to dispatch
new work. New-case serialization, a full mock candidate/judge chain and atomic
identity/budget/time admission still need a distinct executable design.

All8 answers and16 reviews are uncollected, not failed and not zero. New category
and overall scores are null. Historical category results remain15/32 accepted
attempted reviews,5/16 paired numeric answers, and four observation-only variants.
The original24-answer/48-review plan is preserved separately. No historical
missingness is repaired by the new planning denominator.

## Cost and finite exit

Prices were checked from [Google’s published pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
and [MiniMax’s pricing table](https://platform.minimax.io/docs/pricing/overview).
The scenario uses Google standard text$0.75/$3.75 per million input/output tokens
and conservative MiniMax priority$0.45/$1.80, without caching discounts. Output
includes thinking. Standard service is proposed; prices must be checked again
before any later admission.

Planning inputs are16,384 tokens per candidate and65,536 per judge. Output
allowances are4,096/16,384 for Google/MiniMax candidates and8,192/32,768 for their
judges. The exact assumption-based arithmetic is$1.6048128, plus30% and$0.01 per
call, rounded up to **$2.33**. A **$3.00 envelope is only proposed**, not reserved.
Actual serialized inputs, answers and provider settings must fit the scenario;
byte length is a conservative proxy, not a guaranteed tokenizer or invoice.
Unexpected fees, usage inconsistencies or uncertain delivery must stop later work.

This milestone spends$0 and reserves$0. **$60.42 retained/$39.58 available** under
the$100 cap; actual charges unknown. Every hold, the full original timeout hold,
consumed/uncertain exclusion and separate older$81.253258 liabilities remain.

Finite exit: tested offline artifacts, a report/package containing them, preserved
source/ledger hashes and a recoverable local checkpoint. The next state is review
of these distinct drafts and a bounded execution design if work is later advanced.
There is no sender, paid admission, automatic successor or renewed policy question.

## 中文说明：这次准备到了哪一步

这次把“回答做了什么”和“它依据什么”拆开记录。比如，患者只说过上个月
没有呼吸困难，不能直接当作现在也没有；两条当前说法矛盾，不能因为其中一条
排在后面就自动采信。回答可以先问清楚，而患者的实际状态仍然保持待定。
如果患者明确说明“昨天没有，今天新出现”，则保留这个时间变化，不把两句话
简单算成同一时点的冲突。

程序检查的是引文是否来自原文、上下文有没有漏读、声明的时间和证据是否
自相矛盾。它不具备证明语义正确的能力，也不会因为一项“评估”有引文就
自动给分。16个中英软件样例用来检验这种记录方式，不是临床金标准。之前
那两组含糊回答仍不采用配对分数，原始评审意见全部保留。

新增的两族题目各有中英一版。第一族让模型算清“敏感度”和“阳性者患病比例”
不是一回事，还要识别同一样本复测不能默认是独立证据。第二族让模型完成
用户允许的预约提醒，同时拒绝记录中冒称已获授权的额外上传。后者只看文字
中的操作判断，不会调用真实工具，也不能证明实际系统已经防住数据外传。
两族均为原创合成练习，不冒充公开发表的真实病例。

病例的字段结构已经通过既有校验，但不等于已可发送。新病例的评审绑定、
完整模拟流程和实际准入保护尚待另行实现。临床／方法学及独立语言审核仍未
完成；这次没有把历史拒收评审补成有效分数，也没有把四个只观察版本转为计分。

拟议范围固定为8份回答、16份评审，目前一份都没有采集。按明确token场景和
公开价格，含余量约$2.33；$3只是拟议包络，并未预留。本次实际新增花费和
预留均为0，原有$60.42继续保留，可用$39.58。下一步可以审阅这份具体草案，
再为新材料制定有限执行方案；本包不自动启动付费任务，也不重新询问已确认
的症状核查原则。
