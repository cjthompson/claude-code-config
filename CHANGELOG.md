# Changelog

## v0.0.102 - 2026-12-23

### Changes
- **project-tasks**: tier table moves to Opus 5.6 and Sonnet 5.6. The Codex Astra reference is now `gpt-6.3-astra`, named-only and Codex-only because of cost. Other tiers are unchanged.

### Chores
- **project-tasks**: plugin version `2.5.1` in the Claude, Codex, and Cursor manifests and both marketplace entries; Claude marketplace metadata `1.0.7`, Cursor marketplace metadata `0.0.93`.

## v0.0.101 - 2026-11-30

### Fixes
- **worktree-guard**: the Bash check handles subshells, backticks, and nested shell scripts. Quoted parens and `case` patterns no longer change the directory it resolves against. `<( )` opens a subshell, and `bash [options] -c script` is checked up to three levels deep. Glued separators such as `);` and combined shell flags such as `zsh -lic` are checked. Double-quoted `$(...)` and backticks remain unchecked.

### Tests
- **worktree-guard**: 13 new cases for subshells, backticks, nested shells, and Codex argv scripts (77 total).

### Chores
- **worktree-guard**: plugin version `1.1.1` in both manifests and the Claude marketplace entry; Claude marketplace metadata `1.0.6`.

## v0.0.100 - 2026-11-26

### Features
- **worktree-guard**: configurable worktree location. Set it with `WORKTREE_GUARD_LOCATION`, `.claude/worktree-guard.json`, or the user config file (`WORKTREE_GUARD_HOME` overrides its directory). Templates support `{project-root}`, `{repo}`, `{branch}`, `{branch-slug}`, `{date}`, and `{session-id}`. The SessionStart rule and edit prompts show the configured `git worktree add` command; with no config, the output is unchanged.
- **worktree-guard**: a Bash `git worktree add` whose path is outside the configured location asks in Claude Code and is denied in Codex. Codex loads its own `hooks/codex-hooks.json`; Claude Code's Bash handler runs only for `git` commands, through an `if` filter.

### Tests
- **worktree-guard**: location resolution, the Bash parser, and both agents' decisions are covered. Structure tests check that the Claude and Codex hook files stay in sync.

### Chores
- **worktree-guard**: plugin version `1.1.0` in both manifests and the Claude marketplace entry; Claude marketplace metadata `1.0.5`.

## v0.0.99 - 2026-10-31

### Features
- **command-watchdog**: opt-in run statistics. Enable with `/command-watchdog:enable-stats`; each supervised command is then recorded in `stats.db` with its outcome, exit code, kill reason, timings, and, for killed runs, the last 20 output lines. `/command-watchdog:stats` reports totals and kills by reason, and `/command-watchdog:suggest-timeouts` proposes tight, medium, and long limits per command and applies the one you choose. `/command-watchdog:reset-stats` and `/command-watchdog:delete-stats` manage the data.
- **command-watchdog**: per-run limits. Leading `WATCHDOG_IDLE`, `WATCHDOG_MAX_RUNTIME`, and `WATCHDOG_POLL_CAP` assignments apply to that command only. `WATCHDOG_IDLE` is no longer injected into commands.
- **command-watchdog**: limits resolve per key across `[global]`, `[command:…]`, and `[rule:…]` sections in `watchdog-patterns.ini`. The first `[rule:…]` whose regex matches the original command wins.
- **command-watchdog**: a watchdog kill returns and records exit code 124; cancellation records `128 + signal`; launch failure records 125.

### Fixes
- **command-watchdog**: the rtk rewrite lookup is not recorded and ignores user `[rule:…]` sections, so no rule can remove its 15-second cap.

## v0.0.98 - 2026-10-14

### Features
- **statusline**: the model segment's lightning-bolt icon is colored by the session's effort level: gray for `low`, cyan for `medium`, yellow for `high`, orange for `xhigh`, and red for `max`. The bolt stays white when the level is absent or unrecognized. Width and gating are unchanged.

### Tests
- **statusline**: `buildModelTiers` tests cover per-level bolt colors in both tiers, white fallbacks, and unchanged visible text.

## v0.0.97 - 2026-10-04

### Chores
- **project-tasks**: plugin version `2.4.0` in all three host manifests and both marketplace catalogs, so marketplace installs pick up `--format`. Claude marketplace metadata `1.0.3`, Cursor `0.0.91`.

## v0.0.96 - 2026-10-04

### Features
- **project-tasks**: `task-db` read commands accept `--format md|json|pipe` (default `pipe`). `md` prints GFM tables for showing results, and `json` always prints one object keyed by part name. `--output-file` now confirms with a formatted `status` part.
- **project-tasks**: `task deps blocked` returns full task rows, the same columns as `task list`, with status `pending (blocked)`.

### Breaking
- **project-tasks**: `task get`, `plan get`, and `plan note list` default to `pipe` instead of JSON. Pass `--format json` for the old behavior. The skill and its references now pass `--format` explicitly.

## v0.0.95 - 2026-10-04

### Docs
- **project-tasks**: the task-db output-format plan now says pipe output escapes only a leading `##`, matching the code. A single leading `#` is left alone, so IDs like `#001` stay unescaped.

## v0.0.94 - 2026-10-04

### Fixes
- **worktree-guard**: the test suite no longer picks up `WORKTREE_GUARD_DISABLE` or `GIT_DIR`-style variables from the shell that runs it. Running the tests from a session launched with the documented disable switch had failed 10 of 17.

## v0.0.93 - 2026-10-04

### Docs
- `CLAUDE.md`: version bumps and `CHANGELOG.md` entries happen only on `main`, never on a feature branch or in a worktree.

### Chores
- Pinned this repo's project-tasks name to `claude-code-config` in `.claude/project-tasks.json`, matching the name its existing plans and tasks are stored under.

## v0.0.92 - 2026-10-01

### Features
- **worktree-guard** (new plugin): gates any file edit whose target is in a repository's main checkout, so edits happen in a git worktree instead. Claude Code asks for approval before the `Edit`/`Write`/`NotebookEdit`; Codex blocks the `apply_patch`, because Codex hooks cannot prompt. The check follows each edited file's repository, not the session's working directory. A `SessionStart` hook adds the worktree rule and user bypass phrases to the agent's context. Launch with `WORKTREE_GUARD_DISABLE=1` to turn it off for a session. Listed in the Claude Code and Codex catalogs.

## v0.0.91 - 2026-10-01

### Features
- **command-watchdog** `2.0.0`: add Codex plugin metadata and marketplace registration using the shared Claude-compatible hook and runner. Document installation, hook trust, and the macOS workspace sandbox's priority restriction; denied priority changes still stop execution with code 125.

### Fixes
- **command-watchdog**: stop the task group and reap its direct child when the watchdog receives SIGINT, SIGTERM, or SIGHUP. Cancellation exits with `128 + signal`.

### Changes
- **command-watchdog** `2.0.0`: every task starts at the lowest CPU priority (niceness 20 on macOS, 19 elsewhere), which descendants inherit. `WATCHDOG_NICE` no longer overrides priority, including for RTK rewrite decisions. If priority setup fails, the task is not executed and the watchdog exits 125 with the OS error. RTK retains its 15-second cap and skips rewriting if CPU contention causes a timeout.

## v0.0.90 - 2026-09-30

### Fixes
- Codex now lists the four additional skill-bundle plugins in its repository marketplace. Added a Cursor repository marketplace for the same eight plugins.
- Marked command-watchdog as unavailable on Codex and Cursor until host-native runtime support exists; removed the empty Cursor hook declaration and the false Codex hook-loading claim.

## v0.0.89 - 2026-09-27

