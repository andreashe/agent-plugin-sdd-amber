"""A small shell reader for the guard: splits a Bash command into simple commands (argv plus redirections).

It understands quotes, backslash escapes, ``&&``, ``||``, ``;``, ``|``, ``&``, newlines, subshells ``( )``, groups,
command substitution ``$( )`` and backticks (also inside double quotes), process substitution, redirections with and
without file descriptor numbers, and here-documents (whose bodies are skipped). It does not expand variables, aliases,
functions or globs. It never raises.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

SEPARATORS = {"&&", "||", ";", "|", "&", "\n", "(", ")", "|&", ";;"}
SPECIAL_AFTER_BACKSLASH = set(" \t\n'\"$`\\;&|<>(){}*?[]#~")
REDIRECT_OPS = (">>", ">|", "&>>", "&>", ">&", "<<<", "<<-", "<<", "<&", "<>", ">", "<")


class Simple:
    """One simple command: ``argv`` (words with quotes removed) and ``redirects`` ``[(operator, target)]``."""

    def __init__(self) -> None:
        self.argv = []  # type: List[str]
        self.redirects = []  # type: List[Tuple[str, str]]
        self.separator = ""  # the separator that ended the command

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "Simple(%r, %r)" % (self.argv, self.redirects)


def _matching_paren(text: str, start: int) -> int:
    """Index after the ``)`` that closes the ``(`` at ``start - 1`` (quote-aware); ``len(text)`` when unclosed."""
    depth = 1
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            end = text.find("'", i + 1)
            i = n if end < 0 else end + 1
            continue
        if c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == "\\" else 1
            i += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return n


def parse(text: str, depth: int = 0) -> List[Simple]:
    """All simple commands in ``text``, including those inside substitutions (flattened)."""
    if depth > 8 or not isinstance(text, str):
        return []
    commands = []  # type: List[Simple]
    nested = []  # type: List[str]
    current = Simple()
    word = None  # type: Optional[str]
    pending_redirect = None  # type: Optional[str]
    heredocs = []  # type: List[Tuple[str, bool]]
    i = 0
    n = len(text)

    def finish_word() -> None:
        nonlocal word, pending_redirect
        if word is None:
            return
        if pending_redirect is not None:
            if pending_redirect in ("<<", "<<-"):
                heredocs.append((word, pending_redirect == "<<-"))
            else:
                current.redirects.append((pending_redirect, word))
            pending_redirect = None
        else:
            current.argv.append(word)
        word = None

    def finish_command(separator: str) -> None:
        nonlocal current
        finish_word()
        if current.argv or current.redirects:
            current.separator = separator
            commands.append(current)
        current = Simple()

    while i < n:
        c = text[i]
        if c == "'":
            end = text.find("'", i + 1)
            end = n if end < 0 else end
            word = (word or "") + text[i + 1:end]
            i = end + 1
            continue
        if c == '"':
            i += 1
            buf = ""
            while i < n and text[i] != '"':
                ch = text[i]
                if ch == "\\" and i + 1 < n and text[i + 1] in '"\\$`\n':
                    buf += text[i + 1]
                    i += 2
                    continue
                if ch == "$" and text.startswith("$(", i) and not text.startswith("$((", i):
                    end = _matching_paren(text, i + 2)
                    nested.append(text[i + 2:end - 1])
                    buf += text[i:end]
                    i = end
                    continue
                if ch == "`":
                    end = text.find("`", i + 1)
                    end = n if end < 0 else end
                    nested.append(text[i + 1:end])
                    buf += text[i:end + 1]
                    i = end + 1
                    continue
                buf += ch
                i += 1
            word = (word or "") + buf
            i += 1
            continue
        if c == "\\":
            if i + 1 < n and text[i + 1] == "\n":
                i += 2
                continue
            if i + 1 < n and text[i + 1] in SPECIAL_AFTER_BACKSLASH:
                word = (word or "") + text[i + 1]
                i += 2
                continue
            word = (word or "") + c  # a Windows path such as C:\x keeps its backslash
            i += 1
            continue
        if c == "$" and text.startswith("$(", i) and not text.startswith("$((", i):
            end = _matching_paren(text, i + 2)
            nested.append(text[i + 2:end - 1])
            word = (word or "") + text[i:end]
            i = end
            continue
        if c == "`":
            end = text.find("`", i + 1)
            end = n if end < 0 else end
            nested.append(text[i + 1:end])
            word = (word or "") + text[i:end + 1]
            i = end + 1
            continue
        if c in "<>" and text.startswith("(", i + 1) and word is None:
            end = _matching_paren(text, i + 2)
            nested.append(text[i + 2:end - 1])
            i = end
            continue
        if c == "#" and word is None:
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        if c in " \t\r":
            finish_word()
            i += 1
            continue
        if c == "\n":
            finish_command("\n")
            i += 1
            if heredocs:
                i = _skip_heredocs(text, i, heredocs)
                heredocs = []
            continue
        if c in "<>" or (c == "&" and text.startswith("&>", i)):
            if word is not None and word.isdigit():
                word = None  # a file descriptor number such as 2>
            else:
                finish_word()
            op = next(o for o in REDIRECT_OPS if text.startswith(o, i))
            i += len(op)
            if op in (">&", "<&"):
                j = i
                while j < n and text[j] in " \t":
                    j += 1
                k = j
                while k < n and (text[k].isdigit() or text[k] == "-"):
                    k += 1
                if k > j and (k >= n or text[k] in " \t\n;&|)"):
                    i = k  # duplicating a descriptor (2>&1, >&-): no file
                    continue
                op = ">" if op == ">&" else "<"
            pending_redirect = op
            continue
        if c in ";&|()":
            two = text[i:i + 2]
            op = two if two in ("&&", "||", "|&", ";;") else c
            finish_command(op)
            i += len(op)
            continue
        word = (word or "") + c
        i += 1
    finish_command("")
    for body in nested:
        commands.extend(parse(body, depth + 1))
    return commands


def _skip_heredocs(text: str, i: int, heredocs: List[Tuple[str, bool]]) -> int:
    for delimiter, strip_tabs in heredocs:
        while i < len(text):
            end = text.find("\n", i)
            line = text[i:] if end < 0 else text[i:end]
            i = len(text) if end < 0 else end + 1
            if (line.lstrip("\t") if strip_tabs else line).rstrip("\r") == delimiter:
                break
    return i
