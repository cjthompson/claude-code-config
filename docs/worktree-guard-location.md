# worktree-guard: configurable worktree location (v2)

## Context

`plugins/worktree-guard` keeps agent edits out of a repository's main checkout and tells the agent to create worktrees with a hardcoded `git worktree add ../<branch>`. Goal: the user chooses where worktrees go. The plugin advertises that location in the SessionStart rule and in edit prompts, and asks (Claude Code) or denies (Codex) a Bash `git worktree add` that targets a different location.

## Decisions

| Topic | Decision |
| --- | --- |
| Config sources | Env var `WORKTREE_GUARD_LOCATION`, then `<repo>/.claude/worktree-guard.json`, then `<store>/config.json`, then the default `../{branch}` |
| Location form | Path template with placeholders |
| Placeholders | `{project-root}`, `{repo}`, `{branch}`, `{branch-slug}`, `{date}`, `{session-id}` |
| Bash nudge (Claude Code) | `ask`, gated by the `if: "Bash(git *)"` filter |
| Bash nudge (Codex) | `deny`, with `WORKTREE_GUARD_DISABLE=1` as the bypass |
| Codex hook file | Separate `hooks/codex-hooks.json`, with the same hooks minus the Claude-only `if` and plus a `--codex` argument |

## Hook capabilities (verified this session against the official docs)

Claude Code (`code.claude.com/docs/en/hooks`):
- `hooks/hooks.json` plugin format: `{"description"?, "hooks": {...}}`.
- `matcher` matches `tool_name` only.
- A handler may set `"if"` with a permission-rule pattern such as `"Bash(git *)"`. It applies only to tool events, is evaluated per subcommand, and is best-effort: if the input cannot be split, the hook runs anyway. The script keeps its own exact check.
- Not confirmed: `if` inside a plugin `hooks/hooks.json`. The shape matches the documented handler fields, so it should work, but this needs a live `/hooks` check.

Codex (`learn.chatgpt.com/docs/hooks`):
- Loads `hooks/hooks.json` by default. The manifest `"hooks"` key overrides that path. The repo sets it to `./hooks/codex-hooks.json`.
- Shell commands match as `Bash`. Matchers are tool-name regexes only, with no `if` field.
- Bash and `apply_patch` carry the command in `tool_input.command`. The docs do not give its type, so both a string and an argv list are accepted.
- `turn_id` and `model` are Codex-specific extension fields, so the `--codex` argument is used rather than payload sniffing.
- `"ask"` is unsupported; `"deny"` works.

## Design

### Hook files

- `hooks/hooks.json` (Claude Code):
  - `PreToolUse[0]`: matcher `Edit|Write|NotebookEdit|apply_patch`, unchanged.
  - `PreToolUse[1]`: matcher `Bash`, handler with `"if": "Bash(git *)"`. The filter is broader than `git worktree add` so `git -C <dir> worktree add` is also caught.
  - `SessionStart`: unchanged.
- `hooks/codex-hooks.json` (Codex): the same entries without `if`, with ` --codex` appended to each `pre-tool-use` command. The Bash handler runs for every shell command; the script exits early unless the command contains `worktree`.
- `.codex-plugin/plugin.json`: `"hooks": "./hooks/codex-hooks.json"`.

Tests check that the two files are identical once `if` and `--codex` are removed, so they cannot drift.

### Config

Order, first valid source wins:
1. `WORKTREE_GUARD_LOCATION`.
2. `<repo>/.claude/worktree-guard.json` as `{"location": "..."}`. The current work tree is checked first, then the main checkout.
3. `<store>/config.json`. `<store>` is `$WORKTREE_GUARD_HOME`, else the platform data directory (same base as command-watchdog; `LOCALAPPDATA`, then `APPDATA`, on Windows).
4. Default `../{branch}`, advertised only.

Validation: a non-empty string; no control characters or backticks; no unknown or unbalanced placeholders; contains `{branch}` or `{branch-slug}`. An invalid value is skipped and noted in SessionStart.

### Templates

- `{project-root}` is the main checkout, from `git worktree list --porcelain`.
- `{repo}` is its basename, minus `.git`.
- `{branch}` is the branch as given. `{branch-slug}` is `/` replaced by `-`. `{date}` is local `YYYY-MM-DD`. `{session-id}` is the hook payload's `session_id`.
- `~` expands. A relative template resolves against `{project-root}`.

Command shown when configured: `git worktree add -b <branch> <path>`. For an existing branch: `git worktree add <path> <branch>`. Unconfigured: `git worktree add ../<branch>`, unchanged.

### Bash check (`worktree-guard.py`, `bash_reason`)

