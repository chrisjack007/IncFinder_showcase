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
  python -m pip install Markdown==3.8 zstandard==0.25.0 -r distribution/ci-tools.txt
conda run --no-capture-output --prefix "$work/test-env" \
  python -B distribution/incfinder_test.py local \
  --sha "$(git rev-parse HEAD)" \
  --output "$work/assessment"
```

Read `report.md` and `receipt.json` in the assessment directory. Each test suite runs once; its separate log and raw receipt are saved alongside the report. The launcher and generated guides are checked in the same evaluation. The CI summary also publishes these artifacts per attempt. Rerun all jobs to regenerate both receipts for a new attempt.

## Interpret the result

- **PASS (0)** means all required cases ran exactly once and passed, the current suite receipts match, and both upstream jobs passed.
- **BLOCKED (1)** means a test assertion failed. A conclusive assertion counts as evidence even when it fails.
- **INCOMPLETE (2)** means there is no conclusive result for one or more requirements. Examples include a skipped or omitted required case, a discovery error, a missing or stale receipt, or a failed upstream job without a conclusive test failure. If a conclusive failure and missing evidence coexist, the result is BLOCKED and the score is N/A.

The fixed Linux contract in [incfinder_test_contract.json](incfinder_test_contract.json) lists the stable case IDs, inputs, independent expectations, and points attached to each requirement. Requirements earn points only when all their cases pass. The score is N/A with incomplete evidence. This job gates the lightweight software and frozen-output contract. The official fixed comparison for installation remains [v0.5.0rc2-linux.2](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.2). Release installation, inference with authorized models, and native Ubuntu 22.04.5 LTS / x86-64 / glibc 2.35 performance are separate evidence. For a change affecting those paths, follow [the release verification procedure](RELEASE.md) for the affected installation route and exact artifact or inputs.

Main branch enforcement is configured in GitHub. Use `IncFinder_Test Linux premerge` as the required check after verifying its real wrong-result, omitted-case, and passing PR runs.

## Where to start

| Behavior | Production entry point | Test or independent check |
| --- | --- | --- |
| Prediction, short files and protected directories | `ntv3_tsrf/api.py`, `prediction_inputs.py` and `resources.py` | `tests/test_candidate_contracts.py` |
| Segmentation and input QC | `fragment_rules.py` shared by `length_mode.py` and `input_length_qc.py` | `tests/test_input_length_qc.py` |
| Thresholds, recovery and incomplete rows | `decision_rules.py`, `classify.py`, `recover.py` and `weighted_aggregate.py` | `distribution/aggregate_inc_scores.py` keeps independent arithmetic |
| GPU precision and Run replay | `reference_example.py`, `api.py`, `embedding.py`, `reproduction.py` | [Independent double runs](repeatability.py) and a separate example replay |
| Versions, active guides and packaging | [Release identity](native_release.json), [templates](guide_sources/conda/), [builder](../NT_V3_650M_TSRF_SW/packaging/README.md) | [Guide tests](test_result_guides.py) and [release checks](RELEASE.md) |

Engine paths are relative to `NT_V3_650M_TSRF_SW` or its `ntv3_tsrf` package. Edit templates before generating pages. Keep the public homepage at `homepage_tag` until the new version is published.

Local evaluation and the CI engine job use the same static checks. To run just those checks from the checkout with the environment above:

```bash
conda run --prefix "$work/test-env" \
  python -B distribution/incfinder_test.py quality \
  --output "$work/static"
```

See `quality.json` and the five logs in that directory. A missing checker gives `NOT_RUN`, a nonzero checker gives `FAIL`. Both prevent success. The Ruff scopes are in the engine [pyproject.toml](../NT_V3_650M_TSRF_SW/pyproject.toml) and [distribution config](ruff.toml). Mypy has its own narrower list in the engine pyproject. Hosted workflow status is separate from local test results.
