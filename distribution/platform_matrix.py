"""Render documented Linux verification levels and the standalone launcher's notice."""

import json
from pathlib import Path
import re
import shlex


def read(root):
    return json.loads((root / "distribution/linux_platforms.json").read_bytes())


def guide_table(data, lang):
    heading = ("| Platform / kernel | Route | Preflight | Installation | Offline suite | Model inference | Evidence |"
               if lang == "en" else "| 平台及内核 | 入口 | 预检 | 安装 | 离线套件 | 实际模型推断 | 回执 |")
    lines = [heading, "|---|---|---|---|---|---|---|"]
    for row in data["rows"]:
        parts = [row["platform"] + " / " + row["kernel"] + " " + row["arch"] + " glibc " + row["glibc"],
                 row["route"], *row["phases"], f"[{data['evidence_release']}]({row['evidence']})"]
        lines.append("| " + " | ".join(parts) + " |")
    return "\n".join(lines)


def launcher_cases(data):
    lines = []
    for row in data["rows"]:
        if row["kernel"] != "native" or not row["route"].startswith("native"):
            continue
        identity = "|".join([row["platform"], row["kernel"], row["arch"], row["glibc"]])
        statuses = ", ".join(f"{key}={value}" for key, value in zip(data["phases"], row["phases"], strict=True))
        message = f"Reference {data['evidence_release']} ({row['route']}): {statuses}. {row['evidence']}"
        lines.extend(["        " + shlex.quote(identity) + ")", "            printf '%s\\n' " + shlex.quote(message),
                      "            ;;"])
    return "\n".join(lines)


def synchronize(root, check):
    data = read(root)
    launcher = root / "launcher/incfinder-start"
    text = launcher.read_text(encoding="utf-8")
    start, end = "        # platform-matrix:begin", "        # platform-matrix:end"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("Missing embedded platform matrix")
    before, rest = text.split(start)
    _, after = rest.split(end)
    new = before + start + "\n" + launcher_cases(data) + "\n" + end + after
    if new != text:
        if check:
            raise ValueError("Standalone launcher platform matrix is stale")
        launcher.write_bytes(new.encode())
    for job, runner in data["ci"].items():
        file = "release-linux.yml" if job == "signed-install" else "distribution.yml"
        target = root / ".github/workflows" / file
        old = target.read_text(encoding="utf-8")
        pattern = r"(^  " + re.escape(job) + r":\n(?:    (?:if|name):[^\n]*\n)*    runs-on: )[^\n]+"
        new, count = re.subn(pattern, lambda match: match[1] + runner, old, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"Cannot locate runner for {job}")
        if old != new:
            if check:
                raise ValueError(f"CI runner for {job} differs from platform matrix")
            target.write_bytes(new.encode())
