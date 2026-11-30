# Installation and prediction walkthroughs

Choose the platform where IncFinder runs, then the entry point and the state of that device. Both entry points analyse the same public input.

| Platform | Entry point | New device | Prepared device |
| --- | --- | --- | --- |
| Native Linux | Launcher | [Install from scratch](tutorial.en.md#linux-script-fresh) | [Use existing components](tutorial.en.md#linux-script-reuse) |
| Native Linux | Native CLI | [Install from scratch](tutorial.en.md#linux-cli-fresh) | [Use existing components](tutorial.en.md#linux-cli-reuse) |
| Docker | Launcher | [Install from scratch](tutorial.en.md#docker-script-fresh) | [Use existing components](tutorial.en.md#docker-script-reuse) |
| Docker | Native CLI | [Install from scratch](tutorial.en.md#docker-cli-fresh) | [Use existing components](tutorial.en.md#docker-cli-reuse) |

[Just signed in with Termius? Install original rc2 from the server home directory](#linux-cli-fresh)

<a id="get-script"></a>
## Download the launcher and the example

Choose your host file and save it in an empty working directory with `reads.fasta`. A browser can save both links directly. If it displays text, use Save link as and keep the filename.

| Host | Launcher | Input |
| --- | --- | --- |
| Linux x86-64 | [incfinder-start.sh](launchers/incfinder-start.sh) | [reads.fasta](examples/reads.fasta) |
| Docker Desktop · Windows | [IncFinder-Start.cmd](launchers/IncFinder-Start.cmd) | [reads.fasta](examples/reads.fasta) |

For terminal downloads from this review copy, start the preview in the folder containing `guide.en.html` on the same device. Keep that terminal open. The browser links also work when the guide is opened as a local file.

```bash
python3 preview-downloads.py  # Serve the launchers, checksums and example on this device.
```

In a second terminal in your working directory:

```bash
tree -L 1 .  # Inspect the working directory before the downloads.
```

```bash
curl -fLO http://127.0.0.1:18632/launchers/incfinder-start.sh  # Download the en Bash launcher.
```

```bash
curl -fLO http://127.0.0.1:18632/examples/reads.fasta  # Download the two public input records.
```

```bash
curl -fLo SHA256SUMS http://127.0.0.1:18632/launchers/SHA256SUMS  # Save the checksums for these local launchers.
```

```bash
awk '$2=="incfinder-start.sh"' SHA256SUMS | sha256sum -c -  # Verify the selected launcher. Look for OK.
```

```bash
sha256sum reads.fasta  # Compare the input digest below.
```

```bash
tree -L 1 .  # Find the launcher, input and checksum manifest after the downloads.
```

`reads.fasta` SHA-256　`60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956`

<details markdown="1"><summary>Download from Windows PowerShell for Docker Desktop</summary>

Start the optional download server in the review folder with the following Windows command. Run the remaining commands from your working folder in a second PowerShell window.

```powershell
py -3 preview-downloads.py  # Serve the selected files on localhost.
```

```powershell
tree . /F  # Inspect the folder before the downloads.
```

```powershell
curl.exe -fLO http://127.0.0.1:18632/launchers/IncFinder-Start.cmd  # Save the en Windows launcher.
```

```powershell
curl.exe -fLO http://127.0.0.1:18632/examples/reads.fasta  # Save the same public input.
```

```powershell
Get-FileHash IncFinder-Start.cmd, reads.fasta -Algorithm SHA256  # Read the two SHA-256 digests.
```

`IncFinder-Start.cmd` SHA-256　`8566c0f0f2ce336350ca656867939961e4eb93d0597131baa543b85826a891c8`

```powershell
tree . /F  # Confirm both filenames in this working folder.
```

</details>

The script is the first download. Its `download` action subsequently obtains and verifies the rc2 software archive. The review launcher and the original launcher on GitHub have different checksums.

[Original rc2 release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)

### Save the Linux Bash script

In Chrome on the review workstation, select the launcher and the FASTA. The last image shows both saved files in the actual destination directory.

![Destination before download](media/linux-en-downloads-before.png)

*Destination before download*

![Select the download link](media/linux-en-choose-download.png)

*Select the download link*

![Destination after download](media/linux-en-downloads-saved.png)

*Destination after download*

### Save the Windows Docker launcher

In Chrome on the review workstation, select the launcher and the FASTA. The last image shows both saved files in the actual destination directory.

![Destination before download](media/docker-en-downloads-before.png)

*Destination before download*

![Select the download link](media/docker-en-choose-download.png)

*Select the download link*

![Destination after download](media/docker-en-downloads-saved.png)

*Destination after download*

<a id="launcher-menu"></a>
## Choose a runtime in the launcher

### Native Linux

```bash
bash incfinder-start.sh  # Open the two-step launcher menu.
```

The first prompt selects the runtime.

![Runtime prompt](media/menu-linux-en-runtime-single.png)

*Runtime prompt*

Press Enter for native execution. At the next prompt, 1 downloads and verifies the software. Choose 2 to install and run the bundled example.

![Action menu](media/menu-linux-en-menu-single.png)

*Action menu*

Type 0 to return to the shell. The direct install command below performs the same action as item 2.

![Back at the shell](media/menu-linux-en-exit-single.png)

*Back at the shell*

### Docker Desktop

```powershell
.\IncFinder-Start.cmd  # Open the two-step launcher menu.
```

The first prompt selects the runtime.

![Runtime prompt](media/menu-docker-en-runtime-single.png)

*Runtime prompt*

Type 2 to use Docker. At the next prompt, 1 downloads and verifies the software. Choose 2 to install and run the bundled example.

![Action menu](media/menu-docker-en-menu-single.png)

*Action menu*

Type 0 to return to the shell. The direct install command below performs the same action as item 2.

![Back at the shell](media/menu-docker-en-exit-single.png)

*Back at the shell*

<a id="signed-package"></a>
## Acquire and verify the public software package

Start in an empty directory. Keep the extracted directory under its original name. The manifest digest is pinned in the rc2 launcher.

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2  # Select the fixed public release.
```

```bash
curl -fL --fail-early --remote-name-all "$release"/{incfinder-0.5.0rc2-linux-64.tar.gz,SHA256SUMS,SHA256SUMS.sig,allowed_signers}  # Fetch the archive, manifest, signature and signing identity.
```

```bash
echo 'cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e  SHA256SUMS' | sha256sum -c -  # Check the pinned manifest identity. Continue only after OK.
```

```bash
ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS  # Verify the OpenSSH release signature.
```

```bash
awk '$2=="incfinder-0.5.0rc2-linux-64.tar.gz" || $2=="*incfinder-0.5.0rc2-linux-64.tar.gz"' SHA256SUMS | sha256sum -c -  # Verify the archive before extraction.
```

```bash
tar -xzf incfinder-0.5.0rc2-linux-64.tar.gz  # Extract the signed installation tree here.
```

```bash
tree -L 2 incfinder-0.5.0rc2  # Locate environments, dist, Dockerfile and examples.
```

<a id="wsl2"></a>

<a id="linux"></a>

<a id="linux-script-fresh"></a>
## Native Linux · Launcher · New device

If a model download stops, rerun the same installation command with the same model directory or Docker volume. The installer verifies completed RF parts before reusing them. A partial file resumes when its identity matches and the server accepts the byte range.

Verified on a real device. File prediction run ID `e59e5732-e1a6-47a9-9d7d-5d4e4934e549`. [Run records and report hashes](data/device-runs.json)

The first plan reported that Conda would create an environment. An earlier attempt created it before the model transfer stopped. The successful retry used that same signed environment and completed the model installation.

The model connection stopped after 1,541,406,720 bytes of the encoder. Using the same account and pinned revision, the tester resumed the remaining 1,065,949,900 bytes from the official Hub CDN. The Hub client finalized the file. After checking its full SHA-256, the tester ran `install` again to complete verification and the bundled demo. [Transfer and command receipts](data/device-routes.json)

[First download the launcher and reads.fasta](tutorial.en.md#get-script)

Begin with only Conda or a running Linux Docker engine. Allow 60 GB on the model filesystem for the 27.36 GB model set. The install command uses the official prompt if model access needs authorization.

```bash
tree -a -L 2 .  # Inspect the starting work directory.
```

```bash
bash incfinder-start.sh plan  # Preview software, runtime, models and results.
```

```bash
bash incfinder-start.sh install  # Install or reuse the listed components and run the ct demo.
```

Read `doctor: PASS`, `models verify: PASS`, then the installation summary. Each line gives the action actually taken and its path or image ID. `RESULT_DIR` locates the first reports.

```bash
bash incfinder-start.sh config results "$PWD/results"  # Save the host results root.
```

```bash
bash incfinder-start.sh run "$PWD/reads.fasta"  # Type one FASTA using ct and print its new run directory.
```

```bash
tree -L 2 results  # Locate the four reports under the new run.
```

<details markdown="1"><summary>Compare the file tree before and after each step in Bash</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # Locate the launcher state directory on this host.
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # Run before downloading. A path on its own means the directory has not yet been created.
```

```bash
bash incfinder-start.sh download  # To inspect the download separately, fetch, verify and unpack the signed software.
```

```bash
tree -a -L 3 "$state"  # After download, locate the release directory, software and trust files.
```

After running `install` above, inspect the same directory again. The install summary identifies the tested environment or image, model location and first demo reports.

```bash
tree -a -L 3 "$state"  # After install and before the user-file run, compare the additional state or runtime entries.
```

```bash
tree -L 2 results  # After the file run, find the new run directory and its reports under the selected root.
```

</details>

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
tree -a -L 1 input results; test ! -e "$STORE"  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-linux-script-fresh-linux-script-fresh-en2-en-01-before-single.png)

*Command output*

### Download and save the files

```bash
curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o "$ENTRY" "$SOURCE/launchers/$ENTRY" && curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && curl -fLsS -o SHA256SUMS "$SOURCE/launchers/SHA256SUMS"  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-linux-script-fresh-linux-script-fresh-en2-en-03-download-single.png)

*Command output*

### Verify download integrity

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c - && sha256sum input/reads.fasta && tree -a -L 2 -I logs .  # Verify download integrity
```

A checksum line associates a digest or OK with one local filename. Compare against the checksum list for the selected launcher language.

![Command output](media/device-linux-script-fresh-linux-script-fresh-en2-en-04-check-single.png)

*Command output*

### Read the installation plan

```bash
bash "$ENTRY" $OPT plan && test ! -e "$STORE"  # Read the installation plan
```

Each row lists a component, its anticipated action and location. The launcher checks the model contents during install.

![Command output](media/device-linux-script-fresh-linux-script-fresh-en2-en-05-plan-single.png)

*Command output*

### First installation: create the Conda environment

```bash
bash "$ENTRY" $OPT install  # First installation: create the Conda environment
```

The launcher began creating the locked Conda environment in this first attempt. A later download stopped the command. The final screen and exit code document that interruption.

![First full screen](media/device-linux-script-fresh-linux-script-fresh-en2-en-06-install-first.png)

*First full screen*

![Key output](media/device-linux-script-fresh-linux-script-fresh-en2-en-06-install-key.png)

*Key output*

![End of command](media/device-linux-script-fresh-linux-script-fresh-en2-en-06-install-end.png)

*End of command*

### Install and run the demo

```bash
bash incfinder-start.sh install  # Install and run the demo
```

The launcher prints the signed environment or image identity, model directory and demo report directory in its installation summary.

![First full screen](media/device-linux-script-fresh-linux-script-fresh-en2-en-06i-install-first.png)

*First full screen*

![Key output](media/device-linux-script-fresh-linux-script-fresh-en2-en-06i-install-key.png)

*Key output*

![End of command](media/device-linux-script-fresh-linux-script-fresh-en2-en-06i-install-end.png)

*End of command*

### Set the results directory

```bash
bash incfinder-start.sh config results $WORK/results  # Set the results directory
```

The launcher saves this host results root. The next run creates its own directory beneath it.

![Command output](media/device-linux-script-fresh-linux-script-fresh-en2-en-08-output-single.png)

*Command output*

### Run the prediction

```bash
bash incfinder-start.sh run $WORK/input/reads.fasta  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-linux-script-fresh-linux-script-fresh-en2-en-09-run-first.png)

*First full screen*

![Key output](media/device-linux-script-fresh-linux-script-fresh-en2-en-09-run-key.png)

*Key output*

![End of command](media/device-linux-script-fresh-linux-script-fresh-en2-en-09-run-end.png)

*End of command*

### Open the result directory

```bash
tree -a -L 2 start/v0.5.0rc2/linux results && cat results/run-*/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-linux-script-fresh-linux-script-fresh-en2-en-11-reports-first.png)

*First full screen*

![Key output](media/device-linux-script-fresh-linux-script-fresh-en2-en-11-reports-key.png)

*Key output*

![End of command](media/device-linux-script-fresh-linux-script-fresh-en2-en-11-reports-end.png)

*End of command*

</details>

<a id="linux-script-reuse"></a>
## Native Linux · Launcher · Reuse

Verified on a real device. File prediction run ID `cdee962b-7ae8-49ac-95b2-70141a138b19`. [Run records and report hashes](data/device-runs.json)

[First download the launcher and reads.fasta](tutorial.en.md#get-script)

```bash
export INCFINDER_START_CONDA_PREFIX="$(realpath "$CONDA_PREFIX")"  # With the signed rc2 environment active, select its physical directory.
```

```bash
export INCFINDER_MODEL_DIR="$(realpath /path/to/models)"  # Select the physical path of a complete official cache. Replace the example path.
```

Optional offline package source: set `INCFINDER_START_ASSETS` to the directory containing the signed rc2 archive. The saved launcher configuration takes precedence over the model environment variable. Use `config show` to check it.

```bash
tree -a -L 2 .  # Inspect the starting work directory.
```

```bash
bash incfinder-start.sh plan  # Preview software, runtime, models and results.
```

```bash
bash incfinder-start.sh install  # Install or reuse the listed components and run the ct demo.
```

Read `doctor: PASS`, `models verify: PASS`, then the installation summary. Each line gives the action actually taken and its path or image ID. `RESULT_DIR` locates the first reports.

```bash
bash incfinder-start.sh config results "$PWD/results"  # Save the host results root.
```

```bash
bash incfinder-start.sh run "$PWD/reads.fasta" --threshold ct  # Type one FASTA using ct and print its new run directory.
```

```bash
tree -L 2 results  # Locate the four reports under the new run.
```

<details markdown="1"><summary>Compare the file tree before and after each step in Bash</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # Locate the launcher state directory on this host.
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # Run before downloading. A path on its own means the directory has not yet been created.
```

```bash
bash incfinder-start.sh download  # To inspect the download separately, fetch, verify and unpack the signed software.
```

```bash
tree -a -L 3 "$state"  # After download, locate the release directory, software and trust files.
```

After running `install` above, inspect the same directory again. The install summary identifies the tested environment or image, model location and first demo reports.

```bash
tree -a -L 3 "$state"  # After install and before the user-file run, compare the additional state or runtime entries.
```

```bash
tree -L 2 results  # After the file run, find the new run directory and its reports under the selected root.
```

</details>

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
tree -a -L 1 input results; test ! -e "$STORE"  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-01-before-single.png)

*Command output*

### Download and save the files

```bash
curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o "$ENTRY" "$SOURCE/launchers/$ENTRY" && curl -fLsS -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && curl -fLsS -o SHA256SUMS "$SOURCE/launchers/SHA256SUMS"  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-03-download-single.png)

*Command output*

### Verify download integrity

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c - && sha256sum input/reads.fasta && tree -a -L 2 -I logs .  # Verify download integrity
```

A checksum line associates a digest or OK with one local filename. Compare against the checksum list for the selected launcher language.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-04-check-single.png)

*Command output*

### Read the installation plan

```bash
bash "$ENTRY" $OPT plan && test ! -e "$STORE"  # Read the installation plan
```

Each row lists a component, its anticipated action and location. The launcher checks the model contents during install.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-05-plan-single.png)

*Command output*

### Install and run the demo

```bash
bash "$ENTRY" $OPT install  # Install and run the demo
```

The launcher prints the signed environment or image identity, model directory and demo report directory in its installation summary.

![First full screen](media/device-linux-script-reuse-linux-script-reuse-en2-en-06-install-first.png)

*First full screen*

![Key output](media/device-linux-script-reuse-linux-script-reuse-en2-en-06-install-key.png)

*Key output*

![End of command](media/device-linux-script-reuse-linux-script-reuse-en2-en-06-install-end.png)

*End of command*

### Inspect the installed files

```bash
tree -L 4 "$STORE"  # Inspect the installed files
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-07-tree-single.png)

*Command output*

### Set the results directory

```bash
bash "$ENTRY" $OPT config results "$PWD/results"  # Set the results directory
```

The launcher saves this host results root. The next run creates its own directory beneath it.

![Command output](media/device-linux-script-reuse-linux-script-reuse-en2-en-08-output-single.png)

*Command output*

### Run the prediction

```bash
bash "$ENTRY" $OPT run "$PWD/input/reads.fasta"  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-linux-script-reuse-linux-script-reuse-en2-en-09-run-first.png)

*First full screen*

![Key output](media/device-linux-script-reuse-linux-script-reuse-en2-en-09-run-key.png)

*Key output*

![End of command](media/device-linux-script-reuse-linux-script-reuse-en2-en-09-run-end.png)

*End of command*

### Open the result directory

```bash
tree -a -L 2 results && cat results/run-*/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-linux-script-reuse-linux-script-reuse-en2-en-10-result-first.png)

*First full screen*

![Key output](media/device-linux-script-reuse-linux-script-reuse-en2-en-10-result-key.png)

*Key output*

![End of command](media/device-linux-script-reuse-linux-script-reuse-en2-en-10-result-end.png)

*End of command*

</details>

<a id="linux-cli-fresh"></a>
## Install original rc2 from your server home directory

After signing in to the Linux server in Termius, start at the prompt in `~`. Conda must already be available. Run each line in order in the same Bash session. If your server requires a data disk, replace `$HOME/incfinder-rc2` in the mkdir and cd lines with the same writable directory on that disk.

```bash
pwd  # Show the home directory of the account you just signed in to.
```

```bash
mkdir -p "$HOME/incfinder-rc2"  # Create the installation work directory.
```

```bash
cd "$HOME/incfinder-rc2"  # Use this directory for the remaining commands.
```

```bash
pkg=incfinder-0.5.0rc2-linux-64.tar.gz  # Set the original rc2 Linux archive filename.
```

```bash
curl -fLO "https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/$pkg"  # Download the release archive into this directory.
```

```bash
printf '%s  %s\n' '25f0eaaa6896f121188623ec7ee581b226e34b0b429e24cf5eacd7c85c44ab07' "$pkg" | sha256sum -c -  # Check the archive digest. Continue after the filename and OK.
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS  # Download the checksum manifest for this release.
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS.sig  # Download the signature that covers the manifest.
```

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/allowed_signers  # Download the release signer file.
```

```bash
printf '%s  %s\n' 'cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e' SHA256SUMS '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b' allowed_signers | sha256sum -c -  # Check the pinned manifest and signer digests. Both filenames must show OK.
```

```bash
ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS  # Verify the manifest signature with the release identity.
```

```bash
awk -v f="$pkg" '$2==f || $2=="*"f' SHA256SUMS | sha256sum -c -  # Check the downloaded archive against its signed entry.
```

The signature check prints `Good` and identifies `incfinder-release`. The archive check prints its filename and `OK`. If a command reports an error, stop here and retry that step before extracting.

```bash
tar -xzf "$pkg"  # Extract the signed archive in the current work directory.
```

Extraction creates `incfinder-0.5.0rc2/`. Stay in its parent, the work directory you selected with cd. The next two commands use the lock under `incfinder-0.5.0rc2/environments/`.

```bash
ls -l incfinder-0.5.0rc2/environments/linux-64.lock  # Confirm the lock file exists at the exact path passed to --file.
```

The last field of the ls output should be `incfinder-0.5.0rc2/environments/linux-64.lock`. If you saw `CondaFileIOError` previously, check the directory printed by pwd and complete the extraction above before running conda create. The `--file` argument reads that lock. The `-p` argument chooses where to create the environment.

```bash
conda create -y -p "$PWD/rc2-env" --override-channels -c conda-forge --file incfinder-0.5.0rc2/environments/linux-64.lock  # Create the locked dependency environment in rc2-env.
```

After Conda finishes its transaction, the new environment is at `$PWD/rc2-env`. Now install the IncFinder program into that same environment from the local channel in the signed archive.

```bash
conda install -y --offline --override-channels -c "$PWD/incfinder-0.5.0rc2/dist/channel" -p "$PWD/rc2-env" ./incfinder-0.5.0rc2/dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda  # Install the bundled IncFinder program into rc2-env.
```

```bash
conda run -p "$PWD/rc2-env" incfinder version  # Run IncFinder from the new environment and check version 0.5.0rc2.
```

Once `incfinder 0.5.0rc2` appears, the program is ready to launch. Prediction also needs the verified models in the next steps.

<details markdown="1"><summary>View the terminal output from this installation</summary>

These images replay the recorded output of the native Linux SSH session. The account and host are omitted. `$HOME` stands for the login home directory.

![Login directory, archive checks, signature and extracted lock file](media/rc2-home-install-files.png)

*Login directory, archive checks, signature and extracted lock file*

![Start of conda create with the verified lock](media/rc2-home-install-first.png)

*Start of conda create with the verified lock*

![Locked dependencies in the Conda transaction](media/rc2-home-install-key.png)

*Locked dependencies in the Conda transaction*

![End of the dependency environment transaction](media/rc2-home-install-end.png)

*End of the dependency environment transaction*

![Program installation and version in the new prefix](media/rc2-home-install-version.png)

*Program installation and version in the new prefix*

</details>

### Prepare the models and run an example

```bash
conda activate "$PWD/rc2-env"  # Activate the installed program for the model and prediction commands below.
```

```bash
export INCFINDER_MODEL_DIR="$PWD/models"  # Choose where the official models will live.
```

```bash
hf auth login  # Sign in to the official Hub after access has been granted.
```

```bash
incfinder models install --model-dir "$INCFINDER_MODEL_DIR" --download-rf --download-ntv3  # Acquire and verify both forest stages and NTv3.
```

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # Check the model identities. Look for PASS.
```

[Save reads.fasta in the current directory](examples/reads.fasta)

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # Use native A, a new output directory and the research-preview encoder.
```

```bash
tree -L 1 run-01  # Find the reports from this prediction.
```

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

If a model download stops, rerun the same installation command with the same model directory or Docker volume. The installer verifies completed RF parts before reusing them. A partial file resumes when its identity matches and the server accepts the byte range.

Verified on a real device. File prediction run ID `cda52bcb-409c-473d-b05f-fe49a18bedee`. [Run records and report hashes](data/device-runs.json)

The recorded native installation passed the signed package’s `examples/sample.fasta` directly to predict. Its SHA-256 matches the downloadable `reads.fasta` used in the command below.

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
for path in env models conda-packages hub incfinder-0.5.0rc2; do test ! -e "$path" || exit 3; done; tree -a -L 1 input results  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-linux-cli-fresh-linux-cli-fresh-en-en-01-state-single.png)

*Command output*

### Download and save the files

```bash
curl -fsSL --retry 2 --max-time 180 -w "%{filename_effective} %{size_download} bytes\n" -O "$RC2_URL/$PACKAGE" && for f in SHA256SUMS SHA256SUMS.sig allowed_signers; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$RC2_URL/$f" || exit; done  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-linux-cli-fresh-linux-cli-fresh-en-en-02-download-single.png)

*Command output*

### Verify the release or models

```bash
printf "%s  %s\n" cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e SHA256SUMS | sha256sum -c - && ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS && awk -v p="$PACKAGE" '$2==p || $2=="*"p' SHA256SUMS | sha256sum -c - && tar -xzf "$PACKAGE"  # Verify the release or models
```

Check the filenames and OK or signature verification output before using the downloaded file. For a release archive, the command also checks the signed manifest.

![Command output](media/device-linux-cli-fresh-linux-cli-fresh-en-en-03-verify-single.png)

*Command output*

### Create the locked environment

```bash
CONDA_OVERRIDE_CUDA="" "$CONDA_EXE" create -y --override-channels -c conda-forge -p "$ENV_PREFIX" --file incfinder-0.5.0rc2/environments/linux-64.lock  # Create the locked environment
```

Conda lists the packages from the Linux lock and reports the transaction status. The directory following -p holds this installation.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-en-en-04-env-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-en-en-04-env-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-en-en-04-env-end.png)

