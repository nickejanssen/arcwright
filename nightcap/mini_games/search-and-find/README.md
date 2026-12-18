# Search and Find (v0.2.0)

A race on the one shared map. Three things are wanted at once. Tap one first and it is yours; a replacement is wanted straight away.

- Rules live in Python: `engine/mini_games/plugins/_evidence_search_race.py` (`wanted_board` scoring). The phone sends only `{action: "tap", x, y}` (0..1 across the map). The server places the objects, decides hit or miss, and orders taps.
- A tap within 300 ms of the first claim is a dead heat and pays both. A wrong tap or an empty-space tap freezes that player for 1.5 s. A tap on a thing somebody already has costs nothing.
- 90 s of play after a 3 s count-in. The last 15 s are worth double. Most points wins; a tie pays nobody.
- The picture has the objects painted into it. Where each one is comes from a hotspot file (object id, centre as 0..1 of the picture, tap reach `r` in picture heights). The server reads the first that exists of `nightcap/cases/local/search-and-find/hotspots.json` (git-ignored) then the committed `scenes/practice/hotspots.json`, and keeps the positions to itself: phones learn where a thing was only once someone has found it. Tap reach is tuned to each painted object, not one big circle.
- The picture is `/assets/local-case/search-scene/scene.jpg` (git-ignored, 16:9) then the committed `/assets/search-scene/practice/scene.jpg`. **The committed practice picture is a labelled stand-in** (the practice house with generic props composited in), until the real Lost Property Office scene arrives. To swap it in: drop `scene.jpg` into `dashboard/public/assets/local-case/search-scene/` and `hotspots.json` into `nightcap/cases/local/search-and-find/`, with the same ids as the definition.
- Wanted-list icons come from the painted props in `client/art.ts` (stand-in for the founder's object sheet). Nothing is fetched from the web.
- Objects are generic household and pool items; no case data is in this package.

Not built here: the sleuth payout (#721) and the host-line, tease and prize fields L3b will read (#699).

Known limits: taps are ordered by when the server receives them, not by the phone's clock, so a phone with more than 300 ms of extra lag can lose a near-simultaneous tap. The 300 ms dead-heat window softens this. The window does not open for the very last wanted thing (only reachable when the 19-card deck runs out).
