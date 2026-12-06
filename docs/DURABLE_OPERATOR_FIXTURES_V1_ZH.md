# 不再依赖临时目录的测试归档读取

原来两份控制器模拟测试都放在系统临时目录，清理后就难以复现。现在项目内
`data/fixtures/archived_operator_v1` 保存了它们的原样副本，共十个文件、
**8,159,961 字节**。旧目录、旧引用和旧收据一律保留，没有移动或重写。

这些文件是**静态模拟资料**，不是新的模型成绩，也不是可恢复运行的生产账本。
它们放在 `work/` 外，不进入原来的 18 个历史项目账本清单；不能拿去注册运行、
续跑或追加记账。复制没有产生任何新请求、分数或费用预留。

## 核对结果

原有只读报告入口无需改代码即可读取两份副本。完整模拟仍有 68/68 组完整对话，
272 条请求被接收。中断模拟仍然一组完整对话都没有：一条候选回答被接收，
一条评判结果不确定，68 项尚未尝试，202 项因前置条件不足而阻塞。不确定响应
即使留有捕获记录，也没有变成有效分数或可安全重发的请求。

文件逐字节相同；成绩表、缺失清单、请求覆盖和比较记录完全相同。条目诊断、
安全状态和请求详情中的目录地址发生了合理变化，其余内容一致，原始响应捕获
哈希也一致。因此新的引用和快照哈希不同，不能声称整份报告逐字节相同。
68 组对话、446 个条目语言单位的原计划分母不变。

## 使用稳定副本

在项目根目录使用原来的命令，只换成新引用文件：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 report --reference data/fixtures/archived_operator_v1/complete.reference.json --reference-sha256 3309a64d96991675e0ddf18a218eb535768d5d9311013d0aa5628c4023461652
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 report --reference data/fixtures/archived_operator_v1/interrupted.reference.json --reference-sha256 eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f
```

如需查看中断副本在 90% 示例下的数量条件，可将第二条命令的模块改成
`scripts.coverage_sensitivity_v1`、子命令改成 `archive`，保留两个引用参数，
末尾加 `--policy per_language_90`。它不会启用政策或生成新的总分。

新引用绑定的是本机项目的绝对路径，解决的是当前工作区的持久复现，不代表
已经做成跨机器安装包。读取仍需要原项目证据及未修改的读取代码。旧版 `saved`、
`readout` 和核验命令继续依赖原临时引用，这是保留历史的结果；稳定交接应使用
上面显式指定新引用的命令。

本次费用 **$0**，模型调用零次，新模拟执行零次，实际账本写入和预留增减均为零。
同一 $50 总预算仍占用 **$28.823258**，可用 **$21.176742**，历史 **$23** 保留项不动。
没有启动新的付费单元，也没有改变覆盖门槛或评分方法。

文件哈希、旧收据来源及读前读后保全结果见
[核验收据](../data/audit/durable_operator_fixtures_v1_verified.json)。