*End of command*

### Install the scientific package

```bash
"$CONDA_EXE" install --offline --override-channels -c "$ENV_PREFIX/../incfinder-0.5.0rc2/dist/channel" -y -p "$ENV_PREFIX" "$ENV_PREFIX/../incfinder-0.5.0rc2/dist/channel/noarch/incfinder-0.5.0rc2-py_0.conda"  # Install the scientific package
```

Conda installs the IncFinder package from the signed archive’s local channel into the selected environment. Read the build and transaction status in the output.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-05-package-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-05-package-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-05-package-end.png)

*End of command*

### Verify or prepare models

```bash
incfinder models install --model-dir $WORK/models --download-rf --download-ntv3  # Verify or prepare models
```

The model installer reports the files it found, transferred or verified. The --model-dir argument points to the installed model tree, including the encoder and the two forests.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-06d-models-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-06d-models-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-06d-models-end.png)

*End of command*

### Verify the release or models

```bash
incfinder models verify --model-dir $WORK/models  # Verify the release or models
```

The IncFinder verification output identifies the model directory and the result of checking its contents against the release manifest.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-07-verify-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-07-verify-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-07-verify-end.png)

*End of command*

### Run the prediction

```bash
incfinder predict $WORK/incfinder-0.5.0rc2/examples/sample.fasta -o results/run-01 --allow-encoder-drift  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-08-run-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-08-run-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-08-run-end.png)

*End of command*

### Open the result directory

```bash
tree -L 2 ../linux-cli-fresh-en/models results && cat results/run-*/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-11-reports-first.png)

