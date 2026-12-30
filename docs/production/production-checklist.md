# FOURTH WING — THE GATHERING
## Production Checklist · v1.0

> **Finished. The director approved the film on 30 December 2026:** two shots, 16.08 seconds, 24 fps, 2.39:1, 4K, with sound.
> The final shots are **1. Take-off** (`war_sh02_take_v003.blend`, 191 pictures) and **2. Attack on Basgiath**
> (`war_sh03_fire_v003.blend`, 195 pictures). The gathering shot was dropped by the director on 26 December 2026.
> Open: B7 (backup) and B8 (permission before a public release). The older scope notes below are kept as a record.

Based on the director's planning document. Status checked against the repository on
30 December 2026. Assets: [`asset-inventory.md`](asset-inventory.md).
Plan for both shots: [`production-plan.md`](production-plan.md). SHOT 02 design:
[`shot-02-breakdown.md`](shot-02-breakdown.md).

**Status key**
- [ ] Not started
- [~] In progress, or a draft exists that the director has not approved
- [x] Complete: the result exists **and** the director approved it
- [!] Blocked / needs decision

**New order (director, 25 December 2026):** (1) gathering with Basgiath behind, (2) head raise and take-off, turning over his
shoulder, (3) overhead flight. Rain, one lightning strike, no dragons in shot 1, and
the others fly in formation behind Tairn. Rough test only; see section 13 of the production plan. The list below
uses the earlier shot numbers.

**Scope (director, 25 December 2026):** a film of about 10–20 seconds with at least two distinct shots.
- **SHOT 01 — THE REVEAL** (`sh010`): Tairn on the ridge. In development.
- **SHOT 02 — THE GATHERING:** Tairn flying above soldiers, riders and dragons. Grey layout.
- **SHOT 03 — over his shoulder:** looking down at the ranks. Composition approved; test still only.
- **Length:** aim for about 18 seconds (6 + 8 + 4).

Overall framing and direction of all three shots are approved. **Details stay provisional until approved.**
Unless a line names SHOT 02, its status describes SHOT 01.

---

### BLOCKERS: WHERE THEY STAND NOW

| ID | Blocker | Status on 30 December 2026 |
| --- | --- | --- |
| B1 | Version of the film | Cleared: both shots locked by the director on 26 December 2026 |
| B2 | Tairn model | Cleared: part of the approved film |
| B3 | Tairn rig | Cleared: 50 bones, stands, leaps and flies in the approved film |
| B4 | Tairn animation | Cleared: part of the approved film |
| B5 | Way to render the final | Cleared: rendered at 4K on the cloud computer |
| B6 | Blender versions differ | No longer holds anything up: all work was done in 5.2.6. The laptop version was never tested with the final files |
| B7 | Backup location | **Open.** Film and original pictures are not in GitHub |
| B8 | Permission for a public release | **Open.** Ask the author or publisher first |
| B9 | Crowd and other dragons | Cleared: part of the approved film |

### BLOCKERS AS RECORDED ON 25-26 DECEMBER 2026 (kept as a record)

| ID | Blocker | Holds up | Needed to clear it |
| --- | --- | --- | --- |
| B1 | **New three-shot version not approved.** Wings are chosen (A, 90 m); a rough cut of the new order exists | All shots | Now a battle (director, 26 December 2026): director reviews the war rough cut |
| B2 | **Tairn model not fully approved.** The head shape is approved (`v002`, 25 December 2026); the rest of his look is not. Too simple for close-ups | B3, B4, final dragon shot | Director approves the rest of the look, or lists changes. The shotlist must show how close the camera gets |
| B3 | **Tairn rig unproven.** The draft has 42 bones and has only been used for one standing pose | B4 | Shotlist states what he must do. **SHOT 02 needs flight.** Open wings hold in three positions and in a draft wingbeat (25 December 2026) |
| B4 | **Tairn animation not approved.** A draft exists: breathing, slow head raise, one wing settling | Both shots | Director reviews the SHOT 01 preview. The SHOT 02 flight exists as a grey draft |
| B5 | **No confirmed way to render the final.** 4K is provisional; the laptop did not complete its render tests. One SHOT 01 frame at 4K: 4 min 19 s, 3.7 GB. **SHOT 02 unknown** | Phase 5 | A SHOT 02 test frame, both shots evaluated together, then the director chooses where to render |
| B6 | **Blender versions differ.** Approved: 5.2 LTS. Laptop: 5.3.1. The shot has never been opened on the laptop | Work on the laptop | Director decides on installing 5.2.6; then a test |
| B7 | **No backup location chosen.** Previews and stills are not in GitHub | Safe archiving | Director chooses the devices or service |
| B8 | **No permission or published fan-film policy found** | Public release only | Ask the author or publisher before release |
| B9 | **Crowd and other dragons: look approved 26 December 2026; 4K test shows faults** (`crowd_v002`, `others_v001`) | All shots | Fix the faults listed in plan section 13 |

