"""The guard (``hook pre-tool``, section 6.5): one place that enforces every write and read restriction.

It only ever denies; when it has no objection it prints nothing (it never returns ``allow``). Policies, checked in
this order, the first deny wins:

A. script-owned files (always): ``.amber/.guard-canary``, ``.amber/.state/**``, ``rebuild-state.json``,
   ``rebuild-progress.md``, ``.lock-tests``, ``inbox/status.json``, ``status.json``, ``progress.json``,
   ``.amber/audit/**`` and every ``.amber/**/decisions/index.md``;
B. test lock (``.amber/.lock-tests`` exists and ``hooks.testGuard`` is not false; an empty file locks ``testPaths``);
C. plugin agents (``agent_type`` after the last ``:`` starts with ``amber-`` *and* ``agent_id`` is present): the write
   areas of the agent table; writes outside the project are denied for them; unknown ``amber-*`` agents may not write;
   ``.amber/rebuild-verdicts.json`` is written only by ``amber-verifier``; ``rebuild.protectedPaths`` are open to
   ``amber-implementer`` only until the skeleton step of a running rebuild is done; git writes in Bash are denied;
D. run in progress (rebuild or implement state ``running``): only plugin agents write (the main conversation and
   other agents only ``.amber/inbox/**``); rebuild only: from the end of the skeleton step ``amber.json`` and
   ``rebuild.protectedPaths`` are denied for everyone; the old code (``source``) is never written and is read only
   by ``amber-architect`` when ``old-code: reference-only``; git writes are denied for everyone.

A main thread started with ``claude --agent sdd-amber:amber-x`` has an ``agent_type`` but no ``agent_id``; it is
treated as the main conversation (D00042).

Limits (stated plainly, also in ``docs/developer/hooks.md``): the file tools are checked exactly; Bash commands only
approximately. The Bash reader does not expand variables (``$X/file``; only a fixed folder before the variable is
checked), aliases, functions, ``~user`` or brace
expansions, does not follow ``cd`` inside subshells, does not see files written by programs (``python -c``,
``node -e``, build tools, test runners, editors, archive tools), does not analyse script files run by ``bash x.sh``,
and treats unknown git subcommands (including aliases) as writes. A protected path is detected only when it is the
target of a writing construct (redirection, ``tee``, ``sed -i``, ``rm``, ``mv``, ``cp``, ``install``, ``ln``,
``touch``, ``truncate``, ``dd of=``, ``find -delete``); the old-code folder is detected when a word of the command
resolves into it or the command text contains it. Everything the guard cannot see is caught afterwards by the
fingerprint and hash checks of the run gates. An unreadable run state file counts as "no run"; a broken or too new
``amber.json`` turns the guard off (rule hooks-2).
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from sdd_amber.hooks.guard import policies
from sdd_amber.hooks.guard.context import Context

WRITE_TOOLS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
READ_TOOLS = ("Read", "Grep", "Glob")


def evaluate(root: str, config: Dict[str, Any], data: Dict[str, Any], windows: Optional[bool] = None) -> Optional[str]:
    """The deny reason for one tool call, or ``None`` when the guard has no objection."""
    ctx = Context(root, config, data, windows)
    tool = ctx.tool
    tool_input = ctx.tool_input
    if tool in WRITE_TOOLS:
        path = tool_input.get(WRITE_TOOLS[tool])
        if not isinstance(path, str) or not path.strip():
            path = tool_input.get("file_path") if isinstance(tool_input.get("file_path"), str) else ""
        if not path.strip():
            return None
        return policies.write_reason(ctx, ctx.resolve(path))
    if tool in READ_TOOLS:
        return _read(ctx, tool, tool_input)
    if tool == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            return None
        from sdd_amber.hooks.guard import bash
        return bash.analyse(ctx, command)
    return None


def _read(ctx: Context, tool: str, tool_input: Dict[str, Any]) -> Optional[str]:
    if not ctx.source_read_denied():
        return None
    if tool == "Read":
        path = tool_input.get("file_path")
        return policies.read_reason(ctx, ctx.resolve(path)) if isinstance(path, str) and path.strip() else None
    base = tool_input.get("path")
    base_target = ctx.resolve(base) if isinstance(base, str) and base.strip() else ctx.resolve(ctx.cwd)
    if tool == "Grep":
        return policies.read_reason(ctx, base_target, tree=True)
    pattern = tool_input.get("pattern")
    if not isinstance(pattern, str) or not pattern.strip():
        return policies.read_reason(ctx, base_target, tree=True)
    return _glob_reason(ctx, base_target.abs, pattern)


def _glob_reason(ctx: Context, base: str, pattern: str) -> Optional[str]:
    """A ``Glob`` call reads the source when its literal start lies in the source, or when the source lies below
    that start and the rest of the pattern can reach it."""
    import fnmatch
    from sdd_amber.hooks.guard.context import GLOB_CHARS
    source = ctx.source_read_denied() or ""
    text = pattern.replace("\\", "/")
    segments = text.split("/")
    literal = []
    rest = []
    for index, segment in enumerate(segments):
        if any(c in segment for c in GLOB_CHARS):
            rest = segments[index:]
            break
        literal.append(segment)
    literal_path = "/".join(literal) or ("/" if literal else "")
    start = ctx.resolve(literal_path, base) if literal_path else ctx.resolve(base)
    if ctx.under(start.abs, source):
        return policies.source_text(ctx, source)
    if not ctx.under(source, start.abs):
        return None
    below = ctx.fold(source)[len(ctx.fold(start.abs).rstrip("/")) + 1:].split("/")
    for index, part in enumerate(below):
        if index >= len(rest):
            return None
        if rest[index] == "**":
            return policies.source_text(ctx, source)
        if not fnmatch.fnmatchcase(part, ctx.fold(rest[index])):
            return None
    return policies.source_text(ctx, source)
