# Local and hosted test coverage / 本地与托管测试覆盖

The integration branch `codex/incfinder-unified-60-20261212` runs the read-only distribution and engine checks on push. Use a complete checkout of the same commit on both sides. Keep distribution/, NT_V3_650M_TSRF_SW/ (including tests, config and packaging), provenance/, docs/ and the root version files together. A wheel or an isolated tests directory cannot stand in for this checkout.

本地和托管侧分别保留同一提交的完整检出。引擎测试会引用仓库外层的配套工具，分发测试需要模板、活动文档和测试合同。不要只复制 tests。按 .github/workflows/distribution.yml 中的依赖分别准备两个测试环境。

The existing suite runner discovers test_*.py under distribution/ and NT_V3_650M_TSRF_SW/tests/. Compare one local receipt.json with the corresponding GitHub Actions receipt.json from the same suite and source tree. Obtain the hosted artifact independently and check the run and attempt before use.

在仓库根目录执行下列命令。两个路径分别指向本地和托管任务的同类 receipt.json。请单独核实下载来源、提交号、运行编号和尝试次数。工具只检查所列用例，不证明回执来源。

```bash
python -B distribution/compare_suite_receipts.py \
  "$local_receipt" \
  "$hosted_receipt"
```

| Exit | Meaning / 含义 |
|---|---|
| 0 | Selected cases discovered once, executed once and passed on both sides / 两侧选定项都通过 |
| 1 | Missing, duplicate, skipped or unsuccessful case / 有缺失、重复、跳过或未通过 |
| 2 | Invalid or incomparable receipts / 输入无效或身份不一致 |

Engine checks cover recovery, archive identity and missing parameters, batch preflight, interrupted receipts and row units. Distribution checks cover independent runs, file integrity and portable package metadata. Install the same pinned zstandard dependency as the distribution job. See REQUIRED in compare_suite_receipts.py for exact IDs. The test_suite_parity.py module checks that these names still exist.

独立套件使用 `local`，完整运行使用 `local-` 加 32 位小写十六进制标识。托管回执使用数字运行编号。两端的运行尝试次数均须为正整数。分发测试须按工作流安装 `zstandard==0.25.0` 并执行打包元数据检查。对账结果单列平台和解释器。选定用例通过不证明所有测试等价。托管分发任务、候选包安装、实机运行和签名后下载验证分别留证。本次仅为 `codex/incfinder-unified-60-20261212` 额外启用推送检查，运行只读的分发与引擎测试。没有对应回执时保持未验证。
