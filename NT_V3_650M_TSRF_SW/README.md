# IncFinder for Linux x86-64

Version `0.5.0rc2.post19` is the engine for `v0.5.0rc2-linux.18`. It assigns candidate plasmid incompatibility labels to sequenced FASTA or FASTQ records. Its model, thresholds and scientific references are the same as in `0.5.0rc2`. [Linux installation and quick start](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.18/README.md#conda-install)

## Development source: weighted v2 / 开发源码：加权 v2

The development method `full_length_weighted_v2` changes only short-tail splitting: for a record longer than 10,000 bp with a final remainder of 1–199 bp, first halve its last full 10,000 bp fragment, then append the entire remainder to the second half. Examples are `10,001 → 5,000 + 5,001`, `10,199 → 5,000 + 5,199`, and `20,199 → 10,000 + 5,000 + 5,199`. A tail of exactly 200 bp remains separate. Published `v0.5.0rc2-linux.13` and `v0.5.0rc2-linux.15` retain the v1 merge-then-split rule until a later release; the release-specific installation text below retains its stated version. See the [complete development specification, boundary table and historical recomputation contract](../docs/sequence-splitting.md#en).

开发方法 `full_length_weighted_v2` 仅调整短尾拆分：序列超过 10,000 bp 且末尾余 1–199 bp 时，先将前面的最后一个完整 10,000 bp 片段拆半，再把全部尾段接到后半段。恰好 200 bp 的尾段仍单独保留。已发布的 `v0.5.0rc2-linux.13`、`v0.5.0rc2-linux.15` 保持 v1“先合并、再平分”，新规则待后续发行；下方历史安装说明仍对应其注明版本。[中文开发规范、边界表与历史复算约定](../docs/sequence-splitting.md#zh-cn)提供完整规则。

Fragment weights remain length divided by original length; model files, gates and thresholds are outside this change. The changed fragment sequences can change their scores and whole-record candidate labels. These are research support outputs, with no claim of improved biological accuracy. Historical v1 runs keep their recorded method and coordinates during recomputation; applying v2 to the same input is a new run.

权重仍为片段长度除以原序列长度，模型文件、门控和阈值不属于本次修改范围。片段序列改变可能使分数与整条记录的候选标签改变；它们仍是研究性支持结果，不声称生物学准确性提高。历史 v1 运行按原方法与坐标复算；同一输入改用 v2 属于新运行。

## Install in a Conda environment

Extract the verified `incfinder-0.5.0rc2.post19-conda-linux-64.tar.gz` archive and open a terminal in the extracted directory. In a compatible active Conda environment, run the following commands. To create the locked CPU environment first, use the included `environments/linux-64.lock`.

```bash
bash ./install.sh
command -v incfinder
incfinder version
```

The path should be `$CONDA_PREFIX/bin/incfinder` and the version should be `0.5.0rc2.post19`. The archive includes the application, sample inputs and expected outputs. The model files are acquired separately. [Model setup and verification](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.18/README.md#native-conda)

## Run the included example

Set `INCFINDER_MODEL_DIR` to your verified model directory. Run the example from the extracted directory. The script prints the paths to the new result directory, CSV and workbook.

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

To supply your own input and a new output directory, pass both paths to the same script. For the public Python API, run `python examples/predict_example.py --help`.

[Model card](docs/MODEL_CARD.en.md) · [Output fields](docs/output_policy.md) · [Software license](LICENSE)

## Local installation and verification

Use the **local archive** for a candidate build. Extract it and open a shell in its root. Public download and signature checks apply only to published releases.

```bash
export PYTHONNOUSERSITE=1
unset PYTHONPATH
conda create \
  --name incfinder-5s-311 \
  --file environments/linux-64-py311.lock
conda activate incfinder-5s-311
bash install.sh --check
bash install.sh
incfinder version

conda create \
  --name incfinder-5s-312 \
  --file environments/linux-64.lock
conda activate incfinder-5s-312
bash install.sh --check
bash install.sh
incfinder version
```

Each installation must report `incfinder 0.5.0rc2.post19`. Choose an unused environment name for each run. Verify the actual package and model directory separately. Keep each environment’s output and Run records separate.

Weighted recovery keeps successful rows. A failed fragment has `NA` calls and marks the affected sequence and duplicates as `incomplete`. In a partial NPZ, `failed_rows` in the sidecar indexes failed fragments from zero. Missing calls are floating-point NaN. An ordinary gate rejection remains a valid observation. Replay checks the effective CUDA precision. Older GPU results remain readable when this information is missing, but an exact replay cannot be confirmed.
