---
id: engineeringpractice.design.moodboards.the-lido-1976
namespace: engineering-practice
title: Moodboard  -  The Lido 1976
owner: Nico Janssen
status: draft
review_by: "2027-01-15"
sensitivity: internal
source: authored
tags: []
supersedes: []
---

# Moodboard  -  The Lido 1976

> Draft moodboard. The art style is a trial per D-176.

> Wrapper: **Dysfunctional Detective Agency** (case 1a) · Mood: **Sun-bleached, sticky, one bad night**
> Story-bible instance: Case 1, The Lido, closing night, August 1976.
> Parent brief: `docs/design/nightcap-art-direction.md`.
> Status: **Draft**. Written so the founder can react before any art is made. Nothing here is approved. Tracking issue: #570.
> Look source: the colour tokens and fonts of the case 1a storyboard mock (branch `claude/case-1a-storyboard`), used in sections 4 and 5. The mock never settled its own look; this board proposes one.
> Spoiler rule (D-153): this board uses the case's setting and period only. It says nothing about who did it or how.

## 1. The Pitch

It is the last night of a municipal swimming pool that has been open
since the 1930s, in the hottest, driest summer anyone alive can
remember. The lawns are the colour of straw. The water is low and
slightly green. The council is closing the place on Monday, so the town
has come for one more dance on the sun terrace, and the band is already
too loud. Strings of festoon bulbs. Warm concrete. Chlorine and fried
onions. Then something goes wrong, and the agency hired to look into it
is, to put it kindly, not well run.

Two moods sit in one frame on purpose. The Lido is a faded civic
treasure that people have real feeling for. The agency is a shambles with
a filing drawer marked OTHER. The look has to let both be true: a place
you would miss, and people you would not trust with a stapler.

## 2. Period and Place

- **Where.** A 1930s municipal lido in a small English town. Built in
  the optimistic years: a long rectangular main pool, a stepped diving
  stage, a sun terrace, a cafe kiosk, striped changing cubicles,
  turnstiles, a clock over the entrance.
- **When.** One evening in August 1976, the height of the drought.
  Hosepipe bans, standpipes in the news, brown grass, a pool being
  topped up against the rules. Everyone is hot and a little short with
  each other.
- **The architecture.** Streamline Moderne gone soft: rounded corners,
  flat roofs, horizontal bands, glazed tile at the water's edge, a
  curved cafe frontage. Painted many times. Chipped where hands and
  bikes have met it for forty years.
- **The town.** Flared trousers beside older blazers. Council signage in
  a chunky 1970s municipal style. Plastic bunting over old brick.
  Nothing is new, and nobody has the money to change it.

## 3. Reference Set

Real eras and kinds of image to draw from, described in our own words.
No images are copied or reproduced into the product.

- **British municipal photography, 1970s.** Colour snapshots of lidos,
  seaside baths and holiday camps: slightly oversaturated reds and
  yellows, flat summer light. Steal the *honest ordinariness*.
- **The 1976 heatwave, in news and family albums.** Parched parks,
  cracked reservoirs, people lying on every patch of grass. Steal the
  *bleached, overheated* feeling.
- **Documentary stills of open-air pools at closing time.** Wet
  footprints on warm concrete, towels over railings, a lifeguard chair
  in long shadow. Steal the *end-of-the-day* quiet.
- **1970s British television interiors.** Cork notice boards, manila
  folders, formica, brown and orange upholstery. Steal the agency's
  *office clutter*.
- **The classic English whodunnit set in a closed community.** An
  ensemble, one place, a gathering for a reason. Steal the *way a crowd
  is staged* so every face gets a turn.
- **Deadpan workplace comedy.** A badly run office played completely
  straight. Steal the *flat delivery*; the comedy lives in the detail,
  never in a wink at the camera.
- **Mid-century swimming-pool posters.** Teal water, striped umbrellas,
  bold flat shapes. Steal the *colour courage*.

## 4. Palette Anchors

The storyboard mock already invented a working palette. It is kept as the
starting point, with roles mapped to the 0069 tokens. The hex values are
the mock's, so a reviewer sees the real thing.

