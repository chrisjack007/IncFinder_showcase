"""Generate the Linux CLI reference and check the commands in the reader guides."""

import argparse
import contextlib
import inspect
import io
import json
from pathlib import Path
import re
import shlex
import sys


ENGINE = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
sys.path.insert(0, str(ENGINE))
from ntv3_tsrf import __version__
from ntv3_tsrf.api import predict
from ntv3_tsrf.cli import build_parser
from ntv3_tsrf.result_layout import relative
from ntv3_tsrf.output_metadata import CURRENT_SCHEMA_VERSION, INPUT_ANNOTATIONS, RESULT_FILES


def _default_text(value):
    if value is inspect.Parameter.empty:
        return "required"
    if isinstance(value, tuple):
        return ",".join(value)
    if value is None:
        return "—"
    return str(value)


def cli_reference(tag):
    top, _ = build_parser()
    defaults = inspect.signature(predict).parameters
    lines = [
        '<a id="cli-reference"></a>',
        "",
        "## CLI reference / 命令参考",
        "",
        "Generated from the CLI parser and the public prediction API. An em dash means no explicit default value. "
        "下表来自实际 CLI 声明与预测 API 的签名。横线表示没有显式默认值。",
        "",
    ]

    def visit(parser, name):
        lines.extend(
            [
                "",
                f"### `{name}`",
                "",
                "| Argument | Choices | Default | Meaning |",
                "|---|---|---|---|",
            ]
        )
        subcommands = {}
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                subcommands.update(action.choices)
                continue
            if action.help == argparse.SUPPRESS:
                continue
            default = action.default
            if name == "incfinder predict" and action.dest == "output" and not action.required:
                # The CLI allocates a run directory before calling the lower-level API.
                default = None if action.default == argparse.SUPPRESS else action.default
            elif name == "incfinder predict" and action.dest in defaults:
                default = defaults[action.dest].default
            elif action.dest == "dry_run":
                default = False
            elif action.required:
                default = inspect.Parameter.empty
            elif default == argparse.SUPPRESS:
                default = None
            names = ", ".join(action.option_strings) or action.dest
            choices = ", ".join(map(str, action.choices)) if action.choices else "—"
            meaning = action.help or "—"
            if action.dest == "input":
                default = None  # The alternative positional or named input is required.
            lines.append(
                f"| `{names}` | {choices} | {_default_text(default)} | {meaning.replace(chr(124), '&#124;')} |"
            )
        if subcommands:
            lines.extend(
                ["", "Subcommands / 子命令：" + ", ".join(f"`{key}`" for key in subcommands)]
            )
        for key, child in subcommands.items():
            visit(child, f"{name} {key}")

    visit(top, "incfinder")
    return "\n".join(lines)


# Length, CLI maximum (None uses the prediction API default), opt-in and expected decision.
LENGTH_EXAMPLES = (
    (150, None, False, False),
    (150, None, True, True),
    (200, None, False, True),
    (10000, None, False, True),
    (100000, None, True, False),
    (100000, 100000, False, False),
    (100000, 100000, True, True),
)


def length_table(lang):
    default = inspect.signature(predict).parameters["max_length"].default
    title = (
        "| Length (bp) | Length options | Length check |"
        if lang == "en"
        else "| 输入长度（bp） | 长度参数 | 长度检查 |"
    )
    lines = [title, "|---:|---|---|"]
    for size, limit, allow, accepted in LENGTH_EXAMPLES:
        flags = [f"`--max-length {limit}`"] if limit is not None else []
        if allow:
            flags.append("`--allow-out-of-domain`")
        options = " ".join(flags) or (
            f"default ({default})" if lang == "en" else f"默认（{default}）"
        )
        verdict = (
            ("pass" if accepted else "reject") if lang == "en" else ("通过" if accepted else "拒绝")
        )
        lines.append(f"| {size} | {options} | {verdict} |")
    return "\n".join(lines)


def resource_table(data, lang):
    heading = (
        "| Length (bp) | Runs | Wall time (s) | Peak RSS (GB) | Peak TMPDIR (KiB) | bp/s | Stage 2 model pages resident before run (%) |"
        if lang == "en"
        else "| 长度（bp） | 运行数 | 耗时（秒） | 峰值 RSS（GB） | 临时盘峰值（KiB） | bp/s | 运行前第二层模型页驻留率（%） |"
    )
    lines = [heading, "|---:|---:|---:|---:|---:|---:|---:|"]
    for size in sorted({m["length_bp"] for m in data["measurements"]}):
        rows = [m for m in data["measurements"] if m["length_bp"] == size]
        columns = [
            [m["wall_s"] for m in rows],
            [m["rss_bytes"] / 1e9 for m in rows],
            [m["tmp_bytes"] / 1024 for m in rows],
            [m["bp_per_s"] for m in rows],
            [100 * m["resident_fraction"]["rf/stage2.joblib"] for m in rows],
        ]
        bounds = [f"{min(values):.2f}–{max(values):.2f}" for values in columns]
        lines.append("| " + " | ".join([str(size), str(len(rows)), *bounds]) + " |")
    return "\n".join(lines)


