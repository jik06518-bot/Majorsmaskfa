; US Message_LoadOwlWarpTextNES after selecting the destination, including Entrance.
.n64
.create "warp.bin", 0x80159300
    sltiu t0, v0, 11
    bnez t0, valid
    nop
    addiu v0, zero, 10
valid:
    lui t0, 1
    addu t0, t0, a0
    lbu t1, 0x67F8(t0)
    sll t2, t1, 4
    subu t2, t2, t1
    sll t2, t2, 10
    addu t2, t2, s3        ; active bank * 0x3C00 + offset
    srl t3, t2, 7
    lui t4, 0x8075
    addiu t4, t4, 0x7E00
    addu t4, t4, t3
    lbu t5, -1(t4)          ; previous blank strip anchors the field
    addiu t5, t5, 14        ; compensate for -9, center 108px in 118px
    addu t6, t0, s2
    addiu t7, zero, 9
    addiu t8, zero, 0x80
next:
    sb t8, 0x682C(t6)
    sb t5, 0(t4)
    addiu t6, t6, 1
    addiu t4, t4, 1
    addiu t7, t7, -1
    bnez t7, next
    addiu t5, t5, 12
    lw t0, 0x6C(sp)
    addiu s2, s2, 8         ; decoder advances once more on return
    sh s2, 0(t0)
    lw t1, 0x64(sp)
    addiu s3, s3, 1152
    sw s3, 0(t1)
    addu a0, a0, t2
    addiu a0, a0, 0x4A70
    sll t0, v0, 10
    sll t1, v0, 7
    addu t0, t0, t1
    lui a1, 0xFADE          ; relocated to the appended names at build time
    ori a1, a1, 0xCAFE
    addu a1, a1, t0
    jal 0x80080C90
    addiu a2, zero, 1152
    j 0x80159404
    nop
.close
