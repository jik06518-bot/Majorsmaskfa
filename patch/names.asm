; Records use the preloaded font buffer with a separate address per day.
.org 0x807579A0
recordName:
    addiu a1, a2, 0xDE
    or t0, s1, zero
    or t1, s0, zero
    or t9, ra, zero
    jal visualChar
    nop
    or ra, t9, zero
    jr ra
    or t9, t6, zero

; Reverse a numeric run a second time within an RTL name. t3 is nonzero
; only during LTR entry. The save always stores keys in their typed order.
.org 0x807579C4
number:
    bne t3, zero, shape
    addu t2, a1, t0
    lbu t3, 0(t2)
    sltiu t3, t3, 10
    beq t3, zero, shape
    or t4, t0, zero
findStart:
    beq t4, zero, findEnd
    addu t2, a1, t4
    lbu t3, -1(t2)
    sltiu t3, t3, 10
    beq t3, zero, findEnd
    nop
    b findStart
    addiu t4, t4, -1

; Only change layouts with an empty buffer. This also handles a name
; whose first character is a space or was cleared using C-left.
.org 0x80757AC0
switchLayout:
    addiu t2, t2, 0x4414
    addiu t3, t2, 8
    addiu t4, zero, 62
emptyLoop:
    lbu t5, 0(t2)
    bne t5, t4, direction
    addiu t2, t2, 1
    bne t2, t3, emptyLoop
    nop
    b copyLayout
    lbu t1, 0(s3)

; Separate code fragments placed in the gaps of the resident Redux extension.
; FileSelect uses Font.fontBuf[0..91]. Preload four banks of 39 Persian
; glyphs into [96..251]. s1 points just past the last vanilla texture.
.org 0x80757B30
loadAlphabet:
    addiu a0, s1, 512
    lw s1, 0x18(sp)
    lw s3, 0x20(sp)
    lui a1, 0x0381
    addiu a2, zero, 0x4E00
    j 0x80080C90
    addiu sp, sp, 40

.org 0x80757B50
dialogueName:
    lui a1, 0x801F
    addiu a1, a1, -0x964
    or t0, s1, zero
    or t1, s0, zero
    or t9, ra, zero
    jal visualChar
    nop
    sltiu t0, t6, 96
    bne t0, zero, vanillaChar
    or s2, t6, zero
    ori s2, t6, 256
vanillaChar:
    jr t9
    nop

.org 0x80757B90
dialogueTexture:
    sltiu t0, s2, 256
    beq t0, zero, persianTexture
    nop
    j 0x800F4F54
    nop
persianTexture:
    addiu s2, zero, 0x84
    ; Font_LoadOrderedFont populated fontBuf when Message_Init ran.
    ; Source is play + 0x4A70 + 0x7880 + visual glyph * 128.
    sll a1, a1, 7
    ori t0, zero, 0xC2F0
    addu a1, a1, t0
    addu a1, a1, a0
    lui t1, 1
    addu t1, t1, a0
    lbu t2, 0x67F8(t1)
    sll t3, t2, 4
    subu t3, t3, t2
    sll t3, t3, 10
    addu a0, a0, t3
    addu a0, a0, a2
    addiu a0, a0, 0x4A70
    addiu t4, a1, 128
copyGlyph:
    lw t5, 0(a1)
    addiu a1, a1, 4
    sw t5, 0(a0)
    bne a1, t4, copyGlyph
    addiu a0, a0, 4
    jr ra
    nop
.if org() > 0x80757C00
    .error "name copy overlaps credit code"
.endif

.org 0x80757C10
entryChar:
    addiu a1, t6, 0x4414
    subu a1, a1, v0
    or t0, v0, zero
    lui t3, 0x8075
    lbu t3, 0x7EF1(t3)
    b number
    addiu t1, zero, 8
.org 0x80757C30
shadowChar:
    b slotChar
    or t6, t8, zero
