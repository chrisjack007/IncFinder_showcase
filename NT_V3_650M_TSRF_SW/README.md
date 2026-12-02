# IncFinder for Linux x86-64

Version `0.5.0rc2.post4` is the engine for `v0.5.0rc2-linux.2`. It assigns candidate plasmid incompatibility labels to sequenced FASTA or FASTQ records. Its research-preview model, thresholds and scientific references are the same as in `0.5.0rc2`. [Linux launcher and quick start](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/README.md#native-launcher)

## Install in a Conda environment

Extract the verified `incfinder-0.5.0rc2.post4-conda-linux-64.tar.gz` archive and open a terminal in the extracted directory. In a compatible active Conda environment, run the following commands. To create the locked CPU environment first, use the included `environments/linux-64.lock`.

```bash
bash ./install.sh
command -v incfinder
incfinder version
```

The path should be `$CONDA_PREFIX/bin/incfinder` and the version should be `0.5.0rc2.post4`. The archive includes the application, sample inputs and expected outputs. The model files are acquired separately. [Model setup and verification](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/README.md#native-conda)

## Run the included example

Set `INCFINDER_MODEL_DIR` to your verified model directory. Run the example from the extracted directory. The script prints the paths to the new result directory, CSV and workbook.

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

To supply your own input and a new output directory, pass both paths to the same script. For the public Python API, run `python examples/predict_example.py --help`.

[Model card](docs/MODEL_CARD.en.md) · [Output fields](docs/output_policy.md) · [Software license](LICENSE)
