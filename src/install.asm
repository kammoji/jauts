; Copyright (C) 2026 kammoji
; SPDX-License-Identifier: GPL-3.0-or-later
; JINSTALL.COM - makes JAUTS.EXE out of the user's own AUTS.EXE (v1.20). 386+.
bits 16
org 100h
%define BUFSZ 0x4000
    cld
    mov  ah,4ah                 ; nothing above our 64K is needed
    mov  bx,1000h
    int  21h
    mov  dx,m_title
    call print
    ; CRC table
    mov  di,table
    xor  ecx,ecx
.t: mov  eax,ecx
    mov  bx,8
.b: shr  eax,1
    jnc  .n
    xor  eax,0xEDB88320
.n: dec  bx
    jnz  .b
    stosd
    inc  cx
    cmp  cx,256
    jb   .t
    ; check the original
    mov  dx,f_in
    call crcfile
    mov  dx,m_missing
    jc   fail
    mov  dx,m_wrong
    cmp  eax,CRC_IN
    jne  fail
    ; copy it
    mov  ax,3d00h
    mov  dx,f_in
    int  21h
    mov  dx,m_missing
    jc   fail
    mov  [hin],ax
    mov  ah,3ch
    xor  cx,cx
    mov  dx,f_out
    int  21h
    jc   ioerr
    mov  [hout],ax
.c: mov  ah,3fh
    mov  bx,[hin]
    mov  cx,BUFSZ
    mov  dx,buf
    int  21h
    jc   ioerr
    test ax,ax
    jz   .copied
    mov  cx,ax
    call write
    jmp  .c
.copied:
    mov  ah,3eh
    mov  bx,[hin]
    int  21h
    ; zero fill up to the final size
    mov  di,buf
    mov  cx,BUFSZ/2
    xor  ax,ax
    rep  stosw
    mov  esi,SIZE_OUT-SIZE_IN
.z: mov  ecx,BUFSZ
    cmp  esi,ecx
    jae  .z1
    mov  ecx,esi
.z1:sub  esi,ecx
    call write
    test esi,esi
    jnz  .z
    ; apply the changes: dword offset, word length, data
    mov  si,data
.p: cmp  si,data_end
    jae  .done
    mov  dx,[si]
    mov  cx,[si+2]
    mov  ax,4200h
    mov  bx,[hout]
    int  21h
    jc   ioerr
    mov  cx,[si+4]
    add  si,6
    mov  dx,si
    add  si,cx
    call write.at
    jmp  .p
.done:
    mov  ah,3eh
    mov  bx,[hout]
    int  21h
    jc   ioerr
    mov  dx,f_out
    call crcfile
    jc   ioerr
    cmp  eax,CRC_OUT
    jne  ioerr
    mov  dx,m_ok
    call print
    mov  ax,4c00h
    int  21h
ioerr:
    mov  dx,m_io
fail:
    call print
    mov  ax,4c01h
    int  21h
print:
    mov  ah,9
    int  21h
    ret
write:
    mov  dx,buf
.at:mov  ah,40h
    mov  bx,[hout]
    int  21h
    jc   .bad
    cmp  ax,cx
    jne  .bad
    ret
.bad:
    pop  ax
    jmp  ioerr
crcfile:                        ; DX = name -> EAX = CRC-32, carry if unreadable
    mov  ax,3d00h
    int  21h
    jc   .r
    mov  bp,ax
    mov  edi,-1
.f: mov  ah,3fh
    mov  bx,bp
    mov  cx,BUFSZ
    mov  dx,buf
    int  21h
    jc   .r
    test ax,ax
    jz   .e
    mov  cx,ax
    mov  si,buf
.l: lodsb
    movzx bx,al
    mov  dx,di
    xor  bl,dl
    shl  bx,2
    shr  edi,8
    xor  edi,[table+bx]
    dec  cx
    jnz  .l
    jmp  .f
.e: mov  ah,3eh
    mov  bx,bp
    int  21h
    mov  eax,edi
    not  eax
    clc
.r: ret
f_in   db 'AUTS.EXE',0
f_out  db 'JAUTS.EXE',0
m_title db 13,10,'jauts - A single-player mode patch for AUTS the ultimate stress relief game',13,10,13,10,'$'
m_missing db 'AUTS.EXE not found. Copy JINSTALL.COM to your AUTS folder and run it there.',13,10,'$'
m_wrong db 'This AUTS.EXE is not version 1.20, so it can not be patched. Nothing was changed.',13,10,'$'
m_io   db 'Could not write JAUTS.EXE. Is the disk full or write protected?',13,10,'$'
m_ok   db 'Done! AUTS.EXE was not changed. Type JAUTS to play.',13,10,'$'
data:  incbin DATAFILE
data_end:
section .bss
hin:   resw 1
hout:  resw 1
table: resd 256
buf:   resb BUFSZ
