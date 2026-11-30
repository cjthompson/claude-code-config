#!/usr/bin/env python3
"""worktree-guard: keep agent edits out of a repository's main checkout, and
keep new worktrees in a configured location.

Hook modes, selected by argv[1]. argv[2] == "--codex" marks the Codex hook file.

  pre-tool-use   PreToolUse on Edit|Write|NotebookEdit|apply_patch and Bash.
                 File edits: the repository containing each *edited file* is
                 resolved (not the session cwd). An edit into a main checkout
                 (the working tree whose git dir is the repository's common
                 dir) is gated. Bash: a direct `git [-C dir] worktree add <path>`
                 whose path is outside the configured worktree location is gated.
                 Claude Code: `permissionDecision: "ask"`, so the user decides.
                 Codex: `"deny"`, because Codex parses "ask" but does not
                 support it; it would only log a hook failure.

  session-start  SessionStart. Injects worktree-rule.md as additionalContext,
                 with the configured worktree location filled in.

Worktree location, first valid source wins:
  1. env WORKTREE_GUARD_LOCATION
  2. <repo>/.claude/worktree-guard.json as {"location": "..."}. The current
     work tree is checked first, then the main checkout.
  3. <store>/config.json with the same shape. <store> is $WORKTREE_GUARD_HOME,
     else the platform data directory (worktree-guard under Application
     Support on macOS, %LOCALAPPDATA% or %APPDATA% on Windows,
     ${XDG_DATA_HOME:-~/.local/share} elsewhere).
  4. Default ../{branch}: advertised in the rule, never enforced.

Template placeholders: {project-root} (the main checkout), {repo} (its basename),
{branch}, {branch-slug} ("/" replaced by "-"), {date} (YYYY-MM-DD) and
{session-id}. A template needs {branch} or {branch-slug}. A relative template
resolves against {project-root}. Invalid values are skipped and noted in the
SessionStart context.

Bypass: in Claude Code, approve the `ask` prompt. For a whole session (the only
bypass in Codex), launch the agent with WORKTREE_GUARD_DISABLE=1. Hooks inherit
the launch-time environment, so a later shell export has no effect.

Bash checks cover direct git commands, including those in subshells, process
substitutions, backtick substitutions, and `bash -c` scripts. `eval`, shell variables,
double-quoted substitutions, and `cd` to a non-literal directory are not checked.

Fail-open: any unexpected error exits 0 with no output, so a bug here can
never block an edit.
"""
import datetime
import json
import os
import re
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULE_FILE = os.path.join(HERE, "worktree-rule.md")
PATCH_PATH_RE = re.compile(
    r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)