*First full screen*

![Key output](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-11-reports-key.png)

*Key output*

![End of command](media/device-linux-cli-fresh-linux-cli-fresh-continue2-en-11-reports-end.png)

*End of command*

</details>

<a id="linux-cli-reuse"></a>
## Native Linux · Native CLI · Reuse

Verified on a real device. File prediction run ID `ca3141cf-df96-4f5c-a9bd-0c4afd492feb`. [Run records and report hashes](data/device-runs.json)

```bash
command -v incfinder  # Locate the active CLI.
```

```bash
incfinder version  # Check the public rc2 version.
```

```bash
export INCFINDER_MODEL_DIR="$(realpath /path/to/models)"  # Replace the path with your existing model directory.
```

If only the RF parts are available, point `--parts-dir` at all 23 signed files, including stage1. With local NTv3 originals, supply `--ntv3-dir` for those files. Use a new destination for assembly.

```bash
incfinder models install --model-dir "$PWD/models" --parts-dir "$PWD/parts" --download-ntv3  # Optional: reuse RF parts and fetch the missing licensed encoder.
```

```bash
incfinder models install --model-dir "$PWD/models" --ntv3-dir "$PWD/ntv3" --download-rf  # Optional: reuse NTv3 originals and fetch missing RF parts.
```

If you assembled into `$PWD/models`, select that directory as `INCFINDER_MODEL_DIR` before verification.

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # Check the model identities. Look for PASS.
```

[Save reads.fasta in the current directory](examples/reads.fasta)

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # Use native A, a new output directory and the research-preview encoder.
```

```bash
tree -L 1 run-01  # Find the reports from this prediction.
```

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
tree -a -L 1 input results  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-01-state-single.png)

*Command output*

### Check the installed version

```bash
command -v incfinder && incfinder version  # Check the installed version
```

The version line identifies the IncFinder program actually run. When shown, the executable path or image ID identifies the installation that supplied it.

![Command output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-02-version-single.png)

*Command output*

### Place the previously downloaded input

```bash
cp /var/tmp/incfinder-local-guide/assets/reads.fasta input/reads.fasta && sha256sum input/reads.fasta  # Place the previously downloaded input
```

This command copies an example already saved on this device into input/reads.fasta and prints its digest. The download section shows how to obtain the original file.

![Command output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-03-input-single.png)

*Command output*

### Verify the release or models

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"  # Verify the release or models
```

The IncFinder verification output identifies the model directory and the result of checking its contents against the release manifest.

![First full screen](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-04-verify-first.png)

*First full screen*

![Key output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-04-verify-key.png)

*Key output*

![End of command](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-04-verify-end.png)

*End of command*

### Run the prediction

```bash
incfinder predict input/reads.fasta -o results/run-01 --allow-encoder-drift  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-05-run-first.png)

*First full screen*

![Key output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-05-run-key.png)

*Key output*

![End of command](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-05-run-end.png)

*End of command*

### Open the result directory

