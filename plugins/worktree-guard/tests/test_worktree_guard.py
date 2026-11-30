"""Tests for worktree-guard.py.

Run: /usr/bin/python3 -m unittest discover -s plugins/worktree-guard/tests -v
"""
import datetime
import json
import os
import subprocess
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "worktree-guard.py")
# A session launched with a documented switch, or inside a git hook, must not skew results.
SCRUBBED_VARS = ("WORKTREE_GUARD_DISABLE", "WORKTREE_GUARD_LOCATION", "WORKTREE_GUARD_HOME",
                 "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE")
# The user-level config directory is empty for every test, so a developer's own config never leaks in.
_EMPTY_HOME = tempfile.TemporaryDirectory()
BASE_ENV = dict({k: v for k, v in os.environ.items() if k not in SCRUBBED_VARS},
                WORKTREE_GUARD_HOME=_EMPTY_HOME.name)


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=BASE_ENV)


def run_guard(mode, payload, *flags, **env):
    r = subprocess.run(
        ["/usr/bin/python3", GUARD, mode, *flags],
        input=json.dumps(payload), capture_output=True, text=True,
        env=dict(BASE_ENV, **env), timeout=30,
    )
    return r.returncode, r.stdout.strip()


def edit(path, cwd="/", tool="Edit"):
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    return {"tool_name": tool, "cwd": cwd, "tool_input": {key: path}}


def bash(command, cwd):
    return {"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": command}}


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = os.path.realpath(cls.tmp.name)
        cls.main = os.path.join(base, "repo")
        cls.wt = os.path.join(base, "repo-wt")
        cls.outside = os.path.join(base, "plain")
        os.makedirs(cls.main)
        os.makedirs(cls.outside)
        git(cls.main, "init", "-q", "-b", "main")
        git(cls.main, "-c", "user.email=t@t", "-c", "user.name=t",
            "commit", "-q", "--allow-empty", "-m", "init")
        git(cls.main, "worktree", "add", "-q", "-b", "feat", cls.wt)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def assert_ask(self, payload):
        code, out = run_guard("pre-tool-use", payload)
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["permissionDecision"], "ask")
        self.assertIn(self.main, data["permissionDecisionReason"])

    def assert_allow(self, payload, **env):
        code, out = run_guard("pre-tool-use", payload, **env)
        self.assertEqual((code, out), (0, ""))

    def test_main_checkout_asks(self):
        self.assert_ask(edit(os.path.join(self.main, "README.md")))

    def test_new_file_in_new_dir_in_main_asks(self):
        self.assert_ask(edit(os.path.join(self.main, "a", "b", "new.txt"), tool="Write"))

    def test_notebook_in_main_asks(self):
        self.assert_ask(edit(os.path.join(self.main, "n.ipynb"), tool="NotebookEdit"))

    def test_relative_path_resolved_against_payload_cwd(self):
        self.assert_ask(edit("README.md", cwd=self.main))

    def test_worktree_allows(self):
        self.assert_allow(edit(os.path.join(self.wt, "README.md")))

    def test_main_target_from_worktree_session_asks(self):
        # Decision follows the file, not the session cwd.
        self.assert_ask(edit(os.path.join(self.main, "README.md"), cwd=self.wt))

    def test_worktree_target_from_main_session_allows(self):
        self.assert_allow(edit(os.path.join(self.wt, "README.md"), cwd=self.main))

    def test_outside_repo_allows(self):
        self.assert_allow(edit(os.path.join(self.outside, "x.txt"), cwd=self.main))

    def test_disable_env_allows(self):
        self.assert_allow(edit(os.path.join(self.main, "README.md")), WORKTREE_GUARD_DISABLE="1")

    def test_garbage_input_fails_open(self):
        r = subprocess.run(["/usr/bin/python3", GUARD, "pre-tool-use"],
                           input="not json", capture_output=True, text=True, timeout=30)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def patch_payload(self, *headers, cwd="/"):
        body = "\n".join(["*** Begin Patch", *headers, "+x", "*** End Patch"])
        return {"tool_name": "apply_patch", "cwd": cwd, "turn_id": "t1",
                "tool_input": {"command": body}}

    def assert_codex_deny(self, payload):
        code, out = run_guard("pre-tool-use", payload)
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn(self.main, data["permissionDecisionReason"])
        self.assertIn("WORKTREE_GUARD_DISABLE=1", data["permissionDecisionReason"])
        return data

    def test_codex_patch_in_main_denies(self):
        self.assert_codex_deny(self.patch_payload(f"*** Update File: {self.main}/README.md"))

    def test_codex_relative_add_in_main_denies(self):
        self.assert_codex_deny(self.patch_payload("*** Add File: src/new.py", cwd=self.main))

    def test_codex_patch_in_worktree_allows(self):
        self.assert_allow(self.patch_payload(f"*** Update File: {self.wt}/README.md", cwd=self.main))

    def test_codex_mixed_patch_denies_and_names_only_main_file(self):
        data = self.assert_codex_deny(self.patch_payload(
            f"*** Update File: {self.wt}/a.txt",
            f"*** Delete File: {self.main}/b.txt"))
        self.assertNotIn(f"{self.wt}/a.txt", data["permissionDecisionReason"])

    def test_codex_move_into_main_denies(self):
        self.assert_codex_deny(self.patch_payload(
            f"*** Update File: {self.wt}/a.txt", f"*** Move to: {self.main}/a.txt"))

    def test_codex_disable_env_allows(self):
        self.assert_allow(self.patch_payload(f"*** Update File: {self.main}/README.md"),
                          WORKTREE_GUARD_DISABLE="1")

    def test_session_start_injects_rule(self):
        code, out = run_guard("session-start", {"cwd": self.main})
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["hookEventName"], "SessionStart")
        self.assertIn("Worktree rule", data["additionalContext"])


