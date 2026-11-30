# First run on native Linux

[Choose another platform](README.md) · [简体中文](linux.zh-CN.md)

These instructions are for native x86-64 Linux. The recommended installer **v0.5.0rc2-dist.1** includes engine **0.5.0rc2** and uses the CPU. You will run the two records in the official FASTA example, analyze two practice FASTQ reads, and see the CSV produced by each run.

**Before your first model download**, sign in to Hugging Face and request access to both model repositories with the same account. Once both requests are approved, have a personal token with read access ready. If the installer prompts you to log in, enter the token at the official prompt in your Bash terminal and press Enter. The characters will be hidden. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk space and network.** The models occupy about 27.36 GB. Allow at least 60 GB on the model drive during setup, plus space for the software and runtime. On a shared server, check your personal quota as well. The first installation needs access to GitHub release assets and Hugging Face. The host needs Bash, curl, GNU coreutils, sed, tar and an OpenSSH client that supports signature verification. The launcher prepares the engine's Python environment.

Your **home directory** is the personal directory assigned to your Linux account. Bash expands `$HOME` to its system-provided location. Keep that setting. For example, the home of user `lin` is commonly `/home/lin`. The commands store downloads in `"$HOME/IncFinder"`, which would be `/home/lin/IncFinder` in this example. Open Bash in **any directory**. Paste the six Bash blocks into **the same terminal**, in order. Continue after each step succeeds. The terminal excerpts show the lines you can compare. Your session will also print the full paths for your own runs.

## 1. Prepare your terminal

In Bash, check the platform, available tools and free space. Bash assigns each required tool name, such as `curl`, to `tool` in turn. The block then creates your download directory.

```bash
(
  set -e
  uname -sm
  test "$(uname -sm)" = 'Linux x86_64'
  for tool in curl sha256sum ssh-keygen tar sed tee mktemp; do
    command -v "$tool" >/dev/null || { printf 'Missing tool: %s\n' "$tool"; exit 1; }
  done
  mkdir -p "$HOME/IncFinder"
  df -h "$HOME/IncFinder"
  printf 'Platform and tools are ready.\n'
)
```

```text
$ uname -sm
Linux x86_64
$ printf 'Platform and tools are ready.\n'
Platform and tools are ready.
```

Look for `Linux x86_64` followed by `Platform and tools are ready.` Check the available space in the `df` output and your quota on a shared machine.

## 2. Download and verify the launcher

In the same terminal, download the signed release’s Linux launcher into your download directory as `incfinder-start.download`. The commands compare its SHA-256 with the published value, make it executable and rename it to `incfinder-start`.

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

`incfinder-start.download: OK` confirms that the file matches the published launcher. You can now run it by its full path. [Release checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS) · [Linux launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64)

## 3. Install and run the official FASTA example

Run `install` in the same Bash session. The launcher sets up the software, checks the models and analyzes the bundled `sample.fasta`. Bash assigns `demo_log` the path of a fresh log, for example `/home/lin/IncFinder/official.a1B2c3`. `tee` displays and saves the standard output. Respond to any login prompt in this terminal.

```bash
demo_log=$(mktemp "$HOME/IncFinder/official.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
)
```

```text
$ "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct
```

Wait for `Official example verified: 2/2 · linux · CPU · ct`. It confirms that both `test_frag` records match the signed reference for this platform. Leave the terminal open during the first model download.

## 4. Read the results from this official run

The default results directory is `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"`, for example `/home/lin/IncFinder/results/v0.5.0rc2-dist.1/linux/`. The launcher creates a new subdirectory for each run. Paste the whole block into the same terminal to define and call `show_results`. Its first argument, `$1`, is the log you pass to it, here `demo_log`. The function fills its local variables `csv` and `excel` from this log’s `CSV:` and `Excel:` lines.

```bash
show_results() {
  local csv excel
  csv=$(sed -n 's/^CSV: //p' "$1")
  excel=$(sed -n 's/^Excel: //p' "$1")
  if [[ ! -s "$csv" || ! -s "$excel" ]]; then
    printf 'No readable CSV and Excel pair was found for this run.\n' >&2
    return 1
  fi
  printf 'CSV: %s\nExcel: %s\n' "$csv" "$excel"
  cat -- "$csv"
}
show_results "$demo_log"
```

```text
$ show_results "$demo_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
```

The terminal prints the full paths to the CSV and Excel workbook, followed by the CSV header and both rows. `Header` is the input record name and `Result` is its call. The first record has `IncFIA;IncFIB;IncFII` and the second `Inc Unclassified`. The workbook is the `inc_predictions.xlsx` file at the printed path.

## 5. Download and verify the practice FASTQ

In the same Bash session, download the practice FASTQ directly to `"$HOME/IncFinder/own-reads.fastq"`. It contains two four-line records. The commands compare the file with its published SHA-256.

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

`own-reads.fastq: OK` confirms that you have the published practice file. The next block reads this file directly. [Practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

## 6. Analyze the practice reads and read the new results

Run the practice file in the same Bash session. Bash assigns `practice_log` a separate, fresh log path, for example `/home/lin/IncFinder/practice.d4E5f6`. After a successful run, the block calls the `show_results` function from step 4 with this practice log. It opens the new CSV and shows where to find its Excel workbook.

```bash
practice_log=$(mktemp "$HOME/IncFinder/practice.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" run \
    "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
) && show_results "$practice_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run \
  "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
$ show_results "$practice_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
```

Check that `read-z` appears first and `read-a` second, matching their order in the FASTQ. The printed CSV and Excel paths point to a different run directory from the official example. The `Scientific_status` field is `RESEARCH_PREVIEW`. Use these paths to revisit this practice run.

## Settings and troubleshooting

- **Results and thresholds.** This guide uses the default results directory and the per-label `ct` thresholds. For later runs, launch `"$HOME/IncFinder/incfinder-start"`, choose the native runtime, then open menu `4 · Config` to change results, threads or thresholds. Option 9 sets the results directory and option 10 selects a verified official model directory.
- **A download or login failed.** If a launcher or FASTQ checksum fails, repeat its download step. For HTTP 401 or 403 during model setup, confirm access to both repositories and use a token from that same account, then repeat step 3. Keep partially downloaded model files when retrying an interrupted transfer.
- **A result is missing.** Check that the run succeeded and printed both `CSV:` and `Excel:`. If you have closed Bash, open a new session and follow the steps again to generate and view fresh results. [Result fields](../../../README.md#sample-results)
