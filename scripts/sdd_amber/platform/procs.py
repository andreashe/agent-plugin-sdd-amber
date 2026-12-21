"""Run argument-list commands without a shell (section 3.11): executable search, .cmd/.bat, timeouts."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Sequence

DEFAULT_TIMEOUT = 30 * 60


class RunResult:
    """Outcome of :func:`run_command`."""

    def __init__(self, argv: Sequence[str], exit_code: Optional[int], stdout: str, stderr: str,
                 timed_out: bool = False, error: Optional[str] = None) -> None:
        self.argv = list(argv)
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.timed_out = timed_out
        self.error = error

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out and self.error is None


def resolve_executable(name: str, cwd: Optional[str] = None, env: Optional[Dict[str, str]] = None) -> Optional[str]:
    """Find ``name`` with the system's executable search (PATHEXT on Windows, so ``npm`` finds ``npm.cmd``).

    A name containing a path separator is resolved relative to ``cwd``.
    """
    search_path = (env or os.environ).get("PATH")
    if os.sep in name or "/" in name or (os.altsep and os.altsep in name):
        candidate = name if os.path.isabs(name) else os.path.join(cwd or os.getcwd(), name)
        found = shutil.which(candidate, path=search_path) if os.name == "nt" else (
            candidate if os.path.isfile(candidate) and os.access(candidate, os.X_OK) else None)
        return found
    return shutil.which(name, path=search_path)


def _kill_tree(process: "subprocess.Popen[bytes]") -> None:
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30)
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        process.kill()
    except OSError:
        pass


def run_command(argv: Sequence[str], cwd: Optional[str] = None, timeout: Optional[float] = DEFAULT_TIMEOUT,
                env: Optional[Dict[str, str]] = None, input_text: Optional[str] = None) -> RunResult:
    """Run ``argv`` without a shell. Never raises for a failing or missing program.

    The first element is resolved with :func:`resolve_executable`; a missing program yields
    ``exit_code=None`` and an ``error`` text. On timeout the process (tree on Windows) is killed.
    """
    argv = list(argv)
    if not argv:
        return RunResult(argv, None, "", "", error="empty command")
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    exe = resolve_executable(argv[0], cwd, full_env)
    if exe is None:
        return RunResult(argv, None, "", "", error="executable not found: %s" % argv[0])
    try:
        process = subprocess.Popen([exe] + argv[1:], cwd=cwd, env=full_env, shell=False,
                                   stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as exc:
        return RunResult(argv, None, "", "", error=str(exc))
    try:
        out, err = process.communicate(input_text.encode("utf-8") if input_text is not None else None,
                                       timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        _kill_tree(process)
        out, err = process.communicate()
        timed_out = True
    return RunResult(argv, process.returncode if not timed_out else None,
                     out.decode("utf-8", errors="replace"), err.decode("utf-8", errors="replace"),
                     timed_out=timed_out)
