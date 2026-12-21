"""Best-effort analysis of Bash commands for the guard (section 6.5, "Bash commands").

Three checks, each on every simple command found by :mod:`.shell` (also inside ``$( )``, backticks, ``bash -c``,
``sh -c``, ``eval``, ``cmd /c``, ``powershell -Command``, ``find -exec`` and behind ``env``, ``command``, ``exec``,
``nohup``, ``time``, ``timeout``, ``nice``, ``xargs``, ``sudo``):

1. git write operations (:func:`git_write`), denied for plugin agents and for everyone while a run is running;
2. writing constructs (redirections ``>``/``>>``/``&>``, ``tee``, ``sed -i``, ``perl -i``, ``rm``, ``rmdir``,
   ``unlink``, ``mv``, ``cp``, ``install``, ``ln``, ``touch``, ``truncate``, ``dd of=``, ``find -delete``): their
   *write targets* are checked with the same policies as the file tools;
3. naming the old-code folder while reading it is denied.
"""
from __future__ import annotations

import os
import re
from typing import Iterator, List, Optional, Tuple

from sdd_amber.hooks.guard import policies, shell
from sdd_amber.hooks.guard.context import GLOB_CHARS, Context, Target

ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "time", "case",
            "esac", "for", "in", "select", "function", "coproc"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "nice", "stdbuf", "sudo", "doas", "xargs", "timeout", "winpty",
            "ionice", "chronic", "unbuffer", "caffeinate"}
WRAPPER_VALUE_OPTIONS = {
    "nice": {"-n", "--adjustment"}, "xargs": {"-I", "-i", "-n", "-P", "-d", "-L", "-s", "-E", "-a", "--delimiter",
                                                "--max-args", "--max-procs", "--arg-file"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"}, "sudo": {"-u", "-g", "-C", "-D", "-h", "-p", "-U"},
    "stdbuf": set(), "ionice": {"-c", "-n", "-p"},
}
FIND_WRITERS = {"rm", "rmdir", "mv", "shred", "unlink", "truncate", "sed", "perl", "cp", "tee", "dd", "touch"}
SCRIPT_FLAGS_SED = "ef"
SCRIPT_FLAGS_PERL = "eEM"
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "ash", "busybox"}

# git subcommands that never write (anything not listed here or in CONDITIONAL counts as a write: fail closed)
GIT_READ_ONLY = {
    "status", "diff", "log", "show", "ls-files", "rev-parse", "blame", "annotate", "shortlog", "describe", "grep",
    "cat-file", "ls-tree", "rev-list", "merge-base", "diff-tree", "diff-files", "diff-index", "show-ref",
    "for-each-ref", "name-rev", "whatchanged", "version", "help", "check-ignore", "check-attr", "check-ref-format",
    "var", "count-objects", "show-branch", "cherry", "range-diff", "verify-commit", "verify-tag", "get-tar-commit-id",
    "column", "fsck", "show-index", "check-mailmap", "difftool", "instaweb", "request-pull", "bugreport",
}
GIT_CONDITIONAL = {"branch", "tag", "remote", "config", "stash", "worktree", "notes", "submodule", "reflog",
                   "symbolic-ref", "hash-object", "archive", "bisect", "lfs", "sparse-checkout"}
GIT_VALUE_GLOBALS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix",
                     "--config-env", "--list-cmds", "--attr-source"}


def basename(word: str) -> str:
    name = word.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


# --- unwrapping ---------------------------------------------------------------------------------------------------

