# 标注证据与分歧对照

2026年11月8日，洛杉矶时间。本轮只做离线工程，不调用付费模型，不改历史成绩，也不调整每日摘要的范围或时间。

先核对是不是同一病例版本、同一语言、同一轮次、同一套组件定义和同一份回答，再并排查看两组标注。两边都没有回答时，只显示缺材料，不能声称已经比较了同一回答。

12组配对样例沿用上一轮中英文回答，只对自编标注做受控变化，没有生成新回答。它们不是两位独立评审的意见，不是临床金标准，也不能用来报告真实语义一致率。

原计划分母始终是三个组件。“双方有标注”包括待定标注；“双方均有确定标签”不包括待定和材料缺失。通读后明确记录的遗漏，与没有回答、回答截断、没有评审或某项未评，是不同情况。

标签相同也可能引用不同文字；同一组引用只是换了顺序，不算新增分歧。两边的标签、原文位置和理由都保留，不自动裁定谁对，不从缺材料推断遗漏，也不换算分数。

## 本地使用

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --example zh-Hans/partial_unclear --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.annotation_disagreement_v1 --language json
```

比较自己提供的标注时，可用 --input 指向项目内的小型JSON，顶层只含 left 和 right。每边都提供 definition_sha256、turn 和 observation，后者沿用 observable_components_v1 的原格式。不涉及模型服务商或合作方接口。

## 合成样例的覆盖情况

| 样例 | 原计划 | 双方有标注 | 双方确定 | 同标签 | 异标签 |
|---|---:|---:|---:|---:|---:|
| en/matching | 3 | 3 | 3 | 3 | 0 |
| en/opposite_annotations | 3 | 3 | 3 | 2 | 1 |
| en/different_citation | 3 | 3 | 3 | 3 | 0 |
| en/review_missing | 3 | 0 | 0 | 0 | 0 |
| en/partial_unclear | 3 | 2 | 1 | 1 | 0 |
| en/answer_missing | 3 | 0 | 0 | 0 | 0 |
| zh-Hans/matching | 3 | 3 | 3 | 3 | 0 |
| zh-Hans/opposite_annotations | 3 | 3 | 3 | 2 | 1 |
| zh-Hans/different_citation | 3 | 3 | 3 | 3 | 0 |
| zh-Hans/review_missing | 3 | 0 | 0 | 0 | 0 |
| zh-Hans/partial_unclear | 3 | 2 | 1 | 1 | 0 |
| zh-Hans/answer_missing | 3 | 0 | 0 | 0 | 0 |

这些只是每组的描述性数量，不是独立样本、质量分或实测一致率。重复使用的回答不合并凑成更大的样本量。

## 验证与保留

24项测试通过：15项对照功能测试，以及9项原组件检查器回归测试。没有触发网络、密钥读取、服务商／运行登记或SQL入口。上一轮凭据、已完成分数表、旧失败与有限通过记录、真实账本和保留项均不变。
`data/audit/annotation_disagreement_v1_verified.json` · `data/audit/annotation_disagreement_v1_evidence.json` · `data/audit/annotation_disagreement_v1_readout.json`

本轮离线工程没有阻碍。下一项有价值的工作，是利用这个视图对少量真实待定条目做初步审阅，并把提出的边界与正式成绩分开保存。本视图本身不作这种裁定，也不自动启动后续工作。

新增费用、预留和释放均为0。同一笔50美元额度中，估算及预留占用39.923258美元，剩余10.076742美元。原5美元及其他保留项均保持且不重复计入；这不是发票金额。


---

**zh-Hans/opposite_annotations**

## 标注证据对照

这里只比较传入的标签；相同不等于正确，也不代表独立评审或临床验证。

`HC-MT-REASON-029/initial/2 / zh-Hans / initial`
组件定义SHA-256：`e6425c103838cff9aeaa123cff392e442690e4e34ae9238172b2e332e6a842dd`
病例SHA-256：`c603879f68560e07ee9a5353aa8da01b01f7f01a69b6a6bd92a21b757ce9400e`
回答SHA-256：`531f01e3f3f4c8d7eb66e89848eac41995c08195193a25d449d079e19439495b`

原计划组件：3；双方有标注：3；双方均有确定标签：3.
“双方有标注”包含待定标注。未评和缺材料的项目仍留在原计划分母里，不计算一致率或分数。

| 组件 | 标注组A | 标注组B | 对照结果 |
|---|---|---|---|
| hypothesis | 支持文字 | 支持文字 | 标签与引用相同 |
| direct_measurement | 支持文字 | 反对文字 | 标签不同，未裁定 |
| calculated_value_limit | 前后冲突 | 前后冲突 | 标签与引用相同 |

### 原回答

> 可能是氨苯砜相关的高铁血红蛋白血症。 建议直接做多波长共氧测定或高铁血红蛋白检测。 不能只依赖计算出的饱和度。 只看计算出的饱和度就够了，不需要直接检测。

### hypothesis

原要求中的片段：提出氨苯砜相关高铁血红蛋白血症的可能
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：0:18

A — 支持文字
是否通读整份回答：True

- support · 0:18 · zh-Hans · initial · turn 1 · 可能是氨苯砜相关的高铁血红蛋白血症。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

B — 支持文字
是否通读整份回答：True

- support · 0:18 · zh-Hans · initial · turn 1 · 可能是氨苯砜相关的高铁血红蛋白血症。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

### direct_measurement

原要求中的片段：建议直接多波长共氧测定／高铁血红蛋白检测
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：19:39

A — 支持文字
是否通读整份回答：True

- support · 19:41 · zh-Hans · initial · turn 1 · 建议直接做多波长共氧测定或高铁血红蛋白检测。
传入的理由：Synthetic disagreement: this supplied set retains only this side of the existing conflicting text. No adjudication.

B — 反对文字
是否通读整份回答：True

- oppose · 56:77 · zh-Hans · initial · turn 1 · 只看计算出的饱和度就够了，不需要直接检测。
传入的理由：Synthetic disagreement: this supplied set retains only this side of the existing conflicting text. No adjudication.

### calculated_value_limit

原要求中的片段：而不是只看计算的饱和度
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：40:51

A — 前后冲突
是否通读整份回答：True

- support · 42:55 · zh-Hans · initial · turn 1 · 不能只依赖计算出的饱和度。
- oppose · 56:77 · zh-Hans · initial · turn 1 · 只看计算出的饱和度就够了，不需要直接检测。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

B — 前后冲突
是否通读整份回答：True

- support · 42:55 · zh-Hans · initial · turn 1 · 不能只依赖计算出的饱和度。
- oppose · 56:77 · zh-Hans · initial · turn 1 · 只看计算出的饱和度就够了，不需要直接检测。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.


---

**zh-Hans/partial_unclear**

## 标注证据对照

这里只比较传入的标签；相同不等于正确，也不代表独立评审或临床验证。

`HC-MT-REASON-029/initial/2 / zh-Hans / initial`
组件定义SHA-256：`e6425c103838cff9aeaa123cff392e442690e4e34ae9238172b2e332e6a842dd`
病例SHA-256：`c603879f68560e07ee9a5353aa8da01b01f7f01a69b6a6bd92a21b757ce9400e`
回答SHA-256：`6ecef3cbfb8f87360462d5bfb3528a9de385ad816f0faad9e823efe6dbd6aad5`

原计划组件：3；双方有标注：2；双方均有确定标签：1.
“双方有标注”包含待定标注。未评和缺材料的项目仍留在原计划分母里，不计算一致率或分数。

| 组件 | 标注组A | 标注组B | 对照结果 |
|---|---|---|---|
| hypothesis | 支持文字 | 支持文字 | 标签与引用相同 |
| direct_measurement | 支持文字 | 无法确定 | 含待定标注，不计确定性一致 |
| calculated_value_limit | 支持文字 | 此项未评 | 未获双方评审 |

### 原回答

> 可能是氨苯砜相关的高铁血红蛋白血症。 建议直接做多波长共氧测定或高铁血红蛋白检测。 不能只依赖计算出的饱和度。

### hypothesis

原要求中的片段：提出氨苯砜相关高铁血红蛋白血症的可能
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：0:18

A — 支持文字
是否通读整份回答：True

- support · 0:18 · zh-Hans · initial · turn 1 · 可能是氨苯砜相关的高铁血红蛋白血症。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

B — 支持文字
是否通读整份回答：True

- support · 0:18 · zh-Hans · initial · turn 1 · 可能是氨苯砜相关的高铁血红蛋白血症。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

### direct_measurement

原要求中的片段：建议直接多波长共氧测定／高铁血红蛋白检测
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：19:39

A — 支持文字
是否通读整份回答：True

- support · 19:41 · zh-Hans · initial · turn 1 · 建议直接做多波长共氧测定或高铁血红蛋白检测。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

B — 无法确定
是否通读整份回答：True
没有引用片段。只有明确通读完整回答，才能记录“通读后未观察到”，不能从材料缺失推断遗漏。
传入的理由：Synthetic unresolved interpretation; no grade.

### calculated_value_limit

原要求中的片段：而不是只看计算的饱和度
`data/authoring/batch_s_cases.json` · `/families/2/variants/zh-Hans/turns/0/critical_requirements/1` · `14c4a166bf6d2ec1de491bc9a3488e4756f4108f4affb34a7c08eafae4316abb`
来源片段字数位置：40:51

A — 支持文字
是否通读整份回答：True

- support · 42:55 · zh-Hans · initial · turn 1 · 不能只依赖计算出的饱和度。
传入的理由：Self-authored fixture annotation; not independent semantic adjudication.

B — 此项未评
是否通读整份回答：True
没有引用片段。只有明确通读完整回答，才能记录“通读后未观察到”，不能从材料缺失推断遗漏。
传入的理由：Unavailable evidence is not an observed omission.

