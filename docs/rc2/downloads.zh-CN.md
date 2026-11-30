# 下载与安装

| 平台 | 入口 | 全新设备 | 已有设备 |
| --- | --- | --- | --- |
| 原生 Linux | 集成脚本 | [从头安装](tutorial.zh-CN.md#linux-script-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-script-reuse) |
| 原生 Linux | 原生命令 | [从头安装](tutorial.zh-CN.md#linux-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-cli-reuse) |
| Docker | 集成脚本 | [从头安装](tutorial.zh-CN.md#docker-script-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-script-reuse) |
| Docker | 原生命令 | [从头安装](tutorial.zh-CN.md#docker-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-cli-reuse) |

走脚本路线时，按终端下载一个文件即可。启动器会核对内置辅助程序和已签名的 rc2 发行包。

| 平台 | 架构 | 下载 | 运行方式 |
| --- | --- | --- | --- |
| Linux | x86-64 | [incfinder-start.zh-CN.sh](launchers/incfinder-start.zh-CN.sh) | 本机按 Enter |
| Windows · Docker | linux/amd64 | [IncFinder-Start.zh-CN.cmd](launchers/IncFinder-Start.zh-CN.cmd) | 输入 2 |
| Linux · Docker | linux/amd64 | [incfinder-start.zh-CN.sh](launchers/incfinder-start.zh-CN.sh) | 输入 2 |

[本稿脚本校验清单](launchers/SHA256SUMS) · [公开原版 rc2](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)

<a id="install-command"></a>
## 一条命令安装并试跑

```bash
bash incfinder-start.zh-CN.sh install  # 在 Linux 上使用 Conda 安装。
```

```bash
bash incfinder-start.zh-CN.sh --docker install  # 从 Linux 宿主机调用 linux/amd64 容器安装并试跑。
```

```powershell
.\IncFinder-Start.zh-CN.cmd --docker install  # 在 Windows PowerShell 中使用 Docker Desktop 安装并试跑。
```

选本机对应的一条执行。末尾的 RESULT_DIR 指向本次两条样例的结果。GitHub 原始脚本显示双语提示，本页所列本地审阅脚本各用一种语言。 [目录树、运行菜单与校验实拍](tutorial.zh-CN.md)

<a id="models"></a>
## 准备模型

x86-64 原生安装使用 Conda，Docker 路线需要可用的 linux/amd64 引擎。授权的 NTv3 文件和两层森林共约 27.36 GB，首次准备建议在模型所在文件系统预留 60 GB，并另留环境和结果空间。已校验的完整模型目录可以离线复用。

[NTv3 官方授权](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [硬件要求](benchmark.zh-CN.md#hardware) · [下载、安装与校验实拍](tutorial.zh-CN.md)

<a id="candidate"></a>
## 安装原生命令候选版

在 Linux 中先激活可正常运行的 rc2 Conda 环境，将候选 wheel 下载到当前目录。以下命令建立用于候选验收的独立 Bash 环境。需要 Python 3.11 或 3.12 和 rc2 的依赖。

[incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl](candidate/incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl) · [SHA256SUMS](candidate/SHA256SUMS) · [候选版安装实拍](tutorial.zh-CN.md#candidate-install)

```bash
python -m venv --system-site-packages --symlinks incfinder-cli-env  # 新建独立环境，复用当前 rc2 的锁定依赖。
```

```bash
source incfinder-cli-env/bin/activate  # 切换到该环境运行原生命令。
```

```bash
python -m pip install --no-deps --no-index --ignore-installed ./incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl  # 将本地候选 wheel 装入新环境。
```

```bash
incfinder --version  # 核对输出版本为 0.5.0rc2+cli.1。
```

首次设置时填写已校验的模型目录。显式 A 可沿用环境变量 INCFINDER_MODEL_DIR，也可传入 --model-dir。单语启动器使用已签名的公开 rc2 包。 [原生命令](cli.zh-CN.md)

<a id="research-install"></a>
## 安装双层阈值研究候选版

[Linux 研究安装包](candidate/incfinder-research-kit.zip)

完成公开 rc2 的原生安装后，将安装包解压到新的工作目录。包内含候选 wheel、安装脚本、两种格式的样例和项目配置。安装脚本会查找启动器创建的原生 rc2 环境。若 rc2 是手动安装的，先激活对应的 Conda 环境。

```bash
bash install.zh-CN.sh  # 核验 wheel，在 incfinder-research-env 中安装候选版。
```

```bash
source incfinder-research-env/bin/activate  # 在当前 Bash 会话中启用独立研究环境。
```

```bash
incfinder setup  # 选择模型目录，明确确认本版本的原始序列编码科研预览。
```

安装结束时显示 `0.5.0rc2+research.1`，首次设置会打印 `research-native.json` 的位置。首次设置保存的结果根目录供原生短命令 `predict` 使用，`research` 子命令按项目配置选择结果目录。

[运行输入与阈值模板](research.zh-CN.md) · [查看安装实拍](tutorial.zh-CN.md#research-gallery) · [独立 wheel](candidate/incfinder_ntv3_tsrf-0.5.0rc2+research.1-py3-none-any.whl) · [SHA256SUMS](candidate/SHA256SUMS)

<a id="completion"></a>
## Bash 命令补全

本地 CLI 候选版支持在当前 Bash 会话中补全子命令和选项，文件路径由 Bash 补全。

```bash
source <(incfinder completion bash)  # 为当前 Bash 会话启用补全。
```

<a id="assets"></a>

## 发行附件索引

共 50 项，包括 48 个上传附件和 GitHub 按标签生成的两个源码压缩包。索引保留原文件名和大小写。所有上传附件的精确字节数、SHA-256 和下载地址见可筛选清单。源码归档按标签提交标识。[附件清单 TSV](data/assets.tsv) · [GitHub 完整附件列表](https://github.com/chrisjack007/IncFinder_showcase/releases/expanded_assets/v0.5.0rc2)

| 文件 | 含义 | 使用时机 | 如何使用 | 启动器处理 |
|---|---|---|---|---|
| [allowed_signers](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/allowed_signers) | 发行签名身份和公钥 | 手动验签前 | 与固定提交的登记公钥核对，作为 `ssh-keygen -Y verify -f` 的输入。 | 启动器内置对应信任材料 |
| [example-reference.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/example-reference.json) | 两条样例的分平台参考值 | 验证样例运行 | 按平台及 ct/u05 比对 ID、概率、门控和标签。 | 供独立核验 |
| [holdout_metrics.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/holdout_metrics.json) | 留出集预测指标汇总 | 查评估表现 | 按文件中的留出集与阈值口径读取指标。 | 供查阅 |
| [incfinder-0.5.0rc2-linux-64.tar.gz](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-linux-64.tar.gz) | Linux / Docker 完整软件包 | 手动安装或离线准备 | 核验签名和包摘要后解压。预置时可设置 `INCFINDER_START_ASSETS`。 | 自动按目标选包 |
| [incfinder-0.5.0rc2-py_0.conda](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-py_0.conda) | Conda 软件包 | 手动部署至匹配环境 | 在锁定的 Conda 环境中安装核验过的本地文件。 | 原生安装用归档内副本 |
| [incfinder-0.5.0rc2-win-64.zip](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-win-64.zip) | Windows 完整软件包 | 手动安装或离线准备 | 核验签名和包摘要后解压。预置时可设置 `INCFINDER_START_ASSETS`。 | 自动按目标选包 |
| [incfinder-start-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start-linux-amd64) | Linux 启动程序 | 需要预置离线启动器 | 保留原名，放在同版本脚本旁。 | 脚本取得并校验 SHA-256 |
| [incfinder-start-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start-windows-amd64.exe) | Windows 启动程序 | 需要预置离线启动器 | 保留原名，放在同版本脚本旁。 | 脚本取得并校验 SHA-256 |
| [IncFinder-Start.cmd](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/IncFinder-Start.cmd) | Windows 宿主启动脚本 | Windows 或 Docker Desktop 首次使用 | 在 PowerShell 中执行，或双击打开。 | 手动选此入口 |
| [incfinder-start.sh](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start.sh) | Bash 启动脚本 | 首次使用 WSL2、Linux 或 Linux 宿主 Docker | 保存后执行 `bash incfinder-start.sh`。 | 手动选此入口 |
| [incfinder_ntv3_tsrf-0.5.0rc2-py3-none-any.whl](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder_ntv3_tsrf-0.5.0rc2-py3-none-any.whl) | Python wheel | 手动 wheel 部署 | 在符合 rc2 依赖约束的环境中用该环境的 pip 安装。 | 另选的手动路线 |
| [LAUNCHER-SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/LAUNCHER-SHA256SUMS) | 四个启动器附件的摘要清单 | 手动核验下载文件 | 先验清单签名，再比对所选文件同名行的 SHA-256。 | 启动脚本按其信任链核验 |
| [LAUNCHER-SHA256SUMS.sig](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/LAUNCHER-SHA256SUMS.sig) | 四个启动器附件清单的分离签名 | 认证同名摘要清单 | 把签名传给 `ssh-keygen -Y verify -s`，标准输入使用原清单。 | 可另行手动验签 |
| [MODEL-LICENSE.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL-LICENSE.md) | 模型许可 | 使用或再分发模型前 | 阅读使用条件、限制和上游条款。 | 使用者阅读 |
| [MODEL_CARD.en.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.en.md) | 英文模型卡 | 了解验证范围和局限 | 阅读训练数据、适用范围及逐类提示。 | 供查阅 |
| [MODEL_CARD.zh-CN.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.zh-CN.md) | 中文模型卡 | 了解验证范围和局限 | 阅读训练数据、适用范围及逐类提示。 | 供查阅 |
| [per_class_metrics.tsv](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/per_class_metrics.tsv) | 逐 Inc 类别的预测指标 | 查单个类别的样本量和表现 | 按制表符读取，结合支持数与阈值解释。 | 供查阅 |
| [public-source-tree.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/public-source-tree.json) | 公开推理源码清单 | 核对标签源码 | 逐项对照源码路径与摘要。 | 供查阅 |
| [release-manifest.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/release-manifest.json) | 发行范围与组件清单 | 部署或复现 | 按条目定位软件、模型、来源和验证记录。 | 供查阅 |
| [SBOM-linux-64-conda.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-linux-64-conda.cdx.json) | linux-64 conda 的 CycloneDX 软件物料清单 | 核查对应构建依赖 | 用 JSON 或 CycloneDX 阅读器核对组件名与版本。 | 供查阅 |
| [SBOM-linux-64-wheel.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-linux-64-wheel.cdx.json) | linux-64 wheel 的 CycloneDX 软件物料清单 | 核查对应构建依赖 | 用 JSON 或 CycloneDX 阅读器核对组件名与版本。 | 供查阅 |
| [SBOM-win-64-conda.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-win-64-conda.cdx.json) | win-64 conda 的 CycloneDX 软件物料清单 | 核查对应构建依赖 | 用 JSON 或 CycloneDX 阅读器核对组件名与版本。 | 供查阅 |
| [SBOM-win-64-wheel.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-win-64-wheel.cdx.json) | win-64 wheel 的 CycloneDX 软件物料清单 | 核查对应构建依赖 | 用 JSON 或 CycloneDX 阅读器核对组件名与版本。 | 供查阅 |
| [SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS) | 原版发行载荷的摘要清单 | 手动核验下载文件 | 先验清单签名，再比对所选文件同名行的 SHA-256。 | 启动脚本按其信任链核验 |
| [SHA256SUMS.sig](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS.sig) | 原版发行载荷清单的分离签名 | 认证同名摘要清单 | 把签名传给 `ssh-keygen -Y verify -s`，标准输入使用原清单。 | 可另行手动验签 |
| [stage1.joblib](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage1.joblib) | 第一层随机森林完整文件 | 手动准备或复核 RF 模型 | 保留原名，与第二层分卷放在模型安装器的分卷目录中。 | 模型准备器处理 |
| [stage2.joblib.part-001](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-001) | 第二层随机森林第 1/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-002](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-002) | 第二层随机森林第 2/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-003](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-003) | 第二层随机森林第 3/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-004](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-004) | 第二层随机森林第 4/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-005](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-005) | 第二层随机森林第 5/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-006](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-006) | 第二层随机森林第 6/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-007](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-007) | 第二层随机森林第 7/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-008](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-008) | 第二层随机森林第 8/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-009](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-009) | 第二层随机森林第 9/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-010](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-010) | 第二层随机森林第 10/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-011](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-011) | 第二层随机森林第 11/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-012](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-012) | 第二层随机森林第 12/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-013](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-013) | 第二层随机森林第 13/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-014](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-014) | 第二层随机森林第 14/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-015](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-015) | 第二层随机森林第 15/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-016](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-016) | 第二层随机森林第 16/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-017](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-017) | 第二层随机森林第 17/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-018](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-018) | 第二层随机森林第 18/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-019](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-019) | 第二层随机森林第 19/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-020](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-020) | 第二层随机森林第 20/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-021](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-021) | 第二层随机森林第 21/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [stage2.joblib.part-022](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-022) | 第二层随机森林第 22/22 卷 | 准备离线模型或补充缺卷 | 按签名清单核验此卷。22 卷置于同一目录，交给 `models install --parts-dir` 重组。 | 模型准备器处理 |
| [Source code (zip)](https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2.zip) | GitHub 按标签自动生成的 zip 源码包 | 查看或归档标签源码 | 任选一种格式解压，按标签提交核对内容。 | GitHub 自动生成 |
| [Source code (tar.gz)](https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2.tar.gz) | GitHub 按标签自动生成的 tar.gz 源码包 | 查看或归档标签源码 | 任选一种格式解压，按标签提交核对内容。 | GitHub 自动生成 |

