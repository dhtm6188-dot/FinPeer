# FinPeer

[**打开 FinPeer 网页版 →**](https://dhtm6188-dot.github.io/FinPeer/)　·　[双模型演示](https://dhtm6188-dot.github.io/FinPeer/#demo)　·　[网页使用指南](docs/web.md)

**v0.8.0** 支持浏览器直接核查中文年报，无需安装或敲命令。选择 **Try a sample report** 试用，或拖入文字版 PDF，确认财年后点 **Run review**。默认使用本地关键词规则。选择 **API settings** 可接入自己的模型，核对发送地址和脱敏摘录后再授权。原始 PDF 在浏览器本地解析。

[English](README.md) · 简体中文

**给年报写可复现的测试。** 用 Python 复算披露数据，输出带页码、计算过程和核查建议的 Markdown 报告。

Reproducible checks for annual reports. Runs locally with synthetic examples. No API keys required.

[示例报告](examples/report.md) · [原始示例表](examples/source.txt) · [贡献指南](CONTRIBUTING.md) · [MIT](LICENSE)

## 先看双模型演示，再接自己的 API

在仓库根目录运行以下命令，可离线对照 GPT-6 Luna 和 DeepSeek Flash 的真实历史结果，无需密钥或付费。

```bash
python3 -m finpeer.claim_review demo
```

[查看双模型示例](docs/api-demo.md) · [接入指南](docs/providers.md) · [配置模板](examples/provider.env.example)

内置两家服务的预设。其他兼容 Chat Completions 的服务可用 `--model custom`，在本地配置 HTTPS 地址、模型名和计费参数，通过环境变量 `FINPEER_API_KEY` 提供自己的密钥。项目不提供共享密钥或额度。先用 `python3 -m finpeer.claim_review run --sample` 离线查看示例报告。

## 年报语义核查

自动定位经营现金流解释，核对 9 个合并报表项目的变动方向。支持本地 Qwen、GPT-6 Luna 和 DeepSeek Flash。模型读取语句和目标项目，程序在本地核对数字与证据页。云端调用必须显式开启。

```bash
python3 -m finpeer.claim_benchmark datasets/FinPeer-Claims --lang zh
```

[使用步骤](docs/claim-review.md) · [数据集](datasets/FinPeer-Claims/README.md) · [实验报告](docs/v07-study.md)

66 家公司、125 对陈述和报表项目中，只有 2 处被标为方向冲突。公司层面回放出现共同误读，语义提示不会自动改变公司得分。

## v0.6.0 年报文本与外部证据

新增管理层讨论文本特征、与沪深 300 的行情对照、单独披露的三季报核对，以及 2007—2026 年证监会处罚栏目索引。年度统计以发布日期为准，2026 年截至 12 月 28 日。检索命中后仍需逐项核实公司及涉事财年。

新测试集有 153 家公司。完整模型命中 1/14、误报 1/139，旧版混合模型命中 0/14、误报 3/139。漏报仍多，保留原有默认规则。

```bash
python3 -m finpeer.evidence_replay docs/v06-counts.csv --lang zh
```

[回测结果](docs/v06-study.md) · [证据与模型流程](docs/multisource.md) · [监管目录](docs/enforcement.md)

## v0.5.0 机器学习与多模型对照

303 家公司用于训练，另用 82 家无标签公司确定阈值，最后在 139 家不同公司的 2023 年报上检验。默认规则与混合模型都能评分的 104 家公司中，混合模型多检出 1 家，少误报 2 家。全体测试样本中仍漏报 12/14，不能据此推断全市场有效性。

```bash
python3 -m finpeer.ml_replay docs/ml-results.csv --lang zh
```

[完整结果](docs/ml-benchmark.md) · [训练与防泄漏方法](docs/ml.md) · [七种方法的混淆矩阵](docs/ml-tables.md)

## v0.4.0 行业自适应阈值

新增可选的同行比较。按行业和财年分组，逐家公司排除自身。每个指标少于 5 家有效同行时，沿用固定阈值。

```bash
python3 -m finpeer.industry examples/peers.json --metrics --format md --lang zh
python3 -m finpeer.peer_replay docs/peer-results.csv
```

第一条命令使用虚构示例，第二条复算历史分组结果。73 家新公司的主测试中，两版都命中 1/8、误报 1/65。尚未证明误报下降，单份报告默认保留固定评分。[方法](docs/industry.md) · [完整回测](docs/peer-benchmark.md)

## v0.3.0 复核优先级和回测

新增 7 个信号，总分 9 分。5 分起提示优先复核，3–4 分仅列入观察。分数不代表造假概率。命令默认使用英语，报告可切换至中文。

```bash
python3 -m finpeer examples/screen.json --lang zh
python3 -m finpeer.replay docs/benchmark.csv
```

在第二批独立公司的历史回测中，旧版命中 0/7，误报 0/30。新版命中 4/7，误报 3/30。样本误报率为 10%，无法保证新数据也能维持这个水平。[评分方法](docs/screen.md) · [完整实验及局限](docs/benchmark.md)

## 历史案例 · 康美药业

以下示例演示原有的 13 项检查。康美药业 2017 年原始年报中，货币资金和所列有息债务分别占总资产的 49.70% 和 39.55%。[历史案例](examples/kangmei/README.md)将当时可见的数字与事后监管结论分开。[复算报告](examples/kangmei/report.md)展示了资金筛查结果和统一单位后只剩 3 粒差额的库存例子。

```bash
python3 -m finpeer examples/kangmei/case.json --lang zh
```

新增规则使用人工核对过的结构化输入，详见[规则说明](docs/checks.md)。历史示例的信息截止日为 2018 年 4 月 26 日。筛查阈值是在已知结果后选定的，未经独立验证，无法据此评价预测能力。

## 虚构示例

在项目根目录使用 Python 3.10+。以下入门示例只依赖标准库，工厂和数字均为虚构。

```bash
python3 -m finpeer examples/demo.json --lang zh
python3 -m unittest discover -s tests -v
```

| 规则 | 教学工厂的复算结果 | 接下来查什么 |
| --- | --- | --- |
| QTY-01 产销存 | 期初 1,200 件，加生产 8,000 件，减销售 7,500 件，得 1,700 件。表中列示 1,675 件 | 25 件差额是否有其他出库记录？ |
| REV-01 客户集中度 | 前五大客户销售额占比 40.00%，与示例表一致 | 销售额和营业收入是否使用同一合并范围？ |
| CF-01 存货调整 | 间接法现金流调节项为 −75,000 元，与示例表一致 | 是否有非现金转用或合并范围变化？ |

试着复制 [demo.json](examples/demo.json)，将 `other_net` 从 `null` 改成 `-25`，模拟已查证另有 25 件用于赠样。重新运行后，第一条会变为「算术一致」。真实核查中只在有凭据时填写其他净变动，不用差额反推事实。

默认生成英文报告，添加 `--lang zh` 可生成中文报告。公司名称、产品名和单位沿用输入内容。以下命令用于复现仓库中的英文示例。

## 从表格开始

```bash
mkdir -p local
python3 -m finpeer.extract examples/template.json examples/source.txt > local/case.json
python3 -m finpeer local/case.json > local/report.md
diff -u examples/report.md local/report.md
```

[提取模板](examples/template.json) 中每行由页码、行首标签、列名列表组成。页码从 1 开始，标签和数值之间用空白分隔。用 `_` 跳过一个数字列，用 `[]` 后缀把多个值追加到同一列表。金额字段后缀 `_yuan` 表示元，`_wan` 表示万元。数量为整数，金额以十进制字符串保存。

### 可选的文本型 PDF 支持

为自己的文件复制并修改模板。对于实际报告，删除 `synthetic`，设置 `"source": "current"` 并在模板顶层添加 `"sources": {"current": {"url": "https://example.org/report.pdf"}}`，替换成实际公开来源。提取前核对每个字段的单位、期间和列序。每次读取一个文档，可只保留需要的规则。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-pdf.txt
.venv/bin/python -m finpeer.extract local/template.json local/report.pdf > local/data.json
python3 -m finpeer local/data.json
```

提取器适用于具有唯一行首标签、数字列可用空白分隔的单行表格。重复行、缺少标签或列数不符会中止。暂不支持扫描件、跨行表头自动识别及任意版式。复杂表格可人工核对后按 JSON 格式录入。请检查输出引用再分享报告。

## 如何解读

算术一致只说明在给定假设下数值相符。未解释的差额可能来自口径、非销售变动、舍入或提取错误。FinPeer 不验证交易真实性，也不提供审计意见或投资建议。

欢迎提交带合成样例的规则、边界条件和误报修复。详见[贡献指南](CONTRIBUTING.md)。
