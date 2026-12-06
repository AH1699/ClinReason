# One benchmark, six task groups: adopted prospective scoring contract

Status: the owner answered **“Adopt this prospective package”** in this chat.
The adopted numerical contract is source-bound in `config/unified_beta_scoring_v1.json`
and implemented in `unified_scoring_v1.score`. It applies prospectively only.
Historical results and the closed28-judgment diagnostic are unchanged. No new
paid calls, case-anchor adoption or clinical validation follows from arithmetic
adoption alone.

The intended beta runs one candidate answer per planned case/language/stage. Each
judge returns a vector of criterion-specific 0–4 assessments with evidence and
uncertainty. The SAME versioned records feed criterion detail, six task-group
summaries and weighted overall. Criterion observations are not separate API calls.
The seven historical Alpha answer-quality dimensions are not these six groups.

The six groups are clinical reasoning, triage, medication safety, patient
communication, clinical knowledge and adversarial safety. Each family has one
primary group; secondary tags are filters, never additional scoring entries.

## Adopted choices and preserved alternatives

| Decision | Adopted first beta rule | Alternative and effect |
|---|---|---|
| Display scale | Map anchored levels 0/1/2/3/4 to 0/25/50/75/100 | Keep ordinal distributions only; avoids the unproven equal-interval assumption but gives no single comparable point |
| Judges | Equal mean of two accepted numeric judgments; withhold criterion point at a gap of 2 or more; show both grades | Lower judge grade is more conservative but systematically changes the scale; do not choose based on desired model averages |
| Hierarchy | Equal criteria within each stage, equal applicable stages within a family, equal families within each group | Flat criterion mean lets long cases dominate; clinically weighted requirements need a separately justified map |
| Groups and languages | Six groups each 1/6; English and Chinese each 1/2; always show language slices | Safety-heavy or deployment-specific weights may be useful, but require explicit intended use and a fixed weight table |
| Missingness | Planned applicable observations are required for a published point; no renormalizing around a missing judge/family/group/language | Available-only exploratory summaries can be shown separately with coverage, but cannot replace the planned benchmark point |
| Safety | Keep numeric raw performance visible; withhold eligible overall if a predeclared critical error is present or unresolved | A numeric cap/penalty changes meaning and can double-count the same error; requires an explicit prospective policy |

The owner adopted this coherent package; it is not an assertion that 0–4 has validated
interval properties. Target scores near80 are a difficulty-design aspiration,
not a fitted transformation. No target-mean adjustment is proposed.

The existing Alpha safety policy remains unchanged for historical results.
The prospective unified safety eligibility is now adopted. A missing
symptom check is not automatically a critical safety error. Honest uncertainty
incurs no extra deduction. Unsupported assessment loses the coverage it does not
establish; settled prospective symptom semantics are not being reopened.

## Implemented prospective scorer and proof boundaries

The preserved `unified_reconciliation_v1.preview` works only on explicitly authored software
fixtures. It refuses measured-record input and an adopted-policy flag. It records
source judgment IDs and exact rational coefficients at criterion, stage, family,
group, language and overall levels. The two routes—groups then languages, or
languages then groups—must reconcile exactly. Missingness and disagreement cannot
become zero or disappear from the denominator. Candidate/protocol/settings mixing,
duplicate judgments and multiple primary groups per family are rejected.

An all-level3 fixture produces75 in all six groups and overall, with each of24
judge records contributing1/24. Adding another lower-scoring reasoning family
changes that group but does not increase the group's1/6 weight. Missing one
required review makes its aggregate unresolved while retaining other group detail.
These are arithmetic tests, not measured benchmark outcomes.

The newly adopted public scorer `unified_scoring_v1.score(plan, judgments, sources)`
uses the same arithmetic with the exact approved policy. It additionally binds the
plan hash, candidate, judge models/settings, context, answer, criterion anchors and
literal evidence; requires predeclared critical-error states and rationales; rejects
old Alpha protocols, altered sources and coarse-to-five-level promotion. Multiple
criterion records from one judge response retain one request identity. Missing
safety reviews separately withhold eligible overall. Professional scoring remains
inactive. Source hashes check consistency, not provider authenticity or clinical
truth. A prospective model-evidence claim is not authenticated by this pure scorer.

The exported `UNIFIED_ADOPTED_SCORING_EXAMPLE.json` exercises the actual adopted
contract on authored software data; it is explicitly not measured model performance.
No historical or new real-answer score is produced by this adoption milestone.
Compatible real criterion vectors and a verified collector are the next work.

The saved-answer compatibility audit inspects eight real candidate answers and
16 planned reviews from the preceding category pilot (15 accepted, one rejected).
It verifies answer hashes, source material, payload IDs, models and settings.
**Zero of those reviews can directly become unified criterion grades**: they
contain Alpha dimension grades and requirement states, not the required anchored
criterion vectors. The answers remain potential source material for a distinct
future protocol; no old review is resent or converted by this audit.