手动离线准备时，将 `stage1.joblib` 和全部 22 个第二层分卷放入一个目录，再将已获授权的 NTv3 文件置于另一个目录。由安装器检查并重组，随后用 `models verify` 核验。普通联网脚本用户从前面的平台入口开始。[登记的签名公钥](https://github.com/chrisjack007/IncFinder_showcase/blob/046307df31d02dd5e66986f73f22bcad0b58eab7/licenses/incfinder-release-allowed-signers)

```bash
incfinder models install --model-dir "$PWD/models" --parts-dir "$PWD/rf-parts" --ntv3-dir "$PWD/ntv3-official"  # 校验分卷并组装已授权的模型。
incfinder models verify --model-dir "$PWD/models" --parts-dir "$PWD/rf-parts"  # 核对已安装模型和分卷的完整性。
```

原始序列编码属于科研预览，运行摘要记录 `NOT_ESTABLISHED`。两种设备之间的数值一致性按本次对照实测解读。21 类来源、模型适用范围和冻结数据另见原版资料。[中文模型卡](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.zh-CN.md) · [21 类来源](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/provenance/README.zh-CN.md) · [签名与冻结数据](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

原发行的逐行冻结数据和该批数据的签名清单可直接下载。 [冻结数据归档](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-provenance.1/IncFinder-0.5.0rc2-provenance.1-frozen.tar.gz) · [数据校验清单](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-provenance.1/PROVENANCE-SHA256SUMS)
