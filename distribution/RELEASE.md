# Building the native Linux release

The Linux x86-64 CPU distribution and the activated-Conda installer target engine `0.5.0rc2.post4`. The Linux FASTA reference and model files belong to the frozen `0.5.0rc2` scientific contract. The public version tag is `v0.5.0rc2-linux.2`.

Use a clean checkout at the candidate commit and an empty external output directory. Build the Conda installer from the engine module with its documented packaging procedure. Create a disposable Linux environment from the shipped `linux-64.lock`, activate it, and run the small installer's `install.sh`. Use a Python 3.11+ build interpreter with Markdown==3.8, OpenSSH and conda-pack on the Linux build machine. The documentation check requires that exact Markdown release. Set `CONDA_INSTALLER` to the small tar archive, `CONDA_PACK` to the conda-pack executable and `RELEASE_OUTPUT` to the new release directory.

```bash
python -B distribution/build_native.py \
  --conda-bundle "$CONDA_INSTALLER" \
  --prefix "$CONDA_PREFIX" \
  --conda-pack "$CONDA_PACK" \
  --output "$RELEASE_OUTPUT" \
  --commit "$(git rev-parse HEAD)"
```

The builder verifies the clean commit, generated documentation, signed scientific reference, installed Conda package SHA-256 and engine version. It embeds the native runtime, model verification CLI, fixed inputs, offline documentation and dependencies' license files. It writes `release.json` and the unsigned checksum manifest to the output directory. The runtime excludes model weights. The user obtains them from their authorized sources or supplies a complete verified cache.

The portable Conda records retain the 95 public URLs and SHA-256 digests from the Linux lock. For IncFinder itself, `release.json` identifies the installer archive, its internal package member and the installed package digest. The builder adds the guides and license notices after runtime relocation has been prepared. Verify extraction and `conda-unpack` as an ordinary user, then run the bundled Hugging Face login help with the system PATH and bundled Python.

Sign the candidate through the registered release identity. Supply the public-key file when the registered SSH agent holds the identity. With an existing signature the command verifies it.

```bash
python -B distribution/sign_release.py "$RELEASE_OUTPUT" \
  --key "$INCFINDER_RELEASE_PUBLIC_KEY"
```

Run the same command without `--key` for read-only verification. Before public use, install from an independent Linux working directory and run the official FASTA and archived `own-reads.fastq` through each promised route. Compare the printed CSV paths, the full workbook cells, record order, labels and model digests against the frozen reference. Record clean-model and reused-model trials separately. Use `INCFINDER_RELEASE_ASSETS` for a local directory of signed release files and `INCFINDER_OFFLINE=1` for a deliberately disconnected trial with a complete cache.