.org 0x80757C40
slotChar:
    addiu a1, t6, 0x4414
    subu a1, a1, s0
    or t0, s0, zero
    addiu t1, zero, 8
; a1=logical name, t0=visual position, t1=length. Preserve t9 for dialogue.
visualChar:
    or t2, zero, zero
scan:
    addu t3, a1, t2
    lbu t4, 0(t3)
    addiu t2, t2, 1
    addiu t4, t4, -96
    sltiu t4, t4, 39
    bne t4, zero, reverse
    nop
    bne t1, t2, scan
    nop
    b shape
    nop
reverse:
    subu t0, t1, t0
    addiu t0, t0, -1
    b number
    or t3, zero, zero
shape:
    addu t2, a1, t0
    lbu t6, 0(t2)
    addiu t3, t6, -96
    sltiu t4, t3, 39
    beq t4, zero, ready
    lui t5, 0x8075
    addu t4, t5, t3
    lbu t3, 0x7FC0(t4)
    beq t0, zero, checkNext
    andi t4, t3, 1
    beq t4, zero, checkNext
    nop
    lbu t4, -1(t2)
    addiu t4, t4, -96
    sltiu t7, t4, 39
    beq t7, zero, checkNext
    addu t4, t5, t4
    lbu t4, 0x7FC0(t4)
    andi t4, t4, 2
    beq t4, zero, checkNext
    nop
    addiu t6, t6, 39
checkNext:
    addiu t0, t0, 1
    beq t0, t1, ready
    andi t3, t3, 2
    beq t3, zero, ready
    nop
    lbu t4, 1(t2)
    addiu t4, t4, -96
    sltiu t7, t4, 39
    beq t7, zero, ready
    addu t4, t5, t4
    lbu t4, 0x7FC0(t4)
    andi t4, t4, 1
    beq t4, zero, ready
    nop
    addiu t6, t6, 78
ready:
    jr ra
    or t8, t6, zero
.org 0x80757D50
; D_808141F0 is already relocated into s3. Toggle the first 52 keys with L
; on an empty name. Use the same input buffer and original save routines.
keyboard:
    or s1, zero, zero
    lhu t0, 0x20(s4)
    andi t1, t0, 0x20
    beq t1, zero, direction
    lui t2, 2
    addu t2, t2, s4
    lh t3, 0x4480(t2)
    sll t3, t3, 3
    b switchLayout
    addu t2, t2, t3
copyLayout:
    sltiu t1, t1, 96
    sll t1, t1, 6
    lui t2, 0x8075
    addu t1, t1, t2
    or t2, s3, zero
    addiu t3, s3, 52
switchLoop:
    lbu t4, 0x7F40(t1)
    sb t4, 0(t2)
    addiu t2, t2, 1
    bne t2, t3, switchLoop
    addiu t1, t1, 1
direction:
    lbu t1, 0(s3)
    sltiu t1, t1, 96
    lui t2, 0x8075
    sb t1, 0x7EF1(t2)
    bne t1, zero, latin
    addiu t2, zero, -16
    andi t3, t0, 3
    beq t3, zero, skipSwap
    xori t0, t0, 3
    sh t0, 0x20(s4)
skipSwap:
    addiu t2, zero, 54
    b coordinates
    addiu t3, zero, -10
latin:
    addiu t3, zero, 10
coordinates:
    addiu t4, s3, 0x246
    addiu t5, t4, 16
coordinatesLoop:
    sh t2, 0(t4)
    addiu t4, t4, 2
    bne t4, t5, coordinatesLoop
    addu t2, t2, t3
    jr ra
    nop

.org 0x80757F00
findEnd:
    or t5, t0, zero
nextDigit:
    addiu t5, t5, 1
    beq t5, t1, endRun
    addu t2, a1, t5
    lbu t3, 0(t2)
    sltiu t3, t3, 10
    bne t3, zero, nextDigit
    nop
endRun:
    subu t5, t5, t0
    addu t0, t5, t4
    b shape
    addiu t0, t0, -1
