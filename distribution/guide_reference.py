"""Generate the Linux CLI reference and check the commands in the reader guides."""

import argparse
import contextlib
import inspect
import io
from pathlib import Path
import re
import shlex
import sys


ENGINE = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
sys.path.insert(0, str(ENGINE))
from ntv3_tsrf.api import predict
from ntv3_tsrf.cli import build_parser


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
        "## CLI reference / 命令参考",
        "",
        "Generated from the CLI parser and the public prediction API. An em dash means no explicit default value. "
        "下表来自实际 CLI 声明与预测 API 的签名。横线表示没有显式默认值。",
        "",
        f"[Research workflow / 科研结果与复现](https://github.com/chrisjack007/IncFinder_showcase/blob/{tag}/docs/guides/{tag}/research.md)",
    ]

    def visit(parser, name):
        lines.extend(["", f"### `{name}`", "", "| Argument | Choices | Default | Meaning |",
                      "|---|---|---|---|"])
        subcommands = {}
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                subcommands.update(action.choices)
                continue
            if action.help == argparse.SUPPRESS:
                continue
            default = action.default
            if name == "incfinder predict" and action.dest in defaults:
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
                default = None   # The alternative positional or named input is required.
            lines.append(f"| `{names}` | {choices} | {_default_text(default)} | {meaning} |")
        if subcommands:
            lines.extend(["", "Subcommands / 子命令：" + ", ".join(f"`{key}`" for key in subcommands)])
        for key, child in subcommands.items():
            visit(child, f"{name} {key}")

    visit(top, "incfinder")
    return "\n".join(lines)


def tutorial_steps(text, tag):
    """Verify ordered step prerequisites and commands using the release's real parser."""
    parser, _ = build_parser()
    steps = {}
    markers = r"<!-- step:([\w-]+) needs:([\w,/-]+) expect:([^\n]+?) -->\n\n```bash\n(.*?)\n```"
    for step, needs, expect, script in re.findall(markers, text, re.DOTALL):
        if step in steps or any(key not in steps and key != "setup" for key in re.split("[,/]", needs)):
            raise ValueError(f"{step}: repeated step or unknown prerequisite {needs}")
        if not expect.strip():
            raise ValueError(f"{step}: missing expected result")
        steps[step] = (needs, expect, script)
        for line in script.replace("\\\n", " ").splitlines():
            if line.strip().startswith("incfinder "):
                words = shlex.split(line)
                for stop in ("|", ">", "2>"):
                    if stop in words:
                        words = words[:words.index(stop)]
                with contextlib.redirect_stderr(io.StringIO()):
                    try:
                        parser.parse_args(words[1:])
                    except SystemExit as exc:
                        raise ValueError(f"{step}: CLI rejected {line}") from exc
    if len(steps) != text.count("```bash\n"):
        raise ValueError("Each Bash block needs a unique step, prerequisites and expected result")
    for anchor in re.findall(r"\]\(#([\w-]+)\)", text):
        if f'id="{anchor}"' not in text:
            raise ValueError(f"Missing tutorial anchor: {anchor}")
    # Earlier release links appear in the history section, after the current workflow.
    current = re.split(r"(?m)^## (?:Earlier releases|早期版本|历史版本|早期发行版)\s*$", text, maxsplit=1)[0]
    for candidate in re.findall(r"/releases/download/(v[\w.-]+)", current):
        if candidate != tag:
            raise ValueError(f"Download URL uses {candidate}, expected {tag}")
    return steps
