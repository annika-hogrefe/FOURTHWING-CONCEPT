# FOURTH WING — THE GATHERING

An unofficial, non-commercial fan film made in Blender, set in the universe of Rebecca Yarros's published
*Fourth Wing* books. It is not affiliated with or endorsed by the author or publisher. The battle shown is this
project's own idea, not an event from the books.

**Status: finished.** The project owner approved the film on 30 December 2026.

![Tairn above the battle at Basgiath](docs/fact-sheet/images/film_attack.jpg)

| The film | |
| --- | --- |
| Shot 1, take-off | Tairn leaps from the ridge as lightning strikes; the camera follows him over his shoulder to the burning college |
| Shot 2, attack | He flies over the battlefield towards the camera and breathes fire |
| Length | 16.08 seconds, 386 pictures, 24 per second |
| Picture | 4K, 2.39:1, rendered with Cycles in Blender 5.2.6 |
| Sound | Own mix with CC0 recordings and music |

**[Fact sheet with behind-the-scenes pictures](docs/fact-sheet/README.md)**

The film files are too large for this repository and are kept outside it, see "What is not here".

## Where to find things

| Folder | Contents |
| --- | --- |
| `docs/fact-sheet` | Fact sheet (PDF and web page) and behind-the-scenes pictures |
| `docs/production` | Production log, checklist, asset inventory, sound sources |
| `documentation` | Canon research, Dragon Design Bible, technical specification, laptop tests |
| `concept/references` | Notes on the camera and light references; the reference pictures are not uploaded |
| `assets/dragons/tairn` | Tairn. In the film: `tairn_takeoff_v003`, `tairn_flight_v003` |
| `assets/dragons/others` | The blue, green, red and orange dragon. In the film: `others_v002` |
| `assets/dragons/wyverns` | The wyverns. In the film: `wyvern_v002` |
| `assets/humans/crowd` | Soldiers, riders and venin. In the film: `fighters_v001` |
| `assets/environment/basgiath` | Painted Basgiath War College, made by our own script |
| `assets/effects/fire` | Pictures from our own fire simulation |
| `blender/scenes` | All scenes. **In the film: `war_sh02_take_v003` and `war_sh03_fire_v003`** |
| `blender/scripts` | The Python scripts that build the models, scenes, fire and sound |

Files with lower version numbers are earlier steps, kept on purpose. These folders were planned at the start and hold
no work: `assets/dragons/sgaeyl`, `andarna`, `codagh` and `background_dragons`, `assets/textures`, `assets/audio`,
`blender/libraries`, `concept/moodboard` and `postproduction`. `renders` is where pictures and films are written; its content stays
outside GitHub.

## Open and render it

Needs Blender 5.2 LTS and Git LFS (for the `.blend` files). Render one shot in full quality:

```bash
blender -b blender/scenes/war_sh03_fire_v003.blend --python blender/scripts/render_war.py -- fire renders/final/fire 100 24 1 195
```

The take-off is `war_sh02_take_v003.blend` with `take` and pictures 1 to 191. A preview in a quarter of the size: `25 16` instead of
`100 24`. On 4 processor cores without a graphics card, one full picture took 7 to 25 minutes.

Sound (needs Python with NumPy, and FFmpeg):

```bash
python3 blender/scripts/sound_design.py FOLDER RECORDINGS pursuit
```

`FOLDER` must first hold the two event lists that `war_events.py` writes; how to do that is explained at the top of both scripts.

The recordings and where to get them: [`sound-sources.md`](docs/production/sound-sources.md).

## What is not here

- The finished film and its 386 original pictures (about 11 GB). **A permanent backup place has not been chosen yet.**
- Sound recordings, the books, and film reference pictures.
- Permission for a public release: ask the author or publisher first.
