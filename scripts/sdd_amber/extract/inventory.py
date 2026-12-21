"""Repository inventory and chunk plan for ``extract`` (section 5.3).

Files come from the repository's tracked-files list (read-only) when the project is a git repository, otherwise
from a directory walk. Excluded: binary files, files over 1 MB, lock files, dependency and build folders,
``.amber/`` and the globs of ``extract.exclude``. Chunks hold at most ``extract.chunkTokens`` estimated tokens
(bytes / 4); a larger file is split by line ranges. The plan ``inbox/extract-plan.md`` keeps ``done`` chunks whose
content hash is unchanged.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sdd_amber.blueprint import mdtable
from sdd_amber.blueprint.model import Blueprint
from sdd_amber.platform import globbing
from sdd_amber.platform.fsio import atomic_write_text, read_text_lf
from sdd_amber.platform.procs import run_command

MAX_FILE_BYTES = 1024 * 1024
DEFAULT_CHUNK_TOKENS = 50000
STATUSES = ("todo", "done", "failed")
EXCLUDED_DIRS = {"node_modules", "vendor", "dist", "build", "target", ".venv", "venv", "__pycache__", ".git", ".hg",
                 ".svn", ".idea", ".vscode", ".gradle", ".next", ".nuxt", ".cache", ".tox", ".mypy_cache",
                 ".pytest_cache", ".ruff_cache", "coverage", ".terraform", "bower_components", ".amber"}
LOCK_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "pipfile.lock", "cargo.lock",
              "composer.lock", "gemfile.lock", "go.sum", "uv.lock", "bun.lockb", "npm-shrinkwrap.json",
              "packages.lock.json", "mix.lock", "pubspec.lock", "flake.lock", "gradle.lockfile"}
BINARY_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".tif", ".tiff", ".pdf", ".zip", ".gz",
                     ".tgz", ".tar", ".bz2", ".xz", ".7z", ".rar", ".jar", ".war", ".class", ".exe", ".dll", ".so",
                     ".dylib", ".o", ".a", ".obj", ".pyc", ".pyo", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp3",
                     ".mp4", ".mov", ".avi", ".wav", ".ogg", ".flac", ".sqlite", ".db", ".bin", ".dat", ".iso", ".psd",
                     ".keystore", ".jks", ".pfx"}
LANGUAGES = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
             ".ts": "TypeScript", ".tsx": "TypeScript", ".java": "Java", ".kt": "Kotlin", ".go": "Go", ".rs": "Rust",
             ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++",
             ".swift": "Swift", ".scala": "Scala", ".sh": "Shell", ".ps1": "PowerShell", ".sql": "SQL",
             ".html": "HTML", ".css": "CSS", ".scss": "CSS", ".vue": "Vue", ".svelte": "Svelte", ".md": "Markdown",
             ".json": "JSON", ".yaml": "YAML", ".yml": "YAML", ".toml": "TOML", ".xml": "XML"}
PLAN_NAME = "extract-plan.md"
PLAN_COLUMNS = ["Chunk", "Files", "Tokens", "Area", "Status", "Hash"]


def tokens_of(size: int) -> int:
    return int(math.ceil(size / 4.0))


class Settings:
    def __init__(self, config: Dict[str, Any]) -> None:
        extract = config.get("extract") if isinstance(config.get("extract"), dict) else {}
        value = extract.get("chunkTokens")
        ok = isinstance(value, int) and not isinstance(value, bool) and value > 0
        self.chunk_tokens = value if ok else DEFAULT_CHUNK_TOKENS
        self.exclude = [str(p) for p in (extract.get("exclude") or []) if isinstance(p, str)]


# --- file list ---------------------------------------------------------------------------------------------------

def git_files(root: Path) -> Optional[List[str]]:
    """Tracked files (read-only listing), or ``None`` when this is no repository or git fails."""
    if not (Path(root) / ".git").exists():
        return None
    result = run_command(["git", "-C", str(root), "ls-files", "-z"], timeout=120)
    if not result.ok:
        return None
    return [name for name in result.stdout.split("\0") if name]


def walk_files(root: Path) -> List[str]:
    found = []  # type: List[str]
    for current, dirs, files in os.walk(str(root)):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for name in sorted(files):
            found.append(os.path.relpath(os.path.join(current, name), str(root)).replace(os.sep, "/"))
    return found


def list_files(root: Path) -> Tuple[List[str], str]:
    """``(relative paths, "git" | "walk")``; an empty git list (nothing committed yet) falls back to the walk."""
    tracked = git_files(root)
    if tracked:
        return sorted(tracked), "git"
    return sorted(walk_files(root)), "walk"


class Inventory:
    """The files that are inventoried and what was left out (with counts per reason)."""

    def __init__(self) -> None:
        self.files = []  # type: List[Dict[str, Any]]   # path, size, language
        self.excluded = {"folders": 0, "lockFiles": 0, "binary": 0, "tooLarge": 0, "patterns": 0, "missing": 0}
        self.source = "walk"


def collect(root: Path, settings: Settings) -> Inventory:
    inv = Inventory()
    names, inv.source = list_files(root)
    for rel in names:
        parts = rel.split("/")
        if any(part in EXCLUDED_DIRS for part in parts[:-1]):
            inv.excluded["folders"] += 1
            continue
        name = parts[-1]
        if name.lower() in LOCK_NAMES or name.lower().endswith(".lock"):
            inv.excluded["lockFiles"] += 1
            continue
        if globbing.match_any(settings.exclude, rel):
            inv.excluded["patterns"] += 1
            continue
        full = Path(root) / rel
        try:
            size = full.stat().st_size
        except OSError:
            inv.excluded["missing"] += 1
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext in BINARY_EXTENSIONS:
            inv.excluded["binary"] += 1
            continue
        if size > MAX_FILE_BYTES:
            inv.excluded["tooLarge"] += 1
            continue
        try:
            with open(str(full), "rb") as handle:
                head = handle.read(8192)
        except OSError:
            inv.excluded["missing"] += 1
            continue
        if b"\0" in head:
            inv.excluded["binary"] += 1
            continue
        inv.files.append({"path": rel, "size": size, "language": LANGUAGES.get(ext, "Other")})
    return inv


# --- areas ---------------------------------------------------------------------------------------------------------

def area_of(path: str, area_paths: Dict[str, List[str]], areas: Sequence[str], keywords: Dict[str, List[str]]) -> str:
    """Likely area of a file: ``areaPaths`` first, then a path segment (folder or file stem) equal to an area ID,
    then an overview keyword equal to a path segment; ``-`` when nothing fits."""
    for area, patterns in area_paths.items():
        if globbing.match_any(patterns, path):
            return area
    segments = [part.lower() for part in path.split("/")]
    segments[-1] = os.path.splitext(segments[-1])[0]
    for area in areas:
        if area in segments:
            return area
    for area in areas:
        if any(word and word in segments for word in keywords.get(area, [])):
            return area
    return "-"


def _area_inputs(bp: Blueprint) -> Tuple[Dict[str, List[str]], List[str], Dict[str, List[str]]]:
    raw = bp.config.get("areaPaths")
    area_paths = ({str(k): [str(p) for p in v] for k, v in raw.items() if isinstance(v, list)}
                  if isinstance(raw, dict) else {})
    standard = ("data", "api", "integrations")
    areas = [n for n in bp.area_folders if n not in standard] + [n for n in bp.area_folders if n in standard]
    keywords = {row.area: [w.strip().lower() for w in re.split(r"[,;]", row.keywords) if w.strip()]
                for row in bp.overview.rows}
    return area_paths, areas, keywords


# --- chunking ------------------------------------------------------------------------------------------------------

def _part(path: str, first: Optional[int], last: Optional[int], data: bytes) -> Dict[str, Any]:
    return {"path": path, "bytes": len(data), "tokens": tokens_of(len(data)),
            "lines": [first, last] if first else None, "hash": hashlib.sha256(data).hexdigest()}


def _file_parts(root: Path, entry: Dict[str, Any], limit_bytes: int) -> List[Dict[str, Any]]:
    """The pieces of one file as chunk members: whole, or line ranges when it does not fit in one chunk."""
    data = (Path(root) / entry["path"]).read_bytes()
    if len(data) <= limit_bytes:
        return [_part(entry["path"], None, None, data)]
    parts = []  # type: List[Dict[str, Any]]
    buffer = []  # type: List[bytes]
    size, first = 0, 1
    lines = data.splitlines(keepends=True)
    for number, line in enumerate(lines, 1):
        if buffer and size + len(line) > limit_bytes:
            parts.append(_part(entry["path"], first, number - 1, b"".join(buffer)))
            buffer, size, first = [], 0, number
        buffer.append(line)
        size += len(line)
    if buffer:
        parts.append(_part(entry["path"], first, len(lines), b"".join(buffer)))
    return parts


def member_name(member: Dict[str, Any]) -> str:
    if not member["lines"]:
        return member["path"]
    return "%s:%d-%d" % (member["path"], member["lines"][0], member["lines"][1])


def chunk_hash(members: Sequence[Dict[str, Any]]) -> str:
    text = "\n".join("%s\0%s" % (member_name(m), m["hash"]) for m in members)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def build_chunks(root: Path, files: Sequence[Dict[str, Any]], areas: Dict[str, str], chunk_tokens: int
                 ) -> List[Dict[str, Any]]:
    """Chunks (without IDs): files grouped by likely area, then by folder, packed in sequence."""
    limit_bytes = chunk_tokens * 4
    ordered = sorted(files, key=lambda f: (areas[f["path"]], os.path.dirname(f["path"]), f["path"]))
    chunks = []  # type: List[Dict[str, Any]]
    current = None  # type: Optional[Dict[str, Any]]
    for entry in ordered:
        area = areas[entry["path"]]
        for part in _file_parts(root, entry, limit_bytes):
            if current is None or current["area"] != area or current["bytes"] + part["bytes"] > limit_bytes:
                current = {"area": area, "members": [], "bytes": 0}
                chunks.append(current)
            current["members"].append(part)
            current["bytes"] += part["bytes"]
    for chunk in chunks:
        chunk["tokens"] = tokens_of(chunk["bytes"])
        chunk["hash"] = chunk_hash(chunk["members"])
    return chunks


# --- plan file -----------------------------------------------------------------------------------------------------

def plan_path(bp: Blueprint) -> Path:
    return bp.inbox_dir / PLAN_NAME


def read_plan(bp: Blueprint) -> List[Dict[str, Any]]:
    """Rows of the plan table: ``{id, tokens, area, status, hash, files}``."""
    path = plan_path(bp)
    if not path.is_file():
        return []
    lines = read_text_lf(path).split("\n")
    found = mdtable.find_table(lines, 0, len(lines))
    rows = []  # type: List[Dict[str, Any]]
    if found is None or found[1] != PLAN_COLUMNS:
        return rows
    for _line, cells in found[2]:
        if len(cells) != len(PLAN_COLUMNS):
            continue
        try:
            tokens = int(cells[2])
        except ValueError:
            tokens = 0
        rows.append({"id": cells[0], "tokens": tokens, "area": cells[3], "status": cells[4], "hash": cells[5],
                     "files": cells[1]})
    return rows


def _chunk_id(area: str, number: int) -> str:
    return "%s-%02d" % ("misc" if area == "-" else area, number)


def assign_ids(chunks: List[Dict[str, Any]], previous: Sequence[Dict[str, Any]]) -> None:
    """Keep the ID and status of a previous chunk with the same hash; the others get ``<area>-<nn>`` above every
    number used for that area in the previous plan, and the status ``todo``."""
    by_hash = {}  # type: Dict[str, Dict[str, Any]]
    highest = {}  # type: Dict[str, int]
    for row in previous:
        by_hash.setdefault(row["hash"], row)
        match = re.match(r"^(.*)-(\d+)$", row["id"])
        if match:
            highest[match.group(1)] = max(highest.get(match.group(1), 0), int(match.group(2)))
    used = set()  # type: set
    for chunk in chunks:
        old = by_hash.get(chunk["hash"])
        if old is not None and old["id"] not in used:
            chunk["id"] = old["id"]
            chunk["status"] = old["status"] if old["status"] in STATUSES else "todo"
            used.add(old["id"])
    for chunk in chunks:
        if "id" in chunk:
            continue
        key = "misc" if chunk["area"] == "-" else chunk["area"]
        number = highest.get(key, 0) + 1
        while _chunk_id(chunk["area"], number) in used:
            number += 1
        highest[key] = number
        chunk["id"], chunk["status"] = _chunk_id(chunk["area"], number), "todo"
        used.add(chunk["id"])


def _files_cell(chunk: Dict[str, Any]) -> str:
    paths = list(dict.fromkeys(member_name(m) for m in chunk["members"]))
    if len(paths) == 1:
        return paths[0]
    folders = list(dict.fromkeys(os.path.dirname(m["path"]) or "." for m in chunk["members"]))
    where = folders[0] + "/" if len(folders) == 1 else "%d folders" % len(folders)
    return "%s (%d files)" % (where, len(paths))


def render_plan(chunks: Sequence[Dict[str, Any]], info: Dict[str, Any], today: Optional[str] = None) -> str:
    areas = sorted({c["area"] for c in chunks if c["area"] != "-"})
    out = ["---", "source: extract", "date: %s" % (today or date.today().isoformat()), "kind: report",
           "areas: %s" % ", ".join(areas), "---", "", "# Extract plan", "",
           "Written by `sdd-amber inventory`; update a chunk with `sdd-amber inventory --mark <chunk-id> "
           "todo|done|failed`. A later run keeps `done` chunks whose hash is unchanged.", "",
           "Files from %s: %d, estimated tokens: %d, chunk size: %d tokens." % (
               info["source"], info["files"], info["tokens"], info["chunkTokens"]), "",
           "| " + " | ".join(PLAN_COLUMNS) + " |", "|" + "---|" * len(PLAN_COLUMNS)]
    for chunk in chunks:
        out.append("| %s | %s | %d | %s | %s | %s |" % (
            chunk["id"], mdtable.escape(_files_cell(chunk)), chunk["tokens"], chunk["area"], chunk["status"],
            chunk["hash"]))
    out += ["", "## Files per chunk", ""]
    for chunk in chunks:
        out.append("### %s" % chunk["id"])
        out += ["- `%s`" % member_name(m) for m in chunk["members"]]
        out.append("")
    return "\n".join(out)


# --- the operations ------------------------------------------------------------------------------------------------

def make_plan(bp: Blueprint, write: bool = True, today: Optional[str] = None) -> Dict[str, Any]:
    """Re-inventory the repository, build the chunks, keep unchanged chunks' IDs and status, write the plan."""
    settings = Settings(bp.config)
    inv = collect(bp.root, settings)
    area_paths, areas, keywords = _area_inputs(bp)
    file_areas = {f["path"]: area_of(f["path"], area_paths, areas, keywords) for f in inv.files}
    chunks = build_chunks(bp.root, inv.files, file_areas, settings.chunk_tokens)
    assign_ids(chunks, read_plan(bp))
    info = {"source": inv.source, "files": len(inv.files), "tokens": sum(c["tokens"] for c in chunks),
            "chunkTokens": settings.chunk_tokens}
    if write:
        atomic_write_text(plan_path(bp), render_plan(chunks, info, today))
    return {"info": info, "chunks": chunks, "excluded": inv.excluded}


