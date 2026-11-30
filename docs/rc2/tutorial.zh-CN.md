# 安装与运行实拍

先选 IncFinder 实际运行的平台，再按入口和设备现状选择路线。两种入口都分析同一份公开输入。

| 平台 | 入口 | 全新设备 | 已有设备 |
| --- | --- | --- | --- |
| 原生 Linux | 集成脚本 | [从头安装](tutorial.zh-CN.md#linux-script-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-script-reuse) |
| 原生 Linux | 原生命令 | [从头安装](tutorial.zh-CN.md#linux-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#linux-cli-reuse) |
| Docker | 集成脚本 | [从头安装](tutorial.zh-CN.md#docker-script-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-script-reuse) |
| Docker | 原生命令 | [从头安装](tutorial.zh-CN.md#docker-cli-fresh) | [复用已有组件](tutorial.zh-CN.md#docker-cli-reuse) |

[刚用 Termius 登录服务器？从家目录手动安装原版 rc2](#linux-cli-fresh)

<a id="get-script"></a>
## 下载启动脚本和样例

在空工作目录中保存与宿主机对应的脚本和 `reads.fasta`。点击下面的文件名即可下载。浏览器若显示文本，使用“链接另存为”，保留原文件名。

| 宿主机 | 启动脚本 | 输入 |
| --- | --- | --- |
| Linux x86-64 | [incfinder-start.zh-CN.sh](launchers/incfinder-start.zh-CN.sh) | [reads.fasta](examples/reads.fasta) |
| Docker Desktop · Windows | [IncFinder-Start.zh-CN.cmd](launchers/IncFinder-Start.zh-CN.cmd) | [reads.fasta](examples/reads.fasta) |

从本地审阅稿用终端下载时，在本机包含 `guide.zh-CN.html` 的发布稿目录启动预览，并保留该终端。直接打开本地 HTML 也可点击上述链接。

```bash
python3 preview-downloads.py  # 仅在本机提供启动脚本、校验清单和公开样例。
```

在工作目录打开另一个终端。

```bash
tree -L 1 .  # 下载前查看工作目录。
```

```bash
curl -fLO http://127.0.0.1:18632/launchers/incfinder-start.zh-CN.sh  # 下载中文版 Bash 启动脚本。
```

```bash
curl -fLO http://127.0.0.1:18632/examples/reads.fasta  # 下载公开双记录输入。
```

```bash
curl -fLo SHA256SUMS http://127.0.0.1:18632/launchers/SHA256SUMS  # 保存本稿的单语启动器校验清单。
```

```bash
awk '$2=="incfinder-start.zh-CN.sh"' SHA256SUMS | sha256sum -c -  # 校验所选启动脚本，成功时显示 OK。
```

```bash
sha256sum reads.fasta  # 将输入摘要与下方数值核对。
```

```bash
tree -L 1 .  # 下载后确认工作目录已有启动脚本、输入和校验清单。
```

`reads.fasta` SHA-256　`60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956`

<details markdown="1"><summary>在 Windows PowerShell 下载 Docker Desktop 的启动脚本</summary>

如需终端下载，可在发布稿目录用下方 Windows 命令启动预览。随后在工作目录打开另一个 PowerShell 窗口执行其余命令。

```powershell
py -3 preview-downloads.py  # 在本机提供指定文件。
```

```powershell
tree . /F  # 下载前查看目录和文件。
```

```powershell
curl.exe -fLO http://127.0.0.1:18632/launchers/IncFinder-Start.zh-CN.cmd  # 保存中文版 Windows 启动脚本。
```

```powershell
curl.exe -fLO http://127.0.0.1:18632/examples/reads.fasta  # 保存同一份公开输入。
```

```powershell
Get-FileHash IncFinder-Start.zh-CN.cmd, reads.fasta -Algorithm SHA256  # 计算两个文件的 SHA-256 摘要。
```

`IncFinder-Start.zh-CN.cmd` SHA-256　`290a6d27f1d1b2e99776d3fedc12dd08b7a151a2aeeb79e3fc104a72524d6406`

```powershell
tree . /F  # 下载后确认这两个文件均在工作目录。
```

</details>

这一步取得的是脚本本身。随后脚本的 `download` 操作才会下载并验签 rc2 软件包。本稿单语启动器和 GitHub 原版启动器各使用随附的校验清单。

[rc2 原版发行页](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)

### 保存 Linux Bash 脚本

在审阅工作站的 Chrome 中点击启动脚本和 FASTA。末图为实际保存目录，可见两个下载文件。

![下载前的保存目录](media/linux-zh-CN-downloads-before.png)

*下载前的保存目录*

![点击下载入口](media/linux-zh-CN-choose-download.png)

*点击下载入口*

![下载后的保存目录](media/linux-zh-CN-downloads-saved.png)

*下载后的保存目录*

### 保存 Windows Docker 启动器

在审阅工作站的 Chrome 中点击启动脚本和 FASTA。末图为实际保存目录，可见两个下载文件。

![下载前的保存目录](media/docker-zh-CN-downloads-before.png)

*下载前的保存目录*

![点击下载入口](media/docker-zh-CN-choose-download.png)

*点击下载入口*

![下载后的保存目录](media/docker-zh-CN-downloads-saved.png)

*下载后的保存目录*

<a id="launcher-menu"></a>
## 在启动器菜单中选择运行方式

### 原生 Linux

```bash
bash incfinder-start.zh-CN.sh  # 打开启动器的两步菜单。
```

第一个提示用于选择运行方式。

![运行方式提示](media/menu-linux-zh-CN-runtime-single.png)

*运行方式提示*

按 Enter 选择本机运行。下一个提示是操作菜单。选 1 下载并校验软件，选 2 安装并运行随包样例。

![操作菜单](media/menu-linux-zh-CN-menu-single.png)

*操作菜单*

输入 0 可回到终端。下方路线中的 install 命令与操作菜单选 2 对应。

![返回终端](media/menu-linux-zh-CN-exit-single.png)

*返回终端*

### Docker Desktop

```powershell
.\IncFinder-Start.zh-CN.cmd  # 打开启动器的两步菜单。
```

第一个提示用于选择运行方式。

![运行方式提示](media/menu-docker-zh-CN-runtime-single.png)

*运行方式提示*

输入 2 选择 Docker。下一个提示是操作菜单。选 1 下载并校验软件，选 2 安装并运行随包样例。

![操作菜单](media/menu-docker-zh-CN-menu-single.png)

*操作菜单*

输入 0 可回到终端。下方路线中的 install 命令与操作菜单选 2 对应。

![返回终端](media/menu-docker-zh-CN-exit-single.png)

*返回终端*

<a id="signed-package"></a>
## 下载并验签原版软件包

在空目录操作，保留解压目录的原名。下方清单摘要来自 rc2 启动器内置的发行身份。

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2  # 选定公开发行版本。
```

```bash
curl -fL --fail-early --remote-name-all "$release"/{incfinder-0.5.0rc2-linux-64.tar.gz,SHA256SUMS,SHA256SUMS.sig,allowed_signers}  # 下载程序包、清单、签名和签名身份文件。
```

```bash
echo 'cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e  SHA256SUMS' | sha256sum -c -  # 核对清单身份，出现 OK 后继续。
```

```bash
ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS  # 验证 OpenSSH 发行签名。
```

```bash
awk '$2=="incfinder-0.5.0rc2-linux-64.tar.gz" || $2=="*incfinder-0.5.0rc2-linux-64.tar.gz"' SHA256SUMS | sha256sum -c -  # 解压前校验软件包。
```

```bash
tar -xzf incfinder-0.5.0rc2-linux-64.tar.gz  # 将签名发行目录解压到当前位置。
```

```bash
tree -L 2 incfinder-0.5.0rc2  # 定位环境锁、发行程序包、Dockerfile 和样例。
```

<a id="wsl2"></a>

<a id="linux"></a>

<a id="linux-script-fresh"></a>
## 原生 Linux · 集成脚本 · 全新设备

模型下载中断时，保留原模型目录或 Docker 模型卷，重新执行同一条安装命令。安装器会校验并复用已经完整下载的 RF 分卷。未完成的分卷在文件身份匹配、服务器接受续传范围时从断点继续。

已完成实机预测。指定文件的运行编号 `e59e5732-e1a6-47a9-9d7d-5d4e4934e549`。 [运行记录与报告摘要](data/device-runs.json)

首次预检显示将创建 Conda 环境。先前一次安装已成功建好环境，随后模型传输中断。最后一次安装复用了本次新建的签名环境，并完成模型准备。

本次实测下载编码模型时，连接在保留 1,541,406,720 字节后中断。测试者沿用同一账户授权和固定版本，从官方模型下载服务续传余下的 1,065,949,900 字节。Hub 客户端完成文件落盘。核对完整 SHA-256 后，再次执行 `install`，完成安装校验和随包试跑。 [传输与命令回执](data/device-routes.json)

[先下载脚本和 reads.fasta](tutorial.zh-CN.md#get-script)

起始条件为可用的 Conda 或 Linux 容器引擎。全套模型约 27.36 GB，建议在模型文件系统预留 60 GB。首次安装需要模型授权时，按官方提示登录。

```bash
tree -a -L 2 .  # 查看工作目录的初始状态。
```

```bash
bash incfinder-start.zh-CN.sh plan  # 预检软件、运行环境、模型和结果位置。
```

```bash
bash incfinder-start.zh-CN.sh install  # 安装或复用所列组件，按 ct 试跑。
```

依次核对 `doctor: PASS`、`models verify: PASS` 和安装摘要。摘要逐项显示实际执行的操作及路径或镜像标识。第一份报告的位置由 `RESULT_DIR` 给出。

```bash
bash incfinder-start.zh-CN.sh config results "$PWD/results"  # 保存宿主机的结果根目录。
```

```bash
bash incfinder-start.zh-CN.sh run "$PWD/reads.fasta"  # 以 ct 分析指定 FASTA，并打印新的运行目录。
```

```bash
tree -L 2 results  # 在新增运行目录中查找四份报告。
```

<details markdown="1"><summary>在 Bash 中逐步核对下载、安装和运行前后的目录树</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # 按启动器的规则定位本机状态目录。
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # 下载前执行，仅打印路径表示该目录尚未创建。
```

```bash
bash incfinder-start.zh-CN.sh download  # 要单独查看下载结果，可用此命令取得、验签并解压软件包。
```

```bash
tree -a -L 3 "$state"  # 下载后核对版本目录、软件目录和校验材料。
```

执行上方 `install` 后，再次查看同一目录。安装摘要会指出实际使用的环境或镜像、模型位置以及首次试跑的报告目录。

```bash
tree -a -L 3 "$state"  # 安装后、分析指定文件前，对照新增的状态或运行环境条目。
```

```bash
tree -L 2 results  # 指定文件运行后，在设定的结果根目录下找到新增运行目录及报告。
```

</details>

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

Linux 全新安装使用英文启动器实测。中文菜单与中文复用路线另有同语言终端实拍。 [启动器菜单](tutorial.zh-CN.md#launcher-menu) · [本平台复用实拍](tutorial.zh-CN.md#linux-script-reuse)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
tree -a -L 1 input results; test ! -e "$STORE"  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-01-before-single.png)

*命令输出*

### 下载并保存文件

```bash
curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o "$ENTRY" "$SOURCE/launchers/$ENTRY" && curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && curl -fLsS -o SHA256SUMS "$SOURCE/launchers/SHA256SUMS"  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-03-download-single.png)

*命令输出*

### 核验下载文件

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c - && sha256sum input/reads.fasta && tree -a -L 2 -I logs .  # 核验下载文件
```

校验行把摘要或 OK 与一个本地文件名对应起来。请使用与当前语言启动器配套的校验清单。

![命令输出](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-04-check-single.png)

*命令输出*

### 查看安装预检

```bash
bash "$ENTRY" $OPT plan && test ! -e "$STORE"  # 查看安装预检
```

启动器逐行列出组件、预计操作及实际位置。完整模型校验在 install 时运行。

![命令输出](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-05-plan-single.png)

*命令输出*

### 首次安装时创建 Conda 环境

```bash
bash "$ENTRY" $OPT install  # 首次安装时创建 Conda 环境
```

这是启动器从空状态创建锁定 Conda 环境的首次尝试。后续下载中断，末屏和退出码记录了这次中断。

![首个满屏](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06-install-first.png)

*首个满屏*

![关键信息](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06-install-key.png)

*关键信息*

![命令结束](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06-install-end.png)

*命令结束*

### 安装并试跑

```bash
bash incfinder-start.sh install  # 安装并试跑
```

启动器的安装摘要列出签名环境或镜像标识、模型目录和随包试跑的报告位置。

![首个满屏](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06i-install-first.png)

*首个满屏*

![关键信息](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06i-install-key.png)

*关键信息*

![命令结束](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-06i-install-end.png)

*命令结束*

### 指定结果目录

```bash
bash incfinder-start.sh config results $WORK/results  # 指定结果目录
```

启动器保存这里指定的宿主机结果根目录，下次运行会在其中新建独立目录。

![命令输出](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-08-output-single.png)

*命令输出*

### 运行预测

```bash
bash incfinder-start.sh run $WORK/input/reads.fasta  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![首个满屏](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-09-run-first.png)

*首个满屏*

![关键信息](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-09-run-key.png)

*关键信息*

![命令结束](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-09-run-end.png)

*命令结束*

### 打开结果目录

```bash
tree -a -L 2 start/v0.5.0rc2/linux results && cat results/run-*/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-linux-script-fresh-linux-script-fresh-en2-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="linux-script-reuse"></a>
## 原生 Linux · 集成脚本 · 复用已有组件

已完成实机预测。指定文件的运行编号 `cdee962b-7ae8-49ac-95b2-70141a138b19`。 [运行记录与报告摘要](data/device-runs.json)

[先下载脚本和 reads.fasta](tutorial.zh-CN.md#get-script)

```bash
export INCFINDER_START_CONDA_PREFIX="$(realpath "$CONDA_PREFIX")"  # 先激活含签名 rc2 软件包的 Conda 环境，用此变量指定其实际目录。
```

```bash
export INCFINDER_MODEL_DIR="$(realpath /path/to/models)"  # 将示例路径替换为完整官方模型目录，并解析为实际路径。
```

本地若已有发行包，可将 `INCFINDER_START_ASSETS` 指向该包所在目录。已保存的启动器模型设置优先于环境变量，可用 `config show` 核对。

```bash
tree -a -L 2 .  # 查看工作目录的初始状态。
```

```bash
bash incfinder-start.zh-CN.sh plan  # 预检软件、运行环境、模型和结果位置。
```

```bash
bash incfinder-start.zh-CN.sh install  # 安装或复用所列组件，按 ct 试跑。
```

依次核对 `doctor: PASS`、`models verify: PASS` 和安装摘要。摘要逐项显示实际执行的操作及路径或镜像标识。第一份报告的位置由 `RESULT_DIR` 给出。

```bash
bash incfinder-start.zh-CN.sh config results "$PWD/results"  # 保存宿主机的结果根目录。
```

```bash
bash incfinder-start.zh-CN.sh run "$PWD/reads.fasta" --threshold ct  # 以 ct 分析指定 FASTA，并打印新的运行目录。
```

```bash
tree -L 2 results  # 在新增运行目录中查找四份报告。
```

<details markdown="1"><summary>在 Bash 中逐步核对下载、安装和运行前后的目录树</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # 按启动器的规则定位本机状态目录。
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # 下载前执行，仅打印路径表示该目录尚未创建。
```

```bash
bash incfinder-start.zh-CN.sh download  # 要单独查看下载结果，可用此命令取得、验签并解压软件包。
```

```bash
tree -a -L 3 "$state"  # 下载后核对版本目录、软件目录和校验材料。
```

执行上方 `install` 后，再次查看同一目录。安装摘要会指出实际使用的环境或镜像、模型位置以及首次试跑的报告目录。

```bash
tree -a -L 3 "$state"  # 安装后、分析指定文件前，对照新增的状态或运行环境条目。
```

```bash
tree -L 2 results  # 指定文件运行后，在设定的结果根目录下找到新增运行目录及报告。
```

</details>

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
tree -a -L 1 input results; test ! -e "$STORE"  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-01-before-single.png)

*命令输出*

### 下载并保存文件

```bash
curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o "$ENTRY" "$SOURCE/launchers/$ENTRY" && curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && curl -fLsS -o SHA256SUMS "$SOURCE/launchers/SHA256SUMS"  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-03-download-single.png)

*命令输出*

### 核验下载文件

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c - && sha256sum input/reads.fasta && tree -a -L 2 -I logs .  # 核验下载文件
```

校验行把摘要或 OK 与一个本地文件名对应起来。请使用与当前语言启动器配套的校验清单。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-04-check-single.png)

*命令输出*

### 查看安装预检

```bash
bash "$ENTRY" $OPT plan && test ! -e "$STORE"  # 查看安装预检
```

启动器逐行列出组件、预计操作及实际位置。完整模型校验在 install 时运行。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-05-plan-single.png)

*命令输出*

### 安装并试跑

```bash
bash "$ENTRY" $OPT install  # 安装并试跑
```

启动器的安装摘要列出签名环境或镜像标识、模型目录和随包试跑的报告位置。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-06-install-single.png)

*命令输出*

### 查看安装后的文件

```bash
tree -L 4 "$STORE"  # 查看安装后的文件
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-07-tree-single.png)

*命令输出*

### 指定结果目录

```bash
bash "$ENTRY" $OPT config results "$PWD/results"  # 指定结果目录
```

启动器保存这里指定的宿主机结果根目录，下次运行会在其中新建独立目录。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-08-output-single.png)

*命令输出*

### 运行预测

```bash
bash "$ENTRY" $OPT run "$PWD/input/reads.fasta"  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![命令输出](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-09-run-single.png)

*命令输出*

### 打开结果目录

```bash
tree -a -L 2 results && cat results/run-*/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-10-result-first.png)

*首个满屏*

![关键信息](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-10-result-key.png)

*关键信息*

![命令结束](media/device-linux-script-reuse-linux-script-reuse-zh2-zh-CN-10-result-end.png)

*命令结束*

</details>

<a id="linux-cli-fresh"></a>
## 从服务器家目录安装原版 rc2

在 Termius 登录 Linux 服务器后，从显示 `~` 的提示符开始。假定 Conda 已可用。请在同一个 Bash 终端从上到下逐行执行。如果服务器要求使用数据盘，只需把开头 mkdir 和 cd 中的 `$HOME/incfinder-rc2` 换成数据盘上的同一个可写目录。

```bash
pwd  # 查看刚登录时所在的服务器家目录。
```

```bash
mkdir -p "$HOME/incfinder-rc2"  # 创建本次安装的工作目录。
```

```bash
cd "$HOME/incfinder-rc2"  # 进入工作目录，后续命令均在这里执行。
```

```bash
pkg=incfinder-0.5.0rc2-linux-64.tar.gz  # 指定原版 rc2 的 Linux 发行包文件名。
```

```bash
curl -fLO "https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/$pkg"  # 将发行包下载到服务器当前目录。
```

```bash
printf '%s  %s\n' '25f0eaaa6896f121188623ec7ee581b226e34b0b429e24cf5eacd7c85c44ab07' "$pkg" | sha256sum -c -  # 核对发行包摘要，看到包名和 OK 后继续。
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS  # 下载该版本的校验清单。
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS.sig  # 下载校验清单的签名。
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/allowed_signers  # 下载发行签名者文件。
```

```bash
printf '%s  %s\n' 'cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e' SHA256SUMS '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b' allowed_signers | sha256sum -c -  # 核对清单和签名者文件的固定摘要，两行都应显示 OK。
```

```bash
ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS  # 用已核对的发行身份验证清单签名。
```

```bash
awk -v f="$pkg" '$2==f || $2=="*"f' SHA256SUMS | sha256sum -c -  # 按已验签清单中的对应条目再次核对发行包。
```

验签成功会显示 `Good` 和签名身份 `incfinder-release`。软件包校验成功会显示包名和 `OK`。若某步报错，请先重新执行并确认成功，再解压。

```bash
tar -xzf "$pkg"  # 在当前工作目录解压已验签的发行包。
```

解压后会出现 `incfinder-0.5.0rc2/`。请保持在刚才 cd 进入的工作目录，即解压目录的上一级。下面两条命令都从这里查找 `incfinder-0.5.0rc2/environments/` 中的锁文件。

```bash
ls -l incfinder-0.5.0rc2/environments/linux-64.lock  # 确认 --file 即将使用的锁文件在这个相对路径下确实存在。
```

ls 输出的最后一项应是 `incfinder-0.5.0rc2/environments/linux-64.lock`。若先前遇到 `CondaFileIOError`，先核对 pwd 显示的位置并完成上面的解压，再执行 conda create。`--file` 指向要读取的锁文件，`-p` 指定要创建的环境目录。

```bash
conda create -y -p "$PWD/rc2-env" --override-channels -c conda-forge --file incfinder-0.5.0rc2/environments/linux-64.lock  # 按锁文件创建依赖环境，目标位置为当前目录下的 rc2-env。
```

Conda 完成事务并返回提示符后，依赖环境位于 `$PWD/rc2-env`。下面从已验签发行包内的本地频道向同一环境安装 IncFinder 程序。

```bash
conda install -y --offline --override-channels -c "$PWD/incfinder-0.5.0rc2/dist/channel" -p "$PWD/rc2-env" ./incfinder-0.5.0rc2/dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda  # 将发行包内的 IncFinder 程序安装到 rc2-env。
```

```bash
conda run -p "$PWD/rc2-env" incfinder version  # 从新环境运行 IncFinder，核对版本 0.5.0rc2。
```

出现 `incfinder 0.5.0rc2` 表示新环境已能运行程序。进行预测还需要下面步骤中的已校验模型。

<details markdown="1"><summary>查看本节安装实测的终端输出</summary>

以下画面按原生 Linux 的 SSH 实测回显重放，已隐去账号和机器名。图中 `$HOME` 代表登录后的家目录。

![登录位置、发行包摘要、签名与解压后的锁文件](media/rc2-home-install-files.png)

*登录位置、发行包摘要、签名与解压后的锁文件*

![Conda 读取已核对的锁文件，开始建环境](media/rc2-home-install-first.png)

*Conda 读取已核对的锁文件，开始建环境*

![Conda 事务中的锁定依赖](media/rc2-home-install-key.png)

*Conda 事务中的锁定依赖*

![依赖环境创建完成时的输出](media/rc2-home-install-end.png)

*依赖环境创建完成时的输出*

![向新环境安装程序并读取版本](media/rc2-home-install-version.png)

*向新环境安装程序并读取版本*

</details>

### 准备模型并运行样例

```bash
conda activate "$PWD/rc2-env"  # 激活已安装程序的环境，供下面的模型和预测命令使用。
```

```bash
export INCFINDER_MODEL_DIR="$PWD/models"  # 指定官方模型的存放位置。
```

```bash
hf auth login  # 取得官方授权后在登录提示中输入凭据。
```

```bash
incfinder models install --model-dir "$INCFINDER_MODEL_DIR" --download-rf --download-ntv3  # 获取并校验两级随机森林和 NTv3 模型。
```

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # 校验模型身份，确认状态为 PASS。
```

[将 reads.fasta 保存到当前目录](examples/reads.fasta)

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # 以原生 A 显式接受编码科研预览，写入新的结果目录。
```

```bash
tree -L 1 run-01  # 查看这次预测生成的报告。
```

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

模型下载中断时，保留原模型目录或 Docker 模型卷，重新执行同一条安装命令。安装器会校验并复用已经完整下载的 RF 分卷。未完成的分卷在文件身份匹配、服务器接受续传范围时从断点继续。

已完成实机预测。指定文件的运行编号 `cda52bcb-409c-473d-b05f-fe49a18bedee`。 [运行记录与报告摘要](data/device-runs.json)

这次原生安装实测直接将签名软件包中的 `examples/sample.fasta` 传给 predict。它与下方命令使用的下载样例 `reads.fasta` 具有相同的 SHA-256。

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
for path in env models conda-packages hub incfinder-0.5.0rc2; do test ! -e "$path" || exit 3; done; tree -a -L 1 input results  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-01-state-single.png)

*命令输出*

### 下载并保存文件

```bash
curl -fsSL --retry 2 --max-time 180 -w "%{filename_effective} %{size_download} bytes\n" -O "$RC2_URL/$PACKAGE" && for f in SHA256SUMS SHA256SUMS.sig allowed_signers; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$RC2_URL/$f" || exit; done  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-02-download-single.png)

*命令输出*

### 核对发行或模型身份

```bash
printf "%s  %s\n" cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e SHA256SUMS | sha256sum -c - && ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS && awk -v p="$PACKAGE" '$2==p || $2=="*"p' SHA256SUMS | sha256sum -c - && tar -xzf "$PACKAGE"  # 核对发行或模型身份
```

使用下载文件前，先核对文件名及 OK 或验签输出。发行包还需核对清单的签名。

![命令输出](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-03-verify-single.png)

*命令输出*

### 创建锁定的环境

```bash
CONDA_OVERRIDE_CUDA="" "$CONDA_EXE" create -y --override-channels -c conda-forge -p "$ENV_PREFIX" --file incfinder-0.5.0rc2/environments/linux-64.lock  # 创建锁定的环境
```

Conda 列出 Linux 锁文件中的依赖与事务执行状态。-p 后的路径是本次环境目录。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-04-env-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-04-env-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-en-zh-CN-04-env-end.png)

*命令结束*

### 安装科研程序包

```bash
"$CONDA_EXE" install --offline --override-channels -c "$ENV_PREFIX/../incfinder-0.5.0rc2/dist/channel" -y -p "$ENV_PREFIX" "$ENV_PREFIX/../incfinder-0.5.0rc2/dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda"  # 安装科研程序包
```

Conda 从签名发行包内的本地频道将 IncFinder 装入选定环境。输出可核对构建版本及事务状态。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-05-package-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-05-package-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-05-package-end.png)

*命令结束*

### 校验或准备模型

```bash
incfinder models install --model-dir $WORK/models --download-rf --download-ntv3  # 校验或准备模型
```

模型安装器列出找到、下载和校验的文件。--model-dir 指向安装后的模型树，其中包含编码模型和两级森林。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-06d-models-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-06d-models-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-06d-models-end.png)

*命令结束*

### 核对发行或模型身份

```bash
incfinder models verify --model-dir $WORK/models  # 核对发行或模型身份
```

IncFinder 的模型检查输出标明所选模型目录，以及与发行清单逐件比对的结果。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-07-verify-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-07-verify-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-07-verify-end.png)

*命令结束*

### 运行预测

```bash
incfinder predict $WORK/incfinder-0.5.0rc2/examples/sample.fasta -o results/run-01 --allow-encoder-drift  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-08-run-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-08-run-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-08-run-end.png)

