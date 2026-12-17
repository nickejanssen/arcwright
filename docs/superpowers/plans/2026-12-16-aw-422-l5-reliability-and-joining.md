---
id: engineeringpractice.superpowers.plans.2026-12-16-aw-422-l5-reliability-and-joining
namespace: engineering-practice
title: L5 Reliability and Joining
owner: Nico Janssen
status: active
review_by: "2027-03-16"
sensitivity: internal
source: authored
tags: [aw-422, aw-431, nightcap, playtest, reliability]
supersedes: []
---

# L5 Reliability and Joining Implementation Plan

**Status:** Approved by the founder on 16 December 2026 ("Yes", with the three recommended choices; quoted on #681 and #682). L5a is built in PR #709; L5b follows after it merges.

## The one-minute version

Nine fixes from the 15 December rehearsal, in two pull requests. No database migration and no new packages.

**PR 1 (L5a), getting everyone into the room**

1. A second "Sam" is asked to be "Sam B" (#681).
2. Scunthorpe and Penistone can join. Everything the name filter refuses today, it still refuses (#619).
3. The host's phone says they are the host and has the Start button on it (#686).
4. When you make a new room, phones in the old one say so and show the new code (#685).
5. A game you just created stops saying it doesn't exist. I found the cause: the engine answers "created" before it has saved the game (#617).
6. The TV sound button says whether sound is on, and remembers it (#687).

**PR 2 (L5b), keeping the evening quiet**

7. The TV stops flashing "Could not reach the mini-game." It retries, and only speaks up after 10 seconds (#682).
8. Phones and the TV stop asking for a mini-game that has finished. I found what still asks: the results screen, every 2 seconds (#658 item 9).
9. Every AI call writes one line to the engine log, including failures, and each evening ends with one cost line (#690).

**Your yes covers:** this plan, the copy table, and the six items under [Approval needed](#approval-needed). The three [open choices](#open-choices) each have a recommendation; "approved" takes the recommendations.

## Sources

- Scope: [evening design](../../design/fun-redesign/evening-design.md) ("Joining and names", "Reliability"), [build plan](../../design/fun-redesign/evening-design-build-plan.md) (L5 rows), [traceability](../../design/fun-redesign/evening-design-traceability.md), master list #700. Direction approved as D-208.
- Host seat: D-133 and [spec 0095](../../specs/0095-screens-for-the-thin-version.md). Names: D-177.
- Code read at `8ab413a6`. Line numbers below are from that commit. "Verified" means I read the code and, where stated, ran it. "Inferred" means I did not prove it.

## Order and split

1. **L5a**: #617, #681, #619, #686, #685, #687, in that order. #617 goes first because the same missing save can also hide the host role from the first phone (#686).
2. **L5b**: #658, #682, #690. Branches from main after L5a merges, because both PRs touch `DisplayScreen.tsx` and `copy.ts`.

One commit per issue inside each PR, failing test first. Each PR gets the Reviewer and the usual independent review before merge. Neither PR closes #658 or #700.

## PR 1: L5a joining and names

### #617 "Session not found" for a game just created

**Root cause (verified).** `get_async_session` commits after its `yield` (`engine/db/session.py:113-114`). Since FastAPI 0.118, code after a dependency's `yield` runs after the response has been sent. `requirements.txt:2` allows any FastAPI from 0.111, and this machine has 0.138. I ran a 20-line probe on 0.138: the response body was sent first and the teardown ran second. So `POST /v1/sessions` returns an ID for a row that is not committed yet. The launcher reads the lobby straight away (`scripts/host_game.py:387-391`) and opens the TV, and the lobby route returns 404 (`api/routers/lobby.py:47-49`). The dashboard treats the first 404 as final: `gone: true` (`dashboard/src/shell/feed.ts:61-65`).

`POST /v1/lobby-join` has the same gap. A phone's one-shot role read (`dashboard/src/screens/WaitingScreen.tsx:57-61`) can then fail and leave the host as "player" (inferred; not reproduced).

**Smallest fix.**
- `await db.commit()` before the return in `_create_session_response` (`api/routers/sessions.py:97`) and `lobby_join` (`api/routers/lobby.py:82`). This works on 0.115 (pinned in `api/pyproject.toml`) and 0.138. The neater `Depends(..., scope="function")` needs a FastAPI version bump, which is a dependency change.
- `feed.ts`: a 404 before the first successful read is "still opening" for 10 seconds. After that, or after any success, a 404 means gone, as today.
- `DisplayScreen.tsx`: show "Opening the office…" while there is no lobby yet.

The same commit-after-response behaviour applies to every other write route. This plan fixes the two that joining depends on and files the general case as its own task and issue (D-119) in the L5a PR.

**Files:** `api/routers/sessions.py`, `api/routers/lobby.py`, `dashboard/src/shell/feed.ts`, `dashboard/src/screens/DisplayScreen.tsx`, `dashboard/src/shell/copy.ts`.

**Failing-first tests.**
- `api/tests/test_sessions_api.py::test_created_session_is_committed_before_the_response_is_sent`: drive the app over raw ASGI and, when `http.response.body` is sent, look for the row from a second DB session. Fails today on FastAPI 0.118+ because the row is not there.
- `api/tests/test_sessions_api.py::test_joined_seat_is_committed_before_the_response_is_sent`: same for `/v1/lobby-join`.
- `dashboard/tests/feed-restart.test.ts`: "a 404 before the first successful read is opening, not gone" (fails: `gone` is true today), plus "a 404 after ten seconds is gone".

**Evidence:** run log from a loop that creates 200 games against a local engine and reads each lobby immediately: count of 404s before and after.

### #681 Two players with the same name

**Root cause (verified).** `SessionService.lobby_join` checks the name for safety (`engine/session/service.py:640`) and then inserts the seat (`:680-699`). Nothing compares it with the names already seated.

**Smallest fix.** Inside the existing session lock, after the retry check (so a phone retrying its own join is not told its own name is taken), compare the tidied name, case-folded, with the seated players' names. On a match, raise `NameTakenError` carrying the first free suggestion: the name plus " B", then " C" and so on, shortened to fit 16 characters and itself passed through `check_display_name`. The route maps it to `409 {"code": "name_taken", "suggestion": "Sam B"}`. The join page shows the line and a button that joins with the suggestion. `lobby.ts` must read the code explicitly, because it maps every unknown 409 to "started" today (`dashboard/src/api/lobby.ts:88-94`).

The duplicate check lives in `engine/session/`. It adds nothing to `player_text.py`.

**Files:** `engine/session/service.py`, `api/routers/lobby.py`, `dashboard/src/api/lobby.ts`, `dashboard/src/screens/JoinScreen.tsx`, `dashboard/src/shell/copy.ts`.

**Failing-first tests.**
- `engine/tests/test_join_rule.py::test_a_taken_name_is_refused_with_a_suggestion` ("Sam" then " sam "; asserts the code, "Sam B", and that no seat was added). Fails today: the second seat is created.
- `engine/tests/test_join_rule.py::test_the_suggestion_skips_taken_letters_and_fits_the_cap`.
- `engine/tests/test_join_rule.py::test_a_retry_of_the_same_join_is_not_a_duplicate` (guard).
- `api/tests/test_rejoin_api.py::test_name_taken_is_a_409_with_the_suggestion`.
- `dashboard/tests/shell-screens.test.tsx`: "a taken name shows the suggestion and joins with it". Fails today: it shows "This game has started."

**Evidence:** two-phone screenshot at 375x812 of the refusal, and the TV lobby showing "Sam" and "Sam B".

### #619 Innocent names refused

**Root cause (verified, run on `8ab413a6`).** Some listed words are matched anywhere inside a word (`engine/safety/player_text.py:221`), so a real name that contains one is refused. I ran `check_display_name`: Scunthorpe, Penistone, Lightwater, Atwater, Pornchai, Pornthip and Slutsky are all `blocked`.

**Smallest fix.** A short, explicit set of those seven names, checked in `check_display_name` only. A name passes the word check only if, after tidying, it is plain ASCII and case-insensitively equal to a listed name, optionally followed by a space and one letter (so "Pornchai B" from #681 works). Length and link checks still run. `check_player_text`, the word lists, the normalisation and the split-word logic do not change, so slice L3a-2's typed-text check is unaffected.

**Files:** `engine/safety/player_text.py` (about 15 lines), `docs/architecture/10-content-safety.md`.

**Failing-first tests**, in `engine/tests/test_player_text.py`.
- `test_innocent_names_containing_a_listed_word_pass`, parametrised over the seven names, upper case, and one with " B". Fails today: `blocked`.
- `test_an_allowed_name_is_no_cover_for_anything_else`: look-alike digits in place of letters, a mixed-alphabet spelling, a stretched spelling, a split spelling, and an allowed name followed by a listed word. All must stay `blocked`. Passes today and guards the change.
- Every existing test in the file passes unmodified.
- `engine/tests/test_player_text.py::test_free_text_does_not_get_the_name_allowance`: `check_player_text` still refuses the seven.

L1 hard stops (`engine/safety/l1.py`) are not touched.

**Evidence:** phone screenshot of "Scunthorpe" seated in the lobby, plus the test output.

### #686 The host is never told

**Root cause (verified).** The phone lobby prints the same line for everyone, "The host starts the game" (`dashboard/src/screens/WaitingScreen.tsx:173`), although `isHost` is already computed in that component from the seat role and the room view. Start exists only inside the Menu. The Menu takes `role` from the one-shot read (`:224`), which is never retried and never updated after a hand-over.

**Smallest fix.** In the lobby branch, when `isHost`, show a small crown (inline SVG), the host line, and a Start game button that calls the existing `controls.start` and is disabled below `min_players`. Pass the Menu `isHost ? "host" : "player"` so a hand-over or a failed first read is picked up from the room view. No engine change.

**Files:** `dashboard/src/screens/WaitingScreen.tsx`, `dashboard/src/shell/copy.ts`, `dashboard/src/index.css`.

**Failing-first tests**, in `dashboard/tests/shell-screens.test.tsx`.
- "the host's lobby says they are the host and has Start". Fails today: no such line or button.
- "nobody else's lobby shows Start or the host line" (guard).
- "a phone that became host from the room view gets Start in the Menu". Fails today: `role` is still "player".

**Evidence:** side-by-side screenshots of the host phone and a second phone in the same lobby.

### #685 Phones in an abandoned room

**Root cause (verified).** `new` in the launcher creates a session and overwrites the saved session ID (`scripts/host_game.py:339-369`, `:452-459`). The old session is never ended and nothing records that a new one replaced it. The old lobby stays `created`, so its phones are correct to keep showing it.

**Smallest fix.**
- Engine: `SessionService.supersede_session(old, new)` sets the old session to the existing `abandoned` status and writes one `session_superseded` row to the existing `events` table. No schema change. A finished game is left alone.
- API: `POST /v1/sessions/{id}/superseded-by`, API key only (the key the launcher already uses to create games; a player or host phone cannot call it). `GET .../lobby` gains one optional field, `successor_join_code`.
- Launcher: after `create()` succeeds, call the route with the previous session ID, from memory or from the saved state file. A failure here prints one line and does not block the new game.
- Phone: when the lobby is `abandoned`, show the closed-room screen. With a code, the Join button opens `/join?code=NEW`. `seatStore.ts` needs no change: the join page already clears a seat whose game is finished.

**Files:** `engine/session/service.py`, `api/routers/sessions.py`, `api/routers/lobby.py`, `api/schemas/__init__.py`, `scripts/host_game.py`, `dashboard/src/api/lobby.ts`, `dashboard/src/screens/WaitingScreen.tsx`, `dashboard/src/shell/copy.ts`, `docs/architecture/09-developer-api.md`.

**Failing-first tests.**
- `api/tests/test_sessions_api.py::test_a_superseded_room_reports_the_new_join_code` (fails: 404, no route) and `::test_supersede_needs_the_api_key`.
- `scripts/tests/test_host_game.py::test_new_tells_the_engine_the_old_room_was_replaced` (fails: no call is made).
- `dashboard/tests/shell-screens.test.tsx`: "a closed room shows the new code and a Join link"; "a closed room with no new code says to look at the TV". Both fail today.

**Evidence:** screenshot of a phone before and after typing `new` twice.

### #687 The Sound button

**Root cause (verified).** The label is the action: it reads "Sound off" while sound is on (`dashboard/src/tv/TvControls.tsx:18`). The setting is a module variable that starts `false` on every page load (`dashboard/src/tv/sfx.ts:51`) and is stored nowhere.

**Smallest fix.** In `TvControls.tsx`: label with the state, and keep the choice in `localStorage`. A browser will not play audio after a refresh until someone taps, so a remembered "on" shows "Sound: tap to turn on" and switches on at the first tap or key press on the page. In the lobby, when no choice has been stored, show the one-time ask. `sfx.ts` does not change.

**Files:** `dashboard/src/tv/TvControls.tsx`, `dashboard/src/tv/TvLayout.tsx` (one prop: is this the lobby), `dashboard/src/shell/copy.ts`.

**Failing-first tests**, new file `dashboard/tests/tv-sound.test.tsx`.
- "the label states the current state". Fails: it shows the opposite.
- "a remembered choice survives a remount". Fails: it is off again.
- "remembered on waits for one tap before claiming sound is on".
- "the lobby asks once and not again after an answer". Fails: no ask exists.

**Evidence:** TV screenshots at 1920x1080: the ask, on, after refresh. Whether audio is actually heard is a listening check for the next rehearsal.

### Knowledge-base fix in L5a (D-199)

Nothing in the docs describes the name check, its bypass rules or duplicate names; the safety SME could not answer. The PR adds a "Player-typed names" section to `docs/architecture/10-content-safety.md`, documents the superseded-room route in `09-developer-api.md`, and adds two retrieval probes to `team-ai/evals/golden/arcwright.golden.yaml`: "what happens if two players type the same name" and "what do phones see when the host makes a new room".

## PR 2: L5b errors, polling and logging

### #658 item 9: polling after a mini-game

**Root cause (verified against the rehearsal's engine log, counts only).** `8384341c` does contain #668 (merge `3dbfd2b1`). #668 stops polling once both reads return 404. It does not cover the results screen: while a result is held, `refresh()` re-runs every 2 seconds (`dashboard/src/mini-games/client.ts:597-601`), and every `refresh()` asks `mini-games/active` first (`:287-290`), which is a 404 by definition once the game is over, before it asks `result/display`. For the rehearsal session the log shows 141 + 63 = 204 active 404s against 176 `result/display` 200s and 27 `result/display` 404s: nearly all of them are this poll. The 141, 63 and 27 match the counts on #658 exactly.

**Smallest fix.** While a result is held, the 2-second poll reads `result/display` directly. It goes back to `active` when the result returns 404 or a `mini_game_started` or `phase_changed` event arrives. `api/miniGame.ts`, named in the build plan, needs no change: nothing calls its fetchers.

**Files:** `dashboard/src/mini-games/client.ts`.

**Failing-first test:** `dashboard/tests/mini-game-ended-polling.test.ts`: "holding a result never asks for the active game". Advance the clock 60 seconds with a held result and assert zero requests to `/active` or `/active/display`. Fails today with about 30 per surface. A second case asserts that a new `mini_game_started` still mounts the next game.

**Evidence:** 404 counts by path from `engine.log` for one full local game, before and after. Expected: from about 230 to a few per mini-game.

### #682 Transport errors on the TV

**Root cause.** Verified in code: whenever the stage goes idle and the last `active` read was not a 404, the TV is told "unavailable" (`dashboard/src/screens/round/RoundMiniGameStage.tsx:75-78`) and prints "Could not reach the mini-game." with no delay. One failed read is enough: `refresh()` unmounts the running game and sets idle (`client.ts:606-616`), and nothing schedules a retry until the next event. The TV's corner notice does the same for one failed lobby poll (`DisplayScreen.tsx`, `notices`).

Inferred: what tripped it at 21:54:42. The engine log has no 5xx on any mini-game read for that session, so it was either a request that failed in the browser or two overlapping refreshes recording their answers out of order. The fix covers both.

**Smallest fix.**
- `client.ts`: a failed read keeps the last good state mounted and retries after 1 second, as the results screen already does (`:607-613`). The idle-or-unavailable verdict comes from the refresh that won, not from whichever request finished last.
- `MiniGameTv.tsx` and `DisplayScreen.tsx`: show nothing for the first 10 seconds of continuous failure. After that, show the "stuck" line from the copy table. A success clears it and resets the clock.

**Files:** `dashboard/src/mini-games/client.ts`, `dashboard/src/screens/round/RoundMiniGameStage.tsx`, `dashboard/src/screens/round/MiniGameTv.tsx`, `dashboard/src/screens/DisplayScreen.tsx`, `dashboard/src/shell/copy.ts`.

**Failing-first tests.**
- `dashboard/tests/mini-game-stage.test.tsx`: "one failed read keeps the running game mounted and retries". Fails: the game is unmounted.
- `dashboard/tests/mini-game-stage.test.tsx`: "an older 200 that lands after a newer 404 does not report unavailable". Fails today.
- `dashboard/tests/round-mini-game-screens.test.tsx`: "the TV says nothing about a failure under ten seconds and names the fix after". Fails: the message is immediate.
- `dashboard/tests/shell-screens.test.tsx`: "one failed lobby poll puts no notice on the TV". Fails: the notice appears.

**Evidence:** screenshots of a running mini-game on the TV with the engine stopped for 4 seconds (nothing shown) and for 15 seconds (the stuck line), then restarted (cleared).

### #690 One log line per model call, one cost line per evening

**What already exists (verified).** Every successful call writes a `generation_logs` row with task, tier, model, tokens, latency and cost (`engine/routing/logging.py:29-75`), a fallback writes a `routing_fallback` event, and `get_cost_summary` sums a session (`engine/telemetry/costs.py`).

**The gap (verified).**
- A primary failure that the fallback rescues is swallowed with no log at all (`engine/routing/router.py:223`). A failure of both raises with no task or tier attached. Neither writes a row.
- Cached tokens are not read from the response anywhere.
- The only per-call line is at `debug` level (`router.py:234`), omits tokens and cost, and does not appear once in the 35 MB `engine.log`.
- There is no per-evening cost line.

**Smallest fix.**
- `router.py` emits one `model_call` line per attempt, success or failure: `session`, `task`, `tier`, `route` (primary or fallback), `model`, `outcome`, `tokens_in`, `tokens_out`, `cached_tokens`, `latency_ms`, `est_cost_usd`. A failure adds `error` (the exception class name only) and `shown_instead`.
- `shown_instead` comes from one small table in `engine/routing/logging.py` keyed by task type and read from today's catch sites: `narrator_bridge` shows the authored resume line (`engine/narrator/bridge.py:114-119`), `character_dialogue` shows no reply (`api/routers/characters.py:175`), `narrative_generation` skips the mini-game (`engine/session/mini_game_phase.py:170`), `safety_classification` inherits from the call it was guarding. No caller changes, and nothing game-specific.
- `SessionService.end_session` emits one `session_cost` line from `get_cost_summary`: calls, tokens in and out, estimated cost. It counts successful calls, which are the ones with a known token count.
- **No content, ever.** No prompt, output, player text or exception message (provider errors can echo the prompt). This does not depend on `CONTENT_LOGGING_ENABLED`.
- **Model names.** The `model` value is read at runtime from the routing table inside `router.py`, which is the only file that emits the field. No provider or model string is added anywhere, and `provider_leak_check.py` must stay green.
- `est_cost_usd` uses the existing `compute_cost`, which does not discount cached tokens, so it is an upper bound.

**Files:** `engine/routing/router.py`, `engine/routing/logging.py`, `engine/session/service.py`.

**Failing-first tests.**
- `tests/routing/test_routing.py::test_a_successful_call_logs_one_line_with_tokens_latency_and_cost`
- `tests/routing/test_routing.py::test_a_rescued_primary_failure_logs_the_failure_and_the_fallback`
- `tests/routing/test_routing.py::test_a_failed_call_logs_the_error_class_and_what_was_shown`
- `tests/routing/test_routing.py::test_log_lines_carry_no_prompt_output_or_exception_message`
- `engine/tests/test_cost_summary.py::test_ending_a_session_logs_one_cost_line`

All fail today because the lines do not exist. Mocked provider responses; no model is called.

**Evidence:** the `model_call` and `session_cost` lines from one local game's `engine.log`, including one forced failure (an invalid key in a throwaway shell), pasted into the PR.

### Knowledge-base fix in L5b (D-199)

Add the log fields and how to read them to the model-routing architecture doc, the results-screen polling rule to the mini-game runtime doc, and one retrieval probe: "how do I see why a model call failed during a game".

## Player-facing copy, for review

Checked against the comedy rule sheet: no jokes. Game copy lives in `dashboard/src/shell/copy.ts`; the engine sends codes only. `Sam` and `ABC123` are filled in.

| # | Where | When | Words |
|---|---|---|---|
| C1 | Phone, join | Name already seated | Sam is taken. Sam B? |
| C2 | Phone, join, button | Under C1 | Join as Sam B |
| C3 | Phone, join | Name taken and no suggestion fits | That name is taken. Try another, then tap Join. |
| C4 | Phone, lobby, host only | Beside the crown | You're the host. Start when everyone's here. |
| C5 | Phone, lobby, host only, button | Under C4 (existing words) | Start game |
| C6 | Phone, old room | A new room replaced it | This room has closed. The new code is ABC123. |
| C7 | Phone, old room, button | Under C6 | Join |
| C8 | Phone, old room | Closed, new code unknown | This room has closed. The new code is on the TV. |
| C9 | TV | Game created, not readable yet | Opening the office… |
| C10 | TV, sound button | Sound is on | Sound: on |
| C11 | TV, sound button | Sound is off | Sound: off |
| C12 | TV, sound button | Remembered on, page just reloaded | Sound: tap to turn on |
| C13 | TV, lobby, once | No choice made yet | Do you want sound? Your browser needs one tap first. |
| C14 | TV, lobby, buttons | Under C13 | Turn sound on / No sound |
| C15 | TV, Vesper | Mini-game unreachable for 10 s | I can't reach the game. Host, open Menu on your phone and tap Cancel mini-game. |
| C16 | TV, Vesper | Engine unreachable for 10 s | I can't reach the laptop running tonight's game. Check that the game window is still open on it. |

## Approval needed

No schema change, no migration, no new dependency, no prompt change. These are the hard-rule items:

1. **API contract.** New `409 name_taken` on `POST /v1/lobby-join`; new route `POST /v1/sessions/{id}/superseded-by`; new optional `successor_join_code` on the public lobby response (anyone holding the old session's ID can read the new room code).
2. **Auth.** The new route is guarded by the existing API-key check. No new credential and no change to how tokens work.
3. **Cross-module engine changes.** L5a touches `engine/safety/` and `engine/session/`. L5b touches `engine/routing/` and one call site in `engine/session/`.
4. **Safety.** Seven exact names are allowed past the word filter for player names only.
5. **Telemetry.** New `model_call` and `session_cost` log lines, content-free.
6. **Eval suite.** Three new retrieval probes in `team-ai/evals/`.

## Open choices

1. **Where the host's Start button lives.** (a) On the host's lobby screen as well as in the Menu. (b) Leave it in the Menu and only add the words. **Recommend (a):** "Start when everyone's here" with no Start in sight sends the host hunting.
2. **How a phone learns the new room's code.** (a) The launcher tells the engine which room replaced which. (b) No link: the old room is ended and phones say "The new code is on the TV." **Recommend (a):** it is what the design asks for (#685). (b) drops the route and the public field if you would rather not add them.
3. **How innocent names are allowed.** (a) The seven exact names, more added as friends hit them. (b) Loosen the matching so words inside longer words pass. **Recommend (a):** (b) lets through real slurs with a letter stuck on.

## Collisions with other slices

| File | L5 change | Also touched by |
|---|---|---|
| `engine/safety/player_text.py` | Name allowance in `check_display_name` | L3a-2 (typed-text check). L5a merges first. |
| `dashboard/src/shell/copy.ts` | New keys only, grouped | L1, L2, L3b, L4. Rebase conflicts should be textual. |
| `dashboard/src/tv/TvControls.tsx`, `TvLayout.tsx`, `screens/DisplayScreen.tsx`, `index.css` | Sound label, opening state, stuck line, crown | L1a (design system and TV zones). Whichever merges second rebases; L5 adds behaviour and leaves restyling to L1. |
| `dashboard/src/screens/round/MiniGameTv.tsx`, `RoundMiniGameStage.tsx` | 10-second grace | L3b (headline framing). |
| `dashboard/src/mini-games/client.ts` | Polling and retry | L3a ports, if a port needs a loader change. |
| `dashboard/src/screens/WaitingScreen.tsx`, `JoinScreen.tsx` | Host lobby, closed room, taken name | L4 and #684 (end screens, Play again). |

## Out of scope, noted so nobody assumes it is covered

- Commit-after-response on the other write routes (AW-443, #712).
- 11 `telemetry/mini-game-perf` 404s in the same rehearsal log. Separate from item 9; already tracked as AW-371 (#517).
- `engine.log` is never rotated (35 MB). Noted on #658 on 15 December (AW-444, #713).
- `nightcap-web/` has its own copy of the mini-game client. Case 1a runs on `dashboard/`, so only that copy changes.
- "Play again" after a finished game (#684).

## Done when

- Every named failing-first test fails before its fix and passes after.
- `pytest engine/tests/ api/tests/`, the routing tests, ruff check and format, `npm test` and `npm run typecheck` in `dashboard/`, and the dashboard build are green.
- One live local run per PR with a TV and two phones produces the evidence listed above, with no case content in any screenshot or pasted log (D-153).
- `HANDOVER.md` gets a dated entry after each merge, and #700's rows are ticked only with merged evidence.