DISABLE_ENV = "WORKTREE_GUARD_DISABLE"
LOCATION_ENV = "WORKTREE_GUARD_LOCATION"
HOME_ENV = "WORKTREE_GUARD_HOME"
PROJECT_FILE = os.path.join(".claude", "worktree-guard.json")
DEFAULT_ADD = "git worktree add ../<branch>"
PLACEHOLDERS = frozenset(("project-root", "repo", "branch", "branch-slug", "date", "session-id"))
PLACEHOLDER_RE = re.compile(r"\{([^{}]*)\}")
# Regex for each placeholder whose value differs between worktrees. {project-root}
# and {repo} are fixed for a repository, so they are substituted before matching.
VARIABLE_PATTERNS = {
    "branch": ".+",
    "branch-slug": "[^/]+",
    "date": r"\d{4}-\d{2}-\d{2}",
    "session-id": "[^/]+",
}
SOURCE_LABELS = {
    "env": "env WORKTREE_GUARD_LOCATION",
    "project": ".claude/worktree-guard.json",
    "user": "user config",
}
MISSING = object()
SHELL_SEPARATORS = frozenset(("&&", "||", ";", ";;", "|", "|&", "&", "(", ")"))
PUNCTUATION_CHARS = frozenset("();&|")
PUNCTUATION_RE = re.compile(r"&&|\|\||;;|\|&|[;&|()]")
SHELLS = frozenset(("bash", "sh", "zsh"))
ENV_ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Quoted or escaped punctuation is swapped for private-use characters before shlex, so
# shlex never reads it as an operator. The swap is undone on each word.
MASK_CHARS = "();&|`<>"
MASK = {char: chr(0xE000 + index) for index, char in enumerate(MASK_CHARS)}
UNMASK = {mask: char for char, mask in MASK.items()}
MASK_RE = re.compile("[-]")
SHELL_VALUE_OPTIONS = frozenset(("-o", "+o", "--rcfile", "--init-file"))
SCRIPT_FLAG_RE = re.compile(r"-[A-Za-z]*c[A-Za-z]*")
MAX_NESTED_SHELLS = 3
REDIRECTING_GIT_VARS = frozenset(("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"))
# Git global options before `worktree`. -C is handled separately because it moves the directory.
GIT_VALUE_OPTIONS = frozenset(("-c", "--namespace", "--config-env"))
GIT_UNSUPPORTED_OPTIONS = frozenset(("--git-dir", "--work-tree"))
# `git worktree add` options that take a separate value. The joined forms (-bfoo,
# --orphan=foo, --reason=x) are single tokens and are skipped as flags.
ADD_VALUE_OPTIONS = frozenset(("-b", "-B", "--orphan", "--reason"))
EDIT_CODEX_NOTE = (" Codex cannot prompt, so this edit is blocked; the user can relaunch "
                   "with WORKTREE_GUARD_DISABLE=1 to allow main-checkout edits.")
BASH_CODEX_NOTE = (" Codex cannot prompt, so this command is blocked; the user can relaunch "
                   "with WORKTREE_GUARD_DISABLE=1 to allow it.")


def nearest_existing_dir(path):
    """Walk up from `path` to the closest directory that exists (Write may
    create new files in new directories)."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    while d and not os.path.isdir(d):
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent
    return d or None


def canonical(path):
    """`path` with symlinks resolved in its longest existing ancestor."""
    existing = nearest_existing_dir(path)
    if existing is None:
        return os.path.normpath(path)
    return os.path.normpath(
        os.path.join(os.path.realpath(existing), os.path.relpath(path, existing)))


def git(directory, *args):
    """Stdout of `git -C <directory> <args>`, or None when git fails."""
    try:
        out = subprocess.run(["git", "-C", directory, *args],
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


class Repo:
    """The repository that contains some directory."""

    def __init__(self, toplevel, is_main, main_root):
        self.toplevel = toplevel      # work tree containing the directory
        self.is_main = is_main        # True when that work tree is the main checkout
        self.main_root = main_root    # main checkout, the value of {project-root}

    @property
    def name(self):
        name = os.path.basename(self.main_root.rstrip(os.sep))
        return name[:-4] if name.endswith(".git") else name


def main_root_of(toplevel):
    """Path of the main worktree, the first entry of `git worktree list`."""
    for line in (git(toplevel, "worktree", "list", "--porcelain") or "").splitlines():
        if line.startswith("worktree "):
            return os.path.realpath(line[len("worktree "):])
    return toplevel


def repo_for(directory):
    """The Repo containing `directory`, or None outside a work tree."""
    out = git(directory, "rev-parse", "--path-format=absolute", "--is-inside-work-tree",
              "--git-common-dir", "--git-dir", "--show-toplevel")
    if out is None:
        return None
    lines = out.splitlines()
    if len(lines) < 4 or lines[0] != "true":
        return None
    common, gitdir, toplevel = (os.path.realpath(p) for p in lines[1:4])
    is_main = common == gitdir
    return Repo(toplevel, is_main, toplevel if is_main else main_root_of(toplevel))


def project_roots(repo):
    """Directories whose .claude/worktree-guard.json applies, in lookup order."""
    if repo is None:
        return []
    if repo.main_root == repo.toplevel:
        return [repo.toplevel]
    return [repo.toplevel, repo.main_root]


def target_paths(payload):
    """Return (paths, is_codex_patch) for the file edit described by `payload`."""
    tool_input = payload.get("tool_input") or {}
    if payload.get("tool_name") == "apply_patch":
        patch = tool_input.get("command")
        if not isinstance(patch, str):
            patch = tool_input.get("input")
        if not isinstance(patch, str):
            patch = ""
        return PATCH_PATH_RE.findall(patch), True
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    return ([target] if target else []), False


# --- worktree location -------------------------------------------------------

def check_template(value):
    """(template, None) when usable, else (None, reason)."""
    if not isinstance(value, str) or not value.strip():
        return None, "must be a non-empty string"
    if any(ord(ch) < 32 or ch == "`" for ch in value):
        return None, "must not contain control characters or backticks"
    leftover = PLACEHOLDER_RE.sub("", value)
    if "{" in leftover or "}" in leftover:
        return None, "unbalanced braces"
    names = PLACEHOLDER_RE.findall(value)
    unknown = [name for name in names if name not in PLACEHOLDERS]
    if unknown:
        return None, "unknown placeholder {" + unknown[0] + "}"
    if "branch" not in names and "branch-slug" not in names:
        return None, "must contain {branch} or {branch-slug}"
    return value, None


def read_setting(path):
    """(value, error). value is MISSING when the file or its "location" key is absent."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return MISSING, None
    except OSError:
        return MISSING, "could not be read"
    except ValueError:
        return MISSING, "is not valid JSON"
    if not isinstance(data, dict):
        return MISSING, "is not a JSON object"
    return data.get("location", MISSING), None


