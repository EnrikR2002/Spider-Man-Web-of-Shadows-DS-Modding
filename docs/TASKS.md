# Current work and handoff

Updated 2026-11-18 (America/Edmonton). Read AGENTS first. DEVELOPMENT owns
workflow, TECHNICAL engine contracts, CHANGES releases and ROADMAP design.

## Current objective

Finish qualification of the research-tooling changes. A clean composition to
a fresh private directory reproduced the installed v0.44.0 ROM, ARM9, and
boot and Options labels in 481 seconds. See
`work/audit-compose-20261118-unique.json`. The final shared-writer changes
passed focused temporary-destination checks. The hook census now covers all
63 publication hashes. The fixture report records separate source, instrumented
and actual emulator ROM hashes.

The next player trial is Rundown in the existing Black Webbed Fury purchase.
It extends a landed Power Dash with two grounded A follow-ups. The second
light hit caused knockdown. The Conductor took one linked shoulder check
and the player stopped through impact recovery. R entered native evade.
Fresh Continue retained room 38, 3,842 XP and the three measured ability words.
The release passed 853 tests across 113 modules. Traces, controls and footage
are in [the Rundown receipt](../reference/rundown.json).

## Published build

Stable `build/Spider-Man-WoS-modded.nds` is **v0.44.0**, SHA256
`ef2e0a0d74b1e4a32c8388ca9de0cfa852b68c6cf25efd23034aeab10e5dc458`.
`tools/playtest.py build` installed the reviewed ROM. Boot and Options both
identify v0.44.0. The v0.43.0 rollback is under `build/releases` and its
recipe is under `build/version-0.43.0-final`. The v0.44.0 ROM, metadata and
recipe are under `build/version-0.44.0-final`. The actual 634-byte DSV matched
its validated checkpoint byte for byte.
Read the actual battery afresh before the next lab or release.

## Blockers and next exact action

For the tooling handoff, the live v0.44.0 Conductor and Pier wall checks
passed. The fresh defective-candidate run landed only the opener. Replaying
the archived defective trace showed the two unintended links and continuing
velocity. The first light qualification passed under an earlier driver;
later attempts missed the target or were interrupted. Preserve each outcome.
See [qualification](DEVELOPMENT.md#run-focused-qualification) for the
explicit candidate, unique output and strict-suite commands.

During the first tooling run, `boot.json`, `frame-03500.png` and
`ram-03500.bin` in `build/boot-tests/Versioned-ef2e0a0d/owned-profile-33a0c78d/`
were rewritten. Their previous bytes are unverified. Use the uniquely labeled
new capture for fresh evidence. The ROM and battery matched their pins.

Launch `Play Spider-Man.cmd`, Continue in Black, land a ground Power Dash and
tap A after each hit. Try the two-link knockdown against a light enemy and
the single shoulder check against the Conductor. Check whether Miguel's
follow-up reads cleanly at close range. The full light-chain clip is
`work/rundown-candidate/rundown-stop-scoped-full-capture/rundown-light-full.mp4`.

Other open player work:

- **Relentless Pursuit.** In Black, land Y → Y → R → tap Y against a counter.
  Judge spacing, responsiveness and audio. Quick Charge's role is deferred.
  The MiniBoss fixture stopped before gameplay at an occupied NitroFS gap.
  Bit 26 ownership blocks the generic bit 25 refund. See [controls and
  limits](../reference/relentless_pursuit.json). Freefall's separate trial is
  also open. See [Freefall](../reference/freefall.json).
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
