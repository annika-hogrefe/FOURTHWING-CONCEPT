# Rigging and animation requirements

> **Status, 30 December 2026: the film is finished and approved.** These were early proposals. The film uses one rig level with 50 bones for Tairn.

General requirements for a large four-legged winged creature. These are
proposals based on common practice, not researched canon.

## Rig levels

| Level | Use | Contents |
| --- | --- | --- |
| Hero | Close-ups and performance | Full controls, face, folding wings, correctives |
| Mid | Medium and wide shots | Body, wings, jaw, eyelids; simplified deformation |
| Crowd | Distant background | Few bones, baked action loops |

Proportions must be final before rigging starts.

## Hero rig

| Area | Requirement |
| --- | --- |
| Root | World, root and centre-of-mass controls |
| Spine | Spline or stretch chain with separate chest and hip control |
| Neck | FK/IK switch; head can hold world orientation |
| Head | Jaw, tongue, eyelids, brows, nostrils, lips; aim control for eyes with pupil size |
| Legs | IK/FK switch with matching; foot roll; toe and claw controls; ground contact |
| Shoulders | Shoulder blade slides separately from the wing root |
| Wings | Shoulder, elbow, wrist and finger chains; one fold control plus per-finger offsets |
| Membrane | Follows the fingers without tearing; tension when open, slack when folded |
| Tail | FK with optional IK and follow-through; rigid tip |
| Breathing | Separate chest, belly and throat controls |
| Correctives | Shape keys at shoulders, hips, elbows, neck and wing roots |

## Wings are the main risk

Wing and foreleg share the shoulder area, and a folded wing must rest against
the body without intersecting. Test one wing before building the full rig:

1. Fully open, half open, folded.
2. Downstroke and upstroke.
3. Folded while the foreleg steps forward.

Start the membrane with bones and shape keys. Add cloth simulation only for
shots that need it, and always cache it.

## Rigify

Rigify can generate the body from a four-legged metarig. Wings, membrane and
some facial controls will need custom bones. Blender 5.2.6 includes a basic
quadruped, cat, horse, wolf, bird and shark, but no dragon.

## Animation

| Topic | Requirement |
| --- | --- |
| Scale | Slow accelerations, long settles, overlap through neck, wings and tail |
| Weight | Feet stay locked; body moves over the supporting legs |
| Idles | Breathing, blinks, head turns, tail shifts, wing adjustments |
| Actions | Walk, turn, land, take off, fold and unfold wings, look, roar |
| Crowd | Varied start frames, speeds and scale, so loops do not match |

## Tests before a rig is approved

- [ ] Extreme poses show no collapse at shoulders, hips or neck
- [ ] Wing folds and opens without intersections
- [ ] Feet stay planted while the body moves
- [ ] IK/FK switching does not jump
- [ ] Works when linked into a scene and animated through an override
- [ ] Playback speed is acceptable on the project computer