```bash
ls -lh results/run-01/{inc_results.csv,inc_predictions.xlsx,probabilities.npz,run_summary.json} && cat results/run-01/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![Command output](media/device-linux-cli-reuse-linux-cli-reuse-r2-en-06-reports-single.png)

*Command output*

</details>

<a id="docker"></a>

<a id="docker-script-fresh"></a>
## Docker · Launcher · New device

[If the pinned base image is unavailable](tutorial.en.md#docker-base)

If a model download stops, rerun the same installation command with the same model directory or Docker volume. The installer verifies completed RF parts before reusing them. A partial file resumes when its identity matches and the server accepts the byte range.

Verified on a real device. File prediction run ID `0f613161-4805-480d-9578-5f61cf888604`. [Run records and report hashes](data/device-runs.json)

[First download the launcher and reads.fasta](tutorial.en.md#get-script)

Begin with only Conda or a running Linux Docker engine. Allow 60 GB on the model filesystem for the 27.36 GB model set. The install command uses the official prompt if model access needs authorization.

```bash
tree -a -L 2 .  # Inspect the starting work directory.
```

```bash
bash incfinder-start.sh --docker plan  # Preview software, runtime, models and results.
```

```bash
bash incfinder-start.sh --docker install  # Install or reuse the listed components and run the ct demo.
```

Read `doctor: PASS`, `models verify: PASS`, then the installation summary. Each line gives the action actually taken and its path or image ID. `RESULT_DIR` locates the first reports.

```bash
bash incfinder-start.sh --docker config results "$PWD/results"  # Save the host results root.
```

```bash
bash incfinder-start.sh --docker run "$PWD/reads.fasta"  # Type one FASTA using ct and print its new run directory.
```

```bash
tree -L 2 results  # Locate the four reports under the new run.
```

<details markdown="1"><summary>Compare the file tree before and after each step in Bash</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # Locate the launcher state directory on this host.
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # Run before downloading. A path on its own means the directory has not yet been created.
```

```bash
bash incfinder-start.sh --docker download  # To inspect the download separately, fetch, verify and unpack the signed software.
```

```bash
tree -a -L 3 "$state"  # After download, locate the release directory, software and trust files.
```

After running `install` above, inspect the same directory again. The install summary identifies the tested environment or image, model location and first demo reports.

```bash
tree -a -L 3 "$state"  # After install and before the user-file run, compare the additional state or runtime entries.
```

```bash
tree -L 2 results  # After the file run, find the new run directory and its reports under the selected root.
```

</details>

```powershell
.\IncFinder-Start.cmd --docker plan  # On Windows, preview with the PowerShell host launcher.
```

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

The fresh Docker install was recorded with the Chinese launcher. The English menu and the English reuse run are shown in their own sections. [Launcher menu](tutorial.en.md#launcher-menu) · [Reuse on this platform](tutorial.en.md#docker-script-reuse)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
docker version --format "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}" && test -z "$(docker image ls -aq)" && test -z "$(docker volume ls -q)" && tree -L 1 input results  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-01-state-single.png)

*Command output*

### Download and save the files

```bash
for f in "$ENTRY" SHA256SUMS; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$SOURCE/launchers/$f" || exit; done  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-02-download-single.png)

*Command output*

### Verify the release or models

```bash
awk -v f="$ENTRY" '$2==f' SHA256SUMS | sha256sum -c -  # Verify the release or models
```

Check the filenames and OK or signature verification output before using the downloaded file. For a release archive, the command also checks the signed manifest.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-03-verify-single.png)

*Command output*

### Download the example input

```bash
curl -fsSL -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && echo "60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  input/reads.fasta" | sha256sum -c -  # Download the example input
```

The output names the saved FASTA file and gives the transfer size or checksum. Pass this same host file to the prediction command.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-04-input-single.png)

*Command output*

### Load the pinned base image

```bash
docker image load --platform linux/amd64 -i "$PUBLIC_BASE_ARCHIVE" && docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}" "$BASE"  # Load the pinned base image
```

Docker prints the loaded image reference and its identity. Match the repository digest to the FROM line in the signed Dockerfile.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-05-base-single.png)

*Command output*

### Read the installation plan

```bash
bash "$ENTRY" --docker plan && test ! -e "$INCFINDER_START_HOME"  # Read the installation plan
```

Each row lists a component, its anticipated action and location. The launcher checks the model contents during install.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-06-plan-single.png)

*Command output*

### Install and run the demo

```bash
bash "$ENTRY" --docker install  # Install and run the demo
```

The launcher prints the signed environment or image identity, model directory and demo report directory in its installation summary.

![First full screen](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-07-install-first.png)

*First full screen*

![Key output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-07-install-key.png)

*Key output*

![End of command](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-07-install-end.png)

*End of command*

### Set the results directory

```bash
bash "$ENTRY" --docker config results "$PWD/results"  # Set the results directory
```

The launcher saves this host results root. The next run creates its own directory beneath it.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-08-output-single.png)

*Command output*

### Run the prediction

```bash
bash "$ENTRY" --docker run "$PWD/input/reads.fasta"  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![Command output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-09-run-single.png)

*Command output*

### Open the result directory

```bash
tree -L 2 results && cat results/run-*/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-11-reports-first.png)

*First full screen*

![Key output](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-11-reports-key.png)

*Key output*

![End of command](media/device-docker-script-fresh-docker-script-fresh-local-zh-en-11-reports-end.png)

*End of command*

</details>

<a id="docker-script-reuse"></a>
## Docker · Launcher · Reuse

Verified on a real device. File prediction run ID `b589ded1-2e37-447b-9e54-d7c0f3d98230`. [Run records and report hashes](data/device-runs.json)

[First download the launcher and reads.fasta](tutorial.en.md#get-script)

Use the same launcher state directory as the earlier installation. Its `image-id` records the immutable image identity. The default model volume is `incfinder-rc2-model-store`. If that volume or the configured host directory is already correct, go straight to `plan`.

<details markdown="1"><summary>Select a different existing volume or host directory</summary>

```bash
export INCFINDER_START_MODEL_VOLUME=incfinder-rc2-model-store  # For a named volume, substitute its existing name.
```

```bash
docker volume inspect "$INCFINDER_START_MODEL_VOLUME"  # Confirm the named volume exists on this engine.
```

```bash
bash incfinder-start.sh --docker config models default  # Select the volume when a previous run saved a host model path.
```

For models stored on the host, use the following command with the actual model directory.

```bash
bash incfinder-start.sh --docker config models /path/to/models  # Verify and save the host model directory for subsequent runs.
```

</details>

Optional offline package source: set `INCFINDER_START_ASSETS` to the directory containing the signed rc2 archive. The saved launcher configuration takes precedence over the model environment variable. Use `config show` to check it.

```bash
tree -a -L 2 .  # Inspect the starting work directory.
```

```bash
bash incfinder-start.sh --docker plan  # Preview software, runtime, models and results.
```

```bash
bash incfinder-start.sh --docker install  # Install or reuse the listed components and run the ct demo.
```

Read `doctor: PASS`, `models verify: PASS`, then the installation summary. Each line gives the action actually taken and its path or image ID. `RESULT_DIR` locates the first reports.

```bash
bash incfinder-start.sh --docker config results "$PWD/results"  # Save the host results root.
```

```bash
bash incfinder-start.sh --docker run "$PWD/reads.fasta" --threshold ct  # Type one FASTA using ct and print its new run directory.
```

```bash
tree -L 2 results  # Locate the four reports under the new run.
```

<details markdown="1"><summary>Compare the file tree before and after each step in Bash</summary>

```bash
state=${INCFINDER_START_HOME:-${XDG_DATA_HOME:-"$HOME/.local/share"}/incfinder/start}  # Locate the launcher state directory on this host.
```

```bash
if [ -d "$state" ]; then tree -a -L 3 "$state"; else printf "%s\n" "$state"; fi  # Run before downloading. A path on its own means the directory has not yet been created.
```

```bash
bash incfinder-start.sh --docker download  # To inspect the download separately, fetch, verify and unpack the signed software.
```

```bash
tree -a -L 3 "$state"  # After download, locate the release directory, software and trust files.
```

After running `install` above, inspect the same directory again. The install summary identifies the tested environment or image, model location and first demo reports.

```bash
tree -a -L 3 "$state"  # After install and before the user-file run, compare the additional state or runtime entries.
```

```bash
tree -L 2 results  # After the file run, find the new run directory and its reports under the selected root.
```

</details>

```powershell
.\IncFinder-Start.cmd --docker plan  # On Windows, preview with the PowerShell host launcher.
```

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```powershell
tree.com /F /A  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-01-before-single.png)

*Command output*

### Download and save the files

```powershell
curl.exe -fsSL -o IncFinder-Start.cmd -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/launchers/IncFinder-Start.cmd  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-02-download-single.png)

*Command output*

### Read the installation plan

```powershell
cmd.exe /d /c IncFinder-Start.cmd --docker plan  # Read the installation plan
```

Each row lists a component, its anticipated action and location. The launcher checks the model contents during install.

![Command output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-03-plan-single.png)

*Command output*

### Set the results directory

```powershell
cmd.exe /d /c IncFinder-Start.cmd --docker config results $WORK\results  # Set the results directory
```

The launcher saves this host results root. The next run creates its own directory beneath it.

![Command output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-04-config-single.png)

*Command output*

### Download the example input

```powershell
curl.exe -fsSL -o $WORK\input\reads.fasta -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/examples/reads.fasta  # Download the example input
```

The output names the saved FASTA file and gives the transfer size or checksum. Pass this same host file to the prediction command.

![Command output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-05-input-single.png)

*Command output*

### Install and run the demo

```powershell
cmd.exe /d /c IncFinder-Start.cmd --docker install  # Install and run the demo
```

The launcher prints the signed environment or image identity, model directory and demo report directory in its installation summary.

![First full screen](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-06-install-first.png)

*First full screen*

![Key output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-06-install-key.png)

*Key output*

![End of command](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-06-install-end.png)

*End of command*

### Run the prediction

```powershell
cmd.exe /d /c IncFinder-Start.cmd --docker run $WORK\input\reads.fasta  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-07-run-first.png)

*First full screen*

![Key output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-07-run-key.png)

*Key output*

![End of command](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-07-run-end.png)

*End of command*

### Open the result directory