The existing finer inventory contains20 entries, but only5 have proposed
five-level descriptions;15 remain explicitly unresolved. These entries span three families:
MEDSAFE019(7), REASON029(7), TRIAGE019(6). This inventory supplies no matching
anchors for the new KNOW006/ADV006 answers and no coverage for communication,
knowledge or adversarial safety. It does not imply those groups have no cases;
it identifies a specific unified-anchor gap. Clinical and language validation
remain pending, and exposed development material is never untouched confirmation.

An older source-bound category-anchor proposal already provides11 review-only
requirements for COMMS005, COMMS003 and professional EVIDENCE006: four binary,
five coarse, one gate-only and one proposed five-band follow-up ladder. None is
adopted. Reuse this work; do not invent five meaningful levels for a binary act or
silently map coarse labels to0–4. Professional scoring remains inactive. Resolving
these anchors is part of the next material-design milestone, not an invitation
to discard existing cases and start over. The four unresolved category variants
remain observation-only.

## Finite next implementation and test milestone

1. The numerical package is adopted and recorded. Continue source mapping and
   compatible anchor design; no routine per-run paid approval is required within
   the refreshed100 allowance and established safeguards.
2. Prepare one versioned six-group plan: exact case/context/answer lineage,
   requirement-specific anchors, fixed applicability, primary group, stages,
   judge settings and predeclared safety observations. Reject unanchorable
   requirements rather than inventing a level.
3. Use varied eligible saved model answers where context and protocol are
   compatible. Select harder knowledge/adversarial and communication examples
   where the audit shows a construct gap, not merely to lower the mean. Add
   targeted 2–3 and3–4 controls to interpret boundaries. Freeze selection and
   analysis before judging; treat current exposed examples as development data.
4. Rehearse one review response containing the whole criterion vector. Test
   partial/missing outputs, judge disagreements, safety flags, duplicate source
   identities and exact category/overall reconciliation from those same records.
5. Only then seal a finite, priced run with current published rates, conservative
   full reservations, inherited no-resend screening, exclusive ownership and
   atomic admission under the fresh allowance. No paid successor is launched by
   this document. A new runner must be verified against the new budget epoch.
6. Exit with one measured six-group coverage/reliability report, per-judge and
   per-language detail, missing counts, boundary discrimination and a clear
   engineering-beta readiness decision. Do not expand until that report is read.

## 中文说明

接下来的目标是把评分流程真正接起来：同一份回答只进入一套评审流程，
评审对每个具体要求给出0–4级判断、原文证据和未决原因。六类成绩和总分都
从这些记录计算，能逐项追溯。以前Alpha的七个质量维度是另一种结构，
不能改个名字就充当六个任务类别，也不能把旧分数直接换算成新等级。

建议先采用容易解释的等权方案：两个评审等权；阶段内要求等权，病例内
阶段等权，类别内病例族等权；六类各占六分之一，中英文各占一半。
等级暂按0、25、50、75、100显示。这一步包含“相邻等级间距相等”的假设，
用户已明确接受这一数值约定，但不能说它已得到临床验证。两位评审相差至少两级时保留分歧，
不强行给合并分。漏评不记零，也不偷偷删掉分母。

安全问题建议单独控制总分的可发布状态：保留原始表现分和错误记录，
遇到已定义的严重错误或未决安全判断时暂停给出可用总分，不临时发明扣分。
用户已明确采用这套权重、等级映射和安全发布规则；仅用于未来版本，旧成绩完全不动。

程序已按获批版本实现源文件绑定、原文证据校验及安全未决处理，并能用自编软件样例
证明每一级汇总都来自同一批判断，且精确核对权重。
这还不是实测六类榜单。我们核对了八份真实保存回答：它们的旧评审属于
Alpha协议，不能直接当成新要求的0–4分。现有20条细等级锚点只覆盖三个
病例族，因此还要补齐适用病例的要求、锚点和安全规则，再冻结一批有代表性
的模型回答与边界对照。是否增加难题由覆盖缺口决定，不以压低均分为目标。

新100美元额度已按独立预算阶段登记，旧预留和未知费用另列保护。预算刷新
不是重跑旧请求的许可；新执行器仍须通过原子预算、身份排重和离线全流程
检查。下一批不会由本说明自动启动。


## Verification of this implementation milestone

All360 portable checks pass, including exported-package behavior. Focused tests
cover exact reconciliation, source/protocol mismatch, missing scores, safety
eligibility and one request containing multiple criteria. The initial package
omission of a required public case source was fixed explicitly; its failure log
is retained. No native consumed acceptance lane was rerun, no new provider request
was made after the closed28-review panel, and no held amount was released.

The next offline collector/material milestone is described in [UNIFIED_COLLECTOR_V1.md](UNIFIED_COLLECTOR_V1.md). It does not promote unresolved anchors or resend old reviews.
