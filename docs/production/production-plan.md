# FOURTH WING — THE GATHERING
## Production Plan · v1.0

> **The film is finished. The director approved it on 30 December 2026.** This file is the full log of how it got there. Early
> sections describe plans that were later changed; the last entries are the current state.

25 December 2026. Sets the two-shot scope given by the director. Status and blockers:
[`production-checklist.md`](production-checklist.md). Assets: [`asset-inventory.md`](asset-inventory.md).

SHOT 02 exists as a grey layout only; SHOT 03 as a test still. Everything marked *proposal* needs the director's approval.

**The film was reordered by the director on 25 December 2026: see section 13, which replaces the shot order
and lengths in sections 1, 9 and 10.** Older sections are kept as a record.

**Decided by the director on 25 December 2026**
- SHOT 01: the moving-clouds version (`sh010_anim_v003.blend`) is the approved visual direction.
- SHOT 02: camera option A, over the ranks. Full design: [`shot-02-breakdown.md`](shot-02-breakdown.md).
- SHOT 02: composition approved for a grey layout; **Violet does not appear.**
- **General feeling over exact detail:** the film should have the general vibe of *Fourth Wing*; it
  does not have to match the books closely. Tairn's approved look stays as it is.
- SHOT 03: the director suggested a next shot over Tairn's shoulder, looking down. See section 9.
- **Overall framing and direction of all three shots approved**, from the rough cut.
- SHOT 03 is in the film. Tairn's neck and spikes stay prominent, the gathering clearly visible below.
- **Length: aim for about 18 seconds, 6 + 8 + 4,** unless shortening harms the storytelling. See section 10.
- **Wings: shape A (broad), widened from 60 m to 90 m.** See sections 11 and 12.
- **No final render yet.** SHOT 01 stays unchanged.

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
| Length | About 6 seconds | About 8 seconds |
| Together | | With SHOT 03 (about 4 seconds): about 18 seconds, 432 frames |

## 2. SHOT 02: camera *(option A chosen)*

| Option | View | Shows scale by | Cost |
| --- | --- | --- | --- |
| **A. Over the ranks** | Camera slightly above and behind the ranks (first idea 15–25 m; now about 4–5 m), looking across the crowd into bright mist. Tairn flies in over the ranks and his shadow crosses them | Rows overlapping until they vanish in mist; tiny figures beneath a huge body | **Medium.** Little ground is visible; only the nearest rows need shape |
| B. From the ground | Camera among the soldiers, looking up as he passes and blocks the light | His size against nearby heads | Lowest environment cost, but the gathering is barely seen, and he needs a detailed underside |
| C. From above | Camera behind and above Tairn, looking down | The full pattern of the gathering | **Highest.** Ground and crowd are visible everywhere, with nowhere to hide repeats |

**Chosen by the director: A.** It shows both the crowd and Tairn. It also needs the least hidden trickery: mist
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

*Newer measurements for all three shots are in section 13.* **SHOT 02 render time and memory were unknown when this was written.** The 4K test below is SHOT 01 only and must not be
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
   It needs several rounds of director review.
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
| 8 | Previews of both shots evaluated together by the director |
| 9 | Final renders, edit, sound, grade |

Steps 4 and 6 are the points where the plan could still fail, so they come before any detailed work.

## 8. Decisions needed from the director

1. ~~Camera option A, B or C.~~ Option A, chosen 25 December 2026.
2. ~~Does Violet ride Tairn?~~ No, decided 25 December 2026.
3. Are Sgaeyl, Andarna or Codagh recognisable in the crowd, or only unnamed dragons? Each named
   dragon is an extra character model.
4. Mostly infantry in navy, mostly riders in black, or a mix?
5. Is SHOT 02 at the same time and place as SHOT 01?

## 9. SHOT 03 — OVER HIS SHOULDER *(composition approved by the director; numbers are proposals)*

