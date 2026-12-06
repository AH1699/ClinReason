# ClinReason beta start here

The offline beta is usable now without a partner API. Start with the saved measured
comparison below. Production execution remains closed; this page and its status
command cannot activate a run or grant spending permission.

Latest offline engineering update (November 10): the five-call recovery link and
the older S45/S46 saved-record format are repaired, with four and six focused
checks respectively. Historical scores and missingness are unchanged; neither
repair admits a new call or certifies complete project history.
[English update](docs/S45_S46_SAVED_HISTORY_READER_V1_EN.md) ·
[中文进展](docs/S45_S46_SAVED_HISTORY_READER_V1_ZH.md).

## Open the measured results

[English report](reports/score_gap_v2/MEASURED_EN.md) ·
[中文实测报告](reports/score_gap_v2/MEASURED_ZH.md) ·
[Structured evidence](reports/score_gap_v2/measured.json) ·
[Verification](reports/score_gap_v2/verification.json)

The report explains **18 planned conversations** across nine families, including
six newly explained families. Gemini has 17 complete conversation scores;
MiniMax has 18. Of 108 planned criterion-language positions, Gemini has 105
accepted labels and **three unavailable positions**.

The Chinese **TRIAGE-018 update** was rejected by the original post-response timing
rule. Its HTTP 200 capture was not accepted as a score. Gemini overall and triage
scores remain **withheld**; missing is not zero. The full 68-conversation Gemini
headline is also unavailable. No substitute overall is calculated on the other 17.

| Cumulative nine-family result | Gemini | MiniMax |
|---|---:|---:|
| Overall | Withheld | 95.83 |
| Triage | Withheld | 96.67 |
| Medication safety | 88.89 | 98.33 |
| Clinical reasoning | 95.28 | 92.50 |

These are saved descriptive results, not an eligible model ranking. The candidates
are `gemini-3.5-flash-lite` and `MiniMax-M3.1-Flash`, judged by `gemini-3.8-flash`.
Candidate generation settings differ; the original design-only compatibility and
`numeric_comparison_eligible=false` remain. Same-provider judge bias is unmeasured.
Scores are provisional, clinical and bilingual sign-off are pending, and exposed
confirmation material is not a fresh holdout. Original intervals remain intervals,
not midpoint estimates or statistical confidence intervals.

## Check saved status without a run ID

