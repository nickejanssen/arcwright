# Search and Find (v0.2.0)

A race on the one shared map. Three things are wanted at once. Tap one first and it is yours; a replacement is wanted straight away.

- Rules live in Python: `engine/mini_games/plugins/_evidence_search_race.py` (`wanted_board` scoring). The phone sends only `{action: "tap", x, y}` (0..1 across the map). The server places the objects, decides hit or miss, and orders taps.
- A tap within 300 ms of the first claim is a dead heat and pays both. A wrong tap or an empty-space tap freezes that player for 1.5 s. A tap on a thing somebody already has costs nothing.
- 90 s of play after a 3 s count-in. The last 15 s are worth double. Most points wins; a tie pays nobody.
- The picture has the objects painted into it. Where each one is comes from a hotspot file (object id, centre as 0..1 of the picture, tap reach `r` in picture heights). The server reads the first that exists of `nightcap/cases/local/search-and-find/hotspots.json` (git-ignored) then the committed `scenes/practice/hotspots.json`, and keeps the positions to itself: phones learn where a thing was only once someone has found it. Tap reach is tuned to each painted object, not one big circle.
- The picture is `/assets/local-case/search-scene/scene.jpg` (git-ignored, 16:9) then the committed `/assets/search-scene/practice/scene.jpg`. **The committed practice picture is a labelled stand-in** (the practice house with generic props composited in; the pocketwatch and sailboat are drawn from the committed object art, so the picture and the practice hotspots agree), until the real Lost Property Office scene arrives. To swap it in: drop `scene.jpg` into `dashboard/public/assets/local-case/search-scene/` and `hotspots.json` into `nightcap/cases/local/search-and-find/`, with the same ids as the definition.
- The TV gives the picture the most room, then the list of every item in the definition, in fixed places: wanted now (lit), found (ticked in the finder's colour), or still to come (plain). The list takes one, two or four columns by the screen's shape. A phone shows only the three wanted now, and the whole race fits one upright screen: the picture takes the room that is left, and the tabs come back when the search ends. Sideways, or with the largest text, the page scrolls instead.
- Wanted-list icons: `dashboard/public/assets/local-case/search-scene/icons/<id>.png` (git-ignored) when present, else the painted props in `client/art.ts`. Nothing is fetched from the web.
- Objects are generic household and pool items; no case data is in this package.

Not built here: the sleuth payout (#721) and the host-line, tease and prize fields L3b will read (#699).

Known limits: taps are ordered by when the server receives them, not by the phone's clock, so a phone with more than 300 ms of extra lag can lose a near-simultaneous tap. The 300 ms dead-heat window softens this. The window does not open for the very last wanted thing (only reachable when the 19-card deck runs out).

## Hotspots: look-alikes and objects painted twice

A hotspot file may give one object several areas, and may mark **decoy** areas (`"decoy": true`). The server takes the nearest area whose own reach covers the tap.

- An object painted twice, or a long one, gets several areas under the same id. A tap on any of them finds it.
- A **decoy** is a look-alike that is not the thing. A tap there does nothing and costs nothing: no point, no freeze, no wrong tap. A player who taps a look-alike has not made a mistake.
- Where the decoys are never reaches a screen; they are server-only, like the hotspots.

Decisions for the first real picture (the dance in the drained pool), kept in the git-ignored local hotspot file:

- **High-heel shoe (15):** a second pair of pink heels stands just left of it. It accepts either, so both are areas of the one object. Nobody is punished for a fair reading of the picture.
- **Party hats vs the striped party horn (12):** five hats are painted about the scene. Each is a decoy, since a hat is not the horn. The horn keeps its own tight area.
- **The band's tuba, trumpet and trombone:** the instruments are not on the list, so a tap there would be a wrong tap. They are decoys, so a keen eye that goes to the stage is not frozen for it.
- **Bottles:** the soda bottle (13) and the sunscreen bottle (21) look nothing alike and sit far apart, so neither needs a decoy.
- **Flip-flops, pool noodle (long thin things):** areas are chained along the object, so the whole shape is tappable and each area stays tight.
- Areas of different objects never overlap, and the reach of each is cut to its circle in the key. The easy and hard mix (noodle and life ring easy, whistle and stopwatch hard) is kept.

The committed practice set is generic and has no decoys; the engine tests cover several areas and decoys with their own files.
