---
name: pr-comment-voice
description: Draft PR review comments and thread replies in the user's own voice, for the user to post. Use when asked to suggest, draft, word, or reword a PR comment or review reply.
---

The output is a **draft** the user posts by hand under their own name. It should read like the user typed it in the GitHub box, not like a review report.

## Steps

1. **Pin the concern.** State to yourself the one thing the comment must get across, and check every factual claim in it against the code, the diff, or a command you ran. Done when each claim has a source you looked at; anything unverified becomes a question in the comment ("right?", "or am I missing something?").
2. **Check the existing threads.** Read the PR's inline and top-level comments (`gh api repos/<owner>/<repo>/pulls/<n>/comments`, `.../issues/<n>/comments`). If someone already raised part of it, the draft is a reply in that thread covering only what is missing. Done when you know whether each draft is a new comment or a reply, and where it anchors.
3. **Draft in the voice below.** One concern per comment. Split unrelated points into separate comments.
4. **Present.** For each draft give the anchor (`path:line`, or "reply to <who>'s comment on `path:line`", or "top-level"), then the text in a blockquote. If one part is optional or speculative, say which sentence to drop to keep it to one point.

## Voice

The user writes short, conversational comments that ask more than they assert.

- **Short.** One to three sentences. Name the problem and stop. Skip the background the author already knows.
- **Questions carry the point.** "isn't checking the input already the job of `parse_request`?", "So we count first then potentially throw that count away?", "why do we only warn here?"
- **Light hedges, clear concern.** "I think", "I believe", "right?", "Or am I missing something?". Use one, not a stack of them.
- **"Can we ..." for the fix**, with a concrete alternative named: "Can we maybe choose the source first and then calculate once?", "Wouldn't it be cleaner to create a unique index on ... instead of doing this in code?"
- **Opinions said plainly.** "I don't love this. How about adding a `from_parent` method to `TaskBase` ...?"
- **One worked failure when the bug is subtle.** Walk one concrete case in plain sentences ("object A has a date hint, but object B has no date hint. The query applies A's date to B ..."), then the ask, then the test that would catch it.
- **Plain formatting.** Backticks for identifiers only. No headers, bullets, bold, or sign-offs. Lowercase sentence starts are fine.
- **Casual is fine, typos are not.** Write correctly spelled text; the user's occasional typos are accidents, not style.

## Examples

Comments in the user's voice (phrasing kept, identifiers changed):

> Wouldn't it be cleaner to create a unique index based on `"parent_id", "trigger_id", "job_id"` instead of doing this in code? Then add a method `get_or_create_child_run(...)` that either creates or on conflict returns the existing run.

> We read the config here to get the expected plugin names. Below, `resolve_plugin_identities` reads the same config and returns a dictionary keyed by those same names. Can we call that function once, store its result as `identities`, and use `set(identities)` for the expected names?

> I think this is strictly speaking not identical to what spark does, as spark uses the `region` parameter which defaults to `EU`.

> This happens when config and output declarations disagree, right? why do we only warn here?

## Posting

The draft carries no `[Agent generated]:` prefix because the user posts it. If the user instead asks you to post it, the repo rule applies: get explicit permission and prefix the comment with `[Agent generated]: `.