**Picture:** we fly just behind Tairn's neck and look down past his head at the ranks far below.
SHOT 02 shows him as the crowd sees him; SHOT 03 shows the crowd as he sees it.

One rough grey still was made to test the angle. It used the present Tairn model with plain wing
shapes. No shot file exists.

| Topic | Finding or proposal |
| --- | --- |
| Length | About 4 seconds |
| Camera | 26 mm lens, about 28 m above his feet, behind and beside his neck, moving with him |
| Movement | He glides and slowly turns his head to look down. No wingbeat needed |
| Reuse | Open wings and flight pose from SHOT 02; the same crowd blocks |
| Crowd | Seen from above, so the block pattern is clear and mist hides less. More ground needed |
| Tairn | His neck and the back of his head are close to the camera for the first time: **finer scales needed there** |
| Light | In SHOT 02 the sun is ahead of the camera. Looking the other way it would be behind us, so it must be moved to keep the backlight. A normal film cheat |

**Dependency:** it needs the open wings from SHOT 02, so it comes after the wing test. Its render cost is
unknown and must be measured separately.

## 10. Timing: 18 seconds

SHOT 01 can become 6 seconds **without changing the shot**: use frames 25–168 of the 192. His head rises
between about frames 40 and 150, so the whole reveal stays; only a quiet second at each end goes.
The scene file is untouched. Shown in `rough_cut_v002_18s.mp4`; *awaiting the director's approval*.

## 11. Open-wing test *(25 December 2026; director chose A, widened to 90 m)*

Three shapes on Tairn's own body, each with wings up, level and down, seen from both shot cameras.

| | A. Broad | B. Long | C. Heavy |
| --- | --- | --- | --- |
| Wingspan, level | 60 m | 69 m | 59 m |
| Wing skin, both wings | 761 m² | 737 m² | 935 m² |
| Character | Balanced bat wing | Slim, gliding | Deep, ragged, hooked tips |
| Finger bones against the SHOT 01 wing | Up to about a quarter longer | Up to about 15% longer | Up to about 60% longer |
| Most any piece of skin stretches: level / up / down | 4% / 40% / 12% | 3% / 36% / 16% | 5% / 54% / 7% |

**Results**
- No tears, gaps or kinks were seen in any of the nine combinations.
- Shoulder and arm are now one surface with the body, with chest and shoulder-blade muscles. The skin
  runs unbroken from the last finger to the hip. Each finger has a second joint, so it can curve.
- SHOT 02: level wings read clearly. His body must fly nearly level; tilted up 13° he seemed to rear up.
- SHOT 02: at the closest point raised wings leave the picture, so the beat must stay early, far away.
- SHOT 03: raised wings hide much of the gathering, so he should **glide** there, wings level.
- The standing model used in SHOT 01 is unchanged: a rebuild matches the approved file within 0.2 mm.

**Limits:** still pictures, plain grey; no flight movement tested. The laptop version has about 5,150
faces, slightly above the 5,000 target. The fingers would not fold into the standing pose unchanged.

Files: `build_tairn.py` (`flight broad`, `long` or `heavy`) and `test_wing_positions.py`. The three
models are not stored; the script rebuilds each in under a minute.

## 12. Tairn's 90 m wings and the flight test *(draft, awaiting the director's review)*

`tairn_flight_v001.blend` (shape `broad90`), used by `sh020_flight_v001.blend`.

- **Size:** about 90 m stretched flat, about 88 m in his natural glide. Arm, fingers and shoulder muscles
  are thicker to carry it. The wing is about 1.3 times deeper, not 1.5, so his tail stays visible.
- **SHOT 02:** the glide ends with wings across 68% of the picture width, still inside the frame.
- **Flight:** one beat of about 3 seconds, wings half folded as they rise, then a glide to the end. Finger
  tips bend late; body, neck, legs and tail follow. His lowest point stays at least 16 m above the
  ground; the gathered dragons are up to about 9 m tall. He flies about 8 m higher at the start than in
  the grey layout, to leave room for the downstroke.
