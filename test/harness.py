# Copyright (C) 2026 kammoji
# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the game in a headless DOSBox and reads/writes guest memory."""
import os, subprocess, time, struct, shutil, pathlib, re
DS=0x18ea0; SH=0x3b0e; SZ=0x46
class Game:
    def __init__(s, exe, files, work, cycles=30000, args=''):
        w=pathlib.Path(work); shutil.rmtree(w,ignore_errors=True); w.mkdir(parents=True)
        for f in pathlib.Path(files).iterdir():
            if f.suffix.upper() in ('.DAT','.FNT','.LEV'): shutil.copy(f,w)
        shutil.copy(exe,w/'GAME.EXE')
        (w/'t.conf').write_text(f'[sdl]\noutput=surface\n[cpu]\ncore=normal\ncycles=fixed {cycles}\n[mixer]\nnosound=true\n[joystick]\njoysticktype=none\n')
        env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy')
        s.log=open(w/'log.txt','w')
        s.p=subprocess.Popen(['dosbox','-conf','t.conf','-c',f'mount c {w}','-c','c:','-c','mem > mem.txt','-c',f'GAME.EXE {args} > out.txt'],cwd=w,env=env,stdout=s.log,stderr=s.log)
        s.w=w; s.base=None
        for _ in range(24):
            time.sleep(.5)
            if s.locate(): return
        s.close(); raise SystemExit('game not found in memory')
    def locate(s):
        s.m=open(f'/proc/{s.p.pid}/mem','r+b',buffering=0)
        for l in open(f'/proc/{s.p.pid}/maps'):
            a=re.match(r'(\w+)-(\w+) rw',l)
            if not a: continue
            lo,hi=int(a[1],16),int(a[2],16)
            if hi-lo<0xa0000 or hi-lo>0x40000000: continue
            try: s.m.seek(lo); b=s.m.read(hi-lo)
            except OSError: continue
            sig=bytes.fromhex('5053515256571e065589e5b8')
            i=b.find(sig)
            while i>=0:      # first handler of the code segment, in an initialised program
                if i>=256 and b[i-256:i-254]==b'\xcd\x20' and b[i+0x146:i+0x152]==sig and b[i+DS+0x3aa2:i+DS+0x3aa4]!=bytes(2):
                    s.base=lo+i; return True
                i=b.find(sig,i+1)
        return False
    def rd(s,o,n): s.m.seek(s.base+o); return s.m.read(n)
    def wr(s,o,b): s.m.seek(s.base+o); s.m.write(b)
    def g8(s,o): return s.rd(DS+o,1)[0]
    def g16(s,o): return struct.unpack('<h',s.rd(DS+o,2))[0]
    def p8(s,o,v): s.wr(DS+o,bytes([v]))
    def p16(s,o,v): s.wr(DS+o,struct.pack('<H',v&0xffff))
    def real(s,o):
        b=s.rd(DS+o,6)
        if not b[0]: return 0.
        m=int.from_bytes(b[1:],'little'); return (-1 if m>>39 else 1)*(1+(m&((1<<39)-1))/2**39)*2.**(b[0]-129)
    def ship(s,i):
        o=SH+i*SZ; return dict(x=s.real(o),y=s.real(o+6),a=s.g16(o+12),vx=s.real(o+14),vy=s.real(o+20),st=s.g8(o+26),dmg=s.g16(o+28),wpn=s.g8(o+30),
            fl=''.join(c if s.g8(o+35+j) else '.' for j,c in enumerate('ULRFS')),shots=s.g16(o+0x32),act=s.g8(o+0x3f),ct=s.g16(o+0x44))
    def seg(s,v,o,n):      # read real-mode v:o
        load=(s.g16(0x3aa2)&0xffff)+0x10
        return s.rd(((v&0xffff)-load)*16+o,n)
    def shot(s,path,which=0xdd4a):
        from PIL import Image
        im=Image.frombytes('P',(320,200),s.seg(s.g16(which),0,64000))
        im.putpalette(bytes(min(255,c*4) for c in s.rd(DS+0xa964,768))); im.convert('RGB').resize((960,600),0).save(path)
    def worldmap(s):
        return s.seg(s.g16(0xa950),0,64000)+s.seg(s.g16(0xa952),0,64000)
    def tap(s,o,t=.6): s.p8(o,1); time.sleep(t)
    def alive(s): return s.p.poll() is None
    def close(s):
        s.p.terminate(); s.p.wait()
