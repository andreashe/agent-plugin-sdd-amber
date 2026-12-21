"""``history-extract``: the user's own messages from Claude Code session transcripts (section 5.3, 8.4, D00054).

The transcript format is internal and unstable, so everything is defensive: files are read line by line, only
records that are user messages typed by the human are kept (text content only), tool results, subagent
conversations and injected or generated content are skipped, records that cannot be interpreted are counted.
Credentials are masked, messages are cut at 4,000 characters and written in chunks to ``.amber/.state/history/``.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from sdd_amber.blueprint.model import Blueprint
from sdd_amber.extract.inventory import DEFAULT_CHUNK_TOKENS, Settings
from sdd_amber.platform.fsio import atomic_write_text

MAX_MESSAGE_CHARS = 4000
CUT_MARK = " [cut at 4,000 characters]"
FILE_PREFIX = "history-"
HEAD_RESERVE = 260
SKIP_COUNTERS = ("notUser", "toolResult", "subagent", "injected", "empty")

_INJECTED_BLOCKS = re.compile(
    r"<(system-reminder|local-command-stdout|local-command-stderr|local-command-caveat|command-name|command-message|"
    r"command-args|user-prompt-submit-hook|bash-input|bash-stdout|bash-stderr|task-notification|ide_[a-z_]+)>"
    r".*?</\1>", re.DOTALL)
_INJECTED_START = re.compile(
    r"^\s*(<(system-reminder|local-command|command-name|command-message|user-prompt-submit-hook|bash-|task-notification)"
    r"|Caveat: The messages below were generated|\[Request interrupted|Stop hook feedback|SessionStart:|"
    r"PreToolUse:|PostToolUse:|UserPromptSubmit hook)", re.IGNORECASE)

_PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)", re.DOTALL)
_ASSIGNMENT = re.compile(
    r"(?i)\b([A-Za-z0-9_.-]*(?:api[_-]?key|secret|token|passwd|password|pwd|key)[A-Za-z0-9_.-]*)(\s*[=:]\s*)"
    r"(\"[^\"\n]*\"|'[^'\n]*'|[^\s,;]+)")
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{12,}")
_PREFIXED = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|"
                       r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|glpat-[A-Za-z0-9_-]{16,})")
_LONG_TOKEN = re.compile(r"[A-Za-z0-9_+/=-]{32,}")
MASK = "[MASKED]"


def mask_credentials(text: str) -> str:
    """Replace values that look like credentials: private-key blocks, ``key=``/``token=``/``password=`` assignments,
    bearer tokens, well-known token prefixes and long random strings (32+ characters with letters and digits)."""
    text = _PRIVATE_KEY.sub("[MASKED private key]", text)
    text = _ASSIGNMENT.sub(lambda m: "%s%s%s" % (m.group(1), m.group(2), MASK), text)
    text = _BEARER.sub(lambda m: "%s %s" % (m.group(1), MASK), text)
    text = _PREFIXED.sub(MASK, text)

    def long_token(match: "re.Match[str]") -> str:
        value = match.group(0)
        if "/" in value and value.count("/") > 2 and not re.search(r"\d", value.replace("/", "")):
            return value
        if re.search(r"[A-Za-z]", value) and re.search(r"\d", value):
            return MASK
        return value
    return _LONG_TOKEN.sub(long_token, text)


# --- locating transcripts -------------------------------------------------------------------------------------------

def config_dir(env: Optional[Dict[str, str]] = None) -> Path:
    env = os.environ if env is None else env
    value = env.get("CLAUDE_CONFIG_DIR")
    return Path(value) if value else Path.home() / ".claude"


def encode_project_path(path: str) -> str:
    """The documented folder name: every character that is not a letter or digit becomes ``-``."""
    return re.sub(r"[^A-Za-z0-9]", "-", path)


def _same_path(left: str, right: str) -> bool:
    return os.path.normcase(os.path.normpath(left)) == os.path.normcase(os.path.normpath(right))


def _records(path: Path, limit: Optional[int] = None) -> Iterator[Any]:
    """JSON records of a transcript, line by line; unreadable lines yield ``None``."""
    count = 0
    with open(str(path), encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            count += 1
            if limit is not None and count > limit:
                return
            try:
                yield json.loads(line)
            except ValueError:
                yield None


def names_project(path: Path, project: str, probe: int = 60) -> bool:
    """Do the first records of the transcript name ``project`` as working directory?"""
    try:
        for record in _records(path, probe):
            if isinstance(record, dict) and isinstance(record.get("cwd"), str) and _same_path(record["cwd"], project):
                return True
    except OSError:
        return False
    return False


def locate(project: str, transcript: Optional[str] = None, session: Optional[str] = None,
           claude_dir: Optional[Path] = None) -> Tuple[List[Path], str]:
    """Transcript files to read and how they were found: explicit path first, then ``*/<session-id>.jsonl`` under
    ``projects/``, then the folder named by the documented encoding of the project path, then a search of the other
    folders for transcripts whose records name the project as working directory."""
    base = (claude_dir or config_dir()) / "projects"
    if transcript:
        path = Path(transcript)
        return ([path] if path.is_file() else []), "explicit"
    if session:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "", session)
        found = sorted(base.glob("*/%s.jsonl" % safe)) if base.is_dir() and safe else []
        return found, "session"
    folder = base / encode_project_path(project)
    if folder.is_dir():
        files = sorted(folder.glob("*.jsonl"), key=lambda p: (p.stat().st_mtime, p.name))
        if files:
            return files, "encoded-folder"
    found = []  # type: List[Path]
    if base.is_dir():
        for other in sorted(p for p in base.iterdir() if p.is_dir()):
            for path in sorted(other.glob("*.jsonl")):
                if names_project(path, project):
                    found.append(path)
    return found, "search-by-cwd"


# --- interpreting records ------------------------------------------------------------------------------------------

def _record_date(record: Dict[str, Any], fallback: str) -> str:
    stamp = record.get("timestamp")
    if isinstance(stamp, str) and re.match(r"^\d{4}-\d{2}-\d{2}", stamp):
        return stamp[:10]
    return fallback


def human_text(record: Any) -> Tuple[str, Optional[str]]:
    """Classify one record: ``(kind, text)``. ``kind`` is ``kept`` (text is the message), one of ``SKIP_COUNTERS`` or
    ``unreadable`` (not interpretable)."""
    if not isinstance(record, dict):
        return "unreadable", None
    message = record.get("message") if isinstance(record.get("message"), dict) else None
    role = message.get("role") if message else None
    kind = record.get("type") if isinstance(record.get("type"), str) else None
    if kind is None and not isinstance(role, str):
        return "unreadable", None
    if (kind or role) != "user" and role != "user":
        return "notUser", None
    if record.get("isSidechain") is True or record.get("agentId"):
        return "subagent", None
    if record.get("isMeta") is True or record.get("isCompactSummary") is True or record.get("isVisibleInTranscriptOnly"):
        return "injected", None
    if "toolUseResult" in record or "sourceToolUseID" in record or "sourceToolAssistantUUID" in record:
        return "toolResult", None
    content = message.get("content") if message else record.get("content")
    if isinstance(content, str):
        parts = [content]
    elif isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "tool_result":
                return "toolResult", None
            if isinstance(item, dict) and item.get("type") == "text" and isinstance(item.get("text"), str):
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
    else:
        return "unreadable", None
    text = "\n".join(parts)
    if _INJECTED_START.match(text):
        return "injected", None
    cleaned = _INJECTED_BLOCKS.sub("", text).strip()
    if not cleaned:
        return ("injected" if text.strip() else "empty"), None
    return "kept", cleaned


def shape(text: str) -> str:
    """Mask credentials, then cut at 4,000 characters."""
    text = mask_credentials(text)
    if len(text) > MAX_MESSAGE_CHARS:
        text = text[:MAX_MESSAGE_CHARS] + CUT_MARK
    return text


def read_transcript(path: Path, counts: Dict[str, int]) -> List[Dict[str, str]]:
    """The kept messages of one transcript (``date``, ``session``, ``text``); ``counts`` is updated."""
    fallback = datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()
    messages = []  # type: List[Dict[str, str]]
    for record in _records(path):
        counts["records"] += 1
        kind, text = human_text(record)
        if kind == "unreadable":
            counts["unreadable"] += 1
            continue
        counts["interpreted"] += 1
        if kind == "kept" and text is not None:
            counts["kept"] += 1
            messages.append({"date": _record_date(record, fallback), "session": path.stem, "text": shape(text)})
        else:
            counts[kind] += 1
    return messages


# --- output ----------------------------------------------------------------------------------------------------------

def history_dir(bp: Blueprint) -> Path:
    return bp.amber / ".state" / "history"


def _entry(message: Dict[str, str], number: int) -> str:
    return "## %s \u00b7 session %s \u00b7 #%d\n\n%s\n\n" % (message["date"], message["session"][:8], number, message["text"])


def write_chunks(bp: Blueprint, messages: List[Dict[str, str]]) -> List[str]:
    """Replace the files of an earlier run by ``history-<nn>.md`` files of at most ``extract.chunkTokens`` tokens."""
    folder = history_dir(bp)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(FILE_PREFIX + "*.md"):
        old.unlink()
    limit = Settings(bp.config).chunk_tokens * 4
    chunks = []  # type: List[List[str]]
    current, size = [], 0
    for number, message in enumerate(messages, 1):
        block = _entry(message, number)
        room = max(limit - HEAD_RESERVE, 100)
        if len(block.encode("utf-8")) > room:     # a file never exceeds the chunk size: an oversized message is cut
            block = block.encode("utf-8")[:room - 2].decode("utf-8", errors="ignore") + "\n\n"
        if current and size + len(block.encode("utf-8")) > room:
            chunks.append(current)
            current, size = [], 0
        current.append(block)
        size += len(block.encode("utf-8"))
    if current:
        chunks.append(current)
    written = []  # type: List[str]
    for index, blocks in enumerate(chunks, 1):
        name = "%s%02d.md" % (FILE_PREFIX, index)
        head = "# User messages from session history (part %d of %d)\n\nExtracted by `sdd-amber history-extract`; " \
               "credentials masked, long messages cut. Never commit.\n\n" % (index, len(chunks))
        atomic_write_text(folder / name, head + "".join(blocks))
        written.append(bp.rel(folder / name))
    return written


def extract(bp: Blueprint, transcript: Optional[str] = None, session: Optional[str] = None,
            claude_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Run the extraction. Returns the document body; ``result`` is ``ok`` or ``unverified`` (nothing interpretable)."""
    files, how = locate(str(bp.root), transcript, session, claude_dir)
    counts = {"records": 0, "interpreted": 0, "kept": 0, "unreadable": 0}
    for key in SKIP_COUNTERS:
        counts[key] = 0
    messages = []  # type: List[Dict[str, str]]
    for path in files:
        try:
            messages += read_transcript(path, counts)
        except OSError:
            counts["unreadable"] += 1
            counts["records"] += 1
    body = {"foundBy": how, "transcripts": [str(p) for p in files], "counts": counts, "messages": 0, "files": [],
            "result": "ok", "reason": None}  # type: Dict[str, Any]
    if not files:
        body["result"], body["reason"] = "unverified", "no session transcript found (searched by %s)" % how
        return body
    if counts["interpreted"] == 0:
        body["result"] = "unverified"
        body["reason"] = "unknown transcript format: none of %d records could be interpreted" % counts["records"]
        return body
    messages.sort(key=lambda m: m["date"])
    body["messages"] = len(messages)
    body["files"] = write_chunks(bp, messages)
    return body
