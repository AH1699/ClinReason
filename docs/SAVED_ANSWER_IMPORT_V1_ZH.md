# 先把第二个模型的旧回答接进来

现在可以离线读取Gemini 3.5 Flash-Lite已经完成的12份回答：三个病例族，
每族中英各一例，每例都有初始轮和更新轮。原模型身份、生成设置和上下文都保留，
不是把MiniMax测试样例换个名字。

关键区别是：**有回答，还不等于有当前协议下的分数。** 这12份回答对应的新v2
判分仍然为零。系统已经构造好12个待执行的判分请求，但没有发送。
[中文结果表](../reports/saved_import_v1/SAVED_ANSWERS_ZH.md)把MiniMax现有v2成绩
与Gemini的“尚无判断”并列，旧S99成绩另放一张表，不能拿来补空白或直接作差。

## 本次接入的材料在哪里

以下编号都是已关闭S74运行中的原始事件，不是新任务，也不允许补发。

| 病例族 | 英文初始／更新 | 中文初始／更新 |
|---|---|---|
| HC-MT-MEDSAFE-015 | [0108](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0108/reservation.json)／[0124](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0124/reservation.json) | [0109](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0109/reservation.json)／[0125](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0125/reservation.json) |
| HC-MT-REASON-019 | [0147](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0147/reservation.json)／[0163](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0163/reservation.json) | [0146](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0146/reservation.json)／[0162](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0162/reservation.json) |
| HC-MT-TRIAGE-024 | [0532](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0532/reservation.json)／[0548](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0548/reservation.json) | [0533](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0533/reservation.json)／[0549](../work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8/events/0549/reservation.json) |

完整基准仍是**34族、68个病例语言单元、446项标准语言实例**。本次小切片只有
三族、六个单元、36项标准语言实例。它是描述性展示，不会偷偷变成新总分的分母，
也没有采纳最低覆盖率或缺失成绩的聚合规则。

## 为什么不能直接复制旧答案文件就算导入成功

导入器沿原记录逐层核对：预约、请求、S83／S97a历史定位、已接受状态和原始响应。
HTTP必须是200，正文必须完整读到EOF，字节数与哈希必须一致，且确实来自真实
运行。更新轮还要重新拼出原上下文，确认它引用的是同一模型、同一病例已经
接受的初始回答。新判分请求只用原解码器能看到的回答文字，不夹带模型推理。

这里有一个容易忽略的细节：S74预约里存的是**文件字节哈希**，不是规范JSON
哈希。导入器分别保存两者，不能因为JSON解析后相同，就允许文件多一个空格。
[固定来源清单](../config/saved_answer_import_v1_sources.json)绑定518份既有文件；
原S74目录也已按历史树哈希核对。原始捕获和旧审计记录没有重写。

## 不同公司的设置怎么比较

Gemini继续使用Interactions，standard、store=false、medium思考、32768输出上限。
MiniMax继续使用自己的chat-completions设置；M3.1 Flash的reasoning_effort=max
不会被套到M3上。新兼容规则有独立版本，沿用S99已经采用的模型专用条件，不改
旧匹配器，也不强迫两家公司拥有相同的设置哈希。

允许模型设置不同，不代表允许判分条件不同。来源病例、标准映射、评分器和
判分协议仍须一致。这12个新请求全部与现有`gemini_primary_v2.context`构造器
逐项相同，另有三个独立规划哈希也吻合。判分固定为gemini-3.8-flash的Standard
Interactions，store=false、medium、32768，以及`gemini-primary-catalog-ids-v2`。
旧S99虽也可能使用同名判分模型，证据协议不同，不能冒充新v2结果。

## 本地怎么查看

在项目目录运行以下命令，只会读取来源并打印结果：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_answer_import_v1 report --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_answer_import_v1 requests
```

第二条会显示待执行请求，包括公开合成病例、回答和评分标准，不会发送。
这条路由不读取密钥、不访问供应商，也不创建真实账本记录。

## 已通过什么检查，下一步还缺什么

共**23个不同的定向测试通过**：先执行22项，用时60.680秒；再补一项独立构造器
回归，覆盖全部12个请求，用时21.473秒。不是全仓库测试。范围包括来源或捕获
被改动、哈希混用、两轮依赖、真实模型设置、v2兼容性、已消费或不确定身份、
虚构结果隔离和公开命令。解码器用的机械样例只是测试，不会写成模型成绩。

接下来需要把确切来源、请求与解码器绑定到单独核验的串行执行器。真实发送前，
还必须核对跨运行已消费／不确定身份、执行原子占位，并检查新鲜价格、保守单次
预留和剩余额度。本地ID不重叠检查不能代替这些步骤。本次没有生产登记或付费
运行。未来“最多12次、最多2美元”只是计划，未预留，也不保证全部完成。

本次费用和新增预留均为**零**。累计估算加预留仍为**35.923258美元**，原50美元
内剩余**14.076742美元**。历史23美元（含原5美元）和最近整轮7.10美元全部保留，
子请求成本仍包含在整轮额度内，不能重复相加。这些数不是发票。

完整MiniMax基线仍为总分**96.65**；分诊**98.21**、用药安全**96.96**、临床推理
**94.79**。没有改分、补零或排名。已暴露病例仍按已暴露处理，临床复核、语言
等价性及合作方接口接入仍是后续独立事项。本次交付到离线评估为止。

相关文件：[导入器](../benchmark/partner_beta/saved_answer_import_v1.py)、
[公开命令](../scripts/saved_answer_import_v1.py)、
[测试](../tests/test_saved_answer_import_v1.py)、
[通过日志](../data/audit/saved_answer_import_v1_tests.txt)、
[详细结果](../data/audit/saved_answer_import_v1_readout.json)、
[保留与验收记录](../data/audit/saved_answer_import_v1_verified.json)。
