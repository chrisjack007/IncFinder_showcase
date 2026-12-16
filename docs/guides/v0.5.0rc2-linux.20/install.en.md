# Download and verify IncFinder

[简体中文](install.zh-CN.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

After publication choose A or B in Bash on Linux. Use curl, OpenSSH, SHA-256 tools, GNU tar and Python 3. Stop on any error or mismatch. For an unsigned candidate start with the private acceptance guide.

Response blocks show selected lines from a controlled download rehearsal. Progress, sizes, fingerprints and paths vary. Check the signature and digests of the actual release.

[A　Official helper](#auto) · [B　Manual verification](#manual) · [Conda engine only](#channel)

**Already installed?** Return to the original `IncFinder/` and [activate it](quickstart.en.md#resume). If you already verified and extracted the archive, [start installation](quickstart.en.md#setup). Choose either A or B below. On any check failure, keep the original files and stop.

<a id="auto"></a>

## A　Official helper

### Create the workspace

Use a new parent directory. `mkdir` creates the folder and `cd` enters it only on success. Choose another parent if occupied.

<!-- run:auto-enter -->

```bash
mkdir IncFinder && cd IncFinder
```

```text
No output on success.
```

Before download

```text
IncFinder/  (empty)
```

### Get the helper

`--fail` stops on HTTP errors. `--location` follows redirects. `--progress-bar` shows progress and `--output` names the file.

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

### Check the helper

`echo` supplies the pinned digest and name. `--check -` reads them from standard input. Run only after `OK`.

<!-- run:helper-check -->

```bash
echo '753c0d6631489964fdd75e95da3a22d7806d63ff43b4dad65e14593268771c81  prepare-release.sh' | sha256sum --check -
```

```text
prepare-release.sh: OK
```

### Download, verify and extract

`bash` runs the verified helper. `--output` names a new directory. It checks the signer, signature, three digests and version.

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

Key files after download.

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

[Continue to setup](quickstart.en.md#setup).

<a id="manual"></a>

## B　Manual download and verification

### Create the workspace

Use a new parent directory. `mkdir` creates the folder and `cd` enters it only on success. Choose another parent if occupied.

<!-- run:manual-enter -->

```bash
mkdir IncFinder && cd IncFinder
```

```text
No output on success.
```

Before download

```text
IncFinder/  (empty)
```

### Keep unverified files separate

Create and enter `pending/`. Rename it only after all checks pass.

<!-- run:staging -->

```bash
mkdir pending && cd pending
```

```text
No output on success.
```

### Fetch all five files

`--fail-early` and `--fail` stop on errors. `--location` follows redirects. `--remote-name-all` keeps original names. `--progress-bar` shows progress and `--write-out` reports bytes per file.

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

### Check the pinned signer

`--check -` compares the signer file against the pinned digest.

<!-- run:signer -->

```bash
echo '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check -
```

```text
allowed_signers: OK
```

### Verify the checksum list

`-Y verify` verifies a signature. `-f` sets the signer file, `-I` and `-n` the identity and namespace, `-s` the signature and `<` the signed input.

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

### Check the three expected names

`cut` extracts names. `sort` orders them and `diff` compares against the three expected lines. Stop on any difference.

<!-- run:members -->

```bash
diff -u \
  <(printf '%s\n' allowed_signers incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz release.json) \
  <(cut -c 67- SHA256SUMS | LC_ALL=C sort)
```

```text
No output when identical.
```

### Verify file contents

`--strict` rejects malformed lines. `--check` hashes all three files against the signed list.

<!-- run:digests -->

```bash
sha256sum --strict --check SHA256SUMS
```

```text
allowed_signers: OK
incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz: OK
release.json: OK
```

### Check tag and version

`json.tool` formats metadata and `grep -E` keeps the top-level tag and version. Both values must match below. Order and trailing commas may vary.

<!-- run:version -->

```bash
python3 -m json.tool release.json | grep -E '^    "(tag|version)":'
```

```text
    "tag": "v0.5.0rc2-linux.20",
    "version": "0.5.0rc2.post21"
```

### Require an exact match

`diff` compares the two values. `sed` removes trailing commas and `sort` fixes their order. Stop on any difference.

<!-- run:match -->

```bash
diff -u \
  <(printf '%s\n' '    "tag": "v0.5.0rc2-linux.20"' '    "version": "0.5.0rc2.post21"') \
  <(python3 -m json.tool release.json | grep -E '^    "(tag|version)":' | sed 's/,$//' | LC_ALL=C sort)
```

```text
No output when identical.
```

### Extract here

Proceed after three `OK` lines and a version match. `-x` extracts, `-z` handles gzip, `-f` specifies the file.

<!-- run:extract -->

```bash
tar -xzf incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz
```

```text
No output on success.
```

### Return to the workspace

`cd ..` returns to the parent. `mv -T` treats the destination as a name and `-n` preserves existing paths. Stop if `pending/` remains.

<!-- run:finish -->

```bash
cd .. && mv -Tn pending release
```

```text
No output on success.
```

Key files after download.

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

[Continue to setup](quickstart.en.md#setup).

<a id="channel"></a>

## Conda engine only

The full tutorial needs the archive. For just the engine, `--name` specifies a new environment and `--file` selects the public Python 3.12 lock.

### Create a versioned environment

For Python 3.11 use the [matching lock](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64-py311.lock).

<!-- run:channel -->

```bash
conda create \
  --name incfinder-linux20 \
  --file https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock
```

```text
Executing transaction: done
```

Reference documentation  [curl](https://curl.se/docs/manpage.html#-progress-bar) · [OpenSSH](https://man.openbsd.org/ssh-keygen) · [Conda](https://docs.conda.io/projects/conda/en/stable/commands/create.html)
