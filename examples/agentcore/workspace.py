"""Where the project lives: strategy ``git`` (clone per session) or ``volume`` (mounted file system).

Pushing is this wrapper's code and the operator's decision (``SDD_AMBER_PUSH=1``). The plugin itself never
performs git write operations (section 1.3). Results go to a run branch, never to the default branch.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


class WorkspaceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def git(path, *args, check=True) -> str:
    """Run git with an argument list (never a shell string); returns stdout."""
    proc = subprocess.run(["git", *args], cwd=str(path), capture_output=True, text=True, encoding="utf-8")
    if check and proc.returncode != 0:
        raise WorkspaceError("git-failed", "git %s: %s" % (args[0], proc.stderr.strip()[:300]))
    return proc.stdout.strip() if proc.returncode == 0 else ""


class Workspace:
    def __init__(self, strategy: str, path: Path, ref=None):
        self.strategy, self.path, self.ref, self.pushed = strategy, Path(path), ref, None

    def commit(self):
        return git(self.path, "rev-parse", "HEAD", check=False) or None

    def describe(self) -> dict:
        return {"strategy": self.strategy, "path": str(self.path), "commit": self.commit(), "ref": self.ref,
                "pushed": self.pushed}

    def publish(self, label: str, env=None):
        """Commit the run's changes to a run branch and push it; only with SDD_AMBER_PUSH=1."""
        env = os.environ if env is None else env
        if env.get("SDD_AMBER_PUSH") != "1" or self.strategy != "git":
            return None
        if not git(self.path, "status", "--porcelain"):
            self.pushed = {"pushed": False, "reason": "no changes", "branch": None}
            return self.pushed
        current = git(self.path, "rev-parse", "--abbrev-ref", "HEAD")
        branch = current if current.startswith("sdd-amber/") else "sdd-amber/%s-%s" % (
            re.sub(r"[^a-z0-9-]", "-", label.lower()), time.strftime("%Y%m%d-%H%M%S"))
        default = git(self.path, "symbolic-ref", "--short", "refs/remotes/origin/HEAD", check=False)
        if branch in ("main", "master") or branch == default.replace("origin/", "", 1):
            raise WorkspaceError("push-refused", "refusing to push to the default branch")
        if branch != current:
            git(self.path, "checkout", "-b", branch)
        name = env.get("SDD_AMBER_GIT_NAME", "sdd-amber agentcore")
        email = env.get("SDD_AMBER_GIT_EMAIL", "sdd-amber@example.invalid")
        git(self.path, "add", "-A")
        git(self.path, "-c", "user.name=" + name, "-c", "user.email=" + email, "commit", "-m",
            "sdd-amber %s run" % label)
        git(self.path, "push", "origin", branch)
        self.pushed = {"pushed": True, "branch": branch, "commit": self.commit()}
        return self.pushed


def _safe(session_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "default")[:80]


def prepare(session_id: str, project, env=None) -> Workspace:
    """Create or reuse the project directory of this session."""
    env = os.environ if env is None else env
    strategy = env.get("SDD_AMBER_WORKSPACE", "git")
    if strategy == "volume":
        path = Path(env.get("SDD_AMBER_VOLUME", "/mnt/workspace"))
        if not path.is_dir():
            raise WorkspaceError("no-volume", "volume path %s does not exist" % path)
        return Workspace("volume", path)
    if strategy != "git":
        raise WorkspaceError("bad-strategy", "SDD_AMBER_WORKSPACE must be git or volume")
    fixed = env.get("SDD_AMBER_REPO")
    repo = (project or {}).get("repo") or fixed
    ref = (project or {}).get("ref") or env.get("SDD_AMBER_REF")
    if not repo or repo.startswith("-") or (ref or "").startswith("-"):
        raise WorkspaceError("no-repo", "no usable repository: set SDD_AMBER_REPO or send project.repo")
    allowed = [x for x in env.get("SDD_AMBER_ALLOWED_REPOS", "").split(",") if x]
    if repo != fixed and not any(repo.startswith(prefix) for prefix in allowed):
        raise WorkspaceError("repo-not-allowed", "project.repo is not in SDD_AMBER_ALLOWED_REPOS")
    path = Path(env.get("SDD_AMBER_WORK_ROOT", "/workspace")) / _safe(session_id)
    if not (path / ".git").exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        args = ["clone"] + (["--branch", ref] if ref else []) + ["--", repo, str(path)]
        git(path.parent, *args)
    return Workspace("git", path, ref)


def record_session(session_id: str, run_cli) -> None:
    """Store the runtimeSessionId in ``.amber/runtime-session-id`` (ignored by git), where the plugin reads it."""
    if session_id and session_id != "default":                  # "default" = called without AgentCore
        run_cli("notify", "session", session_id)


def prepare_project(ws: Workspace, run_cli, log=print) -> None:
    """Project-level settings for unattended runs, then the trust record for the project's commands."""
    amber = ws.path / ".amber" / "amber.json"
    if not amber.is_file():
        return
    target = ws.path / ".claude" / "settings.json"
    if not target.exists():
        settings = json.loads((HERE / "settings.json").read_text(encoding="utf-8"))
        config = json.loads(amber.read_text(encoding="utf-8"))
        for key in ("testCommand", "lintCheckCommand"):
            command = config.get(key)
            if isinstance(command, list) and command and not any("{" in part for part in command):
                settings["permissions"]["allow"].append("Bash(%s *)" % " ".join(command))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        if ws.strategy == "git":
            with open(ws.path / ".git" / "info" / "exclude", "a", encoding="utf-8") as handle:
                handle.write("\n.claude/settings.json\n")
    if os.environ.get("SDD_AMBER_TRUST", "1") == "1":
        log("commands recorded as trusted: %s" % run_cli("trust", "--check", "--json").stdout.strip()[:2000])
        run_cli("trust", "--json")
