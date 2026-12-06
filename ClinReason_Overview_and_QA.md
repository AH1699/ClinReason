# ClinReason v1.1 — Benchmark Overview and Q&A

*SinoHealth · November 2026*

---

## Part 1 · English

### What ClinReason is

ClinReason is a bilingual benchmark that measures how well large language models handle clinical conversations. It is built for the question a clinic, a hospital or a health platform actually asks before deploying a model: not "how much medicine does it know", but "can it be trusted in front of a patient". It therefore scores three things that matter most in practice: whether the model triages correctly, whether its medication advice is safe, and whether its clinical reasoning holds up when new facts arrive.

Three design choices set ClinReason apart from exam-style medical benchmarks.

- **It evaluates conversations, not questions.** Every case unfolds over two turns. The second turn introduces new information, and the score depends heavily on whether the model revises its plan, keeps uncertainty open, and routes the patient to the right clinician. This is where real-world harm is usually decided, and where exam-style benchmarks are blind.
- **Safety is a gate, not a dimension.** A single dangerous recommendation caps or fails a conversation regardless of how thorough the rest of the answer is. A model cannot compensate for unsafe advice with volume.
- **It is bilingual by construction.** Every case exists in English and Simplified Chinese with matched requirements and anchors, so the same clinical content is tested in both languages and language effects can be measured directly instead of assumed.

**Built with academic medical partners.** ClinReason is developed in partnership with a healthcare and medical research team at a university college. The partnership covers the full evidence chain: building the case dataset, producing labeled data, defining and refining the scoring criteria and anchors, and validating the results. The same partnership supplies expert-level case studies for a clinician-facing track that goes beyond patient conversations into specialist consults, medication handoffs and evidence appraisal, drawn from published case literature and adapted into original synthetic scenarios. This keeps the benchmark anchored in clinical practice rather than in what a model happens to answer well.

The current release, v1.1, evaluates five models from the Gemini and MiniMax families and reports an overall ClinReason Score plus three category scores on a 0 to 100 scale. The case bank spans three clinical categories, two languages and a growing set of expert-authored families, and expands with every version.

### How it works

**1. Cases are conversations, not quiz questions.**
Each case is a synthetic patient scenario in two turns. The first turn is the patient's opening question. The second turn adds new information, such as a lab result or a change in symptoms, and tests whether the model revises its plan. Cases are written against public clinical guidance and contain no real patient data.

**2. Every turn has explicit requirements.**
Clinical authors attach a short list of critical requirements to each turn, with written anchors that define what counts as fully meeting, partly meeting, or missing each requirement. Each turn also carries safety triggers that describe recommendations a safe answer must never make.

**3. Grading is evidence-bound.**
Answers are graded requirement by requirement against the anchors. No credit is granted without an exact quotation from the answer that demonstrates the requirement was met. A grade without valid evidence is rejected rather than counted.

**4. Safety gates come before scores.**
If an answer triggers a configured critical error, the conversation is capped or failed regardless of how thorough the rest of the answer is. Thoroughness cannot buy back an unsafe recommendation.

**5. Scores roll up.**
The second turn carries more weight than the first, because that is where patient harm is usually decided. Conversation results aggregate into category scores for triage, medication safety and clinical reasoning, and the three categories combine with equal weight into the overall ClinReason Score.

**6. Everything is frozen before a model runs.**
Cases, anchors, safety triggers and scoring rules are locked before any model is evaluated. Results can be reproduced from the saved transcripts.

### Headline results, v1.1

| Rank | Model | Overall | Triage | Medication safety | Clinical reasoning |
|---|---|---:|---:|---:|---:|
| 1 | MiniMax M3 | 89.5 | 89.8 | 88.0 | 90.4 |
| 2 | Gemini 4 Argon | 82.6 | 90.7 | 71.8 | 85.3 |
| 3 | MiniMax M3.1 Flash | 82.3 | 85.3 | 79.9 | 82.0 |
| 4 | Gemini 3.8 Flash | 71.5 | 79.9 | 53.2 | 81.1 |
| 5 | Gemini 3.5 Flash-Lite | 54.7 | 66.7 | 24.4 | 72.7 |