def unwrap(argv: List[str], depth: int = 0) -> Iterator[List[str]]:
    """The real command(s) behind wrappers: ``env X=1 command git push`` -> ``git push``; ``bash -c 'a; b'`` ->
    ``a`` and ``b``."""
    args = list(argv)
    while args:
        while args and ASSIGNMENT.match(args[0]):
            args = args[1:]
        if not args:
            return
        name = basename(args[0])
        if args[0] in KEYWORDS:
            args = args[1:]
            continue
        if name == "env":
            args = args[1:]
            while args and (args[0].startswith("-") or ASSIGNMENT.match(args[0])):
                if args[0] in ("-u", "-C", "-S", "--unset", "--chdir", "--split-string") and len(args) > 1:
                    if args[0] in ("-S", "--split-string"):
                        args = args[1].split() + args[2:]
                        break
                    args = args[2:]
                else:
                    args = args[1:]
            continue
        if name in WRAPPERS:
            values = WRAPPER_VALUE_OPTIONS.get(name, set())
            args = args[1:]
            while args and args[0].startswith("-") and args[0] != "--":
                args = args[2:] if args[0] in values else args[1:]
            if args and args[0] == "--":
                args = args[1:]
            if name == "timeout" and args:
                args = args[1:]  # the duration
            continue
        if name in SHELLS or name == "eval" or name in ("cmd", "powershell", "pwsh"):
            script = _inline_script(name, args)
            if script is not None:
                if depth < 4:
                    for simple in shell.parse(script):
                        for inner in unwrap(simple.argv, depth + 1):
                            yield inner
                return
        if name == "find":
            yield args
            for inner in _find_exec(args):
                for real in unwrap(inner, depth + 1):
                    yield real
            return
        yield args
        return


def _inline_script(name: str, args: List[str]) -> Optional[str]:
    if name == "eval":
        return " ".join(args[1:])
    rest = args[1:]
    if name == "busybox" and rest and basename(rest[0]) in SHELLS:
        rest = rest[1:]
    if name == "cmd":
        for index, arg in enumerate(rest):
            if arg.lower() in ("/c", "/k"):
                return " ".join(rest[index + 1:])
        return None
    if name in ("powershell", "pwsh"):
        for index, arg in enumerate(rest):
            if arg.lower() in ("-command", "-c"):
                return " ".join(rest[index + 1:])
        return None
    for index, arg in enumerate(rest):
        if arg.startswith("-") and not arg.startswith("--") and "c" in arg[1:]:
            return rest[index + 1] if index + 1 < len(rest) else ""
        if not arg.startswith("-"):
            return None  # a script file: not analysed
    return None


def _find_exec(args: List[str]) -> Iterator[List[str]]:
    index = 0
    while index < len(args):
        if args[index] in ("-exec", "-execdir", "-ok", "-okdir"):
            end = index + 1
            while end < len(args) and args[end] not in (";", "+", "\\;"):
                end += 1
            yield args[index + 1:end]
            index = end
        index += 1


# --- git ----------------------------------------------------------------------------------------------------------

def git_write(argv: List[str]) -> Optional[str]:
    """``argv`` starts with ``git``: the offending subcommand text when it writes, else ``None``."""
    args = argv[1:]
    while args and args[0].startswith("-"):
        option = args[0]
        if option in ("--version", "--help", "-h"):
            return None
        if option in GIT_VALUE_GLOBALS and "=" not in option:
            args = args[2:]
        else:
            args = args[1:]
    if not args:
        return None
    sub = args[0].lower()
    rest = args[1:]
    if sub in GIT_READ_ONLY:
        return None
    if sub in GIT_CONDITIONAL and _conditional_read_only(sub, rest):
        return None
    return "git " + " ".join([args[0]] + rest[:2])


def _positionals(args: List[str], value_options: Tuple[str, ...] = ()) -> List[str]:
    out = []
    skip = False
    for arg in args:
        if skip:
            skip = False
            continue
        if arg in value_options:
            skip = True
            continue
        if arg.startswith("-"):
            continue
        out.append(arg)
    return out


BRANCH_LIST_FLAGS = {"-a", "--all", "-r", "--remotes", "-v", "-vv", "--verbose", "--list", "-l", "--show-current",
                     "--no-color", "--color", "--column", "--no-column", "-q", "--quiet", "--ignore-case", "-i",
                     "--omit-empty"}
BRANCH_LIST_VALUE = ("--contains", "--no-contains", "--merged", "--no-merged", "--points-at", "--sort", "--format",
                     "--abbrev")


