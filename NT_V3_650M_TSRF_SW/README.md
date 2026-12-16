# IncFinder for Linux x86-64

[简体中文](README.zh-CN.md)

IncFinder assigns candidate plasmid incompatibility labels to FASTA or FASTQ records. The signed release [`v0.5.0rc2-linux.21`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) uses engine `0.5.0rc2.post22`. A source checkout can contain unreleased changes even when its version string matches.

## Install the signed Conda package

Follow the [download and signature checks](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/README.md#conda-install) for `incfinder-0.5.0rc2.post22-conda-linux-64.tar.gz`. Use the [installation guide](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/02_setup.md) to prepare a compatible environment. In the extracted directory, with that environment active, run

```bash
bash ./install.sh --check
bash ./install.sh
command -v incfinder
incfinder version
```

Expect `$CONDA_PREFIX/bin/incfinder` and `incfinder 0.5.0rc2.post22`. The bundle contains the program, sample inputs and expected outputs. The [quick start](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/01_native.md) shows the sample prediction in section 2 and read-only checks in section 3.

## Run the included example

Set `INCFINDER_MODEL_DIR` to your verified model directory. Run the example from the extracted directory. The script prints the paths to the new result directory, CSV and workbook.

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

To supply your own input and a new output directory, pass both paths to the same script. For the public Python API, run `python examples/predict_example.py --help`.

[Model card](docs/MODEL_CARD.en.md) · [Output fields](docs/output_policy.md) · [Software license](LICENSE)

## Maintain the engine

- Check the [splitting and weighting rules](../docs/sequence-splitting.md#en) and [output contract](config/output_contract.json) before changing result handling.
- Use the [maintenance map](../distribution/IncFinder_Test.md#where-to-start) to locate the implementation and [Linux tests](../distribution/IncFinder_Test.md).
- Follow the [build instructions](packaging/README.md) for a local candidate and the [release procedure](../distribution/RELEASE.md) for publication.

The `full_length_weighted_v2` rule splits the last complete 10,000 bp fragment in half before appending a 1–199 bp tail to the second half. A 200 bp tail remains separate. Fragment weights still equal fragment length divided by original length. Changed boundaries can change scores and candidate labels. These results support research and do not establish improved biological accuracy. Replay historical v1 runs with the recorded method and coordinates. Using v2 on the same input is a new run.

## Verify a local candidate

Extract the local archive and open a shell in its root. Choose unused environment names for both Python versions.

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

In each environment, compare `incfinder version` with the version recorded for the candidate in [pyproject.toml](pyproject.toml). Check the package and model directory separately. Keep the outputs and Run records for each environment separate.

Weighted recovery keeps successful rows. A failed fragment has `NA` calls and marks the affected sequence and duplicates as `incomplete`. In a partial NPZ, `failed_rows` in the sidecar indexes failed fragments from zero. Missing calls are floating-point NaN. An ordinary gate rejection remains a valid observation. Replay checks the effective CUDA precision. Older GPU results remain readable when this information is missing, but an exact replay cannot be confirmed.
