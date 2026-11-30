# 对照两级预测阈值

本地候选版 `0.5.0rc2+research.1` 使用同一份 DNA 编码和冻结的双层森林做对照。每个输入文件都产生一份 rc2 默认设置结果（第一级 0.5，第二级逐类 ct）及一份按研究阈值计算的结果。

[Linux 研究安装包](candidate/incfinder-research-kit.zip) · [安装与首次设置](downloads.zh-CN.md#research-install)

<a id="tune-both"></a>
## 用一条命令设置两级阈值

```bash
incfinder research input/reads.fasta -o results/trial --stage1 0.3 --stage2 0.5  # 将第一级门控设为 0.3，第二级 21 类阈值统一设为 0.5。
```

| 记录 | 第一级概率 | 门控（默认 → 研究） | 默认分型 | 研究分型 |
| --- | --- | --- | --- | --- |
| test_frag_000000001 | 0.516 | 通过 → 通过 | IncFIA;IncFIB;IncFII | Inc Unclassified |
| test_frag_000000002 | 0.346 | 未通过 → 通过 | Inc Unclassified | Inc Unclassified |

表中第一级概率保留三位小数。第二条在默认侧缺少全部 21 个第二级概率。放宽门控后，它的特征实际进入第二级森林，得到的 21 个概率均未达到 0.5。第一条始终通过门控，标签变化来自第二级阈值。

打开 `results/trial/file-0001/research/comparison.tsv`，或同目录的 `comparison.xlsx`。工作簿 Comparison 表按行比较判定，Thresholds 表列出两侧实际使用的逐类阈值。

[样例对照 TSV](examples/research/comparison.tsv) · [样例对照工作簿](examples/research/comparison.xlsx) · [21 类完整概率对照](data/research-probabilities.tsv)

<details markdown="1"><summary>查看实际工作簿中的判定表和阈值表</summary>

[![Comparison 工作表](media/research-workbook-comparison.png)](media/research-workbook-comparison.png)

Comparison 工作表的 G3 为 1，表示第二条记录实际新增了第二级森林评分。H3、I3 分别显示该条在两种设置下的最终标签。

[![Thresholds 工作表](media/research-workbook-thresholds.png)](media/research-workbook-thresholds.png)

Thresholds 工作表第 5 行给出统一阈值示例中的 IncFIB。D5 是冻结值 0.43，E5 是研究值 0.5。此工作簿的全部 21 个研究阈值都是 0.5。

</details>

<a id="file-batch"></a>
## 默认输入、指定文件与目录批处理

```bash
incfinder research  # 默认读取当前目录下的 input/，在 results/ 下新建 run-… 目录。
```

```bash
incfinder research mixed -o results/mixed-run  # 将目录中的独立 FASTA 和 FASTQ 文件组成一批，写入指定的新目录。
```

安装包的 mixed/ 用 FASTA 和压缩 FASTQ 分别保存同一组公开记录，可用来核对两种格式的兼容性。程序按文件分别计算，行号在每个文件内从头编号。一个文件可以包含同格式的多条记录，将两种格式拼进一个文件会在输入校验时报错。

<a id="project-policy"></a>
## 用一份配置处理整批文件

在项目目录的 study.toml 中保存以下设置。配置内相对路径从该文件所在目录起算，命令行显式传入的相对输入和输出路径从当前工作目录起算。

```toml
input_dir = "mixed"  # 逐个读取此目录下的输入文件。
results_dir = "project-results"  # 每个批次在此根目录下新建 run 目录。
stage1 = 0.3  # 第一级概率达到 0.3 即进入第二级。
stage2_file = "thresholds.tsv"  # 按冻结的类别顺序读取 21 个第二级阈值。
```

[study.toml](examples/research/study.toml) · [调节前的阈值表](examples/research/thresholds.tsv) · [实拍调节后的阈值表](examples/research/thresholds-edited.tsv)

阈值表四列依次为 model_key、label_order（0–20）、label_name、threshold。只改最后一列。实拍中将 IncFIB 从 0.43 改为 0.50，其余类别沿用 ct。若各类共用数值，可将 stage2_file 整行换成 `stage2 = 0.5`。要使用默认逐类阈值则写 `stage2 = "ct"`。

```bash
incfinder research --config study.toml  # 用同一门控和同一张逐类阈值表处理目录中的两个文件。
```

命令行显式阈值优先于 TOML 的对应项。显式传入 `--stage2` 会替换整组已配置阈值。TOML 中第二级只选一种写法。两级均按“大于或等于”判定。两级阈值均省略时，两侧都使用 0.5 和 ct。

<a id="study-output"></a>
## 找到输入、实际参数和报告

| 批次内路径 | 如何阅读 |
| --- | --- |
| `batch_summary.json` | 逐文件记录状态、输入路径与摘要、file 编号及运行 ID。失败时可定位停止处理的文件。 |
| `policy.json` | 本批使用的第一级门控、第二级模式及按类别排列的完整数值。 |
| `file-0001/reference/` | 默认设置的 CSV、Excel、概率数组、DNA 特征矩阵及可校验的 run_summary.json。 |
| `file-0001/research/` | 包含 comparison.tsv、comparison.xlsx、thresholds.tsv、probabilities.npz 和 summary.json。新放行的记录有第二级森林新算的概率，未通过的记录以 NaN 记。 |

本次混合目录实拍中每批实际读取的文件　`reads.fasta`, `reads.fastq.gz`.

[查看安装、目录树与调参前后实拍](tutorial.zh-CN.md#research-gallery) · [运行编号与验证口径](data/research-validation.json) · [逐文件运行回执](data/research-runs.tsv)

公开 FASTA 另用已签名 rc2 独立运行。候选版在默认设置下复现了两级概率、缺失位置、门控和最终标签。此次对照验证实现行为，调整后的阈值预测准确度需另行评估。


[原生 Linux 配对运行与报告核对](data/linux-candidate-runs.json)