*命令结束*

### 打开结果目录

```bash
tree -L 2 ../linux-cli-fresh-en/models results && cat results/run-*/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-linux-cli-fresh-linux-cli-fresh-continue2-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="linux-cli-reuse"></a>
## 原生 Linux · 原生命令 · 复用已有组件

已完成实机预测。指定文件的运行编号 `ca3141cf-df96-4f5c-a9bd-0c4afd492feb`。 [运行记录与报告摘要](data/device-runs.json)

```bash
command -v incfinder  # 定位当前环境的原生命令。
```

```bash
incfinder version  # 核对公开 rc2 的版本。
```

```bash
export INCFINDER_MODEL_DIR="$(realpath /path/to/models)"  # 将示例路径替换为已有官方模型的实际目录。
```

若仅有 RF 原件，`--parts-dir` 指向包括 stage1 在内的 23 个签名文件。若已有 NTv3 原件，用 `--ntv3-dir` 指向其目录。用新目标目录重组。

```bash
incfinder models install --model-dir "$PWD/models" --parts-dir "$PWD/parts" --download-ntv3  # 可选：复用 RF 分卷，下载缺少的已授权编码模型。
```

```bash
incfinder models install --model-dir "$PWD/models" --ntv3-dir "$PWD/ntv3" --download-rf  # 可选：复用 NTv3 原件，下载缺少的 RF 分卷。
```

若重组到了 `$PWD/models`，请在校验前将 `INCFINDER_MODEL_DIR` 设为这个目录。

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # 校验模型身份，确认状态为 PASS。
```

