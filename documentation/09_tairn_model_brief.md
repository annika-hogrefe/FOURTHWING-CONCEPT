# Tairn: model brief for shot sh010

> **Status, 30 December 2026: the film is finished and approved.** Tairn was built inside this project; no outside artist was needed.

**Project:** *Fourth Wing: The Gathering*, an unofficial, non-commercial fan film based on Rebecca
Yarros's books. **Needed:** one dragon, posed for one 8-second backlit shot.
**Send with this brief:** the two sh010 stills, the preview video and `sh010_layout_v001.blend`.

Full design: `dragon-design-bible.md`. Page references: `dragon-canon-audit.md`.

## 1. The character

Tairn is an old, intelligent and very powerful black dragon. He should feel like a real, heavy
animal: calm and in command, never a snarling monster.

| From the books: must be right | Our artistic choices |
| --- | --- |
| Black, with thick, overlapping scales | Massive, muscular body and powerful chest |
| Pointed spikes along most of the neck, like a mane | Broad head and strong jaw |
| Thick ridges of scale where neck meets shoulders | Slow, controlled movement |
| Spikes along the back; smooth seat in front of the wings | Subtle roughness changes between scales |
| Morningstar tail: heavy, with long, sharp spikes | |
| Enormous wings, at least one visibly scarred | |
| Large forelegs, claws and teeth; golden eyes | |

**Not described in the books:** horn shape, face shape and exact proportions. Send a sketch for
approval before modelling them.

**Avoid:** metallic or glossy skin, grey highlights, glowing eyes, decorative armour, and any
design copied from another film, game or artist.

## 2. Size: enlarged at the director's request, 25 December 2026

**About 18 metres (60 feet) to the top of the head, a little more to the wing claws.** The first
version was 12 m. The books give no
height for Tairn. *Fourth Wing* ch. 12, p. 194 says the dragons lined up there average 25 feet
(7.6 m), and Tairn is the second-largest on the Continent. The figure of 18 m is our choice.

In this shot he fills most of the space between the ridge and the top of the frame.

**Look requested by the director:** heavy, muscular body, thick arched neck with the head held low, short
snout, small spikes over neck, shoulders, legs and tail, crown of horns, cheek spines, hooked wing
claws, large talons and broad leathery wings. Fan art supplied by the director was used for these
general qualities only; no artist's design is copied. The model is built by
`blender/scripts/build_tairn.py`.

**Head: approved 25 December 2026** (`tairn_model_v002.blend`). Broad, angular skull about 5 m wide,
blunt wedge-shaped muzzle, heavy jaw and brow, deep-set golden eyes, overlapping scales and
swept-back horns. Horns and face shape are artistic choices.

## 3. The shot

- **Place:** standing on the crest at the marker `CH_subject_place`, about 110 m from the camera.
  The nearly level ground is roughly 20 m wide and 16 m deep.
- **Pose:** three-quarter view towards the camera, head to the **left** of frame. Wings half open
  and clearly readable. The tail follows the slope to the right, with the spikes against the mist.
- **Frame limit:** the body and tail must stay within 28 m to the right of the marker.
- **Light:** the sun is behind him, under a storm sky. Soft sky light shows the scales; a thin warm
  edge follows his outline.

**The outline matters most.** Head, neck spikes, wings and tail must each be readable
in solid black. Test this first.

| Needs real detail | Can be simple |
| --- | --- |
| Outline of head, jaw, neck spikes and back | Far side of the body, belly, soles of the feet |
| Camera-side face, neck, shoulder and foreleg | Inside of the mouth |
| Upper edges of the wings; tail spikes | Folded inner wing surfaces |
| Scale relief along the lit edges | Fine skin detail, invisible at this distance |

## 4. Movement: approved 25 December 2026

He stands still and breathes. At about 2 seconds he **slowly raises his head and turns it slightly
towards the camera**, then holds, neck arched and looking down over the ridge. One wing settles a little as he stops. The feet never move.

## 5. Technical needs

| Item | Requirement |
| --- | --- |
| Software | Blender 5.2 LTS; free tools only |
| Scale | Real size in metres; feet on the ground at the origin; facing -Y; scale applied |
| File | `assets/dragons/tairn/tairn_model_v002.blend`, one top collection named `CH_tairn` |
| Final version | 80k-200k faces; less is fine if the outline holds |
| Laptop version | 2k-3k faces, 5k at most, no textures, 40-60 bones |
| Skeleton | Same bones and names in both versions |
| Bones needed | Spine, neck, head, jaw, eyes, chest for breathing, legs, folded wings, tail |
| Materials | Blender's Principled shader; textures up to 4K, only where visible |
| Not needed | Flight, walking, facial expressions, cloth or muscle simulation |

All work must be original or licensed for this use. List the source and licence of anything not
made from scratch. No paid assets.

## 6. Steps and approvals

1. **Outline:** two or three solid black side views, plus a head sketch. *Approval.*
2. **Rough model** placed in the shot, with one test still. *Approval.*
3. **Detailed model** of the visible side, then materials. *Approval.*
4. **Skeleton and laptop version**, with one pose tested on both. *Approval.*
5. **Movement**, checked as a small preview video, then the final render.

## Ready when

- [ ] He is recognisable as Tairn from the black outline alone.
- [ ] Every "must be right" item is present.
- [ ] He reads as black, not grey, in the lit scene.
- [ ] Feet and claws sit on the rock without floating.
- [ ] The file opens in Blender 5.2, and the laptop version is usable on the project laptop.

## Open decisions for the director

1. Which wing carries the visible scars? The camera-facing one would show them best.
2. Who makes the model, how they will be credited, and what each side may do with it.
