// Private, stateless Talon Line trial over v0.44.0.  The native state machine,
// input queue, node selection, Pursuit, repeats and resource ownership remain
// authoritative. ROUTES is two packed {SCA,GMB,GAB} Glob indices, for nodes
// 9 and 10. Only a current node10 hit on a positively identified grounded
// common enemy is converted to floor drag; all other receivers are native.
 b animation
 b contact
 b think
 b repeat_gate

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
 bl active
 cmp r0,#0
 beq animation_out
 sub r0,r0,#1
 add r0,r0,r0,lsl #1
 ldr r1,=ROUTES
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
 ldr r0,[r3]
 cmp r0,#HOOK_KIND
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
 bl active_committed
 cmp r0,#2
 bne contact_out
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
 mov r0,r8
 bl 0x02152c68
 cmp r0,#0
 beq receive_native
 ldr r0,[r8]
 ldr r1,=0x021301d0
 cmp r0,r1
 bne receive_native
 ldr r0,[r8,#0x40]
 ldr r1,=0x02137840
 cmp r0,r1
 beq receive_config_ok
 ldr r1,=0x0215a430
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
 b receive_call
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
 add sp,sp,#0x80
 pop {r4-r8,pc}

// First queued plain Y during node9 is classified once. An early press keeps
// Poison's native repeat; a press after the original node9 window is carried
// to node10 when this longer authored phrase finishes. The cutoff is a trial
// calibration (clock 9), not a claim about every hitstop scenario.
think:
 push {r0-r8,r12,lr}
 sub sp,sp,#4
 mrs r8,cpsr
 mov r4,r0
 ldr r5,=STATE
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
 bne think_out
 ldr r1,=0x02145a48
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

// r8 is the native AttackBlocker controller; r5 is the native eligibility.
// Do not consume Y. Return the native no-transition sentinel so the later
// native AttackTransition consumes it and advances node9 to node10.
repeat_gate:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 cmp r5,#0
 beq repeat_native
 ldr r0,=STATE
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

// r0=motion; returns 1 for node9/action66, 2 for node10/action67,
// otherwise 0. Validate reciprocal player and controller pointers first.
active:
 push {r4-r6,lr}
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
 ldr r1,=0x0212e3f0
 cmp r0,r1
 bne inactive
 ldr r0,[r5,#0x30]
 cmp r0,r4
 bne inactive
 ldr r0,[r5,#0x34]
 cmp r0,#1
 bne inactive
 ldr r6,[r5,#0xe8]
 ldr r0,=0x0200000c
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
 ldr r1,=0x021352a4
 cmp r0,r1
 bne inactive
 ldr r0,[r6,#0x44]
 cmp r0,r5
 bne inactive
 ldr r0,[r6,#0x14]
 cmp r0,#46
 bne inactive
 ldr r0,[r6,#0x80]
 ldr r1,[r4,#0x258]
 cmp r0,#9
 cmpeq r1,#66
 moveq r0,#1
 popeq {r4-r6,pc}
 cmp r0,#10
 cmpeq r1,#67
 moveq r0,#2
 popeq {r4-r6,pc}
inactive:
 mov r0,#0
 pop {r4-r6,pc}

active_committed:
 push {r4-r6,lr}
 mov r4,r0
 bl ram_ok
 cmp r0,#0
 beq committed_inactive
 ldr r5,[r4]
 mov r0,r5
 bl ram_ok
 cmp r0,#0
 beq committed_inactive
 ldr r0,[r5]
 ldr r1,=0x0212e3f0
 cmp r0,r1
 bne committed_inactive
 ldr r0,[r5,#0x30]
 cmp r0,r4
 bne committed_inactive
 ldr r0,[r5,#0x34]
 cmp r0,#1
 bne committed_inactive
 ldr r6,[r5,#0xe8]
 ldr r0,=0x0200000c
 cmp r6,r0
 blo committed_inactive
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq committed_inactive
 ldr r0,[r6]
 tst r0,#0x800000
 beq committed_inactive
 ldr r6,[r4,#0x1f8]
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq committed_inactive
 ldr r0,[r6]
 ldr r1,=0x021352a4
 cmp r0,r1
 bne committed_inactive
 ldr r0,[r6,#0x44]
 cmp r0,r5
 bne committed_inactive
 ldr r0,[r6,#0x14]
 cmp r0,#46
 bne committed_inactive
 ldr r0,[r6,#0x80]
 ldr r1,[r4,#0x254]
 cmp r0,#9
 cmpeq r1,#66
 moveq r0,#1
 popeq {r4-r6,pc}
 cmp r0,#10
 cmpeq r1,#67
 moveq r0,#2
 popeq {r4-r6,pc}
committed_inactive:
 mov r0,#0
 pop {r4-r6,pc}

cell_ok:
 push {r1,lr}
 mov r1,r0
 bl ram_ok
 cmp r0,#0
 bne cell_done
 tst r1,#3
 bne cell_done
 ldr r0,=0x027e0000
 cmp r1,r0
 blo cell_no
 ldr r0,=0x027ffffc
 cmp r1,r0
 movls r0,#1
 movhi r0,#0
 b cell_done
cell_no:
 mov r0,#0
cell_done:
 pop {r1,pc}
ram_ok:
 tst r0,#3
 bne ram_no
 cmp r0,#0x02000000
 blo ram_no
 ldr r1,=0x023ffc00
 cmp r0,r1
 movls r0,#1
 movhi r0,#0
 bx lr
ram_no:
 mov r0,#0
 bx lr
.ltorg