def _conditional_read_only(sub: str, rest: List[str]) -> bool:
    if sub == "branch":
        listing = "--list" in rest or "-l" in rest
        skip = False
        for arg in rest:
            if skip:
                skip = False
                continue
            name = arg.split("=", 1)[0]
            if name in BRANCH_LIST_VALUE:
                skip = "=" not in arg
                continue
            if arg.startswith("-"):
                if arg in BRANCH_LIST_FLAGS or name in ("--color", "--column", "--abbrev"):
                    continue
                return False
            if not listing:
                return False  # a positional without --list creates a branch
        return True
    if sub == "tag":
        listing = any(a in ("-l", "--list") for a in rest)
        if listing:
            return not any(a in ("-d", "--delete", "-f", "--force", "-a", "-s", "-m", "-u") for a in rest)
        return not rest or all(a in ("-n",) or a.startswith("--sort") or a.startswith("--format") or
                               a.startswith("--contains") or a.startswith("--points-at") for a in rest)
    if sub == "remote":
        return not rest or all(a in ("-v", "--verbose") for a in rest) or (rest[0] == "get-url")
    if sub == "config":
        reading = {"--get", "--get-all", "--get-regexp", "--list", "-l", "--get-urlmatch", "--get-color",
                   "--get-colorbool"}
        writing = {"--unset", "--unset-all", "--add", "--replace-all", "--edit", "-e", "--rename-section",
                   "--remove-section"}
        if any(a.split("=", 1)[0] in writing for a in rest):
            return False
        if any(a in reading for a in rest):
            return True
        positionals = _positionals(rest, ("--file", "-f", "--blob", "--type", "--default", "--comment"))
        if positionals and positionals[0] in ("get", "list"):
            return True
        if positionals and positionals[0] in ("set", "unset", "rename-section", "remove-section", "edit"):
            return False
        return len(positionals) == 1  # `git config user.name` reads one key
    if sub == "stash":
        return bool(rest) and rest[0] in ("list", "show")
    if sub == "worktree":
        return bool(rest) and rest[0] == "list"
    if sub == "notes":
        return not rest or rest[0] in ("list", "show")
    if sub == "submodule":
        return bool(rest) and rest[0] in ("status", "summary", "foreach") and rest[0] != "foreach"
    if sub == "reflog":
        return not rest or rest[0] in ("show", "exists") or rest[0].startswith("-")
    if sub == "symbolic-ref":
        return len(_positionals(rest)) <= 1 and "-d" not in rest and "--delete" not in rest
    if sub == "hash-object":
        return "-w" not in rest
    if sub == "archive":
        return "--remote" not in " ".join(rest)
    if sub == "bisect":
        return bool(rest) and rest[0] in ("log", "view", "visualize", "terms")
    if sub == "lfs":
        return bool(rest) and rest[0] in ("ls-files", "status", "env", "version", "track") and \
            not (rest[0] == "track" and len(rest) > 1)
    if sub == "sparse-checkout":
        return bool(rest) and rest[0] == "list"
    return False


# --- writing constructs -------------------------------------------------------------------------------------------

def _split_options(args: List[str], value_options: Tuple[str, ...] = ()) -> Tuple[List[str], List[str]]:
    """``(options, positionals)``; ``--`` ends the options."""
    options, positionals = [], []  # type: List[str], List[str]
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            positionals.extend(args[index + 1:])
            break
        if arg.startswith("-") and arg != "-":
            options.append(arg)
            if arg in value_options and index + 1 < len(args):
                options.append(args[index + 1])
                index += 1
        else:
            positionals.append(arg)
        index += 1
    return options, positionals


def _target_dir(options: List[str]) -> Optional[str]:
    for index, option in enumerate(options):
        if option in ("-t", "--target-directory") and index + 1 < len(options):
            return options[index + 1]
        if option.startswith("--target-directory="):
            return option.split("=", 1)[1]
    return None