| Role (0069 token) | Anchor | The vibe |
| --- | --- | --- |
| Base ground | Night ink `#0D1920` (panel `#1A2F3A`) | The dark stage the art brief asks for, tinted pool-water blue instead of black. |
| Sky | Dusk gradient `#0B1624` to `#3A3350` | The last light going purple over the terrace. |
| Water and tile | Pool teal `#2F9C98`, pale tile `#8FD3C7`, deep tile `#145A60` | Glazed tile and lit water. The only cool colour allowed to glow. |
| `--theme-glow` | Festoon amber `#F3A53A` | The bulbs strung across the terrace. The main warm source. |
| `--narrator` | Cream `#F3E6C4` | Vesper's voice. Lit cream, never white. |
| Concrete | Warm concrete `#B9AD93` | The terrace, sun-baked, never grey. |
| Agency paper | Manila `#E6CD8B`, paper `#F5EEDB`, paper ink `#2A2118` | Case folders, cards, typed notes. |
| Agency wood | Cork `#8A6440`, brown `#5E3D22` | Notice board and desk. |
| Accent | Mustard `#D6A622` | Seat vinyl, signage, the agency's unlucky yellow. |
| `--accuse` | Signal red `#DF5640` | Lifebuoy red, a rubber stamp, a warning. Used for accusation and the OTHER stamp. |
| `--ok` | Pool-side green `#6CC28A` | A correct answer. Fresh, not neon. |
| Dry lawn | Tired green `#34402F` | Grass at the edge of the frame. |

Warmth cue: **warm light over cool water.** Everything that glows is
festoon amber or a lit window. The water gives back teal. Light is never
white. Colour is saturated the way old holiday prints are, a little worn,
never clean.

Open for the founder: the mock leans teal and amber. A hotter, drier
option pushes the sky toward bleached ochre and lets the water go greener
and lower. Both work; section 12 asks.

## 5. Typography

Taken from the mock, so the board describes what has already been drawn.

- **Display face.** *Shrikhand* (OFL), with a chunky 1970s script as
  fallback. Used for the title, beat titles, player names and the big
  buttons. It carries the council-poster, seaside-sign feeling.
- **Narrator face.** *Fraunces* (OFL, variable), italic, for Vesper's
  lines. The warm serif keeps her sounding like the Host in every
  wrapper.
- **Agency typewriter.** *Special Elite* (OFL), for case cards, notes,
  stamps and anything the agency typed. Slightly uneven on purpose.
- **UI face.** *Work Sans* for small interface text, labels and buttons.
  The art brief's rule that UI is a quiet, constant sans still holds.
- **Voice rule.** Vesper never speaks in the typewriter face. The agency
  never speaks in Fraunces. Each voice has one face.

## 6. Textures and Materials

- **Surfaces.** Glazed pool tile, rough warm concrete, painted steel
  railings, wet timber, faded canvas awnings, striped cubicle doors,
  cork, manila card, carbon paper, brown formica, cracked leatherette.
- **Card framings.** Identity cards are a manila case-folder tab. Private
  clues are a typed note on a slip of paper with a paper clip. Action
  cards are a cardboard raffle ticket or a lido entry stub. The OTHER
  drawer gets a red rubber stamp.
- **Texture.** Light only: a faint tile-grid shimmer across the water, a
  grain on paper, a hint of heat haze at the horizon. Never a
  photographic texture; always a suggestion, as in the parent brief.
- **Pool light.** Moving caustics of light on a wall or the underside of
  the diving stage, slow and low contrast. This is the wrapper's ambient
  signature, the way candlelight is for Séance 1928.
- **Wear.** Peeling paint, a chipped tile, a taped-up sign, a bent
  turnstile arm. Wear says money is short.

## 7. Lighting

- **Dusk, then night.** The session starts in the last golden hour and
  slides into evening. The base gets darker beat by beat as the party
  goes on.
- **Festoon bulbs.** The key warm source. Strings swing slightly in a
  breeze that is barely there.
