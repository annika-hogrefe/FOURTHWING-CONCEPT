# FOURTH WING — THE GATHERING
## Production Checklist · v0.4

Based on the project owner's planning document. Status checked against the repository on
25 December 2026. Assets: [`asset-inventory.md`](asset-inventory.md).
Plan for both shots: [`production-plan.md`](production-plan.md). SHOT 02 design:
[`shot-02-breakdown.md`](shot-02-breakdown.md).

**Status key**
- [ ] Not started
- [~] In progress, or a draft exists that the owner has not approved
- [x] Complete: the result exists **and** the owner approved it
- [!] Blocked / needs decision

**New order (owner, 25 December 2026):** (1) gathering with Basgiath behind, (2) head raise and take-off, turning over his
shoulder, (3) overhead flight. Rain, one lightning strike, no dragons in shot 1, and
the others fly in formation behind Tairn. Rough test only; see section 13 of the production plan. The list below
uses the earlier shot numbers.

**Scope (owner, 25 December 2026):** a film of about 10–20 seconds with at least two distinct shots.
- **SHOT 01 — THE REVEAL** (`sh010`): Tairn on the ridge. In development.
- **SHOT 02 — THE GATHERING:** Tairn flying above soldiers, riders and dragons. Grey layout.
- **SHOT 03 — over his shoulder:** looking down at the ranks. Composition approved; test still only.
- **Length:** aim for about 18 seconds (6 + 8 + 4).

Overall framing and direction of all three shots are approved. **Details stay provisional until approved.**
Unless a line names SHOT 02, its status describes SHOT 01.

---

### CURRENT BLOCKERS

| ID | Blocker | Holds up | Needed to clear it |
| --- | --- | --- | --- |
| B1 | **New three-shot version not approved.** Wings are chosen (A, 90 m); a rough cut of the new order exists | All shots | Now a battle (owner, 26 December 2026): owner reviews the war rough cut |
| B2 | **Tairn model not fully approved.** The head shape is approved (`v002`, 25 December 2026); the rest of his look is not. Too simple for close-ups | B3, B4, final dragon shot | Owner approves the rest of the look, or lists changes. The shotlist must show how close the camera gets |
| B3 | **Tairn rig unproven.** The draft has 42 bones and has only been used for one standing pose | B4 | Shotlist states what he must do. **SHOT 02 needs flight.** Open wings hold in three positions and in a draft wingbeat (25 December 2026) |
| B4 | **Tairn animation not approved.** A draft exists: breathing, slow head raise, one wing settling | Both shots | Owner reviews the SHOT 01 preview. The SHOT 02 flight exists as a grey draft |
| B5 | **No confirmed way to render the final.** 4K is provisional; the laptop did not complete its render tests. One SHOT 01 frame at 4K: 4 min 19 s, 3.7 GB. **SHOT 02 unknown** | Phase 5 | A SHOT 02 test frame, both shots evaluated together, then the owner chooses where to render |
| B6 | **Blender versions differ.** Approved: 5.2 LTS. Laptop: 5.3.1. The shot has never been opened on the laptop | Work on the laptop | Owner decides on installing 5.2.6; then a test |
| B7 | **No backup location chosen.** Previews and stills are not in GitHub | Safe archiving | Owner chooses the devices or service |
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

### PHASE 1 — PRE-PRODUCTION
- [~] Finalise the shotlist (10–20 seconds, at least two shots). *Two shots defined by the owner;
  details open: B1.*
- [~] Agree on the visual direction for each shot. *Misty-ridge look approved for a first shot
  (`reference-notes.md`). SHOT 01 with
  moving storm clouds approved on 25 December 2026. SHOT 02: vision set by the owner; composition
  waiting for approval.*
- [~] Define camera framing, movement and duration. *Provisional draft in `sh010`; depends on B1.*
- [~] Define the intended emotional impact of each shot. *SHOT 02: scale, size and power. SHOT 01: a
  dramatic reveal; not detailed further.*
- [~] Create a technical breakdown for every shot. *SHOT 02 breakdown v0.1 written, not approved.*
- [~] Identify shared assets between shots. *First list in the production plan, section 3.*

### PHASE 2 — ASSET PLANNING
- [~] Create a complete asset inventory. *v0.1 exists; complete only after B1.*
- [~] Identify which assets can be created procedurally in Blender. *First list in the inventory.*
- [~] Identify which assets require external models or resources. *None used so far. Sound and
  music are open.*
- [!] Investigate a feasible way to obtain a Tairn model. *A scripted draft shows one route
  without cost or external assets; not yet accepted as the solution: B2.*
- [!] Establish how the dragon can be animated. *Draft rig and movement exist: B3, B4.*
- [ ] Confirm licensing and permitted use of any external assets. *Nothing to confirm yet: no
  external 3D assets, textures or sounds are in the repository.*

### PHASE 3 — VISUAL DEVELOPMENT
- [x] Create a basic mountain environment. *`sh010_layout_v001.blend`; the owner reviewed the
  preview on 25 December 2026 and chose to keep it as it is.*
- [x] Establish layered mountain silhouettes. *Same file and review.*
- [x] Create atmospheric mist. *Same file and review.*
- [~] Set up backlighting and rim lighting. *The sun is part of the reviewed ridge. The rim lights
  on Tairn are a draft.*
- [~] Establish the camera and composition. *Draft; provisional until B1.*
- [~] Render low-resolution lighting tests. *Stills and previews exist outside GitHub; more will
  follow the shotlist.*
- [x] Approve the environment's visual direction. *SHOT 01: atmosphere, mountains, lighting and moving
  clouds approved by the owner on 25 December 2026. SHOT 02 not included.*

### PHASE 4 — SCENE PRODUCTION
- [~] Create and organise the Blender project. *Folders, naming, Git LFS and linked files are in
  place; final shot files depend on B1.*
- [~] Import or create approved assets. *Drafts only; no dragon asset is approved.*
- [~] Position the dragon in the environment. *Draft.*
- [~] Set up materials and lighting. *Draft.*
- [!] Animate the required movements. *Draft exists; required movements depend on B1-B4.*
- [~] Set up final camera movements. *Only a draft slow push-in exists.*
- [~] Render preview frames. *SHOT 01 previews v004 (calm sky) and v005 (moving clouds) rendered at 960 x 540 and reviewed;
  v005 preferred. SHOT 02: grey layout preview only.*
- [ ] Review and adjust the shots.

### PHASE 5 — FINAL RENDERING
- [~] Test render settings. *SHOT 01: 1080p stills and one 4K frame. SHOT 02: nothing tested.*
- [!] Confirm resolution and aspect ratio. *2.39:1 inside 16:9, 24 fps, Cycles and AgX approved.
  3840 x 2160 approved but provisional: B5.*
- [~] Render final image sequences. *Rendered at 4K, 386 pictures, finished 30 December 2026 after the owner's go-ahead. Owner has not yet reviewed the finished film.*
- [~] Check for rendering errors and visual inconsistencies. *Checked, no faults found; see the end of the production plan. Owner review open.*
- [~] Export final video clips. *4K and 1080p film with sound exported 30 December 2026. Owner review open.*

### PHASE 6 — POST-PRODUCTION
- [ ] Edit the clips together. *DaVinci Resolve may not run well on the laptop's 8 GB; Blender's
  own editor is the fallback for a rough cut.*
- [ ] Add sound design and atmospheric audio.
- [ ] Add music.
- [ ] Apply final colour grading.
- [ ] Review pacing and transitions.
- [ ] Export and archive the finished film. *Archive location: B7. Public release: B8.*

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

Nothing was changed in these files. The owner decides whether to update them.

1. `README.md` says there are no scenes, assets or scripts. There are now drafts of each.
2. `05_production_plan.md` says Claude will not create the book's dragons and that their owner is
   open. A Tairn draft was later built at the owner's request.
3. `05_production_plan.md` plans several creatures and flight tests. The scope is now two
   shots; see `production-plan.md`. A flight test is needed again, for SHOT 02.
4. `06_low_spec_pipeline.md` is still marked as awaiting approval.