### DEPENDENCIES

```text
Shotlist (B1) ──> Tairn model (B2) ──> rig (B3) ──> animation (B4) ──┐
      ├─────────> environment, light and camera, final version ──────┤
      └─────────> asset inventory, final version                     v
Render decision (B5) ─────────────────────────────────> Final render ──> edit, sound, grade
```

SHOT 02 has its own chain: see section 6 of the production plan.

**Critical dependency:** Tairn's model and animation must be resolved before committing to the
final dragon shot. Changing the model's proportions means checking rig and animation again.

---

*Ticked lines are closed by the approval of the finished film on 30 December 2026. Texts after "Noted during production" are the
older notes, kept as they were.*

### PHASE 1 — PRE-PRODUCTION
- [x] Finalise the shotlist (10–20 seconds, at least two shots). *Noted during production: Two shots defined by the director;
  details open: B1.*
- [x] Agree on the visual direction for each shot. *Noted during production: Misty-ridge look approved for a first shot
  (`reference-notes.md`). SHOT 01 with
  moving storm clouds approved on 25 December 2026. SHOT 02: vision set by the director; composition
  waiting for approval.*
- [x] Define camera framing, movement and duration. *Noted during production: Provisional draft in `sh010`; depends on B1.*
- [x] Define the intended emotional impact of each shot. *Noted during production: SHOT 02: scale, size and power. SHOT 01: a
  dramatic reveal; not detailed further.*
- [x] Create a technical breakdown for every shot. *Noted during production: SHOT 02 breakdown v0.1 written, not approved.*
- [x] Identify shared assets between shots. *Noted during production: First list in the production plan, section 3.*

### PHASE 2 — ASSET PLANNING
- [x] Create a complete asset inventory. *Noted during production: v0.1 exists; complete only after B1.*
- [x] Identify which assets can be created procedurally in Blender. *Noted during production: First list in the inventory.*
- [x] Identify which assets require external models or resources. *Noted during production: None used so far. Sound and
  music are open.*
- [x] Investigate a feasible way to obtain a Tairn model. *Noted during production: A scripted draft shows one route
  without cost or external assets; not yet accepted as the solution: B2.*
- [x] Establish how the dragon can be animated. *Noted during production: Draft rig and movement exist: B3, B4.*
- [x] Confirm licensing and permitted use of any external assets. *30 December: only sound recordings are external, all CC0; see
  [`sound-sources.md`](sound-sources.md). Before: Nothing to confirm yet: no
  external 3D assets, textures or sounds are in the repository.*

### PHASE 3 — VISUAL DEVELOPMENT
- [x] Create a basic mountain environment. *`sh010_layout_v001.blend`; the director reviewed the
  preview on 25 December 2026 and chose to keep it as it is.*
- [x] Establish layered mountain silhouettes. *Same file and review.*
- [x] Create atmospheric mist. *Same file and review.*
- [x] Set up backlighting and rim lighting. *Noted during production: The sun is part of the reviewed ridge. The rim lights
  on Tairn are a draft.*
- [x] Establish the camera and composition. *Noted during production: Draft; provisional until B1.*
- [x] Render low-resolution lighting tests. *Noted during production: Stills and previews exist outside GitHub; more will
  follow the shotlist.*