- **Underwater lights.** Teal-green glow from below, throwing ripples up
  onto faces and walls.
- **Kiosk and office windows.** Small pools of tungsten amber. Agency
  scenes use a desk lamp and a buzzing tube, flatter and greener.
- **No white.** Highlights go cream. Shadows go deep ink-blue, not black.

## 8. Sound and Music Direction

Direction only. No tracks are named or licensed here.

- **The dance.** A small provincial dance band: brass, a lazy rhythm
  section, a singer a little flat on purpose. Mid-1970s ballroom and
  light pop feel, not a tribute to any one song.
- **The place.** Distant splashing and shouting on a loop, a tannoy that
  crackles, a turnstile clunk, ice rattling in plastic cups, a fryer
  hiss from the kiosk, water slapping tile.
- **The agency.** A typewriter, a stapler that jams, a bell telephone, a
  filing drawer that sticks. Small and dry.
- **Vesper.** Jubilant over the band, then the band thins and she goes
  grave, as the Host bible asks. The shift is also a sound change.
- **Silence.** At a key moment the music drops out and only the water is
  left. The whole terrace stops breathing.

## 9. Motion Character

- **Slow and warm.** Festoon bulbs swing. Caustics drift. A beach ball
  bounces in the empty pool. A deckchair drops in for each agent who
  joins, as the storyboard has it.
- **Office physics.** Agency elements arrive a little crooked: a folder
  slapped down, a note taped on at an angle, a stamp that lands with a
  thud.
- **Hard cuts for shocks.** When the story turns, motion stops dead, as
  in the parent brief. Reduced motion holds bulbs and caustics still.

## 10. How the Agency Wrapper Sits On Top

Two layers, kept distinct.

- **The Lido is the stage.** The TV shows the place and the night. It is
  the film.
- **The agency is the frame around it.** Case folders, typed cards, the
  notice board and the OTHER drawer live on phones and in the margins of
  the stage. They are the paper you hold while you watch the film.
- **Vesper's role.** The agency's senior partner (a role invented for the
  mock; see its open questions). She runs the room as host and keeps the
  shift: bright over the dance, grave when it matters.
- **One joke per frame, at most.** The agency's incompetence shows in
  small specific details (a note about a stapler, an empty Employee of
  the Month frame), not in silly costumes or voices. The Lido itself is
  never played for laughs.
- **Rule of tone.** If a frame is funny, the Lido behind it stays
  sincere. If a frame is moving, the agency stays quiet.

## 11. Failure Modes (Do Not Ship)

- **Retro costume party.** No fake film grain over everything, no
  groovy lettering, no forced catchphrases. 1976 is a setting, not a gag.
- **Pristine pool.** A clean, bright, modern water park. The place is
  old, tired and low on water.
- **Beige.** Faded must not mean dull. Saturate the tile, the bulbs and
  the red; fade only the surfaces.
- **Cartoon agency.** Props can be daft; the world cannot be a cartoon.
- **Spoiler art.** Nothing painted into a frame, caption or card may hint
  at the solution. Set dressing is neutral across all suspects.

## 12. Questions for the Founder

1. Should this board exist at all, or should case 1a reuse an existing
   wrapper's look?
2. Teal and amber (cooler, closer to the mock) or ochre and low green
   (hotter, drier, more drought)?
3. Is the 1970s display lettering the right amount of period, or should
   it go quieter?
4. Should the agency layer be this visible, or sit further back so the
   Lido leads?

## 13. AW-268 Handoff Slots

- [ ] Founder reaction to this draft recorded; status moved to Approved
      or Rejected.
- [ ] Reference image collection attached (licensed or original only).
- [ ] Portrait treatment decided.
- [ ] Card framing SVGs authored (case folder, typed note, entry stub).
- [ ] Background texture (tile shimmer, caustics) authored.
- [ ] Ambient rule for caustics and bulb swing (period, amplitude,
      reduced-motion override).
- [ ] Narrator voice fragments authored per 0068 §3.3.
- [ ] Contrast table per parent brief §5.
- [ ] Reduced-motion parity screenshots per `seq-*`.
