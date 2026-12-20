; US Redux only. The first 0x8000 bytes are resident below its C heap.
.n64
.create "hooks.bin", 0x80757900
loadStrip:
    addiu t0, a1, -0x80
    sltiu t1, t0, 4
    bne t1, zero, custom
    nop
    j 0x800F4F54          ; Font_LoadCharNES
    nop
custom:
    lui t0, 1
    addu t0, t0, a0
    lhu t1, 0x68F4(t0)    ; MessageContext.msgBufPos
    addu t2, t0, t1
    lbu t3, 0x62F1(t2)    ; X minus 32
    lbu t4, 0x62F2(t2)
    lbu t5, 0x62F3(t2)
    addiu t1, t1, 3
    sh t1, 0x68F4(t0)
    lbu t6, 0x67F8(t0)    ; Font.charBufIndex
    sll t7, t6, 4
    subu t7, t7, t6
    sll t7, t7, 10
    addu t7, t7, a2
    srl t6, t7, 7
    lui t8, 0x8075
    addu t8, t8, t6
    sb t3, 0x7E00(t8)     ; X by physical slot in the double buffer
    addu a0, a0, t7
    addiu a0, a0, 0x4A70
    sll t4, t4, 8
    or t4, t4, t5
    andi t5, a1, 3        ; high two index bits in 80..83
    sll t5, t5, 16
    or t4, t4, t5
    sll t4, t4, 7
    lui a1, 0x0400        ; VROM of appended I4 atlas
    addu a1, a1, t4
    j 0x80080C90          ; DmaMgr_RequestSync
    addiu a2, zero, 128

.org 0x80757A00
drawStrip:
    lw t0, 0x54(sp)       ; character saved by Message_DrawTextNES
checkStrip:
    addiu t1, t0, -0x80
    sltiu t1, t1, 4
    beq t1, zero, normal
    nop
    subu t2, a1, a0
    addiu t2, t2, -0x4A70
    srl t2, t2, 7
    lui t3, 0x8075
    addu t3, t3, t2
    lbu t4, 0x7E00(t3)
    lui t5, 1
    addu t5, t5, a0
    addiu t4, t4, 32
    sh t4, 0x68FC(t5)     ; MessageContext.textPosX
    ; Notebook and credits have different native scales. Use a constant
    ; 12-pixel grid only for our tile, restoring both globals before return.
    addiu sp, sp, -32
    sw ra, 28(sp)
    lui t0, 0x801F
    lw t1, 0x6B00(t0)
    lw t2, 0x6B04(t0)
    sw t1, 20(sp)
    sw t2, 24(sp)
    addiu t1, zero, 12
    addiu t2, zero, 1365
    sw t1, 0x6B00(t0)
    jal 0x8014995C
    sw t2, 0x6B04(t0)
    lui t0, 0x801F
    lw t1, 20(sp)
    lw t2, 24(sp)
    lw ra, 28(sp)
    sw t1, 0x6B00(t0)
    sw t2, 0x6B04(t0)
    jr ra
    addiu sp, sp, 32
normal:
    j 0x8014995C          ; Message_DrawTextChar (original colour / alpha)
    nop
; Optional interval for the low health warning. Keep the original conditions,
; heartbeat and first alarm, then play once per three eligible pulses.
.org 0x80757B00
alarm:
    lui t0, 0x8075
    lbu t1, 0x7EF0(t0)
    beq t1, zero, sound
    addiu t1, t1, -1
    jr ra
    sb t1, 0x7EF0(t0)
sound:
    addiu t1, zero, 2
    j 0x8019F0C8
    sb t1, 0x7EF0(t0)
.org 0x80757C00
drawCredits:
    b checkStrip
    lw t0, 0x48(sp)       ; character saved by Message_DrawTextCredits
.include "names.asm"
.close
