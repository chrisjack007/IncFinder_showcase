# IncFinder

从 FASTA 或 FASTQ 文件预测每条序列的质粒不相容群，支持 gzip 压缩输入。

<a id="quick-install"></a>
## 选择安装路线

| 平台 | 入口 | 全新设备 | 已有设备 |
| --- | --- | --- | --- |
| 原生 Linux | 集成脚本 | [从头安装](tutorial.zh-CN.md#linux-script-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-script-reuse) |
| 原生 Linux | 原生命令 | [从头安装](tutorial.zh-CN.md#linux-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-cli-reuse) |
| Docker | 集成脚本 | [从头安装](tutorial.zh-CN.md#docker-script-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-script-reuse) |
| Docker | 原生命令 | [从头安装](tutorial.zh-CN.md#docker-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-cli-reuse) |

<a id="start"></a>

[脚本控制介绍](script.zh-CN.md) · [原生命令介绍](cli.zh-CN.md)



[下载启动脚本或签名发行包](downloads.zh-CN.md)

[常用输入、批处理、输出与阈值命令](usage.zh-CN.md)

<a id="example"></a>
## 读懂第一条结果

| 输入记录 | 长度 | Stage1 | Inc 分型 |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | 通过 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | 未通过 | `Inc Unclassified` |

NTv3 将每条 DNA 序列编码为特征。第一级随机森林以 0.5 为截点决定哪些记录进入第二级。第二级随机森林给出 21 个质粒不相容群的概率，一条记录可以同时达到多个类别的阈值。

[下载 reads.fasta](examples/reads.fasta) · [结果字段与阈值](usage.zh-CN.md)

<a id="resources"></a>
## 配套资料

| 任务 | 对应资料 |
| --- | --- |
| 选择平台下载文件，获取模型授权 | [下载与安装](downloads.zh-CN.md) |
| 指定输入、调整阈值、选择输出 | [命令与结果](usage.zh-CN.md) |
| 逐屏核对终端操作 | [完整实拍](tutorial.zh-CN.md) |
| 查看实测资源和耗时 | [硬件与性能基准](benchmark.zh-CN.md) |

<a id="wsl2"></a>
<a id="linux"></a>
[原生 Linux](tutorial.zh-CN.md#linux)

<a id="docker"></a>
[Docker](tutorial.zh-CN.md#docker)

<a id="hardware"></a>
[硬件要求与实测配置](benchmark.zh-CN.md#hardware)

<a id="performance"></a>
[分阶段耗时与优化优先级](benchmark.zh-CN.md#performance)

<a id="assets"></a>
[全部 50 项发行下载](downloads.zh-CN.md#assets)
