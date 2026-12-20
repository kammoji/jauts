# Copyright (C) 2026 kammoji
# SPDX-License-Identifier: GPL-3.0-or-later
"""match.py PROJECT SCRATCH SECONDS RED GREEN [WEAPON_RED WEAPON_GREEN]  (pilots: - E M J)
Runs a match in a headless DOSBox and prints statistics. Needs Linux and Pillow."""
import sys,time; sys.path.insert(0,sys.path[0]); from harness import *
P,S,T=sys.argv[1],sys.argv[2],float(sys.argv[3]); ct=[0 if c=='-' else ord(c)-0x21 for c in sys.argv[4:6]]; w=[int(x) for x in sys.argv[6:8]]
tag=os.environ.get('TAG','m'); g=Game(P+'/build/JAUTS.EXE',P+'/play',f'{S}/run_{tag}',args='-3')
try:
    time.sleep(4.5); g.tap(0x15d,.8)
    if os.environ.get('LEV'): g.p8(0xa95c,int(os.environ['LEV']))
    g.tap(0x161,.7); g.tap(0x161,.7); g.tap(0x15a,1.5)                 # open PLAYER SETUP
    if os.environ.get('MENU'):                         # exercise the SPACE key on every row
        for row in range(4):
            seq=[]
            for k in range(6):
                seq.append((g.ship(row)['ct'],g.ship(row)['act'])); g.tap(0x15b,.25)
                if k==row: g.shot(f'{S}/{tag}_setup.png')
            print('row',row,[(chr(c+0x21),a) for c,a in seq]); g.tap(0x162,.25)
    for i in (0,1):
        g.p16(SH+i*SZ+0x44,ct[i])
        if w: g.p8(SH+i*SZ+0x1e,w[i])
    g.tap(0x15a,1.5); [g.tap(0x161,.8) for _ in range(2)]
    print('pilots at start', [(chr(g.ship(i)['ct']+0x21), g.ship(i)['act']) for i in range(4)])
    g.tap(0x15a,2.5); t0=time.time(); prev=None; moved=[0,0]; hits=[[],[]]; n=0; rec=[]; shots=0
    lastd=[0,0]; heal=[0,0]; matches=0; up=[0,0]; ranges=[]
    while time.time()-t0<T:
        a=[g.ship(0),g.ship(1)]; n+=1
        if n%40==1: g.p8(0x15d,1)
        for i in (0,1):
            d=a[i]['dmg']-lastd[i]
            if d>0: hits[i].append(d)
            if -4<d<0: heal[i]+=1
            if d<-4: matches+=1; lastd=[0,0]
            lastd[i]=a[i]['dmg']
            if prev: moved[i]+=min(5,abs(a[i]['x']-prev[i]['x'])+abs(a[i]['y']-prev[i]['y']))
        ranges.append(abs(a[0]['x']-a[1]['x'])+abs(a[0]['y']-a[1]['y']))
        if n%25==0 or n<4: rec.append((round(time.time()-t0,1),)+tuple((round(s['x']),round(s['y']),s['a'],round(s['vx'],1),round(s['vy'],1),s['dmg'],s['fl'],s['shots']) for s in a))
        if n==120: g.shot(f'{S}/{tag}_a.png'); open(f'{S}/{tag}_map.bin','wb').write(g.worldmap()); open(f'{S}/{tag}_pal.bin','wb').write(g.rd(DS+0xa964,768))
        prev=a; time.sleep(.05)
    step=max(1,len(rec)//int(os.environ.get('ROWS','30')))
    for r in rec[::step]: print(*r)
    print('weapons',a[0]['wpn'],a[1]['wpn'],'moved',[round(m) for m in moved],'damage events',[len(h) for h in hits],'total',[sum(h) for h in hits],'heal ticks',heal,'new matches',matches,'median range',sorted(ranges)[len(ranges)//2],'alive',g.alive())
finally: g.close()