def store_dir(env, platform=None):
    override = env.get(HOME_ENV)
    if override:
        return override
    home = os.path.expanduser("~")
    platform = platform or sys.platform
    if platform == "darwin":
        return os.path.join(home, "Library", "Application Support", "worktree-guard")
    if platform.startswith("win"):
        base = env.get("LOCALAPPDATA") or env.get("APPDATA") or home
        return os.path.join(base, "worktree-guard")
    base = env.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return os.path.join(base, "worktree-guard")


def _accept(value, label, notes):
    template, reason = check_template(value)
    if reason:
        notes.append(f"ignored {label}: {reason}")
    return template


def resolve_template(env, roots, notes):
    """(template, source) for the first valid location setting, or (None, None)."""
    if env.get(LOCATION_ENV):
        template = _accept(env[LOCATION_ENV], SOURCE_LABELS["env"], notes)
        if template:
            return template, "env"
    for root in roots:
        value, error = read_setting(os.path.join(root, PROJECT_FILE))
        if error:
            notes.append(f"ignored {SOURCE_LABELS['project']}: {error}")
        elif value is not MISSING:
            template = _accept(value, SOURCE_LABELS["project"], notes)
            if template:
                return template, "project"
    value, error = read_setting(os.path.join(store_dir(env), "config.json"))
    if error:
        notes.append(f"ignored {SOURCE_LABELS['user']}: {error}")
    elif value is not MISSING:
        template = _accept(value, SOURCE_LABELS["user"], notes)
        if template:
            return template, "user"
    return None, None


def substitute(template, values):
    return PLACEHOLDER_RE.sub(lambda m: values[m.group(1)], template)


def example_path(template, repo, session_id):
    """A concrete path for display, with {branch} and {branch-slug} left as placeholders."""
    values = {
        "project-root": repo.main_root,
        "repo": repo.name,
        "branch": "<branch>",
        "branch-slug": "<branch-slug>",
        "date": datetime.date.today().isoformat(),
        "session-id": str(session_id) if session_id else "<session-id>",
    }
    path = os.path.expanduser(substitute(template, values))
    if not os.path.isabs(path):
        path = os.path.join(repo.main_root, path)
    return os.path.normpath(path)


def add_command(template, example):
    """The worktree-creation command to show for a configured template."""
    if template is None:
        return DEFAULT_ADD
    return f"git worktree add -b <branch> {example}"


