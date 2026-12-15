# Battle of Wits

Draft package `battle-of-wits@0.1.0` for one to eight players. The included
invented fixture is `invented-v1`, selected in `definitions/0.1.0.json`.
`server/questions-0.1.0.json` is server input and must stay out of browser
assets and responses. The resolver loads it relative to the selected package,
and the dashboard dev server excludes it. The run saves a copy so that a restart
can continue from the same questions.

## Rules

Each question opens with a 3-second countdown, during which no answer is taken.
A choice question then gives 15 seconds, a sorting question 20, and 7 seconds
show the answer. A question closes early as soon as every player still in has
locked an answer; the screens see who has locked, never what. Players start with 2 lives (`lives` in the definition). A wrong
or missing answer costs one; a sort keeps the life with 2 or more items in the
right place. A player with no lives goes to the van: they answer every question
for a van score that wins nothing and changes no ranking, and the result names
the best in the van. A question waits for a van player unless they sat the last
one out. If every player still in would go
out on the same question, nobody loses a life for it.

The quiz ends when one player is left, after 5 questions (`max_questions`) or
the end of the bank, or when two questions in a row go unanswered
(`idle_limit`). Players still in rank by lives, then
points, and share a place when both are level. There is no speed bonus. Players
who went out rank by how long they lasted, then points. A player alone plays
until out of lives or out of questions.

A correct choice is worth four points. Sorting earns one point for each correct
position, including the pre-placed card on a valid submission. Among the players
still in, those with the lowest score get private help on the next question.

A new quiz in the same session or room starts with questions not yet asked, in
file order, then the ones asked longest ago. A repeat is recognised by its kind
and prompt, so keep prompts different. The file holds 22 themed questions,
three of them sorts, moved from the case 1a prototype; none is about the case.
Five questions keeps the median quiz near 85 seconds with three or four players.
Version 1a runs one quiz today.

Before the quiz the screens show its rules (`client/briefing.json`); the timer
starts once every player taps **Got it**, the host moves on, or the story's
briefing limit passes.

If a question or its reveal has not moved on after twice that question's answer
time (30 seconds for a 15-second question), the game is stuck: it is cancelled,
nobody wins it, and the screens say so. Paused time does not count. The 1a story
also limits each mini-game to 900 seconds as a last resort.

## Validate and run the fixture

From the repository root with Python 3.11 or newer and the development
dependencies installed:

```sh
python docs/skills/arcwright-minigame/scripts/minigame_tool.py validate nightcap/mini_games/battle-of-wits
python -m pytest tests/test_battle_of_wits_live_package.py engine/tests/test_battle_of_wits.py -q
npm test --prefix dashboard
```

Run the Python line after changing questions or times.
`tests/test_battle_of_wits_live_package.py` checks the package in this folder
with a fixed clock; `validate` does not check the questions. The rules tests use
a fixed copy in `engine/tests/fixtures/mini_games/`. Their two-, three-, and
four-player story tests use an invented arc fixture with a 75-second phase cap,
`result_public: true`, and `result_hold_seconds: 10`.
The definition declares a 480-second run budget, well above the longest
five-question quiz (150 seconds). A story's mini-game limit should be well
above it, because the limit is only a last resort.

## Play over Wi-Fi

From the repo root in Windows PowerShell, with Python 3.11+, Node, and the usual
development dependencies installed (`pip install -r requirements.txt`,
`npm ci --prefix sdk`, then `npm ci --prefix dashboard`), run:

```powershell
python docs/skills/arcwright-minigame/scripts/minigame_tool.py play nightcap/mini_games/battle-of-wits
```

Add `--check` to find problems without opening the room, or `--port 8766` if the
usual port is busy. `python -m scripts.play_battle_of_wits` still works as a
short alias.

Open the printed Wi-Fi link on one to eight phones or computers on the same
network. If Windows Firewall asks, allow Python on the private network. Enter
distinct names and join before someone taps **Start**. Refresh the same tab to
reconnect. Press Ctrl+C on the PC to stop the room and clear the seats.
Players can't join after a round starts. **Play again** starts a fresh round with the same players.

The launcher builds and serves a dedicated page. It needs no external database,
account, model call, or running Nightcap service. Use it on a trusted local
network. The resolver reloads the configured, server-only bank for every round.
It uses the included `invented-v1` bank until the definition names another one.
Active rounds keep the questions they started with.

The HTTP room tests use a fixed clock to check results, late answers, replay,
and bank replacement. The dashboard tests check isolated phone views. A
physical phone on the founder's Wi-Fi is a separate live check.
