# Current work and handoff

Updated 2026-11-29 (America/Edmonton). Read AGENTS first. DEVELOPMENT owns
workflow, TECHNICAL engine contracts, CHANGES releases and ROADMAP design.

## Current objective

The player approved starting Talon Line while they playtest Rundown on
v0.44.0. Develop it as a private post-pass over the verified v0.44.0 ROM.
Keep the player's launcher and battery on their normal playtest path.
The existing Black Widowmaker purchase (bit 23, event 332) opens the pause
branch. The first late Y starts three advancing slashes. The second hooks
a light enemy across Miguel, with Back+Y selecting a nearby enemy behind.
A heavy target gets two close stagger hits.

The first private candidate `251bba58` routed the triple slash and front
hook through the native pause branch. A copied-save run landed three slashes
and one hook on the training target, and captured the sequence at native rate
with mixed audio. The rear hook and heavy double are authored drafts. See
[the Talon Line trial receipt](../reference/talon_line_trial.json) for
candidate hashes and clips and [Ground string nodes](TECHNICAL.md#ground-string-nodes)
for the input and receiver observations.

## Published build

Stable `build/Spider-Man-WoS-modded.nds` is **v0.44.0**, SHA256
`ef2e0a0d74b1e4a32c8388ca9de0cfa852b68c6cf25efd23034aeab10e5dc458`.
`tools/playtest.py build` installed the reviewed ROM. Boot and Options both
identify v0.44.0. The v0.43.0 rollback is under `build/releases` and its
recipe is under `build/version-0.43.0-final`. The v0.44.0 ROM, metadata and
recipe are under `build/version-0.44.0-final`. The November 29 workspace
check matched the stable ROM to the published hash and the current 634-byte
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

Paused at the 85% five-hour usage checkpoint. In private candidate
`5ba414b6`, the front hook still knocks the light target away. The
diagnostic ROM at `work/talon-line-candidates/probe/Candidate.nds` records
which receiver guard ran. The first probe stopped before gameplay. Run
`python tools/talon_line_lab.py --rom work/talon-line-candidates/probe/Candidate.nds --out work/talon-baseline/probe-early-resume --tag talon-probe-early-resume --bit24 1 --fifth 188`.
Read `private_state` on the hook contact. The receiver stage is at `+0x10`
and the repeat marker at `+0x0C`. With both purchases owned, the combined
candidate restores the late neutral hook at Y200. Y188 also reaches the
hook, dropping the early Poison Pummel repeat.
Back+Y reaches native state 47 with the original facing. Qualify a scoped
rear route, rear-facing collision, Conductor double slash and cancellation
before proposing an install.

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
