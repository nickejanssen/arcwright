# Search and Find (v0.2.0)

A race on the one shared map. Three things are wanted at once. Tap one first and it is yours; a replacement is wanted straight away.

- Rules live in Python: `engine/mini_games/plugins/_evidence_search_race.py` (`wanted_board` scoring). The phone sends only `{action: "tap", x, y}` (0..1 across the map). The server places the objects, decides hit or miss, and orders taps.
- A tap within 300 ms of the first claim is a dead heat and pays both. A wrong tap or an empty-space tap freezes that player for 1.5 s. A tap on a thing somebody already has costs nothing.
- 90 s of play after a 3 s count-in. The last 15 s are worth double. Most points wins; a tie pays nobody.
- The map is the one map (L1b): `/assets/local-case/map/map.jpg`, then the committed `/assets/maps/practice/map.jpg`, then a painted fallback. Nothing is fetched from the web. Object art is painted SVG, embedded in `client/art.ts`.
- Object positions are generic and seeded; no case data is in this package.

Not built here: the sleuth payout (#721) and the host-line, tease and prize fields L3b will read (#699).

Known limits: taps are ordered by when the server receives them, not by the phone's clock, so a phone with more than 300 ms of extra lag can lose a near-simultaneous tap. The 300 ms dead-heat window softens this. The window does not open for the very last wanted thing (only reachable when the 19-card deck runs out).
