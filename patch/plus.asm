; US Redux, reached only for a positive rupee accumulator.
; v0=pending, v1=current wallet, a0=capacity. At most five rupees per tick.
; The original full-wallet branch cancels excess and controls sound.
.n64
.create "wallet.bin", 0x80757880
    slti t7, v0, 5
    bne t7, zero, single
    subu t5, a0, v1
    slti t7, t5, 5
    bne t7, zero, single
    nop
    addiu t7, v0, -5
    addiu t5, v1, 5
    j 0x80121590
    slt at, v1, a0
single:
    addiu t7, v0, -1
    addiu t5, v1, 1
    j 0x80121590
    slt at, v1, a0
.close
