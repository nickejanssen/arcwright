# Alibi Hour

See [spec 0099](../../../docs/specs/0099-alibi-vote.md) and D-215. Draft comparison package for AW-415 (#657). No arc binding or payout. The host supplies one sleuth for a sole winner when the lineup is wired. Ties have no winner (D-213).

## Rules and fit

One turn per agent, two to four human seats. Guess a real preference, never a case fact. See D-179, D-204 and the Nightcap GDD, 04 Minigames, Core Laws and Story Fit Rule. Everyone writes simultaneously. Before the server saves a valid answer it checks the 40-character limit and player-text rules. A refusal or timeout gets an anonymous decoy. The truth stays when answers match. Vesper replaces every duplicate lie with a different scoreless decoy, even if the lies match only one another. No correct option exists if the subject misses. The subject sits out the ballot. At two and three seats, extra decoys give each voter at least three choices. Each of 52 prompts has eight decoys. The server shuffles them before filling open slots.

A correct voter scores one. At three or four seats the subject scores one per correct voter and a liar scores one per agent fooled. A decoy scores nothing. The server reveals one card at a time, truth last. The highest total wins unless tied. The founder approved 25 seconds to write and 10 to vote, closing each phase early once everyone responds, with longer play allowed under M8. The 220-second definition budgets four full turns including reveals, plus eight seconds for the result (228 seconds total before any host hold).

## Review evidence

The package uses the dashboard's bundled Cinzel, Cormorant Garamond and DM Sans (SIL OFL 1.1, see dashboard/third_party/README.md) and its D-209 portrait. The server bank is excluded from the client definition. The phone receives only its own ballot. Screen text is inserted as text, never markup.

Acceptance covers shuffled ballots, blocked and missing inputs, server deadlines, the two-player scoring exception, reveal order, tie handling, equal outcomes in different submission orders, and readable phone and TV layouts. Real-device play and founder sign-off remain separate gates.