[将 reads.fasta 保存到当前目录](examples/reads.fasta)

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # 以原生 A 显式接受编码科研预览，写入新的结果目录。
```

```bash
tree -L 1 run-01  # 查看这次预测生成的报告。
```

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
tree -a -L 1 input results  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-01-state-single.png)

*命令输出*

### 核对程序版本

```bash
command -v incfinder && incfinder version  # 核对程序版本
```

版本行标明实际运行的 IncFinder 版本。若同时显示可执行文件路径或镜像 ID，可据此定位本次安装。

![命令输出](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-02-version-single.png)

*命令输出*

### 放置已下载的输入文件

```bash
cp /var/tmp/incfinder-local-guide/assets/reads.fasta input/reads.fasta && sha256sum input/reads.fasta  # 放置已下载的输入文件
```

本次将设备上已保存的样例复制到 input/reads.fasta，并打印摘要。“下载启动脚本和样例”一节演示如何取得原件。

![命令输出](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-03-input-single.png)

*命令输出*

### 核对发行或模型身份

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # 核对发行或模型身份
```

IncFinder 的模型检查输出标明所选模型目录，以及与发行清单逐件比对的结果。

![首个满屏](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-04-verify-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-04-verify-key.png)

*关键信息*

![命令结束](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-04-verify-end.png)

*命令结束*

### 运行预测

```bash
incfinder predict input/reads.fasta -o results/run-01 --allow-encoder-drift  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![首个满屏](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-05-run-first.png)

*首个满屏*

![关键信息](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-05-run-key.png)

*关键信息*

![命令结束](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-05-run-end.png)

*命令结束*

### 打开结果目录

```bash
ls -lh results/run-01/{inc_results.csv,inc_predictions.xlsx,probabilities.npz,run_summary.json} && cat results/run-01/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![命令输出](media/device-linux-cli-reuse-linux-cli-reuse-r2-zh-CN-06-reports-single.png)

*命令输出*

</details>

<a id="docker"></a>

<a id="docker-script-fresh"></a>
## Docker · 集成脚本 · 全新设备

