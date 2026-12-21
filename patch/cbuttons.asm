; Interface_UpdateButtonsPart2, US. The loop uses slots 1..3. Also retain
; the original slot 0 lookup (human form shares row 0 for B).
.n64
.create "cbuttons.bin", 0x80110F78
    bnez a3, fetch
    or a0, t1, zero
    beq t2, t1, fetch
    sll t6, t1, 2
    b readItem
    addu t9, t0, t6
    nop
fetch:
    addu t9, t0, a3
readItem:
    lbu a2, 0x4C(t9)
    addu a1, t0, a3
    sltiu t8, a2, 114       ; width of gPlayerFormItemRestrictions
    beqz t8, 0x80110FE0     ; use the original disabled-item path
    nop
    nop
.close
