import assert from "node:assert/strict";
import { readFile, stat } from "node:fs/promises";
import test from "node:test";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const PLUGIN = join(ROOT, "plugins/worktree-guard");
const CLAUDE_HOOKS = join(PLUGIN, "hooks/hooks.json");
const CODEX_HOOKS = join(PLUGIN, "hooks/codex-hooks.json");
const EDIT_TOOLS = ["Edit", "Write", "NotebookEdit", "apply_patch"];
const readJson = async (path) => JSON.parse(await readFile(path, "utf8"));

// Removes the two intended differences between the Claude and Codex hook files:
// the Claude-only `if` filter and the Codex-only --codex flag.
function withoutAgentDifferences(hooks) {
    const copy = structuredClone(hooks);
    for (const entries of Object.values(copy.hooks)) {
        for (const entry of entries) {
            for (const handler of entry.hooks) {
                delete handler.if;
                handler.command = handler.command.replace(/ --codex$/, "");
            }
        }
    }
    return copy;
}

test("Claude and Codex manifests share name and version; Codex loads its own hooks file", async () => {
    const claude = await readJson(join(PLUGIN, ".claude-plugin/plugin.json"));
    const codex = await readJson(join(PLUGIN, ".codex-plugin/plugin.json"));
    assert.equal(codex.name, claude.name);
    assert.equal(codex.version, claude.version);
    assert.equal(codex.hooks, "./hooks/codex-hooks.json");
    for (const file of ["worktree-guard.py", "worktree-rule.md"]) {
        assert.equal((await stat(join(PLUGIN, "hooks", file))).isFile(), true);
    }
});

for (const [label, file, codexFlag] of [["Claude", CLAUDE_HOOKS, ""], ["Codex", CODEX_HOOKS, " --codex"]]) {
    test(`${label} hooks cover edit tools, Bash, and SessionStart`, async () => {
        const { hooks } = await readJson(file);
        const [edits, bash] = hooks.PreToolUse;
        for (const tool of EDIT_TOOLS) {
            assert.ok(edits.matcher.split("|").includes(tool), `${label} matcher covers ${tool}`);
        }
        const pattern = (mode) => new RegExp(
            `CLAUDE_PLUGIN_ROOT.*hooks\\/worktree-guard\\.py" ${mode}${codexFlag}$`);
        assert.match(edits.hooks[0].command, pattern("pre-tool-use"));
        assert.equal(bash.matcher, "Bash");
        assert.match(bash.hooks[0].command, pattern("pre-tool-use"));
        assert.match(hooks.SessionStart[0].hooks[0].command, /hooks\/worktree-guard\.py" session-start$/);
    });
}

test("Claude's Bash handler filters to git commands; Codex's Bash handler has no filter", async () => {
    const claude = (await readJson(CLAUDE_HOOKS)).hooks.PreToolUse[1].hooks[0];
    assert.equal(claude.if, "Bash(git *)");
    assert.doesNotMatch(claude.command, /--codex/);
    const codex = (await readJson(CODEX_HOOKS)).hooks.PreToolUse[1].hooks[0];
    assert.equal(codex.if, undefined);
    assert.match(codex.command, /pre-tool-use --codex$/);
});

test("Codex hooks file equals the Claude one apart from the Claude-only filter and --codex flag", async () => {
    const claude = await readJson(CLAUDE_HOOKS);
    const codex = await readJson(CODEX_HOOKS);
    assert.deepEqual(withoutAgentDifferences(codex), withoutAgentDifferences(claude));
});

test("Claude and Codex marketplaces register worktree-guard; Cursor does not", async () => {
    const manifest = await readJson(join(PLUGIN, ".claude-plugin/plugin.json"));
    const claude = await readJson(join(ROOT, ".claude-plugin/marketplace.json"));
    const codex = await readJson(join(ROOT, ".agents/plugins/marketplace.json"));
    const cursor = await readJson(join(ROOT, ".cursor-plugin/marketplace.json"));
    const claudeEntry = claude.plugins.find(({ name }) => name === manifest.name);
    const codexEntry = codex.plugins.find(({ name }) => name === manifest.name);
    assert.equal(claudeEntry.version, manifest.version);
    assert.equal(claudeEntry.source, "./plugins/worktree-guard");
    assert.deepEqual(codexEntry.source, { source: "local", path: claudeEntry.source });
    assert.equal(cursor.plugins.some(({ name }) => name === manifest.name), false);
});
