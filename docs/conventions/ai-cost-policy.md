---
id: engineeringpractice.conventions.ai-cost-policy
namespace: engineering-practice
title: AI Cost Policy
owner: Nico Janssen
status: active
review_by: "2026-11-25"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# AI Cost Policy

Use the lightest agent surface that matches the work.

## Agent Order

**First reach: Copilot in VS Code**

Use when the human is at the keyboard and the change is incremental.

**Second reach: Claude Code**

Use for synchronous multi-file work or complex debugging. Reserve it for cases where collaborative depth is needed.

**Third reach: Codex (cloud)**

Use for well-specified async tasks that can run while the human is unavailable. The spec must be complete before delegation.

**Avoid: Claude.ai Project chat for code generation**

Use that surface for strategy, planning, and spec writing.

## Workflow Rule

- One agent per feature branch.
- If a task is unclear, escalate to spec writing in Project chat before spending agent credits on implementation attempts.
- In the PR description, note which agents were used and roughly how much effort each contributed: `minimal`, `moderate`, or `primary`.

## Keep AI chats small

**Why.** An AI rereads its whole chat at every step. On 19 and 20 December 2026, two Codex chats built L3b and L4c side by side. Together they read about 72 million tokens to write about 0.1 million. Each step grew from about 27,000 tokens to about 300,000, and the two used a full 5-hour limit in about 35 minutes. Rereading costs less than new text, but at that size it was most of the cost.

**Before starting (whoever writes the brief)**

1. One chat does one job that ends in one pull request. If the brief has more than about five things to build, or mixes engine, screens and a sign-in or data change, split it.
2. Settle every open decision and every file another job owns before the chat starts. A blocked chat burns usage while it waits.
3. Run one building chat at a time on each plan. Two chats share the same limit. Run two only when the founder asks for speed and both limits are under half used.
4. Check the 5-hour and weekly limits first. Do not start a build with less than half of the 5-hour limit left.
5. Name the exact files, sections and line ranges to read, so the chat does not go looking.

**While working (the builder)**

1. Read parts of files, not whole files. Print short results: counts, failures and the last lines, not full logs.
2. Put several small commands in one step.
3. Run the focused tests for what changed. CI runs the full suites.
4. Commit and push at each working point, so a fresh chat can take over at any time.
5. Look at screenshots once, at the end, and only the ones the founder needs. Pictures stay in the chat and are reread too.
6. A review runs in a fresh chat that gets the pull request link. Never copy the builder's whole chat into a reviewer.

**When to start a fresh chat**

- At about 100,000 tokens of context for a builder, or 200,000 for an orchestrator.
- After any pause, such as a usage limit, when the chat is already past that size. Do not type "continue" in it.
- When the pull request is open. Review fixes go in a fresh chat.

**How to hand over.** Commit and push, then write one short comment on the task issue: the branch and commit, what is done, what is left in order, the files to read, the checks already passed, and what must not be repeated. The fresh chat reads that comment, not the old chat.

**Tell the founder** as soon as a job has used half of a 5-hour limit without an open pull request. Say what is left and the cheaper route.

Quality is never the saving. Independent review, checks and the founder's approvals stay.