def mark(bp: Blueprint, chunk_id: str, status: str) -> None:
    """Set the status of one chunk in the plan table."""
    if status not in STATUSES:
        raise ValueError("status must be todo, done or failed")
    path = plan_path(bp)
    if not path.is_file():
        raise LookupError("there is no inbox/extract-plan.md (run: sdd-amber inventory)")
    lines = read_text_lf(path).split("\n")
    found = mdtable.find_table(lines, 0, len(lines))
    if found is None or found[1] != PLAN_COLUMNS:
        raise LookupError("inbox/extract-plan.md has no chunk table (run: sdd-amber inventory)")
    for line_index, cells in found[2]:
        if cells and cells[0] == chunk_id:
            cells[4] = status
            lines[line_index] = mdtable.render_row(cells)
            atomic_write_text(path, "\n".join(lines))
            return
    raise LookupError("no chunk %s in the plan" % chunk_id)


def summary(bp: Blueprint) -> Dict[str, Any]:
    """Languages, size and top-level structure (writes nothing)."""
    inv = collect(bp.root, Settings(bp.config))
    languages = {}  # type: Dict[str, Dict[str, int]]
    top = {}  # type: Dict[str, Dict[str, int]]
    for item in inv.files:
        lang = languages.setdefault(item["language"], {"files": 0, "bytes": 0})
        lang["files"] += 1
        lang["bytes"] += item["size"]
        first = item["path"].split("/")[0] + ("/" if "/" in item["path"] else "")
        entry = top.setdefault(first, {"files": 0, "bytes": 0})
        entry["files"] += 1
        entry["bytes"] += item["size"]
    total = sum(item["size"] for item in inv.files)
    return {"source": inv.source, "files": len(inv.files), "bytes": total, "tokens": tokens_of(total),
            "chunkTokens": Settings(bp.config).chunk_tokens, "excluded": inv.excluded,
            "languages": [dict(name=k, **v) for k, v in sorted(languages.items(), key=lambda kv: -kv[1]["bytes"])],
            "structure": [dict(path=k, **v) for k, v in sorted(top.items())]}
