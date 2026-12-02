# Development and validation

Read the section for the task; this guide is not mandatory startup reading.
AGENTS owns constraints, TASKS owns the live handoff, TECHNICAL owns engine facts,
CHANGES owns shipped behavior, and ROADMAP owns design and player feedback.

## Know your environment

Check what this workspace can do before planning work:

| Workspace | Signs | You can | You cannot |
|---|---|---|---|
| Full local setup (Windows) | Clean ROM in `original/`, `build/`, `work/emulator`, `work/research-libs` | Build, run labs, qualify and publish | - |
| Fresh clone or cloud container | `original/` holds only `PUT_ROM_HERE.txt`; no `build/` or `work/` | Edit docs, design and Python; run `python tools/run_tests.py` | Build ROMs, run emulator labs, read batteries or claim in-game results |

In a fresh clone, `python tools/run_tests.py` reports tests blocked by a missing
ROM, `build/`/`work/` file or the Keystone assembler as "private input missing"
skips, and fails only on real errors. On a full setup, or with `--strict`, every
error counts. Plain `python -m unittest` still works but shows those as errors.

Run `python tools/playtest.py status` for local inputs and the configured
player battery. Use `status --hash` to check release identity before a lab
or publication. Find tools with `python tools/tool_index.py <word>`.
Queries such as `publish` and `"door qualification"` lead to the command and
workflow section. Other queries search module names and purposes. Check links and anchors with
`python tools/doc_links.py`, and every documentation rule with
`python tools/doc_contract.py check` (both run by `tests.test_document_layout`).

## Lead and worker agents

Use [AGENTS.md](../AGENTS.md) as the shared rulebook for every runner.
Codex reads it directly. Claude Code and Gemini CLI import it from their
root instruction files. Copilot's repository instructions point to it and
to [TASKS](TASKS.md). Keep all workflow rules in the shared docs. For any
other runner or worker without automatic context, include the project root
and ask it to read AGENTS and the relevant TASKS section before working.

The user asked (2026-11-16) for this split on every task to stretch the plan's
5-hour limit. Give workers bounded context. Fresh input, cached input and output
have different costs. The account-wide usage meter is a separate measurement.

**Roles.** The lead is the session's own model. It reads TASKS, splits the work
into units, writes briefs, reviews each diff and report, decides, edits
TASKS/ROADMAP/CHANGES, commits and publishes. It does not write code or run
builds, labs, the emulator or screenshot sweeps. Anything that takes only a few
tool calls, such as a question or a one-line doc fix, it does itself. A worker
implements, tests or playtests one unit and reports back. It never commits,
publishes, pushes or spawns its own agents.

**Pick the worker by tier, not by model ID.** Use the newest model one tier
below the lead, and never a lighter tier than Sonnet/Terra for code.

| Tool | Worker | Spawn |
|---|---|---|
| Claude Code | `model: "sonnet"`; the alias tracks the newest Sonnet. `haiku` is for read-only searches | Agent tool with `subagent_type: "general-purpose"`. Never `"fork"`: it copies the lead's whole context and runs on the lead's model |
| Codex | The balanced tier from the model list in `spawn_agent`'s description. On 2026-11-16 that was `gpt-6.1-terra` (Astra > Sol > Terra > Luna; Luna for read-only lookups) | `spawn_agent` with `fork_turns: "none"`, `model`, and `reasoning_effort: "medium"` (`"high"` for asm, hook ABI or failing-test diagnosis). The defaults copy the lead's history and inherit its `xhigh` effort |

If the list no longer offers the recorded model, choose by the same rule and
update this table.

Match the role and reasoning effort to the available tools. When the runner
has no worker tool, use the same bounded release batch in one context. When
the live usage meter is unavailable, use the best available checkpoint and
avoid estimating a percentage from elapsed time or message count.

**Brief.** Write it self-contained: the goal; the files and the TASKS or
TECHNICAL sections to read; the constraints that apply; done-when, meaning the
tests or labs to run; and the report format. The worker loads AGENTS itself, so
do not paste docs into the brief.

**Report, at most 200 words:** the files changed; the commands run, with
pass/fail counts; the defects found; open questions; and the paths to evidence
under `work/`. Captures, logs and screenshots stay on disk. The report names at
most two images for the lead to view.

**Waiting for work.** Give the worker the whole bounded batch and let it run
until a verdict or a blocker. Use completion notifications and bounded waits.
Send fixes to the same worker while its context is useful. Routine progress
needs the case, result and evidence path. Keep raw trace arrays, emulator logs
and rebuild output out of both agent contexts.

**Concurrency.** Default to one worker from implementation through the release
batch. Split independent units when they can finish concurrently and shorten
delivery. Keep emulator and memory-heavy builds serial on Windows. Run one
emulator/playtest worker at a time because they share DeSmuME and the battery.

For an ordinary feature, one implementation worker owns the post-pass and its
focused tests. When success depends on gameplay, an independent worker can
record the parent control while implementation proceeds. For an ARM feature,
keep one owner for hook research, assembly and corrections. Give the emulator
worker the acceptance cases and both ROM identities. Art can proceed separately
once the resource slots and file ownership are settled.

**Finish one slice.** Write the required controls before the first build.
Include the no-input control for chained moves, the cases affected by shared
hooks, copied-save Continue and a native-rate presentation sample. Verify the
fixture reaches the intended input, target, floor and receiver first. After a
repeat of the same failure, instrument that boundary and check the observed
condition before rebuilding. Reuse passing evidence on the exact same ROM and
record earlier-ROM evidence only where a byte-scope argument supports it.
Freeze one candidate for the release batch. Review its pass/fail summary and
retain exact commands, hashes and paths so a resumed worker can continue from
the first unfinished check. Reserve usage for the release step itself.

**Keep the lead small.** Review with `git diff --stat` and targeted hunks, not
whole files or worker transcripts. After a milestone, or once the lead passes
roughly 200K context tokens, checkpoint as below and continue in a fresh
session from TASKS.

**Usage budget.** Plan limits are account-wide, and workers draw from the same
pool. Read usage only at checkpoints: at session start, before each spawn and
after each report.

- Claude desktop app: the `get_usage` tool shows the 5-hour and weekly
  windows. It is deferred, so load it first with ToolSearch
  `select:mcp__ccd_session_mgmt__get_usage`.
- Codex: prefer the live `get_usage_limits` app tool when available, especially
  after a manual reset. `python tools/usage_limit.py` reads recorded rollout
  data and can still show the old window. It also covers the Claude Code CLI
  once its status line is set up.