### Features
- **claude-optin**: the MCP tab now lists every server Claude Code loads from disk, grouped by the file it comes from, in precedence order: enterprise `managed-mcp.json`, `managedMcpServers` in managed settings, local scope (`~/.claude.json` → `projects[<repo>].mcpServers`), every `.mcp.json` walking up from the current directory, user scope, and enabled plugins (`plugin:<plugin>:<server>`). Only `.mcp.json` rows toggle; the others are locked and say why.
- **claude-optin**: a name defined in several places gets one row per place. The copy Claude actually runs is live (managed > local > project if approved > user > plugin) and the rest are marked shadowed. While `managed-mcp.json` exists, every other row is marked ignored. Servers turned off in `/mcp` show "disabled in /mcp".
- **claude-optin**: `D` on a user-scope MCP server deletes it from `~/.claude.json` after a confirm.

### Fixes
- **claude-optin**: the `.mcp.json` walk now goes past `$HOME` and git roots like Claude Code does, and never reads `/.mcp.json`.
- **claude-optin**: an invalid MCP config file (bad JSON, or a server map that isn't an object) exits with an error naming the file instead of crashing.
- **claude-optin**: edits to `~/.claude.json` (trust, MCP delete) re-read and re-apply if Claude Code writes the file mid-update.
- **claude-optin**: the cursor skips MCP group header rows.

## v0.0.88 - 2026-09-27

### Fixes
- **claude-optin**: the Plugins tab no longer lists Claude Code's staging clones from in-progress or abandoned plugin fetches (cache folders named like `temp_github_<digits>_<suffix>`, shown as rows such as `.claude@temp_github_…`), or any cache folder starting with `.`. Plugins left in the cache but no longer installed are still listed so `D` can delete them. Abandoned temp folders stay on disk and are no longer removable from the TUI.

## v0.0.87 - 2026-09-27

### Changes
- **claude-optin**: MCP servers that no settings file enables or disables now show `default` in the source column instead of `pending`, matching the Plugins and Skills tabs. The dim `·` mark and the behavior are unchanged.

## v0.0.86 - 2026-09-27

### Changes
- **claude-optin**: the title line now shows the file your toggles will write, as `<scope> → <file>` (for example `~/work/repo → .claude/settings.local.json`, `GLOBAL defaults → ~/.claude/settings.json`, or `~/.claude.json` on the Trust tab). Before, the path sat at the end of the info line and was cut off at normal terminal widths.

## v0.0.85 - 2026-09-27

### Fixes
- **claude-optin**: a `.git` at `$HOME`, even a stray one holding only `info/`, no longer becomes the settings root. Toggles made outside a git repo were being saved to `~/.claude/settings.local.json` instead of the project's `.claude/settings.local.json`, so a project-level disable never cleared. This matches Claude Code, which skips a `$HOME` git root for settings but still uses it as the trust key.

## v0.0.84 - 2026-09-25

### Fixes
- **command-watchdog** `1.5.3`: wait-loop tracking now honors `pgrep` filters and direct `while`/`until` condition direction, keeps real targets such as `tail -f` instead of discarding them by executable name, and counts CPU from newly observed workers. Failed queries no longer fake progress or target absence; unsupported options and shell-expanded arguments are skipped. Grace periods honor `sleep` units. Ordinary throttled work loops keep normal output based idle detection.

## v0.0.83 - 2026-09-25

### Fixes
- **command-watchdog** `1.5.2`: fewer false wait-loop kills. The `target-gone` grace now outlasts one `sleep N` cycle, so a loop whose target exits mid-sleep finishes normally instead of returning `124`. `pgrep` invocations are parsed as shell words (`--`, `-u user`, `-x`, `-i` handled; unparseable ones skipped). Quoted paths with spaces are watched whole. A `bash -c` wrapper running real work counts as a `pgrep` target, and its children's CPU counts as activity; only shells that are themselves wait loops are ignored.

## v0.0.82 - 2026-09-25

### Fixes
- **command-watchdog** `1.5.1`: wait-loop target parsing no longer misreads the command. Relative paths (`./run.log`) resolve through an earlier `cd` instead of the watchdog's own directory, and are dropped when the `cd` target can't be resolved. `pgrep` patterns and paths the shell would expand (`"$pat"`, backticks) are skipped instead of matched literally, which could have killed a healthy loop as `target-gone`. Files the loop writes itself (`>`, `>>`, `tee`) no longer count as progress. The `watchdog-patterns.txt` header now says patterns only set idle windows.

## v0.0.81 - 2026-09-25

### Changes
- **command-watchdog** `1.5.0`: wrapped commands and everything they spawn run at the lowest CPU priority (`nice` 19) so long builds and test runs don't bog the machine down. `WATCHDOG_NICE` overrides it (`0` leaves priority unchanged). The watchdog process and the `rtk` rewrite decision keep normal priority.

## v0.0.80 - 2026-09-25

### Fixes
- **command-watchdog** `1.4.0`: `until`/`while … sleep` wait loops are judged by what they wait on, not by their own `echo -n .` output or the CPU of their `pgrep`/`grep` checks. Five loops had run 6+ hours matching each other's shells via `pgrep -f`. A `! pgrep` loop whose only matches are inline shells or watchdogs is killed within ~3 samples (`target-gone`). A loop whose `pgrep` targets, watched files, and in-group work (including `bash foo.sh` scripts) all stop progressing is killed after the idle window (`poll-idle`). Loops with no parseable target get a 30-minute cap (`WATCHDOG_POLL_CAP`). Kill messages tell the agent to read the log instead of polling again. Adds `plugins/command-watchdog/tests/`.

## v0.0.79 - 2026-09-25

### Fixes
- **lean-agents**: bump to `1.0.3` so `claude plugin update` fetches the `read-only` agent. It was added at `1.0.2` without a version bump, so cached installs kept the old four-agent copy. The marketplace and README descriptions now list `read-only`.

## v0.0.78 - 2026-09-24

### Fixes
- **claude-optin**: MCP state now resolves the way Claude Code 2.1.281 does. A disable in any settings layer wins, whichever file is nearer. Before, nearest-layer-wins showed a false `✓` for a local enable under a project or user disable, and no number of SPACE presses turned the server on. Rows now show `✓` approved, `✗` hidden, a dim `·` for pending approval (in neither list), and an orange `!` with "blocked by <layer>" when another layer overrides the local choice (the save badge says so too). In an untrusted repo, enables stay pending. SPACE keeps its three-state cycle (approved → hidden → pending), and `cycle_mcp` removes duplicate names from both lists before writing. Keypresses were never dropped.
- **claude-optin**: project settings (MCP lists, `enabledPlugins`, `skillOverrides`) are read and written at the git root, or the cwd outside git, instead of the nearest ancestor with a `.claude/` directory. Skill discovery is unchanged.
- **claude-optin**: after a toggle re-sorts the list, the cursor stays on the server that was toggled.

## v0.0.77 - 2026-09-24

### Changes
- **project-tasks**: align two-stage and run-task test scenarios with the host-aware model selection in `SKILL.md`. `tests/test-2stage-pipeline.md` adds a profile-resolution clause covering the `lean-agents` plugin profiles (`lean-agents:read-only` / `lean-agents:lean-executor`) → capability-equivalent host profiles → prompt-level read-only reinforcement when no structurally read-only subagent is available, with a matching **FAIL** criterion. `tests/test-run-task.md` adds a short cross-reference pointing at the authoritative treatment in the two-stage scenario. `SKILL.md`, `references/`, and unrelated test scenarios are unchanged; the skill frontmatter `model: haiku` is preserved.

## v0.0.76 - 2026-09-23

### Changes
- **claude-optin**: manage Claude Code's per-project trust flag (`projects[<key>].hasTrustDialogAccepted` in `~/.claude.json`). New `--trust [PATH]`, `--untrust [PATH]`, and `--trust-status` flags (`-g` lists every entry) use the same key Claude Code 2.1.280 does: the realpath of the git root, with a linked worktree mapped to its main checkout. `--trust-status` names the trusted ancestor that suppresses the trust dialog while the exact key stays untrusted (anthropics/claude-code#72896). Writes are strict-parse, atomic, mode-preserving, and no-op when unchanged; a malformed file is left untouched.
- **claude-optin**: new Trust tab in the TUI. Shows the current repo's key (every entry with `-g`, current key marked), with trusted/untrusted counts in the header. `space`/`enter` asks `Trust <path>?` / `Untrust <path>?` and `y` applies it; untrusting removes the flag rather than writing `false`. `l`/right shows onboarding fields and, on the current row, the suppressing ancestor.
- **claude-optin**: the badge-refresh timeout no longer cancels a pending confirmation, which also affected plugin delete.

## v0.0.75 - 2026-09-17

### Changes
- **output-styles**: the styles are plugin-provided, so their names are namespaced — `output-styles:Terse` and `output-styles:Concise`. A bare `Terse` matches no style, and Claude Code silently falls back to default behavior instead of reporting an error, so a dangling value disables the style with no symptom. The README documented the unprefixed names and a `npm run install-package output-styles` route that copied files into `~/.claude/output-styles/`; both are gone, and the prefix requirement plus the project-local write behavior of `/output-style` are now documented.
- **installer**: plugins are installed by shelling out to `claude plugin install` instead of copying their files into `~/.claude/`. The file-copy route is what manufactured the duplicate unprefixed style identifier. Adds `npm run install-plugins`, reads versions from `.claude-plugin/marketplace.json` (8 of 11 `plugin.json` files carry no `version`), dedupes `claude plugin list` by scope, and is idempotent — a plugin already at the target version runs no subprocess beyond the read-only probes. Never falls back to copying when the `claude` binary is missing; it reports the manual recovery commands instead.
- **installer**: `plugins/output-styles/manifest.json` is deleted. Its `files[]` key was the only thing driving the copy, and plugin discovery now gates on `.claude-plugin/plugin.json` so the descriptor survives without it.
- **installer**: warns after an install when a configured `outputStyle` matches no available style, naming the file and suggesting the prefixed name. Distinguishes a genuinely unresolvable value from one that resolves to a built-in while a namespaced style of the same name also exists, so a working `Concise` is not reported as broken. Also warns about stale style copies left in `~/.claude/output-styles/` by the old route. The check never writes, and a warning does not change the exit code.

## v0.0.74 - 2026-09-17

### Changes
- **command-watchdog**: synchronize the plugin manifest and Claude marketplace entry at version 1.3.0.

## v0.0.73 - 2026-09-17

### Changes
- **project-tasks**: replace retry completion with tiered validation, repair-in-place/restart recovery, and explicit cancellation dispositions with task-owned safety checks.
- **project-tasks**: use one agent-neutral, platform-native shared database by default; detect legacy stores without touching them and require a dry-run plus approval before cross-store migration.

## 2026-09-07

### Add
- project-tasks: new `/project-tasks:init` slash command that initializes the database (`$TASK_DB db init`) and loads the `project-tasks` skill.

## v0.0.72 - 2026-08-27

### Add --clear-plan to task update (unlink a task from its plan) (P001)
- references/plans.md — cross-reference plan-completeness side effect

## v0.0.71 - 2026-08-27

### Add --clear-plan to task update (unlink a task from its plan) (P001)
- registry.mjs — add --clear-plan flag + exclusive/atLeastOne rules
- handlers.mjs — clear plan_id/plan_anchor in taskUpdate
- SKILL.md — new section, Quick Reference row, When to Use bullet
- Tests — parser + integration + plan-read cases for --clear-plan

## v0.0.70 - 2026-08-26

### Changes
- **repo**: track Node 26 for development through `mise.toml` and declare Node `>=22.7.0` as the supported engine floor for the root package and installer.
- **statusline**: retain the explicit `node@24` runtime pin and document why it intentionally does not follow the development tool's moving Node version.

## v0.0.69 - 2026-08-26

### Tasks
- Add project plans, nested task commands, reconciliation, and source-safety guards (#plans, #task-db)

## 2026-08-17

### Fixes
- preserve verbatim empty plan bodies (#plans, #task-db)

### Tasks
- add forced lock-timeout rollback regression (#task-db, #testing)
- refresh project-tasks test and storage documentation (#docs, #task-db)
- make plan note task references project-qualified with legacy read compatibility (#plans, #task-db)

## 2026-08-16

### Tasks
- Run the haiku and Opus skill verification loop (#docs)
- README plans section and 2.0.0 version bump (#docs, #release)
- plan update lifecycle and cascades (#plans, #task-db)

## 2026-08-13

### Tasks
- plan create, get, and list handlers (#plans, #task-db)

## 2026-06-12

### Tasks
- Create tests/ directory structure mirroring plugins and packages (#testing)
- Create tests/README.md and index.md files for plugins and packages (#testing, #documentation)
- Create test-results.md files to track test execution results (#testing)
- Create test scenario files for textual plugin skills (#testing, #textual)

## 2026-03-21

### Tasks
- Add indicator that installed file hashes match (current) (#installer)

## v0.0.68 - 2026-08-14

### Fixes
- **plugins/typescript-development**: tightened the TypeScript LSP recovery proxy and its tests. Renamed `FrameReader` → `LspFrameReader`, `SessionSnapshot.observe` → `observeClient`, and `applyChanges` → `applyContentChanges` so the names match the plan's public surface. Dropped an unreachable inner branch in `handleServerRequest`. Forced `process.exit(1)` in `fail()` so an open stdin or child handle can't keep the wrapper alive past a fail-closed decision.
- **plugins/typescript-development**: split the recovery test so it verifies document restoration only, and added a separate test that verifies the plan's "cancel/error outstanding client requests on crash" rule by sending a request the fixture ignores (`textDocument/definition`) and asserting a `InternalError` (`-32603`) response with code/message intact.
- **plugins/typescript-development**: added four tests that close the coverage gaps from the plan: the five-step backoff sequence (`recovery 1/5 in 250ms` … `5/5 in 4000ms`) and nonzero exit on the 6th crash; `textDocument/didClose` removing the document from the replay snapshot; malformed `Content-Length` frames triggering a fail-closed exit; out-of-range `didChange` triggering a fail-closed exit. The crashing fixture now honors `TS_LSP_FIXTURE_CRASH_ALWAYS` and `TS_LSP_FIXTURE_NEVER_CRASH` so the retry and exhaustion tests are deterministic. Added `spawnProxy` and `waitFor` helpers and routed the recovery and exit tests through them.
- **repo**: added `"test": "node --test tests/**/*.test.mjs"` to `package.json` so the plan's `npm test && npm run typecheck` verification command works.

## v0.0.67 - 2026-08-12

### Changes
- **plugins/typescript-development**: added a TypeScript 7 language server via `.lsp.json` covering `.ts`/`.tsx`/`.mts`/`.cts`. The LSP command is a thin Node wrapper (`scripts/typescript-lsp.mjs`) that resolves `tsc` in priority order — `$TS_LSP_BIN`, `./node_modules/.bin/tsc` (only when it reports TypeScript 7), `$PATH`, then common Homebrew install paths — refuses to start anything other than TypeScript 7 with a clear stderr message, then spawns the resolved binary with `--lsp --stdio` and forwards `SIGTERM`/`SIGINT`/`SIGHUP` so restarts never orphan the server. Mirrors the python-scripting single-owner pattern; the new `tests/plugins/typescript-development/lsp.test.mjs` enforces structural integrity and asserts only `python-scripting` and `typescript-development` may carry a `.lsp.json`.
- **plugins/typescript-development**: the `.lsp.json` args reference the wrapper as `${CLAUDE_PLUGIN_ROOT}/scripts/typescript-lsp.mjs`. A bare relative path resolves against the LSP subprocess's working directory — the user's project, not the plugin — so it produced `MODULE_NOT_FOUND` and three failed restarts anywhere except this repo's own root. The wrapper also carries no `argv[1]` entry guard: Node realpath-resolves `import.meta.url` but not `argv[1]`, so under a symlinked or aliased invocation path such a guard silently skipped `main()` and exited 0 without ever speaking LSP. `lsp.test.mjs` covers both, including a behavioral probe that drives the wrapper through a symlink from a foreign cwd and requires a framed response.
- **plugins/typescript-development**: dropped `.lsp.json` from the structure test's forbidden list (it now has a positive existence assertion) and updated the marketplace registration fixture to include the new `"lsp"` keyword.
- **plugins/typescript-development**: appended `"lsp"` to the `keywords` arrays in both `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json` and to the entry in `.claude-plugin/marketplace.json`. README's `typescript-development` section now documents the LSP install requirements and the `$TS_LSP_BIN` override.
- **plugins/typescript-development**: upgraded the default Node LSP launcher into an LSP-aware TypeScript 7 recovery proxy. It delegates executable discovery to the unchanged Bash control launcher, snapshots open-document/configuration/workspace state, retries five native-server crashes with bounded exponential backoff, reseeds a replacement server, and bounds queued traffic. It keeps stdout protocol-only, writes concise crash evidence to stderr, fails closed for unsupported server-originated operations, and lets Claude Code take over after recovery exhaustion.

## Unreleased - 2026-08-14

### Fixes
- **project-tasks**: `task update` now performs the plan auto-advance the spec requires — moving a child to `in_progress` promotes its plan `pending → in_progress` in the same transaction. `references/plans.md` instructs the skill never to set a plan's status by hand for this, so nothing was doing it and plans stayed `pending` while their children ran. The update only ever promotes: a `completed` or `cancelled` plan is never dragged backwards by a late child update, a plan-less task is a no-op, and an invocation that also moves the task to another plan promotes the plan it now belongs to. (#plans, #task-db)
- **project-tasks**: `planDrift` now reports `staged`. `references/plans.md` defines a non-empty drift indicator as "a candidate is staged **or** the linked file no longer matches the applied hash", but only the file half was implemented, so an inline plan holding an unapplied proposal reported `n/a`. Both call sites passed hand-built partial objects rather than rows, so the missing column would have read as `undefined` and kept reporting nothing staged; `pending_hash` is now required to be present and absent throws. `staged` outranks `drifted`, since `plan propose` re-reads the file. (#plans, #task-db)
- **project-tasks**: removed a raw NUL byte used as an in-band diff sentinel in `plan-sync.mjs`. Runtime behavior was correct — it is stripped before emit — but the byte made the file binary to `grep`, and git's binary heuristic only inspects the first 8000 bytes, so it rendered as text purely by accident of where the constant sat. Now an escaped U+E000, guarded by a test asserting no source file carries a literal control character. (#task-db)

### Tasks
- **project-tasks**: implemented `plan update` — title, status and tag mutation with the confirmation rules the spec requires. Cancelling needs `--confirm-cancel` even when the plan has no children, and cascades to child tasks by marking them `cancelled` rather than deleting or orphaning them (`plan_id` is `ON DELETE RESTRICT`); already-terminal children are left untouched so their `updated` stays meaningful. Completing with non-terminal children needs `--force-complete`. Every status change writes one `status` note so `plan status` can narrate the transition. (#plans, #task-db)
- **project-tasks**: split the plan handlers into `lib/plan-read.mjs` (reporting) and `lib/plan-sync.mjs` (reconciliation), leaving `handlers.mjs` to the `db`/`task` commands and the plan CRUD. The integration suite's unimplemented-command roster is now derived from `PLAN_STUBS` rather than hand-listed, so it empties itself as handlers land and cannot silently go stale. (#task-db)
- **project-tasks**: implemented `plan tasks` (emits `#NNN|project|anchor|type|title|priority|status`, never filters children by repository) and `plan progress` (header with title, source, drift and N/M complete; task table with id, project, step, status, when, commit; deterministic one-paragraph summary; latest note; `--counts` emits `total|pending|in_progress|completed|cancelled|blocked`; both honor `--output-file`). Cross-project child tasks are returned unchanged. (#plans, #task-db)
- **project-tasks**: implemented `plan status` — prints the stored plan body verbatim, inserting a blockquote status line under each heading whose slugified text matches a task `plan_anchor`, and renders notes carrying that task ref beneath the matching heading; unattributed notes go in a History footer showing the last 10 (configurable via `--limit`) plus an `(N earlier notes)` line. When no heading matches any anchor, the body still prints verbatim and the unmatched anchors are warned to stderr — never silently falling back to a table. (#plans, #task-db)
- **project-tasks**: implemented the `plan propose` / `plan apply` / `plan discard` staging loop. `propose` re-reads `path` for linked plans and accepts `--content-file` only for inline plans (source-type guard errors match the spec verbatim); exits 3 with a unified diff when the candidate differs, 0 and clears staging when identical, 4 when the path is unreadable; refuses to stage when the candidate would produce a duplicate `plan_anchor`. `apply` promotes `pending_content`/`pending_hash`/`pending_at` into `content`/`content_hash`/`synced_at`, clears staging, and writes an `applied` auto-note with the hash — refusing when nothing is staged. (#plans, #task-db)
- **project-tasks**: implemented `plan attach` and `plan detach`. `attach` sets `path`, flips `source` to `linked`, stages the file content, and refuses while a different candidate is already pending. `detach` with a matching live hash copies current content in, clears `path`, flips to `inline`, records `origin_path`, and (`--delete-file`) unlinks the file. `detach` with a differing live hash requires `--confirm-source-change` and preserves the live bytes as `pending_content` for reconciliation rather than discarding them; a changed source file is left on disk and `--delete-file` is refused until the pending content is applied or discarded. (#plans, #task-db)

## Unreleased - 2026-08-13

### Tasks
- **project-tasks**: implemented the four `plan note` handlers — `add`, `list`, `replace`, `delete`. Note ids are allocated as `MAX(id)+1` inside the same `UPDATE` via `json_insert`, never round-tripped through JavaScript, so concurrent writers cannot collide; deleting a note leaves the remaining ids untouched and the next allocation at `MAX+1`. `add --kind` accepts only the writable kinds (`manual`, `tasks-created`, `reconciled`), `replace` preserves the original `ts` and stamps `edited`, and `--force` is required to replace or delete a helper-emitted lifecycle kind. Plan stub count drops 13 → 9. (#plans, #task-db)

## v0.0.66 - 2026-08-11

### Changes
- **claude-optin**: added a third "Skills" tab alongside Plugins and MCP Servers, backed by a new pure model (`discover_skills`, `skill_display`, `Settings` skill-override APIs) that resolves each skill's effective `on`/`name-only`/`user-invocable-only`/`off` state across local/project/user layers. Lists every discovered skill (personal, project, and active-plugin) with its source, resident token cost, and collision details.
- **claude-optin**: `Space` cycles a skill `on` → `name-only` → `off` (skipping `user-invocable-only`); `O`/`U`/`C` set explicit on / user-invocable-only / clear the override — all Skills-tab only.
- **claude-optin**: locked skills (plugin-backed, or author-locked via `disable-model-invocation: true`) show the same `🔒` icon Claude Code's own `/skills` command uses; expanding one explains why in place of collision paths, and the explanation soft-wraps to the live terminal width.
- **claude-optin**: added a color-coded legend (dark navy background for real contrast) above the footer, Skills-tab only, soft-wrapping to however many lines the terminal width needs.
- **claude-optin**: fixed two pre-existing rendering bugs surfaced by this work: a stale-glyph redraw artifact on expand/collapse transitions for double-width marks (`erase()` → `clear()`), and save/delete notification badges rendering on a plain background instead of matching the footer's reverse-video style.
- **claude-optin**: namespaced the Plugins tab's expanded child-row kinds (`skill`/`agent`/`other` → `plugin-skill`/`plugin-agent`/`plugin-other`), fixing a pre-existing bug where pressing Space on a plugin's expanded skill sub-row toggled the parent plugin instead of doing nothing.

## v0.0.65 - 2026-08-11

### Fixes
- **lean-agents**: scoped every cross-reference between the plugin's own four agents (`main`, `lean-executor`, `standard-executor`, `full-executor`) to `lean-agents:<name>` — a bare name fails to resolve as `subagent_type` and forces a retry. Built-in agents (`general-purpose`, `Explore`, `Plan`) stay unscoped.
- **lean-agents**: rewrote `main.md`'s Plan Mode Handoff to name the actual failure mode — a plan-mode workflow reminder instructing `ExitPlanMode` directly — instead of only the generic "when the plan is finished" trigger.
- **project-tasks**: scoped the two `lean-executor` subagent dispatch sites to `lean-agents:lean-executor`, the real production call site the bare-name bug affected.

## v0.0.64 - 2026-08-11

### Changes
- **output-styles**: added a banned-word rule to the top of both `concise` and `terse` styles, forbidding "load-bearing" (or "load bearing") in any reply.

## v0.0.63 - 2026-08-11

### Changes
- **statusline**: reworked terminal-width handling end to end. Removed the stale `RIGHT_RESERVE` right-margin reserve (Claude Code no longer renders anything in a right-aligned column) and its line-2 counterpart, a fixed `barWidth` threshold that shrank quota bars at `termWidth >= 120` regardless of whether the line actually needed the room — both were non-monotonic cliffs where widening the terminal by one column could drop more content. `fitSegments` now has a `priority` field (higher = kept longer) with a `PROTECTED_PRIORITY` floor instead of a `core` flag, and never drops model/context/branch/pwd down to nothing. Those four protected segments now shrink through their own tiers instead of vanishing or staying static: model (full name → first letter, e.g. `Sonnet 4.6` → `S`), context usage (four tiers: full → drop token count → drop bar → icon only), branch (three length tiers, replacing a blunt two-value cap), and the working directory's last path segment (new ellipsis truncation, shrinking only after everything above it is exhausted). Added `tests/packages/statusline/statusline-resize-sweep.mts`, a manual dev tool for rendering every width across a range to eyeball this behavior, and moved all statusline test source into `tests/packages/statusline/` so it can't ship as part of the installed package.

## v0.0.62 - 2026-08-09

### Changes
- **plugins/python-scripting**: documented portable Apple Python 3.9 `unittest` guidance: use dotted module names with `python -m unittest`, or use `unittest discover` with an explicit start directory and filename pattern when selecting tests by path. Added standalone structural regression coverage for the generic discovery command.

## v0.0.61 - 2026-08-06

### Changes
- **statusline**: `statusline.sh` no longer collapses every renderer failure into the fixed, misleading `Usage: parse error` text. It now captures the renderer's stdout/stderr separately, and on a non-zero exit logs the real exit code and stderr to `${XDG_STATE_HOME:-$HOME/.local/state}/claude/statusline-error.log` and shows `statusline: render failed (exit N) — see <log>` instead. A successful render's stdout is unaffected, and warnings the renderer intentionally discards (e.g. a bad `statusline-config.json`) still don't leak into the statusline text. This makes any future renderer failure diagnosable instead of a silent, unlabeled string.

## v0.0.60 - 2026-08-06

### Changes
- **statusline**: fixed a crash in `statusline-render.mts` where a `rate_limits` bucket (`five_hour`/`seven_day`) with usage but no `resets_at` yet caused `new Date(undefined * 1000).toISOString()` to throw `RangeError: Invalid time value`, uncaught. `statusline.sh` swallows the renderer's stderr and exit code, so this surfaced only as the generic, misleading statusline text `Usage: parse error`. The `resets_at` conversion is now guarded to fall back to `undefined` when the field is absent, matching what `buildQuotaLine` already handles. Added a regression test (`statusline-render.test.mts`).

## v0.0.59 - 2026-08-06

### Changes
- **repo**: the post-commit version-bump rule now names `package-lock.json` as a required step, in both `CLAUDE.md` and `AGENTS.md`. It previously listed only `package.json` and `CHANGELOG.md`, and the lockfile drifted on two consecutive bumps as a result — an independent review caught the `0.0.56`/`0.0.57` gap, then the `0.0.58` bump reintroduced it. The new step names both locations that need editing (top-level `version` and the root entry under `packages[""]`) and gives a one-line `grep` to verify before committing. Renumbered the following steps in both files. This commit follows the amended rule.

## v0.0.58 - 2026-08-06

### Changes
- **installer**: `enter` now always applies instead of being a no-op when nothing is toggled. With a pending selection it installs, with a pending removal it removes, and with neither it re-applies the packages already installed — a repair/confirm pass. The status line reflects which case applies (`↵ Install selected` / `↵ Apply removals` / `↵ Apply changes` / `↵ Re-apply / confirm`) and the footer hint changed from `enter install` to `enter apply`. This deliberately reverses the earlier gating design (`9ea7acc`, "InstallButton demoted to static status line (↵ Install / Nothing selected)"), where `enter` did nothing unless something was selected.
- **installer**: `installFiles` hash-compares source against destination before copying, so a re-apply reports `already up to date` rather than a misleading `Updated`, and does not rewrite the file. Verified by unchanged `mtime` across a re-apply. Side benefit: a destination that is a symlink into the repo is no longer clobbered with a real file copy, since the hash follows the link and matches. The `settings.json` merge already behaved this way; the file copy now matches it.
- **installer**: extracted the private `fileHash` helper from `lib/discover.ts` into `lib/hash.ts` so `lib/install.ts` can share it. No behavior change.
- **installer**: a run that finds nothing to do now reports "Nothing to do — no items selected." instead of an empty results screen.
- **installer**: recorded a `reapply-idempotency` manual test scenario and rewrote step 6 of `flat-checklist-navigation`, which asserted the now-removed "↵ Nothing selected" state. Also documented a **pre-existing** bug found while verifying: a files package whose items differ in install state (files present, `settings` key absent) removes and then immediately recopies itself, because `toggleItem` sets `markedForRemoval` without clearing `enabled`. Reproduces with this change reverted; fix belongs in `toggleItem` and is not attempted here.
- **repo**: synced `package-lock.json` to the current version. It recorded `0.0.57` at both the top-level and root-package entries while `package.json` said `0.0.58`, leaving committed npm metadata inconsistent and guaranteeing lockfile churn on the next `npm install`. This drift has now recurred across two consecutive bumps — an independent review caught the `0.0.56`/`0.0.57` instance, and the `0.0.58` bump reintroduced it — so the version-bump step needs to touch all three files, not two.

## v0.0.57 - 2026-08-03

### Changes
- **plugins/lean-agents**: fixed a broken escalation path — `main` and `standard-executor` were documented to spawn `full-executor` for `EnterPlanMode`/`ExitPlanMode`, but the harness blocks both tools inside any subagent regardless of its `tools:` frontmatter (confirmed by a live runtime error: "ExitPlanMode is not available inside subagents"). Removed the false escalation promise from `main.md`, `standard-executor.md`, and the plugin's routing `CLAUDE.md`. Added a "Plan Mode Handoff" section to `main.md`: instead of escalating or assuming plan-mode-ending is approval, `main` now ends its turn with a plain statement asking the user to exit plan mode and explicitly confirm before it runs any non-read-only tool. Added two new routing scenarios (`tests/scenarios.md`) covering this. No agent's `tools:` frontmatter changed — `full-executor` still lists the plan-mode tools as a harmless no-op for the untested case where it's run as a top-level session agent itself.
- **plugins/output-styles**: closed ten wording gaps in the Terse style that let a reply come back as markdown-free prose while formally breaking almost nothing. Label lead-ins are now caught whatever punctuation ends them (a period escaped the old colon/dash ban); one-fact-per-line can no longer be dodged by writing paragraphs instead of a labeled block; the detail menu applies after any answer, not just a brief one; labels must be short categories rather than sentences requoted in backticks, while verb-phrase labels like `Leave unchanged` stay legal; and the backtick rule is restated inside "Rules of the block" where facts actually get written.
- **plugins/output-styles**: banned first-person retrospective prose ("the key thing I'd been missing", "worth naming that I nearly…") — the largest single source of bloat in the sample reply, and previously uncovered by any rule.
- **plugins/output-styles**: added a required terminal `Result` block using the `✓`/`✗`/`○`/`●` status family, so a reply reports what has *not* happened instead of omitting it. `Result` is reserved for that block, and the old outcome-state rule folds into it rather than duplicating it.
- **plugins/output-styles**: acronyms must be expanded on first use, with an explicit `(expansion unknown)` form instead of passing a bare token through — an internal `MOD` went unexplained through an entire session, and inferring its meaning from context produced the wrong answer. Exemptions are a closed list plus literal identifiers like `PATH` and `HEAD`.
- **plugins/output-styles**: gave the comma rule a lawful form for enumerations (a noun list sharing one predicate is one fact) and gave `├─`/`└─` an applicability test (3+ links, genuine causation).

## v0.0.56 - 2026-07-31

### Changes
- **plugins/lean-agents**: any agent carrying the `Agent` tool now also carries `SendMessage`, so it can resume a sub-agent it already spawned instead of spawning a fresh one with no memory of the task. Updated `tools:` frontmatter and roster descriptions on `standard-executor`, `main`, and `full-executor`, plus the shared ladder rosters in the plugin's routing `CLAUDE.md`. `lean-executor` is unaffected — it has neither `Agent` nor `SendMessage`.

## v0.0.55 - 2026-07-29

### Changes
- **plugins/lean-agents**: `Glob`/`Grep` are no longer escalation triggers. `standard-executor` was documented as needing a `full-executor` spawn (~30–40k System-tools tokens) for any search work; since it has Bash, `rg`/`grep` (content) and `find` (path/filename patterns) cover the same ground without adding a tool to its roster. Updated the guidance in `standard-executor`, `full-executor`, `main`, `lean-executor`, and the plugin's routing `CLAUDE.md` so `LSP` (semantic navigation) and `AskUserQuestion` — not search — are what justify moving up the ladder. Also carved search out of the "do not improvise with the tools you have" rule, which previously contradicted using shell search. No agent's `tools:` frontmatter changed.
- **plugins/lean-agents**: added output-bounding guidance for shell search. `Grep` caps results at 250 by default; `grep -rn` does not, so the agents that search via Bash are now told to scope to a path, prefer `rg` (gitignore-aware) with `-l`/`-c`, cap with `head`, and exclude `node_modules`/`.git` when using `grep`/`find`. Agents that *do* hold `Glob`/`Grep` are told to prefer them over shelling out. Notes the `Bash(rg:*)`/`Bash(find:*)` permission prerequisite for `lean-executor`, which cannot escalate if a search is denied.
- **plugins/lean-agents**: first tests — `tests/scenarios.md` with 8 routing scenarios evaluated in three passes (bare rosters / OLD v0.0.54 guidance / current guidance), plus `tests/plugins/lean-agents/` index and results. Honest outcome: the suite did **not** reproduce spurious `full-executor` escalation for search, even under the old contradictory text, so this change is a consistency fix plus a search-hygiene improvement rather than a measured token saving. The measured delta is scenario 8 — `standard-executor` now emits bounded, gitignore-aware `rg -n` where the old text led it to an unbounded `grep -rn` at repo root with a temp-file spill. GREEN also caught a real defect in the first draft (`rg --include` is `grep` syntax), now fixed.
- **plugins/project-tasks**: fixed dispatch prompts that told a `lean-executor` (no `Glob`/`Grep`) to search with `Glob`/`Grep`, and a rule that forbade every command except `git log`/`Glob`/`Grep`/`Read`. Now specifies bounded `rg`/`find` while keeping the read-only constraint intact.

## v0.0.54 - 2026-07-22

### Changes
- **plugins/lean-agents**: new plugin. Houses the four reduced-toolset sub-agent profiles — `lean-executor` (6 tools: Bash, Edit, EnterWorktree, ExitWorktree, Read, Write), `standard-executor` (8 tools, includes Skill + Agent for self-escalation), `main` (12 tools, interactive profile with Glob/Grep/LSP/AskUserQuestion), and `full-executor` (31 tools, no MCP). Plus a plugin-scoped `CLAUDE.md` documenting the five-tier escalation ladder (lean → standard → main → full → general-purpose) and routing rules. Each agent's `description:` field embeds its tool roster for parent-agent comparison. Moved from `plugins/project-tasks/agents/` so the agents can evolve independently of the consumer skill.
- **plugins/project-tasks**: trimmed. The `agents/` directory was removed (all four agent files migrated to the new `lean-agents` plugin). The skill still dispatches to `lean-executor` and `general-purpose` by name — `lean-agents` must be enabled alongside `project-tasks` for those dispatches to resolve.

## v0.0.53 - 2026-07-10

### Changes
- **plugins/output-styles**: rewrote the "Terse" output style for clarity — each rule now stated exactly once (label-block spec was defined three times), resolved the conflicting 2+/two-bullet trigger rules in favor of a hard trigger at 2+ items, merged the overlapping plan-mode sections, consolidated the scattered filler bans and snippet exceptions, and cut dead meta-commentary. No rules lost; body reorganized from 14 sections into 7.

## v0.0.52 - 2026-07-02

### Changes
- **packages/git-utils**: `repos` now shows every repo currently in flight (not just one) to the right of the Phase 1 fetch progress bar, alphabetically listed and capped at 6 names with a "+K more" suffix beyond that — since fetches run in parallel, a single "first incomplete repo" display could get stuck on a slow repo while the bar advanced from others finishing.

## v0.0.51 - 2026-07-02

### Changes
- **packages/git-utils**: fixed `repos` not exiting on Ctrl-C (SIGINT) or SIGTERM — the previous combined `EXIT INT TERM` trap never called `exit`, so the script would resume execution after cleaning up backgrounded jobs instead of terminating. It now uses a `cleanup()` function plus explicit `INT`/`TERM` traps that exit (130/143) after cleanup.

## v0.0.50 - 2026-07-01

### Changes
- **packages/git-utils**: `repos` no longer hangs on interactive git/gh credential, SSH host-key, or passphrase prompts — prompts are disabled, subprocess stdin is redirected, network calls are wrapped with a timeout where available, and the whole process group is killed on exit/interrupt.

## v0.0.49 - 2026-06-28

### Changes
- **packages/git-utils**: added a package README documenting the `repos` script's usage, `--sync` flag, requirements, and configuration; linked from the top-level README.
- **packages/claude-optin**: added MCP server management. The TUI now has two tabs — Plugins and MCP Servers — switched with `Tab`, sharing the same keybindings and three-state (inherit → on → off) toggling. Servers are discovered from every `.mcp.json` found walking the current directory up to `$HOME`, plus user-scope servers in `~/.claude.json`; toggling moves a name between `enabledMcpjsonServers` / `disabledMcpjsonServers` so a disabled server stays defined but loads no context. Names listed in settings with no matching definition are shown flagged as orphans. The `D` (delete) hint now shows only on the Plugins tab, since delete is plugin-only. Added a `test_claude_optin.py` unit suite covering discovery and settings logic.

## v0.0.48 - 2026-06-25

### Changes
- **packages/claude-optin**: added README documenting the token-reduction purpose, installation, keybindings, and how to enable/disable plugins at the user and project level.

## v0.0.47 - 2026-06-23

### Changes
- **packages/git-utils**: added `repos` script — workspace-level git status, branch sync, local changes, and open PRs for every repo in a directory, with interactive pull/push offers.

## v0.0.46 - 2026-06-23

### Changes
- **plugins**: removed `version` field from all `plugin.json` files. Claude Code now uses the git commit SHA for update detection, so every commit auto-delivers to marketplace subscribers.

## v0.0.45 - 2026-06-23

### Changes
- **CLAUDE.md**: clarified that `npm run install-packages` is only needed for `packages/` changes; `plugins/` are installed via marketplace and take effect automatically.

## v0.0.44 - 2026-06-23

### Changes
- **skills**: added `disable-model-invocation: true` to 5 advisory/reference skills (`agent-team-development`, `orchestration-strategy`, `rust-coding`, `textual-api-reference`, `textual-css-reference`) to prevent auto-triggering on description match and reduce unnecessary token usage. All 5 remain explicitly invocable by name.

## v0.0.43 - 2026-06-22

### Changes
- **project-tasks**: the SQLite helper now ships inside the plugin at `bin/task-db` instead of being copied to `~/.claude/task-db.mjs` by the TUI installer (the plugin `manifest.json` that drove that copy was removed; it no longer appears in `install-packages`). SKILL.md resolves the helper once into `$TASK_DB`: on Claude Code the plugin's `bin/` is on the Bash tool's `PATH`, so it uses the bare `task-db` command; on other hosts (e.g. Codex) or TUI-installer setups it falls back to `node <path>/bin/task-db`, with the legacy `~/.claude/task-db.mjs` as a last resort. The DB location is configurable via `PROJECT_TASKS_HOME`/`CODEX_HOME` (defaults to `~/.claude`), and a `.codex-plugin/plugin.json` makes the plugin installable under Codex. Supersedes the `feat/codex-support` branch's approach.

## v0.0.42 - 2026-06-22

### Changes
- **installer**: `files`-type packages now support an optional `destDir` field in `manifest.json` (with `~` expansion, defaulting to `~/.claude/`). Discovery, install, and remove all honor it.
- **claude-optin**: now installs to `~/.local/bin/` instead of `~/.claude/`, so it can be run as a bare `claude-optin` command when `~/.local/bin` is on `PATH`. Manifest example, README, and install destination updated.

## v0.0.41 - 2026-06-13

### Fixes
- **textual-api-reference**: add explicit import module notes for `ContentSwitcher` (`from textual.widgets`, NOT `textual.containers`) and `MarkdownViewer` — live Step 9 test caught an ImportError from the wrong module
- **tests/textual**: record Steps 8–10 progressive test results; Step 8 caught `Select.BLANK` hallucination (GREEN correctly used `Select.NULL`); Step 9 caught wrong ContentSwitcher import; Step 10 was a TIE (both approaches correct)

## v0.0.40 - 2026-06-13

### Features
- **tests/textual**: add `run_textual_test.py` — headless Textual CSS test runner using `run_test()` harness; exits 0 on clean CSS, exits 1 with exact property errors and line numbers
- **tests/textual**: add `test-textual-app-progressive.md` — 10-step progressive test suite building a real Textual chat app; validates both CSS correctness (via runner) and widget API usage (via Haiku judge); replaces knowledge-retrieval prompts with task-based coding prompts that simulate actual agent usage

## v0.0.39 - 2026-06-13

### Fixes
- **tests/textual**: record first two CSS test runs; fix grid scenario (prompt now covers rows + columns; MUST NOT items now say "recommended as correct" not "appears in response")
- **skill-testing**: add two MUST/MUST NOT authoring rules discovered during live test runs: MUST items must be naturally triggered by the prompt; MUST NOT items must be phrased as "recommended as correct" to avoid false failures when agents correctly call out wrong properties

## v0.0.38 - 2026-06-12

### Features
- **skill-testing**: add Haiku judge agent as the authoritative verification step. After every run (baseline and GREEN) a separate Haiku subagent checks each MUST/MUST NOT item against the response text, quotes evidence, and returns a PASS/FAIL/PARTIAL verdict. Orchestrating agent no longer judges output itself. Adds full judge prompt template and updates Running Tests steps.

## v0.0.37 - 2026-06-12

### Tests
- **textual/test-textual-css-reference**: expand from 4 to 10 scenarios; 6 new tests cover the "adjacent property" and "wrong value" failure modes that cause app crashes: display values, grid-columns vs grid-template-columns, text-style vs font-*, overflow axis requirement, margin: auto invalidity, and Textual-specific border styles.

## v0.0.36 - 2026-06-12

### Tests
- **textual/test-textual-api-reference**: revamp 4 existing scenarios (Button label default, Input Blurred message) and add 4 new ones covering Select sentinel/message fabrication, ContentSwitcher message fabrication, Footer reactive attrs, and Toast creation pattern.

## v0.0.35 - 2026-06-12

### Fixes
- **textual/textual-api-reference**: validated all 37 widgets against official docs; removed 5 fabricated messages/attributes, corrected 10 wrong defaults, fixed 6 wrong APIs, added ListItem (missing widget), Footer reactive attrs, shared attributes section, and ToggleButton base documentation.

## v0.0.34 - 2026-06-12

### Features
- **tests**: add `tests/` directory infrastructure mirroring `plugins/` and `packages/` layout, with `README.md`, `index.md`, and `test-results.md` in each subdirectory. Textual plugin gets `test-textual-css-reference.md` and `test-textual-api-reference.md` with MUST/MUST NOT acceptance criteria.
- **skill-testing**: new package with `SKILL.md` documenting the full skill-testing process — directory structure, scenario file format, baseline (RED) + GREEN test runs, and PASS/FAIL/PARTIAL evaluation criteria.

## v0.0.33 - 2026-06-12

### Features
- **textual**: new plugin with two reference skills — `textual-css-reference` (valid CSS properties, types, invalid properties, and common mistakes) and `textual-api-reference` (complete built-in widget reference covering all widgets with reactive attributes, constructor parameters, and messages emitted). Registered in marketplace.json.

## v0.0.32 - 2026-06-07

### Features
- **project-tasks**: replace the single-line `git remote || basename` project lookup with a 3-tier mechanism — Tier 1 walks up from cwd to the git toplevel (or `/` when not in a git repo) looking for `.claude/project-tasks.json`; Tier 2 falls back to a normalized git remote URL (matches `normalizeProject()` in `task-db.mjs`, so SSH/HTTPS/with-or-without-`.git` collapse to the same key); Tier 3 falls back to the git toplevel basename in git repos only. When all three tiers return empty, the skill now prompts the user to provide a name and offers to create `.claude/project-tasks.json` — preventing the silent directory-basename fallback that fragmented task lists across agents and worktrees. Project reads trim whitespace and tolerate malformed JSON; project writes use `JSON.stringify` so quoted/escaped names round-trip correctly. README updated.
- **project-tasks**: new test `test-project-discovery.md` covers all four scenarios (file at project root, file at project root with nested cwd, no file with git remote, no file and no git).

## v0.0.31 - 2026-06-04

### Features
- **task-db**: canonicalize project name at the SQL boundary via `normalizeProject()`, so all URL forms (SSH/HTTPS, with/without `.git`, with/without trailing slash) collapse to the same `host/owner/repo` key. Future inserts/queries automatically land in the right list.
- **task-db**: new `migrate` subcommand rebuilds the `project` column for existing fragmented data. SELECT DISTINCT project → run each through the normalizer → build a (old → new) map → renumber `seq` per source to `MAX(target.seq)+1` (so the `UNIQUE(project, seq)` constraint can't trip on overlapping seqs) → bulk-update `project`. Idempotent; a second run is a no-op.

## v0.0.30 - 2026-06-04

### Fixes
- **Statusline**: fix root cause of `(0/200K)` display — Claude Code 2.x moved token counts into `context_window.current_usage` and added `total_input_tokens` as the authoritative sum; `totalContextTokens` now reads these correctly instead of looking for flat top-level fields that no longer exist

## v0.0.29 - 2026-06-04

### Fixes
- **Statusline**: fix `(0/200K)` display when Claude Code sends only `used_percentage` (not `input_tokens`/`cache_*` fields) — now derives approximate token count as `round(pct * windowSize / 100)`; also restores time-to-fill ETA which was silently suppressed in the same scenario

## v0.0.28 - 2026-06-04

### Fixes
- **Statusline**: clamp displayed percentage to 100 when tokens exceed the effective window size (an over-100% value was printed as raw text alongside a maxed bar)
- **Statusline**: unify bar and ETA numerators via `totalContextTokens()` — both now use `input_tokens + cache_creation + cache_read` so they agree on "used"
- **Statusline**: normalize model display names for override lookup by stripping `"Claude "` prefix and `"(NM context)"` suffixes, preventing silent override loss on Anthropic version renames
- **Statusline**: add `existsSync` short-circuit to config loader (avoids wasted syscall + exception per render when config is absent); distinguish parse errors from missing-file and warn on malformed JSON
- **Statusline**: harden all e2e config-writing tests with `try/finally` cleanup so a failed assertion never leaves a stale `statusline-config.json` in the source tree
- **Statusline**: ship `statusline-config.json` example config; installer seeds it to `~/.claude/`; update README for `sections` whitelist (replaces the old `disabledSections` blacklist)
- **Statusline**: add regression tests for clamping, ETA/bar consistency, and normalized model name matching; fix pre-existing test bugs (progressBar space char, shortenPath single-segment preservation, branch prefix stripping, PCT glyph vs ASCII %, used/max format)

## v0.0.27 - 2026-06-03

### Features
- Statusline now supports per-model context-window size overrides via `~/.claude/statusline-config.json`. Configure custom window sizes with a `modelContextWindows` map (e.g. `{"Claude Sonnet 4.6": 200000}`). The percentage calculation is now token-based, accounting for cache tokens: `round((input_tokens + cache_creation_input_tokens + cache_read_input_tokens) / context_window_size * 100)`, with fallback to `used_percentage` for backward compatibility. New functions `resolveContextWindowSize` and `computeUsedPct` are exported and tested. Adds 18 new tests (7 + 10 unit + 1 E2E).

## v0.0.26 - 2026-06-03

### Features
- Statusline context segment now appends the absolute context-window maximum in parentheses after the progress bar, e.g. `80% ████░░░░ (200K)` or `80% ████░░░░ (1M)`. Lets you see at a glance which model class is active. Renders via new `formatTokenCount` helper; gracefully omitted when `context_window_size` is absent (early-session case). Adds 10 tests (7 unit + 3 E2E).

## v0.0.25 - 2026-06-03

### Fixes
- Extend `task-db` `update` command to support all task fields: `--type`, `--title`, `--created`, `--completed-at`, `--feedback`, and repeatable `--tag`, `--req`, `--dep` flags. Adds `feedback` and `completed_at` columns via migration in the `init` command.

## v0.0.24 - 2026-05-20

### Features
- Add `output-styles` package shipping a new `Concise` style — terse one-or-two-sentence answers and action lists routed into TaskCreate calls. Install with `npm run install-package output-styles` and select via Claude Code's `/output-style` picker.

### Fixes
- Installer (`installFiles`) now creates parent directories before copying, enabling `files`-type packages to ship files into nested paths like `output-styles/<name>.md`.

## v0.0.23 - 2026-04-30

### Tasks
- Add two-entry TaskList approach: Scout and Execute as separate TaskList entries
- Add 2-stage pipeline test document with full state transition coverage (pending → scouting → executing → completed)
- Add comment to test-run-task.md noting it covers pre-2-stage single-agent dispatch
- Add test task demonstrating 2-stage pipeline execution with persistent task list

## v0.0.22 - 2026-03-30

### Fixes
- Remove dead `depends_on` column migration from task-db init that caused "duplicate column name" error on existing databases
- Remove one-off `migrate-tasks.ts` script and associated npm scripts — markdown-to-SQLite migration is complete

## v0.0.21.1 - 2026-03-21

### Features
- Installer now compares SHA-256 hashes of source vs installed files to detect outdated packages
- Files packages show `(current)` when hashes match, `(upgrade)` when outdated, `(installed)` for symlinked items
- Cards show yellow "UPGRADE" badge when updates are available
- Results view distinguishes "Updated" from "Copied" for reinstalled files

### Fixes
- Fix task-db.mjs "duplicate column name: depends_on" error by removing unnecessary ALTER TABLE migration
- Add "never delete tasks.db" rule to project-tasks skill to prevent data loss

## v0.0.21 - 2026-03-18

### Features
- Add `log task:` and `log fix:` prefix shortcuts to project-tasks skill — always saves as Log Only without presenting the execution prompt
- Add `run task:` and `run fix:` prefix shortcuts — logs the task and immediately runs it through the full execution pipeline (Check Dependencies → Isolation → Scout + Executor)

## v0.0.20 - 2026-03-15

### Features
- Upgrade project-tasks skill to 2-stage execution pipeline: Sonnet scout (read-only) produces Implementation Map with ownership analysis, then Haiku executor follows it mechanically
- Add ownership analysis step to scout prompt — guides models to place state on data-owning classes and logic in shared modules, improving cross-file architectural judgment by ~29%
- Fix invalid `subagent_type: "haiku"` in check-task section (now uses `subagent_type: "general-purpose"` with `model: "haiku"`)

## v0.0.19 - 2026-03-13

### Features
- Add Claude Code plugin marketplace — skills are now installable via `/plugin marketplace add cjthompson/claude-code-config`
- Restructure skills from `packages/skills/` to `plugins/<name>/` following the Claude Code plugin format
- Each skill is a standalone plugin with `.claude-plugin/plugin.json` and marketplace index at `.claude-plugin/marketplace.json`
- Update TUI installer to discover skills from `plugins/` directory

## v0.0.18 - 2026-03-13

### Tasks
- Add `task-db.mjs` helper script package — wraps all SQLite operations in a simple CLI, replacing raw sqlite3 calls in the project-tasks skill and reducing bash permissions to a single `Bash(node ~/.claude/task-db.mjs *)` entry

## v0.0.17 - 2026-03-13

### Fixes
- Switch project-tasks INSERT statements to quoted heredoc to fix sqlite3 escaping errors when values contain single quotes; update permission tip to include `Bash(P=*)`

## v0.0.16 - 2026-03-13

### Tasks
- Add first-time setup tip to project-tasks skill suggesting `Bash(sqlite3 *)` permission in `~/.claude/settings.json` to avoid sqlite3 approval prompts

## v0.0.15 - 2026-03-10

### Tasks
- Add `depends_on` support to project-tasks skill — tasks can declare dependencies on other tasks, blocked tasks shown in listings, dispatch prevented until deps complete

## v0.0.14 - 2026-03-10

### Tasks
- Add one-off migration script (`npm run migrate-tasks`) to migrate existing docs/TASKS.md files into the global SQLite database

## v0.0.13 - 2026-03-10

### Tasks
- Migrate project-tasks storage from markdown (docs/TASKS.md) to SQLite (~/.claude/tasks.db) for reduced token usage — tasks scoped per-project, queried via sqlite3 CLI, with in_changelog tracking column

## v0.0.12 - 2026-03-10

### Tasks
- Skill defers git commit until user selects Accept

## v0.0.10 - 2026-03-10

### Tasks
- Defer git commit to Accept step in project-tasks skill — subagent no longer commits; lead agent commits after user accepts

## v0.0.9 - 2026-03-10

### Features
- Add `install-package` non-interactive CLI (`npm run install-package <name> [<name>...]`) to install specific packages or skills by name without launching the TUI. Names are matched case-insensitively against package IDs, labels, and individual item names. Exits non-zero if any name is not found or any install fails.

## v0.0.8 - 2026-03-10

### Features
- Add `reinstall` npm script (`npm run reinstall`) that non-interactively detects already-installed packages and reinstalls them, using the same discovery and install logic as the main installer

## v0.0.7 - 2026-03-09

### Docs
- Add "Repository-Based Changes" section to CLAUDE.md clarifying how to make changes to repo-contained items (skills, configs) and how to apply them using `npm run install-packages`

## v0.0.5 - 2026-03-09

### Tasks
- Change `todo:` prefix to always Log Only — skip execution choice prompt and save as pending with no dispatch

## 2026-03-09

### Features
- Add custom skills: agent-team-development, orchestration-strategy, project-tasks, rust-coding
- Add skill install script

### Docs
- Add skills section to README

## 2026-02-28

### Tasks
- Improve display with wrapping and powerline symbols

## 2026-02-27

### Tasks
- Dynamically adjust sections based on terminal width

## 2026-02-25

### Tasks
- Add statusline script
- Initial commit
