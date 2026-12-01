<a id="first-run-with-docker-on-a-linux-host"></a>

# First run with Docker on a Linux host

[Choose another platform](README.md) · [简体中文](docker-linux.zh-CN.md)

Install **v0.5.0rc2-dist.1**, which includes engine **0.5.0rc2** and runs on CPU. You will run the two official FASTA records, analyze two practice FASTQ reads, and see the CSV and the Excel worksheet from each run in your terminal.

**Before the first model download**, sign in to Hugging Face, request access to both model repositories and wait for both approvals. Create a personal token with read access to the repositories. If the launcher asks you to sign in, enter the token at its official prompt in the same terminal. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk and network.** The models occupy about 27.36 GB. Allow at least 60 GB free on the model disk, plus space for the software and runtime. Check any personal storage quota. The first installation needs network access to GitHub release assets and Hugging Face. Also check the disk and storage limit used by your Docker engine.

Use Bash on a Linux x86-64 host with permission to run Linux/amd64 containers on its local Docker Engine. Start the engine before step 1. The host needs curl, GNU coreutils, sed, tar and an OpenSSH client with signature verification. [Install Docker Engine](https://docs.docker.com/engine/install/)

Your **home directory** belongs to your login account. Bash expands the system-set variable `$HOME` to that directory. Keep its default value. For example, user `lin` usually has `/home/lin`, so `"$HOME/IncFinder"` expands to `/home/lin/IncFinder`. Open Bash **in any directory on the host**. Paste the six Bash blocks in order in the same window. Continue after each success. The terminal excerpts show repeatable lines. Your account and run directories appear in the full output.

<a id="1-check-the-host"></a>

## 1. Check the host

In the host Bash window, check the architecture, required tools, Docker connection and available space. The loop sets `tool` to each tool name, such as `curl`. The command sets `engine` from the Docker server response and checks for `linux/amd64`.

```bash
(
  set -e
  uname -sm
  test "$(uname -sm)" = 'Linux x86_64'
  for tool in curl sha256sum ssh-keygen tar sed tee mktemp docker; do
    command -v "$tool" >/dev/null || { printf 'Missing tool: %s\n' "$tool"; exit 1; }
  done
  mkdir -p "$HOME/IncFinder"
  df -h "$HOME/IncFinder"
  engine=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')
  test "$engine" = 'linux/amd64'
  printf 'Engine: %s\n' "$engine"
  printf 'Linux x86-64: OK\n'
)
```

```text
$ uname -sm
Linux x86_64
$ printf 'Engine: %s\n' "$engine"
Engine: linux/amd64
$ printf 'Linux x86-64: OK\n'
Linux x86-64: OK
```

Look for `Linux x86-64: OK` and `Engine: linux/amd64`. Check the Available column in the disk report.

<a id="2-download-and-verify-the-launcher"></a>

## 2. Download and verify the launcher

In the same Bash window, download the Linux launcher to a temporary filename under your download directory. The command checks its published SHA-256 before making it executable and naming it `incfinder-start`. [Signed release launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64)

```bash
(
  set -e
  cd "$HOME/IncFinder"
  curl --fail --location --silent --show-error --retry 3 \
    --output incfinder-start.download \
    'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
  printf '%s  %s\n' \
    '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8' \
    'incfinder-start.download' | LC_ALL=C sha256sum --check -
  chmod u+x incfinder-start.download
  mv -- incfinder-start.download incfinder-start
)
```

```text
$ cd "$HOME/IncFinder"
$ printf '%s  %s\n' \
    '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8' \
    'incfinder-start.download' | LC_ALL=C sha256sum --check -
incfinder-start.download: OK
```

The checksum confirmation means the launcher matches the signed release. Continue after this line appears.

<a id="3-install-and-run-the-official-fasta"></a>

## 3. Install and run the official FASTA

Bash creates a fresh log, for example `official.Xy72kL`, under the download directory and saves its path in `demo_log`. Run this block in the same host terminal. The `--docker install` command prepares the signed portable image, checks the models and runs the official FASTA. Leave the window open until the command finishes.

```bash
demo_log=$(mktemp "$HOME/IncFinder/official.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" --docker install | tee "$demo_log"
)
```

```text
$ "$HOME/IncFinder/incfinder-start" --docker install | tee "$demo_log"
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

Look for `Official example verified: 2/2`. The launcher also prints a full CSV path and a full Excel path for this run.

<a id="4-view-this-runs-csv-and-excel"></a>

## 4. View this run’s CSV and Excel

In the same window, define a result viewer and run it on the official log. Bash supplies the log as `$1`, for example the value of `demo_log`. The function sets its local `csv` and `excel` variables from the paths the launcher printed. It reads the CSV on the host, then passes the workbook to the Python reader in the installed portable image. The image tag `incfinder-portable:0.5.0rc2-p1` identifies the image included in this signed distribution. The launcher creates a new run directory under `$HOME/IncFinder/results/v0.5.0rc2-dist.1/docker/` each time.

```bash
show_results() {
  local csv excel
  csv=$(sed -n 's/^CSV: //p' "$1")
  excel=$(sed -n 's/^Excel: //p' "$1")
  if [[ ! -s "$csv" || ! -s "$excel" ]]; then
    printf 'Missing CSV or Excel for this run.\n' >&2
    return 1
  fi
  printf 'CSV: %s\nExcel: %s\n' "$csv" "$excel"
  cat -- "$csv"
  docker run --rm -i --network none \
    --entrypoint /opt/conda/envs/IncFinder_Test1/bin/python \
    incfinder-portable:0.5.0rc2-p1 -c '
import io, sys
from openpyxl import load_workbook
book = load_workbook(io.BytesIO(sys.stdin.buffer.read()), read_only=True)
print("Excel / Inc_result")
for row in book["Inc_result"].iter_rows(min_col=2, max_col=3, values_only=True):
    print(*row, sep="  ")
book.close()
' < "$excel"
}
show_results "$demo_log"
```

```text
$ show_results "$demo_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
test_frag_000000001  IncFIA;IncFIB;IncFII
test_frag_000000002  Inc Unclassified
```

Find both official records in the CSV, then again below `Excel / Inc_result`. The first is `test_frag_000000001` and the second is `test_frag_000000002`. The two paths printed above the data identify the files you just generated.

<a id="5-download-and-verify-the-practice-fastq"></a>

## 5. Download and verify the practice FASTQ

In the same Bash window, download the two-record practice file to `"$HOME/IncFinder/own-reads.fastq"` and check its SHA-256. [Practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

```bash
(
  set -e
  curl --fail --location --silent --show-error --retry 3 \
    --output "$HOME/IncFinder/own-reads.fastq" \
    'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
  cd "$HOME/IncFinder"
  printf '%s  %s\n' \
    'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41' \
    'own-reads.fastq' | LC_ALL=C sha256sum --check -
)
```

```text
$ cd "$HOME/IncFinder"
$ printf '%s  %s\n' \
    'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41' \
    'own-reads.fastq' | LC_ALL=C sha256sum --check -
own-reads.fastq: OK
```

The checksum confirmation identifies the exact practice FASTQ used below. Leave it in the download directory.

<a id="6-analyze-the-practice-file-and-view-its-results"></a>

## 6. Analyze the practice file and view its results

Bash sets `practice_log` to a new log in your download directory. Run the block in the same host terminal. It analyzes the file from step 5 and passes this second log to the same viewer.

```bash
practice_log=$(mktemp "$HOME/IncFinder/practice.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" --docker run \
    "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
) && show_results "$practice_log"
```

```text
$ show_results "$practice_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
read-z  Inc Unclassified
read-a  IncFIA;IncFIB;IncFII
```

Both views should show `read-z` first and `read-a` second, matching the FASTQ. The displayed paths now point to the practice run. The CSV’s `Scientific_status` field reads `RESEARCH_PREVIEW`.

<a id="reopen-a-workbook-or-change-settings"></a>

## Reopen a workbook or change settings

On a Linux desktop with a spreadsheet application, open the practice workbook with `xdg-open "$(sed -n 's/^Excel: //p' "$practice_log")"`. Use `"$demo_log"` in the same command for the official workbook. The terminal viewer in step 4 also works without a desktop application.

For a later run, start `"$HOME/IncFinder/incfinder-start" --docker` in the same window. Menu 3 accepts your own FASTA, FASTQ or gzip file. Menu 4 changes settings such as the results directory or the default `ct` thresholds.

If a checksum fails, repeat that download. For HTTP 401 or 403 during model setup, check access to both repositories and the read permission on your token, then repeat step 3. If Docker is unavailable, start the local Linux container engine and repeat step 1. If a result path is missing, read the error from the preceding run. Repeat the failed block before opening its outputs. [Result fields](../../../README.md#sample-results)
