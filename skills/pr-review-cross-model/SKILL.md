---
name: pr-review-cross-model
description: Review a teammate's GitHub PR with second reviewers from the other provider and Gemini Neon, merge the reviews, walk the human through what to raise, and draft the comments. Use when asked to review a PR by URL or number, to check whether review comments were addressed, or to re-review after new commits.
---

# Cross-model PR review

The human owns the review. You produce a verified briefing, help them decide what to raise, and post only what they approve. Each round below ends on its own completion criterion. A session usually runs several rounds over hours or days, so re-establish the PR head at the start of every round.

## The bar

The human only wants findings that clear the bar. A finding clears it when it fits at least one of these categories:

- **Merge blocker**: merging as-is produces wrong, lost or corrupted data, or makes a service, job or pipeline less stable (crashes, failed requests, stuck jobs, retries that duplicate work).
- **UX**: someone using the product gets confusing, misleading or broken behaviour. This covers UI users and the people who read the API's errors.
- **Interface**: a public or shared contract is hard to use correctly or easy to misuse. Examples are an API, client signature, schema, config shape or module boundary.
- **Future cost**: it will bite later. Examples are a migration or breaking change that gets more expensive with every caller, a dead end for a known next step, silent drift between two copies of a truth, or a trap the next person will fall into.
- **Code smell**: the structure signals a deeper design problem. Examples are duplicated logic, a feature special case inside shared code, a bypassed layer, a function doing several jobs, a leaky abstraction, dead or speculative code, or an invariant enforced in code instead of the database. Name the smell and the design problem behind it.

Tag every finding with its categories and a **why**: the evidence that it is real (the code path you read, the failure scenario, the caller that breaks) and why it lands in that category. A finding that fits no category is below the bar, even when it is correct. Formatting, naming preferences and one-line nits live there. Record those in the ledger as `drop (below the bar)` and keep them out of the report body. Apply the bar in every round, including to findings that turn up during a re-check.

## Diff links

Every code reference you give the human is a diff link: it opens the PR's "Files changed" view on that line, where the human can comment directly. Build it as `https://github.com/<owner>/<repo>/pull/<N>/files#diff-<hash>R<line>`, where `<hash>` is `printf '%s' '<path>' | sha256sum | cut -d' ' -f1` and `<line>` is the line number at the PR head. Use `L<line>` instead of `R<line>` for a line that exists only on the base side.

The link lands on a commentable line only when that line shows in the PR diff: a changed line or one of the 3 context lines around a hunk. Check against `git diff -U3 <merge-base> pr-<N> -- <path>`. When the line you mean is outside every hunk, link the nearest line inside a hunk and add a blob link at the head SHA (`https://github.com/<owner>/<repo>/blob/<head-sha>/<path>#L<line>`) for the line itself. Link text stays the `file:line` you are naming.

## Round 1: brief the human

### 1. Pin the scope

- In T3 Code, when the review request is the thread's first message, link the PR to the thread with `link_pull_request` before any other step.

- Fetch title, description, author, base and head branches, head SHA, changed files and CI state with `gh pr view` and `gh pr checks`.
- Fetch the head with `git fetch origin pull/<N>/head:pr-<N>` and read files with `git show pr-<N>:<path>`. A review needs no worktree.
- Diff against the merge base with the PR's base branch, not `main`. A stacked PR reviews only its own layer.
- Read every existing review thread, bot comment and author reply. The author's stated design intent is evidence. A finding that contradicts their own words in the thread is the strongest one you can raise.
- Read the repo's agent instruction files (such as `AGENTS.md` or `CLAUDE.md`) from the root down to each touched directory, and any architecture decision records (ADRs) in or above them. Treat approved ADRs as hard constraints.
- Work out the PR's stage (scaffolding, feature or hardening) and the design rule it follows. Use the description, the stack position and the author's thread comments. For scaffolding, rank findings by how costly they will be to change later. For the other stages, rank by runtime impact. When the description states neither the rule nor the stage, that is a finding of its own.

