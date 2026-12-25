# FOURTH WING — THE GATHERING
## Production Plan · v0.4

25 December 2026. Sets the two-shot scope given by the project owner. Status and blockers:
[`production-checklist.md`](production-checklist.md). Assets: [`asset-inventory.md`](asset-inventory.md).

**Nothing for SHOT 02 has been built.** Everything marked *proposal* needs the owner's approval.

**Decided by the owner on 25 December 2026**
- SHOT 01: the moving-clouds version (`sh010_anim_v003.blend`) is the approved visual direction.
- SHOT 02: camera option A, over the ranks. Full design: [`shot-02-breakdown.md`](shot-02-breakdown.md).
- SHOT 02: composition approved for a grey layout; **Violet does not appear.**
- **General feeling over exact detail:** the film should have the general vibe of *Fourth Wing*; it
  does not have to match the books closely. Tairn's approved look stays as it is.
- SHOT 03: the owner suggested a next shot over Tairn's shoulder, looking down. See section 9.
- **No final render of either shot until both have been evaluated together.**

## 1. The film

| Item | Target |
| --- | --- |
| Length | About 10–20 seconds |
| Shots | At least two distinct shots |
| Picture | 24 fps, 2.39:1 inside 3840 x 2160, Cycles, AgX. **Approved targets, unchanged** |
| Setting | Early *Onyx Storm*; the gathering is this project's own composition |

| | SHOT 01 — THE REVEAL | SHOT 02 — THE GATHERING |
| --- | --- | --- |
| Content | Tairn on a mountain ridge; dramatic backlight, mist, moving storm clouds | Tairn flying above a large gathering of soldiers, riders and dragons |
| Purpose | Reveal him | Show the enormous scale of the gathering, and his size and power |
| Files | `sh010`, visual direction approved | `sh020` *(proposed name)*, breakdown written, not built |
| Length | 8 seconds in the draft | 6–10 seconds *(proposal)* |
| Together | | 14–18 seconds, 336–432 frames; with SHOT 03, see section 9 |

## 2. SHOT 02: camera *(option A chosen)*

| Option | View | Shows scale by | Cost |
| --- | --- | --- | --- |
| **A. Over the ranks** | Camera slightly above and behind the ranks (first idea 15–25 m; now about 4–5 m), looking across the crowd into bright mist. Tairn flies in over the ranks and his shadow crosses them | Rows overlapping until they vanish in mist; tiny figures beneath a huge body | **Medium.** Little ground is visible; only the nearest rows need shape |
| B. From the ground | Camera among the soldiers, looking up as he passes and blocks the light | His size against nearby heads | Lowest environment cost, but the gathering is barely seen, and he needs a detailed underside |
| C. From above | Camera behind and above Tairn, looking down | The full pattern of the gathering | **Highest.** Ground and crowd are visible everywhere, with nowhere to hide repeats |

**Chosen by the owner: A.** It shows both the crowd and Tairn. It also needs the least hidden trickery: mist
limits how far the crowd must reach, while the ranks still seem to go on without end.

**Keeping it consistent with SHOT 01**
- Same storm sky, cool grey-blue mist, low backlight and thin warm edges of light.
- Same family of mountain shapes on the horizon, so it reads as the same place.
- One slow camera move, no shaking. Tairn is the only fast thing in the picture.
- Dune stays a reference for composition and scale only: no copied formations, costumes or banners.

## 3. SHOT 02: assets and animation

