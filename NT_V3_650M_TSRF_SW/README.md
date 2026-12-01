# IncFinder 0.5.0rc2

IncFinder reports candidate plasmid incompatibility labels for each input record. The recommended launcher is **v0.5.0rc2-dist.1**. The Linux CLI installer is **v0.5.0rc2-installer.2**. Both use engine **0.5.0rc2**.

## Native Linux x86-64

- **Official launcher.** Run the launcher with `run` and the quoted path to your FASTA or FASTQ. Open the CSV and Excel paths it prints for that run, under `$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/`. [Launcher and personal files](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.en.md#first-install)
- **Active Conda environment.** Keep your compatible environment active. Bash receives its location from Conda as `$CONDA_PREFIX`. In the verified, extracted Linux package directory containing this README, run the following block. The executable should be in that environment’s `bin` directory. [Install, check the models and analyze your files](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.en.md#conda-install)

```bash
bash ./install.sh &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

The package includes the official `examples/sample.fasta`. For your own file, pass its quoted path to `incfinder predict`. Supply a new directory with `--output`. Open `inc_results.csv` and `inc_predictions.xlsx` in that directory. The guide creates a separate run directory each time. On first model download, obtain access to the official NTv3 repositories and sign in with your own account. A verified model cache can be reused.

[Windows](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/windows.en.md) · [Docker on Windows](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-windows.en.md) · [Docker on Linux](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-linux.en.md) · [Model card](docs/MODEL_CARD.en.md) · [Output tables](docs/output_policy.md) · [License](LICENSE)
