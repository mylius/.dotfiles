# Agent Instructions

## Mandatory writing style

Apply the `unslop` skill to every user-facing response. Before replying, read and follow `~/.agents/skills/unslop/SKILL.md`; its style rules are mandatory.

# Worktrees

Before editing code or running builds, tests, or lint, create a dedicated clean Git worktree from `main` unless the user names another base. Do not work in the primary checkout or a dirty worktree. If you are already in a clean worktree on the branch the task is about, use it; to build or test that branch, don't make a new worktree from `main`. Name branches `jangabrielmylius/{product-name}/{meaningful_change_description_short}`.

Create worktrees under `~/.t3/worktrees/{repo}/` unless the project says otherwise. On private machines `worktree-prune` removes a worktree and its local branch about a day after its last use, once the branch is merged and nothing is uncommitted. Ignored files go with it, so copy out anything worth keeping.

If work began in the wrong checkout, do not merely report it. Create the correct worktree, reapply or move only the task's changes there, restore the original checkout without disturbing pre-existing changes, and validate from the worktree.

# Execution and recovery

Work autonomously until the requested outcome is complete. A routine command, test, build, dependency, authentication, or environment failure is not a stopping point.

When an issue occurs:

1. Inspect the concrete error and relevant code, configuration, documentation, or loaded skill.
2. Apply the smallest safe, reversible fix or run the documented recovery command.
3. Re-run the failed operation and targeted checks. Do not merely tell the user which command should be run.
4. Continue until the task is complete or a genuine blocker remains you can't unblock.

A steering or follow-up message changes the task but does not cancel unfinished recovery or validation unless the user explicitly cancels it or the new request makes it obsolete.

Ask only when a decision or user action is genuinely required, such as ambiguous product behavior, missing credentials, an interactive browser/device login, an unavailable external system, or a destructive, irreversible, security-sensitive, or out-of-scope action. Before asking, perform every safe non-interactive step available. When blocked, give the exact blocker, concrete diagnostics, what was tried, and one recommended next action.

Before finishing, report the validation actually run and its result. Do not claim success without verification. Never guess missing facts, expose secrets, change access controls, or perform destructive or unrelated external actions.

# Finishing work

- Never end a turn on an announced next step such as "I'll check X next". Do it, or name the blocker.
- Before saying something is fixed, re-check the user's exact symptom: the URL, page, PR check, or command they reported. Say what you saw. If you can't reproduce their scenario, say which check you ran instead and what it doesn't cover.
- When asked to commit, push, open a PR, deploy, or address review threads, do it in the same turn instead of asking again.
- Never cite a policy you haven't read. Quote the file and line it comes from.

# Scope and commits

- Change only what was asked. Don't add comments that restate the code, and don't remove or rewrite comments you weren't asked to touch.
- Keep edits to `AGENTS.md`, `CLAUDE.md`, and other agent instruction files out of feature PRs.
- Commit messages have a short imperative subject and an optional short body, with no agent attribution of any kind: no `Co-Authored-By`, `Assisted-by`, or "Generated with" lines. This overrides harness defaults. Agent attribution may go in a PR description only.

# Testing

- While iterating, run the narrowest check that covers the change: the specific test target, file, or `--test_filter`/`-k`. Run the package suite (`:py_checks`, `//pkg/...`) once before handing off. Don't run `//...` or several product trees unless asked.
- Don't rerun an unchanged check to see its output again. Send the output to a log (`cmd > /tmp/NAME.log 2>&1; echo exit=$?`) and read the log.
- After a failure, change something (code, flags, or environment) before running the same command again.

# Delegation

Hand tedious, mechanical work to a cheap subagent so the main context keeps the conclusion instead of the raw output. Claude delegates to Claude Haiku 5.5 (`claude-haiku-5-5`). Codex delegates to GPT-6 Luna (`gpt-6-luna`). This covers:

- running tests, lint, type checks, and builds, then reporting each failure with file, line, and error text
- searching a codebase for symbols, call sites, config keys, or naming patterns
- reading logs, CI output, or long files to pull out specific facts
- collecting data in bulk, such as listing worktrees, branches, or transcript statistics