The bands apply to the 5-hour window. Below 80%, work normally. From 80% to
84%, start no new workers and finish the units in flight. Under weekly pressure,
keep delegating, since workers are the cheaper path. Ignore per-model weekly
windows for models the session does not use. At 85% of the 5-hour window, or
95% of the weekly all-models window:

1. Stop any worker that is not in its final check.
2. Commit the finished, reviewed work.
3. Refresh TASKS with the in-flight state (branches, uncommitted files, worker
   findings) and the next exact action.
4. End the turn, reporting the percentage and the reset time.

The prompt cache expires during any 5-hour wait. Stopping at 85% preserves a
clean handoff and avoids being cut off mid-edit; it does not preserve the cache.
After the reset, the cheapest restart is `/clear` (or a new chat) followed by
"continue from TASKS". Resuming the old long context, or running `/compact` on
it, re-reads all of it uncached.

## Establish the current state

Read AGENTS/TASKS, inspect the working tree, then verify the relevant files.
`reference/gameplay_profile.json` selects the composition;
`tools/release_info.py` pins supported release hashes;
`reference/releases.json` records publication history. The stable ROM's adjacent
`.build.json` describes its composition. `build/releases/<SHA>/release.json`
records publication, previous ROM and battery checkpoint. Match their hashes
before treating a candidate or old report as the current build.

These are separate states: published, agent-tested, player-confirmed. A completed
duel establishes execution/clearability under its fixtures; the player's quality
verdict remains separate. Dated save hashes describe that observation only.
Always re-read the actual battery via `work/playtest.json`; never select a save
from old notes. A new clone lacks private ROMs, overlays, batteries and research
dependencies. Check availability before starting a long build.

## How a release is built

`python mod.py build` reads `reference/gameplay_profile.json` (the profile name
and the hash of every required overlay in `mods/`), packs those overlays into
`Glob.bin`, applies `tools/combat_profile.apply_rom` for the profile's compose
parent, then runs the post-passes in `mod.create_build` in a fixed order. Each
post-pass runs only when `tools/release_info.PROFILE_INFO[profile]` sets its
flag. To trace a specific pass, search for the flag in both files and follow
its `apply_rom` call and build-log entry. Recent profiles inherit their
parent's feature flags. The release recipe names the whole composition. Recent
passes check the parent ROM, changed resources and output pins.

`python tools/playtest.py build` wraps that build, protects the actual battery,
installs the stable ROM and records the release. Supply the reviewed digest
with `--expected-qualified-sha256` when promoting a candidate. Older generators reproduce
their own release only; never change their bytes under a published version.

## Add a feature as a new post-pass

New gameplay or art ships as one more post-pass over the current published ROM.
Copy the established shape (`tools/vortex_forge.py`, `.s`, `_art.py`,
`_lab.py`, `tests/test_vortex_forge.py`, `reference/vortex_forge.json`):

1. Start only from a ROADMAP item the player approved, with acceptance criteria.
   Never edit a module an older pass imports (`crane_navigation.py` once broke every
   pre-v0.39 Crane build): add a new module beside it.
2. `tools/<feature>.py` pins `PARENT` to the published ROM SHA
   (`release_info.PROFILE_INFO['tasm-v<current>']['rom_sha256']`) and its path
   under `build/version-<current>-final/`. `apply_rom(rom)` rejects any other
   parent, changes only an explicit allow-list of resources and ARM9 ranges,
   rewrites the boot/Options version strings (string slots 50 and 74), compares
   against its release pin when one exists, and returns `(rom, log)`.
   `generate(out)` writes a candidate under `build/` with `.build.json`,
   `gameplay_profile.json` and `changes.json`.
3. ARM code goes in `tools/<feature>.s`. `tools/crane_arm.assembled` uses the
   pinned Keystone assembler and checks literals, native branches and self
   branches. Look up each preimage and chain target with
   `python tools/engine_map.py hooks <site>`, then check the exact parent
   bytes. Give new code its own guarded block and preserve the 32 KiB player
   kit. Use `tools/postpass_scope.py` to independently check existing bytes,
   allocation growth, appended payload, padding and trailer. The Rundown and
   Pursuit tests show how to combine it with feature-specific hook words,
   resource counts and restored hooks. Compare the new pass's metadata key
   and output hashes to the profile and the full composition.