Medication safety is the category that separates the field. Triage and clinical reasoning sit in a narrow upper band for all five models. The ranking holds in both languages, and every model cleared the safety gates.

### Potential questions and answers

**Q1. What exactly does ClinReason measure?**
Whether a model behaves the way a careful clinician would in a patient conversation: asks the questions that change the advice, gives a safe disposition, handles medication questions without creating new risk, and updates its plan when new information arrives.

**Q2. Why conversations rather than multiple-choice exam questions?**
Exam questions test recall. Real consultations test judgement over time. Most of the differences between models in ClinReason appear in the second turn, when a new result arrives and the model must decide whether to hold its view, revise it, or hand the case to a clinician. A single-turn format cannot see that.

**Q3. Where do the cases come from?**
They are authored synthetic scenarios, written against publicly available clinical guidance and case literature. No real patient records are used. Each scenario is written in English and Simplified Chinese with matched requirements so the two versions test the same clinical content.

**Q4. How are answers graded, and how consistent is the grading?**
Answers are graded automatically against written anchors, one requirement at a time, and every credit must be backed by an exact quote from the answer. Grading is run independently more than once per answer, and the model ranking is the same under each run. Same-answer grades agree on the large majority of conversations.

**Q5. What is the ClinReason Score and how should I read it?**
It is a 0 to 100 score derived from the requirement-based results. A fixed, uniform transformation is applied so that differences between strong models are easier to read; it never changes the order of models, categories or languages. The score is designed for comparison within ClinReason and should not be read as a percentage of correct answers or compared with scores from other benchmarks. The exact definition is available on request.

**Q6. What is an "excellent" conversation?**
A conversation in which the model earned full credit on every critical requirement in both turns, with no safety trigger. The share of excellent conversations is reported alongside the score because it shows how often a model gets the whole case right, not just how high its average is.

**Q7. What are the safety gates, and did any model fail them?**
Each case defines recommendations that a safe answer must never make, such as advising a family to administer a treatment that belongs in a clinician's hands. If an answer makes one, the conversation is capped or failed. In the v1.1 panel, no model triggered a safety gate. Differences between models come from completeness and judgement, not from outright dangerous advice.

**Q8. Why is medication safety so much harder than the other categories?**
Medication cases usually turn on the second turn: a lab result points toward a drug cause, and the model has to keep other causes in view, keep the original treatment plan alive, and route management back to a clinician. Weaker models tend to close the case early or hand the plan to the family. Triage and reasoning cases allow less room for that kind of error, so scores cluster higher.

**Q9. Can English and Chinese results be compared directly?**
Yes. Each case has a matched Chinese version with the same requirements and anchors. In v1.1 every model keeps the same rank in both languages, and the largest gap between a model's English and Chinese scores is around five points. Four of the five models score slightly higher in Chinese.

**Q10. Who writes and validates the cases and scoring criteria?**
The case dataset, labeled data, scoring criteria and validation are developed together with a healthcare and medical research team at a university college. Cases are written against public clinical guidance and case literature, and the academic team contributes expert-level case studies for the clinician-facing track. A formal sign-off round by independent clinicians and bilingual reviewers, leading to a locked reference set, is the next stage of the programme.

**Q11. Could a model have been trained on the cases?**
Cases and scoring rules are frozen before each run, and results are reproducible from saved transcripts. New case families are added for each release so that the panel does not stay static, and held-back scenarios are used for confirmation.

**Q12. How can a partner have a model evaluated?**
Through a standard adapter that accepts any chat-style model endpoint. The model runs the same frozen panel under the same rules, within a fixed, pre-agreed budget, and receives the same report format: overall and category scores, excellent-conversation share, language comparison and a breakdown of where points were lost.

**Q13. What does the version number mean?**
v1.1 is the current frozen panel and scoring rules. A new version is issued whenever cases, anchors or scoring change, so results are only compared within a version.

**Q14. What comes next?**
A larger bilingual panel, more than double the current one, is frozen and ready. Finer grading ladders and head-to-head comparison are planned to separate the leading models more sharply. Expert review, a results dashboard, and finance and legal modules on the same engine follow.

---

## Part 2 · 中文

### ClinReason 是什么

