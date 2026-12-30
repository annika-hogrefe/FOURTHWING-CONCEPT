# SHOT 02 — THE GATHERING
## Composition and Technical Breakdown · v0.1

> **Record of an earlier plan.** The director changed this shot to the battle over Basgiath on 26 December 2026. The finished film is
> described in [`production-plan.md`](production-plan.md).

25 December 2026. Working name `sh020`. Camera angle and vision are the
director's; composition approved for a grey layout. `sh020_layout_v001.blend` holds plain blocks and
simple markers only. No final asset has been built.

![Composition sketch](images/sh020_composition_sketch.png)

*Flat planning drawing with calculated perspective. It shows size and position only, not the design
of Tairn, the dragons or the people.*

## 1. The director's vision

- Camera slightly above and behind the assembled ranks.
- Rows of soldiers and riders in the foreground.
- Tairn flying above them with his wings fully extended.
- The gathering continuing into the distance.
- Strong contrast between small figures and an enormous dragon.
- Stormy atmosphere consistent with SHOT 01.

## 2. What happens *(8 seconds, 192 frames)*

| Time | Picture |
| --- | --- |
| 0–1 s | Silent ranks seen from behind. Far off, against the brightest part of the sky, a dragon. His soft shadow slips over the nearest rows |
| 1–3 s | One slow, heavy wingbeat. He comes towards us, slightly from the right. Mist thins around him |
| 3–7 s | Wings lock **fully extended** and he glides. He grows steadily; a few heads near the camera turn up |
| 7–8 s | Wings span almost half the picture. He holds the frame, still growing, and we cut before he leaves it |

He flies **towards** the camera because his growth shows his size, his head stays visible, and open
wings make their widest shape from the front.

## 3. Camera and framing

| Item | Proposal |
| --- | --- |
| Lens | 35 mm (SHOT 01 uses 50 mm); wider, so near rows look large and far rows tiny |
| Height | 4.2 m, rising slowly to 4.6 m: just above the heads |
| Horizon | About 36% up from the bottom; sky gets most of the picture |
| Movement | Only this slow rise. No shake, no pan |
| Focus | Everything from the middle ranks to Tairn sharp; the nearest row slightly soft |

| Tairn | Start | Middle | End |
| --- | --- | --- | --- |
| Distance | 330 m | 215 m | 120 m |
| Width in the picture (90 m wings: 26%, 40%, 68%) | 17% | 26% | 46% |

- Wingspan: **90 m, chosen by the director on 25 December 2026** (first plan: about 60 m); frame widths below are for 60 m. The books
  give no figure, so this is an artistic choice.
- Height above ground: 28 m falling to 24 m. Speed: about 26 m per second.

**Three sizes make the contrast:** a person (1.8 m), a gathered dragon (about 8 m), Tairn (60 m
across). The gathered dragons matter: without them, the eye cannot judge how big he is.

**The sketch already corrected three ideas**
1. A larger camera rise loses the foreground ranks. It must stay small.
2. Closer than about 100 m, Tairn leaves the top of the frame.
3. My earlier suggestion of 3,000–5,000 people is too few for this view: see below.

## 4. The crowd

| Layer | Distance | People in view | Built as |
| --- | --- | --- | --- |
| Near | 11–45 m | about 250 | 6–8 figures with cloaks and gear, seen from behind; a few small movements |
| Middle | 45–150 m | about 1,800 | 3–4 light figures, copied; no movement or tiny shifts |
| Far | 150–600 m | up to about 40,000 if completely filled | **Whole blocks of 160 people as one object, copied about 250 times**; fading into mist |

- Blocks of 10 rows by 16, with a 14 m way down the middle leading the eye to Tairn.
- The far number is a visual effect, not a claim about the story. Thicker mist lowers it without
  making the gathering look smaller.
- Beyond 150 m the ground rises gently, so the far ranks stay visible above the near ones.
- At 4K a person is about 336 pixels high at 20 m, 134 at 50 m, 45 at 150 m and 17 at 400 m.
- Clothing: riders in black nearest the camera, infantry in navy behind them (*Fourth Wing*, PDF
  pp. 31, 524). All shapes original; no insignia until checked in the books.

