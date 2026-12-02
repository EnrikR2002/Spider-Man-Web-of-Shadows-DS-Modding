# Current work and handoff

Updated 2026-12-02 (America/Edmonton). Read AGENTS first. DEVELOPMENT owns
workflow, TECHNICAL engine contracts, CHANGES releases and ROADMAP design.

## Current objective

The player asked to finish Talon Line. Qualify its v0.45.0 composition as a
post-pass over the verified v0.44.0 ROM and use the guarded local release
workflow after qualification.
The existing Black Widowmaker purchase (bit 23, event 332) opens the pause
branch. The first late Y starts three advancing slashes. The second hooks
a light enemy across Miguel, with Back+Y selecting a nearby enemy behind.
A heavy target gets two close stagger hits.

Private candidates route the triple slash and front hook through the native
pause branch. Private `11e9baad` lands three slashes and a hook, bringing the
training Brute across to a stop about 4.55 units behind settled Miguel. It
preserves the early Poison Pummel repeat and the late hook with both
purchases owned. R canceled after the first slash in the training run.
The no-fifth control on `2168d16f` exits after the three slashes, and `d0df3459`
pulls the distinct rear Brute across on the uninstrumented ROM. Combined
candidate `c4a54ae7` advances about 3.9 units during the three slashes and
lands all four contacts in the front fixture. Its Conductor fixture landed
two native staggers and accepted a fresh Y string afterward. The fixture
seeded node 6 and supported the boss vertically on disposable RAM. See
[the Talon Line trial receipt](../reference/talon_line_trial.json) for
hashes, controls and clips, and [Ground string nodes](TECHNICAL.md#ground-string-nodes)
for the engine observations.

## Published build

Stable `build/Spider-Man-WoS-modded.nds` is **v0.44.0**, SHA256
`ef2e0a0d74b1e4a32c8388ca9de0cfa852b68c6cf25efd23034aeab10e5dc458`.
`tools/playtest.py build` installed the reviewed ROM. Boot and Options both
identify v0.44.0. The v0.43.0 rollback is under `build/releases` and its
recipe is under `build/version-0.43.0-final`. The v0.44.0 ROM, metadata and
recipe are under `build/version-0.44.0-final`. The December 2 workspace
check matched the stable ROM to the published hash and the 634-byte
DSV to its publication checkpoint byte for byte. Read the actual battery
afresh before the next lab or release.

The tooling qualification at `c64e265` passed all 877 strict tests across
117 isolated modules with zero skips. A private clean composition reproduced
the installed ROM in 481 seconds. The hook census covers 63 verified
publication hashes. A new run on the earlier defective candidate reproduced
both unintended Conductor links. On v0.44.0 the instrumented shoulder check
reported receiver kind 4 and held zero horizontal velocity through recovery.
The [tooling qualification receipt](../reference/tooling_qualification_20261119.json)
records the runs, fixture limits and the earlier reused capture directory.

## Blockers and next exact action

Paused at the five-hour usage checkpoint. Keep private `c4a54ae7` frozen.
The controlled Conductor in-engine check passed. On that exact candidate,
recheck the distinct rear target, both-owned Y188/Y200, a fifth Y after the
input window, R cancel and fresh Continue. Capture the final front/rear and
Heavy motions at native rate with mixed audio. Review the roughly 3.6 units
of player movement observed during Heavy. Use explicit ROMs, fresh output
paths and copied configured saves. The checked private recipe is
`work/talon-line-candidates/canonical-v045/gameplay_profile.json`. Recompose
from the clean ROM and compare SHA before running broader checks and using
the guarded local release command. The stable playtest is v0.44.0.

For the player's parallel trial on v0.44.0:

Launch `Play Spider-Man.cmd`, Continue in Black, land a ground Power Dash and
tap A after each hit. Try the two-link knockdown against a light enemy and
the single shoulder check against the Conductor. Check whether Miguel's
follow-up reads cleanly at close range, whether the A timing feels responsive,
and whether the Conductor stop feels deliberate. The native-rate clip with mixed
audio is `work/rundown-audit-v2/light-original/light.mp4`. The light,
Conductor, Pier wall and R-cancel probes passed on the v0.44.0 composition.

Try Relentless Pursuit second and Freefall from a high drop if time allows.
Record the player's verdicts in ROADMAP and use them to decide what needs
tuning. After Talon Line, the design order is Shredder, Roof Pin and then
Apex Predator.

Other open player work:

- **Relentless Pursuit.** In Black, land Y → Y → R → tap Y against a counter.
  Judge spacing, responsiveness and audio. Quick Charge's role is deferred.
  The MiniBoss fixture stopped before gameplay at an occupied NitroFS gap.
  Bit 26 ownership blocks the generic bit 25 refund. See [controls and
  limits](../reference/relentless_pursuit.json). Freefall's separate trial uses
  Air Down+A with Ground Rebound owned. See [Freefall](../reference/freefall.json).
- **Crane Row.** Play `work/crane-models/ballast-v5-4sec.mp4` at normal speed
  with sound before expanding to Maw or Spore. Luna's 8/10 covers stills and
  sampled frames. The healed fight timed out and a separate 1-HP fixture
  observed death. The full roster and final composition still need review.
  See [Ballast evidence](../reference/crane_blender_research_20261105.json).
- **Boarding.** The player deferred the Conductor sound. A future code pass
  should revisit the retained v0.37 metadata, assembly text anchors, MiniBoss
  state coverage, effect-hook caller registers and optional output pin.
  See [Boarding](../reference/boarding.json).

For engine research, use [Engine map lookups](DEVELOPMENT.md#engine-map-lookups).
Open questions include enemy `Decide`/`Act` conditions, OBJ-to-factory mappings,
unnamed vtable slots and texture VRAM headroom.
