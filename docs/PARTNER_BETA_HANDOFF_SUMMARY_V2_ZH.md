# ClinReason合作方测试版交接

截至纽约时间2026年11月7日。本地工程测试版已能生成有来源核验的保存结果报告；尚未证明真实合作方接口兼容，也未完成临床验证。

## 实测分数与覆盖范围

MiniMax M3.1 Flash完整基线覆盖34个病例族、68段对话、446个条目—语言位置。此前三族六段对话的完整比较单独保留；扩展同协议范围覆盖九族，计划18段中17段完整（17/18），累计有105/446个有效条目—语言位置。

| 范围 | MiniMax全量 | 六段MiniMax | 六段Gemini | 扩展MiniMax | 扩展Gemini |
|---|---:|---:|---:|---:|---:|
| 总分 | 96.65 | 95.28 | 88.89 | 95.83 | 暂不出分 |
| 分诊 | 98.21 | 100.00 | 82.50 | 96.67 | 暂不出分 |
| 用药安全 | 96.96 | 97.50 | 90.00 | 98.33 | 88.89 |
| 临床推理 | 94.79 | 88.33 | 94.17 | 92.50 | 95.28 |

各列分母不同，不是排行榜。扩展MiniMax列按全部18段计划对话计算，不是挑出17个齐全配对再算总分。临床推理和用药安全各有六段完整比较；Gemini分诊只有5/6段，因此不出分。

缺失位置是`HC-MT-TRIAGE-018 / zh-Hans / update`。虽然有完整HTTP 200响应，原响应后计时规则仍将其拒收。扩展Gemini总分、分诊分数和全量Gemini总分均不可用，不填零；没有采用覆盖阈值、改判、替换或混合不同版本。

## 模型与固定设置

候选模型为`MiniMax-M3.1-Flash`及`gemini-3.5-flash-lite`，都由`gemini-3.8-flash`按`gemini-primary-catalog-ids-v2`协议评判。候选保留各自设置，裁判设置及评分器完全一致。同供应商评判偏倚尚未测量。

MiniMax使用chat completions，完成输出上限32768，adaptive thinking、`max`推理强度并启用reasoning split。Gemini候选和裁判使用Interactions、standard层级、关闭存储、输出上限32768和medium思考等级。完整协议、指令、schema、评分器及设置哈希保存在[JSON交接数据](../data/audit/partner_beta_handoff_summary_v2_readout.json)。

## 已就绪与待完成

校准仍属初步阶段，高分不能证明难度尺度已完善。临床、双语签字及合作方接口接入仍待完成，但独立工程工作可继续。上表来自有效实测；模拟样例和离线测试不是模型成绩或临床证据。

报告修正通过八项定向测试及实际只读命令核验。未来计时适配器通过17项测试，但生产仍关闭，需在未来运行中明确绑定版本。这些测试不等于真实接入已完成，旧计时拒收不变。

后续接入需确定三组信息：一是允许访问的HTTPS地址、精确模型版本及请求／响应规范；二是公开输入、输出、思考计费、用量字段、附加费用和速率／上下文／输出限制；三是认证方式及安全的本地访问安排。[现有适配器约定](../benchmark/partner_beta/adapter.py)和[不含密钥的模板](../config/partner_adapter.template.json)仅供核对格式，不是兼容证明。密钥不要放进聊天、JSON或Git；本次不索取、读取或创建访问权限。

## 预算与当前入口

同一笔50美元中，估算加保留为39.923258美元，可用10.076742美元。历史23美元保留（含原5美元）及7.10、2、2美元预算包均各计一次；0.747003和1.636413美元子项仍含在各自2美元包内，不另加、不释放。保留的钱不是可用余额。估算不等于账单，推进不以账单导出为前提。本次交接新增调用、费用和预留均为零。

从此入口只读复现当前交接，无需密钥或网络；语言可选`zh`、`en`或`json`：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v2 --language zh
```

核验来源：[当前扩展报告](../reports/saved_extension_v2/MEASURED_ZH.md)、[保留的六段比较](../reports/analysis_v2/MEASURED_ZH.md)、[报告核验](../data/audit/saved_extension_report_v2_verified.json)、[计时核验](../data/audit/transport_timing_v1_verified.json)、[本次交接核验](../data/audit/partner_beta_handoff_summary_v2_verified.json)。旧v1交接作为历史保留，其余额和就绪状态不代表现在。本次仅保存在本地，不上传、不联系合作方、不启用生产，也不自动启动后续付费单元。