[找不到固定基础镜像时](tutorial.zh-CN.md#docker-base)

模型下载中断时，保留原模型目录或 Docker 模型卷，重新执行同一条安装命令。安装器会校验并复用已经完整下载的 RF 分卷。未完成的分卷在文件身份匹配、服务器接受续传范围时从断点继续。

已完成实机预测。指定文件的运行编号 `0f613161-4805-480d-9578-5f61cf888604`。 [运行记录与报告摘要](data/device-runs.json)

[先下载脚本和 reads.fasta](tutorial.zh-CN.md#get-script)

起始条件为可用的 Conda 或 Linux 容器引擎。全套模型约 27.36 GB，建议在模型文件系统预留 60 GB。首次安装需要模型授权时，按官方提示登录。

```bash
tree -a -L 2 .  # 查看工作目录的初始状态。
```

```bash
bash incfinder-start.zh-CN.sh --docker plan  # 预检软件、运行环境、模型和结果位置。
```

```bash
bash incfinder-start.zh-CN.sh --docker install  # 安装或复用所列组件，按 ct 试跑。
```

依次核对 `doctor: PASS`、`models verify: PASS` 和安装摘要。摘要逐项显示实际执行的操作及路径或镜像标识。第一份报告的位置由 `RESULT_DIR` 给出。

```bash
bash incfinder-start.zh-CN.sh --docker config results "$PWD/results"  # 保存宿主机的结果根目录。
```

```bash
bash incfinder-start.zh-CN.sh --docker run "$PWD/reads.fasta"  # 以 ct 分析指定 FASTA，并打印新的运行目录。
```

```bash
tree -L 2 results  # 在新增运行目录中查找四份报告。
```

<details markdown="1"><summary>在 Bash 中逐步核对下载、安装和运行前后的目录树</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # 按启动器的规则定位本机状态目录。
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # 下载前执行，仅打印路径表示该目录尚未创建。
```

```bash
bash incfinder-start.zh-CN.sh --docker download  # 要单独查看下载结果，可用此命令取得、验签并解压软件包。
```

```bash
tree -a -L 3 "$state"  # 下载后核对版本目录、软件目录和校验材料。
```

执行上方 `install` 后，再次查看同一目录。安装摘要会指出实际使用的环境或镜像、模型位置以及首次试跑的报告目录。

```bash
tree -a -L 3 "$state"  # 安装后、分析指定文件前，对照新增的状态或运行环境条目。
```

```bash
tree -L 2 results  # 指定文件运行后，在设定的结果根目录下找到新增运行目录及报告。
```

</details>

```powershell
.\IncFinder-Start.zh-CN.cmd --docker plan  # Windows 宿主机在 PowerShell 使用此命令预检。
```

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
docker version --format "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}" && test -z "$(docker image ls -aq)" && test -z "$(docker volume ls -q)" && tree -L 1 input results  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-01-state-single.png)

*命令输出*

### 下载并保存文件

```bash
for f in "$ENTRY" SHA256SUMS; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$SOURCE/launchers/$f" || exit; done  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-02-download-single.png)

*命令输出*

### 核对发行或模型身份

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c -  # 核对发行或模型身份
```

使用下载文件前，先核对文件名及 OK 或验签输出。发行包还需核对清单的签名。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-03-verify-single.png)

*命令输出*

### 下载样例输入

```bash
curl -fsSL -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && echo "60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  input/reads.fasta" | sha256sum -c -  # 下载样例输入
```

输出给出保存后的 FASTA 文件名及传输大小或摘要。预测命令使用这份宿主机文件。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-04-input-single.png)

*命令输出*

### 载入发行版指定的基础镜像

```bash
docker image load --platform linux/amd64 -i "$PUBLIC_BASE_ARCHIVE" && docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}" "$BASE"  # 载入发行版指定的基础镜像
```

Docker 打印载入的镜像引用和标识。将仓库摘要与签名 Dockerfile 的 FROM 行核对。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-05-base-single.png)

*命令输出*

### 查看安装预检

```bash
bash "$ENTRY" --docker plan && test ! -e "$INCFINDER_START_HOME"  # 查看安装预检
```

启动器逐行列出组件、预计操作及实际位置。完整模型校验在 install 时运行。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-06-plan-single.png)

*命令输出*

### 安装并试跑

```bash
bash "$ENTRY" --docker install  # 安装并试跑
```

启动器的安装摘要列出签名环境或镜像标识、模型目录和随包试跑的报告位置。

![首个满屏](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-07-install-first.png)

*首个满屏*

![关键信息](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-07-install-key.png)

*关键信息*

![命令结束](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-07-install-end.png)

*命令结束*

### 指定结果目录

```bash
bash "$ENTRY" --docker config results "$PWD/results"  # 指定结果目录
```

启动器保存这里指定的宿主机结果根目录，下次运行会在其中新建独立目录。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-08-output-single.png)

*命令输出*

### 运行预测

```bash
bash "$ENTRY" --docker run "$PWD/input/reads.fasta"  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![命令输出](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-09-run-single.png)

*命令输出*

### 打开结果目录

```bash
tree -L 2 results && cat results/run-*/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-docker-script-fresh-docker-script-fresh-local-zh-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="docker-script-reuse"></a>
## Docker · 集成脚本 · 复用已有组件

已完成实机预测。指定文件的运行编号 `b589ded1-2e37-447b-9e54-d7c0f3d98230`。 [运行记录与报告摘要](data/device-runs.json)

[先下载脚本和 reads.fasta](tutorial.zh-CN.md#get-script)

沿用上次安装的启动器状态目录，其中的 `image-id` 记录不可变镜像标识。默认模型卷名为 `incfinder-rc2-model-store`。若已有卷或已配置的宿主机目录正确，可直接执行 `plan`。

<details markdown="1"><summary>选择其他已有模型卷或宿主机目录</summary>

```bash
export INCFINDER_START_MODEL_VOLUME=incfinder-rc2-model-store  # 复用卷时，将默认名替换为已有卷名。
```

```bash
docker volume inspect "$INCFINDER_START_MODEL_VOLUME"  # 确认当前引擎中存在该卷。
```

```bash
bash incfinder-start.zh-CN.sh --docker config models default  # 若先前保存过宿主机模型路径，用此命令切回模型卷。
```

模型存放在宿主机目录时，请使用下方命令，并替换为实际模型目录。

```bash
bash incfinder-start.zh-CN.sh --docker config models /path/to/models  # 校验并保存供后续运行使用的宿主机模型目录。
```

</details>

本地若已有发行包，可将 `INCFINDER_START_ASSETS` 指向该包所在目录。已保存的启动器模型设置优先于环境变量，可用 `config show` 核对。

```bash
tree -a -L 2 .  # 查看工作目录的初始状态。
```

```bash
bash incfinder-start.zh-CN.sh --docker plan  # 预检软件、运行环境、模型和结果位置。
```

```bash
bash incfinder-start.zh-CN.sh --docker install  # 安装或复用所列组件，按 ct 试跑。
```

依次核对 `doctor: PASS`、`models verify: PASS` 和安装摘要。摘要逐项显示实际执行的操作及路径或镜像标识。第一份报告的位置由 `RESULT_DIR` 给出。

```bash
bash incfinder-start.zh-CN.sh --docker config results "$PWD/results"  # 保存宿主机的结果根目录。
```

```bash
bash incfinder-start.zh-CN.sh --docker run "$PWD/reads.fasta" --threshold ct  # 以 ct 分析指定 FASTA，并打印新的运行目录。
```

```bash
tree -L 2 results  # 在新增运行目录中查找四份报告。
```

<details markdown="1"><summary>在 Bash 中逐步核对下载、安装和运行前后的目录树</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # 按启动器的规则定位本机状态目录。
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # 下载前执行，仅打印路径表示该目录尚未创建。
```

```bash
bash incfinder-start.zh-CN.sh --docker download  # 要单独查看下载结果，可用此命令取得、验签并解压软件包。
```

```bash
tree -a -L 3 "$state"  # 下载后核对版本目录、软件目录和校验材料。
```

执行上方 `install` 后，再次查看同一目录。安装摘要会指出实际使用的环境或镜像、模型位置以及首次试跑的报告目录。

```bash
tree -a -L 3 "$state"  # 安装后、分析指定文件前，对照新增的状态或运行环境条目。
```

```bash
tree -L 2 results  # 指定文件运行后，在设定的结果根目录下找到新增运行目录及报告。
```

</details>

```powershell
.\IncFinder-Start.zh-CN.cmd --docker plan  # Windows 宿主机在 PowerShell 使用此命令预检。
```

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```powershell
tree.com /F /A  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-01-before-single.png)

*命令输出*

### 下载并保存文件

```powershell
curl.exe -fsSL -o IncFinder-Start.zh-CN.cmd -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/launchers/IncFinder-Start.zh-CN.cmd  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-02-download-single.png)

*命令输出*

### 查看安装预检

```powershell
cmd.exe /d /c IncFinder-Start.zh-CN.cmd --docker plan  # 查看安装预检
```

启动器逐行列出组件、预计操作及实际位置。完整模型校验在 install 时运行。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-03-plan-single.png)

*命令输出*

### 指定结果目录

```powershell
cmd.exe /d /c IncFinder-Start.zh-CN.cmd --docker config results $WORK\results  # 指定结果目录
```

启动器保存这里指定的宿主机结果根目录，下次运行会在其中新建独立目录。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-04-config-single.png)

*命令输出*

### 下载样例输入

```powershell
curl.exe -fsSL -o $WORK\input\reads.fasta -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/examples/reads.fasta  # 下载样例输入
```

输出给出保存后的 FASTA 文件名及传输大小或摘要。预测命令使用这份宿主机文件。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-05-input-single.png)

*命令输出*

### 安装并试跑

```powershell
cmd.exe /d /c IncFinder-Start.zh-CN.cmd --docker install  # 安装并试跑
```

启动器的安装摘要列出签名环境或镜像标识、模型目录和随包试跑的报告位置。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-06-install-single.png)

*命令输出*

### 运行预测

```powershell
cmd.exe /d /c IncFinder-Start.zh-CN.cmd --docker run $WORK\input\reads.fasta  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![命令输出](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-07-run-single.png)

*命令输出*

### 打开结果目录

```powershell
tree.com $WORK\results /A /F  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-docker-script-reuse-docker-script-reuse-zh-CN-v2-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="docker-cli-fresh"></a>
## Docker · 原生命令 · 全新设备