def location_pattern(template, repo):
    """Regex for the worktree paths that `template` allows in `repo`."""
    values = {"project-root": repo.main_root, "repo": repo.name}
    text = PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), template)
    text = os.path.normpath(os.path.join(repo.main_root, os.path.expanduser(text)))
    # Split on the variable placeholders. Fixed text before the first one is
    # resolved through symlinks, so the same path matches however it was written.
    parts = PLACEHOLDER_RE.split(text)
    fixed = parts[0]
    resolved = canonical(fixed)
    if fixed.endswith(os.sep):
        resolved += os.sep
    pieces = [re.escape(resolved)]
    for index in range(1, len(parts)):
        if index % 2 == 1:
            pieces.append(VARIABLE_PATTERNS[parts[index]])
        else:
            pieces.append(re.escape(parts[index]))
    return re.compile("".join(pieces))


def location_matches(template, repo, target):
    """True when `target`, as written or symlink-resolved, fits the template."""
    pattern = location_pattern(template, repo)
    return any(pattern.fullmatch(path)
               for path in {os.path.normpath(target), canonical(target)})


def fill_bullets(text, lines):
    """Replace the {{LOCATION_BULLET}} line with `lines`, or drop it when empty."""
    out = []
    for line in text.split("\n"):
        if line == "{{LOCATION_BULLET}}":
            out.extend(lines)
        else:
            out.append(line)
    return "\n".join(out)


# --- Bash: direct `git worktree add` detection ---------------------------------

def _shell_script(tool_input):
    """Command text of a Bash call. Codex may send an argv list instead of a string."""
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if isinstance(command, list) and all(isinstance(part, str) for part in command):
        script = _script_argument(command)
        return script if script is not None else shlex.join(command)
    return command if isinstance(command, str) else None


def _script_argument(words):
    """Script of `shell [options] -…c… script`, where words[0] is the shell. None otherwise."""
    if not words or os.path.basename(words[0]) not in SHELLS:
        return None
    index = 1
    while index < len(words) and words[index].startswith(("-", "+")):
        word = words[index]
        if SCRIPT_FLAG_RE.fullmatch(word):
            return words[index + 1] if index + 1 < len(words) else None
        index += 2 if word in SHELL_VALUE_OPTIONS else 1
    return None


def _mask_line(line):
    """`line` with quoted or escaped punctuation masked, and unquoted backticks and `<(`/`>(`
    turned into subshell parens. None when the line already holds a mask character."""
    if MASK_RE.search(line):
        return None
    out = []
    quote = None  # "'" or '"' while inside quotes
    backtick_open = False
    index = 0
    while index < len(line):
        char = line[index]
        nxt = line[index + 1] if index + 1 < len(line) else ""
        if char == "\\" and nxt and quote != "'":
            out.append("\\" + MASK.get(nxt, nxt))
            index += 2
            continue
        if quote is not None:
            if char == quote:
                quote = None
                out.append(char)
            else:
                out.append(MASK.get(char, char))
        elif char in "'\"":
            quote = char
            out.append(char)
        elif char == "`":
            out.append(" ) " if backtick_open else " ( ")
            backtick_open = not backtick_open
        elif char in "<>" and nxt == "(":
            out.append(" ( ")
            index += 1
        else:
            out.append(char)
        index += 1
    return "".join(out)


def _unmask(word):
    return "".join(UNMASK.get(char, char) for char in word)


def _split_punctuation(tokens):
    """shlex merges adjacent punctuation (`);` is one token); split it into separators."""
    for token in tokens:
        if token and set(token) <= PUNCTUATION_CHARS:
            yield from PUNCTUATION_RE.findall(token)
        else:
            yield token


def _segments(tokens):
    """Yield (words, ending separator) for each command, split at separators."""
    segment = []
    for token in tokens:
        if token in SHELL_SEPARATORS:
            yield segment, token
            segment = []
        else:
            segment.append(token)
    yield segment, None


