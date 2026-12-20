#!/usr/bin/env python3
# Copyright (C) 2026 kammoji
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build jauts, a single-player mode patch for AUTS v1.20.

Usage: build.py ORIGINAL_AUTS.EXE OUT_DIR [CLANG COMMAND...]

Writes OUT_DIR/JAUTS.EXE (the patched game, for testing) and dist/:
JINSTALL.COM (DOS installer), jauts.py (Python patcher) and jauts.ips.
Needs nasm, GNU ld/objcopy/nm and a clang that targets 16-bit x86."""
import sys, struct, subprocess, hashlib, pathlib, tempfile
SHA1 = '63745e27508ed7c9dc7943e5857fcad067fdf905'
src = pathlib.Path(__file__).resolve().parent
orig = pathlib.Path(sys.argv[1]).read_bytes(); out = pathlib.Path(sys.argv[2]); clang = sys.argv[3:] or ['clang']
assert hashlib.sha1(orig).hexdigest() == SHA1, 'not the v1.20 AUTS.EXE this patch is made for'
HDR, SS, DSEG = 0x1ac0, 0x26e7, 0x18ea
BLK, BLKEND = 0xe3f6, 0xe477          # original SPACE handling, replaced by our glue
EASY = ord('E')-0x21

def asm(text):
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t); (p/'a.asm').write_text(text)
        subprocess.run(['nasm','-fbin','-o',p/'a.bin',p/'a.asm'],check=True)
        return (p/'a.bin').read_bytes()
glue = asm(f'''bits 16
org {BLK}
    mov bx,[bp-4]
    mov ax,1
    call bot
    jmp {BLKEND}
frame:                              ; ES:DI = ship record, called once per frame
    cmp word [es:di+44h],4
    jb  done
    xor ax,ax
bot:                                ; far call without needing a relocation entry
    push cs
    push word done
    mov cx,cs
    add cx,{SS}
    push cx
    push word 0
    retf
done:
    ret
    times ({BLKEND}-6)-($-$$+{BLK}) db 90h
str: db 1,'!',1,'E',1,'!'
''')
assert len(glue) == BLKEND-BLK
STR = BLKEND-6
frame = BLK + glue.index(bytes.fromhex('26837d4404'))

with tempfile.TemporaryDirectory() as t:
    p = pathlib.Path(t)
    subprocess.run(['nasm','-felf32','-o',p/'entry.o',src/'entry.asm'],check=True)
    subprocess.run([*clang,'--target=i386-unknown-none-code16','-march=i386','-Os','-ffreestanding','-fno-pic',
        '-fno-stack-protector','-fomit-frame-pointer','-mno-sse','-mno-mmx','-mno-80387','-fno-builtin','-Wall','-Wno-misleading-indentation',
        f'-DSTR_BASE={STR}','-c',src/'bot.c','-o',p/'bot.o'],check=True)
    subprocess.run(['ld','-m','elf_i386','-T',src/'link.ld','-o',p/'bot.elf',p/'entry.o',p/'bot.o'],check=True)
    subprocess.run(['objcopy','-O','binary','--set-section-flags','.all=alloc,load,contents',p/'bot.elf',p/'bot.bin'],check=True)
    bot = (p/'bot.bin').read_bytes()
    syms = subprocess.run(['nm',p/'bot.elf'],capture_output=True,text=True).stdout
bot += bytes(-len(bot)%16)
paras = len(bot)//16
assert len(bot) < 0xfff0

d = bytearray(orig)
def put(off, old, new):
    o = HDR+off; old = bytes.fromhex(old)
    assert d[o:o+len(old)] == old and len(old) == len(new), (hex(off), d[o:o+len(old)].hex())
    d[o:o+len(new)] = new
# per-frame hook: replaces a compare whose jump went nowhere
call = b'\xe8'+struct.pack('<h', frame-(0xa886+3))
put(0xa886, '26837d44017500', call+b'\x90'*4)
d[HDR+BLK:HDR+BLKEND] = glue
# ship 2 (green) is an Easy CPU by default
put(0xfcb4, '31c0a3983b', bytes([0xb0,EASY])+bytes.fromhex('a3983b'))
# menu glyph strings: separate one for each of ships 1..3
refs, i = [], 0
while (i := d.find(b'\xbf\x40\xd7', i, HDR+0xd8e8)) >= 0: refs.append(i); i += 1
assert len(refs) == 4, refs
for o, row in zip(refs, (0,1,2,2)): d[o+1:o+3] = struct.pack('<H', STR+2*row)
# title screen: build "1.20 / JAUTS!" instead of grabbing "1.20" from the screen.
# The far call stays in place (its segment has a relocation entry); we jump over it.
bot_off = BLK + glue.index(bytes.fromhex('0e68'))  # the "push cs" that starts the far-call stub
after = 0xfc9b                                       # first instruction after the far call
title = bytes([0xb8,2,0, 0xe8]) + struct.pack('<h', bot_off-(0xfc86+6))
title += bytes([0xeb, after-(0xfc86+len(title)+2)])
put(0xfc86, '6a006a006a466a10ff365cc9ff365ac9', title + b'\x90'*(16-len(title)))
TX, TY, TOW, TOH = 229, 94, 86, 60                 # where and how big it floats
put(0xed24, '68e6006a736a466a20', bytes([0x68]) + struct.pack('<H', TX) + bytes([0x6a, TY, 0x6a, TOW, 0x6a, TOH]))
# credits header: show the patch next to the version number (same length, so nothing moves)
old_head = b'AUTS - THE ULTIMATE STRESS RELIEF GAME          V 1.20C'
new_head = b'AUTS - THE ULTIMATE STRESS RELIEF GAME   V 1.20C JAUTS!'
assert len(old_head) == len(new_head) and d.count(old_head) == 1
i = d.find(old_head); d[i:i+len(new_head)] = new_head
hint = d.find(b'SPACE - Toggle players', HDR+0xd700); new = b'SPACE - Key/CPU E,M,J!'
assert hint > 0 and len(new) == 22; d[hint:hint+22] = new
# append our segment behind the game's data + stack area; move the stack up
d += bytes(HDR + SS*16 - len(d)) + bot
minalloc = struct.unpack_from('<H', d, 10)[0]
grown = (len(d)-len(orig)+15)//16
end = (len(orig)-HDR+15)//16 + minalloc        # paragraphs the original asked for
struct.pack_into('<HH', d, 2, len(d)%512, (len(d)+511)//512)
struct.pack_into('<H', d, 10, max(0, end + paras - (len(d)-HDR)//16))
struct.pack_into('<H', d, 14, SS+paras)

# ---- distributable patches: only changed bytes, never the game itself ----
import base64, zlib
changes, i = [], 0
while i < len(d):
    if i < len(orig) and d[i] == orig[i]: i += 1; continue
    if i >= len(orig) and d[i] == 0: i += 1; continue      # zero fill is implied
    j = i+1
    while j < len(d) and j-i < 0xf000 and (d[j] != orig[j] if j < len(orig) else any(d[j:j+8])): j += 1
    changes.append((i, bytes(d[i:j]))); i = j
check = orig + bytes(len(d)-len(orig)); check = bytearray(check)
for o, b in changes: check[o:o+len(b)] = b
assert check == d
ips = b'PATCH'; pos = len(orig)                             # RLE records for the zero fill
while pos < len(d):
    n = min(0xffff, len(d)-pos); ips += pos.to_bytes(3,'big')+b'\0\0'+n.to_bytes(2,'big')+b'\0'; pos += n
for o, b in changes: ips += o.to_bytes(3,'big')+len(b).to_bytes(2,'big')+b
ips += b'EOF'
blob = b''.join(o.to_bytes(4,'little')+len(b).to_bytes(4,'little')+b for o, b in changes)
dist = src.parent/'dist'; dist.mkdir(exist_ok=True)
(dist/'jauts.ips').write_bytes(ips)
t = (src/'patcher_template.py').read_text()
for k, v in {'@SHA_IN@':SHA1, '@SHA_OUT@':hashlib.sha1(d).hexdigest(), '@SIZE@':str(len(d)),
             '@DATA@':'\n'.join(__import__('textwrap').wrap(base64.b64encode(zlib.compress(blob,9)).decode(),100))}.items():
    t = t.replace(k, v)
(dist/'jauts.py').write_text(t)
# native DOS installer
with tempfile.TemporaryDirectory() as tmp:
    f = pathlib.Path(tmp)/'data.bin'
    f.write_bytes(b''.join(o.to_bytes(4,'little')+len(b).to_bytes(2,'little')+b for o, b in changes))
    subprocess.run(['nasm','-fbin',f'-dDATAFILE="{f}"',f'-dCRC_IN={zlib.crc32(orig)}',f'-dCRC_OUT={zlib.crc32(d)}',
        f'-dSIZE_IN={len(orig)}',f'-dSIZE_OUT={len(d)}','-o',dist/'JINSTALL.COM',src/'install.asm'],check=True)
print('changed inside the original file:', sum(len(b) for o,b in changes if o < len(orig)), 'bytes')
out.mkdir(parents=True, exist_ok=True)
(out/'JAUTS.EXE').write_bytes(d)
(out/'bot.sym').write_text(syms)
print(f'bot {len(bot)} bytes ({paras} paras), exe {len(d)} bytes, frame stub {frame:#x}')
