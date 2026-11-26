---
name: refine-loop
description: Review a code change with GPT-6.1 Sol and an Opus design critic in a loop, before or after filing a PR.
disable-model-invocation: true
---

# refine-loop

This is a workflow for making your code changes more correct before (or sometimes after) filing a pull request. tl;dr: use GPT-6.1 Sol to review your code in a loop, and an Opus critic to review its design.

Make the most minimal possible changes to appease the reviewers. Be careful of scope creep and don't be scared to push back.

## Budget

- Default: 3 rounds total. Round 1 is full. Later rounds check only changed code and open findings.
- Extend to 5 only for security, permissions, auth, data loss, or state/concurrency, while a blocker or should stays open with evidence. Or when the user asks.
- Stop early if a round returns only nits. Declined nits and comment, doc, or format-only fixes need no new round.
- Two reviewers: one Sol (correctness) and one Opus critic (design). Neither may start subagents or reviewers.
- Keep a ledger: id, reviewer, severity, outcome, usage if returned. Never guess it.

## 1. Scope

Run `git status --short`. Do not stash, discard, or include unrelated changes. Limit review to the change paths if they separate cleanly. Otherwise stop and ask.

Find the base after `git fetch origin`:

- PR: `gh pr view <n> --json baseRefName,headRefOid`. Check out the branch only if clean. Confirm `HEAD` is the PR head, or ahead only by this change. Base: `git merge-base HEAD origin/<baseRefName>`.
- Local: `git merge-base HEAD origin/<default-branch>`. No remote: a base the user names, or `HEAD` for uncommitted changes only.

The change is base to working tree in those paths, with untracked files. Use one diff command all rounds. State intent and out-of-scope in 1-2 sentences. Run covering checks. Do not send code this change breaks. Note missing or pre-failing checks in the brief.

## 2. Start the reviewers

Send both reviewers the same brief (diff command, intent, out-of-scope, check results) at the same time.

**Sol.** In T3, call `orchestrator_capabilities`. Pick the latest Sol unless the user named a version. Do not hardcode an ID. Record provider, model, and effort only if exposed. Use `delegate_task` every round (`role: "review"`, `mode: "async"`). Save `taskId`. New `clientRequestId` per round. `childThreadId` is storage, not the next target. Do not use `t3_thread_send`, `create_threads`, or `t3_thread_launch` for review.

If T3 tools are not listed, try one direct capability call. Outside T3, use a native Sol subagent and keep its ID. Use Claude's `sol` agent only if `~/.claude/agents/sol.md` fits the requested model. Do not substitute a model. If no route runs Sol, or it fails twice, continue without it.

**Opus critic.** Spawn one Opus subagent with the Agent tool (`model: "opus"`, `run_in_background: true`). In T3 with a non-Claude parent, use `delegate_task` with provider `claudeAgent` and the latest Opus from `orchestrator_capabilities`. Its brief:

- Critique only architecture, design decisions, and style. Leave correctness bugs to Sol.
- Architecture: module boundaries, dependency direction, where the seams sit, whether an abstraction earns its place.
- Design decisions: the alternatives the change passed over, API shape, naming, error and state handling choices.
- Style: whether the change reads like the surrounding code (idiom, naming, comment density).
- Read the neighbouring code before judging. Cite file and line. Rank each finding blocker, should, or nit.
- Prefer the smallest design that works. Flag over-engineering as readily as under-engineering.

Each reviewer runs only if it is available; a missing reviewer never stops the loop. If one does not run, continue with the other. If neither runs, review the change yourself for correctness and design. Say in the ledger and the final report which reviewer did not run and why.

Wait for every reviewer that started before triage.

## 3. Triage and fix

Add each finding to the ledger with its reviewer and severity. For each one, pick an outcome:

- fixed: the smallest change that resolves it.
- declined: the finding is a nit, out of scope, or wrong. Record the reason.
- open: needs evidence or a user decision.

Push back when a finding expands scope. This applies to design findings most: decline a redesign that the change's intent does not need. When Sol and the critic conflict, keep the smaller change and record the conflict. Re-run the covering checks after fixes.

## 4. Next round

Start a new round only inside the budget and only if a blocker or should is fixed or open. Send the same diff command, the ledger's open findings, and the files changed since the last round. Rerun the Opus critic only if fixes changed structure (new module, moved responsibility, changed API). Stop when a round returns only nits or the budget is spent.

## 5. Report

Give the ledger (id, reviewer, severity, outcome, usage if returned), the checks run with results, and any finding left open with its evidence.