def _skip_assignments(words):
    """Index of the first word after leading NAME=value pairs. None when one of
    them redirects git's repository, so the segment is not checked."""
    index = 0
    while index < len(words) and ENV_ASSIGNMENT_RE.match(words[index]):
        if words[index].split("=", 1)[0] in REDIRECTING_GIT_VARS:
            return None
        index += 1
    return index


def _cd_target(where, args):
    """Directory after a literal `cd`, or None when it cannot be known statically."""
    if where is None:
        return None
    if not args:
        target = "~"
    elif len(args) == 1 and not args[0].startswith("-"):
        target = args[0]
    else:
        return None
    if any(c in target for c in "$`"):
        return None
    resolved = os.path.normpath(os.path.join(where, os.path.expanduser(target)))
    return resolved if os.path.isdir(resolved) else None


def _parse_git_add(words):
    """For words starting at `git`, return (dirs, path) when the command is
    `git ... worktree add`, else None. `dirs` are the -C arguments in order."""
    dirs = []
    index = 1
    while index < len(words) and words[index] != "worktree":
        word = words[index]
        if word == "-C" and index + 1 < len(words):
            dirs.append(words[index + 1])
            index += 2
        elif word in GIT_VALUE_OPTIONS:
            index += 2
        elif word in GIT_UNSUPPORTED_OPTIONS or word.startswith(("--git-dir=", "--work-tree=")):
            return None
        elif word.startswith("-"):
            index += 1
        else:
            return None
    if index + 1 >= len(words) or words[index + 1] != "add":
        return None
    index += 2
    while index < len(words):
        word = words[index]
        if word == "--":
            return dirs, (words[index + 1] if index + 1 < len(words) else None)
        if word in ADD_VALUE_OPTIONS:
            index += 2
        elif word.startswith("-"):
            index += 1
        else:
            return dirs, word
    return None


def worktree_adds(command, cwd, depth=0):
    """Yield (where, dirs, path) for each direct `git [-C dir] worktree add <path>`.
    `where` is the directory git starts in, moved by literal `cd` commands. A `( )` or
    `<( )` subshell, a backtick substitution, and a nested `bash -c` script restore the
    directory when they end; `case` patterns do not. Anything that cannot be read
    statically is skipped (fail open)."""
    where = cwd
    stack = []  # (where, open `case` count) before each "(", restored at its matching ")"
    cases = 0
    for line in command.replace("\\\n", " ").splitlines():
        masked = _mask_line(line)
        if masked is None:
            where = None
            continue
        try:
            lexer = shlex.shlex(masked, posix=True, punctuation_chars=True)
            lexer.whitespace_split = True
            tokens = list(_split_punctuation(lexer))
        except ValueError:
            where = None  # unbalanced quoting: later directories are unknown too
            continue
        for raw, ended_by in _segments(tokens):
            words = [_unmask(word) for word in raw]
            start = _skip_assignments(words)
            if start is not None and start < len(words):
                head = words[start]
                if head == "case":
                    cases += 1
                elif head == "esac":
                    cases = max(0, cases - 1)
                if head == "cd":
                    where = _cd_target(where, words[start + 1:])
                elif head in ("pushd", "popd"):
                    where = None
                elif head == "git" and where is not None:
                    parsed = _parse_git_add(words[start:])
                    if parsed is not None:
                        dirs, path = parsed
                        if path is not None and not any(c in path for c in "$`") and not any(
                                c in d for d in dirs for c in "$`"):
                            yield where, dirs, path
                elif depth < MAX_NESTED_SHELLS:
                    script = _script_argument(words[start:])
                    if script is not None:
                        yield from worktree_adds(script, where, depth + 1)
            if ended_by == "(":
                stack.append((where, cases))
            elif ended_by == ")" and stack and stack[-1][1] == cases:
                where = stack.pop()[0]