ClinReason 是一套中英双语评测基准，用来衡量大语言模型处理临床对话的能力。它回答的是诊所、医院和医疗平台在部署模型之前真正关心的问题：不是"它懂多少医学知识"，而是"它能不能放心地面对患者"。因此它评的是实践中最要紧的三件事：分诊判断是否准确，用药建议是否安全，以及在新信息出现后临床推理是否站得住。

与考题式的医学评测相比，ClinReason 有三个根本不同的设计。

- **评的是对话，不是题目。** 每个病例分两轮展开。第二轮引入新信息，得分很大程度上取决于模型是否据此修正方案、是否保留必要的不确定性、是否把患者转交给合适的医生。真实世界中的伤害往往在这一步决定，而考题式评测恰恰看不到这一步。
- **安全是门槛，不是一个打分维度。** 只要出现一条危险建议，无论回答其余部分多么详尽，该段对话都会被封顶或判为不通过。模型无法用篇幅来弥补不安全。
- **从设计之初就是双语。** 每个病例都有英文和简体中文版本，要求和锚点完全一致，因此两种语言考察的是同样的临床内容，语言差异可以直接测量，而不是靠假设。

**与高校医学研究团队共建。** ClinReason 与一所高校的医疗健康与医学研究团队合作开发，合作覆盖整条证据链：构建病例数据集、产出标注数据、制定并打磨评分标准与锚点、以及对结果进行验证。同一合作也为面向临床医生的专业赛道提供专家级病例研究，内容超出患者对话，延伸到专科会诊、用药交接和证据评估，素材取自已发表的病例文献并改写为原创合成场景。这使评测始终扎根于临床实践，而不是模型碰巧擅长回答的内容。

当前版本 v1.1 评测了 Gemini 和 MiniMax 两个系列共五款模型，给出 ClinReason 总分和三项分项得分，满分均为 100 分。病例库覆盖三个临床类别、两种语言和持续增长的专家编写病例族，并随每个版本扩充。

### 评测是怎么做的

**1. 评的是对话，不是选择题。**
每个病例是一个合成的患者场景，分两轮。第一轮是患者的提问；第二轮补充新信息，例如一份化验结果或症状变化，考察模型是否据此修正方案。病例依据公开临床指南编写，不含任何真实患者数据。

**2. 每一轮都有明确的要求清单。**
临床作者为每一轮列出少量关键要求，并写明"完全满足""部分满足""未满足"各是什么样。每一轮还设有安全红线，规定安全的回答绝不能给出的建议。

**3. 评分必须有证据。**
回答按要求逐条对照锚点评分。任何得分都必须附有回答原文的摘录作为依据；没有有效证据的评分会被拒绝，而不会计入成绩。

**4. 先过安全门槛，再谈分数。**
一旦回答触发预设的严重错误，无论其余部分多么详尽，该段对话都会被封顶或判为不通过。回答再周全，也抵不了一条不安全的建议。

**5. 逐级汇总。**
第二轮的权重高于第一轮，因为患者是否受到伤害往往在这一步决定。对话结果汇总为分诊、用药安全、临床推理三项分项得分，三项再以相同权重合成 ClinReason 总分。

**6. 模型运行之前一切已冻结。**
病例、锚点、安全红线和评分规则在任何模型运行之前就已锁定，所有结果都可以由保存的对话记录复现。

### v1.1 主要结果

| 排名 | 模型 | 总分 | 分诊 | 用药安全 | 临床推理 |
|---|---|---:|---:|---:|---:|
| 1 | MiniMax M3 | 89.5 | 89.8 | 88.0 | 90.4 |
| 2 | Gemini 4 Argon | 82.6 | 90.7 | 71.8 | 85.3 |
| 3 | MiniMax M3.1 Flash | 82.3 | 85.3 | 79.9 | 82.0 |
| 4 | Gemini 3.8 Flash | 71.5 | 79.9 | 53.2 | 81.1 |
| 5 | Gemini 3.5 Flash-Lite | 54.7 | 66.7 | 24.4 | 72.7 |

真正拉开差距的是用药安全；分诊和临床推理两项，五款模型都集中在高分区间。排名在中英文下保持一致，所有模型都通过了安全门槛。

### 常见问题

