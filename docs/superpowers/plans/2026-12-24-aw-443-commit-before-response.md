---
id: productroadmap.superpowers.plans.2026-12-24-aw-443-commit-before-response
namespace: product-roadmap
title: "AW-443 Plan: Save Before The Reply Is Sent"
owner: Nico Janssen
status: draft
review_by: "2027-01-31"
sensitivity: internal
source: authored
tags: [api, reliability, sessions, m7]
supersedes: []
---

# AW-443 plan: save before the reply is sent

**Status:** Plan and the FastAPI floor approved by Nico on 24 December 2026 (D-223, [#712](https://github.com/nickejanssen/arcwright/issues/712)). The floor is raised with this plan. The build waits for its own go-ahead; no code written.
**Read from** `origin/main` on 24 December 2026. Nothing here was reproduced with a failing test yet.

## The problem

`get_async_session` (`engine/db/session.py`) saves after its `yield`, and FastAPI runs that after the reply has gone. A phone can be told "done", read back the old answer, and a save that then fails was already reported as a success.

## Write routes in `api/routers/` (30)

**Relying on that late save (15):**

| Router | Routes (all under `/v1`) | Also publishes before saving (#418) |
|---|---|---|
| `sessions.py` | `start`, `pause`, `resume`, `end`, `replay-intent`, `players` | `resume` |
| `characters.py` | `characters/{id}/input`, `characters/ai` | `input` |
| `mini_games.py` | `submissions`, `host-commands` | both, inside `MiniGameRuntime` |
| `knowledge.py` | `POST knowledge`, `DELETE knowledge/{fact_id}` | none seen |
| `rounds.py` | `me/case-brief/pin`, `me/timed-responses` | none seen |
| `room.py` | `me/survey` | none seen |

**Already save first (15):** `rounds.py` choices, share, conversation/show, ready, move-on, next-page, theory and theory/lock (`_commit_then_tell`); `room.py` hand-over, retry and claim-seat; `lobby.py` lobby-join and `sessions.py` create, host and superseded-by (the #617 pattern).

## Recommendation: run the dependency's save before the reply

Define the session dependency once, with `Depends(get_async_session, scope="function")`, and use it everywhere in `api/`, including the two places in `api/auth/seat.py`. Raise the floor in `requirements.txt` to `fastapi>=0.121.0`, the first version with `scope` ([FastAPI docs](https://fastapi.tiangolo.com/advanced/advanced-dependencies/)). This PC already runs 0.138.0.

**Approved (D-223):** `requirements.txt` is raised in the pull request that carries this plan.

Why this over a `commit()` in each of the 15 handlers: it also covers every future route, a failed save becomes an error reply with no handler code, and nobody can forget it. `events.py`, the only streaming router, does not use this dependency, so no stream loses its session.

If the version change is refused: add `await db.commit()` before each of the 15 returns, as #617 does.

## How it fits with #418 (events sent before the save)

This fix does **not** solve #418: events are published inside the handler, before either kind of save. #418 still needs the `Outbox` and `delivery_lock` from AW-338 (save, then tell) in `resume`, `input` and the two mini-game routes. The two fit together: after a handler saves explicitly, the dependency's save has nothing left to do. Build this first; it is smaller and does not touch `engine/mini_games/`.

## Tests, written first and seen failing

Reuse `_rows_visible_as_the_response_leaves` in `api/tests/test_sessions_api.py` (moved to a shared helper): it reads from a second database connection at the moment the reply body is sent.

1. One case per router family in the table: `start`, `characters/ai`, a mini-game submission, a knowledge write, a case-brief pin, the survey.
2. Make the save fail on one route: the status must not be a success.
3. A guard: no `Depends(get_async_session)` without the scope anywhere in `api/`.
4. `python -m pytest engine/tests api/tests -q` and `python -m ruff check engine api`.

## Risks

- **Two sessions in one request.** FastAPI treats the scoped and unscoped dependency as different, so one missed `Depends` gives the sign-in check and the handler separate transactions. The guard test is for this.
- **Slower replies.** The save now happens before the reply, so a phone waits for it. Expected to be small; not measured.
- **Errors that used to be silent will show.** A save that fails now reaches the phone as an error. That is the point, but it may surface faults in a live game.
- **Test overrides.** Tests replace `get_async_session` by function, which should keep working; the full run will show.
- **Not audited:** whether any `GET` route writes. The same change would cover it.