From the ClinReason project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_status_v1
```

This reads fixed saved evidence and prints JSON with report links, separate evidence
domains, unavailable-score reasons, recorded budget and production prerequisites.
It makes no network calls, opens no database connection, reads no credentials and
does not run scoring or replay. Missing or modified required evidence causes a
nonzero exit without a score or balance summary. There are no path, activation,
account, run or budget flags; caller input cannot confer authority.

The old `shared_operator_v1 report <run_id>` and `compare <left> <right>` commands
retain their existing behavior for authenticated saved archives. They are not this
measured-result discovery command. Do not run old one-shot verifiers or stopped
diagnostics to open a report.

## Keep three kinds of material separate

| Material | What it means | Start here |
|---|---|---|
| Saved measured comparison | Accepted model answers and judge results under their original rules; missing scores stay unavailable. | [Measured report](reports/score_gap_v2/MEASURED_EN.md) |
| Adopted prospective coverage policy | `future-coverage-90-v1`: at least `ceil(9*N/10)` complete conversations in each originally planned topic and language, for explicitly bound future runs only. It does not change this historical comparison or authorize execution. | [Policy and authority receipt](data/audit/coverage_policy_v1_verified.json) |
| Synthetic demonstration | Authored contrasts and availability examples illustrate observable components. Their labels and mechanics are not measured model performance and do not feed the scorer. | [English examples](reports/offline_component_contrasts_v1/README_EN.md) · [中文示例](reports/offline_component_contrasts_v1/README_ZH.md) · [Demo verification](reports/offline_component_contrasts_v1/verification.json) |

## Recorded budget is not spending permission

At the exact saved observation time **2026-11-10T03:28:26.806922+00:00**,
estimated and reserved exposure was **$39.923258**, leaving **$10.076742** of the
**same $50** allowance. All holds remain, including the original $5 reservation;
child allocations are not counted twice.

This is **not a fresh accounting snapshot, invoice, current provider balance or
spending permission**. Hash-only checks of saved records do not refresh financial
authority. [Saved observation](data/audit/s54_s57_format_mapping_v1_verified.json).

`CURRENT_STATUS.md` remains a November 6 historical checkpoint containing
$23.691346. Do not use that balance as the current combined project total. README
and older status pages are preserved checkpoints, not instructions overriding
this entry. This milestone adds no calls, costs, claims, reservations or releases.

## What still prevents production execution

The code-owned production operator, transport and application-installation
catalogues are empty. Production activation is closed before storage, credentials
or sending. A path, model label, UUID, caller hash or `complete=true` flag cannot
open that gate.

A later, separately scoped integration needs:

1. An actual target with verified provider, resolved model/version, endpoint and
   alias/proxy relationship, ordinary codec, account and secure supplier binding.
   Partner details are not yet available; disclosure to a new third party is not
   implied by Google/MiniMax authority.
2. Authenticated relevant history and consumed/uncertain-request exclusions for
   the exact cases, roles, stages and request identities. Current production code
   requires complete real-project history; no scoped-novelty alternative is
   implemented or adopted. A new account or name does not prove novelty.
3. Reviewed application-owned production installation and transport integration
   using the existing coordinator, with durable plan/source/settings bindings,
   atomic claims and bounded single-attempt capture. Synthetic installations and
   archived fixtures are not production authority.
4. Fresh account-applicable public prices and a conservative, bounded financial
   admission within the same $50, retaining unresolved charges and holds. Billing
   exports are not a prerequisite; this saved status is not that admission.

[Detailed production boundaries](docs/S54_S57_FORMAT_MAPPING_V1_EN.md) ·
[Installation preparation](PROVIDER_INSTALLATION_V6_EN.md)

Those requirements do not block offline scoring, category-score interpretation
or missing-score reporting. This entry starts no successor and repairs no stopped
profiler, importer, witness or adapter.

## 中文使用说明

现在可以直接使用离线beta，不需要合作方API。先打开上方中文实测报告；要核对
程序读到的已存状态，可在项目目录运行同一条 `scripts.beta_status_v1` 命令。
它不需要run ID，不接受路径、激活或预算参数，也不会调用模型、读密钥或改账本。
所需证据缺失或被修改时，命令直接报错，不继续显示分数和余额。

请分清三个范围：实测报告来自已验收的模型结果；90%覆盖规则只适用于明确绑定
该规则的未来运行；合成示例只是说明可观察行为和缺失状态，不能当作模型成绩。
原18段对话全部保留。Gemini有17段完整分数，中文TRIAGE-018更新阶段仍因原时间
规则被拒收，三个条目不可用，因此总分和分诊分数继续不提供，不能补零或只取
剩下17段另算总分。

两家候选模型的生成设置不同，仅满足原设计兼容条件，不具备排名资格。
Gemini既是受测方又是评分方，同供应商偏倚尚未测量；临床审核与双语签字仍待
完成，分数均为暂定结果。

预算只展示 **2026-11-10T03:28:26.806922+00:00** 的已存观察：同一50美元额度内，
估算及预留39.923258美元、剩余10.076742美元，原5美元预留不释放。这不是实时
余额、账单、新的预算核验或付费权限；旧状态页的23.691346美元也不能替代它。

生产执行目前关闭。后续仍须明确真实目标及其路由、账户和安全凭证绑定，处理
相关历史及不确定请求的排除证据，通过正式代码集成，并按最新适用价格在原
预算内做有界准入。合作方未知信息和第三方披露权限不能靠一个名称或开关补齐。
这些限制不妨碍继续查看和改进离线评分说明、类别分与缺失分数展示。
