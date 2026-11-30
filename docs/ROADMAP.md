# Roadmap

The whole-game list of what the player wants to add and why it should be fun,
reviewed 2026-10-26 (America/Edmonton). Renamed from `docs/TASM_ROADMAP.md`
on 2026-10-24: the project is no longer only a TASM kit. [TASKS](TASKS.md) owns
the live build and next action; [CHANGES](CHANGES.md) owns shipped behavior;
[TECHNICAL](TECHNICAL.md) owns engine facts; [DEVELOPMENT](DEVELOPMENT.md) owns
how to build and qualify.

**Status words used below.** *Shipped* means in a published release.
*Agent-tested* means qualified by tools, not by the player. *Player-confirmed*
means the player said so. *Designed* means a spec exists and nothing is built.
*Idea* means a direction, not a plan. Only start a Designed item when the player
says go; record every verdict in the [feedback log](#player-feedback-log).

## Now

| # | Item | Status | Next step |
|---|---|---|---|
| 1 | [Spider-Man 2099 Black kit](#spider-man-2099-black-kit-the-hunter) | Rundown shipped in v0.44.0. [Relentless Pursuit](#relentless-pursuit-ground-evade-follow-up) also awaits the player's verdict. Talon Line work started | Try Rundown against a mob and the Conductor, and trace Talon Line's native input branch in a private lab |
| 2 | Taller 2099, scarlet webs, Hunter's Return and Talon Lift; retained Vortex/Conductor/Vitality | Shipped, agent-tested | Player plays and gives a verdict |
| 3 | [Midnight Line](#midnight-line) full-route verdict | Shipped, agent-tested | Player replays the full route |
| 4 | [Crane Row](#crane-row) full vertical route | Shipped, agent-tested | Player replays the full route |
| 5 | [Creature presentation](#creature-presentation) beyond Rail Skitter | Waiting on the Skitter verdict | Expand one species at a time only after it passes |

## Player direction

Fun and spectacle come first. The game is a 2D side-view brawler against mobs
and bosses; every feature has to work inside that. The two forms play
differently on purpose:

- **Red (Amazing Spider-Man, TASM1/2 combined):** fast and acrobatic. Strike,
  cancel with R, reposition, resume. Its skill list is final.
- **Black (Spider-Man 2099):** a relentless hunter who takes targets where he
  wants them and climbs what he cannot move. Add the rows its kit needs.

Preserve native controls, purchases, ownership/dependencies, Both Suits
traversal, story barriers and earned rewards. The player requested affordable
Black prices on 2026-10-25, then a moderate increase after finding v0.35.0 too
cheap. A third suit, save expansion and new campaign branches wait until asked.

## Spider-Man 2099 Black kit: the Hunter

**Status:** Designed and approved by the player, revision 3 (2026-10-24).
The player explicitly made `claude/zen-clarke-p0wo8j` authoritative over
conflicting local plans on 2026-10-23.
Implementation requested locally on 2026-10-23 after importing the remote
revision-3 design. The appearance/earlier-move baseline is v0.33.1: taller cape-free appearance,
scarlet webs, Hunter's Return and manual-jump Talon Lift already ship; receipts
are `reference/spider2099_presence.json`, `reference/hunters_return.json` and
`reference/talon_lift.json`. Web Yank now ships as the first revision-3 slice in
v0.34.0. The player says v0.34.1's upright reel feels better, but rejects the
catch marker, slap, X combat input and upward variant. v0.34.2 makes it a pure
Down+A pull of up to five targets; choose Y or Up+A afterward. Its existing
independent ownership, heavy zip and native R exit remain. Receipts are
`reference/hunter_kit.json`, `reference/web_yank_fix.json` and
`reference/web_yank_combo.json`; the five-target revision is agent-tested,
with the player saying Down+A feels much better on 2026-10-25 and requesting
the next ability. v0.35.0 adds the individual Sky Rake air-combo move for 100 XP
and reduces Web Yank to 75 XP. Its original nine-row 850 XP / fourteen-row
1,600 XP budget is recorded in `reference/sky_rake.json` and CHANGES.
The player rejected v0.35.0's animation on 2026-10-25: feel is okay but needs
improvement, and the prices are too low. Rework Sky Rake before another move;
an independent sub-agent must rate both look and feel at least 8/10 from
in-engine evidence. v0.35.1 meets that gate at 8/10 each with connected,
open claw silhouettes and a clear heel kick. Sky Rake now costs 150 XP, Web
Yank 100; nine rows total 1,300 within a full planned 2,450 XP budget. Purchases
stay owned. Receipt: `reference/sky_rake_polish.json`. Player verdict remains open.
The player requested the next skill on 2026-10-26 and an independent review of
at least 8/10 before completion. Reel In is the next sky-slice move, with airborne
Up+A chosen locally to preserve X, plain air A and air Down+A. Its reviewer also
requires 8/10 separately for presentation and feel. v0.36.0 passes at 8.5 overall,
8.2 presentation and 8.4 feel; 674 tests and 28 final-ROM gameplay/save cases pass.
Ten Black rows total 1,450 XP. Receipt: `reference/reel_in.json`. The player
tested Reel In on 2026-10-27 and says it feels great; Meteor Catch is requested
with GPT-6.1 Terra review of at least 8/10 on every metric. The earlier finisher
landing remains player-unconfirmed.
Remaining revision-3 behavior below is designed; retain baseline
mechanics until each replacement qualifies.
The remote design's 2026-10-24 dates are retained as source provenance. Machine-readable rows are in
[suit metadata](../reference/suit_roadmap.json) under `2099-classic`.

**History:** 2026-10-22 catch/carry/crash/chase proposal -> 2026-10-23
revision 1 (too pin-centred) -> revision 2 (talon/web/air/boss pillars, 15
rows) -> revision 3: the player approved X for webs and the overall kit, cut
Collar Toss and Lariat, and asked for one skill that rewards a full combo meter
the way Red's Momentum and Overclock do. The player approved revision 3, moving
Shockwave Talons to tier 3, adding tier-5 life steal and a visual for each
tier. Earlier drafts are archived as
`RETIRED_2099_DESIGNS.md` and `docs/TASM_ROADMAP-2026-10-24.md`. The local
seven-row air/guard proposal is separately preserved as
`docs/TASM_ROADMAP-local-2026-10-23.md`; revision 3 supersedes it.

### Identity

In *Across the Spider-Verse* Miguel O'Hara is big, serious and relentless. He
leads the Spider Society's hunt for Miles and ends it by pinning him to a
speeding train's roof. Against the Vulture he climbs onto the villain's back,
tears off a wing and hangs on as the Vulture rockets upward. His web lines are
heavy and glowing. He is reportedly animated on ones, so his weight comes from
fluid motion, not stiffness
([film](https://en.wikipedia.org/wiki/Spider-Man:_Across_the_Spider-Verse),
[chase](https://intothespiderverse.fandom.com/wiki/Hunt_for_Miles_Morales),
[Vulture](https://intothespiderverse.fandom.com/wiki/Spider-Man:_Across_the_Spider-Verse)).

**Red never stands still; 2099 never lets go.** Red slips around a crowd. 2099
takes a target where he wants it (into the air, into the crowd, into the
floor) and uses it against the rest. What he cannot move, he climbs.

| Pillar | Verbs | Skills |
|---|---|---|
| Talons | slash, hook, shred, evade, pin | Rundown, Talon Line, Shredder, Relentless Pursuit, Roof Pin |
| Webs | yank, reel, zip | Web Yank, Reel In |
| Air | lift, rake, catch, dive | Talon Lift, Sky Rake, Meteor Catch, Freefall |
| Boss | board, ride, rip | Boarding (Wing Ripper) |
| Meter | escalate | Apex Predator |

Mobs already support this vocabulary in the engine: stagger, knockdown, launch,
air juggle, web yank and hold, floor drag and far throw (TECHNICAL
[Hit pipeline](TECHNICAL.md#hit-pipeline-v040-runtime-probed)). Bosses only
stagger: the Conductor turns knockdowns into standing staggers, and native
mini-bosses sit outside the kit's enemy registry. So against bosses Miguel
moves, not the boss. The native combo meter pays less for repeated contacts, so
a varied kit also scores better.

### Rules every 2099 move obeys

1. **Form and ownership gates.** Only in Black form (`actor+0x34 == 1`) and
   only when the move's row is owned. Otherwise the native path runs unchanged.
   Red form, Red rows and Both Suits rows are untouched.
2. **Native foundation stays exact.** Ground A Power Dash, air A Hammer Spike
   and air Down+A Hammer Slam keep their input, movement and Bulldozer
   Dash/Sledgehammer Slam story use, and never need a target. Ordinary B, base
   Y strings, R evade, wall crawl and swinging stay native.
3. **Movement is velocity only.** Write actor velocity and let native
   collision resolve walls and floors. Never write player or enemy positions.
4. **The heavy rule.** A target is *heavy* when it is a boss, or when a built
   yank/launch comes back ignored (ReceiveHit result 1). Heavy targets pull
   Miguel to them; they are never yanked, launched, thrown or pinned.
5. **R always lets go.** R, getting hurt, death, a room change or a form switch
   ends any 2099 move, releases its web line and clears its state.
6. **No chains from built hits.** Hits the kit builds never trigger further kit
   hits (the Overclock rule); Feeding Frenzy's healing is the only effect they
   feed. No freezes, slow motion, timers that stop the game or permanent stun.
7. **Original motion.** Every move gets its own continuous authored clip; never
   rename a stock attack as a new move.

### Planned controls in Black form (all rows owned)

| Input | Action |
|---|---|
| Y, Y, Y... | Native Black string; late-pause branches become Talon Line and Shredder |
| Land ground Y, R, tap Y | Relentless Pursuit. Resume the string after one native evade |
| Air Y | Sky Rake |
| Down+Y next to a downed enemy | Roof Pin (otherwise native Down+Y) |
| A on the ground | Native Power Dash; A again after a dash hit = Rundown |
| Up+A on the ground | Talon Lift |
| Air A | Native Hammer Spike; Meteor Catch when an airborne enemy is in reach |
| Air Down+A | Native Hammer Slam with Freefall's height bonus |
| Down+A on the ground or in a ground combo | Web Yank: pure pull into melee range; no point-blank attack |
| Air Up+A | Reel In on an eligible foe below/ahead; otherwise native air A |
| Web Yank zip or jump into a boss while holding toward it | Boarding; while riding, Y rakes and A is Wing Ripper |
| R | Native evade; lets go of any 2099 move |
| B | Native jump, swing and Enemy Kick-Off |

X stays with native interactions. Air Down+A retains the native slam; A-again
retains the dash follow-up. No upward Web Yank or automatic arrival attack.

### The fourteen skills

The seven native Black rows keep their ability bits 20..26, events 329..335 and
native dependencies. Seven new rows use free saved bits 83..89 (events
392..398; third ability word masks `1 << (bit - 64)`). Bits 90..95 stay spare.
Distances and timings below are starting values for tuning, not measurements.

| # | Row (bit) | Skill | Requires | Pillar |
|---|---|---|---|---|
| 1 | Webbed Fury (20) | Rundown | - | Talons |
| 2 | Power Launch (21) | Talon Lift | - | Air |
| 3 | Ground Rebound (22) | Freefall | - | Air |
| 4 | Black Widowmaker (23) | Talon Line | - | Talons |
| 5 | Poison Pummel (24) | Shredder | Black Widowmaker | Talons |
| 6 | Super Charge (25) | Relentless Pursuit | - | Talons |
| 7 | Quick Charge (26) | Relentless | Super Charge | Deferred |
| 8 | New (83) | Web Yank | - | Webs |
| 9 | New (84) | Reel In | Web Yank | Webs |
| 10 | New (85) | Sky Rake | - | Air |
| 11 | New (86) | Meteor Catch | Sky Rake | Air |
| 12 | New (87) | Roof Pin | - | Talons |
| 13 | New (88) | Boarding | - | Boss |
| 14 | New (89) | Apex Predator | - | Meter |

Shop rows are one level each with at most one parent and one dependent, the
native rule. Every pillar has a row without a parent. The player requested
affordable prices on 2026-10-25 because this kit has fourteen skills, then
rejected v0.35.0's 1,600 XP budget as too cheap. The moderate v0.35.1 budget is:
native slots 75/125/150/150/200/225/125 XP; Web Yank 100, Reel In 150, Sky Rake
150, Meteor Catch 200, Roof Pin 225, Boarding 275, Apex Predator 300. Total
2,450 XP; only implemented rows enter the shop (1,925 XP now). Existing
purchases stay owned.

**1. Rundown (Webbed Fury, shipped v0.44.0).** After a Power Dash hit, press A again within the
native Webbed Fury window to dash again at the still-tumbling target or the
nearest enemy ahead (about 40 units); up to two extra links. Links hit as
knockbacks, the last as a knockdown (kind 0x1F). Heavy: the link becomes a
shoulder check that stops on contact (one stagger). No target: native recovery.

**2. Talon Lift (Power Launch).** Grounded Up+A: a rising claw launch (kind
0x25) on the enemy in front. Keep holding Up and Miguel rises with it on jump
velocity, ready for Sky Rake; let go and he stays grounded. Heavy: no launch,
Miguel rises to head height and the claw lands as a stagger.

**3. Freefall (Ground Rebound, shipped v0.41.0, 150 XP).** Air Down+A becomes
a talons-first dive with a planted recovery. Drop distance above 27 units
widens the impact and increases reaction strength, capped near 81 units.
Light foes rebound and can be juggled. Supported bosses stagger when open,
and floor breaking keeps its story gate. R releases. Luna rated look 8.5/10
and in-engine feel 8.2/10. The player verdict remains open.

**4. Talon Line (Black Widowmaker).** The native late-pause branch
(Y,Y,Y, pause, Y,Y) plays three advancing slashes (stagger kind 0x04), then a
hook that drags the target across Miguel's body (floor drag kind 0x26 aimed
behind him) and leaves him facing the next enemy. Back on the last press hooks
the enemy behind instead. Heavy: two close slashes, no drag.

**5. Shredder (Poison Pummel).** The native late barrage (Y,Y,Y, pause,
repeated Y) becomes a forward-walking talon flurry, steerable with the D-pad
and capped like the native Scissor repeat limit. The last press's direction
picks the ender: Up launches (0x25), Forward blasts back (0x1F), Down smashes
the enemy to the floor (knockdown plus one small bounce). Heavy: flurry
staggers, then a heavy rip.

**6. Relentless Pursuit (Super Charge, v0.43.0 trial, 225 XP).** See
the ground evade follow-up below. Reuses bit 25 and event 334.

**7. Relentless (Quick Charge, deferred).** Keep bit 26 and the Super Charge
dependency. The coil and Pounce-based cancel plan is retired. Decide the
row's new role separately after the player tests the evade follow-up.

**8. Web Yank (new; pure-pull revision approved 2026-10-25).** Ground Down+A,
including during a ground combo, ties separate scarlet lines to up to five enemies
ahead outside melee range and within about 45 units. A firm upright reel gathers
them just in front of Miguel, then releases control for a chosen Y or Talon Lift.
An enemy already in melee range is ineligible; repeated input never becomes a
slap attack. No upward variant or automatic rake, launch, damage or hit flash.
Heavy: Miguel zips to melee range by native velocity and chooses his next move.
Holding toward it can start Boarding once that later skill ships. Earlier X,
launch and rake controls are archived before replacement.

**9. Reel In (shipped v0.36.0, requires Web Yank, 150 XP).** Air Up+A ties the nearest
eligible foe ahead, or nearby below even behind Miguel. Turn natively toward
the catch and reel it up into claw range to extend or restart an air combo.
The airborne cast, two-arm recoil and open-claw recovery get their own continuous
clip; the catch deals no damage and the player chooses Y afterward. Heavy:
Miguel zips toward it. R/hurt/death/form/room changes and a real landing release
the line. Plain air A, air Down+A and native X remain. The agent-tested move uses
a zero-HP native launch plus bounded X/Y velocity, with natural gravity/collision;
a reel from a descending claw string gives one brief upward recoil to make the
next catch usable. Independent review is 8.5/10 overall, 8.2 presentation and
8.4 feel; the player tested it on 2026-10-27 and says it feels great.

**10. Sky Rake (polished v0.35.1, 150 XP).** Black's air Y string plays four talon rakes (air
juggle 0x14) and a flip kick that pops the target higher. The native air-chain
rules still decide whether the next press chains. Red's air string stays exact,
using private Black-only clips. Heavy: the same hits land as staggers.
The agent-tested release preserves native air-chain eligibility; R exits even
without paid Air Dodge by entering native fall. Descending cuts alternate with
rising hooks, sharing a continuous phrase with shoulder recoil and a fully
extended heel. Independent agent look/feel scores are 8/10 each; player feel
and hardware pacing remain open. v0.35.2 biases the light finisher's horizontal
launch toward a three-unit point ahead while retaining native vertical launch
and collision. This follow-up has not been checked in the emulator; player
confirmation remains open.

**11. Meteor Catch (shipped v0.37.0, requires Sky Rake, 200 XP).** Air A with an airborne enemy
within about 10 units in front: grab it, flip and fall together (both by
bounded velocity, as Vortex steers bodies), and slam it into the floor
(knockdown) with one small bounce, ready for Talon Lift or Roof Pin. Otherwise,
and against heavy targets, the native Hammer Spike runs. The agent-tested move
has continuous private grab/flip, dive and planted impact clips, one two-HP
floor hit and one small bounce. R/interruption and target loss release it;
the player chooses the next attack. GPT-6.1 Terra rates all six metrics at least
8/10, with presentation/feel 8.0 each. The player says its overall feel is pretty
good on 2026-10-28 and requests Boarding next; Roof Pin is later.

**12. Roof Pin (new).** Down+Y on the ground with a downed enemy within about 10
units in front: the train-roof moment as one short fixed finisher. Pin it with a
knee and talons, three tearing hits (each re-bounces it in place), then kick it
away (0x1F). About a second, no mashing, no repeat. Otherwise native Down+Y.
Not available on heavy targets.

**13. Boarding (shipped v0.38.0, 275 XP).** Jump into a supported boss or heavy
Web Yank zip while holding toward it to cling to the shoulder. Its side remains
fixed through boss turns. Y rakes for one HP; A is **Wing Ripper**, a two-HP tear
and immediate native kick-off, including after a lethal tear when the rider is
still valid. Boss attacks shake Miguel off; R and interruptions release. Riding
has no timer, and native collision limits movement. The Conductor and four
native mini-boss types qualify; Mega Venom and the later Up-pounce rewrite are
not claimed. All six Terra metrics reach 8.0..8.5. The player likes the normal-
speed preview motion and defers the bad existing Conductor sound as separate.
In-game feel, hardware pacing and full-route balance remain player gates.

**14. Apex Predator (new).** Passive. The meter raises 2099's power and keeps
him in the fight, the way Red's Momentum
(speed by tier) and Overclock (tier-5 web shot) reward Red. It reads the native
combo tier every update; effects and visuals stack by tier and vanish the moment
the tier drops. It never spends the meter and adds no damage beyond native tier
scaling.

| Tier | Effect | Visual (must read at native scale) |
|---|---|---|
| 0-1 | None | Normal navy/red suit |
| 2+ | **Fast Hunt:** Black attacks and 2099 moves play at 1.10x | Eye lenses and talon tips light up red |
| 3+ | **Shockwave Talons:** every 2099 ender (Rundown's last link, Talon Lift, Freefall, Talon Line's hook, Shredder's ender, Meteor Catch, Roof Pin's kick, Wing Ripper) also knocks down every other standing enemy within about 14 units; heavy targets take one stagger | Web lines turn red; chest spider and shoulder panels brighten red |
| 4+ | Fast Hunt rises to 1.20x | Red accents pulse slowly |
| 5 | **Feeding Frenzy:** a little life steal (below) | The whole suit glows red with a slow pulse; the HUD health bar flashes on each heal |

The former Heavy Line tier bonus is superseded by the player's 2026-10-25
request for five targets in base Web Yank, with no automatic arrival attack.
Its old proposal is archived; decide any replacement only before the capstone
slice. Reel In's target-count contract remains open for its own slice.

**Feeding Frenzy.** At tier 5, every point of HP Miguel removes from an enemy or
boss (native and kit-built hits alike) adds 5% of it to a hidden heal bank.
Each time the bank holds a quarter health unit (1024 of a unit's 4096), restore
it through the native clamped health setter. About 13 to 20 ordinary hits
restore one segment of the roughly six-segment bar. Caps: at most one health unit per 300
updates; no healing at zero HP, during the near-death minigame or above max.
The bank keeps its contents when the tier drops but fills only at tier 5.
Healing is not a hit, so it does not break rule 6. Life steal was chosen over
heal-on-kill (no sustain in boss fights) and damage reduction (rewards
passivity): it pays for aggression against mobs and bosses alike.

Open questions for the capstone lab:

- Does the HUD draw partial segments? If not, restore whole units so every heal
  is visible.
- Does taking a hit drop combo tiers (TECHNICAL notes a native penalty path
  that subtracts two tiers, trigger unconfirmed)? If so, tier 5 may vanish just
  when healing matters: move Feeding Frenzy to tier 4 before raising its rate.
- In Black form the purple HUD bar shares palette colours 29..31 with the combo
  meter, so a heal flash tints both; that is acceptable.
- Suit glow: pre-bake one palette per tier into the 2099 texture and let the
  existing player draw adapter (`spider2099_visual`) select it. If no material
  palette field can be switched, fall back to red web lines plus HUD tint.

### Relentless Pursuit ground evade follow-up

**Player trial, v0.43.0.** The replacement removes the hold-Y coil, both leaps
and the upward Boarding entry from Talon Pounce. Existing Super Charge
purchases carry over.

The implementation preserves native evade
movement and recovery, buffers a fresh neutral Y, and restores the next native
string node after an accepted ground hit. Early/late taps, Enhanced cartwheel,
second-target and finisher/late-branch cases have agent evidence. TASKS and
`reference/relentless_pursuit.json` identify the exact build and limits.
The player trial will determine whether the follow-up earns its place.

- **Use case.** Land Y → Y, evade a counter with R, then tap Y to land the next
  strike. Use the evade to stay on the same enemy or turn toward another
  enemy already within claw range. Ground A remains the approach tool.
- **Entry and timing.** A real accepted hit from the current grounded Y
  string earns one continuation. R enters a native ground evade. A fresh
  plain Y during the evade or shortly after it buffers one strike for the
  first normal attack window. Tune the grace period with real input. Keep
  native evade movement, protection and recovery.
- **Strike and facing.** Advance to the normal next string strike with the
  player's facing and native hitboxes. A finished string starts fresh.
  Evade time does not qualify as the deliberate Black Widowmaker or Poison
  Pummel pause. Native spacing, damage, reactions and combo meter rules apply.
- **Scope and cleanup.** A whiff, ignored hit, neutral evade or second dodge
  leaves the ordinary controls in charge. A new landed ground Y hit can earn
  another continuation. Hurt, death, leaving the ground, room or form change
  and expiry clear it. The saved continuation belongs to the current player
  and string and needs no enemy lock.
- **Input priority to qualify.** Deliberate Down+R roll → Y keeps native
  Drill Kick. A plain Y on a qualifying ordinary evade gets the string
  continuation ahead of Drill Kick. Check Enhanced Dodge alone and with
  Drill Kick owned. Directional Y and other actions retain their native or
  purchased routes. After the dodge, Down+A can gather with Web Yank and
  Up+A can launch with Talon Lift. Air skills and Boarding retain their own
  R release paths and jump/heavy-zip Boarding entrances.

### What fights should look like

- **Hunt:** Web Yank the enemy at the back -> land a ground string -> evade
  its counter -> resume on that enemy or turn the next strike into another.
- **Sky:** Talon Lift holding Up -> Sky Rake -> Meteor Catch into the floor ->
  Talon Lift the bounce, or Reel In a fresh victim from the air.
- **Crowd:** Shredder's Forward ender into a group -> Rundown through the
  falling bodies -> wall climb -> Freefall onto the pile -> Sky Rake a bounced
  one -> Roof Pin whoever lands nearest.
- **Meter:** vary the string to reach tier 3 and every ender knocks the room
  flat; base Web Yank gathers up to five. Hold tier 5 and every hit feeds
  health back while the suit glows red.
- **Boss (the Vulture plan):** Heavy Web Yank zip or jump into range -> Boarding,
  raking from behind -> Wing Ripper forces a stagger and throws Miguel clear ->
  Sky Rake at head height -> Freefall from above -> the next boss attack throws
  a rider off -> R or Kick-Off out -> board again. No forced boss movement,
  permanent stun or invented armor breaks.

### Implementation guide

Follow DEVELOPMENT's [add a feature](DEVELOPMENT.md#add-a-feature-as-a-new-post-pass)
recipe. Proposed files, mirroring the latest feature (`tools/vortex_forge*`):

| Piece | File |
|---|---|
| Post-pass generator over the exact published parent | `tools/hunter_kit.py` |
| ARM code in its own guarded block | `tools/hunter_kit.s` |
| Authored clips (`kit_choreography.Clip`) | `tools/hunter_kit_art.py` |
| Lab cases (copied saves, disposable RAM) | `tools/hunter_kit_lab.py` |
| Tests | `tests/test_hunter_kit.py` |
| Receipt for the published slice | `reference/hunter_kit.json` |

Engine facts to reuse, all in TECHNICAL:

| Need | Section |
|---|---|
| States, input queue (X is command 6; L is command 4), ability query, Black form, string nodes 5..10 and late branches | [Player state machine](TECHNICAL.md#player-state-machine-and-red-kit-hooks-v020) |
| Built hits, reaction kinds, ReceiveHit result and health argument | [Hit pipeline](TECHNICAL.md#hit-pipeline-v040-runtime-probed) |
| WebLine spawn/tie/release and colour | [Web lines](TECHNICAL.md#web-lines-built-hits-and-the-web-skills-v0130) |
| Moving enemy bodies with bounded velocity | [Tether Vortex](TECHNICAL.md#conditional-tether-vortex-and-conductor-armor-v031-research) |
| Kit blocks, registry, `kit_alive`, held/new keys | [Kit extension contract](TECHNICAL.md#kit-extension-contract) |
| Momentum's tier-scaled speed and Overclock's tier-5 trigger | [Second kit block](TECHNICAL.md#second-kit-block-web-rush-ricochet-momentum-v0100), [Web lines](TECHNICAL.md#web-lines-built-hits-and-the-web-skills-v0130) |
| Combo tier and gauge | [Combo resource](TECHNICAL.md#combo-resource-and-hp-are-different) |
| Shop tables, rows, free bits and strings | [Purchase records](TECHNICAL.md#purchase-records-and-native-ownership), [Shop tables](TECHNICAL.md#shop-tables-menu-and-free-ownership-bits-v0100) |
| Clip authoring, sample counts and contact clocks | [Kit animation authoring](TECHNICAL.md#kit-animation-authoring) |
| Mini-boss class, registry exclusion and boss meter | [Character route](TECHNICAL.md#character-route-concrete-engine-starting-points) |
| Player health setter, health units and HUD bar colours | [Player health](TECHNICAL.md#player-health-and-the-top-screen-hud-v0110) |
| Player draw adapter, 2099 mesh and texture | [SCA / model / textures](TECHNICAL.md#sca--model--textures) |

**Gates before the first slice** (lab only, no release):

1. **Code space:** the 32 KiB kit stays exact. Give 2099 its own guarded
   code/state block, as v0.31.0's autoload extension page did; this deliberately
   extends the kit contract.
2. **Shop:** move the native Black list into the new block (as v0.10.0 moved
   Red's), append the seven rows with appended strings, and keep the native
   rows' bits, events and dependencies exact.
3. **Inputs:** ground/combo Down+A for pure Web Yank; preserve native X
   interactions and other A actions. Held X/Y uses the native combined pad.
   Distinguish any future downed-target Down+Y from native Down+Y; choose an
   air combat chord before Reel In's slice (air Up+A chosen 2026-10-26).
4. **Black-only animation:** route Black-form actions to appended clips. Air
   string actions are shared with Red; GroundAttack15 is shared; G11/16/17 have
   m6.xbd users and are not spare.
5. **Bosses:** a Perch-style velocity follow for Boarding, plus a class-specific
   target adapter for native mini-bosses. Start on the Conductor.
6. **Tier visuals and healing** (before the capstone): a switchable material
   palette in the player draw adapter, partial-segment HUD drawing, and whether
   damage drops combo tiers.

**Acceptance for every slice:**

- Owned vs unowned (row bit cleared in disposable RAM) and Red form behave as
  specified; Red's kit checks still pass.
- Black traversal is unchanged: Bulldozer Dash barriers, Sledgehammer floors,
  wall crawl and swing.
- Real enemies lose HP; R, hurt, death, room and form changes clean up; no
  stale pointers after kills.
- Each slice's moves work on the Conductor under the heavy rule.
- Bought rows survive save and fresh Continue on a copied latest battery.
- Native-scale, normal-speed footage goes to the player before the next slice.

**Build order**, one published slice at a time. On 2026-11-17 the player
approved starting Rundown while the Relentless Pursuit verdict remains open.

1. **Pipeline proof:** Web Yank alone (ground Down+A, web lines, Black-only clip
   routing, heavy rule, one new shop row).
2. **Sky slice:** Talon Lift, Sky Rake, Reel In, Meteor Catch.
3. **Boss slice:** Boarding with Wing Ripper and Freefall shipped. Next,
   trial Relentless Pursuit in the Super Charge slot. Quick Charge is deferred.
4. **Ground slice:** Rundown, Talon Line, Shredder, Roof Pin.
5. **Meter capstone:** Apex Predator, last because it modifies the others.
   Tiers 2..5 must be distinguishable side by side in native-scale footage.

**Web Yank slice progress:** Web Yank's own code/state, first appended Black row,
Down+A combo entry, five independent lines and Black-only clips are qualified.
Native X is restored; Y/Talon Lift are chosen separately. Conductor heavy behavior
is qualified. v0.38.0 also qualifies the native mini-boss adapter and Boarding
follow; capstone and later skill gates remain open. The first slice's pull/placement was rejected on 2026-10-24;
v0.34.1's firmer reel received a partial positive verdict, then v0.34.2 removed
the rejected rake/upward/input behavior. The pure five-target revision is
agent-tested and published. The player likes Down+A and has requested the next
ability. Sky Rake is now shipped individually in v0.35.0 with native approach,
five real contacts, interruption/ownership controls and copied-save persistence.
The player rejected that animation and found the prices too low. v0.35.1's
connected phrase and moderate price increase qualify, including the required
independent 8/10 look/feel gate. The player's 2026-10-26 instruction authorizes
Reel In next with its own independent 8/10 gate. v0.36.0 meets it and ships air
Up+A while preserving the other native controls. On 2026-10-27 the player
accepted Reel In and requested Meteor Catch, with GPT-6.1 Terra review and
at least 8/10 on every metric before completion. v0.37.0 meets that gate and
ships Meteor Catch with 30 exact-ROM gameplay/save controls, six native pairs
and unchanged actual battery bytes. On 2026-10-28 the player accepts Meteor
Catch's overall feel and requests Boarding. v0.38.0 ships it after 727 strict
tests, 26 gameplay/save controls and all-six-metric Terra review; the player
accepts preview motion and defers the Conductor sound issue. On 2026-11-06 the
player requested the next skill and a Luna score of at least 8/10 for look and
feel. v0.41.0 ships Freefall after Luna's recheck of the exact release build.
Talon Pounce shipped in v0.42.0 after Luna rated the exact build 8.1/10 look
and 8.0/10 in-engine feel. The player rejected it in normal play and chose to
try the ground evade follow-up. The prior Talon Pounce and Quick Charge design
is archived as `docs/ROADMAP-PRE-EVADE-FOLLOWUP-2026-11-13.md`.

## Red kit: the Amazing Spider-Man

**Status:** Shipped. Snap Sweep and the original Web Vault are
player-confirmed; later revisions need their own verdict. The skill list is
final: iterate these rows, add none.

| Native slot | Move | Input / purpose |
|---|---|---|
| Web Kick | Leapfrog | Y during grapple; cross-up vault/kick |
| Web Launch | Skyjack | Up during grapple; rise, aerial pressure and spike |
| Mid-Air Snare | Spider Perch | Air A toward an enemy; perched attacks, hop/spring exits |
| Spider Dance | Split Decision | Y, pause, Y; crowd-facing string |
| Scissor-Kick Special | Spin Cycle | Split Decision extension/repeated Y; steerable spin |
| Amazing Speed Boost | Spider Reflex | R during Red attacks; cancel, reposition, resume |
| Ultimate Speed Boost | Spider-Sense | Timed R against supported threats; reversal |

Added Red rows: Web Rush, Ricochet, Momentum, Overclock, Dragnet and Vortex.
Both Suits Vitality I-III also exist. Vortex (v0.31.0) now needs a webbed enemy:
web with A or Dragnet, release A, then Down+Y for a tethered catapult and slam;
its feel needs a player verdict. Catalogs: [suit metadata](../reference/suit_roadmap.json),
[upgrade metadata](../reference/tasm_upgrade_plan.json).

## Chapters

### Midnight Line

**Status:** Shipped, agent-tested; full-route verdict open. Eight active rooms;
Signal House and Pump Refuge are retired; Relay Sanctuary is the main save room.
The player accepted the environment direction, not yet the enemies.

Next, with real purchases and ordinary damage: does the Conductor land fair
attacks, accept combos, counter sustained pressure and leave readable
recovery? Do Terminal, Floodworks, Turbine Rise and Observatory feel like a
rising ramp with quiet travel between fights? Check map order, the return
loop, retries and save/Continue. Then refine encounters: target unfair
overlap, idle gaps, weak pursuit and repetition; teach roles before combining
them; prefer staging and decisions over more HP or bigger crowds.

### Crane Row

**Status:** Shipped, agent-tested; full-route verdict open. Twelve rooms, two
exploration loops, maps, saved power and shortcuts, original enemies and
rewards, a hoist finale and an approach checkpoint. Earlier creature and
presentation rejections still apply. Review the whole vertical route before
deciding whether upper roofs need navigation work or the finale needs pacing.
Two tested roofs do not prove every pursuit path. Moving counterweights stay
scenery above fixed landings.

**Player request (2026-10-28):** it feels lame and like a worse Midnight Line;
make it cool and fun. **Shipped in v0.39.0, agent-tested** (`reference/crane_arm.json`): the
Long Arm becomes three acts with a native boss meter. Act I teaches the lanes with
no add; Act II (two thirds health) calls a Maw and keeps the damaged tells; Act III
(a third) shortens tells to 28 frames, chains a second slam onto the player's new
lane and calls a Maw from the left. Player questions: is every slam avoidable, do
the chains feel exciting or cheap, do the openings still reward combos, is the
fight length right, any slowdown.

**Map (2026-10-28 request: weird, rooms do not connect; make it like the base
game's):** shipped in v0.39.0 as `tools/crane_map.py` (layout `crane_ring.py`). The overview is now one ring of
touching rooms with short necks, red locked halves and a dotted Pier exit
(TECHNICAL "Crane Row ring map"). Player questions: is the ring readable on
hardware, is the current room obvious, does the bridge over Yard and Dock read
as the power shortcut.

**Backdrop (shipped in v0.39.0, `tools/crane_vista.py`):** the
Long Arm's steel slab and two tall pillars are gone. See-through lattice towers and
a deck rail stand in front; a moored freighter, a far container quay and lamps fill
the bay behind. Scenery only; collision is byte-identical. Player questions: does
the arena feel open, is the freighter attractive or distracting behind the motor,
are the lanes and green refuges still obvious.

**Crane delivers the crews (shipped in v0.39.0; `tools/crane_drop.py`,
composed into `tools/crane_arm.py`):** Freight and Dry Dock hang a red container
over the fight deck; stepping toward it lowers it on its hook, it lands, swaps to an
open container with a bang and two enemies leap out of it before the native crew
arrives; the crane then lifts the empty shell away. Crown's Hunters arrive the same
way after the first crew falls. Scenery only; no collision or damage. Player
questions: does the drop read as a surprise or a delay, is the open container too
big or too dark, do the crews arriving from beside the container feel connected to
it, should Crown's first crew arrive by crane as well.

**Advisor diagnosis, still unbuilt (ranked):** (1) the nine rooms are the same
spawner fight (published rosters already cycle Maw/Spore/Ballast per room, so a ramp
means retuning goal pairs and orders rather than new code paths); (4) test whether
live hazard strips hurt enemies, which would let Web Yank throw foes under a hook.
Items 2 (crane delivery) and 3 (backdrop) are built above. The 2026-11-05
request to improve Crane enemy models supersedes the earlier mesh deferral; finish
one complete in-engine example before expanding the roster. A fourth material
pass, rideable loads, timers and counterweight crushes remain deferred.

**Agent review (2026-10-29, v0.39.0; proposals, not player verdicts):** all
12 rooms were seen, but Crown was not cleared on the continuous route; Office
and Cache were brief room-start views. The Long Arm and fresh Freight drop used
separate room-start fixtures. Inputs, screenshots and limits are recorded in
`reference/crane_review_20261029.json`. Prioritize:

1. **Enemy rendering and readability.** A Crown enemy appeared bright magenta
   before either sampled enemy lost HP, and again across later combat frames.
   Identify the species and distinguish palette/binding defects from a status
   effect in DeSmuME and melonDS. Then improve contrast, silhouettes, tells,
   hit reactions and recovery at native scale; one complete enemy presentation
   remains the gate before roster-wide art or animation work.
2. **Visible crane delivery.** The fresh Freight trigger fired on the upper
   deck, but the landing and opening were not visible in sampled frames.
   Re-stage or gate the sequence for both upper and lower approaches without
   forcing player movement; check Dry Dock and Crown independently, including
   retries and saved revisits. The v0.39 burst can spawn far from its container;
   do not claim the crew visibly emerges until placement is proven.
3. **Encounter rhythm and space.** Give Maw, Spore and Ballast recognisable
   roles, teach them apart and then combine them in different room situations.
   In Gantry and Crown, clustered creatures and a tall crate wall made the fight
   hard to read and escape. Test spacing, pursuit across elevations, counterplay
   and recovery before tuning HP or crowd size. The agent's losses do not prove
   unfair balance.
4. **Distinct rooms.** Keep the harbour skyline and connected ring. Make Quay a
   clear arrival, Freight an unmistakable cargo exchange, Warren a readable
   container maze, Dry Dock recognisably a ship, Engine a working power room,
   Shaft a purposeful climb, and Gantry/Crown progressively more exposed. Use
   stronger foreground edges, silhouettes, landmarks and quieter spaces instead
   of another uniform recolour. Preserve the Office save and Cache reward.
5. **A more legible finale.** The open cyan motor reads, but the hoist still
   resembles a small wall box; stage the crane arm, phases and victory aftermath
   so the encounter has a stronger identity. Its two stacked native health-bar
   sections drain in sequence and could use a clearer explanation or single
   visual. Keep safe lanes and real combo openings; test both suits before
   changing timing or damage. Give the return path a satisfying aftermath.
6. **Navigation and feedback.** The Engine lever changed the map objective only
   after leaving the room in this run. Reproduce and refresh it immediately if
   confirmed. Make the current room, shortcut and locked doors easy to interpret
   at DS scale. Several previously lab-failing doors were crossed manually under
   different conditions; diagnose the harness and remaining routes before
   declaring a player-facing blockage.
7. **Sound and finish.** Review actual mixed enemy tells, attacks, crane impacts
   and music alongside motion; this review did not listen to the audio. Confirm
   rewards, optional Cache, checkpoint/retry, both suits and hardware pacing in
   a continuous route before claiming the chapter is fun or balanced.

### Creature presentation

**Status:** One complete example (Rail Skitter) shipped; verdict open. If the
player accepts its normal-speed motion, silhouette and mixed audio, apply the
same approach to Warden, Eye and Conductor one species at a time, each with
distinct patterns, voice and complete hurt, knockdown, get-up and death. If
Skitter fails, fix it first.

## Acceptance for any future release

- **Gameplay:** native movement/collision, fair contacts, meaningful combos and
  R exits, both forms viable, complete enemy lifecycles in mixed terrain.
- **Presentation:** native-scale, normal-speed footage and mixed audio before
  expanding an example. Clearability and counters do not decide fun.
- **Persistence:** purchases, dependencies, rewards, story abilities and earned
  clears survive retries and fresh Continue on copied latest batteries.
- **Composition:** changed-byte scope, real-input doors for changed rooms and
  broad controls on one stable candidate, published through the guarded flow.
- **Player confirmation:** recorded separately from agent results.

## Idea backlog

Ideas the player may want later. None is scheduled; ask before starting one.

| Idea | What it needs first |
|---|---|
| Prices and balance pass | v0.35.1 moderately raises Black prices after player feedback: nine rows total 1,300 XP, full fourteen-row budget 2,450 XP; player reviews campaign affordability |
| Third suit (Scarlet Spider Ben/Kaine, Raimi, classic symbiote) | Player request; no suit selector or migration exists |
| Downtown Grid/Lost Lab, Residential Skyline Run, Hive Quarantine Heart | Audit current flags/storage first; Hive stays post-story |
| Midnight Express, gauntlets, timed replays, collectibles | Backlog only; not required by current chapters |
| Moving trains, rideable loads, changing platforms | A complete native collision/ownership prototype |
| Cross-room timers/pursuit, broader music routing | Lifecycle and audio channel-budget evidence |
| More Red skills or extra stat rows | Not planned: Red's list is final |

## Player feedback log


Newest first. Record each new verdict here the day it is given.

| Date / build | Player said | What it decided |
|---|---|---|
| 2026-11-29, v0.44.0 | Start Talon Line while I playtest. | Begin the private Talon Line candidate while the player tries the published build. |
| 2026-11-17, v0.43.0 | Will test Relentless Pursuit later. Start Rundown now. | Rundown is the next 2099 slice. Pursuit feedback remains open. |
| 2026-11-17, v0.42.0 | Implement the next 2099 skill, replacing Talon Pounce. | Relentless Pursuit is available in v0.43.0 for the player trial. The verdict is open. |
| 2026-11-13, v0.42.0 | Agreed to try the ground evade follow-up and asked for a docs handoff before implementation. | Trial the one-dodge ground string follow-up in the same slot. Implement it in a new session. |
| 2026-11-12, v0.42.0 | Most changes are good. A is faster and chains better than Talon Pounce, which feels slow, clunky and one-off. Holding Y slightly too long interrupts normal ground strings. | Player rejected Talon Pounce and preferred exploring a ground evade follow-up. |
| 2026-11-06, v0.41.0 | Implement the next 2099 skill. Luna must rate look and feel at least 8/10 | Talon Pounce ships in v0.42.0 after Luna rates look 8.1/10 and in-engine feel 8.0/10. The player's in-game verdict is open |
| 2026-11-06, v0.40.0 | Implement the next 2099 skill. Luna must score its look and feel at least 8/10 | Freefall ships in v0.41.0 after Luna rates look 8.5/10 and in-engine feel 8.2/10. The player's in-game verdict is open |
| 2026-11-05, v0.40.0 | Improve the Crane Row enemy models using Blender; a Luna agent must rate the work at least 8/10 before completion | In progress. Ballast has an 8/10 interim still-image score; the full roster and presentation gate remain open |
| 2026-11-04, unpublished candidate `bf9b63a9` | Both short Freight-drop clips sound good in the game mix | Player-approved those sampled cargo sounds; enemy audio, gameplay, visuals and the complete mix still await player judgment |
| 2026-10-29, v0.39.0 | Improve Crane Row using these priorities, starting with the magenta enemy and Freight cargo visibility; an independent 6.1 Terra agent must rate the improvements at least 8/10 before completion | v0.40.0 ships the scoped color and delivery changes; Terra scored 8.0/10. Audio clips were accepted; visual and gameplay verdicts remain open |
| 2026-10-29, v0.39.0 | Play through Crane Row and analyze potential improvements across enemies, visuals, map and everything else | Agent review and ranked proposals above; no new player quality verdict or implementation request |
| 2026-10-28, v0.38.0 Boarding preview | Looks pretty good. Sound is bad, but it is the Conductor effect and a separate issue; do not worry about it here | Preview motion accepted; existing Conductor sound quality deferred. Terra closes its six-metric gate at 8.0..8.5. In-game feel and campaign balance remain unconfirmed |
| 2026-10-28, v0.37.0 Meteor Catch | Tested the previous skill (called meteor crash); feels pretty good overall. Build the next 2099 skill; GPT-6.1 Terra decides metrics and must rate every one at least 8/10. Publish all previous work to GitHub first | Prior commits pushed through 28620b1 before implementation. Meteor Catch's overall feel is player-confirmed. Boarding with Wing Ripper is next in the approved build order; v0.38.0 closes its six-metric gate after the later accepted playback preview |
| 2026-10-28, v0.37.0 | Also improve the Crane Row map: it looks too weird and the rooms do not properly connect; make it similar to the base game map | Ring map with touching rooms and necks (ships in v0.39.0, agent-tested only); no player verdict |
| 2026-10-28, v0.37.0 | Go through Crane Row and make it as cool and fun as possible; it feels lame and a worse Midnight Line | Opus advisor review; first slice is the Long Arm three-act fight and boss meter (ships in v0.39.0, agent-tested only). Crane cargo drops and the harbour backdrop followed in the same release; the room ramp remains a proposal; no player verdict |
| 2026-10-27, v0.36.0 Reel In | Tested Reel In; feels great. Implement the next skill with a GPT-6.1 Terra reviewer creating criteria; every metric must reach 8/10 | Reel In player-confirmed. v0.37.0 ships Meteor Catch after Terra scores presentation/feel/lean 8.0 and gameplay/correctness/evidence 8.5, with no must-fix findings. Meteor Catch remains player-unconfirmed |
| 2026-10-26, after v0.35.2 | Implement the next 2099 skill; make it fun/impressive; a subagent must review and score it at least 8/10 before completion | v0.36.0 ships Reel In on airborne Up+A. Independent weighted score 8.53/10: presentation 8.2, feel 8.4, correctness9.0, evidence 8.5; no must-fix issue. Its overall and separate presentation/feel gates pass. Agent-tested; no new player verdict implied |
| 2026-10-25, v0.35.1 Sky Rake finisher | Enemy gets kicked behind Spider-Man instead of landing slightly ahead | v0.35.2 biases the accepted light-target launch toward a three-unit forward landing while retaining native vertical launch and collision. Player confirmation is pending; no emulator check ran for this follow-up |
| 2026-10-25, v0.35.0 Sky Rake | Animation looks bad; feel is okay but can improve. Skills are priced too low. Rework Sky Rake until an independent sub-agent rates both look and feel at least 8/10 | v0.35.1 ships open, connected descending/rising claws and a clear heel kick; independent look/feel 8/10 each. Sky Rake 150 XP, nine Black rows 1,300; purchases retained. Player verdict pending |
| 2026-10-25, v0.34.2 Web Yank | Liked Web Yank; feels much better on Down+A. Implement the next 2099 ability and balance prices for fourteen skills so the kit is affordable | Sky Rake next; 1,600 XP total Black-kit budget, 50..200 XP per row; preserve existing purchases |
| 2026-10-25, v0.34.1 Web Yank | Pull feels better; blue marker is misplaced, close slap spam is silly, X is awkward in combos. Remove upward yank. Pure pull: choose Y or Talon Lift afterward; use combat combinations and pull up to five at once | Ground Down+A for pure five-target Web Yank; no close slap, automatic rake or launch. X stays native; preserve air Down+A and other A follow-ups; retire Heavy Line's extra-target/arrival-hit proposal |
| 2026-10-24, v0.34.0 Web Yank | Clunky and buggy; the way it yanks and places enemies feels really bad and limp | Rework the pull, arrival and impact before any further Hunter slice; quality remains player-unconfirmed |
| 2026-10-24, 2099 rev. 3 | Revision 3 is good. Shockwave Talons at tier 3+; tier 5 gets a little life steal because 2099 scraps and takes more damage; give every tier a visible upgrade, maybe a red glow at tier 5 | Approved for a later implementation session; Feeding Frenzy and tier visuals added |
| 2026-10-24, 2099 rev. 2 | X for webs is fine and the kit is liked; remove Collar Toss and Lariat; add a skill that rewards a full combo meter | Revision 3: 14 skills, Apex Predator added |
| 2026-10-23, imported Hunter rev. 3 | Prioritize all changes from claude/zen-clarke-p0wo8j; they may override existing work | That branch's design/policy is authoritative; superseded local proposals stay archived |
| 2026-10-23, v0.33.1 / imported Hunter rev. 3 | Pull GitHub changes and start the new 2099 skills | Merge both histories, retain the verified local build and start Web Yank pipeline proof |
| 2026-10-23, 2099 rev. 1 | Better, but pin/pound dominates; pins fail on bosses; no webbing; no air combos; add as many rows as needed within the 2D mob/boss brawler | Revision 2: four pillars, Boarding, webs on X |
| 2026-10-23 | Make Black play like Across the Spider-Verse's Miguel and make it fun | Hunter direction replaces the comic-style juggle proposal |
| 2026-10-22, v0.30.3 | Vortex is boring; keep it conditional on cocoons. The boss fights well but needs a larger symbiote war-machine body, one boss bar and a low-HP damage fix | v0.31.0 ships all three; verdict open |
| 2026-10-22, v0.30.2 | Terminal enemies render white | v0.30.3 compact atlas fixes the sampled crowd |
| 2026-10-22, v0.30.1 | 2099 liked overall; match the movie reference; remove the red web cape | v0.30.2 cape-free movie look; visual verdict open |
| 2026-10-22, v0.30.0 | Good start; cape and forearm blades look bad; add Spider-Verse muscle | v0.30.1 sculpt and blade placement |
| 2026-10-19, v0.27 | Combos only slightly better; boss too easy and idle; ramp not felt; remove two save rooms; fix map order | v0.28 addresses these; no v0.28 verdict |
| 2026-10-19, v0.26 | Harder mobility welcome; blanket stagger suppression blocked combos | v0.27 restores hurt openings |
| 2026-10-18, v0.25 | Boss lacked pressure responses; monsters seemed silent | v0.26 adds responses and audio evidence |
| 2026-10-18, v0.24 | Keep the environment and enemy direction; rigid motion, poor SFX and a slow, easy boss rejected | v0.25-v0.27 motion, sound and anatomy |
| 2026-10-18, v0.23 | Unconvincing hits, odd animation, recognizable voices, repetitive rooms rejected | v0.24 contact, lifecycle, audio and room fixes |
| v0.2-v0.4 | Keep responsive cancels, continuous movement and crowd play; Snap Sweep and Web Vault work | Early praise does not approve later revisions |

## Historical designs

Retired designs live byte for byte in the verified archive. They are context,
not a second plan; later decisions above win.

```powershell
python tools/doc_archive.py list roadmap
python tools/doc_archive.py read docs/TASM_ROADMAP-2026-10-24.md --toc
python tools/doc_archive.py read RETIRED_2099_DESIGNS.md --toc
python tools/doc_archive.py read docs/TASM_ROADMAP.md --section 'Spider-Man 2099'
```

To retire a section, archive the file first:
`python tools/doc_archive.py add <unique-name> --from <file> --title <title> --date <YYYY-MM-DD>`.
