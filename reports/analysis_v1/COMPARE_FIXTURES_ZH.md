# 共同病例比较分析

仅模拟测试——同协议归档的报告比较，不是模型排名。

左／右候选：fixture-partner-gated / fixture-archived

原计划68组；左侧完整68，右侧完整0，共同完整0。

| 主题／语言 | 计划 | 左侧完整 | 右侧完整 | 共同完整 |
|---|---:|---:|---:|---:|
| all&#47;all | 68 | 68 | 0 | 0 |
| all&#47;en | 34 | 34 | 0 | 0 |
| all&#47;zh-Hans | 34 | 34 | 0 | 0 |
| triage&#47;all | 14 | 14 | 0 | 0 |
| triage&#47;en | 7 | 7 | 0 | 0 |
| triage&#47;zh-Hans | 7 | 7 | 0 | 0 |
| medication&#95;safety&#47;all | 26 | 26 | 0 | 0 |
| medication&#95;safety&#47;en | 13 | 13 | 0 | 0 |
| medication&#95;safety&#47;zh-Hans | 13 | 13 | 0 | 0 |
| clinical&#95;reasoning&#47;all | 28 | 28 | 0 | 0 |
| clinical&#95;reasoning&#47;en | 14 | 14 | 0 | 0 |
| clinical&#95;reasoning&#47;zh-Hans | 14 | 14 | 0 | 0 |

每侧原分母仍为68组对话／446个条目语言单位。取交集只改变比较范围，不改变原始收发状态，也不消除选择偏差或使不确定请求可以安全重发。

不完整覆盖政策仍未选择，总分差、正式维度差及排名均为空。各侧报告和JSON分别保留原有分数、缺失、未评估安全、身份与证据指针。

没有模型调用、新模拟执行、评分修改或付费授权。

left 快照：62c4047e7f723353a535e6e61674bb95a114e769bd60ac3b22cdf6a6786ed908
协议／评审：gemini-primary-catalog-ids-v2 &#47; gemini-3.8-flash
证据：&#123;&#39;kind&#39;&#58; &#39;durable&#95;complete&#95;simulation&#39;, &#39;reference&#39;&#58; &#39;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;complete.reference.json&#39;, &#39;reference&#95;sha256&#39;&#58; &#39;3309a64d96991675e0ddf18a218eb535768d5d9311013d0aa5628c4023461652&#39;, &#39;directory&#39;&#58; &#39;&#47;Users&#47;guanyunhe&#47;Documents&#47;ChatGPT&#47;ClinReason&#47;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;complete&#39;&#125;

left candidate&#95;settings&#95;sha256: d856b162b637929f46979f277e7fad134f0e4cf3494635a8cb61b783e084dde9

left judge&#95;settings&#95;sha256: fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504

left scorer&#95;sha256: 4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825

right 快照：deee22625f5574b045c36e2fc5214be6b73818aa9fcaaf1f2be1ea0ab1b921e1
协议／评审：gemini-primary-catalog-ids-v2 &#47; gemini-3.8-flash
证据：&#123;&#39;kind&#39;&#58; &#39;durable&#95;interrupted&#95;simulation&#39;, &#39;reference&#39;&#58; &#39;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;interrupted.reference.json&#39;, &#39;reference&#95;sha256&#39;&#58; &#39;eaa43842ae4a6a30d075ceae0716f4ef76e8d02e63457722764988480323897f&#39;, &#39;directory&#39;&#58; &#39;&#47;Users&#47;guanyunhe&#47;Documents&#47;ChatGPT&#47;ClinReason&#47;data&#47;fixtures&#47;archived&#95;operator&#95;v1&#47;interrupted&#39;&#125;

right candidate&#95;settings&#95;sha256: d856b162b637929f46979f277e7fad134f0e4cf3494635a8cb61b783e084dde9

right judge&#95;settings&#95;sha256: fd4a3d9a93a5f3c5046d217e353eb5a5150b82e97f63534abb4b4d7057eae504

right scorer&#95;sha256: 4ce10e938d414d56df6cba67620fdd3116b24bee25b258cab742d1ef89889825

[结构化证据索引](../../data/audit/analysis_report_v1_readout.json)
