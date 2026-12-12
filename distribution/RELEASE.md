# Building the native Linux release

The release tag and engine are defined in `distribution/native_release.json`. The model remains frozen at `0.5.0rc2`. Current builds ship the Conda installer. The last native launcher belongs to `v0.5.0rc2-linux.4`.

## Acceptance after each functional update

Use the candidate's installed Python in a Linux CUDA environment and a new output path outside the checkout. Set `CONDA_INSTALLER` to the exact archive intended for distribution, `INCFINDER_MODEL_DIR` to the verified model directory, and `EVIDENCE` to the new path. Run from the repository root.

```bash
export PYTHONNOUSERSITE=1
unset PYTHONPATH
python -I -B distribution/repeatability.py \
  --bundle "$CONDA_INSTALLER" \
  --models "$INCFINDER_MODEL_DIR" \
  --output "$EVIDENCE"
```

The two shell settings keep user-installed packages and other checkouts from shadowing the locked environment. Use the same settings when replaying the run. Confirm the launcher, encoder and classifier versions in the receipt.

The versioned policy in `distribution/repeatability.json` pins the two official examples and demo_10001 in that order. The publisher records the installed package, environment, thresholds, fixed input and commands before launching two new processes. Neither process may reuse features. Preserve the complete directory including the two Run records, ordered mappings and unrounded arrays.

Only a complete `PASS` in the evidence directory's `repeatability.json` qualifies this build. Both runs must cover four scored fragments and three originals. Embeddings and valid Stage 1 and Stage 2 probabilities must be elementwise equal with zero absolute and relative tolerance. Missing positions, gates and label decisions must match. Missing arrays or a broken mapping are incomparable. Export differences, a successful CLI call, or a general-purpose comparison exit code cannot substitute for these checks. New signatures require a matching receipt. Verification of existing signatures is unchanged.

## Historical report

Set `HISTORY_ARCHIVE` to the local post16+cli.2 archive identified by the policy. The report can be generated separately on the machine holding that archive.

```bash
python -B distribution/history_difference.py \
  --evidence "$EVIDENCE" \
  --bundle "$CONDA_INSTALLER" \
  --archive "$HISTORY_ARCHIVE"
```

`history.json` pairs originals by sequence SHA-256. Count each changed gate or label set once over matched originals. Report both gate directions, gained and lost labels and IDs, conflicts, missing rows and any predeclared criterion. No applicable historical criterion has been established for this cohort. Record unconfirmed causes explicitly. Historical differences do not determine release eligibility. Repeatability under tested conditions alone establishes neither historical equivalence nor predictive performance.

## Package and website

The repository keeps one active version and freezes every earlier software tag on an `archive/<tag>` branch, in its original GitHub release and at its original `docs/guides/<tag>/` path. `docs/versions.md` is the version index, `docs/archive/<tag>/MANIFEST.md` records each tag's commit, tree, assets and digests, and `distribution/versions.py --write` regenerates both from the committed `docs/archive/releases.json` snapshot.

The release identity is maintained in `distribution/native_release.json`. After changing the tag, engine, model contract or reference digest, run `python -B distribution/sync_versions.py --write` and regenerate the guides. Run `python -B distribution/sync_versions.py` to check the standalone declarations.

Use a clean checkout at the candidate commit and an empty external output directory. Build the Conda installer from the engine module with its documented packaging procedure. Create a disposable Linux environment from the shipped `linux-64.lock`, activate it, and run the small installer's `install.sh`. Use a Python 3.11+ build interpreter with Markdown==3.8, OpenSSH and conda-pack on the Linux build machine. The documentation check requires that exact Markdown release. Set `CONDA_INSTALLER` to the small tar archive, `CONDA_PACK` to the conda-pack executable and `RELEASE_OUTPUT` to the new release directory.

```bash
python -B distribution/build_native.py \
  --conda-bundle "$CONDA_INSTALLER" \
  --prefix "$CONDA_PREFIX" \
  --conda-pack "$CONDA_PACK" \
  --output "$RELEASE_OUTPUT" \
  --commit "$(git rev-parse HEAD)" \
  --conda-only
```

For a Conda-only release `--conda-only` skips the native runtime, writes
`archive_review.status=NOT_BUILT`, and produces the three-file core checksum
manifest (`allowed_signers`, `release.json` and the Conda archive). Omit the
flag only when a native archive is required.

The builder verifies the clean commit, generated documentation, signed scientific reference, installed Conda package SHA-256 and engine version. It embeds the native runtime, model verification CLI, fixed inputs, offline documentation and dependencies' license files. It writes `release.json` and the unsigned checksum manifest to the output directory. The runtime excludes model weights. The user obtains them from their authorized sources or supplies a complete verified cache.

The portable Conda records retain the public URLs and SHA-256 digests from the Linux lock. For IncFinder itself, `release.json` identifies the installer archive, its internal package member and the installed package digest. The builder adds the guides and license notices after runtime relocation has been prepared. Verify extraction and `conda-unpack` as an ordinary user, then run the bundled Hugging Face login help with the system PATH and bundled Python.

Sign the candidate through the registered release identity. Supply the public-key file when the registered SSH agent holds the identity. With an existing signature the command verifies it.

```bash
python -B distribution/sign_release.py "$RELEASE_OUTPUT" \
  --repeatability "$EVIDENCE" \
  --key "$INCFINDER_RELEASE_PUBLIC_KEY"
```