- Return immediately when `WORKTREE_GUARD_DISABLE=1`, or when the command does not contain `worktree`.
- Accept `tool_input.command` as a string, or as an argv list. An argv list whose shell takes a `-…c…` script (any flag order, `-o value` and long options skipped) is checked as that script; other argv lists are joined and checked as text.
- Join backslash-newline continuations and split lines.
- Mask quoted and escaped punctuation with private-use characters before `shlex`, so only unquoted operators split segments. A line that already contains a private-use character is skipped. Unquoted backticks and `<(`/`>(` become subshell parens.
- Tokenize with `shlex` (`punctuation_chars`) and split segments on shell separators.
- Track directory changes from literal `cd`. Unknown `cd`, `pushd` and `popd` make later directories unknown, and those commands are skipped.
- A `( )` subshell, a `<( )` process substitution, and a backtick substitution restore the directory when they close. A `case` pattern's `)` does not close a subshell.
- A `shell -…c… script` segment is checked recursively from the current directory, up to three levels deep. A `cd` in the script does not affect the caller.
- Double-quoted `$(...)` and backticks are not checked.
- Parse `git` global options: `-C` moves the directory; `-c`, `--namespace` and `--config-env` take a value; `--git-dir` and `--work-tree` cause a skip.
- Parse `worktree add`: `-b`, `-B`, `--orphan` and `--reason` take a value. Joined forms and `--` are handled. The first positional is the path.
- Skip when the path contains `$` or a backtick, when a `GIT_DIR`-style assignment is present, on parse errors, and outside git repositories.
- Match the resolved path against the template. The fixed prefix before the first variable placeholder is symlink-resolved. `{branch}` matches `.+`, `{branch-slug}` `[^/]+`, `{date}` `\d{4}-\d{2}-\d{2}`, `{session-id}` `[^/]+`. The path as written and its canonical form are both tried.
- A mismatch returns `ask` in Claude Code and `deny` in Codex.

Without a configured location, the Bash check is silent for every path.

### Decision by agent

| Case | Claude Code | Codex |
| --- | --- | --- |
| Edit into a main checkout | `ask` (unchanged) | `deny` (unchanged, plus `--codex` flag) |
| Bash `git worktree add` outside the location | `ask` | `deny` |

Codex detection uses the `--codex` argument. `apply_patch` is still treated as Codex for edits.

## Review (Opus, read-only) and outcome

The first review returned NEEDS REVISION. Outcomes:

- Adopted: full `git worktree add` option parsing; global `git` options; the structure test updated for both hook files; the test environment fixed; `cd` tracked; backslash continuation; `~` expansion; `fullmatch` and symlink-resolved prefix; reject control characters and backticks in templates; stale README and manifest text updated; `--codex` argument instead of `turn_id`; argv-list `tool_input` accepted.
- Adopted and chosen by the user: keep `if` with a separate Codex file (the review preferred dropping `if`); Codex Bash nudge is a deny.
- Partly disputed: the review said the Codex `tool_input` shape was unknown. The docs say Bash uses `tool_input.command` but do not state its type, so both forms are handled.
- Not adopted: a `"enforce": "off"` switch. The user chose a plain deny.
- Not changed: the config stays in the data directory, to match command-watchdog. The `%APPDATA%` fallback is included.

## Tests

- `plugins/worktree-guard/tests/test_worktree_guard.py`: 61 tests pass under the local `/usr/bin/python3`. The existing edit and apply_patch tests are unchanged.
- `tests/plugins/worktree-guard/structure.test.mjs`: 6 tests pass.

## Files

| File | Change |
| --- | --- |
| `plugins/worktree-guard/hooks/worktree-guard.py` | Config, templates, rule rendering, Bash check, `--codex` decision split |
| `plugins/worktree-guard/hooks/worktree-rule.md` | `{{WORKTREE_ADD}}` and `{{LOCATION_BULLET}}`; Bash bullet |
| `plugins/worktree-guard/hooks/hooks.json` | Bash entry with `if: "Bash(git *)"` |
| `plugins/worktree-guard/hooks/codex-hooks.json` | New: Codex copy, no `if`, `--codex` |
| `plugins/worktree-guard/.codex-plugin/plugin.json` | `hooks` path; descriptions |
| `plugins/worktree-guard/.claude-plugin/plugin.json` | Description |
| `.claude-plugin/marketplace.json` | Description |
| `plugins/worktree-guard/tests/test_worktree_guard.py` | New location and Bash tests |
| `tests/plugins/worktree-guard/structure.test.mjs` | Both hook files; `if` and `--codex` checks |
| `README.md` | Worktree-guard section, location setting, Bash hook, table row |

Not changed on this branch: versions and `CHANGELOG.md`. Per `CLAUDE.md`, both change only after merge to `main`.

## Open items

- Claude Code: confirm `if` in plugin `hooks/hooks.json` with `/hooks` after a restart, and try a `git worktree add` outside the location.
- Codex: confirm the plugin loads from `codex-hooks.json` and that a denied Bash command shows its reason. The CLI is installed at `/home/chris/.local/bin/codex`.
- Python 3.9: `/usr/bin/python3` here is 3.14. No 3.9 interpreter is installed, so 3.9 compatibility is unverified.
- `npm test`: five TypeScript fixture tests fail in this worktree because it has no `node_modules`; they pass on main.

## Workflow

- Branch `feat/worktree-guard-location` in `.claude/worktrees/worktree-guard-location` (gitignored).
- Nothing is committed yet. Commit and PR only when the user asks.
- After merge to `main`, follow `CLAUDE.md`: bump `package.json` and `package-lock.json`, add the changelog entry, and bump the plugin to `1.1.0` in both manifests and `marketplace.json`.
- Plugin-only change, so no `npm run install-packages` prompt.
