# 软件包中的表格怎样读

[English](PACKAGE-TABLES.en.md) · [中文首页](../README.zh-CN.md)

这里说明 0.5.0rc2 引擎的预测参数。rc2 在独立留出集上的成绩见模型卡的[整体性能](MODEL_CARD.zh-CN.md#aggregate)和[各类别结果](MODEL_CARD.zh-CN.md#per-label)。两种语言的发行版模型卡均对应这两张表。[包内中文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.zh-CN.md) · [包内英文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.en.md)

<a id="install"></a>

## 安装命令

推荐分发版 `v0.5.0rc2-dist.1` 内置引擎 `0.5.0rc2`。原生 Linux 可使用官方启动器，也可安装到自己已激活的兼容 Conda 环境。两种方式各自说明了怎样分析个人文件和打开本次 CSV、Excel。

[使用官方启动器](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#user-content-route-zh-cn-linux-launcher) · [安装到当前 Conda 环境](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#user-content-route-zh-cn-linux-conda) · [Windows 和 Docker 教程](https://chrisjack007.github.io/IncFinder_showcase/?lang=zh-CN&view=start#platform-guides) · [原版 rc2 安装表和复现命令](history/v0.5.0rc2/install.zh-CN.md)

<a id="options"></a>

## 预测参数

[发行包原表](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/usage.md?plain=1#L44)

每行是 `incfinder predict` 的一个输入或选项。左列保留命令行拼写，右列说明用途，有默认值时一并给出。`--threads` 数编码线程，`--jobs` 数随机森林任务，`--batch-size` 数每批记录，三者控制不同环节。

| 参数 | 含义与默认值 |
|---|---|
| 位置输入或 `-i / --i / --input` | 输入一个文件，可用 gzip 压缩。位置参数和具名参数二选一。 |
| `-o / --o / --output` | 选择尚不存在的结果目录。 |
| `--model-dir` | 包含 `ntv3/` 和 `rf/` 的模型目录。 |
| `--device` | 默认 `cpu`。安装相应 GPU 依赖后可显式选择 `cuda`。原参数表记录的是 CPU 验证。 |
| `--threads` | 编码使用的线程数，默认 4。 |
| `--jobs` | 随机森林的任务数，默认 1。 |
| `--batch-size` | 每批送入编码器的记录数，默认 1。 |
| `--threshold-mode` | 默认 `ct`，也可选择 `u05`。使用发行版阈值。 |
| `--features-dir` | 已有 `features.npy` 和配套的 `features.json` 的目录。输入 ID、顺序、格式、序列摘要和模型合同均须匹配。 |
| `--allow-encoder-drift` | 新序列研究预览需要显式接受原始序列编码的等价性尚未确立。 |
| `--max-length` | 长度上限，默认 10000 bp，超长记录不会被静默截断。 |
| `--allow-out-of-domain` | 显式接受超出训练长度范围的外推，该范围的效果仍待验证。 |
| `--parent-run-id` | 可选，关联同一记录目录中已结束的运行。 |

## V2 / 0.4.0 历史表格

[公开历史索引](history/README.zh-CN.md#v2-0-4-0)

<a id="conditions"></a>

- [V2 的输出状态](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#conditions)

<a id="calls"></a>

- [V2 的 11 条测试记录](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#calls)

<a id="platforms"></a>

- [V2 的平台对照](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#platforms)

<a id="checks"></a>

- [V2 的发行验收](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#checks)

<a id="files"></a>

- [五个冻结测试文件](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#files)

<a id="arrays"></a>

- [11 条测试记录对应的数组](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#arrays)