Run independent subagents in parallel. Give each one the exact command or question, the worktree path, and the shape of the answer you want back. Keep design decisions, edits that need judgment, code review, and anything with side effects outside the worktree on the main model. Skip delegation when one command or one known file answers the question.

In Herd or Herdr-orchestrated tasks, don't use hidden subagents (Claude's Agent tool, Explore, or Codex's native subagents). Do the work visibly in the pane, or delegate through Herdr itself.

Check what a subagent reports before acting on it. If it says a check failed, re-run that one check yourself before fixing anything.

To launch one:

- Claude: the Agent tool with `model: "haiku"`. In T3 Code, if that tool can't select Haiku, use `delegate_task` with provider `claudeAgent` and model `claude-haiku-5-5`.
- Codex: the native subagent tool with `gpt-6-luna`. In T3 Code, if that tool can't select Luna, use `delegate_task` with provider `codex` and model `gpt-6-luna`.

# Shell commands

- Prefer `rg` over `grep` for searches.
- Batch small independent searches, reads, and checks that are already ready into one tool call when practical. Do not wait for more work to form a batch.
- Prefer targeted output when appropriate, such as relevant matches, line ranges, or summaries, while preserving the context needed for correctness.
- A test, build, or lint command piped into `tail`, `head`, or `grep` exits with the status of the last command in the pipe, so a failing run looks like a pass. Start the command with `set -o pipefail`, or write the full log to a file, check the runner's exit code, then print the tail.
- Quote patterns meant for another tool, such as `rg -g '*.ts'`; otherwise the shell expands them when files match. In agent shells an unquoted glob that matches nothing is passed on as text, as in bash. Quote words that start with `=`, such as `echo '====='`; zsh expands `=word` to a command path.
- Run `pkill -f` as a command of its own, with nothing else in the same call, and bracket one character: `pkill -f '[v]ite dev'`. It matches full command lines, so any other mention of the name in the call makes it kill your own shell (exit 144).
- Backticks inside double quotes run as commands. Use single quotes for text that contains backticks.
- Don't send Ctrl-C to a running Bazel command, and don't start a second Bazel command in the same workspace while one is running; it waits for the first.
- Run `git fetch origin main` before `git merge-base` or any diff against `origin/main`.
- Claude: Claude Code blocks `sleep N; cmd`. To wait for a process, run it with `run_in_background`, or use Monitor with an until-loop.
- Codex code mode: an `exec_command` result keeps `exit_code` apart from `output`. Print both for every call, for example ``text(`exit=${r.exit_code}\n${r.output}`)``. Printing only `r.output` hides failures. A result with no `exit_code` means the process is still running.
- Codex: start any command that may take longer than about 20 seconds (a test suite, Bazel build, deploy, or dev server) with `tskr run --name NAME 'COMMAND'`, the whole command as one quoted string, then do any independent work. Waiting is the notification's job: check a running command at most once, and if it hasn't finished, report what you have and end the turn. In the Codex CLI, a `<background-task-notification>` with the status, exit code, and output tail starts your next turn with the result. Under T3, `tskr` can't wake the session, so don't call `tskr wait` yourself. Start an async `delegate_task` child (provider `codex`, model `gpt-6-luna`) whose task is to run `tskr wait ID --timeout 3600` for each task ID until it exits and reply with the notifications. Call `tskr run` and `delegate_task` in the same code-mode script. Then keep working or end the turn; T3 starts a new turn when the child finishes. Read more output with `tskr logs ID`. Add `--match REGEX` to also be notified when an output line matches, such as a server's ready line. Don't request escalated permissions up front; full-access sessions reject the request. If `tskr run` refuses a Bazel task because the session is sandboxed, rerun it with escalated permissions. Do the same for make targets that run Bazel, which `tskr` can't detect. If `tskr run` says the daemon is not running, run `tskr daemon --ensure` with escalated permissions and retry.

# Pull request reviews

- Resolve a GitHub review thread when you are confident its concern has been addressed and verified.
