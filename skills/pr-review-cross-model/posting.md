# Posting review comments

GitHub allows one pending review per user per PR. Comments go into that review as inline threads. A standalone PR comment is the wrong shape. The REST call `POST /pulls/<N>/reviews` with a `comments` array creates a new pending review, and it fails when the user already has one. Use GraphQL, which works in both cases.

## 1. Find or create the pending review

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){id headRefOid reviews(states:PENDING,first:5){nodes{id author{login}}}}}}' \
  -f o=<owner> -f r=<repo> -F n=<N>
```

Keep the node whose `author.login` matches `gh api user -q .login`. If none exists, create one. Omit `event` so it stays pending:

```bash
gh api graphql -f query='mutation($pr:ID!,$sha:GitObjectID!){addPullRequestReview(input:{pullRequestId:$pr,commitOID:$sha}){pullRequestReview{id}}}' \
  -f pr=<pullRequest.id> -f sha=<headRefOid>
```

## 2. Add each comment as a thread

```bash
gh api graphql -f query='mutation($rev:ID!,$path:String!,$line:Int!,$body:String!){addPullRequestReviewThread(input:{pullRequestReviewId:$rev,path:$path,line:$line,side:RIGHT,body:$body}){thread{id path line}}}' \
  -f rev=<review id> -f path=<path> -F line=<line> -f body="$(cat /tmp/comment-1.md)"
```

Write each body to a file first. Backticks inside a double-quoted shell string run as commands. For a multi-line range, add `startLine` and `startSide:RIGHT`.

A null `thread` means the line is outside the diff. Move the comment to a changed line (see Round 2 in `SKILL.md`).

## 3. Set the review body

Put the summary in the pending review body with `updatePullRequestReview(input:{pullRequestReviewId, body})`. Leave the review for the human to submit. Submit it with `submitPullRequestReview(input:{pullRequestReviewId, event:COMMENT|APPROVE|REQUEST_CHANGES})` only when they ask.

## Replies and resolving (Round 4)

```bash
gh api graphql -f query='mutation($t:ID!,$body:String!){addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$t,body:$body}){comment{url}}}' -f t=<thread id> -f body="$(cat /tmp/reply.md)"
gh api graphql -f query='mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}' -f t=<thread id>
```

List thread ids with `pullRequest{reviewThreads(first:100){nodes{id isResolved path line comments(first:20){nodes{author{login} body}}}}}`.

## Check the result

Re-read the pending review with `gh api repos/<owner>/<repo>/pulls/<N>/reviews/<review databaseId>/comments`. Confirm the count, paths and lines match the approved list before you report back.