- **SHOT 03:** the approved close framing still works, but the wrist claws leave the picture. A wider view
  (21 mm lens) shows both claws, with a smaller neck. *Director to choose; close framing is the default.*
- **Difference from SHOT 01:** the folded wings there belong to a span of at most about 68 m. SHOT 01 stays
  unchanged. The difference should be hard to see, because he is never shown opening his wings.
- **Not tested:** real materials and light, final size, and memory. The laptop version has 5,472 faces,
  above the 5,000 target, and must be lightened before laptop use.

## 13. New structure *(director, 25 December 2026; rough test made, awaiting review)*

**Order: gathering, take-off, overhead.** The shots are numbered in this order from here on.

| Shot | Content | Length | Scene file |
| --- | --- | --- | --- |
| 1. The gathering | **Only the soldiers, no dragons**, with Basgiath War College behind them. Camera rises from between the heads until the size of the crowd shows | 3 s | `sh005_gathering_test_v004` |
| 2. The take-off | Approved ridge view and head raise (old SHOT 01); he crouches, opens his wings and leaps as lightning strikes. The camera turns over his shoulder and flies with him (old SHOT 03) above the gathering | 10.5 s | `sh010_take_test_v005` |
| 3. Overhead | The soldiers again; he comes from far away leading the others (old SHOT 02); he comes in low, bends his head down to us, and the film ends as he passes close above our heads | 10 s | `sh020_overhead_test_v004` |

Total 23.5 seconds, 564 frames. The director approved this length on 25 December 2026. It replaces the earlier
10-20 second scope.

**Also decided by the director:** rain; a lightning strike as he takes off; **the other dragons fly too, behind
Tairn in formation, and he is clearly their leader**.

**How it works**
- Shot 2 is one continuous take, frames 37-288. The lightning strikes at frame 177. The gathering now lies in the
  valley on the near side of the ridge.
- `tairn_takeoff_v001.blend` is Tairn on his feet with the 90 m wings. Folded, the wings are shortened and turned to
  copy the approved ridge look closely, though not exactly. `tairn_wings.py` opens and closes them.
- The approved scene `sh010_anim_v003` and model `tairn_model_v002` are unchanged; the test is a new file.
- 20 other dragons in shots 2 and 3, a third to a half of Tairn's size, each with its own wingbeat. They fly in an
  arrowhead with Tairn at the point. In shot 2 the camera looks forward past his shoulder, so most of them are behind
  the camera; four climb out of the valley and he overtakes them. None stand in the ranks any more, so standing poses are no longer needed. The final 3-4 body types now need wings that open.
- **Basgiath War College** (director, 25 December 2026; look approved the same day) stands at the far end of the valley, opposite Tairn's ridge.
  Shot 1 looks towards it. At the end of shot 2 the camera sinks a little and lifts its view until the college appears
  ahead of him; this changes the approved over-the-shoulder framing for the last two seconds. Shot 3 looks the other
  way, towards the ridge, so the college is not in it.
- The college is one flat picture, `basgiath_matte_v001.png`, made by `build_basgiath_matte.py`; no 3D model is in the
  film. From *Fourth Wing*, chapters 1-3: the main college cut into the side of Basgiath Mountain, tall battlements
  round a high keep, a turret on each corner and one with the bells; across a ravine and higher up the Riders Quadrant
  on massive footings, with a rounded academic wing, a rotunda, dorms over the cliff and a turret where a fire always
  burns; the thin parapet between them. The gothic spires, lit windows and exact layout are our own choice. The
  director's two fan pictures were used for mood only.