| Needed | Reuse from SHOT 01 | New work |
| --- | --- | --- |
| **Tairn, flying** | Head, body, materials, skeleton as a base | **Fully open wings.** The present wings are modelled half open. Also wing-stretch and underside, tucked legs |
| **Flight animation** | None | A heavy wingbeat, body rising and falling with it, tail and neck following, a glide |
| Soldiers | None | 3–4 simple figures, 2 poses each |
| Riders | None | 2–3 simple figures standing with their dragons |
| **Gathered dragons** | Method, scale material and script parts only | 3–4 different body types with different tails, in several colours. **Not recoloured Tairns** (Design Bible, section 6) |
| Valley or plain | Mountains, mist, sky | Simple ground, mostly hidden by the crowd and mist |
| Light and atmosphere | Sun, mist and storm-cloud methods | Mist layers between ranks; Tairn's shadow on the crowd |
| Crowd movement | None | Tiny shifts and moving cloth close to camera; heads turning as he passes |
| Camera | Picture settings | New camera and move |

**Facts from the books** (PDF pages of the supplied files; read by keyword search)

| Topic | Finding | Page |
| --- | --- | --- |
| Riders | Black | *Fourth Wing* pp. 31, 524 |
| Infantry | Navy-blue uniforms | *Fourth Wing* p. 524 |
| Healers, scribes | Pale blue, cream | *Fourth Wing* p. 524 |
| Number of dragons | 200 dragons with 101 riders: the biggest riot Violet had seen at that point | *Iron Flame* p. 475 |
| Dragon size | Those lined up in one scene average 25 feet (7.6 m) | *Fourth Wing* p. 194 |

Tairn and Codagh are the only adult black dragons known at the start of the story, so the gathered
dragons should not be black. Dragons that are dead by early *Onyx Storm* must not appear.
See `documentation/dragon-canon-audit.md`.

## 4. A large crowd without modelling everyone *(proposal)*

One figure is stored once and shown many times ("instances"). Copies add very little memory: in an
earlier project test, one million separate faces used 98 MB, but 50 shared copies totalling one
million faces used 13 MB. That measured plain mesh only, not a finished render.

| Layer | Distance *(estimate)* | A 1.8 m person at 4K, 35 mm lens | Built as |
| --- | --- | --- | --- |
| Near | about 50 m | about 134 pixels high | 20–60 better figures, mostly seen from behind, slight movement |
| Middle | about 150 m | about 45 pixels | Hundreds of light copies, 500–1,500 faces each |
| Far | about 400 m | about 17 pixels | Thousands of very simple copies, no movement |
| Farthest | about 1,000 m | about 7 pixels | Dots and rows fading into mist |

- Rows are placed by Blender's Geometry Nodes, with small random differences in angle, height,
  spacing and pose so that they do not look stamped.
- Gathered dragons work the same way: a few nearer ones with detail, then shapes in the mist.
  At 400 m an 8 m dragon is about 75 pixels high.
- Movement is limited to a few short loops with different start times, near the camera only.
- No crowd simulation, cloth simulation or fluid mist.

**Numbers:** the first suggestion of 3,000–5,000 people is too low for the chosen view. The breakdown
uses about 2,000 separate copies near the camera and whole copied blocks behind them, up to about
40,000 figures fading into mist, plus about 30 visible dragons.

## 5. Rendering cost and technical challenges

**SHOT 02 render time and memory are unknown.** The 4K test below is SHOT 01 only and must not be
used as an estimate for SHOT 02.

| Measured for SHOT 01, one frame, cloud computer with 4 cores | 4K, 24 samples |
| --- | --- |
| Time | 4 min 19 s |
| Peak memory | 3.7 GB |
| Calculated for its 192 frames | about 14 hours |

As a guide, every minute per frame adds about 3.2 hours to an 8-second shot.

| Challenge in SHOT 02 | Why it costs more | How to limit it |
| --- | --- | --- |
| Many overlapping figures | More work for every ray of light; memory for shadows | Copies, light figures, few materials |
| Fine detail shimmering | Thousands of tiny moving edges need more samples | Mist, slow camera, softer far layers, flicker test |
| Motion blur on the wings | More render time; does not combine with the vector pass | Test rendered blur against none |
| Tairn's shadow over the crowd | Ties dragon and crowd together, so they cannot be fully separated | Test a separate shadow layer |
| Layers of mist | Each see-through layer adds time | As few as possible; no real volumes |
| Memory | Reported SheepIt limit is 2 GB; SHOT 01 alone peaked at 3.7 GB here | Render in layers; test before choosing a service |
| Laptop view | The working target is 50k visible faces | Show the crowd as boxes while animating |

