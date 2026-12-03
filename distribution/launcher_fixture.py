"""Controlled observations for native launcher tests. All result and cache paths live in the fixture."""

import os
from pathlib import Path
import shlex
import shutil
import subprocess


def integration_environment(home, *, offline):
    """Exercise the real installer and signature tools on an isolated, sufficiently sized fixture."""
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("INCFINDER_", "XDG_")) and key != "BASH_ENV"}
    observations = home / "observations"
    observations.mkdir()
    df = observations / "df"
    df.write_text("#!/bin/sh\nprintf '/fixture 100000000 1 90000000 1%% /\\n'\n", encoding="utf-8")
    df.chmod(0o755)
    env.update(HOME=str(home), XDG_DATA_HOME=str(home), INCFINDER_MODEL_DIR=str(home / "models"),
               INCFINDER_RESULTS_DIR=str(home / "results"), INCFINDER_OFFLINE="1" if offline else "0",
               PATH=str(observations) + os.pathsep + env["PATH"])
    return env


class LauncherHost:
    def __init__(self, home, launcher):
        self.home = home
        self.launcher = launcher
        self.bin = home / "fixture-bin"
        self.bin.mkdir()
        self.models = home / "model cache"
        self.models.mkdir()
        self.results = home / "result path"
        self.results.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith(("INCFINDER_", "XDG_")) and key != "BASH_ENV"}
        self.env.update(HOME=str(home), XDG_DATA_HOME=str(home), PATH=str(self.bin),
                        INCFINDER_MODEL_DIR=str(self.models), INCFINDER_RESULTS_DIR=str(self.results),
                        FIXTURE_AVAILABLE_KIB="90000000", FIXTURE_MODEL_DEVICE="1")
        for command in ("dirname", "awk", "realpath", "mktemp", "mkdir", "flock", "sha256sum",
                        "tar", "gzip", "ln", "mv", "rm", "cp", "cat", "bash"):
            (self.bin / command).symlink_to(shutil.which(command))
        self.stub("curl", "exit 92")  # Preflight must never download anything.
        self.stub("uname", 'case "$1" in -s) echo Linux;; -m) echo x86_64;; -r) echo 5.15.0-generic;; *) exit 2;; esac')
        self.stub("getconf", "echo 'glibc 2.35'")
        self.stub("ssh-keygen", "echo ' -Y verify ' >&2; exit 1")
        self.stub("df", 'printf "/fixture 100000000 1 %s 1%% /\\n" "$FIXTURE_AVAILABLE_KIB"')
        self.stub("stat", 'for path do :; done\n'
                  'if [ "$path" = "$INCFINDER_MODEL_DIR" ]; then echo "$FIXTURE_MODEL_DEVICE"; else echo 1; fi')

    def stub(self, command, body):
        file = self.bin / command
        file.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        file.chmod(0o755)

    def deny_write(self, directory):
        # Bash evaluates the production write predicate against a controlled path, even under UID 0.
        file = self.home / "test-access.bash"
        file.write_text("test() {\n"
                        f'  if [[ $1 == -w && $2 == {shlex.quote(str(directory))} ]]; then return 1; fi\n'
                        '  builtin test "$@"\n}\n', encoding="utf-8")
        self.env["BASH_ENV"] = str(file)

    def check(self, action="check"):
        return subprocess.run(["/bin/bash", str(self.launcher), action], env=self.env,
                              capture_output=True, text=True)