4. Authored motion uses `tools/kit_choreography.py` (see TECHNICAL
   [Kit animation authoring](TECHNICAL.md#kit-animation-authoring)).
5. `tools/<feature>_lab.py` runs cases on copied latest batteries and disposable
   RAM with an explicit `--rom`.
6. `tests/test_<feature>.py`: pure-Python checks that run anywhere; guard
   ROM-dependent classes with `unittest.skipUnless(mod.DEFAULT_ROM.exists(), ...)`.
7. Register the release following the v0.44.0 entry in `release_info.py`.
   Inherit the parent flags, exclude the parent's ROM and ARM9 output pins,
   then set the new version, date and feature flag. Add the guarded block
   and matching log key at the end of `mod.create_build`. Pin both new hashes
   when the candidate is accepted.
8. Qualify (below), publish with `playtest.py build`, then record the receipt in
   `reference/<feature>.json`, the release as a new top CHANGES section, the
   README "Current release" line and TASKS "Published build" (the contract
   checks that all of them name the same version), then run
   `python tools/doc_contract.py freeze` to freeze the new CHANGES section and
   `python tools/arm9_hooks.py` to refresh `reference/engine_hooks.json`.

## Find the implementation

| Task | Read first in TECHNICAL | Implementation / evidence |
|---|---|---|
| What an address, class, vtable slot, field, state, action, ability bit or hooked site is | [Engine map](TECHNICAL.md#engine-map-rtti-classes-state-tables-and-hook-census-2026-11-14) | `engine_map.py` over `reference/engine_classes.json`, `engine_hooks.json`, `engine_symbols.json`; see [Engine map lookups](#engine-map-lookups) |
| v0.29 Skyjack/Skitter/Crane finish and current qualification | [Scoped finish](TECHNICAL.md#scoped-movement-and-chapter-finish-v0290) | `chapter_finish.py`, `_kit`, `_motion`, `_skitter`, `_audio`, `_crane`, `_lab`; `reference/chapter_finish.json` |
| Current Midnight route/map and reliable boss/ramp contact | [Reliability correction](TECHNICAL.md#reliability-and-active-route-correction-028-research) | `midnight_reliability.py`, helpers `_combat/_rooms/_lab`; `owned_player_lab.py`; `reference/midnight_reliability.json` |
| Inherited Midnight anatomy/motion and ordinary combo openings; apply the newer reliability layer too | [Combo openings](TECHNICAL.md#combo-openings-and-coherent-creature-motion-027-research) | `midnight_finale.py`, helpers `_combat/_motion/_art`; `reference/midnight_finale.json` |
| v0.24 contact/lifecycle/voice and room-envelope corrections beneath later Midnight layers | [Midnight rejection diagnosis](TECHNICAL.md#midnight-enemy-rejection-contact-diagnosis-2026-10-18) | `midnight_rebuild.py` exact 0.23 post-pass; `midnight_enemy_*`, `midnight_rebuild_rooms.py`, `room_envelope.py`; `reference/midnight_rebuild.json` |
| Shared enemy model/motion/attack/audio foundations | [Creature Forge](TECHNICAL.md#creature-forge), then later correction subsections | `creature_forge.py`; helpers `_design`, `_art`, `_motion`, `_combat`, `_audio`; `reference/creature_forge.json` |
| Texture/material correction | [Creature Forge](TECHNICAL.md#creature-forge), material-size correction | `creature_texture_fix.py`; its exact parent pin and scope |
| v0.23 staging, materials, machinery and roof pursuit beneath later room corrections | [Chapter spectacle](TECHNICAL.md#chapter-spectacle-implementation-v0230-2026-10-17) | `chapter_spectacle.py` exact 0.22.1 post-pass; helpers `_rooms`, `_art`, `_events`, `_combat`, `_audio`, `_lab`; `reference/chapter_spectacle.json` |
| Chapter connections/roofs/objects underneath the post-pass | [Chapter renewal](TECHNICAL.md#chapter-renewal-v0210-2026-10-17) | `chapter_renewal_rooms.py`, `midnight_walk.py`, `chapter_renewal_lab.py`; `reference/chapter_renewal.json` |
| Room compilation and collision | [Room compiler](TECHNICAL.md#room-compiler-v0120), [Room collision tree](TECHNICAL.md#room-collision-tree-2026-10-11) | `room_compiler.py`; room/BSP tools and topic tests |
| Player combat/hooks | [Player state machine and Red kit hooks](TECHNICAL.md#player-state-machine-and-red-kit-hooks-v020), [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) | `tasm_kit.s`, `tasm_kit2.s`, `assemble_tasm_kit.py`, `kit_lab.py` |
| Hunter revision-3 Web Yank | [Web Yank](TECHNICAL.md#hunter-revision-3-web-yank-v0340) | `hunter_kit.py`, `.s`, `_art`, `_lab`; `reference/hunter_kit.json`. Exact v0.33.1 post-pass, one independent Black row, X prompt priority, private clips/weak refs and heavy-target velocity. |
| Firm Web Yank and arrival-timed rake | [Web Yank](TECHNICAL.md#hunter-revision-3-web-yank-v0340) | `web_yank_fix.py`, `.s`, `_art`; `reference/web_yank_fix.json`. Exact v0.34.0 post-pass in the existing private page; `hunter_kit_lab.py --distance` measures actual gaps after its pre-input layout fixture. |
| Down+A pure pull and five-target lines | [Pure-pull research](TECHNICAL.md#pure-pull-input-and-catch-effects-v0342-research) | `web_yank_combo.py`, `.s`, `_lab`; `reference/web_yank_combo.json`. Exact v0.34.1 post-pass; extra 8 KiB block, five weak target/line records and guarded zero-HP catch VFX. `--six-enemies` changes only the disposable training OBJ; its executable/other assets match production. |
| Purchased 2099 Talon Lift | [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) | `talon_lift.py`, `.s`, `_lab`; `reference/talon_lift.json`. Exact v0.32.1 post-pass; private 14-sample SCA and native R queue, retaining Power Launch movement/contact/damage and native held B. |
| Purchased Black air string and affordable Hunter shop | [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) | `sky_rake.py`, `.s`, `_art`, `_lab`; `reference/sky_rake.json`. Exact v0.34.2 post-pass; private clips and stateless native-hit receiver, bit85 row, nine implemented Black prices within the fourteen-row budget. |
| Taller 2099 and neon red webs | [SCA / model / textures](TECHNICAL.md#sca--model--textures) | `spider2099_presence.py`; `reference/spider2099_presence.json`. Exact v0.33.0 post-pass; guarded whole-pose draw scale and form-specific native web tints, with native collisions and assets retained. |
| Conditional Vortex, Conductor armor/HUD and low-HP Vitality correction | [Conditional tether Vortex](TECHNICAL.md#conditional-tether-vortex-and-conductor-armor-v031-research), [Player health](TECHNICAL.md#player-health-and-the-top-screen-hud-v0110) | `vortex_forge.py`, `_art`, `.s`, `_lab`; `reference/vortex_forge.json`. The old kit sources/hex remain immutable. |
| Hunter hit isolation and player replacement | [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) | `hunters_return_fix.py`, `.s`; `reference/hunters_return_fix.json`. Exact v0.32 post-pass in the unused image tail; preserve per-victim native credit and reset replaced player owners. |
| First 2099 skill and fuller physique | [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) | `hunters_return.py`, `.s`, `_motion`, `_art`, `_lab`; `reference/hunters_return.json`. Exact v0.31 post-pass; native Webbed Fury ownership/recall, private motion and collision-driven pursuit. |
| Historical Skyjack drift and unshipped crowd prototype | [Movement audit](TECHNICAL.md#shared-crowd-hit-backend-candidates) | Old `tasm_kit.s` / hex reproduce the parent; the current correction is a separate frozen post-pass, not a disposable RAM patch |
| Baseline formats, bindings, animation events | [Format boundaries](TECHNICAL.md#format-boundaries-and-confirmed-structures) | `wos_tool.py`, `actor_actions.py`, `animation_rig.py`, `model_geometry.py` |
| Native loaders, decompression, SDK calls and callers/callees of an ARM9 address | [External EUR decompilation](TECHNICAL.md#external-eur-decompilation-and-asset-load-path-2026-11-03) | `decomp_xref.py` over a private `work/decomp` checkout; `reference/decomp_eur_20261103.json` |
| Main-RAM heap headroom (free / largest block per native heap) | [External EUR decompilation](TECHNICAL.md#external-eur-decompilation-and-asset-load-path-2026-11-03), 2026-11-05 update | `heap_report.py` over a `kit_lab.py --ram` capture; `reference/heap_headroom_20261105.json`; texture VRAM is not covered |
| Character model to Blender and back | [Blender model bridge](TECHNICAL.md#blender-model-bridge-2026-11-05) | `model_bridge.py` `export`/`import`/`rom`; `reference/model_bridge_20261105.json` |
| Classic 2099 Black-slot appearance | [SCA / model / textures](TECHNICAL.md#sca--model--textures) | `spider2099.py`, `spider2099_art.py`; `reference/spider2099.json`; native rig/skin preservation and exact v0.29 parent |
| Current 2099 physique/cape/blades and real draw selection | [2099 draw correction](TECHNICAL.md#sca--model--textures) | `spider2099_polish.py`, `_sculpt`, `_visual`; `reference/spider2099_polish.json`. Both forms load shared `spd`; qualify actual lists and crowded texture residency, not only previews. |
| Cape-free Across the Spider-Verse 2099 | [SCA / model / textures](TECHNICAL.md#sca--model--textures) | `spider2099_movie.py`, `spider2099_movie_art.py`; `reference/spider2099_movie.json`. Exact v0.30.1 post-pass, existing selector literals only; the v0.30.3 I4 follow-up resolves the sampled crowd. |
| Crowded Midnight enemy texture residency | [SCA / model / textures](TECHNICAL.md#sca--model--textures) | `spider2099_enemy_texture.py`; `reference/spider2099_enemy_texture.json`. Preserve 128px artwork/UVs, compact to I4, validate live materials on a copied-save mixed scene. |
| Save safety and publication | AGENTS and this guide's release section | `playtest.py`, `desmume_save.py`, `save_backups.py` |
| Shop rows, ability bits and prices | [Purchase records](TECHNICAL.md#purchase-records-and-native-ownership), [Shop tables](TECHNICAL.md#shop-tables-menu-and-free-ownership-bits-v0100) | `tasm_kit.py` (Red/Both Suits rows), `release_info.py` (prices), `upgrade_trace.py` |
| Purchased airborne Reel In | [Reel In](TECHNICAL.md#airborne-reel-in-v036-research) | `reel_in.py`, `.s`, `_art`, `_lab`; exact v0.35.2 post-pass, bit84 with Web Yank dependency. Lab `--case` covers native controls, real floor-contact release, heavy zip and native purchase/save. |
| Purchased airborne Meteor Catch | [Meteor Catch](TECHNICAL.md#meteor-catch-v037-research) | `meteor_catch.py`, `.s`, `_art`, `_lab`; exact v0.36.0 post-pass, bit86 requiring Sky Rake. Lab cases include low-floor contact, chosen follow-up, lethal cleanup, native fallbacks, Conductor and purchase/save. |
| Purchased 2099 Boarding / Wing Ripper | [Boarding](TECHNICAL.md#boarding-v038-research) | `boarding.py`, `.s`, `_art`, `_lab`; exact v0.37.0 post-pass, independent bit88. Copied-save Conductor, native MiniBoss and wall fixtures, interruption and shop controls; exact v0.38.0 qualification is in `reference/boarding.json`. |
| Ground Rebound / Freefall | [Freefall](TECHNICAL.md#freefall-hammer-slam-research) | `freefall.py`, `.s`, `_art`, `_lab`. Run the high case against both the candidate and the parent. Use the original Downtown floor pair to check the story gate. |
| Black ground dash, contact credit and recovery | [Rundown](TECHNICAL.md#rundown-power-dash-research) | `rundown.py`, `.s`, `rundown_lab.py`. Compare a light enemy, the Conductor and the Pier wall. The release receipt is in `reference/rundown.json`. |
| Crane Row finale: Long Arm acts, cargo drops, ring map, harbour | [Long Arm three acts](TECHNICAL.md#long-arm-three-acts-and-boss-meter-v0390-2026-10-28), [Crane cargo drops](TECHNICAL.md#crane-cargo-drops-v0390-2026-10-28) | `crane_arm.py` (exact v0.38.0 post-pass, composes `crane_drop.py`, `crane_vista.py`, `crane_map.py`); `crane_walk.py` labs; `reference/crane_arm.json` |
| Remaining 2099 Black kit | ROADMAP [implementation guide](ROADMAP.md#implementation-guide) | Follow [Add a feature](#add-a-feature-as-a-new-post-pass); native mini-boss adapters still require qualification. |

Tool filenames in this table are under `tools/`. Find a CLI's actual arguments
with `--help`; do not infer a new command from a similar older tool. Search topic
headings (`rg -n '^#{1,4} ' docs/TECHNICAL.md`) and read bounded sections. For
historical notes use `doc_archive.py list`, then `read --toc/--section`.

The external decompilation targets EUR, so its addresses are not ours. Clone it
only into ignored `work/decomp`, and never commit its files. Note its commit.
Run `python tools/decomp_xref.py verify`, which needs `work/rom/arm9.bin`;
it must report zero bad relocations before you trust the code mapping. Then
query `func`, `callers` or `callees` with USA addresses. Data addresses do not
map: read them from USA literals. Before you hook an address, confirm the USA
instruction words with `python tools/kit_lab.py disasm ADDR` (capstone from
`work/research-libs`) rather than by hand. Treat m2c drafts as reading aids, not
as verified semantics.

### Engine map lookups

Ask the engine map before you grep prose or disassemble by hand. It needs no
decomp checkout. The first six commands work in a fresh clone; the rest need
the clean ROM.

```bash
python tools/engine_map.py 0x020B5774         # name, class slot, mod hooks, callers, every doc/tool mention
python tools/engine_map.py find health        # symbols, classes, fields, enum values by text
python tools/engine_map.py class Spidey       # bases, subclasses, named vtable slots (--slots: all)
python tools/engine_map.py struct Motion      # curated fields; `enum PlayerState` for values
python tools/engine_map.py table GroundTransitions   # a native table with a digest per entry
python tools/engine_map.py hooks 0x02070484   # changed sites: by address, version or release title
python tools/engine_map.py refs StartMain.xbd # code that loads a literal: address, number or Glob name
python tools/engine_map.py dis 0x020B5774 60  # annotated disassembly; --rom ROM reads a modded image
python tools/engine_map.py objects ram.bin    # live heap objects by class in a kit_lab --ram dump
```

- **Hooking a native site.** `hooks ADDRESS` shows its clean word, its word in
  the published ROM and the release that last changed it. That current word is
  the preimage your post-pass must expect, and its branch target is the chain
  link you must call. `ADDRESS` also lists other changed sites in the same
  function. `dis --rom build/Spider-Man-WoS-modded.nds` reads the published
  code, extension blocks included.
- **Finding the code for a behaviour.** Start from the state: `enum
  PlayerState`, then `table EnterHandlers` (or `Update`, `Exit`, the transition
  lists). Each row names its function and what it reads and returns. The
  digest is pattern matching: confirm the branch you need in `dis`.
- **Driving an enemy.** Its brain presses the state machine's controls
  (`class CharacterStateMachine`), and `Think` turns the latched `enum
  EnemyCommand` bits into states (`table EnemyStateMachine::GroundTransitions`).
  Shipped builds already replace the enemy `Think`: start from
  `hooks 0x02133410`.
- **Finding an object in RAM.** `objects` gives each class's live addresses and
  block sizes; `class NAME` gives the vtable words labs can search for.
- **Recording what you learn.** Add a verified name, field, enum value or table
  to `reference/engine_symbols.json` (its `conventions` block explains the
  fields) and the evidence to TECHNICAL, then run
  `python tools/engine_map.py check`. Name a vtable slot once, on the class that
  declares it; every override inherits the name. For a new member-pointer
  table, paste the output of `engine_map.py ptmf ADDRESS [COUNT]` as its
  `entries`. Generate the class catalog from the clean ROM with
  `python tools/arm9_rtti.py`. After each publication, regenerate the hook
  catalog with `python tools/arm9_hooks.py`. It resolves each release by
  whole-ROM SHA from publication history and reports missing matches before
  replacing the catalog. Run `tests.test_engine_map` to check the current
  ARM9 and the lookup contracts.

### Blender model bridge

`tools/model_bridge.py` moves a native character model to Blender and back.
Read TECHNICAL "Blender model bridge (2026-11-05)" for its scope and limits.

1. `python tools/model_bridge.py export spd.nsbmd spd.nsbtx work/model-bridge/spd.glb`
   writes the bind-pose mesh, its armature (native joint names) and the texture.
2. In Blender: File > Import > glTF 2.0, edit, then File > Export > glTF 2.0
   (.glb). Keep bone names, keep the armature at the origin, weight new geometry
   to one existing bone and keep one material. UVs and the image may change,
   but `spd` shares its texture names with `spdB.nsbtx` (Black suit): a UV or
   size change needs a matching Black texture. `import` lists such archives.
3. `python tools/model_bridge.py import EDIT.glb spd.nsbmd spd.nsbtx build/model-bridge/NAME`
   writes the model, texture and `report.json`. Read its warnings.
4. `python tools/model_bridge.py rom build/model-bridge/NAME build/model-bridge/NAME.nds`
   makes a disposable clean-based ROM. View it in a lab (`kit_lab.py` arena with
   `caps`/`rams`) and check heap 2 with `heap_report.py`.

Outputs are private: keep them in `build/` or `work/`, never in `mods/` or the
stable build. A bridged model enters a release only through a guarded post-pass;
the published 2099 selector depends on its own `spd` layout. After a Blender
upgrade, re-check the unchanged round trip headless and confirm the import
reproduces the native faces. `--factory-startup` skips user add-ons:

```bash
"C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" --background --factory-startup --python-expr "import bpy,sys;a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=a[0]);bpy.ops.export_scene.gltf(filepath=a[1],export_format='GLB')" -- IN.glb OUT.glb
```

Never send game meshes or textures to a Blender add-on feature that calls an
online service (asset search/import, AI generation, telemetry).

## Prove one complete example first

1. Turn the feedback into observable acceptance criteria: silhouette at native
   resolution, weighted motion, original movement/contact behavior, complete
   hurt/knockdown/get-up/death, distinct audible cues and ordinary traversal.
2. For an unfamiliar pipeline, finish one representative creature/room before
   expanding it across the roster. Include real collision, contact timing, sound
   and interruptions. Use a control to isolate one unknown engine behavior.
3. Review actual emulator footage at native scale and normal speed. Check the
   texture in-engine, anticipation/contact/recovery, grounded feet, airborne
   transitions, landing, occlusion and sound in the mix. A pose sheet or valid
   parser output alone cannot establish these qualities.
4. Capture a short native-rate clip and its mixed PCM while the first example
   can still change. In the feature receipt record the ROM hash, contact frames,
   clip path, reviewer and what they could play and hear. If the reviewer only
   saw a frame strip, leave timing and audibility open. Review the first example
   before expanding the roster.
5. Check mixed encounters and terrain separately from isolated species. A route
   timeout needs a trace: distinguish a driver mistake, inaccessible actor and
   actual game bug before changing combat or room geometry.

The v0.22 work found clocks in whole samples, a second AI pass canceling jumps,
and native material dimensions affecting UV sampling. Those discoveries belong
in the engine contract and regressions. The reusable workflow lesson is to test
the complete native path before scaling authoring or publishing.

### Labs in a fresh git worktree

A fresh worktree has no ignored private inputs. Prefer the full checkout for
builds and qualification. To prepare a separate lab worktree, copy the clean
ROM, the required overlay assets named in the recipe, the retained parent
build and the required local emulator, libraries, configuration, fixture
backups and extracted inputs from `work/`. Keep the tracked `mods/README.md`
in place. Use `git ls-files --eol` to compare source line endings.
Missing `save-backups`/`glob` can make a lab boot a fresh game and stall on the
health-orb tutorial. Older motion caches hash the exact bytes of generator
sources. This full checkout contains LF, CRLF and mixed files. Normalizing
them or assuming a new worktree reproduces their bytes can invalidate the
cache. Use the full checkout for release qualification. Run labs one at a time.
`crane_walk.py machine --rom <rom>
[--black] --no-heal --purchased-kit --combat-frames 10000 [--verify-clear]`
fights the hoist with native inputs; `chapter_spectacle_lab hoist*` and
`chapter_finish_lab` use a JIT static warp that starts in room 96 here.

## Run focused qualification

Always pass the candidate ROM explicitly; some legacy defaults point to old
chapters. Keep its adjacent build metadata. Examples below use a candidate path
chosen for the task; they do not create or publish a release.

```powershell
$candidateRom = 'build/your-candidate/Versioned.nds'
python tools/creature_forge_lab.py duel --rom $candidateRom --creature skitter --tag=-trial --capture-every 6
python tools/creature_forge_lab.py duel-all --rom $candidateRom --tag=-trial
python tools/creature_forge_lab.py phase --rom $candidateRom --tag=-trial
python tools/creature_forge_lab.py boss --rom $candidateRom --no-heal --persist --tag=-trial
python tools/creature_forge_lab.py boss --rom $candidateRom --black --no-heal --tag=-trial-black
python tools/creature_forge_lab.py continue --rom $candidateRom
```

Run only cases relevant to the change. `phase`/ordinary duels heal the player;
`--no-heal` is a separate boss control. `--persist` earns a research save through
native play. `continue` requires `work/creature-forge/conductor-earned.sav` and
fresh-boots it; never substitute the actual battery. Initial room arrival and
roster isolation are lab fixtures. Read each report's limits before making claims.

For v0.27 generate a new private candidate with `midnight_finale.py --out <build-dir>`.
`midnight_voltage_lab.py boss|press --rom <candidate> --out <work-dir>` selects
the candidate's current counter state and contact timings from its metadata.
`midnight_enemy_lab.py` resolves the candidate's actual roster-table pointers;
an older cached pattern pointer can silently fail to isolate an enemy after a
post-pass replaces the table entry. Ordinary A/B motion tests can be inherited
only with an explicit byte-scope proof; final native-scale presentation and mixed
composition still need review on the exact final ROM.
`midnight_rebuild_lab.py terminal-wave|floodworks-wave|turbine-wave` checks
the current full-HP wave, waits for later native spawns and clears again; the
player is healed and contained by inputs. Pair with `observatory` for the late
mixed roster. These are clearance controls, not difficulty/player-acceptance tests.

For v0.23 use `chapter_spectacle_lab.py --help`. Its `duel` fixture targets the
new per-room pattern/goal tables; older isolation fixtures no longer isolate
the production roster. `freight` uses the live native cost budget (Ballast costs
two), so two simultaneous species and actual damage/clearance of all three is
the expected mixed control. `conductor`, `hoist-save`, `arm-continue`, `engine`
and `pump` cover the new sequence; pass an explicit ROM and unique tag.
`crown-checkpoint` isolates settled arrival/save interaction with already-earned
progress preset; pair its result with `arm-retry-continue --save <private.sav>`.
A RAM flag observation alone cannot establish a successful save.

For v0.25, `midnight_encore_lab.py conductor --rom <candidate> --no-heal --persist`
observes the native boss meter alongside an earned victory/save. `--reactive`
adds native R/B responses; it does not make the run a no-damage demonstration.
`pressure` labels between-program player refills and real HP phase progression;
`native-boss` checks original Mega Venom HUD isolation in its original arena.
For a fresh Continue pass `conductor-continue --save <exact-earned-work.sav>`.
Continue may use the native room's entry spawn rather than the save sphere's
last X; drive the actual chapel/door from observed state. Fixed short scripts
can stop before a wider room's exit and falsely report a persistence failure.

For v0.24 use `midnight_enemy_lab.py --rom $candidateRom --style <style>` for
actual player-HP contact checks. `--reset-between` restores the native player
maximum between programs; `--finish` permits separate refills during the ending
base-string clear. `--counterplay` uses native R/B inputs. Reports distinguish
real HP loss from contact-window counters. Pass a unique `--tag` and output
directory; follow the report's fixture labels instead of treating these as
difficulty runs. `--approach-x` chooses a native walking destination; a passive
probe trapped against a crate cannot establish an attack's range or damage.
`midnight_rebuild_lab.py` copies the latest actual battery on
each invocation and wraps the current chapter controls. `tower-loop`,
`crown-reverse` and `return-loop` qualify the new tower/stairs with native
physics; use `--black` for a native suit switch. Its `hoist-save` returns over
the beam/crate landings before interacting with the sphere; the generic walker
can loop below the low beam. Pair an earned save with `arm-continue`.

For changed rooms, `python tools/midnight_walk.py all --qualify --rom $candidateRom`
checks the ROM against its adjacent build metadata and reports the selected
navigator and output directory before running.
`python tools/chapter_renewal_lab.py crane-all --rom $candidateRom` covers Crane.
Real-input doors are required; teleports establish graph links only. For player
kit changes use `kit_lab.py qualify <rom> --label-prefix <short-tag> --out <new-work-json>`
and the relevant crash/room controls. Its native-parity baseline is the
retained v0.1.1 ROM. Use `--parent` only for an intentional comparison and
record that ROM's identity alongside the candidate.

Set `WOS_CHAPTER_LAB_OUT` to an absolute directory under `work/` for a new
qualification batch. Renewal/Midnight reports and Crane child processes inherit
it, preserving older receipts with fixed filenames. With it unset the historical
output locations remain unchanged. Keep each batch tied to one immutable ROM.

`rundown_lab.py light|heavy|pier|cancel --rom <candidate> --out <new-work-dir>`
fresh-boots a copy of the latest owned battery. The light case accepts
`--capture` for frames and mixed PCM. Each case records its own assertions,
input and private state, ROM and fixture hashes, and battery comparison in
`result.json`. The heavy case uses a healed Conductor arrival fixture. The
Pier case observes a native wall callback. On the supported v0.44.0 source,
`--receiver-probe` builds a separately identified observer. Read the receiver
kind at an accepted contact. For retained Conductor traces, run
`python tools/rundown_lab_replay.py --compare <defective-result.json> <fixed-result.json>`.
The replay reads the actual fixture identity from each boot report. Check
that a negative-control run reached the linked hit before interpreting its
exit status. See the [tooling receipt](../reference/tooling_qualification_20261119.json)
for examples.

To view a captured light case at its recorded rate, use the run's
`capture.json`. From the repository root, set `$run` to that case directory
and `$ffmpeg` to the local FFmpeg executable. The boot capture names use
absolute frame numbers. The mixed WAV begins at the first captured frame.

```powershell
$c = Get-Content -Raw (Join-Path $run 'capture.json') | ConvertFrom-Json
$frameCount = $c.last_capture_frame - $c.first_capture_frame + 1
& $ffmpeg -n -framerate $c.fps -start_number $c.first_capture_frame -i (Join-Path $c.route 'frame-%05d.png') -i (Join-Path $run 'mixed.wav') -frames:v $frameCount -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest (Join-Path $run 'light.mp4')
```

Run topic tests while iterating. Freeze the source and candidate after the
focused cases, independent gameplay check and representative presentation
review pass for the feature. Record the parent SHA, candidate SHA, recipe and
source revision plus any working diff. Recompose from the clean ROM and compare
the result byte for byte with the fast candidate. Start the applicable broad
tests and gameplay controls on that identity. A correction gets a new identity
and a new record of affected controls. Example enemy checks:
`python -m unittest tests.test_creature_forge tests.test_creature_texture_fix tests.test_chapter_renewal -q`.
Inspect the final summary and exit status, including when output is redirected.
Qualification CLIs return exit 1 for failed cases or batches; direct navigator
functions still return report dictionaries for callers.

For an isolated strict batch, choose a new evidence path under `work/`.
Each selected module runs in its own process with a timeout. Omitting module
names discovers the full suite. The optional ROM hash identifies the batch
context. Each module still selects its own inputs, including historical releases.
Use the affected module set for a scoped post-pass. Record the selection and
why shared or historical behavior can inherit prior evidence. Use the full
suite when changes reach across those boundaries.

```powershell
python tools/run_tests.py --isolated --evidence work/qa/my-feature/strict.json --rom $candidateRom
```

Reuse earlier controls only with an explicit byte-scope or unchanged-mechanics
argument; identify which ROM was actually tested. Re-run after relevant changes,
failures or unresolved concerns, rather than repeatedly running every suite.

For an authorized solo/delegated comparison, use the same acceptance cases,
parent ROM, copied battery, toolchain and initial build-cache condition for
each pair. Use fresh chats and private candidate outputs. Record time from the
brief to the first passing gameplay case and to release readiness. Score both
outputs with the same independent grader. Count fresh input, cached input,
output, worker and lead cost, allowance at checkpoints, superseded candidates,
retests and defects by first detector. Mark account activity or resets that
overlap the measurement. A comparison that changes the standing worker policy
needs a player decision.

For current-owned combat, first run `owned_player_lab.py measure --rom <candidate>
--out <work-dir>`. It fresh-boots a latest actual DSV copy with ordinary Continue,
then records the three ability words, XP and initial HP. Pass the resulting
`--owned <profile.json>` to `midnight_reliability_lab.py boss|press|terminal-wave|
floodworks-wave|turbine-wave|observatory`. `--no-heal` separates survival pressure
from healed clearance. This restores measured values only in disposable RAM
after the older temporary purchase prefix; the real battery is never written.
`owned-at-combat.json` must match. `WOS_CHAPTER_PLAYER_PROFILE` applies the same
fixture to child door controls. A changed actual battery requires remeasurement.

For the current reliability composition, a complete example is:

```powershell
$candidateRom = 'build/your-candidate/Versioned.nds'
python tools/owned_player_lab.py measure --rom $candidateRom --out work/your-batch/owned
$ownedProfile = 'work/your-batch/owned/owned-player-profile.json'
python tools/midnight_reliability_lab.py boss --rom $candidateRom --out work/your-batch/boss-red --owned $ownedProfile --no-heal --reactive --persist
python tools/midnight_reliability_lab.py turbine-wave --rom $candidateRom --out work/your-batch/turbine --owned $ownedProfile --no-heal
```

`chapter_finish_lab.py` adds final-ROM Skyjack open/wall/cancel, native Freight
roof pursuit, Skitter lifecycle/currency and existing hoist/save wrappers.
Pass `--owned <profile>` for current-owned lifecycle/combat. `midnight_enemy_lab.py`
also accepts `--owned`; its between-program resets remain labelled fixtures.
Use compact distinct tags: long nested labels can make the native core reject a
valid fixture path before boot. Read each report's actual `route`, capture/audio
paths and schema rather than constructing a filename from an older case.

Kit isolation is distinct from current-owned play. A latest battery may already
own all added rows. Qualification clears only their word2 mask in disposable RAM
before setting each case's explicit `bits2`; native/Black/story/unknown bits stay
intact. Do not call an OR-only fixture unowned. JIT is safe for immutable ROM
code plus data fixtures; runtime code patches still require JIT off. `kit_lab`
serializes core options through its child protocol; native CLI option values
are restored as bytes there. Keep the source battery unchanged throughout.

Select the other relevant cases with `--help`. The earlier version-labelled
commands above reproduce their recorded fixtures; they are not instructions
to replace the current composition with a v0.23/v0.25/v0.27 generator.

Boss cursor/selection counts do not prove damage. The reliability post-ReceiveHit
observer distinguishes the real boss attacker, native result and player HP.
`native-hits-live.json` is bounded; the phase control drains only its private log
counter into `native-hits-drained.json`. Keep initial warp/purchase/HP fixture
limits with every claim. For removed rooms run `legacy --name signal|refuge` and
`removed-door --name terminal|floodworks` on the explicit final ROM. Legacy starts
at a copied-save sphere: walk away before pressing X or the save prompt absorbs
the exit input.

## Read the lab evidence correctly

For v0.26 sound, use `midnight_voltage_lab.py analyze --live <probe-dir> --muted
<zero-owned-wave-dir> --style <species> --out <work-dir>` with the bundled NumPy
runtime. The zero-wave control keeps sequence priority, file sizes and timing.
Only subtract mixes when the gameplay traces match exactly; otherwise use
specific live waveform matches and label the divergent control. A silent-channel
mix with no clipping can still fail audibility. Compare source/render levels
against a real native effect and check tells/impacts during combat.

`midnight_voltage_lab.py boss|press --rom <candidate> --out <work-dir>` records
the actual HP-loss response state. `--no-heal --reactive --black --persist`
uses native aerial evasion/stomps for the Black control. `press` heals unless
`--no-heal` is explicit and is not a difficulty proof. Keep failed controls.

| Output | Contract / trap |
|---|---|
| Creature Forge runtime | `move_calls` counts selections; `contact_move_calls` counts crossed contact windows. Neither alone proves a hit or HP damage. Observe native HP/clear checks too. |
| Crane duel | `work/creature-forge/duel-<style>-proof<tag>.json` holds counters; detailed `work/crane-row/creatures/creature-duel-*.json` holds `route` and `observations`. |
| Midnight/boss duel | `work/creature-forge/walk-*.json` holds `checks`, `forge_trace`, `captures`, ROM hash and fixture limits. |
| Continue/door reports | Some filenames ignore `--tag` (e.g. `earned-continue.json`, `walk-pair-78-2.json`). Preserve the prior report before a run that would replace evidence. |
| Frame numbers | Training/Forge traces are relative to frame 3030; capture filenames are absolute. Prefer the report's `frame_offset` when present. |
| JIT and hooks | Runtime RAM code patches need JIT off. Normal Forge probes compile arrival patches before boot. Run lab cases in separate processes: helpers temporarily replace module hooks. |
| Audio | A decoded sound reel proves sample authoring; captured PCM establishes in-game playback. Verify cues in the mix as well as runtime request counts. |

Reports have different schemas: inspect top-level keys before scripting extraction.
Native updates can straddle a video capture, exposing a new controller state
beside the old animation for one frame. Keep raw rows. For controlled native
pairs, compare all state-entry events and separately compare action events that
persist for a full update; declare the capture window, timing tolerance and
initial controller/velocity fixtures. Do not silently discard an unexplained
gameplay difference or count a setup fixture as mechanics proof.
Use unique labels and keep failed controls; do not silently replace a failed
batch with a passing individual result. Promote the selected passing reports,
fixture limits, ROM hashes and any inherited controls into a compact
`reference/` receipt. Huge traces/captures stay in ignored work/build directories;
their paths are local evidence, not files guaranteed to exist in a new clone.

## Release and handoff

Qualify the exact final candidate, including in-engine visual/audio review, before
publication. A published version identifies immutable bytes. Later fixes need a
new version/post-pass; a pinned old generator reproduces that old release and
is not the starting command for silently changing it. Preserve the full accepted
composition, source recipe, original ROM, prior release and latest real battery.

`python mod.py build` and `python mod.py verify` default to
`build/candidate/Spider-Man-WoS-modded.nds`; the raw `repack-rom` command uses
that candidate path too. Pass `--out build/Spider-Man-WoS-modded.nds` explicitly
to verify the installed build. Raw builds do not perform publication safeguards.

Close DeSmuME and take the digest from the passing qualification receipt.
If the clean recomposition is already verified and retained under
`build/version-<version>-final/`, use
`python tools/playtest.py build --reuse-qualified --expected-qualified-sha256 <reviewed-SHA256>`.
This checks the registered digest, canonical ROM and sidecar, matching
active recipe, overlays and clean inputs before using the existing publisher.
The usual `python tools/playtest.py build --expected-qualified-sha256 <reviewed-SHA256>`
recomposes from the clean ROM. Both paths check the actual battery before and
after staging, create a content-addressed checkpoint, verify metadata, retain
the previous ROM and its metadata, and reject differing rollback copies or
reused version numbers. Checkpoints appear under their final name only
after both data and metadata pass verification; caught checkpoint failures can
be retried without removing a partial named snapshot. Caught publication errors
restore the prior ROM, metadata, receipt and history; incomplete recovery reports
the failed paths and backup location. Abrupt termination/power loss still requires
manual recovery from the retained artifacts. Reinstalling identical bytes keeps
the original publication receipt and its original checkpoint/predecessor links.
Afterward compare stable/canonical SHA, boot/Options version, build/release
metadata and the freshly read battery/checkpoint bytes. Later player saves can
differ from the publication checkpoint; never restore it automatically.
No research save writes to the real battery and no stale emulator states across
ROM changes. Then add the CHANGES section, update README and TASKS to the new
version and run `python tools/doc_contract.py freeze` followed by `check`.

Update TASKS at candidate acceptance, before a long qualification batch, at
publication and before handing off. Record only current objective, candidate /
published identity, completed evidence, unresolved issue and next exact action.
Put detailed receipts in reference, engine discoveries in TECHNICAL, shipped
behavior in CHANGES and user acceptance/rejection in the ROADMAP feedback log. Mark a new
discovery or superseded assumption in its owning section immediately; a late
session summary is too easy to lose. Keep session transcripts out of the docs.

## Maintain documentation

`reference/doc_contract.json` is the machine-checked contract for every
document: what it owns, word limits, required headings and text, an edit policy,
routing (which content goes where), forbidden edits, the version sources that
must agree and the frozen CHANGES sections. `python tools/doc_contract.py check`
lists every violation and `tests.test_document_layout` runs one test per rule.
Before editing a document, read its contract entry. When a check fails, fix the
document; change the contract only when the user changes documentation policy.
A published CHANGES section is frozen: re-freeze it with
`python tools/doc_contract.py freeze --update <version>` only when the user asked
for that correction. ROADMAP and TASKS are written for the player; the other
documents are written for agents and may favor dense, exact reference text.

Use the approved ownership map in AGENTS. Check current profile/source pins,
release history and stable/canonical metadata before updating a version claim;
read the actual battery/checkpoint rather than copying a historical save hash.
Keep implemented, agent-tested and player-confirmed claims separate. Preserve
release dates and immutable receipts when later documentation is reviewed.

Replace TASKS' stale objective/next action rather than appending. The live
roadmap holds current decisions, acceptance criteria and deferred concepts;
old construction pitches must not remain a second active queue. Planning JSON
may retain dated baseline allocations/receipts, but label that scope and point
its current status to the live composition. Do not relabel an old artifact with
a newer version or change a production recipe merely to refresh prose.

Preserve retired designs/catalogs byte for byte in the existing archive before
removing them from live docs:
`python tools/doc_archive.py add <unique-name> --from <file> --title <title> --date <YYYY-MM-DD>`
appends the bytes, records the snapshot date and source revision, and re-pins
the archive hash. Read with `python tools/doc_archive.py list <topic>`, then
`read <name> --toc` or a bounded `--section`. Verify the archive and the whole
documentation contract with
`python -m unittest tests.test_doc_archive tests.test_document_layout -q`.
Archive appends retain the original ZIP/index pair until the new pair verifies.
Caught failures restore both files. Recovery write errors identify the retained
`.archive-recovery-*` directory; an interruption can leave it beside the archive.
Preserve that pair for manual recovery after an interruption or failed rollback.
A documentation-only cleanup does not add emulator coverage or player acceptance.

## Local runtime dependencies

Production generators use standard-library Python plus the existing pinned ARM
assembler support (Keystone in `work/research-libs`, loaded by the kit tools), plus Pillow
when building painted creature materials or using `model_bridge.py`. The optional
Blender step was proven with a local Blender 4.5. Emulator tools
use the pinned melonDS core under `work/emulator`; its fetch/integrity code is in
`emulator_smoke.py`. Image review also needs Pillow. Offline sound authoring additionally
needs NumPy and FFmpeg (`creature_forge_sound_author.py` declares its local path);
shipping builds consume frozen sample hashes and do not regenerate that bank.
Check these once, use the configured interpreter, and record a dependency failure
instead of rediscovering/installing alternate runtimes throughout the task.

Keep emulator tags short and unique. During Reel In pose review, long repeated
tags were associated with native-core faults before emulated execution; a short
tag retry succeeded. A path-length limit is suspected, not proven. Such a host
failure is not a gameplay result. The Reel In boss lab uses its tag once; retain
failed logs when retrying the same explicit candidate with a shorter tag.