```powershell
tree.com $WORK\results /A /F  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-11-reports-first.png)

*First full screen*

![Key output](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-11-reports-key.png)

*Key output*

![End of command](media/device-docker-script-reuse-docker-script-reuse-en-v2-en-11-reports-end.png)

*End of command*

</details>

<a id="docker-cli-fresh"></a>
## Docker · Native CLI · New device

[If the pinned base image is unavailable](tutorial.en.md#docker-base)

If a model download stops, rerun the same installation command with the same model directory or Docker volume. The installer verifies completed RF parts before reusing them. A partial file resumes when its identity matches and the server accepts the byte range.

Verified on a real device. File prediction run ID `b69437b1-e5c2-474d-ab49-16ddce88ed02`. [Run records and report hashes](data/device-runs.json)

[Download, verify and extract rc2 first](tutorial.en.md#signed-package)

```bash
docker build --platform linux/amd64 -t incfinder:rc2 incfinder-0.5.0rc2  # Build the signed Dockerfile for linux/amd64.
```

```bash
docker volume create incfinder-models  # Allocate a named store for the models.
```

```bash
docker run --rm -it -v incfinder-auth:/auth -e HF_HOME=/auth -e HF_HUB_OFFLINE=0 --entrypoint /opt/conda/envs/IncFinder_Test1/bin/hf incfinder:rc2 auth login  # Use the official Hub prompt after access is granted.
```

```bash
docker run --rm -v incfinder-auth:/auth -e HF_HOME=/auth -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0 -v incfinder-models:/store incfinder:rc2 models install --model-dir /store/models --download-rf --download-ntv3  # Install the models in the named volume.
```

```bash
image=$(docker image inspect --format '{{.Id}}' incfinder:rc2)  # Select the image by immutable ID. Substitute the installed tag on a prepared device.
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image"  # Confirm linux/amd64 and the expected identity.
```

```bash
docker run --rm --pull=never --network none "$image" version  # Read the version inside the selected image.
```

The volume holds the verified models under `/store/models` inside the container.

```bash
model_mount=incfinder-models:/store:ro  # Use the prepared volume.
```

```bash
docker run --rm --pull=never --network none -v "$model_mount" "$image" models verify --model-dir /store/models  # Check the read-only models inside the container.
```

[Save reads.fasta next to this terminal](examples/reads.fasta)

```bash
mkdir -p results  # Create a host directory for exported reports.
```

On a Linux filesystem, the following command writes directly under the host results folder. For an NTFS host folder, use the volume-and-export instructions below.

```bash
docker run --rm --network none -v "$model_mount" -v "$PWD/reads.fasta:/reads.fasta:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift  # Type the file and write the four reports to results/run-01.
```

<details markdown="1"><summary>Docker Desktop: export the Linux result volume</summary>

```bash
cid=$(docker create --platform linux/amd64 --pull=never --network none -v "$model_mount" -v "$PWD/reads.fasta:/inputs/reads.fasta:ro" --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /inputs/reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift)  # Prepare the native prediction with read-only input and a Linux result volume.
```

```bash
docker start -a "$cid"  # Run the prediction and display its output.
```

```bash
docker inspect --format '{{.State.ExitCode}}' "$cid"  # Continue when the exit code is 0.
```

```bash
docker cp "$cid:/results/run-01" results/run-01  # Export this run to a new host directory.
```

```bash
docker rm -v "$cid"  # Release the completed container and its anonymous result volume after export.
```

</details>

```bash
tree -L 1 results/run-01  # Open the CSV, workbook, probabilities and summary here.
```

This volume-and-export sequence also works with Docker Desktop. The Linux volume supports the atomic final write required by rc2.

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Inspect the starting directory

```bash
docker version --format "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}" && test -z "$(docker image ls -aq)" && test -z "$(docker volume ls -q)" && tree -L 1 input results  # Inspect the starting directory
```

Read the tree from the top down. Its root is the directory named in the command. Compare the input, installation and results entries with the later tree.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-01-state-single.png)

*Command output*

### Download and save the files

```bash
for f in "$PACKAGE" SHA256SUMS SHA256SUMS.sig allowed_signers; do curl -fsSL --retry 2 -w "%{filename_effective} %{size_download} bytes\n" -O "$RELEASE/$f" || exit; done  # Download and save the files
```

curl reports the local filenames and the body bytes received. The launcher and the signed software archive are separate downloads.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-02-download-single.png)

*Command output*

### Verify the release or models

```bash
echo "cc80bd39c4e9a7eb1d0ba223c37b72786b625e322e2e27f3013e08ab7662c20e  SHA256SUMS" | sha256sum -c - && ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS && awk -v f="$PACKAGE" '$2==f || $2=="*" f' SHA256SUMS | sha256sum -c - && tar -xzf "$PACKAGE"  # Verify the release or models
```

Check the filenames and OK or signature verification output before using the downloaded file. For a release archive, the command also checks the signed manifest.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-03-verify-single.png)

*Command output*

### Download the example input

```bash
curl -fsSL -w "%{filename_effective} %{size_download} bytes\n" -o input/reads.fasta "$SOURCE/examples/reads.fasta" && echo "60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  input/reads.fasta" | sha256sum -c -  # Download the example input
```

The output names the saved FASTA file and gives the transfer size or checksum. Pass this same host file to the prediction command.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-04-input-single.png)

*Command output*

### Load the pinned base image

```bash
docker image load --platform linux/amd64 -i "$PUBLIC_BASE_ARCHIVE" && docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}} {{json .RepoDigests}}" "$BASE"  # Load the pinned base image
```

Docker prints the loaded image reference and its identity. Match the repository digest to the FROM line in the signed Dockerfile.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-05-base-single.png)

*Command output*

### Build the release image

```bash
docker build --platform linux/amd64 -t incfinder:rc2 incfinder-0.5.0rc2  # Build the release image
```

Docker reads the signed Dockerfile and Linux lock, then exports the image under the tag supplied with -t.

![First full screen](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-06-build-first.png)

*First full screen*

![Key output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-06-build-key.png)

*Key output*

![End of command](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-06-build-end.png)

*End of command*

### Check the installed version

```bash
docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}}" incfinder:rc2 && docker run --rm --network none incfinder:rc2 version  # Check the installed version
```

The version line identifies the IncFinder program actually run. When shown, the executable path or image ID identifies the installation that supplied it.

![Command output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-07-version-single.png)

*Command output*

### Prepare models

```bash
docker volume create incfinder-models && docker run --rm -v incfinder-models:/store -v incfinder-start-rc2-auth:/auth -e HF_HOME=/auth -e HF_HUB_DISABLE_XET=1 -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0 incfinder:rc2 models install --model-dir /store/models --download-rf --download-ntv3  # Prepare models
```

The model installer reports the files it found, transferred or verified. The --model-dir argument points to the installed model tree, including the encoder and the two forests.

![First full screen](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-08-model-first.png)

*First full screen*

![Key output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-08-model-key.png)

*Key output*

![End of command](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-08-model-end.png)

*End of command*

### Verify the release or models

```bash
docker run --rm --network none -v incfinder-models:/store:ro incfinder:rc2 models verify --model-dir /store/models  # Verify the release or models
```

The IncFinder verification output identifies the model directory and the result of checking its contents against the release manifest.

![First full screen](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-09-verify-first.png)

*First full screen*

![Key output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-09-verify-key.png)

*Key output*

![End of command](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-09-verify-end.png)

*End of command*

### Run the prediction

```bash
docker run --rm --network none -v incfinder-models:/store:ro -v "$PWD/input:/inputs:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs incfinder:rc2 predict /inputs/reads.fasta -o /results/run-01 --model-dir /store/models --allow-encoder-drift  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-10-predict-first.png)

*First full screen*

![Key output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-10-predict-key.png)

*Key output*

![End of command](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-10-predict-end.png)

*End of command*

### Open the result directory