**Gathered dragons:** about 30 in view, 6.5–9 m tall, standing between the blocks from 75 m on.
3–4 body types with different tails, in red, green, brown, orange or blue. None black.

## 5. Tairn: what must change

| Part | Now | Needed |
| --- | --- | --- |
| Wings | Modelled half open; skin hangs in that shape | **Rebuilt open wing skin**, arm and finger bones stretched, folds only when bent |
| Wing root | Hidden behind the arm | Clean join of wing, shoulder and chest, seen from the front |
| Skeleton | 42 bones, standing | Same bones, plus tested wing angles: up, level, down |
| Legs | Standing | Tucked back in flight |
| Neck | Arched, head low | Stretched forward, head level |
| Head | Approved shape | Unchanged; seen from the front for the first time, so check it there |
| Underside | Simple plates | Probably enough: he is dark against the light |

The open-wing model would be a separate version, so SHOT 01 is not affected. His broad skull and heavy
muzzle stay the reference point for any later refinement of the head.

**Flight:** one wingbeat of about 2.5 seconds, then the glide. The body sinks and rises with the beat;
neck, tail and wing tips follow late. A long glide is calmer, suits the wish for extended wings and is
less risky than constant flapping.

## 6. Matching SHOT 01

| Element | Approach |
| --- | --- |
| Sky | Same moving storm-cloud method and colours; brightest area behind Tairn |
| Sun | Same low height (5.6°), in front of the camera, so everyone is backlit |
| Tairn's shadow | At this sun height it falls about 245–285 m **towards** the camera. It crosses the near ranks only in the first second, before he arrives |
| Mist | Flat sheets between the blocks, as in SHOT 01; no heavy volumes |
| Mountains | Same family of shapes, lower and farther away |
| Colour | Cool grey-blue, thin warm edges on helmets, shoulders and wings |

## 7. Render layers

| Layer | Content | Rendered |
| --- | --- | --- |
| 1 | Sky and mountains | Every frame, simple |
| 2 | Far blocks and mist | Every frame; may become a still if the camera rise allows it |
| 3 | Middle and near ranks, dragons | Every frame |
| 4 | Tairn | Every frame, with motion blur test |
| 5 | Tairn's shadow on the ranks | First second or two only |

Targets stay 24 fps, 2.39:1, 3840 x 2160, Cycles, AgX. **Render time and memory are unknown** and must
be measured. The SHOT 01 result does not apply.

## 8. Risks and tests, in this order

| # | Test | Passes if | If it fails |
| --- | --- | --- | --- |
| 1 | Grey layout: boxes for people, a plain marker for Tairn, 8-second preview. **Approved by the director** | Director likes framing, timing and sense of size | Change numbers; nothing is lost |
| 2 | Tairn's wings open in three positions, plain grey. **Tested 25 December 2026 on three shapes; director to choose** (production plan, section 11) | No tears, folds or gaps; strong shape from the front | Rework the skin; keep more glide |
| 3 | Flight preview. **Draft made 25 December 2026, with the grey crowd; awaiting review** | He looks heavy, not floating | Slower beat, longer glide |
| 4 | Crowd still at 4K, with time and memory | No visible repeats; memory fits the render computer | Lighter figures, more layers, denser mist |
| 5 | 24 frames of the crowd at final size | No shimmering in the ranks | More samples, softer distance |
| 6 | Combined frame beside a SHOT 01 frame | Both look like one film | Match light and colour |

**Biggest risks:** test 2, then 3, then 5.

## 9. Open decisions

1. ~~Does Violet ride Tairn?~~ **No**, decided by the director on 25 December 2026. Uniforms and details
   only need the general vibe of the books.
2. Do Sgaeyl, Andarna or Codagh appear recognisably? *Suggested: not in the first version.*
3. Riders nearest the camera and infantry behind, as drawn, or the reverse?
4. Same place and moment as SHOT 01? *Suggested: yes, minutes later in the valley below the ridge.*