- **Notes on `rough_cut_v004`** (director, 25 December 2026): "Otherwise it's good." Changed after it: Tairn much closer at
  the end, so his details show; faster and stronger wingbeats that fit his speed; dust to show his power.
  - Wingbeats now take about 1.5 seconds (3 before), with a hard, quick stroke down and half-closed wings on the way up.
    He beats all the way through shots 2 and 3 instead of gliding.
  - In shot 3 he wears his real materials, with a cold light from below that touches only him. At the last frame he is
    10 m from the camera.
  - Dust and grit burst off the ridge at the leap; each stroke rolls dust over the soldiers. Flat soft cards, no
    simulation.
- Rain is simple geometry around the camera, no simulation. The far valley floor appears during the flash.
- Measured at sampled frames, the camera stays at least 10 m from Tairn, and the other dragons' centres at least
  41 m from the camera and 63 m from his.

- **Notes on `rough_cut_v005`** (director, 26 December 2026): he should push off more with his legs; his wings look small
  before he takes off; his head movement could be more visible. Changed after it:
  - A deeper crouch; the front feet leave first and he rears up; the hind legs push him off and stretch out behind him.
  - Before the leap the wings are held half open, nearly as long as the open wing, and wider as his head comes up. This
    changes the approved folded look for this take only; SHOT 01 keeps it.
  - The head starts low, comes up high, ducks with the crouch and is thrown up in the leap.
- **Other dragons** (director, 26 December 2026: "you can recycle a lot of Tairn, they don't need to look much different"):
  blue Daggertail, green Clubtail, red Scorpiontail, orange Swordtail, built from Tairn by `build_other_dragons.py` with
  their own colours, tails, horns and slightly different proportions. None is black. The director's pictures were used as
  inspiration for the tails; no design is copied. **Look approved by the director on 26 December 2026.**
