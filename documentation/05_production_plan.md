# Production plan and pipeline

> **Status, 30 December 2026: the film is finished and approved.** The text below is an early plan, kept as it was.

Updated 25 December 2026.

> The current scope and order of work, two shots in 10-20 seconds, are in
> `docs/production/production-plan.md`. The text below is kept as it was.

## Production decision

There is no budget for purchased models, paid assets or external 3D artists. The project
uses free tools, procedural modelling and Blender Python.

## Who does what

The request was for Claude to model, rig and animate the dragons. **Claude will not create
Tairn, Sgaeyl, Andarna, Codagh or other characters from the books**, because they are
protected characters belonging to their author and publisher. No generic model will be
presented as one of them.

| Work | Done by |
| --- | --- |
| Models, rigs and animation of the book's dragons | **Open.** The director or a volunteer |
| Documentation, canon checks, scheduling | Claude |
| General tools: naming checks, file validation, render and backup scripts | Claude |
| Original dragons with their own names and designs | Claude, if the director wants them |

## Execution environment

Tested in the cloud session with a neutral jointed tube, not a dragon.

| Item | Result |
| --- | --- |
| Blender | 5.2.6 LTS, installed as the free `bpy` package from PyPI; needs Python 3.13 |
| Hardware | 4 CPU cores, 15 GB memory, no graphics card |
| Procedural mesh | Pass |
| Armature with automatic weights | Pass |
| Inverse kinematics | Pass |
| Looping keyframe animation | Pass |
| Procedural material | Partial: the nodes build without errors, but the bump pattern was not visible in the test render. Needs a retest |
| Save, link and library override | Pass |
| Rigify | Pass. Animal rigs: bird, cat, horse, shark, wolf, basic quadruped. No dragon |
| Cycles, 1920 x 1080, 64 samples | 20 seconds a frame |
| Cycles, 3840 x 2160, 64 samples | 87 seconds a frame |
| OpenEXR output | Pass |
| EEVEE | Works in software after installing free graphics libraries; slow. See `07_laptop_performance_test.md` |

**Rendering is the bottleneck.** One minute of film is 1,440 frames. At 87 seconds each that
is about 35 hours for a plain tube, and detailed creatures will take longer. The session is
also temporary. Final rendering needs a computer with a graphics card.

## Project computer

ASUS ZenBook Flip 15 UX562FAC: Core i5-10210U, 8 GB memory, integrated graphics. It cannot
render the final film or hold complex scenes. The proposed workflow uses light proxies on the
laptop and leaves final rendering to a stronger computer. See `06_low_spec_pipeline.md`.

## Feasibility of procedural creature modelling

| Task | Automation |
| --- | --- |
| Body volumes, limb and tail base shapes | Good |
| Scale patterns, colour variation, roughness | Good, through materials and Geometry Nodes |
| Skeleton, controls, IK/FK set-up | Good |
| Wing bones and membrane surface | Partial; folding needs manual correction |
| Skin weights | Partial; shoulders, hips and wing roots need manual work |
| Wingbeat cycles, timing offsets, crowd variation | Good as a base |
| Heads, faces, eyes and expression | Poor; needs sculpting by eye |
| Muscle definition and natural asymmetry | Poor; needs sculpting |
| Performance, weight and emotion | Poor; needs an animator |

Scripts alone can realistically reach a convincing blockout and good distant creatures. They
will not reach photorealistic close-ups. Those need manual sculpting and animation.

## Stages

Each stage needs approval before the next.

| Stage | Result | Test before approval |
| --- | --- | --- |
| 0. Environment | Tests above | Done |
| 1. Pipeline tools | Naming, validation and render scripts | Scripts run without errors on a clean file |
| 2. Prototype | One rough creature: body, limbs, wings, tail | Silhouette readable from four angles; clean mesh |
| 3. Rig | Skeleton, controls, one folding wing | Checklist in `03_rigging_animation_requirements.md` |
| 4. Flight test | One looping cycle | Loops cleanly; no intersections; weight reads |
| 5. Detail | Sculpting, scales, materials | Close-up at 1080p |
| 6. Remaining creatures | One at a time | Each repeats stages 2 to 5 |
| 7. Shots | Layout, animation, lighting, render, grade | Shot-by-shot review |

Stages 2 to 6 have nobody assigned yet if they are to be the book's dragons.

## Testing process

- Run every script in Blender 5.2.6 without its window, starting from an empty file.
- Check automatically: no loose or duplicate geometry, applied scale, every vertex weighted,
  first and last frames of a loop match, names follow the specification.
- Render small stills, 960 x 540 at low samples, for review by eye. A passing script does not
  prove that a creature looks right.
- Keep test output out of Git.

## Open decisions

1. Who creates the book's dragons, or whether the film uses original dragons.
2. A stronger computer or render farm for final rendering.
3. Film length and number of creatures on screen.