[找不到固定基础镜像时](tutorial.zh-CN.md#docker-base)

模型下载中断时，保留原模型目录或 Docker 模型卷，重新执行同一条安装命令。安装器会校验并复用已经完整下载的 RF 分卷。未完成的分卷在文件身份匹配、服务器接受续传范围时从断点继续。

已完成实机预测。指定文件的运行编号 `b69437b1-e5c2-474d-ab49-16ddce88ed02`。 [运行记录与报告摘要](data/device-runs.json)

[先下载、验签并解压 rc2](tutorial.zh-CN.md#signed-package)

```bash
docker build --platform linux/amd64 -t incfinder:rc2 incfinder-0.5.0rc2  # 使用已验签发行目录中的 Dockerfile 构建镜像。
```

```bash
docker volume create incfinder-models  # 新建模型卷。
```

```bash
docker run --rm -it -v incfinder-auth:/auth -e HF_HOME=/auth -e HF_HUB_OFFLINE=0 --entrypoint /opt/conda/envs/IncFinder_Test1/bin/hf incfinder:rc2 auth login  # 已取得授权时，在官方登录提示中完成身份确认。
```

```bash
docker run --rm -v incfinder-auth:/auth -e HF_HOME=/auth -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0 -v incfinder-models:/store incfinder:rc2 models install --model-dir /store/models --download-rf --download-ntv3  # 将两级 RF 和 NTv3 安装到模型卷。
```

```bash
image=$(docker image inspect --format '{{.Id}}' incfinder:rc2)  # 按不可变标识选定镜像，复用设备时将标签替换为已有镜像。
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image"  # 核对 linux/amd64 和预期镜像标识。
```

```bash
docker run --rm --pull=never --network none "$image" version  # 读取选定镜像内的程序版本。
```

容器内的 `/store/models` 对应该模型卷中的已校验文件。

```bash
model_mount=incfinder-models:/store:ro  # 选择已准备的模型卷。
```

```bash
docker run --rm --pull=never --network none -v "$model_mount" "$image" models verify --model-dir /store/models  # 在容器内校验只读模型。
```

[将 reads.fasta 下载到当前目录](examples/reads.fasta)

```bash
mkdir -p results  # 创建宿主机报告目录。
```

结果目录位于 Linux 文件系统时，下面一条命令可直接写入宿主机。结果目录位于 NTFS 时，请展开下方的结果卷导出方式。

```bash
docker run --rm --network none -v "$model_mount" -v "$PWD/reads.fasta:/reads.fasta:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift  # 完成分型，将四份报告写入 results/run-01。
```

<details markdown="1"><summary>Docker Desktop 宿主机从 Linux 结果卷导出报告</summary>

```bash
cid=$(docker create --platform linux/amd64 --pull=never --network none -v "$model_mount" -v "$PWD/reads.fasta:/inputs/reads.fasta:ro" --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /inputs/reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift)  # 用只读输入和 Linux 结果卷准备原生预测。
```

```bash
docker start -a "$cid"  # 执行预测并显示运行信息。
```

```bash
docker inspect --format '{{.State.ExitCode}}' "$cid"  # 确认容器退出码为 0 后继续。
```

```bash
docker cp "$cid:/results/run-01" results/run-01  # 将本次报告导回一个新的宿主机目录。
```

```bash
docker rm -v "$cid"  # 导出成功后释放这次容器及其临时结果卷。
```

</details>

```bash
tree -L 1 results/run-01  # 在这里打开 CSV、工作簿、概率和运行摘要。
```

这一结果卷与导出流程也适用于 Docker Desktop。Linux 卷支持 rc2 在最后一步原子写入报告。

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 查看操作前的目录

```bash
docker version --format "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}" && test -z "$(docker image ls -aq)" && test -z "$(docker volume ls -q)" && tree -L 1 input results  # 查看操作前的目录
```

从上往下读目录树，根节点就是命令中指定的路径。把输入、安装和结果目录与操作后的树对照。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-01-state-single.png)

*命令输出*

### 下载并保存文件

```bash
for f in "$PACKAGE" SHA256SUMS SHA256SUMS.sig allowed_signers; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$RELEASE/$f" || exit; done  # 下载并保存文件
```

curl 给出保存的文件名和接收的文件字节数。启动脚本和签名软件包分两步下载。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-02-download-single.png)

*命令输出*

### 核对发行或模型身份

```bash
echo "cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e  SHA256SUMS" | sha256sum -c - && ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS && awk -v f="$PACKAGE" '$2==f || $2=="*" f' SHA256SUMS | sha256sum -c - && tar -xzf "$PACKAGE"  # 核对发行或模型身份
```

使用下载文件前，先核对文件名及 OK 或验签输出。发行包还需核对清单的签名。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-03-verify-single.png)

*命令输出*

### 下载样例输入

```bash
curl -fsSL -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && echo "60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  input/reads.fasta" | sha256sum -c -  # 下载样例输入
```

输出给出保存后的 FASTA 文件名及传输大小或摘要。预测命令使用这份宿主机文件。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-04-input-single.png)

*命令输出*

### 载入发行版指定的基础镜像

```bash
docker image load --platform linux/amd64 -i "$PUBLIC_BASE_ARCHIVE" && docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}" "$BASE"  # 载入发行版指定的基础镜像
```

Docker 打印载入的镜像引用和标识。将仓库摘要与签名 Dockerfile 的 FROM 行核对。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-05-base-single.png)

*命令输出*

### 构建发行镜像

```bash
docker build --platform linux/amd64 -t incfinder:rc2 incfinder-0.5.0rc2  # 构建发行镜像
```

Docker 读取签名 Dockerfile 和 Linux 锁文件，最后将镜像写入 -t 指定的标签。

![首个满屏](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-06-build-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-06-build-key.png)

*关键信息*

![命令结束](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-06-build-end.png)

*命令结束*

### 核对程序版本

```bash
docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}}" incfinder:rc2 && docker run --rm --network none incfinder:rc2 version  # 核对程序版本
```

版本行标明实际运行的 IncFinder 版本。若同时显示可执行文件路径或镜像 ID，可据此定位本次安装。

![命令输出](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-07-version-single.png)

*命令输出*

### 准备模型

```bash
docker volume create incfinder-models && docker run --rm -v incfinder-models:/store -v incfinder-start-rc2-auth:/auth -e HF_HOME=/auth -e HF_HUB_DISABLE_XET=1 -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0 incfinder:rc2 models install --model-dir /store/models --download-rf --download-ntv3  # 准备模型
```

模型安装器列出找到、下载和校验的文件。--model-dir 指向安装后的模型树，其中包含编码模型和两级森林。

![首个满屏](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-08-model-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-08-model-key.png)

*关键信息*

![命令结束](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-08-model-end.png)

*命令结束*

### 核对发行或模型身份

```bash
docker run --rm --network none -v incfinder-models:/store:ro incfinder:rc2 models verify --model-dir /store/models  # 核对发行或模型身份
```

IncFinder 的模型检查输出标明所选模型目录，以及与发行清单逐件比对的结果。

![首个满屏](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-09-verify-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-09-verify-key.png)

*关键信息*

![命令结束](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-09-verify-end.png)

*命令结束*

### 运行预测

```bash
docker run --rm --network none -v incfinder-models:/store:ro -v "$PWD/input:/inputs:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs incfinder:rc2 predict /inputs/reads.fasta -o /results/run-01 --model-dir /store/models --allow-encoder-drift  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![首个满屏](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-10-predict-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-10-predict-key.png)

*关键信息*

![命令结束](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-10-predict-end.png)

*命令结束*

### 打开结果目录

```bash
tree -L 2 results && cat results/run-*/inc_results.csv  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-docker-cli-fresh-docker-cli-fresh-local-en-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="docker-cli-reuse"></a>
## Docker · 原生命令 · 复用已有组件

已完成实机预测。指定文件的运行编号 `fbed1819-da6d-4ce7-955c-ccc01b7a23de`。 [运行记录与报告摘要](data/device-runs.json)

```bash
image=$(docker image inspect --format '{{.Id}}' incfinder:rc2)  # 按不可变标识选定镜像，复用设备时将标签替换为已有镜像。
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image"  # 核对 linux/amd64 和预期镜像标识。
```

```bash
docker run --rm --pull=never --network none "$image" version  # 读取选定镜像内的程序版本。
```

容器内的 `/store/models` 对应该模型卷中的已校验文件。

```bash
model_mount=incfinder-models:/store:ro  # 选择已准备的模型卷。
```

<details markdown="1"><summary>使用宿主机已有模型目录</summary>

```bash
model_mount="$(realpath /path/to/models):/store/models:ro"  # 将示例路径换成宿主机上的模型目录。
```

</details>

```bash
docker run --rm --pull=never --network none -v "$model_mount" "$image" models verify --model-dir /store/models  # 在容器内校验只读模型。
```

[将 reads.fasta 下载到当前目录](examples/reads.fasta)

```bash
mkdir -p results  # 创建宿主机报告目录。
```

结果目录位于 Linux 文件系统时，下面一条命令可直接写入宿主机。结果目录位于 NTFS 时，请展开下方的结果卷导出方式。

```bash
docker run --rm --network none -v "$model_mount" -v "$PWD/reads.fasta:/reads.fasta:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift  # 完成分型，将四份报告写入 results/run-01。
```

<details markdown="1"><summary>Docker Desktop 宿主机从 Linux 结果卷导出报告</summary>

```bash
cid=$(docker create --platform linux/amd64 --pull=never --network none -v "$model_mount" -v "$PWD/reads.fasta:/inputs/reads.fasta:ro" --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /inputs/reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift)  # 用只读输入和 Linux 结果卷准备原生预测。
```

```bash
docker start -a "$cid"  # 执行预测并显示运行信息。
```

```bash
docker inspect --format '{{.State.ExitCode}}' "$cid"  # 确认容器退出码为 0 后继续。
```

```bash
docker cp "$cid:/results/run-01" results/run-01  # 将本次报告导回一个新的宿主机目录。
```

```bash
docker rm -v "$cid"  # 导出成功后释放这次容器及其临时结果卷。
```

</details>

```bash
tree -L 1 results/run-01  # 在这里打开 CSV、工作簿、概率和运行摘要。
```

这一结果卷与导出流程也适用于 Docker Desktop。Linux 卷支持 rc2 在最后一步原子写入报告。

使用发行默认设置时，可在 `run_summary.json` 核对 `ct` 阈值模式。在同一目录打开 `inc_results.csv` 和 `inc_predictions.xlsx`，用 `probabilities.npz` 读取门控及逐类概率。 [打开四份参考报告](tutorial.zh-CN.md#route-results)

<details markdown="1"><summary>逐条查看实测命令、路径和输出</summary>

### 核对已有镜像的身份

```powershell
docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}}" incfinder-ntv3-tsrf:0.5.0rc2  # 核对已有镜像的身份
```

首项是不可变的镜像 ID。这条路线的平台字段应为 linux/amd64。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-01-image-single.png)

*命令输出*

### 核对程序版本

```powershell
docker run --rm --pull=never --network=none sha256:ea40be2c3fca0412a040e5df23f26f323f86a8b905f65fffb6bffd03b36d2fde version  # 核对程序版本
```

版本行标明实际运行的 IncFinder 版本。若同时显示可执行文件路径或镜像 ID，可据此定位本次安装。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-02-version-single.png)

*命令输出*

### 下载样例输入

```powershell
curl.exe -fsSL -o $WORK\input\reads.fasta -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/examples/reads.fasta  # 下载样例输入
```

输出给出保存后的 FASTA 文件名及传输大小或摘要。预测命令使用这份宿主机文件。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-05-input-single.png)

*命令输出*

### 挂载输入、模型和结果卷