```bash
tree -L 2 results && cat results/run-*/inc_results.csv  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-11-reports-first.png)

*First full screen*

![Key output](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-11-reports-key.png)

*Key output*

![End of command](media/device-docker-cli-fresh-docker-cli-fresh-local-en-en-11-reports-end.png)

*End of command*

</details>

<a id="docker-cli-reuse"></a>
## Docker · Native CLI · Reuse

Verified on a real device. File prediction run ID `fbed1819-da6d-4ce7-955c-ccc01b7a23de`. [Run records and report hashes](data/device-runs.json)

```bash
image=$(docker image inspect --format '{{.Id}}' incfinder:rc2)  # Select the image by immutable ID. Substitute the installed tag on a prepared device.
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{.Id}}' "$image"  # Confirm linux/amd64 and the expected identity.
```

```bash
docker run --rm --pull=never --network none "$image" version  # Read the version inside the selected image.
```

The volume holds the verified models under `/store/models` inside the container.

```bash
model_mount=incfinder-models:/store:ro  # Use the prepared volume.
```

<details markdown="1"><summary>Use a host model directory</summary>

```bash
model_mount="$(realpath /path/to/models):/store/models:ro"  # Use this assignment when the model files live on the host.
```

</details>

```bash
docker run --rm --pull=never --network none -v "$model_mount" "$image" models verify --model-dir /store/models  # Check the read-only models inside the container.
```

[Save reads.fasta next to this terminal](examples/reads.fasta)

```bash
mkdir -p results  # Create a host directory for exported reports.
```

On a Linux filesystem, the following command writes directly under the host results folder. For an NTFS host folder, use the volume-and-export instructions below.

```bash
docker run --rm --network none -v "$model_mount" -v "$PWD/reads.fasta:/reads.fasta:ro" -v "$PWD/results:/results" -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift  # Type the file and write the four reports to results/run-01.
```

<details markdown="1"><summary>Docker Desktop: export the Linux result volume</summary>

```bash
cid=$(docker create --platform linux/amd64 --pull=never --network none -v "$model_mount" -v "$PWD/reads.fasta:/inputs/reads.fasta:ro" --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/rc2-runs "$image" predict /inputs/reads.fasta --model-dir /store/models -o /results/run-01 --allow-encoder-drift)  # Prepare the native prediction with read-only input and a Linux result volume.
```

```bash
docker start -a "$cid"  # Run the prediction and display its output.
```

```bash
docker inspect --format '{{.State.ExitCode}}' "$cid"  # Continue when the exit code is 0.
```

```bash
docker cp "$cid:/results/run-01" results/run-01  # Export this run to a new host directory.
```

```bash
docker rm -v "$cid"  # Release the completed container and its anonymous result volume after export.
```

</details>

```bash
tree -L 1 results/run-01  # Open the CSV, workbook, probabilities and summary here.
```

This volume-and-export sequence also works with Docker Desktop. The Linux volume supports the atomic final write required by rc2.

With the published defaults, read the `ct` cutoff in `run_summary.json`. Open `inc_results.csv` and `inc_predictions.xlsx` in the same directory. Use `probabilities.npz` for the gate and class probabilities. [Open the four reference reports](tutorial.en.md#route-results)

<details markdown="1"><summary>Recorded commands, paths and output</summary>

### Identify the installed image

```powershell
docker image inspect --format "{{.Id}} {{.Os}}/{{.Architecture}}" incfinder-ntv3-tsrf:0.5.0rc2  # Identify the installed image
```

The first field is the immutable image ID. The platform field should identify linux/amd64 on this route.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-01-image-single.png)

*Command output*

### Check the installed version

```powershell
docker run --rm --pull=never --network=none sha256:ea40be2c3fca0412a040e5df23f26f323f86a8b905f65fffb6bffd03b36d2fde version  # Check the installed version
```

The version line identifies the IncFinder program actually run. When shown, the executable path or image ID identifies the installation that supplied it.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-02-version-single.png)

*Command output*

### Download the example input

```powershell
curl.exe -fsSL -o $WORK\input\reads.fasta -w "%{filename_effective} %{size_download} bytes" http://127.0.0.1:18632/examples/reads.fasta  # Download the example input
```

The output names the saved FASTA file and gives the transfer size or checksum. Pass this same host file to the prediction command.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-05-input-single.png)

*Command output*

### Mount the input, model and result volume

```powershell
docker create --pull=never --network=none --platform linux/amd64 --mount type=bind,source=$MODEL_DIR,target=/models,readonly --mount type=bind,source=$WORK\input,target=/inputs,readonly --mount type=volume,target=/results -e INCFINDER_RUN_DIR=/tmp/incfinder-run sha256:ea40be2c3fca0412a040e5df23f26f323f86a8b905f65fffb6bffd03b36d2fde predict /inputs/reads.fasta -o /results/run-01 --model-dir /models --allow-encoder-drift  # Mount the input, model and result volume
```

docker create returns the new container ID. Its mount arguments identify the read-only input and model paths and the writable results location.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-06-create-single.png)

*Command output*

### Run the prediction

```powershell
docker start -a d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # Run the prediction
```

Use the printed run directory to open inc_results.csv and inc_predictions.xlsx. In the same directory, run_summary.json records the effective threshold mode and both forest cutoffs.

![First full screen](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-07-run-first.png)

*First full screen*

![Key output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-07-run-key.png)

*Key output*

![End of command](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-07-run-end.png)

*End of command*

### Read the container exit code

```powershell
docker inspect --format {{.State.ExitCode}} d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # Read the container exit code
```

docker inspect prints the exit code of the completed container. Zero means the prediction command completed successfully.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-08-status-single.png)

*Command output*

### Export reports to the host

```powershell
docker cp d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f:/results/run-01 $WORK\results\run-01  # Export reports to the host
```

docker cp copies the run directory from the container to the host path at the end of the command. Open the CSV and Excel there.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-09-export-single.png)

*Command output*

### Release the completed test container

```powershell
docker rm -v d5554059c966eb3fefd7e4a939fbdac1e3202168bcad22065fdbd1b779c6d29f  # Release the completed test container
```

Docker prints the removed test container ID. The exported report files remain in the host results directory.

![Command output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-10-finish-single.png)

*Command output*

### Open the result directory

```powershell
tree.com $WORK\results /A /F  # Open the result directory
```

Follow the run directory in the tree or listing to the four primary reports. When the CSV is printed, the two rows follow the FASTA input order.

![First full screen](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-11-reports-first.png)

*First full screen*

![Key output](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-11-reports-key.png)

*Key output*

![End of command](media/device-docker-cli-reuse-docker-cli-reuse-en-v2-en-11-reports-end.png)

*End of command*

</details>

<a id="docker-base"></a>
## Recover the pinned Docker base image

The registry returned HTTP 404 for the release-pinned Miniforge index during this test. Both clean engines loaded an archived copy that retained the original repository digest. If the registry serves the pinned digest, continue directly to the build.

Save the tested Linux/amd64 archive in the current working directory. This optional archive is available in the public repository. [miniforge-base.tar (203.23 MB)](https://github.com/chrisjack007/IncFinder_showcase/raw/refs/heads/main/docs/rc2/offline/miniforge-base.tar)

```bash
echo '6a031e19bf0e6aa42020078dec7df4f40121552dd3e514534731126540793da2  miniforge-base.tar' | sha256sum -c -  # Check the downloaded archive. Continue after OK.
```

```bash
docker image load --platform linux/amd64 -i miniforge-base.tar  # Load the amd64 variant into the target engine.
```

```bash
base=quay.io/condaforge/miniforge3@sha256:e41989536043cfed46b377c1b80622741ea91e03314e36119e0225f7cf1eb731  # Select the exact repository digest from the signed Dockerfile.
```

```bash
docker image inspect --format '{{.Os}}/{{.Architecture}} {{json .RepoDigests}}' "$base"  # Confirm linux/amd64 and the pinned digest on the destination.
```

<details markdown="1"><summary>Export an existing copy from another machine</summary>

```bash
docker image inspect --format '{{range .RepoDigests}}{{println .}}{{end}}' quay.io/condaforge/miniforge3:latest | grep -Fx "$base"  # Set base as above, then check the cached tag on the source machine.
```

```bash
docker image save -o miniforge-base.tar quay.io/condaforge/miniforge3:latest  # Export the checked image and transfer it to the target device.
```

A new export can have a different archive checksum. Compare its source and destination checksums, then inspect the pinned repository digest after loading.

</details>

The tested engines used a containerd image store. The platform option requires Docker API 1.48 or newer. [Docker image load](https://docs.docker.com/reference/cli/docker/image/load/) · [Docker image save](https://docs.docker.com/reference/cli/docker/image/save/)

<a id="candidate-install"></a>
## Install the native CLI candidate on Linux

<a id="install-before"></a>

### Inspect the workspace before installation

```bash
tree -L 1 .  # Inspect the workspace before installation.
```

The wheel, launcher and input are visible in the working directory.

![Terminal output](media/linux-prep-native-en-before-single.png)

*Terminal output*

<a id="install-venv"></a>

### Create a separate environment using the active rc2 dependencies

```bash
python -m venv --system-site-packages --symlinks incfinder-cli-env  # Create a separate environment using the active rc2 dependencies.
```

The new incfinder-cli-env directory holds the candidate interpreter and command entry point.

![Terminal output](media/linux-prep-native-en-venv-single.png)

*Terminal output*

<a id="install-activate"></a>

### Select the new environment in Bash

```bash
source incfinder-cli-env/bin/activate  # Select the new environment in Bash.
```

Subsequent Python and pip commands refer to the activated directory. Successful activation usually prints nothing.

![Terminal output](media/linux-prep-native-en-activate-single.png)

*Terminal output*

<a id="install-wheel"></a>

### Install the local candidate wheel

```bash
python -m pip install --no-deps --no-index --ignore-installed ./incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl  # Install the local candidate wheel.
```

The installation line identifies the local wheel and candidate version installed in this environment.

![Terminal output](media/linux-prep-native-en-wheel-single.png)

*Terminal output*

<a id="install-version"></a>

### Confirm the installed build

```bash
incfinder --version  # Confirm the installed build.
```

Check the full build number printed by the new incfinder executable.

![Terminal output](media/linux-prep-native-en-version-single.png)

*Terminal output*

<a id="install-after"></a>

### Inspect the new environment and its directories

```bash
tree -L 2 .  # Inspect the new environment and its directories.
```

Compare the new environment directory and its bin entries with the first tree.

![Terminal output](media/linux-prep-native-en-after-single.png)

*Terminal output*

<a id="install-config"></a>

### Locate the script settings and check the ct mode before prediction

```bash
bash incfinder-start.sh config show  # Locate the script settings and check the ct mode before prediction.
```

Read the path at the top of the output together with the entries for input, results and thresholds.

![Terminal output](media/linux-prep-native-en-config-single.png)

*Terminal output*

<a id="script-daily"></a>

### Use the signed release and current settings to type the two records

```bash
bash incfinder-start.sh run reads.fasta  # Use the signed release and current settings to type the two records.
```

The release launcher runs the input through its signed environment. Its RESULT_DIR line identifies this run.

![First full screen](media/linux-prep-native-en-daily-first.png)

*First full screen*

![Key output](media/linux-prep-native-en-daily-key.png)

*Key output*

![Completion](media/linux-prep-native-en-daily-end.png)

*Completion*

<a id="install-result-tree"></a>

### Find the run directory, CSV, workbook and summary after the analysis

```bash
tree -L 4 "$HOME/IncFinder/results"  # Find the run directory, CSV, workbook and summary after the analysis.
```

The tree expands the results root so you can find the four files inside the new run.

![First full screen](media/linux-prep-native-en-result-tree-first.png)

*First full screen*

![Key output](media/linux-prep-native-en-result-tree-key.png)

*Key output*

![Completion](media/linux-prep-native-en-result-tree-end.png)

*Completion*

<a id="native-captures"></a>
## Native Linux: A and B

<a id="live-version"></a>

### Check the installed candidate version

```bash
incfinder --version  # Check the installed candidate version.
```

The version suffix identifies the CLI candidate that provides first-time setup.

![Terminal output](media/linux-native-en-version-single.png)

*Terminal output*

<a id="live-setup"></a>

### Confirm the model, results root and preview choice for this build

```bash
incfinder setup  # Confirm the model, results root and preview choice for this build.
```

Press Enter to accept each displayed directory. The recorded example answers `y` to the version-specific research preview prompt.

![Terminal output](media/linux-native-en-setup-single.png)

*Terminal output*

<a id="live-settings"></a>

### Read the saved paths, version and preview choice

```bash
cat "$XDG_CONFIG_HOME/incfinder/native.json"  # Read the saved paths, version and preview choice.
```

The native.json file stores the two absolute directories and preview consent for this build.

![Terminal output](media/linux-native-en-settings-single.png)

*Terminal output*

<a id="live-a"></a>

### Analyze both records and write the reports to run-01

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # Analyze both records and write the reports to run-01.
```

