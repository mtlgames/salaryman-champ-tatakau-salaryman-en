; Entry 165, in place. Replace the overlay's two-byte BIOS conversion and
; extended-kanji fallback with a 16x15, 4bpp TIM containing two English letters.
.psx
.open "165.bin", 0x8006b880

; The original 11-byte rank array now holds the font. The retired fallback
; has room for 73 17-byte names plus the converter. Four index calculations.
.org 0x8006d190
    sll a2, s4, 4
    addu a2, a2, s4
    nop
    nop
    lui s1, 7
    addiu s1, s1, 0x13b8
.org 0x8006d1f0
    sll a2, a3, 4
    addu a2, a2, a3
    nop
    nop
.org 0x8006d240
    sll a2, a3, 4
    addu a2, a2, a3
    nop
    nop
.org 0x8006d260
    sll a2, s4, 4
    addu a2, a2, s4
    nop
    nop
    lui v0, 7
    addiu v0, v0, 0x13b8

; The wrong-answer X reaches x=70. Move answers from x=64 to x=72.
.org 0x80070478
    addiu v0, v0, 72

; All six length/2 tests (enter and repeat for question, answer and
; upload loops). strlen is nonnegative. Round up to include an odd tail.
.org 0x80070168
    addiu v0, zero, 1
.org 0x80070248
    addiu v0, zero, 1
.org 0x800703bc
    addiu v0, zero, 1
.org 0x800704a8
    addiu v0, zero, 1
.org 0x800706b4
    addiu v0, zero, 1
.org 0x800707ac
    addiu v0, zero, 1

; s1 points to a pair in the NUL-terminated line.
.org 0x800706d4
    lui a1, 0x17
    ori a1, a1, 0xd000
    jal draw_pair
    move a0, s1
    j 0x80070748
    nop

.org 0x800718a0
.area 0x208
draw_pair:
    lbu t0, 0(a0)
    lbu t1, 1(a0)
    sll t0, t0, 3
    bnez t1, second
    nop
    addiu t1, zero, 32
second:
    sll t1, t1, 3
    lui t2, 7
    addiu t2, t2, 0x22a4  ; 0x723a4 - 8 * 32
    addu t0, t0, t2
    addu t1, t1, t2
    addiu t2, zero, 16
    sw t2, 0(a1)
    sw zero, 4(a1)
    addiu t2, zero, 132   ; block length including the 12-byte image header
    sw t2, 8(a1)
    sw zero, 12(a1)
    addiu t2, zero, 4
    sh t2, 16(a1)
    addiu t2, zero, 15
    sh t2, 18(a1)
    addiu a1, a1, 20
    move t2, zero
row:
    srl t3, t2, 1
    addu t4, t0, t3
    addu t5, t1, t3
    lbu t4, 0(t4)
    lbu t5, 0(t5)
    sll t4, t4, 8
    or t4, t4, t5
    addiu t6, zero, 8
pixels:
    srl t7, t4, 15
    srl t8, t4, 10
    andi t7, t7, 1
    andi t8, t8, 16
    or t7, t7, t8
    sb t7, 0(a1)
    addiu a1, a1, 1
    addiu t6, t6, -1
    bnez t6, pixels
    sll t4, t4, 2
    addiu t2, t2, 1
    slti t3, t2, 15
    bnez t3, row
    nop
    jr ra
    nop
.endarea
.org 0x800723a4
.area 803, 0
    .incbin "latin.bin"
.endarea
.close