```powershell
docker create --pull=never --network=none --platform linux/amd64 --mount type=bind,source=$MODEL_DIR,target=/models,readonly --mount type=bind,source=$WORK\input,target=/inputs,readonly --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/incfinder-run sha256:ea40be2c3fca0412a040e5df23f26f323f86a8b905f65fffb6bffd03b36d2fde predict /inputs/reads.fasta -o /results/run-01 --model-dir /models --allow-encoder-drift  # 挂载输入、模型和结果卷
```

docker create 返回容器 ID。挂载参数分别指出只读输入、只读模型和可写结果位置。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-06-create-single.png)

*命令输出*

### 运行预测

```powershell
docker start -a d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # 运行预测
```

按输出中的运行目录打开 inc_results.csv 和 inc_predictions.xlsx。同目录的 run_summary.json 记录实际阈值模式和两级森林截点。

![首个满屏](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-07-run-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-07-run-key.png)

*关键信息*

![命令结束](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-07-run-end.png)

*命令结束*

### 读取容器退出码

```powershell
docker inspect --format {{.State.ExitCode}} d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # 读取容器退出码
```

docker inspect 打印容器的退出码。0 表示预测命令成功结束。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-08-status-single.png)

*命令输出*

### 将报告导回宿主机

```powershell
docker cp d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f:/results/run-01 $WORK\results\run-01  # 将报告导回宿主机
```

docker cp 把容器中的运行目录复制到命令末尾的宿主机路径。随后在该目录打开 CSV 和 Excel。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-09-export-single.png)

*命令输出*

### 释放已完成的测试容器

```powershell
docker rm -v d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # 释放已完成的测试容器
```

Docker 打印已移除的测试容器 ID。导出的报告保存在宿主机结果目录。

![命令输出](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-10-finish-single.png)

*命令输出*

### 打开结果目录

```powershell
tree.com $WORK\results /A /F  # 打开结果目录
```

沿目录树或文件列表找到本次运行的四份主要报告。打印 CSV 时，两行结果依次对应 FASTA 的两条输入。

![首个满屏](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-11-reports-first.png)

*首个满屏*

![关键信息](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-11-reports-key.png)

*关键信息*

![命令结束](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-zh-CN-11-reports-end.png)

*命令结束*

</details>

<a id="docker-base"></a>
## 取得 Dockerfile 指定的基础镜像

本次验收访问发行版指定的 Miniforge 索引时，上游返回 HTTP 404。两套空引擎均从归档载入保留原始仓库摘要的镜像。如果仓库可直接取得该摘要，可以直接构建。

