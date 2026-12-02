"""Own each worker process tree for cancellation and launcher termination."""
from contextlib import suppress
import os
import runpy
import signal
import subprocess
import sys
from threading import Thread


def _kill_group(pid):
    with suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGKILL)


def run_process_tree(command, *, cwd, env, stdout):
    """Run an internal module after establishing its process ownership."""
    proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=stdout,
                            stderr=subprocess.STDOUT, start_new_session=True)
    try:
        proc.stdin.write(b'\n')
        proc.stdin.flush()
        while True:
            try:
                return proc.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                pass
    except BaseException:
        _kill_group(proc.pid)
        proc.wait()
        raise
    finally:
        with suppress(BrokenPipeError):
            proc.stdin.close()


def _watch_launcher(control):
    try:
        if not os.read(control, 1):
            _kill_group(os.getpgrp())
    finally:
        os.close(control)


def _entry():
    module, *args = sys.argv[1:]
    if os.read(0, 1) != b'\n':
        return
    # Keep the lifetime pipe separate from stdin for spawned descendants.
    control = os.dup(0)
    with open(os.devnull, 'rb') as unused:
        os.dup2(unused.fileno(), 0)
    Thread(target=_watch_launcher, args=(control,), daemon=True).start()
    sys.argv = [module, *args]
    runpy.run_module(module, run_name='__main__', alter_sys=True)


if __name__ == '__main__':
    _entry()
