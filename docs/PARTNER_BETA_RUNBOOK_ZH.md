# 合作方beta：本地怎么跑、怎么看

先把定位说清楚：这版交付的是可测试、可追溯的工程beta，不是经过临床验证的医疗测评标准。范围固定为34个题族，每个题族都有中英文和前后两轮。一个被测模型加两位评审，完整流程通常是408次请求。

## 现在可以直接做什么

进入项目目录 `/Users/guanyunhe/Documents/ChatGPT/ClinReason`，选一个尚不存在的新目录，运行以下命令：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta rehearse --directory work/partner-beta-v1/my-fixture-run
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta status --directory work/partner-beta-v1/my-fixture-run
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta report --directory work/partner-beta-v1/my-fixture-run
```

这三步分别完成模拟运行、查看进度、输出报告。目录中会保留冻结清单、每一步的记录、独立模拟账本、JSON结果和中英文说明。模拟分数只用来检查程序是否算对，不能当成任何模型的真实成绩，也不花真实预算。

想测试中途停下，可以在第一条命令后加 `--max-fixture-calls 6`，再用 `continue-offline` 继续尚未尝试的步骤。不要删掉失败记录“重跑一次”。现在已增加带证明检查的批量命令，但随附的费用证明包为空，真实发送仍会被拦住。

## 一条命令跑完整个模拟流程

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta rehearse-command --candidate-config config/partner_beta_reference_v1.json --directory work/partner-beta-v1/my-command-fixture --max-jobs 408 --max-seconds 3600
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta status --directory work/partner-beta-v1/my-command-fixture
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta report --directory work/partner-beta-v1/my-command-fixture
```

这会经过同一个批量控制器和两类HTTP返回解析器，但返回内容由程序内置模拟产生，不建立网络连接、不读取真实密钥，账本也完全独立。继续尚未尝试的模拟步骤用 `continue-command-fixture`。新模拟可以加 `--mock-fault timeout`、`interrupt`、`rate_limit`、`missing_usage`、`malformed` 或 `release_unproven`，并用从零开始的 `--mock-fault-job` 指定故障位置。

## 参考模型已经选好，但还没发请求