**Main protection:** render sky and mountains, far crowd, near crowd and Tairn as separate layers.
A mistake in one layer then does not mean rendering everything again.

## 6. Biggest technical dependencies

In order of risk:

1. **Tairn's open wings and flight rig.** Everything visible in SHOT 02 depends on him flying
   convincingly. His wings and rig have never been tested open or flapping.
2. **The flight animation itself.** Weight and power are the hardest things to get right by script.
   It needs several rounds of owner review.
3. **Gathered dragons.** No second dragon exists. They need different shapes, tails and colours.
4. **Crowd at final size.** Whether it holds up without shimmer, and what it costs, can only be
   learned from a test.
5. **Where to render.** Two shots need far more computing than one. No confirmed solution exists.
6. **Camera approval.** It decides how much of the crowd, ground and Tairn's underside is needed.

```text
Camera angle approved ──┬─> crowd layers and ground ──> crowd test frame ──┐
                        └─> gathered dragons ──────────────────────────────┤
Tairn's look approved ──> open wings ──> flight rig ──> flight animation ──┤
                                                                           v
                                    combined test frame ──> render decision ──> final render
```

## 7. Order of work

Each step needs approval before the next.

| Step | Result |
| --- | --- |
| 1 | SHOT 01 visual direction and SHOT 02 camera chosen — **done** |
| 2 | SHOT 02 breakdown approved |
| 3 | Grey layout with simple boxes and a moving marker for Tairn, as a short preview |
| 4 | Tairn's wings opened and tested in three positions: up, level, down |
| 5 | Flight animation on the light version, as a preview |
| 6 | Crowd and gathered dragons; one 4K test frame, with time and memory measured |
| 7 | Render method chosen from real measurements of **both** shots |
| 8 | Previews of both shots evaluated together by the owner |
| 9 | Final renders, edit, sound, grade |

Steps 4 and 6 are the points where the plan could still fail, so they come before any detailed work.

## 8. Decisions needed from the owner

1. ~~Camera option A, B or C.~~ Option A, chosen 25 December 2026.
2. ~~Does Violet ride Tairn?~~ No, decided 25 December 2026.
3. Are Sgaeyl, Andarna or Codagh recognisable in the crowd, or only unnamed dragons? Each named
   dragon is an extra character model.
4. Mostly infantry in navy, mostly riders in black, or a mix?
5. Is SHOT 02 at the same time and place as SHOT 01?

## 9. SHOT 03 — OVER HIS SHOULDER *(owner's idea, 25 December 2026; details are proposals)*

**Picture:** we fly just behind Tairn's neck and look down past his head at the ranks far below.
SHOT 02 shows him as the crowd sees him; SHOT 03 shows the crowd as he sees it.

One rough grey still was made to test the angle. It used the present Tairn model with plain wing
shapes. No shot file exists.

| Topic | Finding or proposal |
| --- | --- |
| Length | About 4 seconds. With 8 + 8 seconds before it, the film is 20 seconds, the upper limit |
| Camera | 26 mm lens, about 27 m above his feet and to the side of his neck, moving with him |
| Movement | He glides and slowly turns his head to look down. No wingbeat needed |
| Reuse | Open wings and flight pose from SHOT 02; the same crowd blocks |
| Crowd | Seen from above, so the block pattern is clear and mist hides less. More ground needed |
| Tairn | His neck and the back of his head are close to the camera for the first time: **finer scales needed there** |
| Light | In SHOT 02 the sun is ahead of the camera. Looking the other way it would be behind us, so it must be moved to keep the backlight. A normal film cheat |

**Dependency:** it needs the open wings from SHOT 02, so it comes after the wing test. Its render cost is
unknown and must be measured separately.