- [x] Approve the environment's visual direction. *SHOT 01: atmosphere, mountains, lighting and moving
  clouds approved by the director on 25 December 2026. SHOT 02 not included.*

### PHASE 4 — SCENE PRODUCTION
- [x] Create and organise the Blender project. *Noted during production: Folders, naming, Git LFS and linked files are in
  place; final shot files depend on B1.*
- [x] Import or create approved assets. *Noted during production: Drafts only; no dragon asset is approved.*
- [x] Position the dragon in the environment. *Noted during production: Draft.*
- [x] Set up materials and lighting. *Noted during production: Draft.*
- [x] Animate the required movements. *Noted during production: Draft exists; required movements depend on B1-B4.*
- [x] Set up final camera movements. *Noted during production: Only a draft slow push-in exists.*
- [x] Render preview frames. *Noted during production: SHOT 01 previews v004 (calm sky) and v005 (moving clouds) rendered at 960 x 540 and reviewed;
  v005 preferred. SHOT 02: grey layout preview only.*
- [x] Review and adjust the shots. *15 rough cuts, `rough_cut_v001` to `v015`.*

### PHASE 5 — FINAL RENDERING
- [x] Test render settings. *Noted during production: SHOT 01: 1080p stills and one 4K frame. SHOT 02: nothing tested.*
- [x] Confirm resolution and aspect ratio. *Noted during production: 2.39:1 inside 16:9, 24 fps, Cycles and AgX approved.
  3840 x 2160 approved but provisional: B5.*
- [x] Render final image sequences. *Rendered at 4K, 386 pictures, finished 30 December 2026 after the director's go-ahead. Approved by the director the same day.*
- [x] Check for rendering errors and visual inconsistencies. *Checked, no faults found; see the end of the production plan. Approved.*
- [x] Export final video clips. *4K and 1080p film with sound exported 30 December 2026. Approved: the `_v2` files.*

### PHASE 6 — POST-PRODUCTION
- [x] Edit the clips together. *30 December: joined with FFmpeg, cut on picture 191. Before: DaVinci Resolve may not run well on the laptop's 8 GB; Blender's
  own editor is the fallback for a rough cut.*
- [x] Add sound design and atmospheric audio. *`sound_design.py` and CC0 recordings.*
- [x] Add music. *"Determined Pursuit", CC0, chosen by the director.*
- [x] Apply final colour grading. *No separate grade: the look comes from light and AgX in Blender, approved as part of the film.*
- [x] Review pacing and transitions. *One hard cut; timing locked by the director on 26 December 2026.*
- [x] Export the finished film. *Done.*
- [!] Archive the finished film. *Archive location: B7. Public release: B8.*

---

### PROJECT RULES
- Keep the scope to about 10–20 seconds and two strong shots; do not simplify the gathering away.
- Preserve the approved book-based dragon designs.
- Use Dune exclusively as a cinematography reference.
- Prioritise visual quality over technical complexity.
- Use low-resolution previews wherever possible.
- Keep large renders, caches and video exports outside GitHub.
- Do not modify `main` without explicit approval.

---

### EXISTING DECISIONS THIS CHECKLIST FOLLOWS

| Topic | Source in `documentation/` |
| --- | --- |
| Picture settings, naming, storage and backup | `04_blender_technical_spec.md` |
| Laptop findings and limits | `08_laptop_results_analysis.md` |
| Dragon appearance and canon | `dragon-design-bible.md`, `dragon-canon-audit.md` |
| Tairn in the draft shot | `09_tairn_model_brief.md` |

### OLDER TEXT THAT NO LONGER MATCHES

**30 December 2026:** at the director's request, `README.md` is rewritten and the older documents carry a note at the top. Their text is
unchanged. The list below is kept as a record.

1. `README.md` says there are no scenes, assets or scripts. There are now drafts of each.
2. `05_production_plan.md` says Claude will not create the book's dragons and that who makes them is
   open. A Tairn draft was later built at the director's request.
3. `05_production_plan.md` plans several creatures and flight tests. The scope is now two
   shots; see `production-plan.md`. A flight test is needed again, for SHOT 02.
4. `06_low_spec_pipeline.md` is still marked as awaiting approval.