第一组新参考模型选定为MiniMax M3.1 Flash，选择发生在任何新结果出现之前；评审仍是Gemini 3.8 Flash和MiniMax M3。可以先离线准备：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta start-live --candidate-config config/partner_beta_reference_v1.json --directory work/partner-beta-v1/my-reference-dry --profile-bundle config/partner_beta_proofs.template.json --max-jobs 60 --max-seconds 3600 --dry-run
```

这只冻结材料并生成下一条公开测试请求，不读取密钥、不联系供应商，也不预占费用。已有目录不能覆盖。

随附模板会返回 `billing_proof_required`，这是正常的安全停止，不是一次付费失败。当前保留的参考冻结版本是 `reference-002`；旧 `reference-001` 以“被新版本取代、零尝试”的状态原样保存。已有冻结目录用 `continue-live`，不能再用 `start-live` 覆盖。

## 真正付费前还缺哪一步

现在不用逐条手工调用内部函数了：`start-live` 与 `continue-live` 会在前台按固定顺序执行。必须明确给出 `--max-jobs`（1–408）、`--max-seconds`（1–3600）和 `--profile-bundle`。`--bucket` 默认为参考组，合作方测试应选 `partner`。跳过的依赖项也计入步骤上限，不补位。时间是在请求之间检查，并相应缩短网络超时；最后一次收尾或系统/DNS仍可能超时，不承诺强制杀进程。新授权的50美元财务硬上限不变。

这些控制器只完成模拟HTTP验证，尚未证明真实接口可用。每次真实请求必须先证明最大可能费用，再原子预占，之后才发送。

最高责任需要补齐实际输入及系统开销、思考与可见输出的总上限、适用费率与额外费用、税费和舍入。返回使用量如何换算金额是释放部分预占的另一项依据；若完整上界已成立且整笔保留，不能只因缺少较小结算额再阻塞。所有证据要对应本次实际请求、接口和模型；不能拿字符数猜token，也不能把模板里的审核标志改成true就算通过。[目前核查记录](../data/audit/partner_beta_billing_review_v1.json)配合下文的两类证据区别阅读。最高责任证据齐备后可按现有授权执行，无须再逐步索要例行批准。

证明包支持两种来源：按实际请求哈希提供的 `exact_payload_profiles`，或经过审核的 `global_envelopes`。后者必须明确覆盖允许的纯文本请求及全部输入开销，并保留文档证据、接口/模型绑定和适用范围；程序只把当前请求绑定到既有全局证明，不能把某次精确计数改成另一条请求的“证明”。当前没有随附可付费准入的完整证明包。

通过费用和授权检查后，真实模式才从进程环境读取 `GEMINI_API_KEY`、`MINIMAX_API_KEY` 或合作方配置指定的变量。不会自动执行 `.env.local`，也不会保存密钥。本批离线工作没有读取真实密钥。配置检查请保留 `--dry-run`；去掉它可能付费，仍受完整证明和现有授权约束。

真实账本在 `work/partner-beta-v1/budget.sqlite`。发送前被预算拒绝，明确记为未发送，不占用首次机会；从未进入预占的请求可以重新核查更新后的报价。发送后超时、意外缺失使用量或接口拒绝则保留记录、停止继续，不自动重试、不切换供应商。不要清空账本或删除请求记录来绕过它。

“最大费用已证明”和“可以释放部分预占”是两回事。如果全部最高责任确已证明，只是返回使用量暂时不能用于结算，可以保留有效答案，同时把整笔最高费用继续算入预算；其他独立步骤只能使用剩余空间。如果原本声称使用量可验证、实际却缺失或矛盾，则停止核对，不偷偷释放费用。

每次调用在 `invocations/NNNN/` 留下限制、逐步进度和 `terminal.json`。达到步骤/时间限制、缺证明或明确未发送后，需显式调用继续命令，且只能访问从未尝试的位置。终止记录缺失、网络投递不明、意外费用、接口拒绝或中断都需要先核对，重复运行命令不能绕过。没有后台计划任务或自动续跑。`status` 只是保存状态，不能据此断言进程活着或已经失败。

根据使用量缩小后的预占仍可能是保守上界，并非供应商发票；本地记录也不能证明账号所有外部消费。若供应商实际行为违反已核实的上限，程序会保存异常费用并停机，不能把这一风险描述成软件保证。

## 合作方给接口后怎么接

`config/partner_adapter.template.json` 是非秘密配置模板。准备文件的外层写 `provider: partner`、确切的 `model`，以及 `adapter` 对象。需要合作方提供接口地址、协议、模型名、返回及使用量格式、限流/超时、计费与输出上限；密钥只放本地环境，不进JSON、Git或聊天。

目前“类似chat-completions”只是开发假设。新合作方的持久访问配置需要在实际操作时确认，再验证接口，不能把模拟通过说成真实兼容。计划争取纽约时间11月10日下午5点前拿到访问条件，给11日留出集成时间；晚到就压缩真实验证。11月12日晚8:24的交付若仍未完成实测，会明确标为模拟测试版。

## 结果怎么读

`status` 和 `report` 都是读取保存结果，不会发起模型调用。确认关闭后再结合终止记录做完整复核。真实运行的报告按内容哈希存入 `reports/`，不会覆盖早先快照。每位评审单列总分、分诊/用药安全/临床推理三个分类分数，同时保留中英文结果、逐病例记录、缺失原因及暂定安全标记。完整总分要求该评审的68个病例语言点齐全；缺失不能记零，也不能缩小分母硬凑总分。模拟命令的报告明确保留 `measured_model_scores: null`，不冒充实测成绩。

评审分歧和中英文差异只作描述，不能据此现场调标签。旧16题族研究的有效首次评分是293/320；S99的34题族网格可复用241/680个位置，没有完整历史总分。旧结果原样附列，不和新结果混在一起排名。临床审核后置，已曝光确认题不重新变成盲测题，评分不为迎合指定平均数而调整。
