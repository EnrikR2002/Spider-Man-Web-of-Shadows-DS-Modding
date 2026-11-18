// Private state: actor, motion, controller, room, node, phase, ticks, fresh-Y, post-dodge ticks.
// Every entry preserves the predecessor's registers and flags.
b charge
b think
b hit
b evade
b roll_y
b attack_y
b normal1
b normal2

charge:
 push {r0-r3,r12,lr}
 mrs r12,cpsr
 ldr r0,[r8,#0x44]
 ldr r1,[r0,#0x34]
 cmp r1,#1
 bne charge_native
 ldr r1,[r0,#0xe8]
 ldr r1,[r1]
 tst r1,#0x2000000
 beq charge_native
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 b 0x020c3548
charge_native:
 msr cpsr_f,r12
 pop {r0-r3,r12,lr}
 ldrsb r0,[r8,#0x8f]
 b 0x020c3378

// Observe only a completed native receiver returning accepted (4).
hit:
 push {r0-r8,r12,lr}
 mrs r8,cpsr
 ldr r0,[sp,#128]
 cmp r0,#4
 bne hit_end
 ldr r0,[sp,#52]
 ldr r1,=0x02000000
 cmp r0,r1
 blo hit_end
 ldr r1,=0x023ff000
 cmp r0,r1
 bhs hit_end
 tst r0,#3
 bne hit_end
 ldr r1,[r0]
 ldr r2,=0x0212e3f0
 cmp r1,r2
 bne hit_end
 ldr r1,[r0,#0x34]
 cmp r1,#1
 bne hit_end
 ldr r1,[r0,#0xe8]
 ldr r5,=0x0200000c
 cmp r1,r5
 blo hit_end
 ldr r5,=0x023ff000
 cmp r1,r5
 bhs hit_end
 tst r1,#3
 bne hit_end
 ldr r2,[r1]
 tst r2,#0x2000000
 beq hit_end
 ldr r2,[r0,#0x30]
 ldr r5,=0x02000000
 cmp r2,r5
 blo hit_end
 ldr r5,=0x023ffc00
 cmp r2,r5
 bhs hit_end
 tst r2,#3
 bne hit_end
 ldr r5,[r2]
 cmp r5,r0
 bne hit_end
 ldr r3,[r2,#0x1f8]
 ldr r5,=0x02000000
 cmp r3,r5
 blo hit_end
 ldr r5,=0x023ffe00
 cmp r3,r5
 bhs hit_end
 tst r3,#3
 bne hit_end
 ldr r5,[r3]
 ldr r6,=0x021352a4
 cmp r5,r6
 bne hit_end
 ldr r4,[r3,#0x44]
 cmp r4,r0
 bne hit_end
 ldr r4,[r3,#0x14]
 cmp r4,#46
 bne hit_end
 ldr r4,[r3,#0x80]
 cmp r4,#5
 blo hit_end
 cmp r4,#10
 bhi hit_end
 // Reject contacts when this node is not the requested native string action.
 ldr r5,=0x0211bb70
 ldr r5,[r5,r4,lsl #4]
 ldr r6,[r2,#0x258]
 cmp r5,r6
 bne hit_end
 ldr r5,=STATE
 str r0,[r5]
 str r2,[r5,#4]
 str r3,[r5,#8]
 ldr r1,[r1,#-12]
 str r1,[r5,#12]
 str r4,[r5,#16]
 mov r1,#1
 str r1,[r5,#20]
 mov r1,#0
 str r1,[r5,#24]
 str r1,[r5,#28]
 str r1,[r5,#32]
hit_end:
 msr cpsr_f,r8
 pop {r0-r8,r12,lr}
 b 0x02167844

// Observe the actual queued-R decision. Down deliberately leaves native roll.
evade:
 push {r0-r4,r12,lr}
 mrs r12,cpsr
 ldr r0,=STATE
 ldr r1,[r0,#20]
 cmp r1,#1
 bne evade_end
 ldr r1,[r0,#8]
 cmp r1,r5
 bne evade_end
 ldr r1,[r5,#0x14]
 cmp r1,#46
 bne evade_end
 ldr r1,[r5,#0x80]
 ldr r2,[r0,#16]
 cmp r1,r2
 bne evade_end
 ldr r1,=0x02145a48
 ldrh r2,[r1,#2]
 tst r2,#0x80
 movne r2,#0
 moveq r2,#2
 str r2,[r0,#20]
 ldrh r2,[r1,#6]
 tst r2,#0x800
 movne r2,#1
 strne r2,[r0,#28]
evade_end:
 msr cpsr_f,r12
 pop {r0-r4,r12,lr}
 b 0x02152c28

// Called at native think entry, before predecessor. No movement or game-time edits.
think:
 push {r0-r8,r12,lr}
 sub sp,sp,#4
 mrs r8,cpsr
 ldr r4,=STATE
 ldr r5,[r4,#20]
 cmp r5,#0
 beq think_end
 ldr r1,[r4,#8]
 cmp r1,r0
 bne think_invalid
 ldr r2,[r4]
 ldr r3,[r1,#0x44]
 cmp r2,r3
 bne think_invalid
 ldr r3,[r2,#0x30]
 ldr r6,[r4,#4]
 cmp r3,r6
 bne think_invalid
 ldr r6,[r3]
 cmp r6,r2
 bne think_invalid
 ldr r6,[r3,#0x1f8]
 cmp r6,r1
 bne think_invalid
 ldr r3,[r2,#0x34]
 cmp r3,#1
 bne think_clear
 ldr r3,[r2,#0xe8]
 ldr r6,=0x0200000c
 cmp r3,r6
 blo think_invalid
 ldr r6,=0x023ff000
 cmp r3,r6
 bhs think_invalid
 tst r3,#3
 bne think_invalid
 ldr r6,[r3,#-12]
 ldr r7,[r4,#12]
 cmp r6,r7
 bne think_invalid
 ldr r6,[r3]
 tst r6,#0x2000000
 beq think_clear
 ldr r6,[r1,#0x14]
 cmp r5,#1
 bne think_pending
 cmp r6,#46
 bne think_clear
 ldr r3,[r1,#0x80]
 ldr r7,[r4,#16]
 cmp r3,r7
 bne think_clear
 b think_end
think_pending:
 cmp r5,#2
 bne think_active
 cmp r6,#46
 beq think_end
 cmp r6,#53
 cmpne r6,#54
 cmpne r6,#55
 cmpne r6,#57
 bne think_clear
 ldr r3,[r1,#0x18]
 cmp r3,#46
 bne think_clear
 mov r5,#3
 str r5,[r4,#20]
think_active:
 cmp r6,#53
 cmpne r6,#54
 cmpne r6,#55
 cmpne r6,#57
 beq think_keys
 cmp r6,#0
 cmpne r6,#1
 cmpne r6,#2
 cmpne r6,#5
 cmpne r6,#6
 bne think_clear
 ldr r3,[r4,#32]
 add r3,r3,#1
 str r3,[r4,#32]
 cmp r3,#8
 bhi think_clear
think_keys:
 ldr r3,[r4,#24]
 add r3,r3,#1
 str r3,[r4,#24]
 cmp r3,#40
 bhi think_clear
 ldr r3,=0x02145a48
 ldrh r6,[r3,#6]
 tst r6,#0x100
 bne think_clear
 tst r6,#0x800
 beq think_buffer
 ldrh r6,[r3,#2]
 tst r6,#0xc0
 bne think_buffer
 mov r6,#1
 str r6,[r4,#28]
think_buffer:
 ldr r6,[r4,#28]
 cmp r6,#0
 beq think_end
 mov r0,r1
 bl retain_y
 b think_end
think_clear:
 cmp r5,#3
 bne think_clear_state
 ldr r3,[r4,#28]
 cmp r3,#0
 beq think_clear_state
 mov r0,r1
 bl discard_y
think_clear_state:
think_invalid:
 mov r3,#0
 str r3,[r4,#20]
think_end:
 msr cpsr_f,r8
 add sp,sp,#4
 pop {r0-r8,r12,lr}
 b OLD_THINK

// Extend a fresh neutral Y record while the qualified native evade runs.
// Native deque iterator returns its record at iterator+16; payload is +8.
retain_y:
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

// Clear the pending neutral Y if this continuation is invalidated.
discard_y:
 push {r4,lr}
 sub sp,sp,#8
 mov r4,r0
 mov r1,#1
 str r1,[sp,#4]
 add r0,r4,#0x28
 add r1,sp,#4
 bl 0x020cff0c
 cmp r0,#0
 beq discard_done
 mov r0,sp
 add r1,r4,#0x28
 add r2,sp,#4
 bl 0x020cffe8
 ldr r0,[sp]
 ldr r0,[r0,#4]
 cmp r0,#8
 bne discard_done
 add r0,r4,#0x28
 add r1,sp,#4
 bl 0x020cfc34
discard_done:
 add sp,sp,#8
 pop {r4,pc}

// Bypass Drill Kick only for a qualified plain Y; native roll on Down stays intact.
roll_y:
 push {r0-r4,r6-r8,r12,lr}
 mrs r8,cpsr
 ldr r0,=STATE
 ldr r1,[r0,#20]
 cmp r1,#3
 bne roll_native
 ldr r1,[r0,#8]
 cmp r1,r5
 bne roll_native
 ldr r1,[r0,#28]
 cmp r1,#0
 beq roll_native
 sub sp,sp,#8
 mov r1,#1
 str r1,[sp,#4]
 add r0,r5,#0x28
 add r1,sp,#4
 bl 0x020cff0c
 cmp r0,#0
 beq roll_unstack
 mov r0,sp
 add r1,r5,#0x28
 add r2,sp,#4
 bl 0x020cffe8
 ldr r0,[sp]
 ldr r0,[r0,#4]
 cmp r0,#8
 bne roll_unstack
 add sp,sp,#8
 msr cpsr_f,r8
 pop {r0-r4,r6-r8,r12,lr}
 b 0x020b589c
roll_unstack:
 add sp,sp,#8
roll_native:
 msr cpsr_f,r8
 pop {r0-r4,r6-r8,r12,lr}
 b 0x02152c70

// Native queued Y record must be plain and correspond to a fresh evade tap.
attack_y:
 push {r0-r4,r12,lr}
 mrs r12,cpsr
 ldr r0,=STATE
 ldr r2,[r0,#20]
 cmp r2,#3
 bne attack_native
 ldr r2,[r0,#8]
 cmp r2,r8
 bne attack_native
 ldr r2,[r0,#28]
 cmp r2,#0
 beq attack_native
 ldr r2,[r1,#4]
 cmp r2,#8
 bne attack_native
 ldr r2,[r0,#16]
 ldr r3,=0x0211bb74
 ldr r3,[r3,r2,lsl #4]
 cmp r3,#0
 moveq r2,#0
 str r2,[r8,#0x80]
 mov r2,#10
 strb r2,[r8,#0x90]
 mov r2,#4
 str r2,[r0,#20]
 msr cpsr_f,r12
 pop {r0-r4,r12,lr}
 mov r5,#0
 str r1,[sp,#0x28]
 b 0x020b6a68
attack_native:
 msr cpsr_f,r12
 pop {r0-r4,r12,lr}
 b 0x02155440

// A dodge is not a Black pause. Preserve the native ordinary next pointer.
normal1:
 push {r2,r3,r12}
 mrs r12,cpsr
 ldr r2,=STATE
 ldr r3,[r2,#20]
 cmp r3,#4
 ldreq r3,[r2,#8]
 cmpeq r3,r7
 subeq r0,r0,#4
 msr cpsr_f,r12
 pop {r2,r3,r12}
 ldr r0,[r0,r1,lsl #4]
 b 0x020c3124
normal2:
 push {r2,r3,r12}
 mrs r12,cpsr
 ldr r2,=STATE
 ldr r3,[r2,#20]
 cmp r3,#4
 ldreq r3,[r2,#8]
 cmpeq r3,r7
 subeq r0,r0,#4
 msr cpsr_f,r12
 pop {r2,r3,r12}
 ldr r0,[r0,r1,lsl #4]
 b 0x020c31c0