The selected build prints the actual cutoff to standard error and the run record to standard output. Open the four files under `run-01/`.

![First full screen](media/linux-native-en-a-first.png)

*First full screen*

![Key output](media/linux-native-en-a-key.png)

*Key output*

![Completion](media/linux-native-en-a-end.png)

*Completion*

<a id="live-b"></a>

### Use the saved settings and create a new run directory

```bash
incfinder predict reads.fasta  # Use the saved settings and create a new run directory.
```

The run has its own directory under the results root saved during setup. The native profile supplies the model and preview choice.

![First full screen](media/linux-native-en-b-first.png)

*First full screen*

![Key output](media/linux-native-en-b-key.png)

*Key output*

![Completion](media/linux-native-en-b-end.png)

*Completion*

<a id="live-b-repeat"></a>

### Repeat the analysis and read its separate result path

```bash
incfinder predict reads.fasta  # Repeat the analysis and read its separate result path.
```

Compare the directory and run ID with the preceding run. Both identify a new prediction.

![First full screen](media/linux-native-en-b-repeat-first.png)

*First full screen*

![Key output](media/linux-native-en-b-repeat-key.png)

*Key output*

![Completion](media/linux-native-en-b-repeat-end.png)

*Completion*

<a id="live-results"></a>

### Inspect the sample identifiers and calls in the CSV

```bash
cut -d, -f2,3 run-01/inc_results.csv  # Inspect the sample identifiers and calls in the CSV.
```

The header names and Inc calls appear in the same order as reads.fasta. This view reads run-01/inc_results.csv.

![Terminal output](media/linux-native-en-results-single.png)

*Terminal output*

<a id="live-completion"></a>

### Enable Bash completion in this session

```bash
source <(incfinder completion bash)  # Enable Bash completion in this session.
```

Bash loads the completion definitions into this shell. Press Tab after incfinder to use them.

![Terminal output](media/linux-native-en-completion-single.png)

*Terminal output*

<a id="launcher-template-gallery"></a>
## Launcher inputs, configuration and thresholds

<a id="launcher-tree-before"></a>

### Inspect the input-only mixed directory before running the launcher

```bash
tree -L 2  # Inspect the input-only mixed directory before running the launcher.
```

The input and mixed directories show the single-file case and the directory containing separate formats.

![Terminal output](media/linux-launcher-templates-en-tree-before-single.png)

*Terminal output*

<a id="launcher-show-before"></a>

### Locate the launcher settings and read the default values

```bash
bash incfinder-start.sh config show  # Locate the launcher settings and read the default values.
```

Read the current results root and threshold mode from the launcher settings.

![Terminal output](media/linux-launcher-templates-en-show-before-single.png)

*Terminal output*

<a id="launcher-root"></a>

### Set the root for subsequent launcher results

```bash
bash incfinder-start.sh config results "$PWD/results/study-A"  # Set the root for subsequent launcher results.
```

This saves the host results root. Each subsequent call gets a separate run directory below it.

![Terminal output](media/linux-launcher-templates-en-root-single.png)

*Terminal output*

<a id="launcher-once"></a>

### Override the second-stage cutoff for one named input

```bash
bash incfinder-start.sh run "$PWD/input/reads.fasta" --threshold 0.5  # Override the second-stage cutoff for one named input.
```

The override is local to this call. Check the run summary inside the printed result directory.

![First full screen](media/linux-launcher-templates-en-once-first.png)

*First full screen*

![Key output](media/linux-launcher-templates-en-once-key.png)

*Key output*

![Completion](media/linux-launcher-templates-en-once-end.png)

*Completion*

<a id="launcher-export"></a>

### Export the saved per-class settings to an editable table

```bash
bash incfinder-start.sh config export cutoffs.tsv  # Export the saved per-class settings to an editable table.
```

The exported table contains one cutoff per Inc label.

![Terminal output](media/linux-launcher-templates-en-export-single.png)

*Terminal output*

<a id="launcher-before"></a>

### Inspect the original IncFIB cutoff

```bash
head -n 5 cutoffs.tsv  # Inspect the original IncFIB cutoff.
```

Read the IncFIB row before editing.

![Terminal output](media/linux-launcher-templates-en-before-single.png)

*Terminal output*

<a id="launcher-edit"></a>

### Change IncFIB in the exported project file

```bash
sed -i 's/IncFIB\t0.43$/IncFIB\t0.50/' cutoffs.tsv  # Change IncFIB in the exported project file.
```

Only the selected IncFIB entry changes in cutoffs.tsv.

![Terminal output](media/linux-launcher-templates-en-edit-single.png)

*Terminal output*

<a id="launcher-import"></a>

### Save the edited table for subsequent files

```bash
bash incfinder-start.sh config import cutoffs.tsv  # Save the edited table for subsequent files.
```

The launcher saves the new table for subsequent file runs.

![Terminal output](media/linux-launcher-templates-en-import-single.png)

*Terminal output*

<a id="launcher-show-after"></a>

### Read back the active custom mode and destination

```bash
bash incfinder-start.sh config show  # Read back the active custom mode and destination.
```

The settings now identify the imported table and saved results root.

![First full screen](media/linux-launcher-templates-en-show-after-first.png)

*First full screen*

![Key output](media/linux-launcher-templates-en-show-after-key.png)

*Key output*

![Completion](media/linux-launcher-templates-en-show-after-end.png)

*Completion*

<a id="launcher-loop"></a>

### Run each FASTA or compressed FASTQ using the saved table

```bash
(set -e; for f in mixed/*; do bash incfinder-start.sh run "$f"; done)  # Run each FASTA or compressed FASTQ using the saved table.
```

Each input has a separate run directory. For custom cutoffs the launcher also prints a review directory.

![First full screen](media/linux-launcher-templates-en-loop-first.png)

*First full screen*

![Key output](media/linux-launcher-templates-en-loop-key.png)

*Key output*

![Completion](media/linux-launcher-templates-en-loop-end.png)

*Completion*

<a id="launcher-after"></a>

### Find three run directories and the two separate custom reviews

```bash
tree -L 1 results/study-A  # Find three run directories and the two separate custom reviews.
```

The run and review directories beneath study-A locate the original and adjusted reports.

![Terminal output](media/linux-launcher-templates-en-after-single.png)

*Terminal output*

<a id="launcher-reset"></a>

### Restore the release class cutoffs

```bash
bash incfinder-start.sh config threshold ct  # Restore the release class cutoffs.
```

This selects the release class-specific cutoffs for later calls.

![Terminal output](media/linux-launcher-templates-en-reset-single.png)

*Terminal output*

<a id="launcher-show-reset"></a>

### Confirm ct and the chosen project results root

```bash
bash incfinder-start.sh config show  # Confirm ct and the chosen project results root.
```

The saved threshold mode is ct again.

![Terminal output](media/linux-launcher-templates-en-show-reset-single.png)

*Terminal output*

<a id="research-gallery"></a>
## Two-stage thresholds in the Linux research build

<a id="research-before"></a>

### Inspect the directory before unpacking

```bash
tree -L 1  # Inspect the directory before unpacking.
```

This directory initially contains the research installation archive.

![Terminal output](media/linux-research-en-before-single.png)

*Terminal output*

<a id="research-unpack"></a>

### Extract the local research kit here

```bash
python3 -m zipfile -e incfinder-research-kit.zip .  # Extract the local research kit here.
```

The archive expands here. The next tree locates install.sh, the examples and the configuration files.

![Terminal output](media/linux-research-en-unpack-single.png)

*Terminal output*

<a id="research-before-install"></a>

### Find the installer, input, model-cutoff table and configuration

```bash
tree -L 2  # Find the installer, input, model-cutoff table and configuration.
```

Locate the installer, study.toml and thresholds.tsv before creating the environment.

![Terminal output](media/linux-research-en-before-install-single.png)

*Terminal output*

<a id="research-install"></a>

### Install the research build in its own environment

```bash
bash install.sh  # Install the research build in its own environment.
```

The research installer prints the candidate version and environment location.

![Terminal output](media/linux-research-en-install-single.png)

*Terminal output*

<a id="research-after-install"></a>

### Find the new environment next to the inputs

```bash
tree -L 1  # Find the new environment next to the inputs.
```

The new environment appears alongside the input and project files.

![Terminal output](media/linux-research-en-after-install-single.png)

*Terminal output*

<a id="research-activate"></a>

### Select the installed research command in this terminal

```bash
source incfinder-research-env/bin/activate  # Select the installed research command in this terminal.
```

The current shell now resolves incfinder from the research environment.

![Terminal output](media/linux-research-en-activate-single.png)

*Terminal output*

<a id="research-setup"></a>

### Save the model path and choose whether to accept preview encoding

```bash
incfinder setup  # Save the model path and choose whether to accept preview encoding.
```

Press Enter to accept each displayed directory. The recorded example answers `y` to the version-specific research preview prompt.

![Terminal output](media/linux-research-en-setup-single.png)

*Terminal output*

<a id="research-config"></a>

### Read the input, output and threshold settings

```bash
cat study.toml  # Read the input, output and threshold settings.
```

Read the path at the top of the output together with the entries for input, results and thresholds.

![Terminal output](media/linux-research-en-config-single.png)

*Terminal output*

<a id="research-table-before"></a>

### Inspect the threshold table before editing it

```bash
head -n 5 thresholds.tsv  # Inspect the threshold table before editing it.
```

Each data row pairs an Inc label with its cutoff. Record the initial IncFIB value.

![Terminal output](media/linux-research-en-table-before-single.png)

*Terminal output*

<a id="research-default"></a>

### Run the files in input/ with the default cutoffs

```bash
incfinder research  # Run the files in input/ with the default cutoffs.
```

The batch summary identifies the input, the rc2 reference and the paired research result directory.

![First full screen](media/linux-research-en-default-first.png)

*First full screen*

![Key output](media/linux-research-en-default-key.png)

*Key output*

![Completion](media/linux-research-en-default-end.png)

*Completion*

<a id="research-after-default"></a>

### Locate the new run after using default input and output

```bash
tree -L 2 results  # Locate the new run after using default input and output.
```

One run directory contains a separate file directory for each accepted input.