Omit both `--key` and `--repeatability` for read-only verification. Before public use, install from an independent Linux working directory and run the official FASTA and archived `own-reads.fastq` through each promised route. Compare the printed CSV paths, the full workbook cells, record order, labels and model digests against the frozen reference. Record clean-model and reused-model trials separately. Use `INCFINDER_RELEASE_ASSETS` for a local directory of signed release files and `INCFINDER_OFFLINE=1` for a deliberately disconnected trial with a complete cache.

## Signed Linux install evidence

The `Verify signed Linux release installs` workflow runs when a Linux release is published. To repeat it, use **Run workflow**, choose the repository's default branch and specify the published tag that contains this workflow. It checks out the default branch (so the current verification script runs), fetches the published tag, verifies the signature and checksums of its public attachments, and checks the signed source commit and tree. Conda-only releases carry five attachments (the two checklists, the signer list, `release.json` and the Conda archive); the native launcher is optional and its route records a skip when absent. Full native releases additionally carry `incfinder-start` and the native archive.

On the hosted Ubuntu 22.04 x86-64 runner (glibc 2.35), the signed launcher installs the bundled runtime into a fresh data directory and stops at the offline, empty model cache. The workflow checks the installed engine and packaged research guide. It installs the same signed Conda artifact into the explicit Python 3.12 environment and a separate Python 3.11 environment resolved from that artifact's dependency metadata. Inspect the `linux-signed-install-<run_id>-<attempt>` artifact for the signature log, release identity, per-route receipts and Conda package inventories. Real prediction requires a separate receipt from an authorized environment with verified model assets.

For PRs, the existing engine suite runs once on Ubuntu 22.04 under Coverage.py. The engine artifact contains `coverage.json` with branch and line observations for the current test process. Coverage is diagnostic and excludes execution in separately launched workers. See [the shared local and CI checks](IncFinder_Test.md#where-to-start) for the Ruff and Mypy scopes. Tool versions are pinned in `distribution/ci-tools.txt`.

## Published acceptance evidence

The signed Linux release stays immutable. The **Preserve signed Linux acceptance evidence** workflow publishes a companion evidence release after the signed-install workflow completes. Look for the `audit-` tag containing the Linux release, installation run and attempt. It leaves Latest on the software release. The release contains `SHA256SUMS` and a ZIP. Verify with `sha256sum --check SHA256SUMS`, then inspect `index.json`, `runs.json` and the original ZIPs under `actions/`. The signed commit can differ from the main engineering commit when their Git trees match. Each original artifact also has its GitHub SHA-256. Missing receipts and unrun model inference retain their recorded states.

For a historical run choose **Run workflow**, enter the signed-install run ID and the main engineering run ID with the same tree. An explicit release tag binds a failed install that did not produce a signed release receipt. Independent real model runs use separate receipts with their own package digest, input, model, execution parameters and environment. The linux.3 supplemental archive is [published with its immutable acceptance assets](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1).

The Ubuntu 24.04 distribution job checks the launcher, Conda installer and hosted-install script with ShellCheck 0.9.0-1 and shfmt 3.8.0-1 from the Ubuntu signed package index. Use `shellcheck -x` and `shfmt -d -i 4 -ci` on those three files. The native compatibility matrix in `distribution/linux_platforms.json` generates the guide rows, launcher reference cases and CI runner declarations. Recreate and check those files with `distribution/pages.py` when a platform receipt changes.

## Publishing a signed Conda channel

The public home and version index follow `homepage_tag` in `distribution/native_release.json`. Its `tag` and `engine_version` identify the checked-out engineering source. When these versions differ, copy the public CLI reference and examples from the signed tag.

Stage or verify the versioned mirror from the signed archive.

```bash
python3 distribution/versions.py \
  --stage-channel "$SIGNED_TARBALL" \
  --output-dir "$PWD"
python3 distribution/versions.py --check
python3 distribution/pages.py --check
```

The staging command checks the registered archive digest, verifies the engine against signed repodata, and checks all bytes in an existing mirror. The two explicit locks preserve the signed dependency list and append the fixed engine URL and SHA-256. Deploy the reviewed files from the gh-pages branch and verify new and existing prefixes from the public URL.

## Candidate installation evidence

Use two clean prefixes and the matching bundled locks listed in [native_release.json](native_release.json). Install the exact same local archive in both. Set `SOURCE` to the checkout, `BUNDLE` to that archive, `MODELS` to the verified model directory, and `EVIDENCE` to a fresh external directory. Use absolute paths. From outside the checkout, activate each prefix in turn and run the following with user site packages disabled.

```bash
export PYTHONNOUSERSITE=1
unset PYTHONPATH
minor=$(python -c 'import sys; print("py%d%d" % sys.version_info[:2])')
python -I -B "$SOURCE/NT_V3_650M_TSRF_SW/tests/test_candidate_contracts.py" -v
python -I -B "$SOURCE/distribution/repeatability.py" \
  --bundle "$BUNDLE" \
  --models "$MODELS" \
  --output "$EVIDENCE/$minor"
```

After both pairs finish, verify the four Run identities, lock files and receipts together.

```bash
python -I -B "$SOURCE/distribution/repeatability.py" \
  --verify-environments "$EVIDENCE" \
  --bundle "$BUNDLE" \
  --output "$EVIDENCE/both.json"
```

Run the official GPU example and replay separately in each environment. Compare the sealed parameters and worker precision before comparing unrounded results. Record historical differences separately from within-environment reproducibility. A candidate receipt alone does not authorize publication.
