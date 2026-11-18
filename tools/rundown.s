// Rundown state (64 bytes): owner, controller, room, victim identity, links,
// lease, age. The victim is an opaque identity until registry validation.
b transition
b hit
b think
b update_entry
b contact_pre
b animation

// Successful receiver: stack at native site has attacker at +8, result at
// +0x54 and victim at +0x58. Do not disturb the predecessor's register ABI.
hit:
 push {r0-r8,r12,lr}
 mrs r8,cpsr
 ldr r0,[sp,#128]
 cmp r0,#4
 bne hit_done
 ldr r4,[sp,#52]
 mov r0,r4
 bl owned
 cmp r0,#0
 beq hit_done
 ldr r5,[r4,#0x30]
 ldr r6,[r5,#0x1f8]
 ldr r0,[r6,#0x14]
 cmp r0,#2
 cmpne r0,#3
 beq hit_dash
 cmp r0,#44
 bne hit_done
 ldr r0,[r6,#0x18]
 cmp r0,#2
 cmpne r0,#3
 bne hit_done
hit_dash:
 // Pair this return with the same dispatch frame and live victim sampled
 // before ReceiveHit. A result 4 alone also describes props and barriers.
 ldr r7,=STATE
 ldr r0,[r7,#44]
 add r1,sp,#44
 cmp r0,r1
 bne hit_done
 ldr r0,[sp,#132]
 ldr r1,[r7,#36]
 cmp r0,r1
 bne hit_done
 mov r0,#0
 str r0,[r7,#44]
 ldr r7,[sp,#132]
 mov r0,r7
 bl 0x02152c68
 cmp r0,#0
 beq hit_done
 ldr r0,=STATE
 ldr r1,[r7,#0x30]
 ldr r2,[r0,#48]
 cmp r1,r2
 bne hit_done
 ldr r1,[r7,#0x40]
 ldr r2,[r0,#52]
 cmp r1,r2
 bne hit_done
 ldr r1,[r7,#0x44]
 ldr r2,[r0,#40]
 cmp r1,r2
 bge hit_done
 ldr r0,[r5,#0x258]
 cmp r0,#23
 cmpne r0,#24
 cmpne r0,#22
 bne hit_done
 ldr r7,=STATE
 ldr r0,[r7]
 cmp r0,r4
 bne hit_reset
 ldr r0,[r7,#4]
 cmp r0,r6
 bne hit_reset
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r7,#8]
 cmp r0,r1
 beq hit_store
hit_reset:
 mov r0,#0
 str r0,[r7,#16]
hit_store:
 str r4,[r7]
 str r6,[r7,#4]
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 str r0,[r7,#8]
 ldr r0,[sp,#132]
 ldr r1,[r0,#0x44]
 cmp r1,#0
 movle r0,#0
 str r0,[r7,#12]
 mov r0,#1
 str r0,[r7,#20]
 // Accepted stagger ends the heavy/resistant chain and stops the dash.
 ldr r0,[r7,#56]
 cmp r0,#1
 bne hit_armed
 mov r0,#2
 str r0,[r7,#20]
 mov r0,#0
 str r0,[r4,#0x18]
hit_armed:
 mov r0,#0
 str r0,[r7,#24]
hit_done:
 msr cpsr_f,r8
 pop {r0-r8,r12,lr}
 b OLD_HIT

// Validate current owner and lifetime without touching a stored actor pointer.
think:
 push {r0-r6,r12,lr}
 sub sp,sp,#4
 mrs r6,cpsr
 ldr r4,=STATE
 ldr r1,[r4]
 cmp r1,#0
 beq think_done
 ldr r1,[r4,#4]
 cmp r1,r0
 bne think_clear
 ldr r5,[r0,#0x44]
 ldr r1,[r4]
 cmp r5,r1
 bne think_clear
 mov r0,r5
 bl owned
 cmp r0,#0
 beq think_clear
 ldr r0,[r5,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r4,#8]
 cmp r0,r1
 bne think_clear
 ldr r1,[r4,#4]
 ldr r0,[r1,#0x14]
 cmp r0,#2
 cmpne r0,#3
 cmpne r0,#44
 bne think_clear
 ldr r0,[r4,#24]
 add r0,r0,#1
 str r0,[r4,#24]
 cmp r0,#75
 bls think_done
think_clear:
 mov r0,#0
 str r0,[r4]
 str r0,[r4,#20]
think_done:
 msr cpsr_f,r6
 add sp,sp,#4
 pop {r0-r6,r12,lr}
 b OLD_THINK

// State 44 and the accepted-hit lease replace only the dash's recall path.
transition:
 push {r4-r8,lr}
 sub sp,sp,#8
 mov r4,r0
 ldr r5,=STATE
 ldr r0,[r5,#4]
 cmp r0,r4
 bne transition_old
 ldr r0,[r4,#0x14]
 cmp r0,#44
 bne transition_old
 ldr r0,[r5,#20]
 cmp r0,#1
 beq transition_lease
 cmp r0,#2
 beq transition_recover
 ldr r0,[r5,#16]
 cmp r0,#0
 bne transition_recover
 b transition_old
transition_lease:
 ldr r6,[r4,#0x44]
 ldr r0,[r5]
 cmp r0,r6
 bne transition_old
 mov r0,r6
 bl owned
 cmp r0,#0
 beq transition_old
 ldr r0,[r6,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#8]
 cmp r0,r1
 bne transition_old
 // Directional A and R retain their original priority.
 bl 0x02152c5c
 tst r0,#0x1c0
 bne transition_old
 mov r0,#5
 str r0,[sp]
 add r0,r4,#0x28
 mov r1,sp
 bl 0x020cff0c
 cmp r0,#0
 beq transition_recover
 add r0,r4,#0x28
 mov r1,sp
 bl 0x020cfc34
 ldr r0,[r5,#16]
 cmp r0,#2
 bhs transition_end_lease
 mov r0,r6
 ldr r1,[r5,#12]
 bl select_target
 cmp r0,#0
 beq transition_end_lease
 // Native facing setter and Power Dash state; no position writes.
 mov r7,r0
 str r7,[r5,#28]
 ldr r0,[r6,#0x30]
 bl xy
 mov r8,r0
 ldr r0,[r7,#0x30]
 bl xy
 cmp r0,r8
 movgt r1,#1
 movle r1,#0
 mov r0,r6
 bl 0x02152c60
 ldr r0,[r4,#0x64]
 bic r0,r0,#0x1000
 str r0,[r4,#0x64]
 ldr r0,[r5,#16]
 add r0,r0,#1
 str r0,[r5,#16]
 mov r0,#0
 str r0,[r5,#20]
 str r0,[r5,#24]
 mov r0,#2
 b transition_return
transition_end_lease:
 mov r0,#2
 str r0,[r5,#20]
transition_recover:
 mvn r0,#0x80000000
 b transition_return
transition_old:
 mov r0,r4
 bl OLD_TRANSITION
transition_return:
 add sp,sp,#8
 pop {r4-r8,pc}

// Apply bounded velocity at the native player update, without moving position.
// The selected identity must be live in the frozen registry on every update.
update_entry:
 push {r0-r8,r12,lr}
 sub sp,sp,#4
 mrs r8,cpsr
 mov r0,r4
 bl steer
 msr cpsr_f,r8
 add sp,sp,#4
 pop {r0-r8,r12,lr}
 b OLD_UPDATE
steer:
 push {r4-r8,lr}
 mov r4,r0
 ldr r5,=STATE
 ldr r0,[r5]
 cmp r0,r4
 bne steer_done
 ldr r0,[r5,#16]
 cmp r0,#0
 beq steer_done
 mov r0,r4
 bl owned
 cmp r0,#0
 beq steer_done
 ldr r6,[r4,#0x30]
 ldr r7,[r6,#0x1f8]
 ldr r0,[r5,#4]
 cmp r0,r7
 bne steer_done
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 ldr r1,[r5,#8]
 cmp r0,r1
 bne steer_done
 ldr r0,[r7,#0x14]
 cmp r0,#2
 cmpne r0,#3
 cmpne r0,#44
 bne steer_done
 // Once an accepted stagger ends a link, do not steer into the target
 // during the impact recovery. Other states keep native movement.
 cmp r0,#44
 ldreq r1,[r5,#20]
 cmpeq r1,#2
 ldreq r1,[r5,#56]
 cmpeq r1,#1
 beq steer_stop
 ldr r7,[r5,#28]
 mov r0,r7
 bl 0x02152c68
 cmp r0,#0
 beq steer_stop
 ldr r8,[r7,#0x30]
 mov r0,r8
 bl ram_ok
 cmp r0,#0
 beq steer_stop
 ldr r0,[r8]
 cmp r0,r7
 bne steer_stop
 ldr r0,[r7,#0x44]
 cmp r0,#0
 ble steer_stop
 mov r0,r6
 bl xy
 mov r5,r0
 mov r7,r1
 mov r0,r8
 bl xy
 sub r1,r1,r7
 cmp r1,#0
 rsblt r1,r1,#0
 cmp r1,#0x8000
 bgt steer_stop
 sub r0,r0,r5
 mov r1,r0
 cmp r0,#0
 rsblt r0,r0,#0
 subs r0,r0,#0x3000
 movlt r0,#0
 cmp r0,#0x4000
 movgt r0,#0x4000
 cmp r1,#0
 rsblt r0,r0,#0
 str r0,[r4,#0x18]
 b steer_done
steer_stop:
 mov r0,#0
 str r0,[r4,#0x18]
steer_done:
 pop {r4-r8,pc}

// Pre-receiver HP sample; a nested dispatch can overwrite this one and cause
// a conservative missed lease, never credit a different victim/frame.
contact_pre:
 push {r0-r8,r12,lr}
 mrs r8,cpsr
 ldr r5,=STATE
 mov r0,#0
 str r0,[r5,#44]
 ldr r0,[r3]
 cmp r0,#0x1d
 bne contact_pre_done
 ldr r4,[r2]
 mov r0,r4
 bl owned
 cmp r0,#0
 beq contact_pre_done
 ldr r0,[r4,#0x30]
 ldr r1,[r0,#0x258]
 cmp r1,#22
 cmpne r1,#23
 cmpne r1,#24
 bne contact_pre_done
 ldr r1,[r0,#0x1f8]
 ldr r2,[r1,#0x14]
 cmp r2,#2
 cmpne r2,#3
 beq contact_dash_ok
 cmp r2,#44
 bne contact_pre_done
 ldr r2,[r1,#0x18]
 cmp r2,#2
 cmpne r2,#3
 bne contact_pre_done
contact_dash_ok:
 ldr r6,[sp,#4]
 sub r6,r6,#8
 ldr r0,[r5]
 cmp r0,r4
 bne contact_validate
 ldr r0,[r5,#16]
 cmp r0,#0
 beq contact_validate
 ldr r0,[r5,#4]
 cmp r0,r1
 bne contact_pre_done
 ldr r0,[r4,#0xe8]
 ldr r0,[r0,#-12]
 ldr r2,[r5,#8]
 cmp r0,r2
 bne contact_pre_done
 ldr r0,[r5,#28]
 cmp r0,r6
 bne contact_pre_done
contact_validate:
 mov r0,r6
 bl 0x02152c68
 cmp r0,#0
 beq contact_pre_done
 ldr r0,[r6,#0x44]
 cmp r0,#0
 ble contact_pre_done
 str r0,[r5,#40]
 str r6,[r5,#36]
 ldr r0,[r6,#0x30]
 str r0,[r5,#48]
 ldr r0,[r6,#0x40]
 str r0,[r5,#52]
 add r0,sp,#44
 str r0,[r5,#44]
 // Wrap selected linked contacts to copy both native records. A refused
 // reaction can then retry once as a stagger, as in Sky Rake.
 mov r0,#0
 str r0,[r5,#56]
 ldr r0,[r5]
 cmp r0,r4
 bne contact_pre_done
 ldr r0,[r5,#16]
 cmp r0,#0
 beq contact_pre_done
 ldr r0,[sp,#12]
 ldr r2,[r0,#16]
 mov r0,r2
 bl ram_ok
 cmp r0,#0
 bne contact_nested_ok
 // The native dispatch record may also live on the ARM DTCM stack.
 tst r2,#3
 bne contact_pre_done
 ldr r0,=0x027e0000
 cmp r2,r0
 blo contact_pre_done
 ldr r0,=0x027fffe0
 cmp r2,r0
 bhi contact_pre_done
contact_nested_ok:
 adr r0,receive_link
 str r0,[sp,#16]
contact_pre_done:
 msr cpsr_f,r8
 pop {r0-r8,r12,lr}
 b OLD_CONTACT

// Copy hit info per receiver; never alter the dispatcher's shared hit info.
receive_link:
 push {r4-r8,lr}
 sub sp,sp,#0x80
 mov r4,r0
 mov r5,r1
 mov r6,r2
 mov r7,r3
 ldr r0,[sp,#0x98]
 str r0,[sp]
 mov r0,#0
receive_copy:
 ldr r1,[r7,r0]
 add r2,sp,#0x10
 str r1,[r2,r0]
 add r0,r0,#4
 cmp r0,#0x40
 blo receive_copy
 ldr r2,[r7,#16]
 mov r0,#0
receive_copy_nested:
 ldr r1,[r2,r0]
 add r3,sp,#0x50
 str r1,[r3,r0]
 add r0,r0,#4
 cmp r0,#0x20
 blo receive_copy_nested
 str r3,[sp,#0x20]
 ldr r8,[r7]
 ldr r0,=STATE
 ldr r0,[r0,#16]
 cmp r0,#2
 moveq r8,#0x1f
 ldr r0,[r5,#-8]
 ldr r1,=0x0212ce38
 cmp r0,r1
 moveq r8,#4
 ldr r0,[r5,#0x38]
 ldr r1,=0x0215a52c
 cmp r0,r1
 moveq r8,#4
receive_attempt:
 str r8,[sp,#0x10]
 str r8,[sp,#0x64]
 mov r0,r4
 mov r1,r5
 mov r2,r6
 add r3,sp,#0x10
 ldr r12,[r5]
 ldr r12,[r12,#0x40]
 blx r12
 ldr r0,[r4]
 cmp r0,#1
 bne receive_finish
 cmp r8,#4
 beq receive_finish
 mov r8,#4
 b receive_attempt
receive_finish:
 cmp r8,#4
 bne receive_return
 ldr r0,[r4]
 cmp r0,#4
 ldreq r0,=STATE
 moveq r1,#1
 streq r1,[r0,#56]
receive_return:
 add sp,sp,#0x80
 pop {r4-r8,pc}

// Route only linked native dash motions to private authored clips. GMB/GAB
// and native state, timing, input, physics, and collision remain unchanged.
animation:
 push {r0-r12,lr}
 mrs r12,cpsr
 push {r3,r12}
 mov r0,r4
 add r1,sp,#0x6c
 bl animation_route
 pop {r3,r12}
 msr cpsr_f,r12
 pop {r0-r12,lr}
 b OLD_ANIMATION
animation_route:
 push {r4-r7,lr}
 sub sp,sp,#4
 mov r4,r0
 mov r5,r1
 ldr r6,=STATE
 ldr r0,[r6,#16]
 cmp r0,#0
 beq animation_done
 ldr r7,[r4]
 ldr r0,[r6]
 cmp r0,r7
 bne animation_done
 mov r0,r7
 bl owned
 cmp r0,#0
 beq animation_done
 ldr r0,[r7,#0x30]
 cmp r0,r4
 bne animation_done
 ldr r0,[r4,#0x1f8]
 ldr r1,[r6,#4]
 cmp r0,r1
 bne animation_done
 ldr r1,[r0,#0x14]
 cmp r1,#2
 cmpne r1,#3
 cmpne r1,#44
 bne animation_done
 ldr r1,[r7,#0xe8]
 ldr r1,[r1,#-12]
 ldr r2,[r6,#8]
 cmp r1,r2
 bne animation_done
 ldr r0,[r4,#0x258]
 cmp r0,#24
 ldreq r0,=START_SCA
 beq animation_write
 cmp r0,#22
 ldreq r0,=RUN_SCA
 beq animation_write
 cmp r0,#23
 ldreq r0,=IMPACT_SCA
 bne animation_done
animation_write:
 str r0,[r5]
animation_done:
 add sp,sp,#4
 pop {r4-r7,pc}

// Validate owner, controller, motion, purchase and room pointer.
owned:
 push {r4-r6,lr}
 mov r4,r0
 bl ram_ok
 cmp r0,#0
 beq owned_no
 ldr r0,[r4]
 ldr r1,=0x0212e3f0
 cmp r0,r1
 bne owned_no
 ldr r0,[r4,#0x34]
 cmp r0,#1
 bne owned_no
 ldr r5,[r4,#0x30]
 mov r0,r5
 bl ram_ok
 cmp r0,#0
 beq owned_no
 ldr r0,[r5]
 cmp r0,r4
 bne owned_no
 ldr r6,[r5,#0x1f8]
 mov r0,r6
 bl ram_ok
 cmp r0,#0
 beq owned_no
 ldr r0,[r6]
 ldr r1,=0x021352a4
 cmp r0,r1
 bne owned_no
 ldr r0,[r6,#0x44]
 cmp r0,r4
 bne owned_no
 ldr r5,[r4,#0xe8]
 mov r0,r5
 bl ram_ok
 cmp r0,#0
 beq owned_no
 ldr r0,=0x0200000c
 cmp r5,r0
 blo owned_no
 ldr r0,[r5]
 tst r0,#0x100000
 movne r0,#1
 moveq r0,#0
 pop {r4-r6,pc}
owned_no:
 mov r0,#0
 pop {r4-r6,pc}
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
xy:
 ldr r1,[r0,#0x7c]
 ldr r12,[r0,#0x160]
 add r1,r1,r12
 ldr r12,[r0,#0x80]
 ldr r0,[r0,#0x164]
 add r0,r0,r12
 mov r12,r1
 mov r1,r0
 mov r0,r12
 bx lr

// Registry identities are validated before dereference. Prefer the hit actor,
// otherwise choose the nearest forward live actor within 40 x 8 units.
select_target:
 push {r4-r11,lr}
 sub sp,sp,#4
 mov r4,r1
 ldr r0,[r0,#0x30]
 ldr r11,[r0,#0x180]
 bl xy
 mov r9,r0
 mov r10,r1
 mov r5,#0
 ldr r6,=0x28001
 ldr r7,=0x02154c40
 mov r8,#12
select_loop:
 ldr r0,[r7]
 bl 0x02152c68
 cmp r0,#0
 beq select_next
 ldr r0,[r7]
 ldr r1,[r0,#0x44]
 cmp r1,#0
 ble select_next
 ldr r1,[r0,#0x30]
 push {r0,r1}
 mov r0,r1
 bl ram_ok
 cmp r0,#0
 pop {r0,r1}
 beq select_next
 ldr r2,[r1]
 cmp r2,r0
 bne select_next
 mov r0,r1
 bl xy
 subs r1,r1,r10
 rsbmi r1,r1,#0
 cmp r1,#0x8000
 bgt select_next
 subs r0,r0,r9
 rsbmi r0,r0,#0
 cmp r0,#0x28000
 bgt select_next
 ldr r1,[r7]
 cmp r1,r4
 moveq r5,r1
 beq select_done
 // Facing is 1 for right; sign comes from comparison to player X.
 ldr r1,[r7]
 ldr r1,[r1,#0x30]
 push {r0}
 mov r0,r1
 bl xy
 cmp r0,r9
 movgt r1,#1
 movle r1,#0
 pop {r0}
 cmp r1,r11
 bne select_next
 cmp r0,r6
 movlo r6,r0
 ldrlo r5,[r7]
select_next:
 add r7,r7,#16
 subs r8,r8,#1
 bne select_loop
select_done:
 mov r0,r5
 add sp,sp,#4
 pop {r4-r11,pc}
.ltorg