![Terminal output](media/linux-research-en-after-default-single.png)

*Terminal output*

<a id="research-explicit"></a>

### Use a named file and directory and set both cutoffs for this run

```bash
incfinder research input/reads.fasta -o results/trial --stage1 0.3 --stage2 0.5  # Use a named file and directory and set both cutoffs for this run.
```

The explicit cutoffs apply to the research comparison under results/trial. The sibling reference uses rc2 defaults.

![First full screen](media/linux-research-en-explicit-first.png)

*First full screen*

![Key output](media/linux-research-en-explicit-key.png)

*Key output*

![Completion](media/linux-research-en-explicit-end.png)

*Completion*

<a id="research-read"></a>

### Read each record’s two gates, newly scored flag and both calls

```bash
cut -f 2,5-9 results/trial/file-0001/research/comparison.tsv  # Read each record’s two gates, newly scored flag and both calls.
```

Read one row per input record across the reference and research columns.

![Terminal output](media/linux-research-en-read-single.png)

*Terminal output*

<a id="research-edit"></a>

### Set IncFIB to 0.50 in the project copy of the table

```bash
sed -i 's/IncFIB\t0.43$/IncFIB\t0.50/' thresholds.tsv  # Set IncFIB to 0.50 in the project copy of the table.
```

This edits the IncFIB row of the threshold table used by study.toml.

![Terminal output](media/linux-research-en-edit-single.png)

*Terminal output*

<a id="research-table-after"></a>

### Check the value saved for IncFIB

```bash
grep -w IncFIB thresholds.tsv  # Check the value saved for IncFIB.
```

Compare the saved IncFIB value with the earlier table before launching the batch.

![Terminal output](media/linux-research-en-table-after-single.png)

*Terminal output*

<a id="research-batch"></a>

### Apply one project policy to separate FASTA and compressed FASTQ files

```bash
incfinder research --config study.toml  # Apply one project policy to separate FASTA and compressed FASTQ files.
```

The project file selects two separate inputs and a shared threshold table. The summary lists each input and result location.

![First full screen](media/linux-research-en-batch-first.png)

*First full screen*

![Key output](media/linux-research-en-batch-key.png)

*Key output*

![Completion](media/linux-research-en-batch-end.png)

*Completion*

<a id="research-after-batch"></a>

### Locate both file directories and their separate reference and research results

```bash
tree -L 3 project-results  # Locate both file directories and their separate reference and research results.
```

The file-0001 and file-0002 directories each contain a reference and research comparison.

![Terminal output](media/linux-research-en-after-batch-single.png)

*Terminal output*

<a id="research-effective"></a>

### Read the actual reference and research cutoffs for IncFIB

```bash
grep -w IncFIB project-results/run-*/file-0001/research/thresholds.tsv  # Read the actual reference and research cutoffs for IncFIB.
```

The report in the run directory records the actual cutoff inherited from the project configuration.

![Terminal output](media/linux-research-en-effective-single.png)

*Terminal output*

[Native Linux A/B and paired research runs: run IDs, effective cutoffs and report hashes](data/linux-candidate-runs.json)

<a id="device-measurements"></a>
## What was measured on each device

| Route | Entered commands | Preparation (s) | File run (s) | Measured traffic | First report directory |
| --- | --- | --- | --- | --- | --- |
| [Native Linux · Native CLI · New device](tutorial.en.md#linux-cli-fresh) | 12 | 17,715.4 | 255.1 | 27.27 GB (TLS) | `results/run-01` |
| [Native Linux · Native CLI · Reuse](tutorial.en.md#linux-cli-reuse) | 6 | 89.3 | 196.9 | — | `results/run-01` |
| [Native Linux · Launcher · New device](tutorial.en.md#linux-script-fresh) | 17 | 22,415.9 | 274.8 | ≥ 17.31 GB (TLS) / 1.07 GB (direct payload) | `home/IncFinder/results/v0.5.0rc2/linux/run-20261126-214813-cd50d4e7b037` |
| [Native Linux · Launcher · Reuse](tutorial.en.md#linux-script-reuse) | 9 | 237.9 | 150.4 | — | `home/IncFinder/results/v0.5.0rc2/linux/run-20261126-143640-aa7fbcc2f438` |
| [Docker · Native CLI · New device](tutorial.en.md#docker-cli-fresh) | 12 | 11,954.6 | 546.7 | ≥ 29.10 GB (RX) | `results/run-01` |
| [Docker · Native CLI · Reuse](tutorial.en.md#docker-cli-reuse) | 9 | 1.6 | 259.0 | — | `results/run-01` |
| [Docker · Launcher · New device](tutorial.en.md#docker-script-fresh) | 12 | 12,847.8 | 519.7 | ≥ 29.09 GB (RX) | `home/IncFinder/results/v0.5.0rc2/docker/run-20261126-194031-3df9c306f4d6` |
| [Docker · Launcher · Reuse](tutorial.en.md#docker-script-reuse) | 8 | 328.3 | 231.9 | — | `results/run-20261126-145152-e9025656242c` |

Each row follows one actual installation through to a verified file run. Counts include retries and inspection commands. Report paths are relative to that session’s working directory. TLS counts encrypted bytes from the measured official transfers. RX covers the dedicated engine interface.

<details markdown="1"><summary>All sessions, command counts and transfer measurements</summary>

| Route | Session | Passed / entered | Preparation (s) | Prediction (s) | Metered HTTP payload | Private Docker RX (B) |
| --- | --- | --- | --- | --- | --- | --- |
| Native Linux · Native CLI · New device | `linux-cli-fresh-en` | 4/5 | 135.369 | — | 815592 B | — |
| Native Linux · Native CLI · New device | `linux-cli-fresh-continue2` | 5/7 | 17580.067 | 255.12 | — | — |
| Native Linux · Native CLI · Reuse | `linux-cli-reuse-r2` | 6/6 | 89.289 | 196.95 | — | — |
| Native Linux · Launcher · New device | `linux-script-fresh-en2` | 9/17 | 22415.875 | 274.817 | 1521749 B | — |
| Native Linux · Launcher · Reuse | `linux-script-reuse-zh2` | 9/9 | 235.55 | 147.085 | 1521778 B | — |
| Native Linux · Launcher · Reuse | `linux-script-reuse-en2` | 9/9 | 237.937 | 150.416 | 1521749 B | — |
| Docker · Native CLI · New device | `docker-cli-fresh-en` | 3/4 | 189.328 | — | 815592 B | — |
| Docker · Native CLI · New device | `docker-cli-fresh-en-v3` | 4/5 | 921.31 | — | 815592 B | — |
| Docker · Native CLI · New device | `docker-cli-fresh-local-en` | 11/12 | 11954.65 | 546.716 | 817430 B | 29097130778 |
| Docker · Native CLI · Reuse | `docker-cli-reuse-en-v2` | 9/9 | 1.594 | 259.005 | 1838 B | — |
| Docker · Launcher · New device | `docker-script-fresh-zh2` | 5/6 | 24.438 | — | 1521778 B | — |
| Docker · Launcher · New device | `docker-script-fresh-zh-v3` | 5/6 | 905.575 | — | 1521778 B | — |
| Docker · Launcher · New device | `docker-script-fresh-local-zh` | 10/12 | 12847.756 | 519.717 | 1522132 B | 29087835341 |
| Docker · Launcher · Reuse | `docker-script-reuse-zh-CN-v2` | 8/8 | 332.267 | 237.077 | 1569958 B | — |
| Docker · Launcher · Reuse | `docker-script-reuse-en-v2` | 8/8 | 328.257 | 231.927 | 1569943 B | — |

</details>

Each submitted command line counts as one entry, including a shell loop. Preparation sums the timed setup and verification commands, including the bundled demo when it runs inside install. Prediction covers the subsequent file run. Each row identifies one session. The command receipts list individual attempts and exit codes. A dash indicates that the corresponding bytes or time were not measured.

The four fresh installations shared network bandwidth. The two local Docker engines shared physical memory and took turns running predictions. Any wait for memory is listed separately in the session record.

TLS figures cover the release and model connections actually metered. There is no separate byte count for Conda dependencies. For a reuse session without a network counter, consult the installation summary for the environment, image or models that were reused.

The ≥ sign denotes a lower bound. One native Linux launcher transfer lost its final TLS counter. Direct payload counts only bytes appended to the original encoder download and verified by its full SHA-256. Docker totals combine the last saved interface count with the count after the original disk was reattached. One interrupted file prediction has a log and no exit time. File-run seconds cover the completed prediction.

A native A run requires an input path, a new output path and preview consent. A launcher run needs the input path. Reuse also requires selecting the installed environment or image and the model directory or volume. The launcher install reports its first run under RESULT_DIR; native A puts it directly under -o.

For the dedicated Docker engines, RX counts all incoming interface bytes from engine creation, including protocol overhead and retries. The run records separately identify the offline base archive, verified model size, RF payload and any TLS-only counters. These figures cover different parts of the transfer and must not be added together.

After prediction, the model volumes including their retained download caches occupied native CLI 54.71 GB / launcher 54.71 GB. The image and reports use separate storage.

[Measured sessions](data/device-routes.json) · [Command receipts](data/device-steps.tsv)

<a id="route-results"></a>
## Read and verify the reports

The two records in the example are 889 and 901 bp. With `ct`, the first passes the gate and has `IncFIA;IncFIB;IncFII`. The second is `Inc Unclassified`.

Download the four files from the identified reference A run. Each new run writes its own four files to the directory shown by the command. [`inc_results.csv`](examples/reports/inc_results.csv) · [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) · [`probabilities.npz`](examples/reports/probabilities.npz) · [`run_summary.json`](examples/reports/run_summary.json)

The command images replay measured terminal output. Private workstation paths are shortened to $WORK, $ENV_PREFIX, $MODEL_DIR or $HOME. The recorded exit status applies even when a download or build failed. The Linux candidate galleries use live terminal captures.

[Measured command durations and exit codes](data/device-steps.tsv) · [Preparation, transfer counts and prediction times](data/device-routes.json) · [Probability differences and report hashes](data/device-runs.json)