def bash_reason(payload, env):
    """Reason to gate this Bash call, or None when it is allowed."""
    command = _shell_script(payload.get("tool_input"))
    if command is None or "worktree" not in command:
        return None
    cwd = payload.get("cwd") or os.getcwd()
    for where, dirs, path in worktree_adds(command, cwd):
        directory = where
        for d in dirs:
            directory = os.path.normpath(os.path.join(directory, os.path.expanduser(d)))
        repo = repo_for(directory)
        if repo is None:
            continue
        template, source = resolve_template(env, project_roots(repo), [])
        if template is None:
            continue
        target = os.path.normpath(os.path.join(directory, os.path.expanduser(path)))
        if location_matches(template, repo, target):
            continue
        example = example_path(template, repo, payload.get("session_id"))
        return (f"`git worktree add` would create {target}, outside the worktree location "
                f"from {SOURCE_LABELS[source]} (`{template}`). Use "
                f"`{add_command(template, example)}` instead, unless the user said otherwise.")
    return None


# --- hook modes ----------------------------------------------------------------

def emit(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))


def add_hint(repo, payload, env):
    """The worktree command for `repo`, as shown in an edit reason."""
    template, _ = resolve_template(env, project_roots(repo), [])
    if template is None:
        return DEFAULT_ADD
    return add_command(template, example_path(template, repo, payload.get("session_id")))


def pre_tool_use(payload, env, codex):
    if env.get(DISABLE_ENV) == "1":
        return
    if payload.get("tool_name") == "Bash":
        reason = bash_reason(payload, env)
        if reason:
            emit("deny" if codex else "ask", reason + (BASH_CODEX_NOTE if codex else ""))
        return
    paths, is_codex_patch = target_paths(payload)
    codex = codex or is_codex_patch
    cwd = payload.get("cwd") or os.getcwd()
    hits = []
    for path in paths:
        target = os.path.normpath(os.path.join(cwd, os.path.expanduser(path)))
        directory = nearest_existing_dir(target)
        repo = repo_for(directory) if directory else None
        if repo is not None and repo.is_main:
            hits.append((target, repo))
    if not hits:
        return
    repos = {}
    for _, repo in hits:
        repos.setdefault(repo.toplevel, repo)
    roots = sorted(repos)
    hints = [add_hint(repos[root], payload, env) for root in roots]
    files = ", ".join(target for target, _ in hits)
    reason = (
        f"{files} {'is' if len(hits) == 1 else 'are'} in the main checkout of "
        f"{', '.join(roots)}. Work in a worktree ({' or '.join(dict.fromkeys(hints))}) "
        "unless the user said otherwise."
    )
    if codex:
        reason += EDIT_CODEX_NOTE
    emit("deny" if codex else "ask", reason)


def session_start(payload, env):
    if env.get(DISABLE_ENV) == "1":
        return
    with open(RULE_FILE, encoding="utf-8") as f:
        rule = f.read()
    repo = repo_for(payload.get("cwd") or os.getcwd())
    notes = []
    template, source = resolve_template(env, project_roots(repo), notes)
    lines = []
    command = DEFAULT_ADD
    if repo is not None and template is not None:
        example = example_path(template, repo, payload.get("session_id"))
        command = add_command(template, example)
        lines.append(
            f"- Worktree location: `{template}` (from {SOURCE_LABELS[source]}), e.g. "
            f"`{example}`. Create worktrees there with `{command}`; if the branch "
            "already exists, use `git worktree add <path> <branch>`. The worktree-guard "
            "hook asks before a Bash `git worktree add` outside this location (Claude "
            "Code asks; Codex denies).")
    lines.extend(f"- Note: {note}." for note in notes)
    text = fill_bullets(rule, lines).replace("{{WORKTREE_ADD}}", command)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": text,
    }}))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    codex = "--codex" in sys.argv[2:]
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if mode == "pre-tool-use":
            pre_tool_use(payload, os.environ, codex)
        elif mode == "session-start":
            session_start(payload, os.environ)
    except Exception:  # fail open
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
