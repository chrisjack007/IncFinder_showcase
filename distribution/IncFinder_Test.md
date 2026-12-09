# IncFinder_Test on Linux

The lightweight evaluation uses the existing distribution and engine suites. Main-targeted PRs and pushes to main each get the `IncFinder_Test Linux premerge` check. Feature branch pushes rely on the PR workflow. The checked identity is the checkout's SHA and tree, including the GitHub-created test merge commit for PRs. The report also records the local overlay digest and workflow run and attempt.

## Run it locally

From a Linux checkout with Git, Bash, OpenSSH, and Conda available, create a disposable environment. Keep the output directory outside the checkout.

```bash
work=$(mktemp -d)
conda env create \
  --prefix "$work/test-env" \
  --file NT_V3_650M_TSRF_SW/environments/ci-tests.yml
conda run --prefix "$work/test-env" \
  python -m pip install Markdown==3.8
conda run --no-capture-output --prefix "$work/test-env" \
  python -B distribution/incfinder_test.py local \
  --sha "$(git rev-parse HEAD)" \
  --output "$work/assessment"
```

Read `report.md` and `receipt.json` in the assessment directory. Each test suite runs once; its separate log and raw receipt are saved alongside the report. The launcher and generated guides are checked in the same evaluation. The CI summary also publishes these artifacts per attempt. Rerun all jobs to regenerate both receipts for a new attempt.

## Interpret the result

For a failed assessment, inspect the per-case outcomes and receipt errors in `receipt.json`. The [gate tests](test_incfinder_gate.py) exercise verdicts, exit codes, duplicate or missing cases, and the score when evidence is incomplete.

The fixed Linux contract in [incfinder_test_contract.json](incfinder_test_contract.json) lists the stable case IDs, inputs, independent expectations, and points attached to each requirement. Requirements earn points only when all their cases pass. The score is N/A with incomplete evidence. This job gates the lightweight software and frozen-output contract. The official fixed comparison for installation remains [v0.5.0rc2-linux.2](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.2). Release installation, inference with authorized models, and native Ubuntu 22.04.5 LTS / x86-64 / glibc 2.35 performance are separate evidence. For a change affecting those paths, follow [the release verification procedure](RELEASE.md) for the affected installation route and exact artifact or inputs.

Main branch enforcement is configured in GitHub. Use `IncFinder_Test Linux premerge` as the required check after verifying its real wrong-result, omitted-case, and passing PR runs.
