# 安装原版 IncFinder 0.5.0rc2

这里保留**原版 rc2** 的手动安装命令，按当时的环境配置复现。 [版本索引](../README.zh-CN.md) · [原始快照](https://github.com/chrisjack007/IncFinder_showcase/blob/464cdfa1824345e441b9709f68e61c7a564199b4/README.zh-CN.md#release-history)

<a id="release-history"></a>
<a id="手动安装与运行"></a>

## 历史版本与复现资料

[原版 rc2 图文指南](https://chrisjack007.github.io/IncFinder_showcase/docs/rc2/guide.zh-CN.html) · [旧版启动器源码](https://github.com/chrisjack007/IncFinder_showcase/blob/464cdfa1824345e441b9709f68e61c7a564199b4/candidates/README.md)

**原版 rc2 手动安装与签名发行包。** 有自管 Conda 环境的用户可使用原版 rc2 脚本或分平台安装命令。[原版 rc2 发行页](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)

按平台选一行，依次找到签名安装包、该终端可复制的命令和同平台实录。请从可写工作目录开始，在同一终端按顺序执行。各平台都用包内两条序列核对结果。

| 平台 | 原 rc2 安装包 | 可复制命令 | 使用视频 · WebM |
| --- | --- | --- | --- |
| Windows x64 | [Windows ZIP](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-win-64.zip) | [PowerShell](#windows) | [Windows 实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/windows.webm) |
| 原生 Linux x64 | [Linux TAR.GZ](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-linux-64.tar.gz) | [Bash](#linux) | [原生 Linux 实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/linux.webm) |
| Docker linux/amd64 | [Linux TAR.GZ](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-linux-64.tar.gz) | [Docker Desktop / PowerShell](#docker) | [Docker 实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/docker.webm) |

四段视频回放各平台实际执行的命令和终端输出，配中英字幕。演示复用已校验的模型目录，耗时等待已剪短。[下载视频文件](https://github.com/chrisjack007/IncFinder_showcase/tree/464cdfa1824345e441b9709f68e61c7a564199b4/docs/media/rc2/)

另有解压运行的 **portable.1** 发行包。该版 Docker 的单行溯源需要重新挂载原始输入，发行页附有对应命令。[便携版下载和 Docker 溯源说明](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-portable.1)

<a id="rc2-workflow"></a>

### 从下载到查看结果

```mermaid
flowchart LR
  A["选择平台并下载 rc2"] --> B["验证签名和 SHA-256"]
  B --> C["安装软件"]
  C --> D["首次授权并配置模型"]
  D --> E["检查环境和模型"]
  E --> F["输入 FASTA 或 FASTQ"]
  F --> G["查看 CSV、Excel 或概率"]
  G --> H["用 lineage 追溯一行"]
```

### 安装前准备

原生安装使用已初始化 Conda 的终端，并准备 curl、tar 和支持 `-Y verify` 的 OpenSSH `ssh-keygen`。Windows 使用 `curl.exe` 和 `Expand-Archive`。Docker Desktop 选择 Linux 容器引擎。首次安装使用新环境 `IncFinder_Test1`，已有经核验的 rc2 环境可激活后从模型配置开始。[Miniforge](https://github.com/conda-forge/miniforge)

首次准备模型前，先在 Hugging Face 官方模型页取得访问权限。安装器从本次 GitHub 发行获取两层 RF，从 Hugging Face 获取固定修订的编码器文件。模型合计约 **27.36 GB**，建议模型所在文件系统至少有 **60 GB 可用空间**，另为软件环境、结果或 Docker 镜像留出空间。模型准备好后可离线分析。登录时在交互提示中输入自己的令牌。[NTv3 650M](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [固定修订的模型实现](https://huggingface.co/InstaDeepAI/ntv3_base_model/tree/27682ed2f537a4c4fcc356b6b8201e7dfceca602)

下方命令固定发行公钥文件的 SHA-256，先验证 `SHA256SUMS` 的分离签名，再核对所选安装包。成功时会看到签名者 `incfinder-release`、ED25519 公钥指纹 `SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY`，以及所选安装包的 `OK`。[登记的发行公钥](https://github.com/chrisjack007/IncFinder_showcase/blob/046307df31d02dd5e66986f73f22bcad0b58eab7/licenses/incfinder-release-allowed-signers)

### Windows

<details>
<summary>Windows 手动安装、检查与预测命令</summary>

在 Windows x64 上打开可激活 Conda 环境的 PowerShell。 [观看本平台实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/windows.webm)

**1. 下载、验签和解压**

<details>
<summary>展开可复制的下载命令</summary>

```powershell
$ErrorActionPreference = 'Stop'
$work = Join-Path $PWD ('incfinder-rc2-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work | Out-Null
Set-Location -LiteralPath $work
$archive = 'incfinder-0.5.0rc2-win-64.zip'
$release = 'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2'
foreach ($name in @($archive, 'SHA256SUMS', 'SHA256SUMS.sig', 'allowed_signers')) {
    curl.exe --fail --location --silent --show-error --connect-timeout 15 --max-time 120 --retry 2 --output $name "$release/$name"
    if ($LASTEXITCODE) { throw "Download failed for $name" }
}
$keyHash = '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath allowed_signers).Hash -ne $keyHash) { throw "Unexpected release signing key" }
cmd.exe /d /c "ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS"
if ($LASTEXITCODE) { throw 'Release signature verification failed' }
$record = @(Get-Content -LiteralPath SHA256SUMS | Where-Object { ($_ -split '\s+', 2)[1] -ceq $archive })
if ($record.Count -ne 1 -or (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash -ne ($record[0] -split '\s+', 2)[0]) { throw "SHA-256 mismatch for $archive" }
Write-Output "$archive OK"
Expand-Archive -LiteralPath $archive -DestinationPath .
Set-Location -LiteralPath incfinder-0.5.0rc2
```

</details>

**2. 在 Conda 环境中安装 IncFinder**

```powershell
conda create --override-channels -c conda-forge -n IncFinder_Test1 --file environments/win-64.lock
if ($LASTEXITCODE) { throw 'Environment creation failed' }
conda activate IncFinder_Test1
if (-not $env:CONDA_PREFIX -or (Split-Path -Leaf $env:CONDA_PREFIX) -ine 'IncFinder_Test1') { throw 'Activate IncFinder_Test1 first' }
conda install --offline --override-channels -c conda-forge ./dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda
if ($LASTEXITCODE) { throw 'IncFinder installation failed' }
```

**3. 配置模型与结果目录**

默认模型目录为解压目录下的 `models`。若复用已有模型，在执行本段前将 `INCFINDER_MODEL_DIR` 设为已校验目录。每次会话都会创建新的结果目录。

```powershell
$Models = if ($env:INCFINDER_MODEL_DIR) { $env:INCFINDER_MODEL_DIR } else { Join-Path $PWD 'models' }
$Runs = Join-Path $HOME ('incfinder-results/run-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $Runs -Force | Out-Null
```

首次安装模型时，取得官方授权后执行下列命令。复用已校验缓存时可直接进入检查步骤。

```powershell
hf auth login
incfinder models install --model-dir "$Models" --download-rf --download-ntv3
```

**4. 检查软件与模型**

`version` 应显示 `incfinder 0.5.0rc2`。`doctor` 检查依赖、软件资源和模型文件大小。`models verify` 读取完整模型并核对 SHA-256。两项都应输出 `PASS`，完整 JSON 报告保存在结果目录。

```powershell
incfinder version
incfinder doctor --model-dir "$Models" > "$Runs/doctor.json"
(Get-Content -Raw "$Runs/doctor.json" | ConvertFrom-Json).status
incfinder models verify --model-dir "$Models" > "$Runs/verify.json"
(Get-Content -Raw "$Runs/verify.json" | ConvertFrom-Json).status
```

**5. 运行 FASTA 和 FASTQ 示例**

第一条使用默认 `ct` 阈值，第二条使用 `u05`，分别写入新目录。`--allow-encoder-drift` 表示接受原始序列编码在不同平台可能出现的差异，运行摘要中的科学等价状态记为 `NOT_ESTABLISHED`。

```powershell
incfinder predict examples/sample.fasta --model-dir "$Models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output "$Runs/fasta-ct" > "$Runs/fasta-ct.json"
incfinder predict examples/sample.fastq --model-dir "$Models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output "$Runs/fastq-u05" > "$Runs/fastq-u05.json"
```

<details>
<summary>补齐每种格式的两种阈值模式（可选）</summary>

```powershell
incfinder predict examples/sample.fasta --model-dir "$Models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output "$Runs/fasta-u05" > "$Runs/fasta-u05.json"
incfinder predict examples/sample.fastq --model-dir "$Models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output "$Runs/fastq-ct" > "$Runs/fastq-ct.json"
```

</details>

**6. 打开分型结果并追溯第 0 行**

```powershell
Import-Csv "$Runs/fasta-ct/inc_results.csv" | Format-Table row_index,Header,Result,gate_pass,internal_status -AutoSize
incfinder lineage "$Runs/fasta-ct" --row 0 > "$Runs/lineage.json"
(Get-Content -Raw "$Runs/lineage.json" | ConvertFrom-Json).row | Select-Object internal_status,gate_pass,called_labels | Format-List
```

打开结果目录下的 `fasta-ct/inc_predictions.xlsx`，即可在 Excel 中查看这两条记录。[对照示例结果](#sample-results)

</details>

### Linux

<details>
<summary>Linux 手动安装、检查与预测命令</summary>

在原生 x86-64 Linux 上打开可激活 Conda 环境的 Bash。 [观看本平台实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/linux.webm)

**1. 下载、验签和解压**

<details>
<summary>展开可复制的下载命令</summary>

```bash
set -e -o pipefail
work=$(mktemp -d "$PWD/incfinder-rc2.XXXXXXXX")
cd "$work"
archive=incfinder-0.5.0rc2-linux-64.tar.gz
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2
for name in "$archive" SHA256SUMS SHA256SUMS.sig allowed_signers; do
    curl --fail --location --silent --show-error --connect-timeout 15 --max-time 120 --retry 2 --output "$name" "$release/$name"
done
printf '%s  %s\n' 25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b allowed_signers | sha256sum --check -
ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
awk -v name="$archive" '$2 == name {print}' SHA256SUMS > selected.sha256
test "$(wc -l < selected.sha256)" -eq 1
sha256sum --check selected.sha256
tar -xzf "$archive"
cd incfinder-0.5.0rc2
```

</details>

**2. 在 Conda 环境中安装 IncFinder**

```bash
set -e -o pipefail
conda create --override-channels -c conda-forge -n IncFinder_Test1 --file environments/linux-64.lock
conda activate IncFinder_Test1
conda install --offline --override-channels -c conda-forge ./dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda
```

**3. 配置模型与结果目录**

默认模型目录为解压目录下的 `models`。若复用已有模型，在执行本段前将 `INCFINDER_MODEL_DIR` 设为已校验目录。每次会话都会创建新的结果目录。

```bash
models="${INCFINDER_MODEL_DIR:-$PWD/models}"
mkdir -p "$HOME/incfinder-results"
runs=$(mktemp -d "$HOME/incfinder-results/run.XXXXXXXX")
```

首次安装模型时，取得官方授权后执行下列命令。复用已校验缓存时可直接进入检查步骤。

```bash
hf auth login
incfinder models install --model-dir "$models" --download-rf --download-ntv3
```

**4. 检查软件与模型**

`version` 应显示 `incfinder 0.5.0rc2`。`doctor` 检查依赖、软件资源和模型文件大小。`models verify` 读取完整模型并核对 SHA-256。两项都应输出 `PASS`，完整 JSON 报告保存在结果目录。

```bash
incfinder version
incfinder doctor --model-dir "$models" > "$runs/doctor.json"
python -c 'import json, sys; print(json.load(open(sys.argv[1]))["status"])' "$runs/doctor.json"
incfinder models verify --model-dir "$models" > "$runs/verify.json"
python -c 'import json, sys; print(json.load(open(sys.argv[1]))["status"])' "$runs/verify.json"
```

**5. 运行 FASTA 和 FASTQ 示例**

第一条使用默认 `ct` 阈值，第二条使用 `u05`，分别写入新目录。`--allow-encoder-drift` 表示接受原始序列编码在不同平台可能出现的差异，运行摘要中的科学等价状态记为 `NOT_ESTABLISHED`。

```bash
incfinder predict examples/sample.fasta --model-dir "$models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output "$runs/fasta-ct" > "$runs/fasta-ct.json"
incfinder predict examples/sample.fastq --model-dir "$models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output "$runs/fastq-u05" > "$runs/fastq-u05.json"
```

<details>
<summary>补齐每种格式的两种阈值模式（可选）</summary>

```bash
incfinder predict examples/sample.fasta --model-dir "$models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output "$runs/fasta-u05" > "$runs/fasta-u05.json"
incfinder predict examples/sample.fastq --model-dir "$models" --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output "$runs/fastq-ct" > "$runs/fastq-ct.json"
```

</details>

**6. 打开分型结果并追溯第 0 行**

```bash
head -n 3 "$runs/fasta-ct/inc_results.csv"
incfinder lineage "$runs/fasta-ct" --row 0 > "$runs/lineage.json"
python -c 'import json, sys; r=json.load(open(sys.argv[1]))["row"]; print(r["internal_status"], r["gate_pass"], r["called_labels"])' "$runs/lineage.json"
```

打开结果目录下的 `fasta-ct/inc_predictions.xlsx`，即可在 Excel 中查看这两条记录。[对照示例结果](#sample-results)

</details>

### Docker

<details>
<summary>Docker 手动安装、检查与预测命令</summary>

以下命令在 Windows 宿主的 PowerShell 中执行，Docker Desktop 使用 Linux 容器引擎。镜像自带 Conda 环境，构建目录取自已签名的 Linux 安装包。 [观看本平台实录](https://chrisjack007.github.io/IncFinder_showcase/docs/media/rc2/docker.webm)

**1. 下载、验签和解压**

<details>
<summary>展开可复制的下载命令</summary>

```powershell
$ErrorActionPreference = 'Stop'
$work = Join-Path $PWD ('incfinder-rc2-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work | Out-Null
Set-Location -LiteralPath $work
$archive = 'incfinder-0.5.0rc2-linux-64.tar.gz'
$release = 'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2'
foreach ($name in @($archive, 'SHA256SUMS', 'SHA256SUMS.sig', 'allowed_signers')) {
    curl.exe --fail --location --silent --show-error --connect-timeout 15 --max-time 120 --retry 2 --output $name "$release/$name"
    if ($LASTEXITCODE) { throw "Download failed for $name" }
}
$keyHash = '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b'
if ((Get-FileHash -Algorithm SHA256 -LiteralPath allowed_signers).Hash -ne $keyHash) { throw "Unexpected release signing key" }
cmd.exe /d /c "ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS"
if ($LASTEXITCODE) { throw 'Release signature verification failed' }
$record = @(Get-Content -LiteralPath SHA256SUMS | Where-Object { ($_ -split '\s+', 2)[1] -ceq $archive })
if ($record.Count -ne 1 -or (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash -ne ($record[0] -split '\s+', 2)[0]) { throw "SHA-256 mismatch for $archive" }
Write-Output "$archive OK"
tar.exe -xzf $archive
if ($LASTEXITCODE) { throw 'Archive extraction failed' }
Set-Location -LiteralPath incfinder-0.5.0rc2
```

</details>

**2. 用签名包构建镜像**

```powershell
$Image = 'incfinder-guide:0.5.0rc2'
docker build --platform linux/amd64 -t $Image .
if ($LASTEXITCODE) { throw 'Docker image build failed' }
```

**3. 配置模型、输入与输出挂载**

首次安装使用 Linux 数据卷，同时容纳 `/store/models` 和同级暂存目录。登录和模型安装在同一个临时容器内完成。后续推理只读挂载模型卷。

```powershell
$ModelVolume = 'incfinder-rc2-model-store'
docker volume create $ModelVolume
if ($LASTEXITCODE) { throw 'Could not create the model volume' }
docker run --rm -it --mount "type=volume,source=$ModelVolume,target=/store" -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0 --entrypoint conda $Image run --no-capture-output -n IncFinder_Test1 bash -c "hf auth login && incfinder models install --model-dir /store/models --download-rf --download-ntv3"
if ($LASTEXITCODE) { throw 'Model installation failed' }
$ModelMount = "type=volume,source=$ModelVolume,target=/store,readonly"
```

宿主机已有校验过的模型时，可将 `INCFINDER_MODEL_DIR` 设为其绝对路径，并使用以下代码块。Docker 实录采用了此方式。

```powershell
$Models = (Resolve-Path -LiteralPath $env:INCFINDER_MODEL_DIR).Path
$ModelMount = "type=bind,source=$Models,target=/store/models,readonly"
```

示例输入只读挂载。每次会话新建一个 Linux 结果卷和一个宿主机结果目录。

```powershell
$Inputs = (Resolve-Path -LiteralPath 'examples').Path
$Volume = 'incfinder-rc2-results-' + [guid]::NewGuid().ToString('N').Substring(0,8)
$Runs = Join-Path $HOME ('incfinder-results/' + $Volume)
New-Item -ItemType Directory -Path $Runs -Force | Out-Null
docker volume create $Volume
if ($LASTEXITCODE) { throw 'Could not create the results volume' }
$Mounts = @('--rm','--network','none','--mount',$ModelMount,'--mount',"type=bind,source=$Inputs,target=/inputs,readonly",'--mount',"type=volume,source=$Volume,target=/results")
```

**4. 检查软件与模型**

`version` 应显示 `incfinder 0.5.0rc2`。`doctor` 检查依赖、软件资源和模型文件大小。`models verify` 读取完整模型并核对 SHA-256。两项都应输出 `PASS`，完整 JSON 报告保存在结果目录。

```powershell
docker run @Mounts $Image version
docker run @Mounts $Image doctor --model-dir /store/models > "$Runs/doctor.json"
(Get-Content -Raw "$Runs/doctor.json" | ConvertFrom-Json).status
docker run @Mounts $Image models verify --model-dir /store/models > "$Runs/verify.json"
(Get-Content -Raw "$Runs/verify.json" | ConvertFrom-Json).status
```

**5. 运行 FASTA 和 FASTQ 示例**

第一条使用默认 `ct` 阈值，第二条使用 `u05`，分别写入新目录。`--allow-encoder-drift` 表示接受原始序列编码在不同平台可能出现的差异，运行摘要中的科学等价状态记为 `NOT_ESTABLISHED`。

```powershell
docker run @Mounts $Image predict /inputs/sample.fasta --model-dir /store/models --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output /results/fasta-ct > "$Runs/fasta-ct.json"
docker run @Mounts $Image predict /inputs/sample.fastq --model-dir /store/models --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output /results/fastq-u05 > "$Runs/fastq-u05.json"
```

<details>
<summary>补齐每种格式的两种阈值模式（可选）</summary>

```powershell
docker run @Mounts $Image predict /inputs/sample.fasta --model-dir /store/models --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --threshold-mode u05 --output /results/fasta-u05 > "$Runs/fasta-u05.json"
docker run @Mounts $Image predict /inputs/sample.fastq --model-dir /store/models --device cpu --batch-size 1 --threads 4 --jobs 1 --allow-encoder-drift --output /results/fastq-ct > "$Runs/fastq-ct.json"
```

</details>

**6. 打开分型结果并追溯第 0 行**

先将卷中的结果取回宿主机。查询溯源时沿用容器内的原始输入路径 `/inputs`。复制完成后移除用于读取结果的临时容器。

```powershell
$reader = docker create --mount "type=volume,source=$Volume,target=/results,readonly" $Image version
if ($LASTEXITCODE -ne 0) { throw "Could not open the results volume" }
docker cp "${reader}:/results/." "$Runs"
if ($LASTEXITCODE -ne 0) { throw "Could not copy results" }
docker rm $reader | Out-Null
```

```powershell
Import-Csv "$Runs/fasta-ct/inc_results.csv" | Format-Table row_index,Header,Result,gate_pass,internal_status -AutoSize
docker run @Mounts $Image lineage /results/fasta-ct --row 0 > "$Runs/lineage.json"
(Get-Content -Raw "$Runs/lineage.json" | ConvertFrom-Json).row | Select-Object internal_status,gate_pass,called_labels | Format-List
```

打开结果目录下的 `fasta-ct/inc_predictions.xlsx`，即可在 Excel 中查看这两条记录。[对照示例结果](#sample-results)

在 Linux 宿主机上使用 Docker Engine 时，可参照标签版文档中用 Bash 挂载只读模型和输入的示例。[Docker / Bash](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/README.zh-CN.md)

</details>
