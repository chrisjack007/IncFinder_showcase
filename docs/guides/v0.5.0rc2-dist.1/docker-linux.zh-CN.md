# IncFinder v0.5.0rc2-dist.1 · Docker · Linux 宿主

[选择运行方式](README.zh-CN.md) · [English](docker-linux.en.md)

在 Linux 上启动 Docker，运行官方示例，再分析自己的 FASTA 或 FASTQ。发行版 `v0.5.0rc2-dist.1` 搭载 `0.5.0rc2` 引擎，使用 CPU。

**下载前**，用同一 Hugging Face 账号申请并确认能访问两个受限仓库。完整模型约 27.36 GB，模型所在磁盘建议预留 60 GB，另留软件包和便携运行环境的空间。请检查 Docker 引擎的数据盘及配额。发行包会准备预测所用的 Python 环境。首次准备需要网络，登录时只在官方提示中输入令牌。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [NTv3 基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [公开 RF 模型](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1)

下文 `$` 是 Bash 提示符。启动器菜单里的 `>` 等待输入数字。复制标有 Bash 的代码块；终端实录中的 `<…>` 表示你屏幕上的实际路径或运行 ID，粘贴路径时可包含空格。

宿主机需要 Bash、`curl`、`sha256sum` 和支持 `-Y verify` 的 OpenSSH 客户端（`ssh-keygen`）。若启动器显示 `Required tool missing / 需要安装或启用 ssh-keygen`，先通过系统软件源安装 OpenSSH 客户端，再重开启动器。共享服务器还需允许当前账号执行 `docker run`。若服务器提示仅允许其他容器工具，请选用允许 Docker 的主机，或使用本仓库的原生 Linux 教程。

## 1. 下载并核对启动器

在可写的空目录打开 Bash。执行下方命令，从固定发行标签下载 `incfinder-start-0.5.0rc2-dist.1-linux-amd64`，将它与该发行签名清单中的 SHA-256 比对。校验通过后，命令会赋予文件执行权限。如报错，修复连接或重新取得该附件并校验。 [直接下载启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) · [官方附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

```bash
launcher='incfinder-start-0.5.0rc2-dist.1-linux-amd64'
RELEASE_URL='https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
EXPECTED_SHA256='8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8'
(
  set -e
  curl \
    --fail \
    --location \
    --silent \
    --show-error \
    --output "$launcher" \
    "$RELEASE_URL"
  printf '%s\n' "$EXPECTED_SHA256  $launcher" |
    LC_ALL=C sha256sum --check -
  chmod u+x "$launcher"
)
```

```text
$ curl \
  --fail \
  --location \
  --silent \
  --show-error \
  --output "$launcher" \
  "$RELEASE_URL"
$ printf '%s\n' "$EXPECTED_SHA256  $launcher" |
    LC_ALL=C sha256sum --check -
incfinder-start-0.5.0rc2-dist.1-linux-amd64: OK
$ chmod u+x "$launcher"
$
```

启动支持 Linux x86-64 容器的 Docker 引擎，在同一个宿主终端检查服务端。须能看到服务端的操作系统和架构；连接被拒绝时，请让管理员提供可用的引擎或 Docker 上下文。

```bash
docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
```

```text
$ docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
linux/amd64
```

在当前目录启动程序。第一屏输入 `2` 选 Docker，看到主菜单后再选操作。

```bash
./incfinder-start-0.5.0rc2-dist.1-linux-amd64
```

```text
$ ./incfinder-start-0.5.0rc2-dist.1-linux-amd64
运行方式 / Runtime: [1] 本机 Native (default)   [2] Docker   [0] Exit 2

IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
>
```

## 2. 确定模型和结果位置

**第一次使用且没有完整模型**：沿用默认配置，直接进入第 3 步，在主菜单选 `2`。启动器会下载运行包、准备便携环境，再将模型下载到默认缓存。菜单 `1 下载` 只预取运行包。

**指定结果位置（可选）**：`4 → 9` 输入自己的可写目录，按 Enter 保存。默认根目录为当前用户家目录下的 `IncFinder/results/v0.5.0rc2-dist.1/docker/`。每次运行会在下面新建一个目录。

```text
> 4
Default / 已保存默认设置: {
[省略中间输出]
1 正式模式 ct/0.5 · 2 统一自定义阈值 Uniform · 3 修改单类 Label · 4 导入 Import TSV · 5 导出 Export TSV
6 批大小 Batch · 7 线程 Threads · 8 并行 Jobs · 9 结果目录 Results · 10 官方模型目录 Models · 11 恢复默认 Reset · 12 对已有结果重新判读 Review
选择 / Choose: 9
值或路径 / Value or path: <RESULT_ROOT>
默认保存 / Save default [Enter], 仅下次 / next run [2]:
Saved / 已保存: <CONFIG_FILE>
```

**已有完整官方模型（可选）**：`4 → 10` 选择直接包含 `rf/` 和 `ntv3/` 的共同上一级目录。在“默认保存”提示处按 Enter。等待 SHA-256 核验和 `Saved / 已保存`，再回主菜单。

```text
> 4
Default / 已保存默认设置: {
[省略中间输出]
1 正式模式 ct/0.5 · 2 统一自定义阈值 Uniform · 3 修改单类 Label · 4 导入 Import TSV · 5 导出 Export TSV
6 批大小 Batch · 7 线程 Threads · 8 并行 Jobs · 9 结果目录 Results · 10 官方模型目录 Models · 11 恢复默认 Reset · 12 对已有结果重新判读 Review
选择 / Choose: 10
值或路径 / Value or path: <MODEL_ROOT>
默认保存 / Save default [Enter], 仅下次 / next run [2]:
Verifying official model SHA-256 / 正在核对模型摘要…
Saved / 已保存: <CONFIG_FILE>
```

Docker 默认在模型卷 `incfinder-rc2-model-store` 保存下载，在 `incfinder-start-rc2-auth` 卷保存官方登录。使用 `4 → 10` 时填宿主机模型路径，预测容器以只读方式挂载它。菜单 3 同样接收宿主机输入路径，结束后将结果导出到宿主机。

若出现 `Official model directory incomplete`，检查所选层级。需要从零下载时，在 `4 → 10` 的值提示输入 `default` 并按 Enter 保存，然后选菜单 `2`。

## 3. 运行官方示例，打开本次 CSV

若尚未登录，先在浏览器中登录 Hugging Face，分别打开权重和基础实现仓库，按页面要求提交访问申请。两个仓库都获准后，在账号设置中准备具备相应读取权限的令牌。主菜单选 `2` 后，如官方登录提示要求令牌，粘贴并按 Enter；输入时不会显示字符。已有有效登录时会直接继续。 [Hugging Face 令牌说明](https://huggingface.co/docs/hub/security-tokens)

主菜单选 `2`。首次联网准备时先核对 Hugging Face 访问权限，再取得独立 RF 发行的文件和固定修订的 NTv3 文件。保留窗口，直到看到下面的核验通过行。已验证的缓存可跳过下载。

下方下载片段来自同版 Docker 镜像的公开空缓存运行。复用完整模型时，屏幕会直接进入校验和试跑。

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 2
[省略中间输出]
27.36 GB official model files; allow 60 GB free / 首次模型准备建议预留 60 GB。
Request access / 官方授权: https://huggingface.co/InstaDeepAI/NTv3_650M_pre
Enter the token only in the official login prompt / 只在官方登录提示中输入令牌。
[省略中间输出]
RF 1/23: stage1.joblib
[省略中间输出]
RF 23/23: stage2.joblib.part-022
[省略中间输出]
RESULT_DIR	<DEMO_DIR>
CSV: <DEMO_DIR>/inc_results.csv
Excel: <DEMO_DIR>/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

`2/2` 表示这次的两条示例都与本平台的签名参考相符。启动器核对输入摘要、记录顺序、两层概率和缺失位置、门控、21 类判定及实际 CSV。示例使用 CPU、逐类阈值 `ct`、批大小 1、4 线程和 1 个 RF 作业。第二条 `Inc Unclassified` 是该示例的预期结果。

若出现 401 或 403，在官方页面检查当前账号对两个仓库的授权，按官方提示登录。TLS EOF 或连接重置时，检查运行进程的 HTTPS 出口；若失败行指出 `RF …/23`，检查 GitHub 发行附件连接。保留同一缓存，恢复后重新选择菜单 `2`。

### 现在打开第一份结果

主机上若暂时没有 `python3`，可用终端文本查看器打开本次 `inc_results.csv` 和同目录的 `run_summary.json`。下面的按列读取方法使用 Python 标准库。

从刚才的 `CSV:` 行复制完整路径。在同一台 Linux 宿主另开 Bash 窗口，粘贴下面的读取函数。它只需要 Python 3.6+ 标准库。函数定义成功后返回提示符。保留这个窗口，后面继续用它检查新的 CSV。

```bash
# 功能：读取本次 CSV 及同目录摘要；最多显示前十行，同时清点所有记录。
# 入参：1，本次 CSV 完整路径。
# 返回：0 表示成功；2 表示用法错误；读文件或行数检查失败返回非零。
# 示例: show_incfinder_csv "$csv_file"
show_incfinder_csv() {
  if [[ $# -ne 1 ]]; then
    printf '%s\n' 'Usage: show_incfinder_csv CSV_PATH' >&2
    return 2
  fi
  local csv_file="$1"
  python3 - "$csv_file" <<'PY'
import csv
import json
import sys
from itertools import islice
from pathlib import Path

csv_path = Path(sys.argv[1])
summary_path = csv_path.with_name("run_summary.json")
fields = ("row_index", "Header", "Result", "Scientific_status")
try:
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    expected_count: int = summary["input"]["record_count"]
    print(f"run_id={summary['run_id']}")
    print(f"record_count={expected_count}")
    print("\t".join(fields))
    count = 0
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        for row in islice(rows, 10):
            print("\t".join(row[field] for field in fields))
            count += 1
        count += sum(1 for _ in rows)
    if count != expected_count:
        raise ValueError(f"record_count={expected_count}, csv_rows={count}")
    print(f"csv_rows={count}")
except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
    sys.exit(f"{csv_path}: {error}")
PY
}
```

执行下面的命令，按提示粘贴刚复制的 CSV 路径。函数还读取同目录 `run_summary.json`，最多展示前十行，并清点整个 CSV。

```bash
read \
  -r \
  -p 'CSV: ' \
  csv_file
show_incfinder_csv "$csv_file"
```

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <DEMO_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<DEMO_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	test_frag_000000001	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
1	test_frag_000000002	Inc Unclassified	RESEARCH_PREVIEW
csv_rows=2
```

## 4. 菜单 3：先练习，再分析自己的文件

下载随附的练习 FASTQ。在 GitHub 文件页点 **Download raw file**，文件名保留 `own-reads.fastq`。将文件放在运行启动器的宿主机上；远程登录时，先将文件传到远程主机。回启动器主菜单选 `3`，粘贴完整路径并回车。输入提示内可以直接粘贴含空格的路径。 [own-reads.fastq](examples/own-reads.fastq)

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 3
FASTA / FASTQ 文件路径 / Input file: <PRACTICE_FASTQ>
[省略中间输出]
RESULT_DIR	<PRACTICE_DIR>
CSV: <PRACTICE_DIR>/inc_results.csv
Excel: <PRACTICE_DIR>/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

在读 CSV 的窗口再次执行刚才的读取命令，粘贴这次新打印的路径。先出现 `read-z`，后出现 `read-a`，与 FASTQ 的原始顺序一致。

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <PRACTICE_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<PRACTICE_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	read-z	Inc Unclassified	RESEARCH_PREVIEW
1	read-a	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
csv_rows=2
```

若提示找不到输入文件，在运行启动器的同一台电脑或服务器确认文件已解压为 FASTA/FASTQ，或以真实的 gzip 格式保存为 `.gz`，并重新粘贴该文件的完整路径。

**换成个人输入。** 在主菜单再选 `3`，将路径换成自己的 FASTA、FASTQ 或 gzip 压缩文件（扩展名 `.gz`）。下面用一份名为 `my reads.fastq.gz` 的两条练习记录演示这个动作。请按自己输入的实际 ID 和行数核对。

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 3
FASTA / FASTQ 文件路径 / Input file: <INPUT_DIR>/my reads.fastq.gz
[省略中间输出]
RESULT_DIR	<PERSONAL_DIR>
CSV: <PERSONAL_DIR>/inc_results.csv
Excel: <PERSONAL_DIR>/inc_predictions.xlsx
  personal-02  →  Inc Unclassified
  personal-01  →  IncFIA;IncFIB;IncFII
```

再从本次 `CSV:` 行取路径，在读取窗口运行同一组命令。

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <PERSONAL_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<PERSONAL_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	personal-02	Inc Unclassified	RESEARCH_PREVIEW
1	personal-01	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
csv_rows=2
```

检查 `record_count`、`csv_rows` 与输入条数一致，`row_index` 和 `Header` 保持输入顺序。记录这次的 `run_id` 和 CSV 完整路径；每个运行目录都使用相同的文件名。`Scientific_status=RESEARCH_PREVIEW` 表明这里报告科研预览结果。`2/2` 核验只适用于官方示例。下次使用时，打开同一启动器，选择运行方式后直接进菜单 `3`。