def write_targets(argv: List[str]) -> List[Tuple[str, str]]:
    """``[(word, mode)]`` that the command writes; mode ``exact``, ``tree`` (folder removed or moved) or
    ``into:<source word>`` (copy or move destination that may be a folder)."""
    name = basename(argv[0])
    args = argv[1:]
    if name in ("rm", "rmdir", "shred", "srm"):
        return [(p, "tree") for p in _split_options(args)[1]]
    if name in ("unlink",):
        return [(p, "exact") for p in args if not p.startswith("-")]
    if name in ("mv", "cp", "install", "ln", "rsync", "scp"):
        values = ("-t", "--target-directory", "-S", "--suffix", "-m", "--mode", "-o", "--owner", "-g", "--group",
                  "-e") if name != "ln" else ("-t", "--target-directory", "-S", "--suffix")
        options, positionals = _split_options(args, values)
        if name == "install" and "-d" in options:
            return [(p, "tree") for p in positionals]
        target = _target_dir(options)
        if target is not None:
            sources, dest = positionals, target
        elif len(positionals) >= 2:
            sources, dest = positionals[:-1], positionals[-1]
        else:
            return []
        found = [(dest, "into:" + s) for s in sources]
        if name == "mv":
            found += [(s, "tree") for s in sources]
        return found
    if name == "touch":
        return [(p, "exact") for p in _split_options(args, ("-d", "-t", "-r", "--reference", "--date"))[1]]
    if name == "truncate":
        return [(p, "exact") for p in _split_options(args, ("-s", "--size", "-r", "--reference"))[1]]
    if name == "tee":
        return [(p, "exact") for p in _split_options(args)[1]]
    if name == "dd":
        return [(a[3:], "exact") for a in args if a.startswith("of=")]
    if name in ("sed", "gsed", "perl"):
        return _in_place_files(name, args)
    if name == "find":
        execs = [basename(inner[0]) for inner in _find_exec(args) if inner]
        if "-delete" not in args and not any(e in FIND_WRITERS for e in execs):
            return []
        starts = []
        for arg in args:
            if arg.startswith("-") or arg in ("(", "!", ")"):
                break
            starts.append(arg)
        return [(p, "tree") for p in (starts or ["."])]
    return []


def _in_place_files(name: str, args: List[str]) -> List[Tuple[str, str]]:
    in_place = False
    script_given = False
    positionals = []  # type: List[str]
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--":
            positionals.extend(args[index + 1:])
            break
        if arg.startswith("--"):
            if arg.startswith("--in-place"):
                in_place = True
            elif arg in ("--expression", "--file") and index + 1 < len(args):
                script_given = True
                index += 1
            elif arg.startswith("--expression=") or arg.startswith("--file="):
                script_given = True
        elif arg.startswith("-") and len(arg) > 1:
            cluster = arg[1:]
            for pos, char in enumerate(cluster):
                if char == "i":
                    in_place = True
                    break  # the rest is a backup suffix
                if char in (SCRIPT_FLAGS_PERL if name == "perl" else SCRIPT_FLAGS_SED):
                    script_given = True
                    if pos == len(cluster) - 1 and index + 1 < len(args):
                        index += 1
                    break
                if char == "l" and name == "sed" and pos == len(cluster) - 1:
                    index += 1
                    break
        else:
            positionals.append(arg)
        index += 1
    if not in_place:
        return []
    if not script_given and positionals:
        positionals = positionals[1:]
    return [(p, "exact") for p in positionals]


# --- the analysis -------------------------------------------------------------------------------------------------

