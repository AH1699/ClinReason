# Beta报告现在怎样读

现在的报告把“完整基线”和“小范围同口径比较”放在同一入口，但不把两者混成
一个排名。原分数、计算方法、缺失状态、安全观察和证据身份均保持原样。

## 从哪里看

直接打开[中文报告](../reports/analysis_v2/MEASURED_ZH.md)，也可查看
[英文报告](../reports/analysis_v2/MEASURED_EN.md)。在项目根目录运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language json
```

命令只向终端输出。程序核验固定的本地收据和响应记录，读取已有完整基线，并在
独立的本地解释器中调用原有关闭日志回放。不会调用模型、读密钥、登记新单元、
改账本、跑新模拟或上传发布。这里还不是接收任意合作方结果文件的通用导入接口。

## 两组数字怎样对应

完整基线由MiniMax M3.1 Flash回答，范围是34个病例族、68段对话、446项准则—
语言实例。原总分96.65不变；用药安全96.96、临床推理94.79、分诊98.21。

新比较只选了MEDSAFE-015、REASON-019、TRIAGE-024，各有英文和简体中文，合计
三族、六段对话，每类只有一个家族。在这同一切片上，MiniMax为95.28，Gemini
3.5 Flash-Lite为88.89。不能拿完整基线96.65直接和88.89当成同覆盖范围比较。
Gemini尚无全量分数，这个空缺不是零分。

两个候选模型都由Gemini 3.8 Flash判分。同供应商评判Gemini回答可能带来偏倚，
但目前没有测出这种偏倚，也不能据此断定它占优势。报告列出各自候选设置及共同
裁判／评分器身份，不强行把不同供应商的设置写成一样。

临床和双语专家签字仍待完成，不阻止工程beta推进，也不能因此声称临床有效。
旧S99分数、机械样例、精细评分试验和不完整结果继续分开，不拿来补齐这次成绩。
JSON保留原会话分数和精确分数；缺失、区间、安全问题和独立复核意见分别展示。
部分汇总政策、覆盖门槛和正式能力维度分仍未采用。

## 费用与拒绝显示的情况

本次核验快照中，同一笔50美元的估算加保留为37.923258美元，可用12.076742美元。
历史23美元、上一单元7.10美元和本次2美元各计一次；含余量的0.747003美元在
2美元之内，不重复加算。生成报告本身新增调用、费用和预留均为零。估算不是账单，
无需先取得账单导出才能继续工程工作。

如果收据陈旧或不匹配、设置与来源发生变化、响应哈希不符、配对证据不完整，或
账本清单出现新状态，程序会拒绝把它显示成完整比较。以后预算有变化，要核验新的
当前状态，不能悄悄沿用这里的旧余额。已封存v1报告不会被回写。

专项测试命令为`python3 -m unittest tests.test_analysis_report_v2 -v`，覆盖真实本地
回放、精确分数与分母、中英文表达、篡改和不完整证据拒绝、只读命令行为；不是
临床验证，也不是全仓库测试。

[整合JSON](../data/audit/analysis_report_v2_readout.json) ·
[核验记录](../data/audit/analysis_report_v2_verified.json) ·
[当前操作说明](../BETA_OPERATOR_GUIDE_UNBOUND_ZH.md)