将实测使用的 Linux/amd64 归档保存到当前工作目录。这份可选归档随本地审阅稿提供。 [miniforge-base.tar (203.23 MB)](https://github.com/chrisjack007/IncFinder_showcase/raw/refs/heads/main/docs/rc2/offline/miniforge-base.tar)

```bash
echo '6a031e19bf0e6aa42020078dec7df4f40121552dd3e514534731126540793da2  miniforge-base.tar' | sha256sum -c -  # 校验归档，显示 OK 后继续。
```

```bash
docker image load --platform linux/amd64 -i miniforge-base.tar  # 在目标引擎载入 amd64 变体。
```

```bash
base=quay.io/condaforge/miniforge3@sha256:e41989536043cfed46b377c1b80622741ea91e03314e36119e0225f7cf1eb731  # 指定已验签 Dockerfile 中的仓库摘要。
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{json .RepoDigests}}' "$base"  # 在目标设备核对 linux/amd64 和原始仓库摘要。
```

<details markdown="1"><summary>从另一台设备已有的镜像导出</summary>

```bash
docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' quay.io/condaforge/miniforge3:latest | grep -Fx "$base"  # 在来源设备设置上方的 base 变量，并核对本地标签的完整仓库摘要。
```

```bash
docker image save -o miniforge-base.tar quay.io/condaforge/miniforge3:latest  # 导出已核对的镜像，将归档交给目标设备。
```

自行导出的归档可能具有不同的 SHA-256。先比对来源与目标设备上的归档摘要，再在载入后核对固定仓库摘要。

</details>

实测引擎使用 containerd 镜像存储，按平台载入需要 Docker API 1.48 或更新版本。 [Docker 载入文档](https://docs.docker.com/reference/cli/docker/image/load/) · [Docker 导出文档](https://docs.docker.com/reference/cli/docker/image/save/)

<a id="candidate-install"></a>
## 在原生 Linux 安装 CLI 候选版

<a id="install-before"></a>

### 查看安装前的工作目录

```bash
tree -L 1 .  # 查看安装前的工作目录。
```

工作目录中可见候选 wheel、启动脚本和输入文件。

![终端输出](media/linux-prep-native-zh-CN-before-single.png)

*终端输出*

<a id="install-venv"></a>

### 建立独立环境并复用当前 rc2 依赖

```bash
python -m venv --system-site-packages --symlinks incfinder-cli-env  # 建立独立环境并复用当前 rc2 依赖。
```

新建的 incfinder-cli-env 目录存放候选环境的解释器和命令入口。

![终端输出](media/linux-prep-native-zh-CN-venv-single.png)

*终端输出*

<a id="install-activate"></a>

### 在 Bash 中切换到新环境

```bash
source incfinder-cli-env/bin/activate  # 在 Bash 中切换到新环境。
```

后续的 Python 和 pip 调用使用已激活目录。激活成功通常没有输出。

![终端输出](media/linux-prep-native-zh-CN-activate-single.png)

*终端输出*

<a id="install-wheel"></a>

### 安装本地候选 wheel

```bash
python -m pip install --no-deps --no-index --ignore-installed ./incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl  # 安装本地候选 wheel。
```

安装信息标明本地 wheel 和当前环境装入的候选版本。

![终端输出](media/linux-prep-native-zh-CN-wheel-single.png)

*终端输出*

<a id="install-version"></a>

### 核对安装版本

```bash
incfinder --version  # 核对安装版本。
```

核对新环境中 incfinder 打印的完整构建版本。

![终端输出](media/linux-prep-native-zh-CN-version-single.png)

*终端输出*

<a id="install-after"></a>

### 查看新增的环境及其目录

```bash
tree -L 2 .  # 查看新增的环境及其目录。
```

与首张目录树对照，查看新增环境及其中的 bin 命令目录。

![终端输出](media/linux-prep-native-zh-CN-after-single.png)

*终端输出*

<a id="install-config"></a>

### 定位启动器配置，确认分析前的阈值模式为 ct

```bash
bash incfinder-start.zh-CN.sh config show  # 定位启动器配置，确认分析前的阈值模式为 ct。
```

把输出的配置路径与输入、结果和阈值字段对照阅读。

![终端输出](media/linux-prep-native-zh-CN-config-single.png)

*终端输出*

<a id="script-daily"></a>

### 调用已签名的 rc2 软件，按当前设置分析两条样例

```bash
bash incfinder-start.zh-CN.sh run reads.fasta  # 调用已签名的 rc2 软件，按当前设置分析两条样例。
```

发行启动器在签名环境中分析输入。RESULT_DIR 行给出这次运行的位置。

![终端输出](media/linux-prep-native-zh-CN-daily-single.png)

*终端输出*

<a id="install-result-tree"></a>

### 查看运行后的结果目录、CSV、Excel 和摘要

```bash
tree -L 4 "$HOME/IncFinder/results"  # 查看运行后的结果目录、CSV、Excel 和摘要。
```

目录树展开结果根目录，可在新运行目录下找到四份报告。

![首个满屏](media/linux-prep-native-zh-CN-result-tree-first.png)

*首个满屏*

![关键信息](media/linux-prep-native-zh-CN-result-tree-key.png)

*关键信息*

![运行结束](media/linux-prep-native-zh-CN-result-tree-end.png)

*运行结束*

<a id="native-captures"></a>
## 原生 Linux 的 A 与 B

<a id="live-version"></a>

### 查看当前安装的候选版本

```bash
incfinder --version  # 查看当前安装的候选版本。
```

版本后缀标明当前调用的是支持首次设置的 CLI 候选版。

![终端输出](media/linux-native-zh-CN-version-single.png)

*终端输出*

<a id="live-setup"></a>

### 确认当前版本的模型目录、结果根目录和科研预览选择

```bash
incfinder setup  # 确认当前版本的模型目录、结果根目录和科研预览选择。
```

按 Enter 确认显示的模型目录和结果根目录。实拍样例在本版本的科研预览确认处输入 `y`。

![终端输出](media/linux-native-zh-CN-setup-single.png)

*终端输出*

<a id="live-settings"></a>

### 查看保存的路径、版本及预览选择

```bash
cat "$XDG_CONFIG_HOME/incfinder/native.json"  # 查看保存的路径、版本及预览选择。
```

native.json 保存该版本的模型目录、结果根目录和科研预览选择。

![终端输出](media/linux-native-zh-CN-settings-single.png)

*终端输出*

<a id="live-a"></a>

### 分析两条记录，将报告写入 run-01

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # 分析两条记录，将报告写入 run-01。
```

候选版把实际阈值写到标准错误流，把运行记录写到标准输出。四份报告位于 `run-01/`。

![首个满屏](media/linux-native-zh-CN-a-first.png)

*首个满屏*

![关键信息](media/linux-native-zh-CN-a-key.png)

*关键信息*

![运行结束](media/linux-native-zh-CN-a-end.png)

*运行结束*

<a id="live-b"></a>

### 沿用首次设置并建立新结果目录

```bash
incfinder predict reads.fasta  # 沿用首次设置并建立新结果目录。
```

程序在首次设置的结果根目录下建立独立目录。模型和预览选择来自原生命令的设置。

![首个满屏](media/linux-native-zh-CN-b-first.png)

*首个满屏*

![关键信息](media/linux-native-zh-CN-b-key.png)

*关键信息*

![运行结束](media/linux-native-zh-CN-b-end.png)

*运行结束*

<a id="live-b-repeat"></a>

### 再次分析同一输入，查看本次独立的结果路径

```bash
incfinder predict reads.fasta  # 再次分析同一输入，查看本次独立的结果路径。
```

比较本次和上一次的目录、运行编号，两项都能定位新的预测。

![首个满屏](media/linux-native-zh-CN-b-repeat-first.png)

*首个满屏*

![关键信息](media/linux-native-zh-CN-b-repeat-key.png)

*关键信息*

![运行结束](media/linux-native-zh-CN-b-repeat-end.png)

*运行结束*

<a id="live-results"></a>

### 读取 CSV 中的样例名称和分型结果

```bash
cut -d, -f2,3 run-01/inc_results.csv  # 读取 CSV 中的样例名称和分型结果。
```

这两列来自 run-01/inc_results.csv，记录顺序与 reads.fasta 相同。

![终端输出](media/linux-native-zh-CN-results-single.png)

*终端输出*

<a id="live-completion"></a>

### 在当前终端启用 Bash 补全

```bash
source <(incfinder completion bash)  # 在当前终端启用 Bash 补全。
```

Bash 将补全定义载入当前终端。在 incfinder 后输入空格并按 Tab 即可选命令。

![终端输出](media/linux-native-zh-CN-completion-single.png)

*终端输出*

<a id="launcher-template-gallery"></a>
## 启动器输入、配置和阈值

<a id="launcher-tree-before"></a>

### 运行脚本前查看只含输入文件的混合目录

```bash
tree -L 2  # 运行脚本前查看只含输入文件的混合目录。
```

input 放单文件样例，mixed 展示不同格式文件在同一目录中的排列。

![终端输出](media/linux-launcher-templates-zh-CN-tree-before-single.png)

*终端输出*

<a id="launcher-show-before"></a>

### 定位脚本配置并读取默认值

```bash
bash incfinder-start.zh-CN.sh config show  # 定位脚本配置并读取默认值。
```

先读取启动器设置中的结果根目录和阈值模式。

![终端输出](media/linux-launcher-templates-zh-CN-show-before-single.png)

*终端输出*

<a id="launcher-root"></a>

### 设置后续脚本运行的结果根目录

```bash
bash incfinder-start.zh-CN.sh config results "$PWD/results/study-A"  # 设置后续脚本运行的结果根目录。
```

这条命令保存宿主机结果根目录，之后每次运行都会在其下新建目录。

![终端输出](media/linux-launcher-templates-zh-CN-root-single.png)

*终端输出*

<a id="launcher-once"></a>

### 为指定的单个输入临时覆盖第二级阈值

```bash
bash incfinder-start.zh-CN.sh run "$PWD/input/reads.fasta" --threshold 0.5  # 为指定的单个输入临时覆盖第二级阈值。
```

临时设定只作用于这次调用，可在打印目录中的运行摘要核对。

![终端输出](media/linux-launcher-templates-zh-CN-once-single.png)

*终端输出*

<a id="launcher-export"></a>

### 将已保存的逐类设置导出成可编辑表格

```bash
bash incfinder-start.zh-CN.sh config export cutoffs.tsv  # 将已保存的逐类设置导出成可编辑表格。
```

导出的表为每个 Inc 标签保存一项阈值。

![终端输出](media/linux-launcher-templates-zh-CN-export-single.png)

*终端输出*

<a id="launcher-before"></a>

### 检查调节前的 IncFIB 阈值

```bash
head -n 5 cutoffs.tsv  # 检查调节前的 IncFIB 阈值。
```

从初始表中读取 IncFIB 行。

![终端输出](media/linux-launcher-templates-zh-CN-before-single.png)

*终端输出*

<a id="launcher-edit"></a>

### 修改项目导出文件中 IncFIB 的阈值

```bash
sed -i 's/IncFIB\t0.43$/IncFIB\t0.50/' cutoffs.tsv  # 修改项目导出文件中 IncFIB 的阈值。
```

该命令修改 cutoffs.tsv 中的 IncFIB 项。

![终端输出](media/linux-launcher-templates-zh-CN-edit-single.png)

*终端输出*

<a id="launcher-import"></a>

### 保存编辑后的阈值表供后续各文件共用

```bash
bash incfinder-start.zh-CN.sh config import cutoffs.tsv  # 保存编辑后的阈值表供后续各文件共用。
```

启动器保存导入的阈值表，供后续各输入文件使用。

![终端输出](media/linux-launcher-templates-zh-CN-import-single.png)

*终端输出*

<a id="launcher-show-after"></a>

### 读回已生效的自定义模式和输出位置

```bash
bash incfinder-start.zh-CN.sh config show  # 读回已生效的自定义模式和输出位置。
```

设置中可查到导入的表及当前结果根目录。

![首个满屏](media/linux-launcher-templates-zh-CN-show-after-first.png)

*首个满屏*

![关键信息](media/linux-launcher-templates-zh-CN-show-after-key.png)

*关键信息*

![运行结束](media/linux-launcher-templates-zh-CN-show-after-end.png)

*运行结束*

<a id="launcher-loop"></a>

### 循环处理每个 FASTA 或压缩 FASTQ，共用保存的阈值表

```bash
(set -e; for f in mixed/*; do bash incfinder-start.zh-CN.sh run "$f"; done)  # 循环处理每个 FASTA 或压缩 FASTQ，共用保存的阈值表。
```

每份输入分别生成运行目录。使用自定义阈值时，启动器还会打印对照报告目录。

![首个满屏](media/linux-launcher-templates-zh-CN-loop-first.png)

*首个满屏*

![关键信息](media/linux-launcher-templates-zh-CN-loop-key.png)

*关键信息*

![运行结束](media/linux-launcher-templates-zh-CN-loop-end.png)

*运行结束*

<a id="launcher-after"></a>

### 核对三个运行目录和另外两份自定义复查目录

```bash
tree -L 1 results/study-A  # 核对三个运行目录和另外两份自定义复查目录。
```

在 study-A 下分别查看 run 和 review 目录，可找到原始报告和调节后的对照。

![终端输出](media/linux-launcher-templates-zh-CN-after-single.png)

*终端输出*

<a id="launcher-reset"></a>

### 恢复发行默认逐类阈值

```bash
bash incfinder-start.zh-CN.sh config threshold ct  # 恢复发行默认逐类阈值。
```

这条命令让后续调用使用发行版的逐类阈值。

![终端输出](media/linux-launcher-templates-zh-CN-reset-single.png)

*终端输出*

<a id="launcher-show-reset"></a>

### 确认已恢复 ct 和所选的项目结果根目录

```bash
bash incfinder-start.zh-CN.sh config show  # 确认已恢复 ct 和所选的项目结果根目录。
```

设置输出中可核对已恢复的 ct 模式。

![终端输出](media/linux-launcher-templates-zh-CN-show-reset-single.png)

*终端输出*

<a id="research-gallery"></a>
## Linux 研究候选版的两级阈值

<a id="research-before"></a>

### 解压前查看当前目录

```bash
tree -L 1  # 解压前查看当前目录。
```

初始目录中可见研究候选版的安装归档。

![终端输出](media/linux-research-zh-CN-before-single.png)

*终端输出*

<a id="research-unpack"></a>

### 将本地研究安装包解压到当前目录

```bash
python3 -m zipfile -e incfinder-research-kit.zip .  # 将本地研究安装包解压到当前目录。
```

安装归档解压到当前目录，下一张树定位 install.sh、样例和配置文件。

![终端输出](media/linux-research-zh-CN-unpack-single.png)

*终端输出*

<a id="research-before-install"></a>

### 找到安装脚本、输入目录、阈值表和项目配置

```bash
tree -L 2  # 找到安装脚本、输入目录、阈值表和项目配置。
```

创建环境前先找到安装脚本、study.toml 和 thresholds.tsv。

![终端输出](media/linux-research-zh-CN-before-install-single.png)

*终端输出*

<a id="research-install"></a>

### 在独立环境中安装研究候选版

```bash
bash install.zh-CN.sh  # 在独立环境中安装研究候选版。
```

研究版安装脚本打印候选版本及环境位置。

![终端输出](media/linux-research-zh-CN-install-single.png)

*终端输出*

<a id="research-after-install"></a>

### 在输入旁找到新增的候选环境

```bash
tree -L 1  # 在输入旁找到新增的候选环境。
```

新增的环境目录与输入及项目配置位于同一工作区。

![终端输出](media/linux-research-zh-CN-after-install-single.png)

*终端输出*

<a id="research-activate"></a>

### 在当前终端启用研究版命令

```bash
source incfinder-research-env/bin/activate  # 在当前终端启用研究版命令。
```

当前终端从研究环境解析 incfinder 命令。

![终端输出](media/linux-research-zh-CN-activate-single.png)

*终端输出*

<a id="research-setup"></a>

### 确认模型路径和本版本的科研预览选择

```bash
incfinder setup  # 确认模型路径和本版本的科研预览选择。
```

按 Enter 确认显示的模型目录和结果根目录。实拍样例在本版本的科研预览确认处输入 `y`。

![终端输出](media/linux-research-zh-CN-setup-single.png)

*终端输出*

<a id="research-config"></a>

### 查看项目的输入、输出和阈值设置

```bash
cat study.toml  # 查看项目的输入、输出和阈值设置。
```

把输出的配置路径与输入、结果和阈值字段对照阅读。

![终端输出](media/linux-research-zh-CN-config-single.png)

*终端输出*

<a id="research-table-before"></a>

### 调节前查看阈值表的表头和前四个类别

```bash
head -n 5 thresholds.tsv  # 调节前查看阈值表的表头和前四个类别。
```

阈值表每行对应一个 Inc 标签和阈值，先记录 IncFIB 的初始值。

![终端输出](media/linux-research-zh-CN-table-before-single.png)

*终端输出*

<a id="research-default"></a>

### 读取 input/ 中的文件，运行发行默认阈值对照

```bash
incfinder research  # 读取 input/ 中的文件，运行发行默认阈值对照。
```

批次摘要列出输入文件，以及 rc2 参考结果和研究对照所在的目录。

![首个满屏](media/linux-research-zh-CN-default-first.png)

*首个满屏*

![关键信息](media/linux-research-zh-CN-default-key.png)

*关键信息*

![运行结束](media/linux-research-zh-CN-default-end.png)

*运行结束*

<a id="research-after-default"></a>

### 默认运行后找到新产生的结果目录

```bash
tree -L 2 results  # 默认运行后找到新产生的结果目录。
```

每次运行有独立目录，每份输入在其中各占一个文件目录。

![终端输出](media/linux-research-zh-CN-after-default-single.png)

*终端输出*

<a id="research-explicit"></a>

### 指定单个输入与结果目录，显式设置两级阈值

```bash
incfinder research input/reads.fasta -o results/trial --stage1 0.3 --stage2 0.5  # 指定单个输入与结果目录，显式设置两级阈值。
```

显式阈值作用于 results/trial 下的研究对照。同级 reference 目录保存 rc2 默认设置的结果。

![首个满屏](media/linux-research-zh-CN-explicit-first.png)

*首个满屏*

![关键信息](media/linux-research-zh-CN-explicit-key.png)

*关键信息*

![运行结束](media/linux-research-zh-CN-explicit-end.png)

*运行结束*

<a id="research-read"></a>

### 按记录查看两种门控、新增评分标记及两组标签

```bash
cut -f 2,5-9 results/trial/file-0001/research/comparison.tsv  # 按记录查看两种门控、新增评分标记及两组标签。
```

每行对应一条输入记录，横向比较参考与研究两组的门控和最终标签。

![终端输出](media/linux-research-zh-CN-read-single.png)

*终端输出*

<a id="research-edit"></a>

### 将项目副本中 IncFIB 的阈值改为 0.50

```bash
sed -i 's/IncFIB\t0.43$/IncFIB\t0.50/' thresholds.tsv  # 将项目副本中 IncFIB 的阈值改为 0.50。
```

这条命令修改 study.toml 所用阈值表中的 IncFIB 行。

![终端输出](media/linux-research-zh-CN-edit-single.png)

*终端输出*

<a id="research-table-after"></a>

### 核对保存后的 IncFIB 阈值

```bash
grep -w IncFIB thresholds.tsv  # 核对保存后的 IncFIB 阈值。
```

先将已保存的 IncFIB 数值与调节前的表对照，再运行批处理。

![终端输出](media/linux-research-zh-CN-table-after-single.png)

*终端输出*

<a id="research-batch"></a>

### 将同一份项目配置用于独立的 FASTA 和 gzip 压缩 FASTQ 文件

```bash
incfinder research --config study.toml  # 将同一份项目配置用于独立的 FASTA 和 gzip 压缩 FASTQ 文件。
```

项目配置指定两份输入和共用阈值表，摘要逐项列出输入与对应结果目录。

![首个满屏](media/linux-research-zh-CN-batch-first.png)

*首个满屏*

![关键信息](media/linux-research-zh-CN-batch-key.png)

*关键信息*

![运行结束](media/linux-research-zh-CN-batch-end.png)

*运行结束*

<a id="research-after-batch"></a>

### 查看两个输入文件各自的默认结果与研究结果目录

```bash
tree -L 3 project-results  # 查看两个输入文件各自的默认结果与研究结果目录。
```

file-0001 和 file-0002 各自包含参考结果与研究对照。

![终端输出](media/linux-research-zh-CN-after-batch-single.png)

*终端输出*

<a id="research-effective"></a>

### 读取 IncFIB 在默认侧和研究侧实际使用的阈值

```bash
grep -w IncFIB project-results/run-*/file-0001/research/thresholds.tsv  # 读取 IncFIB 在默认侧和研究侧实际使用的阈值。
```

本次运行目录中的阈值表记录了从项目配置实际采用的数值。

![终端输出](media/linux-research-zh-CN-effective-single.png)

*终端输出*

[原生 Linux 的 A/B 与研究对照实测，含运行编号、实际阈值和报告摘要](data/linux-candidate-runs.json)

<a id="device-measurements"></a>
## 每条路线的实测记录

| 路线 | 输入命令数 | 准备（秒） | 指定文件预测（秒） | 计量流量 | 首次报告所在目录 |
| --- | --- | --- | --- | --- | --- |
| [原生 Linux · 原生命令 · 全新设备](tutorial.zh-CN.md#linux-cli-fresh) | 12 | 17,715.4 | 255.1 | 27.27 GB (TLS) | `results/run-01` |
| [原生 Linux · 原生命令 · 复用已有组件](tutorial.zh-CN.md#linux-cli-reuse) | 6 | 89.3 | 196.9 | — | `results/run-01` |
| [原生 Linux · 集成脚本 · 全新设备](tutorial.zh-CN.md#linux-script-fresh) | 17 | 22,415.9 | 274.8 | ≥ 17.31 GB (TLS) / 1.07 GB （直连载荷） | `home/IncFinder/results/v0.5.0rc2/linux/run-20261126-214813-cd50d4e7b037` |
| [原生 Linux · 集成脚本 · 复用已有组件](tutorial.zh-CN.md#linux-script-reuse) | 9 | 235.6 | 147.1 | — | `home/IncFinder/results/v0.5.0rc2/linux/run-20261126-143639-73be083b7df8` |
| [Docker · 原生命令 · 全新设备](tutorial.zh-CN.md#docker-cli-fresh) | 12 | 11,954.6 | 546.7 | ≥ 29.10 GB (RX) | `results/run-01` |
| [Docker · 原生命令 · 复用已有组件](tutorial.zh-CN.md#docker-cli-reuse) | 9 | 1.6 | 259.0 | — | `results/run-01` |
| [Docker · 集成脚本 · 全新设备](tutorial.zh-CN.md#docker-script-fresh) | 12 | 12,847.8 | 519.7 | ≥ 29.09 GB (RX) | `home/IncFinder/results/v0.5.0rc2/docker/run-20261126-194031-3df9c306f4d6` |
| [Docker · 集成脚本 · 复用已有组件](tutorial.zh-CN.md#docker-script-reuse) | 8 | 332.3 | 237.1 | — | `results/run-20261126-144225-bc33d739ae8b` |

每行沿同一次安装追溯到指定文件的合格报告。命令数包含重试及查看结果的命令。报告路径相对于该会话的工作目录。TLS 统计已计量的官方连接所接收的加密字节，RX 统计独立引擎网卡的接收量。

<details markdown="1"><summary>展开全部会话、命令数和传输计量</summary>

| 路线 | 回执 | 成功 / 输入命令数 | 准备（秒） | 预测（秒） | 有字节计数的 HTTP 传输 | 独立引擎接收字节 |
| --- | --- | --- | --- | --- | --- | --- |
| 原生 Linux · 原生命令 · 全新设备 | `linux-cli-fresh-en` | 4/5 | 135.369 | — | 815592 B | — |
| 原生 Linux · 原生命令 · 全新设备 | `linux-cli-fresh-continue2` | 5/7 | 17580.067 | 255.12 | — | — |
| 原生 Linux · 原生命令 · 复用已有组件 | `linux-cli-reuse-r2` | 6/6 | 89.289 | 196.95 | — | — |
| 原生 Linux · 集成脚本 · 全新设备 | `linux-script-fresh-en2` | 9/17 | 22415.875 | 274.817 | 1521749 B | — |
| 原生 Linux · 集成脚本 · 复用已有组件 | `linux-script-reuse-zh2` | 9/9 | 235.55 | 147.085 | 1521778 B | — |
| 原生 Linux · 集成脚本 · 复用已有组件 | `linux-script-reuse-en2` | 9/9 | 237.937 | 150.416 | 1521749 B | — |
| Docker · 原生命令 · 全新设备 | `docker-cli-fresh-en` | 3/4 | 189.328 | — | 815592 B | — |
| Docker · 原生命令 · 全新设备 | `docker-cli-fresh-en-v3` | 4/5 | 921.31 | — | 815592 B | — |
| Docker · 原生命令 · 全新设备 | `docker-cli-fresh-local-en` | 11/12 | 11954.65 | 546.716 | 817430 B | 29097130778 |
| Docker · 原生命令 · 复用已有组件 | `docker-cli-reuse-en-v2` | 9/9 | 1.594 | 259.005 | 1838 B | — |
| Docker · 集成脚本 · 全新设备 | `docker-script-fresh-zh2` | 5/6 | 24.438 | — | 1521778 B | — |
| Docker · 集成脚本 · 全新设备 | `docker-script-fresh-zh-v3` | 5/6 | 905.575 | — | 1521778 B | — |
| Docker · 集成脚本 · 全新设备 | `docker-script-fresh-local-zh` | 10/12 | 12847.756 | 519.717 | 1522132 B | 29087835341 |
| Docker · 集成脚本 · 复用已有组件 | `docker-script-reuse-zh-CN-v2` | 8/8 | 332.267 | 237.077 | 1569958 B | — |
| Docker · 集成脚本 · 复用已有组件 | `docker-script-reuse-en-v2` | 8/8 | 328.257 | 231.927 | 1569943 B | — |

</details>

实测每提交一行命令计一次，整行循环计一次。准备耗时汇总安装和校验命令，也计入 install 内的随包试跑。预测耗时单列随后对指定文件的运行。每行对应一次会话，逐条命令回执保留各次尝试和退出码。横线表示未取得该项流量或时间。

四条全新安装路线共用网络带宽。本机两套 Docker 引擎共用物理内存，依次运行预测。等待内存的时间在会话记录中单列。

TLS 数值覆盖实际接入计数器的发行附件和模型连接。Conda 依赖缺少单独的字节计数。复用会话若缺少网络计数，可从安装摘要核对实际复用的环境、镜像或模型。

≥ 表示有回执的流量下限。原生 Linux 脚本有一次传输缺少最终 TLS 计数。直连载荷单列续写到原下载文件、并经完整 SHA-256 校验的字节。Docker 合计采用断开前最后一次保存的网卡计数和原盘恢复后的计数。中断的指定文件预测保留了日志，退出时间缺失。表中预测秒数取自完整结束的运行。

原生 A 需指定输入、新输出目录并接受科研预览。启动器日常运行只需给出输入路径。复用时另需选定已安装的环境或镜像，以及模型目录或卷。启动器首次试跑在 RESULT_DIR 提示处给出报告；原生 A 直接写入 -o 指定的目录。

独立 Docker 引擎按专用网卡自建立以来的接收字节计量，包括协议开销和重试。会话回执另列离线基础镜像大小、校验后的模型大小、RF 实收载荷及单独计量的 TLS 流量。不同口径存在重叠，不能相加。

预测完成后，模型卷连同保留的下载缓存实际占用 原生命令 54.71 GB / 集成脚本 54.71 GB。镜像和报告另计。

[逐次会话](data/device-routes.json) · [逐条命令回执](data/device-steps.tsv)

<a id="route-results"></a>
## 读取并核对报告

公开样例两条记录依次为 889 和 901 bp。在 `ct` 下，第一条通过门控并得到 `IncFIA;IncFIB;IncFII`，第二条为 `Inc Unclassified`。

以下四份原件来自已标明运行编号的原生 A 参考样例。每次新运行均在命令显示的目录生成自己的四份报告。 [`inc_results.csv`](examples/reports/inc_results.csv) · [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) · [`probabilities.npz`](examples/reports/probabilities.npz) · [`run_summary.json`](examples/reports/run_summary.json)

命令图展示实测输出。为隐去机器标识，图中的工作目录、环境和模型路径可显示为 $WORK、$ENV_PREFIX、$MODEL_DIR 或 $HOME。退出码也覆盖下载或构建失败的命令。Linux 候选版图集使用实时终端录制。

[各命令耗时与退出码](data/device-steps.tsv) · [准备耗时、传输计数和预测耗时](data/device-routes.json) · [概率差异及报告摘要](data/device-runs.json)