def analyse(ctx: Context, command: str) -> Optional[str]:
    """The deny reason for a Bash command, or ``None``."""
    if not isinstance(command, str) or not command.strip():
        return None
    simples = shell.parse(command)
    git_denied = ctx.agent is not None or ctx.run is not None
    source = ctx.source_read_denied()
    cwd = ctx.cwd
    git_found = None  # type: Optional[str]
    for simple in simples:
        for argv in unwrap(simple.argv) if simple.argv else iter([[]]):
            if argv and basename(argv[0]) in ("cd", "pushd") and len(argv) > 1 and not argv[1].startswith("-"):
                if "$" not in argv[1]:
                    cwd = ctx.resolve(argv[1], cwd).abs
            if argv and basename(argv[0]) == "git" and git_denied and git_found is None:
                git_found = git_write(argv)
            targets = write_targets(argv) if argv else []
            for word, mode in targets:
                reason = _check_target(ctx, word, mode, cwd)
                if reason:
                    return reason
        for op, word in simple.redirects:
            if op.startswith(">") or op.startswith("&>") or op == "<>":
                reason = _check_target(ctx, word, "exact", cwd)
                if reason:
                    return reason
    if git_found:
        who = "for the plugin's agents" if ctx.agent and not ctx.run else "while a run is in progress"
        return "sdd-amber guard: `%s` is a git write operation, denied %s. %s Read-only git (status, diff, log, " \
               "show, ls-files) is allowed." % (git_found, who, policies.NO_GIT)
    if source:
        named = _names_source(ctx, command, simples, source)
        if named:
            return policies.source_text(ctx, source)
    return None


def _expand(ctx: Context, word: str, cwd: str) -> List[str]:
    if not any(c in word for c in "*?["):
        return [word]
    import glob as glob_mod
    base = word if os.path.isabs(word) or word.startswith("/") else os.path.join(cwd, word)
    try:
        found = glob_mod.glob(base)[:200]
    except (OSError, ValueError, re.error):
        found = []
    return [word] + found


def _check_target(ctx: Context, word: str, mode: str, cwd: str) -> Optional[str]:
    if not word or word == "-" or "{}" in word or ctx.is_null_device(word):
        return None
    if "$" in word:
        # a variable cannot be expanded; a fixed folder before it still tells where the write goes
        prefix = word[:word.index("$")].replace("\\", "/")
        if "/" not in prefix or prefix.startswith("/") and prefix.count("/") == 1:
            return None
        return policies.write_reason(ctx, ctx.resolve(prefix.rsplit("/", 1)[0] + "/x", cwd))
    for item in _expand(ctx, word, cwd):
        if mode.startswith("into:"):
            target = ctx.resolve(item, cwd)
            source = mode[5:]
            reason = policies.write_reason(ctx, target)
            if reason:
                return reason
            if item.endswith("/") or item.endswith("\\") or os.path.isdir(target.abs):
                name = source.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
                if name and not any(c in name for c in GLOB_CHARS):
                    reason = policies.tree_write_reason(ctx, ctx.resolve(item.rstrip("/\\") + "/" + name, cwd))
                    if reason:
                        return reason
            continue
        target = ctx.resolve(item, cwd)
        reason = policies.tree_write_reason(ctx, target) if mode == "tree" else policies.write_reason(ctx, target)
        if reason:
            return reason
    return None


def _boundary(text: str, end: int) -> bool:
    return end >= len(text) or text[end] in "/\\'\";&|)<>`*?,:"


def _names_source(ctx: Context, command: str, simples: List[shell.Simple], source: str) -> bool:
    forms = {source, source.replace("/", "\\")}
    if len(source) > 1 and source[1] == ":":
        forms.add("/" + source[0] + source[2:])
    needles = {ctx.fold(f) for f in forms}
    cwd = ctx.cwd
    for simple in simples:
        words = list(simple.argv) + [w for _, w in simple.redirects]
        if words and basename(words[0]) in ("cd", "pushd") and len(words) > 1 and "$" not in words[1]:
            cwd = ctx.resolve(words[1], cwd).abs
        for word in words:
            folded = ctx.fold(word)
            for needle in needles:
                start = folded.find(needle)
                while start >= 0:
                    if _boundary(folded, start + len(needle)):
                        return True
                    start = folded.find(needle, start + 1)
            for part in [word] + ([word.split("=", 1)[1]] if "=" in word else []):
                if not part or "$" in part or part.startswith("-") or ctx.is_null_device(part):
                    continue
                if ctx.under(ctx.resolve(part, cwd).abs, source):
                    return True
    return False
