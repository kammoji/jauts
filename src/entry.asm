; Copyright (C) 2026 kammoji
; SPDX-License-Identifier: GPL-3.0-or-later
; Far entry point of the AUTS CPU-player segment. Offset 0 of the segment.
;  AX = 0: per-frame control, DI = ship record offset in game DS
;  AX = 1: SPACE pressed in PLAYER SETUP, BX = row (0..3)
bits 16
section .start
extern bot_main
global _start
_start:
    pushad
    push ds
    push es
    push fs
    push gs
    movzx eax, ax
    movzx ebx, bx
    movzx edi, di
    mov   cx, ds
    mov   fs, cx            ; FS = game data segment
    mov   cx, cs
    mov   ds, cx
    mov   es, cx
    mov   [save_ss], ss
    mov   [save_sp], sp
    cli
    mov   ss, cx
    mov   esp, stack_top
    sti
    cld
    push  edi
    push  ebx
    push  eax
    call  dword bot_main
    cli
    mov   ss, [save_ss]
    mov   sp, [save_sp]
    sti
    pop   gs
    pop   fs
    pop   es
    pop   ds
    popad
    retf
section .bss
save_ss: resw 1
save_sp: resw 1
alignb 4
    resb 1536
stack_top:
