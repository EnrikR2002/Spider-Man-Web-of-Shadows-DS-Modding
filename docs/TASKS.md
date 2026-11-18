# Current work and handoff

Updated 2026-11-17 (America/Edmonton). Read AGENTS first. DEVELOPMENT owns
workflow, TECHNICAL engine contracts, CHANGES releases and ROADMAP design.

## Current objective

Implement Rundown, the first 2099 ground-combat slice in the
[Hunter build order](ROADMAP.md#implementation-guide). The player authorized
starting it while the v0.43.0 Relentless Pursuit trial remains open. Rundown
uses the existing Webbed Fury purchase and extends a landed Power Dash with
up to two grounded A follow-ups.

The private v0.44.0 candidate `build/rundown-final-3b26102a/Versioned.nds`
(`9c85be0e`) landed both follow-ups on the same light enemy. An earlier
candidate (`aad760e5`) also cleared its state through native R evade during
the linked sprint. On `9c85be0e`, the Conductor took both follow-ups with no
heavy stop marker. `build/rundown-final-25ae41f9/Versioned.nds` (`badc31ce`)
adds a bounded DTCM guard for native nested contact records. See
`reference/rundown.json` for evidence and limits.

Relentless Pursuit v0.43.0 matched its clean rebuild. All 843 strict tests and
20 recorded gameplay cases passed, including early/late buffering, Enhanced
cartwheel, Drill Kick and fresh Continue. Details, the separate second-target
results and review limits are in `reference/relentless_pursuit.json`.
Normal-rate footage: `work/pursuit-video/pursuit-early.mp4`.
Player feel and audio remain open.

**Engine map (2026-11-14, no game change).** `python tools/engine_map.py`
answers what an engine address, class, state, action, ability bit or
mod-changed site is. All 365 game classes, both state machines' tables, the
action list, the native ability bits and every native word the mod changed are
catalogued in `reference/engine_*.json`. Evidence and unknowns: TECHNICAL
"Engine map". Commands: DEVELOPMENT "Engine map lookups".

Freefall remains in the existing Ground Rebound purchase. Evidence and Luna's
separate review are in `reference/freefall.json`. The player verdict is open.

Separate Crane Row Blender request: the private Ballast study retains its rig,
texture and 266-quad budget. Luna's 8/10 covers Ballast stills and sampled
frames. Normal-speed motion, mixed audio and the other two enemies remain open.
Reproduce the study with
`python tools/crane_blender.py --out build/crane-models/reproduce/Versioned.nds`;
evidence and limitations are in `reference/crane_blender_research_20261105.json`.
The strict suite passed 810 tests across 109 isolated modules, with no skips.

The prior v0.40.0 Crane color/cargo changes received Terra's 8/10 overall
review; the player approved two short cargo sounds, with visual and gameplay
feedback still open.

Ballast uses a private direct-color material. Freight stages its container for
upper and right-ground approaches and uses two existing native floor anchors per
approach with native occupancy and crew callbacks. The burst can still be
blocked if both points are occupied. The remaining ranked ideas and player
feedback are in ROADMAP "Crane Row"; evidence is in TECHNICAL and
`reference/crane_visibility_research_20261029.json`.

Boarding (independent 275 XP Black row, event397/bit88): jump or heavy Web Yank
zip toward a supported boss; Y rakes, A tears and kicks off, R releases. Receipt:
`reference/boarding.json`. The player liked the preview motion; the Conductor
sound issue is deferred by request.

The prior Boarding review found no crash-level defect. Unfixed lower-severity
notes: `boarding.apply_rom` reads v0.37 metadata instead of chain reports; its asm
uses text anchors; unlisted MiniBoss states eject the rider; the effect hook has
unchecked caller registers; and its pin check is skipped when no pin exists.

## Published build

Stable `build/Spider-Man-WoS-modded.nds` is **v0.43.0**, SHA256
`032b1720b6a2fc857781045592d50d03ff6aacc92de827b6f3f2149834bf8fac`.
`tools/playtest.py build` installed the exact reviewed ROM from the clean
source. Boot and Options show v0.43.0. The v0.42.0 ROM, metadata and recipe
are preserved under `build/releases` and `build/version-0.42.0-final`.
The v0.43.0 ROM and recipe are retained under `build/version-0.43.0-final`.
The actual 634-byte DSV matched its validated checkpoint byte for byte.
Read the actual battery afresh before the next lab or release.

## Blockers and next exact action

Rundown next action: repeat the Conductor dash fixture from
`reference/rundown.json` on `build/rundown-final-25ae41f9/Versioned.nds`.
Observe the receiver kind, one linked stagger and native velocity
stopping. Then check light reactions, whiff/prop, ownership, interruption,
traversal and Pursuit, review motion and mixed audio, and compare a clean
composition against the final candidate before publication.

Hurt and death fixtures clear Pursuit. In the native room return, the token
clears on the new player's controller updates before any ground attack.
Native Web Yank/Talon Lift/air Y and Conductor Boarding/R controls pass; the
MiniBoss fixture failed to repack an occupied NitroFS gap before gameplay.
The generic buy/refund fixture cannot refund bit25 while dependent bit26 is
owned; parent/candidate fresh Continue instead confirms existing purchases.

Pending Pursuit player trial: launch `Play Spider-Man.cmd`, Continue in Black,
and try landed Y → Y → R → tap Y against counters. Check responsiveness,
spacing and whether the next strike is worth using in normal fights. The
player plans to test later. Quick Charge's new role is deferred.

For the Crane Row study, review Ballast's motion and mixed audio before expanding
to Maw and Spore: neither available reviewer can play or hear the clip, so the
player was asked to check `work/crane-models/ballast-v5-4sec.mp4`. The healed
6,000-frame mixed fight timed out but sampled a get-up; a separate 1-HP RAM
fixture observed a native Ballast death, not a normal-HP clear. Then test the
remaining models, review the final composition with Luna, and publish after
all required qualification. Do not push.

Engine map follow-ups: name more vtable slots and fields, decode the enemy
brain's `Decide`/`Act` conditions, map OBJ commands to factory classes. Run `python tools/arm9_hooks.py` after each publication.
Other research tools (see DEVELOPMENT): `decomp_xref.py`, `heap_report.py`
(texture VRAM still unmeasured) and `model_bridge.py` (no bridged model is in
a release).