Done when you can name the head SHA, the exact base, every open thread, the stage and the design rule (or note that it's missing).

### 2. Start the second reviewers before you read the code

Send the PR to two reviewers at medium effort, in the background, with the same brief:

- The strongest model from the other provider. Claude sessions use a Codex model; Codex sessions use Claude Opus. In T3 Code use `delegate_task`; elsewhere run `codex exec` or `claude -p` in the background.
- Gemini 4 Neon. In T3 Code use `delegate_task` with provider `cursor`, model `gemini-4-neon` and option `reasoning_effort: medium`. Don't substitute another Gemini model without asking.

Each reviewer runs only if it is available. In T3 Code, check `orchestrator_capabilities` first and skip a model it doesn't list. If a reviewer fails to start or fails mid-run, retry once, then continue without it. A missing reviewer never stops the review: run the ones that work, do your own review either way, and say in the report which reviewer did not run and why.

Brief each reviewer with:

- PR URL, title, head SHA, base branch, and the diff command from step 1.
- Read-only. No edits, commits, pushes or GitHub posts.
- The agent instruction and ADR rules from step 1.
- The focus areas the human named, plus these defaults: correctness (concurrency, retries, idempotency, failure propagation), architecture fit (layering, reuse of existing concepts and extension points, feature logic leaking into generic code), style and repo conventions, API contracts, and whether tests check behaviour rather than mirror the code.
- The bar, copied verbatim from the section above. Ask it to report only findings that clear it.
- Output: findings ranked most severe first. Each has `file:line`, its bar categories with the why, a concrete failure scenario, and a suggested fix. Add 3 to 5 sentences of architecture verdict. Report only what it verified by reading code.

### 3. Do your own review

Read the diff and the surrounding code: callers, the shared code the PR changes, and the tests. Apply the same lenses as the brief. If a `pr-review-structured` skill is available, use it for the maintainability lens.

For every finding, write down the concrete failure: the inputs or the sequence of events, and the wrong result. If you cannot write that down, the finding is a question.

Check whether a bug is new. When `main` already has it, say so. It changes how the human frames the comment.

When a finding questions a design choice, write the alternative into the finding. Examples are a special case in shared code, a bypassed layer, duplicated logic, or an invariant enforced in code instead of the database. Propose the simplest clean design. Reuse a mechanism the codebase already has, extend it as little as possible, and add a new abstraction, hook, layer or option only when a current caller needs it. Cite the mechanism by path, after reading its definition and one real caller. Then sketch the change in a few lines, list what it removes from the PR, and state its cost: migration, files touched, and whether it can be a follow-up. If no simpler design fits, say the current one is justified.

### 4. Merge the reviews

When the second reviews land, verify every finding that only another model reported. Read the code path, or reproduce it when that is cheap. Drop what fails. Keep what you can neither confirm nor refute, and label it unverified. Tag each finding with the models that reported it, such as `Codex`, `Neon`, `Codex+Neon` or `all`. Leave the tag off when only you found it.

Then have Claude Opus 5.5 review every design suggestion, in a context that didn't write it. Codex sessions use `delegate_task` with provider `claudeAgent` and model `claude-opus-5-5`. Claude sessions start a separate Opus subagent. Give it each suggestion and the code paths involved. Ask whether the suggestion is correct, whether an existing mechanism makes it simpler, and whether it adds abstraction no current caller needs. Revise or drop suggestions as its verdict says. If Opus is unavailable, continue without it and mark those suggestions `no Opus check` in the ledger and the report.

Record every finding in a ledger. Each row has an id (`F1`, `F2`, …), the finding, its source, its bar categories and why, a status (raise, ask or drop, with the reason) and its anchor. Later rounds add drafted, posted and the outcome on the PR. Every round keeps the same ids and updates the same ledger. A finding that turns up in a later round gets the next id and a status.

Done when every finding is in the ledger with its source and its bar categories (or `below the bar`), every finding only another model reported is verified or labelled, every design suggestion carries Opus's verdict (or `no Opus check`), and no finding repeats an existing thread.

### 5. Report in chat

Post nothing to GitHub. Use this layout, in plain words:

1. **What it does.** One paragraph a teammate from another area would follow.
2. **How it works.** The data and records involved, then the flow as numbered steps.
3. **Verdict.** Is the approach right? What must change before merge? CI state.
4. **Findings.** Only findings that clear the bar, grouped by category in bar order (merge blocker, UX, interface, future cost, code smell) and ranked within each group. A finding with several categories sits under its first one and names the rest. Give each finding its ledger id, its `file:line` as a diff link (see Diff links), its categories, the why, the failure, the fix and its source tag.
5. **Left out.** One line naming the ledger ids dropped as below the bar, already raised in threads, or already dismissed by the author, so the human can ask about any of them.
6. **Checked.** What you read, what you ran, and what you did not run.

Finish by naming the findings you believe are worth raising, each with one line on why. Don't cap the count or rank them for a human who raises only a few. When nothing clears the bar, say so plainly and give the merge verdict.

## Round 2: help the human decide

The human will push back ("could this be scaffolding for later?", "isn't fan-out deliberate?"). Re-read the code before you answer. When the pushback holds, say in plain words which finding you are withdrawing or downgrading and why, and update its ledger status. Don't defend a finding you can no longer support.

When asked where to comment, give the anchor as a diff link (see Diff links) on a line inside a diff hunk at the current head. GitHub rejects inline comments on lines outside the diff. If the real cause sits outside it, anchor the comment on the nearest line in a hunk and name the other line in the text.

A design suggestion that changes in this round goes back to Opus for review before you present it.

Done when every ledger row has a final status and every raise or ask row has an anchor.

## Round 3: draft comments, post only when asked

Draft one comment for each raise or ask row with the `pr-comment-voice` skill. The human posts the drafts under their own name. Mark each row as drafted.

When the human tells you to post, read [posting.md](posting.md) before the first GitHub write. Add each draft as an inline thread in the human's pending review. If the repo's agent rules require a prefix on comments an agent posts (for example `[Agent generated]: `), start every comment and reply you post with it. When the human asks for ASD-STE100, apply the STE section of `pr-review-structured` if that skill is available. Mark each row as posted.

Done when every raise or ask row is drafted, or the human has dropped it. When you posted, the review is still pending unless the human told you to submit it.

## Round 4: re-check after new commits

- **"What changed?"** Fetch the new head. When the branch was rebased, run `git range-diff old_base..old_head new_base..new_head` to separate rewritten commits from new ones. Read only the new diff, and say which earlier findings it touches.
- **"Were my comments addressed?"** Give one table row per thread, keyed by ledger id: fixed, fixed differently, declined with the author's reason, or untouched. Flag raise rows that were never posted, and declines that have no follow-up ticket. Judge a "fixed differently" on whether it meets the original concern, not whether it matches the suggestion.
- **Verify fixes.** Run the targeted tests at the new head. For a concurrency or failure-path fix, reproduce the original failure against the real code with external calls mocked. A test that mocks the code under fix proves nothing.
- With the human's approval, reply on the thread with what you verified and the SHA (`Verified at <sha>. <what you ran>. This concern is addressed.`). Then resolve it.

Done when every thread the human opened has a status backed by code at the current head.
