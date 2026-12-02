// Private, stateless Talon Line trial over v0.44.0.  The native state machine,
// input queue, node selection, Pursuit, repeats and resource ownership remain
// authoritative. ROUTES is two packed {SCA,GMB,GAB} Glob indices, for nodes
// 9 and 10. Only a current node10 hit on a positively identified grounded
// common enemy is converted to floor drag; all other receivers are native.
 b animation
 b contact
 b think
 b repeat_gate
 b update_entry
 b rear_selected
 b no_auto_advance
 b heavy_hit

// At 02070484, r4 is the player motion and the native action-record result
// is in r0. The saved native resource fields are at the same offsets used by
// Sky Rake's established 02070484 chain. Preserve original flags and words.
animation:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 push {r3,r12}
 cmp r0,#0
 beq animation_out
 mov r0,r4
 bl heavy_route
 cmp r0,#4
 beq animation_route
 mov r0,r4
 bl active
 cmp r0,#0
 bne animation_route
 mov r0,r4
 bl rear_active
 cmp r0,#0
 beq animation_out
animation_route:
 sub r0,r0,#1
 add r0,r0,r0,lsl #1
 ldr r1,lit11_tl
 add r1,r1,r0,lsl #2
 ldr r0,[r1]
 str r0,[sp,#0x4c]
 ldr r0,[r1,#4]
 str r0,[sp,#0x58]
 ldr r0,[r1,#8]
 str r0,[sp,#0x5c]
animation_out:
 pop {r3,r12}
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b OLD_ANIMATION

// Chained at native ReceiveHit dispatch: only the exact original GMB kind
// from node10 is eligible. Attacker cells may be in ARM DTCM as well as RAM.
contact:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 push {r3,r12}
 mov r0,sp
 bl heavy_pre
 ldr r2,[sp,#16]
 ldr r3,[sp]
 ldr r0,[r3]
 cmp r0,#HOOK_KIND
 cmpne r0,#19
 bne contact_out
 mov r0,r2
 bl cell_ok
 cmp r0,#0
 beq contact_out
 ldr r0,[r2]
 bl ram_ok
 cmp r0,#0
 beq contact_out
 ldr r0,[r2]
 ldr r0,[r0,#0x30]
 ldr r1,[sp]
 ldr r1,[r1]
 cmp r1,#19
 beq contact_rear
 bl active_committed
 cmp r0,#2
 bne contact_out
 b contact_receive
contact_rear:
 bl rear_active_committed
 cmp r0,#3
 bne contact_out
contact_receive:
 adr r4,receive_hook
contact_out:
 pop {r3,r12}
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b OLD_CONTACT

// Called per native collision. Default to the native receiver. Only the exact
// Brute/Skitter configs with a fresh registry entry, reciprocal motion and
// positive floor contact can become kind 0x26. No victim pointer is retained.
receive_hook:
 push {r4-r8,lr}
 sub sp,sp,#0x80
 mov r4,r0
 mov r5,r1
 mov r6,r2
 mov r7,r3
 sub r8,r5,#8
 // A single lease owns one collision. Other victims keep the native hit.
 ldr r0,lit12_tl
 ldr r0,[r0,#16]
 cmp r0,#0
 cmpne r0,r8
 bne receive_native
 mov r0,r8
 bl 0x02152c68
 cmp r0,#0
 beq receive_native
 ldr r0,[r8]
 ldr r1,lit2_tl
 cmp r0,r1
 bne receive_native
 ldr r0,[r8,#0x40]
 ldr r1,lit4_tl
 cmp r0,r1
 beq receive_config_ok
 ldr r1,lit6_tl
 cmp r0,r1
 bne receive_native
receive_config_ok:
 ldr r0,[r8,#0x44]
 cmp r0,#0
 ble receive_native
 ldr r8,[r8,#0x30]
 mov r0,r8
 bl ram_ok
 cmp r0,#0
 beq receive_native
 ldr r0,[r8]
 sub r1,r5,#8
 cmp r0,r1
 bne receive_native
 ldr r0,[r8,#0x2ac]
 cmp r0,#0
 ble receive_native
 // Copy both records onto this invocation's stack, preserving native HP and
 // preventing a converted kind from leaking to the next receiver.
 ldr r0,[sp,#0x98]
 str r0,[sp]
 mov r0,#0
copy_info:
 ldr r1,[r7,r0]
 add r2,sp,#0x10
 add r2,r2,r0
 str r1,[r2]
 add r0,r0,#4
 cmp r0,#0x40
 blo copy_info
 ldr r2,[r7,#16]
 mov r0,#0
copy_contact:
 ldr r1,[r2,r0]
 add r3,sp,#0x50
 add r12,r3,r0
 str r1,[r12]
 add r0,r0,#4
 cmp r0,#0x20
 blo copy_contact
 str r3,[sp,#0x20]
 mov r0,#0x26
 str r0,[sp,#0x10]
 str r0,[sp,#0x64]
 mov r0,r4
 mov r1,r5
 mov r2,r6
 add r3,sp,#0x10
 ldr r12,[r5]
 ldr r12,[r12,#0x40]
 blx r12
 // Only an accepted, still-live light receiver gets a bounded physical pull.
 // Native collision owns position and no victim identity is retained.
 ldr r0,[r4]
 cmp r0,#4
 bne receive_return
 sub r0,r5,#8
 bl 0x02152c68
 cmp r0,#0
 beq receive_return
 sub r0,r5,#8
 ldr r1,[r0,#0x44]
 cmp r1,#0
 ble receive_return
 ldr r1,[r0,#0x30]
 cmp r1,r8
 bne receive_return
 ldr r1,[r8]
 cmp r1,r0
 bne receive_return
 ldr r0,[r6]
 bl ram_ok
 cmp r0,#0
 beq receive_return
 ldr r0,[r6]
 ldr r1,[r0,#0x30]
 mov r0,r1
 bl ram_ok
 cmp r0,#0
 beq receive_return
 ldr r1,[r6]
 ldr r1,[r1,#0x30]
 ldr r2,[r1]
 ldr r0,[r6]
 cmp r2,r0
 bne receive_return
 ldr r0,[r1,#0x7c]
 ldr r1,[r1,#0x160]
 add r0,r0,r1
 ldr r1,[r8,#0x7c]
 ldr r2,[r8,#0x160]
 add r1,r1,r2
 cmp r0,r1
 movgt r1,#0x4000
 movlt r1,#0x4000
 rsblt r1,r1,#0
 beq receive_return
 sub r0,r5,#8
 str r1,[r0,#0x18]
 // A short lease bounds this one accepted victim's native-physics slide.
 ldr r2,lit12_tl
 str r0,[r2,#16]
 str r8,[r2,#20]
 str r1,[r2,#24]
 ldr r0,[r6]
 str r0,[r2,#32]
 ldr r0,[r0,#0xe8]
 ldr r0,[r0,#-12]
 str r0,[r2,#28]
 mov r0,#0
 str r0,[r2,#36]
 b receive_return
receive_native:
 ldr r0,[sp,#0x98]
 str r0,[sp]
 mov r0,r4
 mov r1,r5
 mov r2,r6
 mov r3,r7
receive_call:
 ldr r12,[r5]
 ldr r12,[r12,#0x40]
 blx r12
receive_return:
 add sp,sp,#0x80
 pop {r4-r8,pc}

// Run at the established player update hook. Revalidate registry identity,
// actor/motion/config and room before touching the lease. Never move positions.
update_entry:
 push {r0-r8,r12,lr}
 sub sp,sp,#4
 mrs r8,cpsr
 mov r0,r4
 bl bound_drag
 mov r0,r4
 bl advance_line
 msr cpsr_f,r8
 add sp,sp,#4
 pop {r0-r8,r12,lr}
 b OLD_UPDATE

// Light, animation-synchronous forward steps use native horizontal velocity.
// The update site is shared; active_committed validates the player/form/node.
// Never erase an external velocity or write position; native collision remains.
advance_line:
 push {r4-r6,lr}
 mov r4,r0
 ldr r0,lit12_tl
 ldr r0,[r0,#96]
 cmp r0,#2
 beq advance_done
 mov r0,r4
 bl ram_ok
 cmp r0,#0
 beq advance_done
 ldr r0,[r4]
 ldr r1,lit1_tl
 cmp r0,r1
 bne advance_done
 ldr r0,[r4,#0x30]
 bl active_committed
 cmp r0,#1
 bne advance_done
 ldr r5,[r4,#0x30]
 ldr r0,[r5,#0x178]
 cmp r0,#2
 bls advance_pulse
 cmp r0,#5
 blo advance_clear
 cmp r0,#7
 bls advance_pulse
 cmp r0,#10
 blo advance_clear
 cmp r0,#12
 bhi advance_clear
advance_pulse:
 ldr r0,[r5,#0x180]
 cmp r0,#1
 moveq r6,#0x800
 movne r6,#0x800
 rsbne r6,r6,#0
 ldr r0,[r4,#0x18]
 cmp r0,#0
 beq advance_set
 cmp r0,r6
 bne advance_done
advance_set:
 str r6,[r4,#0x18]
 b advance_done
advance_clear:
 ldr r0,[r4,#0x18]
 cmp r0,#0x800
 beq advance_zero
 cmn r0,#0x800
 bne advance_done
advance_zero:
 mov r0,#0
 str r0,[r4,#0x18]
advance_done:
 pop {r4-r6,pc}

bound_drag:
 push {r4-r8,lr}
 mov r4,r0
 ldr r5,lit12_tl
 ldr r6,[r5,#16]
 cmp r6,#0
 beq bound_done
 ldr r0,[r5,#32]
 cmp r0,r4
 beq bound_owner
 // The victim can continue moving while the player is in hitstop; inspect
 // on its own update too, but only through the validated current owner.
 cmp r6,r4
 bne bound_foreign
 mov r4,r0
 mov r0,r4
 bl ram_ok
 cmp r0,#0
 beq bound_clear
 ldr r0,[r4]
 ldr r1,lit1_tl
 cmp r0,r1
 bne bound_clear
 b bound_owner
bound_foreign:
 // Character::Update is shared; foreign NPC ticks cannot clear our lease.
 // A different valid player actor indicates scene/actor replacement.
 mov r0,r4
 bl ram_ok
 cmp r0,#0
 beq bound_done
 ldr r0,[r4]
 ldr r1,lit1_tl
 cmp r0,r1
 bne bound_done
 b bound_clear
bound_owner:
 mov r0,r6
 bl 0x02152c68
 cmp r0,#0
 beq bound_clear
 ldr r0,[r6]
 ldr r1,lit2_tl
 cmp r0,r1
 bne bound_clear
 ldr r0,[r6,#0x40]
 ldr r1,lit4_tl
 cmp r0,r1
 beq bound_config
 ldr r1,lit6_tl
 cmp r0,r1
 bne bound_clear
bound_config:
 ldr r0,[r6,#0x44]
 cmp r0,#0
 ble bound_clear
 ldr r7,[r6,#0x30]
 ldr r0,[r5,#20]
 cmp r7,r0
 bne bound_clear
 mov r0,r7
 bl ram_ok
 cmp r0,#0
 beq bound_clear
 ldr r0,[r7]
 cmp r0,r6
 bne bound_clear
 // Stop writing if a later hit or enemy action has taken ownership.
 ldr r0,[r7,#0x1f8]
 bl ram_ok
 cmp r0,#0
 beq bound_clear
 ldr r0,[r7,#0x1f8]
 ldr r1,[r0,#0x44]
 cmp r1,r6
 bne bound_clear
 ldr r0,[r0,#0x14]
 cmp r0,#45
 cmpne r0,#48
 cmpne r0,#49
 bne bound_clear
 ldr r0,[r4,#0xe8]
 ldr r1,lit0_tl
 cmp r0,r1
 blo bound_stop
 bl ram_ok
 cmp r0,#0
 beq bound_stop
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#28]
 cmp r0,r1
 bne bound_stop
 ldr r0,[r4,#0x30]
 bl active_committed
 cmp r0,#2
 beq bound_active
 ldr r0,[r4,#0x30]
 bl rear_active_committed
 cmp r0,#3
 bne bound_stop
bound_active:
 ldr r0,[r5,#36]
 add r0,r0,#1
 str r0,[r5,#36]
 cmp r0,#30
 bhi bound_stop
 ldr r0,[r4,#0x30]
 ldr r1,[r0,#0x7c]
 ldr r0,[r0,#0x160]
 add r1,r1,r0
 ldr r0,[r7,#0x7c]
 ldr r2,[r7,#0x160]
 add r0,r0,r2
 sub r0,r0,r1
 ldr r1,[r5,#24]
 cmp r1,#0
 bgt bound_from_left
 cmn r0,#0x2000
 ble bound_stop
 b bound_done
bound_from_left:
 cmp r0,#0x2000
 bge bound_stop
 b bound_done
bound_stop:
 // A later system may have replaced the original pull. Never erase velocity
 // now pointing away from the recorded pull direction.
 ldr r0,[r6,#0x18]
 ldr r1,[r5,#24]
 cmp r1,#0
 bgt bound_stop_positive
 cmp r0,#0
 bgt bound_clear
 b bound_stop_owned
bound_stop_positive:
 cmp r0,#0
 blt bound_clear
bound_stop_owned:
 mov r0,#0
 str r0,[r6,#0x18]
bound_clear:
 mov r0,#0
 str r0,[r5,#16]
bound_done:
 pop {r4-r8,pc}
lit0_tl: .word 0x0200000c
lit1_tl: .word 0x0212e3f0
lit2_tl: .word 0x021301d0
lit3_tl: .word 0x021352a4
lit4_tl: .word 0x02137840
lit5_tl: .word 0x02145a48
lit6_tl: .word 0x0215a430
lit7_tl: .word 0x0215a52c
lit8_tl: .word 0x023ffc00
lit9_tl: .word 0x027e0000
lit10_tl: .word 0x027ffffc
lit11_tl: .word ROUTES
lit12_tl: .word STATE

// First queued plain Y during node9 is classified once. An early press keeps
// Poison's native repeat; a press after the original node9 window is carried
// to node10 when this longer authored phrase finishes. The cutoff is a trial
// calibration (clock 9), not a claim about every hitstop scenario.
think:
 push {r0-r8,r12,lr}
 sub sp,sp,#4
 mrs r8,cpsr
 mov r4,r0
 bl rear_track
 mov r0,r4
 bl heavy_track
 ldr r5,lit12_tl
 ldr r0,[r4,#0x44]
 mov r6,r0
 bl ram_ok
 cmp r0,#0
 beq think_clear
 ldr r0,[r6,#0x30]
 bl active_committed
 cmp r0,#1
 bne think_clear
 ldr r0,[r6,#0x30]
 ldr r0,[r0,#0x1f8]
 cmp r0,r4
 bne think_clear
 ldr r0,[r5]
 cmp r0,r6
 bne think_reset
 ldr r0,[r5,#4]
 cmp r0,r4
 bne think_reset
 ldr r0,[r6,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#8]
 cmp r0,r1
 beq think_input
think_reset:
 str r6,[r5]
 str r4,[r5,#4]
 ldr r0,[r6,#0xe8]
 ldr r0,[r0,#-12]
 str r0,[r5,#8]
 mov r0,#0
 str r0,[r5,#12]
think_input:
 ldr r0,[r5,#12]
 cmp r0,#0
 bne think_retain
 ldr r1,lit5_tl
 ldrh r0,[r1,#6]
 tst r0,#0x800
 beq think_out
 ldrh r0,[r1,#2]
 tst r0,#0xf0
 bne think_out
 ldr r0,[r6,#0x30]
 ldr r1,[r0,#0x254]
 cmp r1,#66
 bne think_out
 ldr r0,[r0,#0x178]
 cmp r0,#9
 movlt r0,#1
 movge r0,#2
 str r0,[r5,#12]
think_retain:
 mov r0,r4
 bl retain_plain_y
 b think_out
think_clear:
 mov r0,#0
 str r0,[r5]
 str r0,[r5,#12]
think_out:
 msr cpsr_f,r8
 add sp,sp,#4
 pop {r0-r8,r12,lr}
 b OLD_THINK

// Keep only the already-queued neutral Y alive until the longer authored
// phrase reaches its native repeat gate. Based on Pursuit's queue iterator;
// does not synthesize, reorder or consume commands.
retain_plain_y:
 push {r4-r7,lr}
 sub sp,sp,#20
 add r4,r0,#0x28
 ldr r7,[r4,#4]
 cmp r7,#64
 bhi retain_done
 mov r6,#0
retain_loop:
 cmp r6,r7
 bhs retain_done
 mov r0,sp
 mov r1,r4
 mov r2,r6
 bl 0x020d02d8
 ldr r0,[sp,#16]
 ldr r1,[r0]
 cmp r1,#1
 bne retain_next
 ldr r1,[r0,#8]
 ldr r1,[r1,#4]
 cmp r1,#8
 bne retain_next
 ldr r1,[r0,#4]
 cmp r1,#3
 movlo r1,#3
 strlo r1,[r0,#4]
 b retain_done
retain_next:
 add r6,r6,#1
 b retain_loop
retain_done:
 add sp,sp,#20
 pop {r4-r7,pc}

// r8 is the native AttackBlocker controller; r5 is the native eligibility.
// Do not consume Y. Return the native no-transition sentinel so the later
// native AttackTransition consumes it and advances node9 to node10.
repeat_gate:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 // Heavy's two-contact phrase ends here. A queued Y stays in the native
 // queue and starts a fresh ordinary string; no repeat or heavy hook.
 ldr r0,lit12_tl
 ldr r1,[r0,#96]
 cmp r1,#2
 bne repeat_check_native
 ldr r1,[r0,#68]
 cmp r1,r8
 bne repeat_check_native
 ldr r1,[r8,#0x80]
 cmp r1,#9
 bne repeat_check_native
 mov r1,#0
 str r1,[r8,#0x80]
 strb r1,[r8,#0x90]
 str r1,[r0,#96]
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b 0x020b572c
repeat_check_native:
 cmp r5,#0
 beq repeat_native
 ldr r0,lit12_tl
 ldr r1,[r0,#4]
 cmp r1,r8
 bne repeat_native
 ldr r1,[r0,#12]
 mov r2,#0
 str r2,[r0,#12]
 cmp r1,#2
 bne repeat_native
 ldr r1,[r8,#0x44]
 ldr r2,[r0]
 cmp r1,r2
 bne repeat_native
 ldr r1,[r8,#0x80]
 cmp r1,#9
 bne repeat_native
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b 0x020b572c
repeat_native:
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 cmp r5,#0
 b 0x020b54cc

// The native repeat count increments on every authored contact. Three hits
// would trip the native >2 auto-advance even with no Y queued. Only our
// owned node9 phrase bypasses this automatic path; real queued input and the
// native early Poison repeat have already been evaluated before this site.
no_auto_advance:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 ldr r0,[r8,#0x44]
 bl ram_ok
 cmp r0,#0
 beq no_auto_native
 ldr r0,[r8,#0x44]
 ldr r0,[r0,#0x30]
 bl active_committed
 cmp r0,#1
 bne no_auto_native
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b 0x020b572c
no_auto_native:
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 ldrb r0,[r8,#0x93]
 lsl r0,r0,#24
 asr r0,r0,#24
 b 0x020b5698

// Private heavy evidence: STATE+64..96. At native contact dispatch capture
// only node7 kind2 against exact Conductor; the paired return hook arms this
// evidence only when that same dispatch returns result4 and HP really fell.
heavy_pre:
 push {r4-r11,lr}
 sub sp,sp,#4
 mov r11,r0
 ldr r0,[r11,#20]
 ldr r0,[r0]
 cmp r0,#2
 bne heavy_pre_done
 ldr r6,[r11,#16]
 mov r0,r6
 bl cell_ok
 cmp r0,#0
 beq heavy_pre_done
 ldr r4,[r6]
 mov r0,r4
 bl ram_ok
 cmp r0,#0
 beq heavy_pre_done
 ldr r7,[r4,#0x30]
 mov r0,r7
 bl ram_ok
 cmp r0,#0
 beq heavy_pre_done
 ldr r5,[r7,#0x1f8]
 mov r0,r5
 bl rear_actor
 cmp r0,r4
 bne heavy_pre_done
 ldr r0,[r5,#0x14]
 cmp r0,#46
 bne heavy_pre_done
 ldr r0,[r5,#0x80]
 cmp r0,#7
 bne heavy_pre_done
 ldr r0,[r7,#0x254]
 cmp r0,#64
 bne heavy_pre_done
 ldr r8,lit12_tl
 mov r0,#0
 str r0,[r8,#92]
 str r0,[r8,#96]
 ldr r9,[r11,#12]
 sub r9,r9,#8
 mov r0,r9
 bl 0x02152c68
 cmp r0,#0
 beq heavy_pre_done
 ldr r0,[r9]
 ldr r1,lit2_tl
 cmp r0,r1
 bne heavy_pre_done
 ldr r10,[r9,#0x40]
 ldr r1,lit7_tl
 cmp r10,r1
 bne heavy_pre_done
 ldr r0,[r9,#0x44]
 cmp r0,#0
 ble heavy_pre_done
 str r0,[r8,#88]
 ldr r10,[r9,#0x30]
 mov r0,r10
 bl ram_ok
 cmp r0,#0
 beq heavy_pre_done
 ldr r0,[r10]
 cmp r0,r9
 bne heavy_pre_done
 str r4,[r8,#64]
 str r5,[r8,#68]
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 str r0,[r8,#72]
 str r9,[r8,#76]
 str r10,[r8,#80]
 ldr r0,[r9,#0x40]
 str r0,[r8,#84]
 add r0,r11,#32
 str r0,[r8,#92]
heavy_pre_done:
 add sp,sp,#4
 pop {r4-r11,pc}

// Site 0207862C: same native dispatch frame as heavy_pre. No built hits and no
// retained stale target dereference: kit_fresh and exact motion/config first.
heavy_hit:
 push {r0-r8,r12,lr}
 mrs r8,cpsr
 ldr r4,lit12_tl
 ldr r0,[r4,#92]
 add r1,sp,#44
 cmp r0,r1
 bne heavy_hit_done
 mov r0,#0
 str r0,[r4,#92]
 ldr r0,[sp,#128]
 cmp r0,#4
 bne heavy_hit_done
 ldr r5,[r4,#76]
 mov r0,r5
 bl 0x02152c68
 cmp r0,#0
 beq heavy_hit_done
 ldr r0,[r5,#0x30]
 ldr r1,[r4,#80]
 cmp r0,r1
 bne heavy_hit_done
 ldr r1,[r0]
 cmp r1,r5
 bne heavy_hit_done
 ldr r0,[r5,#0x40]
 ldr r1,[r4,#84]
 cmp r0,r1
 bne heavy_hit_done
 ldr r0,[r5,#0x44]
 cmp r0,#0
 ble heavy_hit_done
 ldr r1,[r4,#88]
 cmp r0,r1
 bge heavy_hit_done
 ldr r0,[sp,#52]
 ldr r1,[r4,#64]
 cmp r0,r1
 bne heavy_hit_done
 ldr r0,[r4,#68]
 bl rear_actor
 ldr r1,[r4,#64]
 cmp r0,r1
 bne heavy_hit_done
 ldr r0,[r4,#68]
 ldr r1,[r0,#0x14]
 cmp r1,#46
 bne heavy_hit_done
 ldr r1,[r0,#0x80]
 cmp r1,#7
 bne heavy_hit_done
 ldr r0,[r4,#64]
 ldr r0,[r0,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r4,#72]
 cmp r0,r1
 bne heavy_hit_done
 mov r0,#1
 str r0,[r4,#96]
heavy_hit_done:
 msr cpsr_f,r8
 pop {r0-r8,r12,lr}
 b OLD_HIT

// Revalidate the accepted target at each owner think; no raw target pointer is
// used until its registry entry and reciprocal motion/config still match.
heavy_track:
 push {r4-r8,lr}
 mov r4,r0
 ldr r5,lit12_tl
 ldr r0,[r5,#96]
 cmp r0,#0
 beq heavy_track_done
 ldr r0,[r5,#68]
 cmp r0,r4
 bne heavy_track_clear
 mov r0,r4
 bl rear_actor
 ldr r1,[r5,#64]
 cmp r0,r1
 bne heavy_track_clear
 ldr r0,[r0,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#72]
 cmp r0,r1
 bne heavy_track_clear
 ldr r6,[r5,#76]
 mov r0,r6
 bl 0x02152c68
 cmp r0,#0
 beq heavy_track_clear
 ldr r0,[r6,#0x30]
 ldr r1,[r5,#80]
 cmp r0,r1
 bne heavy_track_clear
 ldr r1,[r0]
 cmp r1,r6
 bne heavy_track_clear
 ldr r0,[r6,#0x40]
 ldr r1,[r5,#84]
 cmp r0,r1
 bne heavy_track_clear
 ldr r0,[r6,#0x44]
 cmp r0,#0
 ble heavy_track_clear
 ldr r0,[r4,#0x14]
 cmp r0,#46
 beq heavy_track_string
 cmp r0,#0
 cmpne r0,#1
 bne heavy_track_clear
 ldrb r0,[r4,#0x90]
 cmp r0,#0
 beq heavy_track_clear
 b heavy_track_done
heavy_track_string:
 ldr r0,[r4,#0x80]
 cmp r0,#7
 cmpne r0,#9
 beq heavy_track_done
heavy_track_clear:
 mov r0,#0
 str r0,[r5,#96]
heavy_track_done:
 pop {r4-r8,pc}

// Route action66 to Heavy only if the accepted Conductor is still live,
// close and ahead. This lookup makes no range scan or new target selection.
heavy_route:
 push {r4-r8,lr}
 mov r4,r0
 bl active
 cmp r0,#1
 bne heavy_route_no
 ldr r5,lit12_tl
 ldr r0,[r5,#96]
 cmp r0,#1
 cmpne r0,#2
 bne heavy_route_no
 ldr r0,[r4]
 ldr r1,[r5,#64]
 cmp r0,r1
 bne heavy_route_no
 ldr r0,[r0,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#72]
 cmp r0,r1
 bne heavy_route_no
 ldr r0,[r4,#0x1f8]
 ldr r1,[r5,#68]
 cmp r0,r1
 bne heavy_route_no
 ldr r6,[r5,#76]
 mov r0,r6
 bl 0x02152c68
 cmp r0,#0
 beq heavy_route_no
 ldr r7,[r6,#0x30]
 ldr r0,[r5,#80]
 cmp r7,r0
 bne heavy_route_no
 ldr r0,[r7]
 cmp r0,r6
 bne heavy_route_no
 ldr r0,[r6,#0x40]
 ldr r1,[r5,#84]
 cmp r0,r1
 bne heavy_route_no
 ldr r0,[r6,#0x44]
 cmp r0,#0
 ble heavy_route_no
 ldr r0,[r4,#0x7c]
 ldr r1,[r4,#0x160]
 add r0,r0,r1
 ldr r1,[r7,#0x7c]
 ldr r2,[r7,#0x160]
 add r1,r1,r2
 sub r1,r1,r0
 ldr r0,[r4,#0x180]
 cmp r0,#1
 bne heavy_left
 cmp r1,#0
 blt heavy_route_no
 b heavy_side_checked
heavy_left:
 cmp r1,#0
 bgt heavy_route_no
 rsb r1,r1,#0
heavy_side_checked:
 cmp r1,#0xc000
 bgt heavy_route_no
 ldr r0,[r4,#0x80]
 ldr r1,[r4,#0x164]
 add r0,r0,r1
 ldr r1,[r7,#0x80]
 ldr r2,[r7,#0x164]
 add r1,r1,r2
 subs r1,r1,r0
 rsbmi r1,r1,#0
 cmp r1,#0x8000
 bgt heavy_route_no
 mov r0,#2
 str r0,[r5,#96]
 mov r0,#0
 str r0,[r5,#52]
 mov r0,#4
 pop {r4-r8,pc}
heavy_route_no:
 mov r0,#0
 pop {r4-r8,pc}

// Rear continuation token: armed only by the actual owned node9 phrase.
// Keep it during native grounded recovery while node9 stays alive; evade,
// hurt, form/room/owner change or expiry clear it. STATE+40..52 are private.
rear_track:
 push {r4-r8,lr}
 mov r4,r0
 ldr r5,lit12_tl
 ldr r0,[r5,#96]
 cmp r0,#2
 beq rear_clear
 mov r0,r4
 bl rear_actor
 mov r6,r0
 ldr r5,lit12_tl
 cmp r6,#0
 beq rear_clear
 ldr r7,[r6,#0x30]
 mov r0,r7
 bl active_committed
 cmp r0,#1
 bne rear_existing
 str r6,[r5,#40]
 str r4,[r5,#44]
 ldr r0,[r6,#0xe8]
 ldr r0,[r0,#-12]
 str r0,[r5,#48]
 mov r0,#1
 str r0,[r5,#52]
 b rear_track_done
rear_existing:
 ldr r0,[r5,#40]
 cmp r0,r6
 bne rear_clear
 ldr r0,[r5,#44]
 cmp r0,r4
 bne rear_clear
 ldr r0,[r6,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#48]
 cmp r0,r1
 bne rear_clear
 ldr r0,[r4,#0x80]
 cmp r0,#9
 bne rear_clear
 ldrb r0,[r4,#0x90]
 cmp r0,#0
 beq rear_clear
 ldr r0,[r5,#52]
 cmp r0,#2
 bne rear_wait
 ldr r0,[r4,#0x14]
 cmp r0,#47
 beq rear_track_done
 b rear_clear
rear_wait:
 cmp r0,#1
 bne rear_clear
 ldr r0,[r4,#0x14]
 cmp r0,#0
 cmpne r0,#1
 cmpne r0,#4
 cmpne r0,#6
 beq rear_track_done
rear_clear:
 mov r0,#0
 str r0,[r5,#40]
 str r0,[r5,#52]
rear_track_done:
 pop {r4-r8,pc}

// Entered after the native Back+Y decision has consumed Y; no interception of
// other directions, inputs, state choice or native recovery. Replay overwritten
// add sp and branch to native return state47.
rear_selected:
 push {r0-r4,r6,r7,r12,lr}
 sub sp,sp,#4
 mrs r7,cpsr
 ldr r4,lit12_tl
 ldr r0,[r4,#52]
 cmp r0,#1
 bne rear_selected_out
 ldr r0,[r4,#44]
 cmp r0,r8
 bne rear_selected_out
 mov r0,r8
 bl rear_actor
 ldr r1,[r4,#40]
 cmp r0,r1
 cmpne r0,#0
 bne rear_selected_out
 cmp r0,#0
 beq rear_selected_out
 ldr r1,[r0,#0xe8]
 ldr r1,[r1,#-12]
 ldr r2,[r4,#48]
 cmp r1,r2
 bne rear_selected_out
 ldr r1,[r8,#0x80]
 cmp r1,#9
 bne rear_selected_out
 ldrb r1,[r8,#0x90]
 cmp r1,#0
 beq rear_selected_out
 mov r0,#2
 str r0,[r4,#52]
rear_selected_out:
 msr cpsr_f,r7
 add sp,sp,#4
 pop {r0-r4,r6,r7,r12,lr}
 add sp,sp,#0x30
 b 0x020b6bc8

// r0=controller -> validated current owned Black player or 0.
rear_actor:
 push {r4-r6,lr}
 mov r4,r0
 bl ram_ok
 cmp r0,#0
 beq rear_actor_no
 ldr r0,[r4]
 ldr r1,lit3_tl
 cmp r0,r1
 bne rear_actor_no
 ldr r5,[r4,#0x44]
 mov r0,r5
 bl ram_ok
 cmp r0,#0
 beq rear_actor_no
 ldr r0,[r5]
 ldr r1,lit1_tl
 cmp r0,r1
 bne rear_actor_no
 ldr r0,[r5,#0x34]
 cmp r0,#1
 bne rear_actor_no
 ldr r6,[r5,#0xe8]
 ldr r0,lit0_tl
 cmp r6,r0
 blo rear_actor_no
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq rear_actor_no
 ldr r0,[r6]
 tst r0,#0x800000
 beq rear_actor_no
 ldr r6,[r5,#0x30]
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq rear_actor_no
 ldr r0,[r6]
 cmp r0,r5
 bne rear_actor_no
 ldr r0,[r6,#0x1f8]
 cmp r0,r4
 bne rear_actor_no
 mov r0,r5
 pop {r4-r6,pc}
rear_actor_no:
 mov r0,#0
 pop {r4-r6,pc}

// Return route index3 only for our accepted state47 continuation/action5.
rear_active:
 mov r3,#0
 b rear_active_common
rear_active_committed:
 mov r3,#1
rear_active_common:
 push {r4-r8,lr}
 mov r7,r3
 mov r4,r0
 bl ram_ok
 cmp r0,#0
 beq rear_inactive
 ldr r5,[r4,#0x1f8]
 mov r0,r5
 bl rear_actor
 cmp r0,#0
 beq rear_inactive
 ldr r6,lit12_tl
 ldr r1,[r6,#52]
 cmp r1,#2
 bne rear_inactive
 ldr r1,[r6,#40]
 cmp r1,r0
 bne rear_inactive
 ldr r1,[r6,#44]
 cmp r1,r5
 bne rear_inactive
 ldr r1,[r0,#0x30]
 cmp r1,r4
 bne rear_inactive
 ldr r0,[r0,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r6,#48]
 cmp r0,r1
 bne rear_inactive
 ldr r0,[r5,#0x14]
 cmp r0,#47
 bne rear_inactive
 ldr r0,[r5,#0x80]
 cmp r0,#9
 bne rear_inactive
 cmp r7,#0
 ldreq r0,[r4,#0x258]
 ldrne r0,[r4,#0x254]
 cmp r0,#5
 moveq r0,#3
 movne r0,#0
 pop {r4-r8,pc}
rear_inactive:
 mov r0,#0
 pop {r4-r8,pc}

// r0=motion; returns 1 for node9/action66, 2 for node10/action67,
// otherwise 0. Validate reciprocal player and controller pointers first.
active:
 mov r3,#0
 b active_common
active_committed:
 mov r3,#1
active_common:
 push {r4-r8,lr}
 mov r7,r3
 mov r4,r0
 bl ram_ok
 cmp r0,#0
 beq inactive
 ldr r5,[r4]
 mov r0,r5
 bl ram_ok
 cmp r0,#0
 beq inactive
 ldr r0,[r5]
 ldr r1,lit1_tl
 cmp r0,r1
 bne inactive
 ldr r0,[r5,#0x30]
 cmp r0,r4
 bne inactive
 ldr r0,[r5,#0x34]
 cmp r0,#1
 bne inactive
 ldr r6,[r5,#0xe8]
 ldr r0,lit0_tl
 cmp r6,r0
 blo inactive
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq inactive
 ldr r0,[r6]
 tst r0,#0x800000
 beq inactive
 ldr r6,[r4,#0x1f8]
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq inactive
 ldr r0,[r6]
 ldr r1,lit3_tl
 cmp r0,r1
 bne inactive
 ldr r0,[r6,#0x44]
 cmp r0,r5
 bne inactive
 ldr r0,[r6,#0x14]
 cmp r0,#46
 bne inactive
 ldr r0,[r6,#0x80]
 cmp r7,#0
 ldreq r1,[r4,#0x258]
 ldrne r1,[r4,#0x254]
 cmp r0,#9
 cmpeq r1,#66
 moveq r0,#1
 popeq {r4-r8,pc}
 cmp r0,#10
 cmpeq r1,#67
 moveq r0,#2
 popeq {r4-r8,pc}
inactive:
 mov r0,#0
 pop {r4-r8,pc}

cell_ok:
 push {r1,r2,r3,lr}
 mov r2,r0
 bl ram_ok
 cmp r0,#0
 bne cell_done
 tst r2,#3
 bne cell_done
 ldr r0,lit9_tl
 cmp r2,r0
 blo cell_no
 ldr r0,lit10_tl
 cmp r2,r0
 movls r0,#1
 movhi r0,#0
 b cell_done
cell_no:
 mov r0,#0
cell_done:
 pop {r1,r2,r3,pc}
ram_ok:
 tst r0,#3
 bne ram_no
 cmp r0,#0x02000000
 blo ram_no
 ldr r1,lit8_tl
 cmp r0,r1
 movls r0,#1
 movhi r0,#0
 bx lr
ram_no:
 mov r0,#0
 bx lr
.ltorg
