# 下载并校验 IncFinder

[English](install.en.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

正式发布后任选 A 或 B。两种方式都在 Linux 的 Bash 中执行。准备好 curl、OpenSSH、SHA-256 工具、GNU tar 和 Python 3。任何报错或核对不符都应停在当前步。未签发的候选包请从私有验收指南开始。

返回块只摘录关键行。进度、字节数、签名指纹和绝对路径随下载而变。示例来自受控下载演练，正式版以你拿到的签名和摘要为准。

[A　官方下载助手](#auto) · [B　手动下载校验](#manual) · [仅安装 Conda 引擎](#channel)

**已经安装过**　回到原来的 `IncFinder/`，按[重连步骤](quickstart.zh-CN.md#resume)激活即可。已完成下载和解压的用户可[直接安装](quickstart.zh-CN.md#setup)。这里的 A 和 B 任选一条，看到校验失败就保留原件并停止。

<a id="auto"></a>

## A　官方下载助手

### 建立工作目录

在空闲位置运行。`mkdir` 新建目录，成功后 `cd` 进入。若重名，请换一个位置。

<!-- run:auto-enter -->

```bash
mkdir IncFinder && cd IncFinder
```

```text
成功时无回显。
```

下载前

```text
IncFinder/  （空目录）
```

### 下载助手

`--fail` 遇到 HTTP 错误就失败，`--location` 跟随跳转，`--progress-bar` 显示进度，`--output` 指定保存名。

<!-- run:helper -->

```bash
curl \
  --fail --location --progress-bar \
  --output prepare-release.sh \
  https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-linux.20/prepare-release.sh
```

```text
… 100.0%
```

### 确认助手未变

`echo` 给出本版摘要和文件名，`--check -` 从标准输入读取并核对。只有显示 `OK` 才能运行。

<!-- run:helper-check -->

```bash
echo '753c0d6631489964fdd75e95da3a22d7806d63ff43b4dad65e14593268771c81  prepare-release.sh' | sha256sum --check -
```

```text
prepare-release.sh: OK
```

### 下载、验签并解压

`bash` 运行已核对的助手。`--output` 指定新目录。助手检查签名者、清单签名、三个文件摘要和版本。

<!-- run:fetch -->

```bash
bash prepare-release.sh --output release
```

```text
Downloading incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
… 100.0%
Received … B
Good "incfinder-release" signature …
allowed_signers: OK
incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz: OK
release.json: OK
Release directory: …/IncFinder/release
```

下载后只列关键文件。

```text
IncFinder/
├── prepare-release.sh
└── release/
    ├── allowed_signers
    ├── SHA256SUMS
    ├── SHA256SUMS.sig
    ├── release.json
    ├── incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
    └── incfinder-0.5.0rc2.post21/
        ├── install.sh
        ├── tutorial.sh
        ├── tutorial.py
        └── docs/
```

[继续安装和配置](quickstart.zh-CN.md#setup)。

<a id="manual"></a>

## B　手动下载和校验

### 建立工作目录

在空闲位置运行。`mkdir` 新建目录，成功后 `cd` 进入。若重名，请换一个位置。

<!-- run:manual-enter -->

```bash
mkdir IncFinder && cd IncFinder
```

```text
成功时无回显。
```

下载前

```text
IncFinder/  （空目录）
```

### 单独存放未核验附件

新建并进入 `pending/`。所有检查通过后才会把它改名为 `release/`。

<!-- run:staging -->

```bash
mkdir pending && cd pending
```

```text
成功时无回显。
```

### 下载五件附件

`--fail-early` 和 `--fail` 遇到错误就停止。`--location` 跟随跳转，`--remote-name-all` 保留原名，`--progress-bar` 显示进度，`--write-out` 逐件打印字节数。

<!-- run:assets -->

```bash
curl --fail-early --fail --location --progress-bar \
  --remote-name-all \
  --write-out 'Received %{size_download} B\n' \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/allowed_signers \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/SHA256SUMS \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/SHA256SUMS.sig \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/release.json \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
```

```text
… 100.0%
Received … B
```

### 核对受信任的签名者

`--check -` 把下载的签名者文件与此版本预先登记的摘要比较。

<!-- run:signer -->

```bash
echo '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check -
```

```text
allowed_signers: OK
```

### 验证清单签名

`-Y verify` 验签，`-f` 选受信任名单，`-I` 和 `-n` 指定身份和命名空间，`-s` 选签名，`<` 读入清单。

<!-- run:signature -->

```bash
ssh-keygen -Y verify \
  -f allowed_signers \
  -I incfinder-release \
  -n incfinder-release \
  -s SHA256SUMS.sig < SHA256SUMS
```

```text
Good "incfinder-release" signature …
```

### 检查清单只有这三个文件

`cut` 提取文件名，`sort` 排序，`diff` 和预期三行比较。出现任何差异都要停止。

<!-- run:members -->

```bash
diff -u \
  <(printf '%s\n' allowed_signers incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz release.json) \
  <(cut -c 67- SHA256SUMS | LC_ALL=C sort)
```

```text
一致时无回显。
```

### 核对文件内容

`--strict` 拒绝格式错误的行，`--check` 按签名清单重算三个文件的摘要。

<!-- run:digests -->

```bash
sha256sum --strict --check SHA256SUMS
```

```text
allowed_signers: OK
incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz: OK
release.json: OK
```

### 确认标签和引擎

`json.tool` 展开元数据，`grep -E` 只显示顶层标签和版本。两项都必须与下面相同，行序和行末逗号可不同。

<!-- run:version -->

```bash
python3 -m json.tool release.json | grep -E '^    "(tag|version)":'
```

```text
    "tag": "v0.5.0rc2-linux.20",
    "version": "0.5.0rc2.post21"
```

### 确认两项完全一致

`diff` 检查前一步的两个值。`sed` 去掉行末逗号，`sort` 固定行序。若打印差异，请勿解压。

<!-- run:match -->

```bash
diff -u \
  <(printf '%s\n' '    "tag": "v0.5.0rc2-linux.20"' '    "version": "0.5.0rc2.post21"') \
  <(python3 -m json.tool release.json | grep -E '^    "(tag|version)":' | sed 's/,$//' | LC_ALL=C sort)
```

```text
一致时无回显。
```

### 解压到当前目录

三项 `OK` 且版本匹配后再解压。`-x` 解包，`-z` 解 gzip，`-f` 指定文件。

<!-- run:extract -->

```bash
tar -xzf incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
```

```text
成功时无回显。
```

### 回到工作根目录

`cd ..` 返回上级。`mv -T` 按目标名改名，`-n` 保留已有目标。若仍有 `pending/`，请停止并检查目录冲突。

<!-- run:finish -->

```bash
cd .. && mv -Tn pending release
```

```text
成功时无回显。
```

下载后只列关键文件。

```text
IncFinder/
└── release/
    ├── allowed_signers
    ├── SHA256SUMS
    ├── SHA256SUMS.sig
    ├── release.json
    ├── incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
    └── incfinder-0.5.0rc2.post21/
        ├── install.sh
        ├── tutorial.sh
        ├── tutorial.py
        └── docs/
```

[继续安装和配置](quickstart.zh-CN.md#setup)。

<a id="channel"></a>

## 仅安装 Conda 引擎

完整教程需上面的安装包。只需引擎时，用 `--name` 指定新环境，`--file` 指定公开的 Python 3.12 锁。

### 从固定版本渠道创建环境

Python 3.11 可换用[对应锁文件](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64-py311.lock)。

<!-- run:channel -->

```bash
conda create \
  --name incfinder-linux20 \
  --file https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock
```

```text
Executing transaction: done
```

参数参考  [curl](https://curl.se/docs/manpage.html#-progress-bar) · [OpenSSH](https://man.openbsd.org/ssh-keygen) · [Conda](https://docs.conda.io/projects/conda/en/stable/commands/create.html)