def sidecar_table(lang):
    english = lang == "en"
    lines = [
        (
            f"New runs from this source tree (engine `{__version__}`) use output schema "
            f"{CURRENT_SCHEMA_VERSION}. For existing files, read `output_schema_version`, "
            "`classification_policy_id` and `output_contract_sha256`. "
            "`metadata_schema_version=1` describes the companion file itself."
            if english
            else f"本源码对应的引擎 `{__version__}` 新建运行使用输出 schema {CURRENT_SCHEMA_VERSION}。"
            "读取已有结果时，核对 `output_schema_version`、`classification_policy_id` "
            "和 `output_contract_sha256`。`metadata_schema_version=1` 表示元数据文件自身的格式。"
        ),
        "",
        "| Result file | Companion when exported |"
        if english
        else "| 结果文件 | 导出时生成的元数据文件 |",
        "|---|---|",
    ]
    lines.extend(
        f"| `{relative(name)}` | `{relative(name + '.metadata.json')}` |" for name in RESULT_FILES
    )
    note = (
        (
            f"`{relative(INPUT_ANNOTATIONS)}` is bound by SHA-256 in `details/07_provenance/artifact_manifest.json`. "
            "Verify its digest. Join the four CSVs by zero-based `row_index` within the same run. "
            "Weighted runs index scored fragments here, including failed rows. "
            "An XLSX companion exists only when the workbook was published."
        )
        if english
        else (
            f"`{relative(INPUT_ANNOTATIONS)}` 的 SHA-256 记录在 `details/07_provenance/artifact_manifest.json`。"
            "核对摘要后，按同一次运行中从 0 开始的 `row_index` 连接上述四张 CSV。"
            "加权模式按送入评分的片段编号，包括失败行。工作簿发布成功时才有 XLSX 元数据文件。"
        )
    )
    arrays = json.loads((ENGINE / "config/output_contract.json").read_bytes())["decision_arrays"]
    lines.extend(
        [
            "",
            note,
            "",
            "| NPZ decision array | Complete run | Partial failure |"
            if english
            else "| NPZ 判定数组 | 全部评分完成 | 部分评分失败 |",
            "|---|---|---|",
        ]
    )
    for key in ("gate", "labels", "external_unclassified", "external_classified"):
        normal = arrays["normal"][key]
        partial = arrays["partial_failure"][key]
        lines.append(f"| `{key}` | `{normal}` | `{partial}` |")
    return "\n".join(lines)


def _check_source_steps(steps, tag):
    """Both source routes must select the same tag and produce the same helper path."""
    repo = "https://github.com/chrisjack007/IncFinder_showcase"
    expected = {
        "clone": ["git", "clone", "--branch", tag, "--depth", "1", repo + ".git", "source"],
        "zip-download": [
            "curl",
            "--fail",
            "--location",
            "--show-error",
            "--output",
            "IncFinder.zip",
            f"{repo}/archive/refs/tags/{tag}.zip",
        ],
        "unzip": [
            "python3",
            "-m",
            "zipfile",
            "-e",
            "IncFinder.zip",
            ".",
            "&&",
            "mv",
            "-T",
            "IncFinder_showcase-" + tag.removeprefix("v"),
            "source",
        ],
    }
    for name, command in expected.items():
        if name not in steps or shlex.split(steps[name][2].replace("\\\n", " ")) != command:
            raise ValueError(f"{name}: expected the source for {tag} under source/")
    helper = f"cp source/docs/guides/{tag}/prepare-release.sh . &&"
    if "helper" not in steps or steps["helper"][2].splitlines()[0] != helper:
        raise ValueError(f"Expected the installer from the {tag} source tree")


def tutorial_steps(text, tag, *, internal=False):
    """Verify ordered step prerequisites and commands using the release's real parser."""
    parser, _ = build_parser(internal=internal)
    steps = {}
    markers = r"<!-- step:([\w-]+) needs:([\w,/-]+) expect:([^\n]+?) -->\n\n```bash\n(.*?)\n```"
    for step, needs, expect, script in re.findall(markers, text, re.DOTALL):
        if step in steps or any(
            key not in steps and key != "setup" for key in re.split("[,/]", needs)
        ):
            raise ValueError(f"{step}: repeated step or unknown prerequisite {needs}")
        if not expect.strip():
            raise ValueError(f"{step}: missing expected result")
        steps[step] = (needs, expect, script)
        for line in script.replace("\\\n", " ").splitlines():
            if line.strip().startswith("incfinder "):
                words = shlex.split(line)
                for stop in ("|", ">", "2>", "&&"):
                    if stop in words:
                        words = words[: words.index(stop)]
                with contextlib.redirect_stderr(io.StringIO()):
                    try:
                        parser.parse_args(words[1:])
                    except SystemExit as exc:
                        raise ValueError(f"{step}: CLI rejected {line}") from exc
    if len(steps) != text.count("```bash\n") or len(steps) != text.count("<!-- step:"):
        raise ValueError("Each Bash block needs a unique step, prerequisites and expected result")
    if "clone" in steps or "zip-download" in steps:
        _check_source_steps(steps, tag)
    for anchor in re.findall(r"\]\(#([\w-]+)\)", text):
        if f'id="{anchor}"' not in text:
            raise ValueError(f"Missing tutorial anchor: {anchor}")
    # Earlier release links appear in the history section, after the current workflow.
    current = re.split(
        r"(?m)^## (?:Earlier releases|早期版本|历史版本|早期发行版)\s*$", text, maxsplit=1
    )[0]
    for candidate in re.findall(r"/releases/download/(v[\w.-]+)", current):
        if candidate != tag:
            raise ValueError(f"Download URL uses {candidate}, expected {tag}")
    for ref in re.findall(
        r"raw\.githubusercontent\.com/chrisjack007/IncFinder_showcase/([^/]+)/", current
    ):
        if ref != tag:
            raise ValueError(f"Wrong installer version {ref}")
    return steps