- **Uniforms** (director's two pictures, 26 December 2026): infantry in a long belted coat with high collar and wide cuffs,
  in the books' navy with dark red edges; one officer per infantry block in a pale tunic with silver epaulettes and a
  black cape over one shoulder; riders in the same coat in black with two swords. Own designs by `build_crowd.py`, three
  levels of detail, linked into the scenes. Faces are very simple: the film shows backs or great distance. **Look approved by the director on 26 December 2026.**
- **Sky:** dark moving storm clouds in shots 1 and 3 too. In shot 2 they replace the flat cloud sheets from the flash on,
  because the sheets had visible edges. The mountains of the ridge shot stand in shot 3. **Look approved by the director on 26 December 2026.**

**Draft quality only:** the rough cut has a placeholder rain and thunder sound made by a script.

**4K test** (26 December 2026): nine single frames at 3840 x 2160, 24 samples, on the cloud computer with 4 processor
cores and no graphics card. The full 16:9 picture was rendered; the bars above and below the 2.39:1 image take part of this time.

| Shot | Minutes per frame, measured | Memory | Calculated for the whole shot |
| --- | --- | --- | --- |
| 1. Gathering (frames 1, 60) | 2.2, 2.5 | 4.0 GB | 72 frames, about 3 hours |
| 2. Take-off (60, 178, 206, 270) | 5.2, 4.6, 7.4, 4.0 | 7.0 GB | 252 frames, about 22 hours |
| 3. Overhead (30, 200, 235) | 3.4, 3.5, 2.8 | 4.4 GB | 240 frames, about 13 hours |

Together about 38 hours: a calculation from nine frames, not a measurement of the film. It replaces the 14-hour estimate
for the old ridge shot. Not tested: the director's laptop. With 8 GB in total, shot 2 probably does not fit in its memory.

**Faults seen only at 4K, to fix before any final render:** rain drops look like solid sticks; small gaps in Tairn's
skin at the chest in shot 3; a straight line across the path between the soldiers; the path is bare and smooth; the
nearest soldiers look like figurines (smooth cloth, stiff identical stance). Flicker between frames is not tested at 4K.

**`rough_cut_v006`** (26 December 2026) contains all changes listed above; awaits the director's review.

## 14. The battle for Basgiath *(director, 26 December 2026; superseded by section 15)*

**The calm gathering is replaced by war from the start.** Same three shots, order and length (23.5 seconds). Section 13
stays as a record; its scenes and `rough_cut_v006` are kept. The director's reason: the place looked empty and random.

| Director's decision | How it is built |
| --- | --- |
| War in all three shots, with fire and explosions | `build_war.py`: soft cards, small stones and lights; no simulation |
| The enemy: wyverns and venin | `build_wyverns.py`, `build_fighters.py` |
| Tairn spills fire | Shot 3, frames 84-176: his jaw opens and he burns a path through the enemy |
| A dragon grabs a wyvern and pushes it to the ground | Shot 3: the red Scorpiontail seizes it at frame 72 and strikes the ground at 116 |
| Closer to Basgiath, with mountains, cliffs and trees around | `mountain_valley.py`; the college fills most of the picture in shot 1 |

- **Wyverns, from the books:** grey and leathery, bleary sightless eyes, horns, spiderwebbed wings riddled with holes, two
  hind legs, talons on the wings, barbed tail, blue fire (green also occurs). Body and wingbeat start from Tairn's
  skeleton. Gaunt body and ragged edges are our choice. *Awaits approval.*
- **Venin, from the books:** purple or red robes, staffs, blue flame, red veins round the eyes. *Await approval.*
- **Soldiers** wear the approved uniforms and now run, strike and fall, in a loop with its own rhythm for each person.
- **Colours tell the sides apart:** orange fire is ours, blue fire is theirs.
- **The place:** `parade_ground.py`, a stone road with banners and fire bowls, a platform before the college and a
  gatehouse at the other end. Own design, not from the books.
- Wyverns appear in shot 1. The earlier decision "no dragons in the first shot" is kept for our own dragons.
- Rain is thinner and softer (a fault from the 4K test). The dark spots on Tairn's chest are sharp folds, not holes; not fixed yet.
- Scenes: `war_sh01_field_v001`, `war_sh02_take_v001`, `war_sh03_fire_v001`. Together about 200 MB; the scripts rebuild them in about a minute.
- **Not tested:** 4K time and memory. The 38 hours of section 13 do not apply to this version.

## 15. Two shots, open war *(director, 26 December 2026; preview made, awaiting review)*

The director's words: "Quit shot 1 entirely and start with the takeoff. Look at the wings again, they still look off. Remove
the flags and formation (squares) from the gathering. I want full on war atmosphere. The wyverns are attacking Basgiath."

- **The film is now two shots:** take-off (10.5 s, frames 37-288) and Tairn's attack (10 s, frames 1-240). Together
  20.5 seconds instead of 23.5 at first; see the new rhythm below. `war_sh01_field_v001` is kept but no longer used.
- **Wings, new version `war90`** (`tairn_takeoff_v002`, `tairn_flight_v002`; v001 is unchanged): the elbow lies further
  back, the arm is lean and bends smoothly, there is deep skin in front of it, the fingers are stronger and the edge is
  hardly torn. On the ridge he holds them half open instead of folded; folding made the skin bulge beside his neck. Span
  stays 90 m. The other dragons and the wyverns have the same wings (`others_v002`, `wyvern_v002`). *Tairn's wings approved by the director, 26 December 2026.*
- **No flags, road, squares, fire bowls, platform or gatehouse.** Churned, burnt earth; fighters stand in loose knots.
- **The wyverns attack Basgiath:** they stream past behind Tairn towards the college, circle it, dive and breathe blue
  fire on the towers. The burning college now also stands behind him in the last shot.
- Scenes: `war_sh02_take_v002`, `war_sh03_fire_v002`, built by `build_war.py`.

**Added the same day, on the director's wishes:**

- *"All a bit faster and more hectic"*: `render_war.py` sets the rhythm. Build-up 1.45 times as fast, leap 1.1, flight 1.28,
  attack 1.3, the last look into his face at normal speed. The film is now **16.1 seconds (191 + 195 = 386 frames)**. The
  picture shakes as if held by hand, and explosions jolt it; the approved camera paths are unchanged.
- *"Some old scars to Tairn's body"*: thin healed claw marks and cuts on neck, chest, shoulders, flanks, thighs and tail.
  They lie in the skin material; shape and head are unchanged. *Approved by the director, 26 December 2026.*
- *"Attack Basgiath with their fire and move it closer"*: the college stands at 560 m (take-off) and 540 m (attack)
  instead of 860 m and 800 m. Six wyverns each swoop at a tower of their own with blue fire; five more circle.
- *Filling the empty space* (our ideas, invited by the director): a broken outer wall, cross-bolts that shoot (the weapon is in
  the books), fallen wyverns, burning barricades. The director loves the cross-bolts.
- *"Catapults and more dragons and wyverns clawing into each other"*: catapults throw burning stones; dragons and wyverns
  fight in pairs in both shots; a dragon chases a wyvern. Catapults are our addition, not checked in the books.
- **Not tested:** 4K time and memory of this version.
- **Preview `rough_cut_v007`** (26 December 2026, outside GitHub): 386 frames, 16.1 s, 25 % size, 8 samples. Checked: every
  frame exists and no jumps between pictures. Seen: the leap is very dark for about a second (take-off frames 112-124).
  The sound is a placeholder made by a script (`war_events.py`, `battle_sound.py`): rain, thunder, explosions, fire, wingbeats.

**After the director watched `rough_cut_v007` (26 December 2026):** *"there are too many dragons and wyverns now"*, and yes to
brightening the leap. Take-off: six followers instead of twenty, three passing wyverns instead of nine, two fighting pairs in the
valley instead of five. Attack: six followers, two fighting pairs, no chase; the red dragon that slams a wyvern stays. In both,
three wyverns attack the college and one circles; all its towers still burn. The leap has extra cool light (`LGT_leap*`), most
of it on Tairn only. Shapes, colours and camera are unchanged. **Preview `rough_cut_v008`** made and sent, awaiting review: 386 frames,
16.1 s, no jumps. Seen: in the ridge view one distant wyvern hovers right behind Tairn's neck and can look as if it sat on him.

**After `rough_cut_v008` (26 December 2026):** *"Still too many"*. Flying besides Tairn, now: attack 8 (his four followers, the
red dragon with its prey, two wyverns at the college), take-off 11 (four followers, two fighting pairs, one passing wyvern, two at the
college). The wyvern behind Tairn's neck is gone. No chase and no fighting pairs in the attack. *Number approved by the director from
stills, 26 December 2026.* **Preview `rough_cut_v009`** made and sent, awaiting review: 386 frames, 16.1 s, no jumps.

**Locked by the director after `rough_cut_v009` (26 December 2026):** *"I approve both shots in terms of composition, content and the
number of dragons and wyverns. Please keep these decisions locked."* Edit, timing (386 frames), dragon count, camera movements and
visual direction must not change. Allowed before the final render: better flames, clean creases at chest and front legs, cinematic
sound. Then an updated preview and a full-quality time test. **No final render until the director has reviewed the updated version.**

**Refinements after the lock (26 December 2026), preview being made:**

- *Flames:* all burning fires, explosions and fire streams now play our own fire simulation (Mantaflow in Blender:
  `fire_simulation.py`, `fire_projection.py`, `fire_atlas.py`; pictures in `assets/effects/fire/`). Same places, times and sizes.
- *Tairn's chest and legs* (`tairn_takeoff_v003`, `tairn_flight_v003`; v002 unchanged): spikes, claws and horns have closed roots
  (the black marks were hollow ends); chest, elbows, wrists, knees and ankles bend softly. The hollow where each shoulder meets the chest is
  filled (no light reached it), and the small spikes on the front of chest and shoulders are left out, as they pointed at the camera.
  Overall shape, head, neck and back spikes, wings, scars and colours unchanged.
- *Sound* (`sound_design.py`): rain, thunder, crowd, steel, crossbows, catapults, layered explosions, Tairn's breath, growl, roar,
  wings and fire, the red dragon, wyverns, valley echo, dark ground tone. Everything is synthesised; no recordings, no outside material.
- *Check of the lock:* camera, lens, timing and the place and pose of every object were compared between the approved scenes (v002)
  and the new ones (`war_sh02_take_v003`, `war_sh03_fire_v003`) at 9 and 7 moments: no differences except flames and skin.

**After the director's first look at the refined preview (26 December 2026):** "The legs look extremely stiff during takeoff"; the sound is
dull and needs more dragon roars. Changed, everything else compared and identical (camera, timing, blasts, all other objects):

- *Legs in the leap* (`limber_legs` in `build_war.py`): feet roll off over the toes; elbows, wrists and knees fold; paws hang and swing late;
  left and right are not alike. His mouth opens for the roar.
- *Sound:* brighter (more above 1.5 kHz), sharper blows, and ten new roars from Tairn, his followers and dragons in the fight, besides
  the rebuilt roars of the leap, the red dragon and the last picture. Not yet approved.

**After preview `rough_cut_v011`:** "Make the legs hang more, no bent knees and add sound for the fire Tairn spills". The legs now hang long
from the push-off on, knees almost straight, and swing like pendulums (thigh, shin, paw one after the other). Tairn's fire has its own sound
layer: it catches with a blow, roars and crackles in surges, and flaps out. Not yet approved.

**Back again:** the director liked the legs better before. The legs of preview `rough_cut_v011` (folded, loose paws) are restored, in script
and scene; the new sound of Tairn's fire stays.

**After preview `rough_cut_v012`:** "This doesn't sound like fire." Tairn's fire and the fires on the field are rebuilt: many bands of noise that
surge without any beat, billows that open and close, random crackles; warm instead of hissing. Preview `rough_cut_v013`. Not yet approved.

**After preview `rough_cut_v013`:** the fire sound is "okay". The roars were "too much like a mix of snarling and purring": rebuilt as one
open-throated bellow without rattle (`roar` in `sound_design.py`); the low growls on the ridge and before the fire are deep breaths now.
Preview `rough_cut_v014`, with three voices to choose from (A as in the preview, B deeper, C higher and more piercing). Not yet approved.

**After preview `rough_cut_v014`:** voice B (deeper) is best, "but sounds too much like a car". The even tone and the hum are gone: the roar is
now three voices whose pitch leaps, breaks and trembles, with breath torn through them. Preview `rough_cut_v015` uses B1 (deep); B2 is the
same voice with more scream. Not yet approved.

**Roars settled:** the director finds B1 and B2 both fine; B1 stays, as in preview `rough_cut_v015`. The fire sound was called "okay" before.
The final render still needs the director's explicit go-ahead, after the full-quality time test.
(Given later, see below.)

**After the first 4K test pictures:** the director approved fixing the white diamond sparks and asked for more depth and detail in the sky,
"maybe some clouds. But not distracting." Done in `build_war.py`. The director on the new sky: "Looks good to me", no new preview needed:
- `deep_sky`: cloud banks, a torn storm ceiling and thin mist at the horizon. Only the camera sees it; the approved light is unchanged.
- `open_mountain`: the grey painted mountain that filled the sky behind Basgiath dissolves into cloud. The college keeps every pixel.
- `richer_sheet`: finer, darker clouds behind Tairn on the ridge.
- Sparks are small torn embers; the stones of the catapults are burning rocks (the largest "diamond" was one of these).
Lock check against the version before, at 16 moments of both shots: only the sparks differ. Camera, dragons, wyverns, soldiers and timing are identical.

**Full-quality time test (4K, 24 samples, cloud computer with 4 processor cores, current version of both shots).** Minutes per picture:

| Shot | Pictures measured (scene frame) | Memory | Calculated |
|---|---|---|---|
| 1. Take-off, 191 pictures | 110: 8.6 (9.9 with the old sky), 265: 7.9 (old sky) | 3.9 GB | about 26 hours |
| 2. Attack, 195 pictures | 125: 10.9 (11.0 with the old sky), 40: 8.2 (old sky) | 3.8 GB | about 31 hours |

Together about 57 hours for 386 pictures, calculated from four pictures, not a measurement of the film. The new sky costs no extra time.
Attack frame 180 took 17.0 minutes, but other work ran at the same time; if such frames are really slower, the total can reach about 70 hours.

**Final render: approved by the director ("Yes, start the final render") and started on the cloud computer.** 4K, 24 samples, 386 pictures, written to
`renders/final/` (not in the repository). First 12 pictures of each shot, to check that the new clouds move calmly, then the rest.
Not finished until all pictures are checked and joined with the sound.

**Final render: finished 30 December 2026, 04:33 UTC.** All 386 pictures exist (191 + 195), with no failed or repeated pictures.
Joined with the approved sound of preview v015: 16.08 seconds, 24 fps, picture cut to 2.39:1 without black bars.

| File in `renders/final/` (not in the repository) | Picture | Size |
|---|---|---|
| `fourth_wing_the_gathering_4k.mp4` | 3840 x 1606 | 151 MB |
| `fourth_wing_the_gathering_1080p.mp4` | 1920 x 804 | 47 MB |

Checked: number of pictures, brightness of every picture against preview v015, and a selection of pictures by eye.
From about picture 350 the film is brighter than v015 (at most 16 of 255), because the new, approved clouds are lighter high up in the sky.
Not judged: how the sound comes across, since it can only be measured here. **The director has not yet approved the finished film.**
Open: a safe place for the pictures and the film; the cloud computer does not keep them.

**Sound reworked (director, 30 December 2026):** *"Can we work on the sound again? Especially the roaring and perhaps some background? You may use some
license free sounds/music from the internet."* The roars are now layered from real animals (lion, tiger, bear, elephant), slowed down so the
animals sound far larger. New behind them: charging warriors, blades, two war horns and music whose big entry falls on the cut to the attack.
Two versions sent: A dark with choir, B fast with strings. Sources: [`sound-sources.md`](sound-sources.md). **Not yet approved.** The picture is unchanged.

**Director's choice:** *"B. But from 0:4 the lightning strike and pushing off is too loud. The lightning also doesn't sound realistic."* All thunder is now
recorded, not computer-made. From the strike to shortly before the cut the sound is clearly quieter. **New version not yet approved.**

**Director:** *"Great. Now make all sounds that are not music, lightning or roasting 40% quieter"* (read as "roaring"). Rain, crowd, weapons, horns, wings,
breath, fires, Tairn's fire, explosions and the deep ground tone are at 60 % of their earlier level; music, thunder, roars and wyvern screams are unchanged.
Films with this sound: `renders/final/fourth_wing_the_gathering_4k_v2.mp4` and `_1080p_v2.mp4`. **This level is not yet approved.**

**Film approved.** Asked "Do you approve this as the finished film?", the director answered *"Yes."* on 30 December 2026. This covers the picture,
the sound with everything except music, lightning and roars 40 % quieter, and the length of 16.08 seconds. The finished film is
`fourth_wing_the_gathering_4k_v2.mp4` (and `_1080p_v2.mp4`). Notes further up that say "not yet approved" describe the moment they were written.

**Still open after the approval:** a backup place for the film and the 386 original pictures (B7), and permission before any public release (B8).

**Fact sheet and making-of (30 December 2026):** at the director's request, in [`docs/fact-sheet/`](../fact-sheet/README.md).
The making-of (68 seconds) is stored there as a small 720p copy, the only video in the repository. It was put together from saved previews, model
and scene files and the real finishing times of the 386 pictures. No scene or model file was changed for it.