class LocationTests(unittest.TestCase):
    """Location setting, rule text, and the Bash nudge. Each test gets a fresh repo."""

    LOCATION = "{project-root}/.worktrees/{branch}"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = os.path.realpath(tmp.name)
        self.main = os.path.join(self.base, "proj")
        self.wt = os.path.join(self.base, "proj-wt")
        self.home = os.path.join(self.base, "home")  # user-level config directory
        os.makedirs(self.main)
        os.makedirs(self.home)
        git(self.main, "init", "-q", "-b", "main")
        git(self.main, "-c", "user.email=t@t", "-c", "user.name=t",
            "commit", "-q", "--allow-empty", "-m", "init")
        git(self.main, "worktree", "add", "-q", "-b", "feat", self.wt)

    def run_hook(self, mode, payload, *flags, **env):
        return run_guard(mode, payload, *flags, WORKTREE_GUARD_HOME=self.home, **env)

    def write_project_file(self, location, root=None):
        folder = os.path.join(root or self.main, ".claude")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "worktree-guard.json"), "w", encoding="utf-8") as f:
            json.dump({"location": location}, f)

    def rule(self, cwd=None, **env):
        payload = {"cwd": cwd or self.main, "session_id": "sess-1"}
        code, out = self.run_hook("session-start", payload, **env)
        self.assertEqual(code, 0)
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]

    def bash_check(self, command, location=LOCATION, cwd=None, codex=False, **env):
        """Decision dict for a Bash call, or None when allowed."""
        if location is not None:
            env["WORKTREE_GUARD_LOCATION"] = location
        flags = ("--codex",) if codex else ()
        code, out = self.run_hook("pre-tool-use", bash(command, cwd or self.main), *flags, **env)
        self.assertEqual(code, 0)
        return json.loads(out)["hookSpecificOutput"] if out else None

    def assert_nudged(self, command, **kwargs):
        data = self.bash_check(command, **kwargs)
        self.assertIsNotNone(data, command)
        self.assertEqual(data["permissionDecision"], "ask", command)
        self.assertIn("outside the worktree location", data["permissionDecisionReason"])
        return data

    def assert_silent(self, command, **kwargs):
        self.assertIsNone(self.bash_check(command, **kwargs), command)

    def plain_dir(self):
        """A directory outside any repository, to start Bash checks from."""
        path = os.path.join(self.base, "plain")
        os.makedirs(path, exist_ok=True)
        return path

    # --- session start and location resolution -------------------------------

    def test_default_rule_is_unchanged_without_config(self):
        ctx = self.rule()
        self.assertIn("`git worktree add ../<branch>`", ctx)
        self.assertNotIn("Worktree location", ctx)
        self.assertNotIn("{{", ctx)

    def test_env_location_fills_rule(self):
        ctx = self.rule(WORKTREE_GUARD_LOCATION=self.LOCATION)
        command = f"git worktree add -b <branch> {self.main}/.worktrees/<branch>"
        self.assertIn(f"`{command}`", ctx)
        self.assertIn("(from env WORKTREE_GUARD_LOCATION)", ctx)

    def test_project_file_in_main_checkout_applies_from_linked_worktree(self):
        self.write_project_file("../{repo}-wts/{branch}")
        ctx = self.rule(cwd=self.wt)
        expected = os.path.normpath(os.path.join(self.main, "..", "proj-wts", "<branch>"))
        self.assertIn(expected, ctx)
        self.assertIn("(from .claude/worktree-guard.json)", ctx)

    def test_env_beats_project_file(self):
        self.write_project_file("{project-root}/from-project/{branch}")
        ctx = self.rule(WORKTREE_GUARD_LOCATION="{project-root}/from-env/{branch}")
        self.assertIn("from-env", ctx)
        self.assertNotIn("from-project", ctx)

    def test_user_file_applies_when_nothing_else_is_set(self):
        with open(os.path.join(self.home, "config.json"), "w", encoding="utf-8") as f:
            json.dump({"location": "{project-root}/from-user/{branch-slug}"}, f)
        ctx = self.rule()
        self.assertIn(f"{self.main}/from-user/<branch-slug>", ctx)
        self.assertIn("(from user config)", ctx)

    def test_invalid_env_value_falls_through_with_note(self):
        self.write_project_file("{project-root}/ok/{branch}")
        ctx = self.rule(WORKTREE_GUARD_LOCATION="{project-root}/no-placeholder")
        self.assertIn("ignored env WORKTREE_GUARD_LOCATION: must contain {branch} or {branch-slug}", ctx)
        self.assertIn(f"{self.main}/ok/<branch>", ctx)

    def test_unknown_placeholder_is_rejected(self):
        ctx = self.rule(WORKTREE_GUARD_LOCATION="{project-root}/{user}/{branch}")
        self.assertIn("unknown placeholder {user}", ctx)
        self.assertNotIn("Worktree location", ctx)

    def test_malformed_project_file_is_noted_and_ignored(self):
        os.makedirs(os.path.join(self.main, ".claude"))
        with open(os.path.join(self.main, ".claude", "worktree-guard.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        ctx = self.rule()
        self.assertIn("ignored .claude/worktree-guard.json: is not valid JSON", ctx)
        self.assertIn("`git worktree add ../<branch>`", ctx)

    def test_non_string_and_blank_values_are_rejected(self):
        for bad in (42, "   ", None):
            with self.subTest(bad=bad):
                self.write_project_file(bad)
                ctx = self.rule()
                self.assertIn("ignored .claude/worktree-guard.json: must be a non-empty string", ctx)

    def test_control_characters_and_backticks_are_rejected(self):
        for bad in ("{project-root}/x\n{branch}", "{project-root}/`x`/{branch}"):
            with self.subTest(bad=bad):
                ctx = self.rule(WORKTREE_GUARD_LOCATION=bad)
                self.assertIn("must not contain control characters or backticks", ctx)
                self.assertNotIn("Worktree location", ctx)

    def test_date_session_and_slug_placeholders_render(self):
        ctx = self.rule(WORKTREE_GUARD_LOCATION="{project-root}/{date}/{session-id}/{branch-slug}")
        self.assertIn(f"{self.main}/{datetime.date.today().isoformat()}/sess-1/<branch-slug>", ctx)

    def test_tilde_expands(self):
        ctx = self.rule(WORKTREE_GUARD_LOCATION="~/wts/{repo}/{branch}", HOME=self.base)
        self.assertIn(f"{self.base}/wts/proj/<branch>", ctx)

    def test_session_outside_repo_gets_default_rule(self):
        plain = os.path.join(self.base, "plain")
        os.makedirs(plain)
        ctx = self.rule(cwd=plain, WORKTREE_GUARD_LOCATION=self.LOCATION)
        self.assertIn("`git worktree add ../<branch>`", ctx)
        self.assertNotIn("Worktree location", ctx)

    def test_edit_reason_shows_configured_command(self):
        _, out = self.run_hook("pre-tool-use", edit(os.path.join(self.main, "README.md")),
                               WORKTREE_GUARD_LOCATION=self.LOCATION)
        reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn(f"git worktree add -b <branch> {self.main}/.worktrees/<branch>", reason)

    def test_codex_edit_reason_shows_configured_command(self):
        payload = {"tool_name": "apply_patch", "cwd": self.main, "tool_input": {
            "command": f"*** Begin Patch\n*** Update File: {self.main}/README.md\n*** End Patch"}}
        _, out = self.run_hook("pre-tool-use", payload, "--codex",
                               WORKTREE_GUARD_LOCATION=self.LOCATION)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn(f"git worktree add -b <branch> {self.main}/.worktrees/<branch>",
                      data["permissionDecisionReason"])

    # --- Bash nudge: Claude Code payloads ------------------------------------

    def test_bash_wrong_location_asks(self):
        data = self.assert_nudged("git worktree add -b feat ../elsewhere/feat")
        self.assertIn(f"{self.main}/.worktrees/<branch>", data["permissionDecisionReason"])

    def test_bash_configured_location_is_silent(self):
        self.assert_silent("git worktree add -b feat .worktrees/feat")

    def test_bash_dash_c_resolves_the_repository(self):
        self.assert_nudged(f"git -C {self.wt} worktree add -b x ../elsewhere/x", cwd="/")

    def test_bash_dash_c_correct_path_is_silent(self):
        self.assert_silent(f"git -C {self.wt} worktree add -b y {self.main}/.worktrees/y", cwd="/")

    def test_bash_checks_each_chained_command(self):
        data = self.assert_nudged("git worktree add .worktrees/ok && git worktree add ../bad")
        self.assertIn(os.path.join(self.base, "bad"), data["permissionDecisionReason"])

    def test_bash_checks_each_line(self):
        self.assert_nudged("git worktree add .worktrees/ok\ngit worktree add ../bad")

    def test_bash_backslash_continuation_is_joined(self):
        self.assert_nudged("git worktree add \\\n../elsewhere/x")

    def test_bash_literal_cd_moves_the_directory(self):
        self.assert_nudged(f"cd {self.wt} && git worktree add ../elsewhere/x")
        self.assert_silent(f"cd {self.main} && git worktree add .worktrees/ok")

    def test_bash_separator_glued_to_subshell_is_checked(self):
        self.assert_nudged("(true); git worktree add ../bad")
        self.assert_nudged("git status;(git worktree add ../bad)")

    def test_bash_subshell_cd_does_not_leak(self):
        self.assert_nudged(f"(cd {self.wt} && true); git worktree add ../elsewhere/x")
        self.assert_silent(f"(cd {self.wt} && true) && git worktree add .worktrees/ok")

    def test_bash_cd_to_variable_fails_open(self):
        self.assert_silent("cd $HOME && git worktree add ../bad")

    def test_bash_cd_to_unknown_directory_fails_open(self):
        self.assert_silent("cd /does/not/exist && git worktree add ../bad")

    def test_bash_tilde_path_is_expanded_before_checking(self):
        self.assert_nudged("git worktree add ~/elsewhere/x")

    def test_bash_shell_variable_path_fails_open(self):
        self.assert_silent('git worktree add "$HOME/x"')

    def test_bash_other_worktree_subcommands_are_silent(self):
        for command in ("git worktree list", "git worktree remove ../proj-wt", "git worktree prune"):
            with self.subTest(command=command):
                self.assert_silent(command)

    def test_bash_unbalanced_quote_fails_open(self):
        self.assert_silent('git worktree add "../bad')

    def test_bash_text_mentioning_worktree_is_silent(self):
        self.assert_silent("echo worktree")

    def test_bash_without_configured_location_is_silent(self):
        self.assert_silent("git worktree add ../anywhere", location=None)

    def test_bash_disable_switch_is_silent(self):
        self.assert_silent("git worktree add ../bad", WORKTREE_GUARD_DISABLE="1")

    def test_bash_outside_repo_is_silent(self):
        plain = os.path.join(self.base, "plain")
        os.makedirs(plain)
        self.assert_silent("git worktree add ../bad", cwd=plain)

    def test_bash_branch_with_slash_matches_branch_placeholder(self):
        self.assert_silent("git worktree add -b feat/login .worktrees/feat/login")

    def test_bash_branch_slug_requires_single_segment(self):
        location = "{project-root}/.wt/{branch-slug}"
        self.assert_silent("git worktree add -b feat-login .wt/feat-login", location=location)
        self.assert_nudged("git worktree add -b feat/login .wt/feat/login", location=location)

    def test_bash_project_file_and_user_config_apply_without_env(self):
        self.write_project_file("{project-root}/.elsewhere/{branch}")
        self.assert_silent("git worktree add .elsewhere/x", location=None)
        self.assert_nudged("git worktree add .worktrees/x", location=None)

    def test_bash_template_relative_to_main_root_from_linked_worktree(self):
        location = "../{repo}-wts/{branch}"
        self.assert_silent("git worktree add -b x ../proj-wts/x", location=location, cwd=self.wt)

    def test_bash_dash_b_value_is_not_taken_as_path(self):
        self.assert_silent("git worktree add -b .worktrees/notabranch .worktrees/real")

    def test_bash_other_add_options_are_not_taken_as_path(self):
        cases = (
            "git worktree add -B x .worktrees/good",
            "git worktree add --orphan x .worktrees/good",
            "git worktree add --lock --reason r .worktrees/good",
            "git worktree add -bfeat .worktrees/good",
            "git worktree add --orphan=x .worktrees/good",
            "git worktree add -- .worktrees/good",
        )
        for command in cases:
            with self.subTest(command=command):
                self.assert_silent(command)

    def test_bash_global_git_options_are_skipped(self):
        self.assert_silent("git -c a=b worktree add .worktrees/good")
        self.assert_silent("git --no-pager worktree add .worktrees/good")
        self.assert_nudged("git --no-pager worktree add ../elsewhere/x")

    def test_bash_git_dir_redirect_fails_open(self):
        self.assert_silent("GIT_DIR=/x git worktree add ../bad")
        self.assert_silent("git --git-dir=/x worktree add ../bad")

    def test_bash_subshell_case_pattern_keeps_the_directory(self):
        self.assert_nudged(f"(cd {self.wt}; case a in a) true;; esac; git worktree add ../elsewhere/x)",
                           cwd=self.plain_dir())

    def test_bash_subshell_quoted_paren_keeps_the_directory(self):
        self.assert_nudged(f'(cd {self.wt}; echo ")"; git worktree add ../elsewhere/x)',
                           cwd=self.plain_dir())

    def test_bash_process_substitution_opens_a_subshell(self):
        self.assert_nudged(f"(cd {self.wt}; cat <(true); git worktree add ../elsewhere/x)",
                           cwd=self.plain_dir())
        self.assert_silent(f"cat <(cd {self.wt}; true); git worktree add .worktrees/ok")

    def test_bash_case_body_cd_persists(self):
        self.assert_nudged(f"case a in a) cd {self.wt};; esac; git worktree add ../elsewhere/x")

    def test_bash_backtick_substitution_is_checked(self):
        self.assert_nudged("echo `git worktree add ../elsewhere/x`")

    def test_bash_single_quoted_backticks_are_literal(self):
        self.assert_silent("echo '`git worktree add ../elsewhere/x`'")

    def test_bash_dash_c_string_is_checked(self):
        self.assert_nudged("bash -c 'git worktree add ../elsewhere/x'")

    def test_bash_dash_c_after_other_options_is_checked(self):
        self.assert_nudged("bash --noprofile -o pipefail -lc 'git worktree add ../elsewhere/x'")

    def test_bash_dash_c_script_is_checked_from_the_callers_directory(self):
        self.assert_nudged(f"cd {self.wt} && bash -c 'git worktree add ../elsewhere/x'")

    def test_bash_dash_c_script_cd_does_not_leak(self):
        self.assert_silent(f"bash -c 'cd {self.wt}'; git worktree add .worktrees/ok")

    def test_bash_shell_text_inside_echo_is_silent(self):
        self.assert_silent("echo \"bash -c 'git worktree add ../elsewhere/x'\"")

    # --- Bash nudge: Codex payloads ------------------------------------------

    def test_codex_bash_wrong_location_denies(self):
        data = self.bash_check("git worktree add ../elsewhere/x", codex=True)
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn("WORKTREE_GUARD_DISABLE=1", data["permissionDecisionReason"])

    def test_codex_argv_command_is_checked(self):
        argv = ["bash", "-lc", "git worktree add ../elsewhere/x"]
        data = self.bash_check(argv, codex=True)
        self.assertEqual(data["permissionDecision"], "deny")

    def test_codex_argv_combined_login_interactive_flags_are_checked(self):
        argv = ["zsh", "-lic", "git worktree add ../elsewhere/x"]
        data = self.bash_check(argv, codex=True)
        self.assertEqual(data["permissionDecision"], "deny")

    def test_codex_argv_correct_location_is_silent(self):
        self.assertIsNone(self.bash_check(["bash", "-lc", "git worktree add .worktrees/ok"], codex=True))

    def test_codex_argv_nested_shell_with_options_is_checked(self):
        argv = ["bash", "--noprofile", "-lc", "git worktree add ../elsewhere/x"]
        self.assertEqual(self.bash_check(argv, codex=True)["permissionDecision"], "deny")

    def test_codex_argv_multiline_script_checks_every_line(self):
        argv = ["bash", "-c", "git worktree add .worktrees/ok\ngit worktree add ../elsewhere/x"]
        self.assertEqual(self.bash_check(argv, codex=True)["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