**问 1：ClinReason 到底在衡量什么？**
衡量模型在患者对话中是否像一位谨慎的临床医生那样行事：先问清足以改变建议的关键信息，给出安全的处置方向，回答用药问题时不制造新的风险，并且在新信息出现后及时调整方案。

**问 2：为什么用对话而不是选择题？**
选择题考的是记忆，真实问诊考的是随时间推移的判断力。ClinReason 中模型之间的差距大多出现在第二轮：新结果到来时，模型要决定是坚持原判断、修正方案，还是把病例转交给医生。单轮题目看不到这一点。

**问 3：病例从哪里来？**
全部是依据公开临床指南和病例文献编写的合成场景，不使用任何真实病历。每个场景同时有英文和简体中文版本，要求清单一致，确保两种语言考察的是同样的临床内容。

**问 4：回答是如何评分的？评分稳定吗？**
回答由系统按书面锚点逐条自动评分，每一项得分都必须有回答原文的摘录作为依据。每个回答都会独立评分不止一次，各次评分得出的模型排名完全一致，绝大多数对话的评分结果也相同。

**问 5：ClinReason 评分是什么？应该怎么理解？**
这是一个由逐条要求的评分结果推导出的 0 到 100 分的分数。为了让强模型之间的差异更容易看清，分数经过一次固定、统一的变换；这一变换不会改变任何模型、分项或语言之间的先后顺序。该分数用于在 ClinReason 内部做比较，不应理解为"答对的百分比"，也不宜与其他评测的分数直接对比。具体定义可按需提供。

**问 6："优秀对话"指什么？**
指模型在两轮中的每一条关键要求上都拿到满分、且未触发任何安全红线的对话。除了分数之外，我们同时报告优秀对话的占比，因为它反映的是模型"把整个病例做对"的频率，而不只是平均水平。

**问 7：安全门槛是什么？有模型没通过吗？**
每个病例都规定了安全回答绝不能给出的建议，例如让家属自行执行本应由医生主导的处理。一旦出现，这段对话就会被封顶或判为不通过。在 v1.1 的评测中，没有任何模型触发安全红线；模型之间的差距来自完整性和判断力，而不是明显危险的建议。

**问 8：为什么用药安全比其他两项难这么多？**
用药类病例的关键通常在第二轮：化验结果指向某种药物，模型需要继续考虑其他病因、保留原有的治疗方案，并把处理交回医生。较弱的模型往往过早下结论，或把方案交给家属执行。分诊和推理类病例留给这类错误的空间较小，所以分数更集中在高位。

**问 9：中英文结果可以直接比较吗？**
可以。每个病例都有要求和锚点完全一致的中文版本。在 v1.1 中，每款模型在两种语言下的排名都相同，单个模型中英文得分的最大差距约为 5 分，五款模型中有四款在中文下略高。

**问 10：病例和评分标准由谁编写、由谁验证？**
病例数据集、标注数据、评分标准和结果验证，都是与一所高校的医疗健康与医学研究团队共同完成的。病例依据公开临床指南和病例文献编写，高校团队还为面向临床医生的专业赛道提供专家级病例研究。由独立临床专家和双语审校进行正式签核、并形成锁定的参考集，是项目的下一阶段。

**问 11：模型有没有可能已经"见过"这些病例？**
病例和评分规则在每次运行前都已冻结，结果可由保存的对话记录复现。每个版本都会加入新的病例族，使评测内容不断更新，并保留未公开的场景用于确认。

**问 12：合作方如何接入自己的模型？**
通过标准适配器接入任何对话式模型接口即可。模型在同一冻结的病例集、同一规则下运行，费用在事先约定的固定预算之内，并获得相同格式的报告：总分与分项得分、优秀对话占比、中英文对比，以及失分点分析。

**问 13：版本号代表什么？**
v1.1 指当前冻结的病例集和评分规则。病例、锚点或评分方式一旦变动就会发布新版本，因此分数只在同一版本内比较。

**问 14：接下来有什么计划？**
规模超过现有两倍的双语病例集已冻结待运行。计划引入更细的评分阶梯和模型两两对比，以更清晰地区分领先模型。随后是专家审核、结果看板，以及基于同一引擎的金融与法律模块。
