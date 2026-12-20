/* Copyright (C) 2026 kammoji
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
/* CPU player for AUTS v1.20 (DOS, 1995).
 *
 * Independent code: contains nothing from the original game. It runs once per
 * frame for each CPU ship, looks at the game state, and sets the same five
 * control flags that the keyboard would set. Physics, weapons and damage stay
 * entirely in the hands of the original game.
 *
 * Freestanding 16-bit real mode, 386+. CS=DS=ES=SS=our segment, FS=game data.
 */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
typedef signed char s8;   typedef short s16;          typedef int s32;

#define FS __attribute__((address_space(257)))
#define G8(o)  (*(volatile u8  FS *)(u32)(o))
#define G16(o) (*(volatile u16 FS *)(u32)(o))
#define G32(o) (*(volatile u32 FS *)(u32)(o))

/* ---- game data ---- */
#define SHIP0      0x3b0e
#define SHIP_SIZE  0x46
enum { S_X=0, S_Y=6, S_ANG=0x0c, S_VX=0x0e, S_VY=0x14, S_STAT=0x1a, S_DMG=0x1c,
       S_WPN=0x1e, S_RELOAD=0x1f, S_UP=0x23, S_LEFT, S_RIGHT, S_FIRE, S_SPECIAL,
       S_ACTIVE=0x3f, S_CTRL=0x44 };
#define ST_CLOAK 0x01
#define ST_MAGNO 0x08
#define DEAD     0x40
#define MAPSEG_A 0xa950          /* rows 0..199   */
#define MAPSEG_B 0xa952          /* rows 200..399 */
#define JOY_X    0x172           /* 0xbad = no joystick */
#define BULLET_VX_TAB 0x81ce     /* real48[], indexed by angle+90 */

#define W 320
#define H 400
#define C_WATER 0x27
#define ISPAD(c) ((c) >= 0x5c && (c) <= 0x5f)

/* Control types. The menu prints chr(0x21+type): '!' keyboard,
 * E = Easy, M = Medium, J = Jauts! */
#define CT_EASY   ('E'-0x21)
#define CT_MEDIUM ('M'-0x21)
#define CT_JAUTS  ('J'-0x21)

/* ---- physics, 16.16 fixed point ---- */
#define FX(v)   ((s32)((v)*65536.0))
#define GRAV    FX(0.02)
#define VMAX    FX(2.0)
#define WATER_A FX(0.09)
#define WATER_V FX(0.6)

/* sin(8k degrees) * 4096; headings are always 90+8n degrees */
static const s16 SIN8[45] = {
 0,570,1129,1666,2171,2633,3044,3396,3681,3896,4034,4094,4074,3975,3798,3547,
 3228,2845,2408,1924,1404,852,286,-286,-852,-1404,-1924,-2408,-2845,-3228,-3547,
 -3798,-3975,-4074,-4094,-4034,-3896,-3681,-3396,-3044,-2633,-2171,-1666,-1129,-570 };
/* heading index k means angle 90+8k: x = cos = -sin(8k), up = sin = cos(8k) */
static s32 dirx(int k){ return -SIN8[k]; }
static s16 COS8[45];
static s32 diry(int k){ return -COS8[k]; }           /* screen y grows downwards */

#define CW 40
#define CH 50
#define NC (CW*CH)
#define FAR_AWAY 255

typedef struct { s32 x, y, vx, vy; int k; } Body;
typedef struct {
    int goal; int age;           /* goal cell the field was built for */
    int heal; int clock; int lx, ly;  /* position at the last progress check */
    int fire_t; int hold_t; int want_k, want_th; int esc; int ex, ey; int noise; int think; int shots;
} Brain;

static u8  solid[NC];            /* 0 free, 1 tight, 2 blocked */
static u8  dist[4][NC];
static u16 queue[NC];
static Brain brain[4];
static u16 pads[24]; static int npads;
static int scan;
static s32 muzzle;               /* 16.16 pixels per frame */
static u32 rng = 0x1d872b41;
static int ready;

static u32 rnd(void){ rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5; return rng; }
static int iabs(int v){ return v<0?-v:v; }

static int pixel(int x, int y)
{
    u32 v; u16 seg;
    if ((u32)x >= W || (u32)y >= H) return 1;
    if (y < 200) seg = G16(MAPSEG_A); else { seg = G16(MAPSEG_B); y -= 200; }
    __asm__ volatile("movw %w1,%%gs\n\tmovzbl %%gs:(%2),%0" : "=r"(v) : "r"(seg), "r"(y*320+x));
    return v;
}
static int passable(int c){ return c==0 || c==C_WATER; }

/* Turbo Pascal 6-byte real -> 16.16 */
static s32 real48(u32 o)
{
    u32 e = G8(o), hi = G32(o+2), m; int sh;
    if (!e) return 0;
    m = hi | 0x80000000u;                /* value = m/2^32 * 2^(e-128) */
    sh = 32-16-((int)e-128);
    if (sh <= 0 || sh > 31) return 0;
    m >>= sh;
    return (hi & 0x80000000u) ? -(s32)m : (s32)m;
}
static int R(s32 f){ return (f + 0x8000) >> 16; }

/* ---- map knowledge ---- */
static void scan_cell(int c)
{
    int cx = (c%CW)*8, cy = (c/CW)*8, free = 0, i, j;
    for (j=1; j<8; j+=2) for (i=1; i<8; i+=2) {
        int p = pixel(cx+i, cy+j);
        if (passable(p)) free++;
        else if (ISPAD(p)) {
            int n, y = cy+j;
            while (y > 0 && ISPAD(pixel(cx+i, y))) y--;
            if (!passable(pixel(cx+i, y))) continue;
            u16 cell = (y>>3)*CW + ((cx+i)>>3);
            for (n=0; n<npads && pads[n]!=cell; n++) ;
            if (n==npads && npads<24) pads[npads++] = cell;
        }
    }
    solid[c] = free >= 12 ? 0 : free >= 5 ? 1 : 2;
}

/* breadth first distance field from one cell, or from every pad (goal<0) */
static void flood(u8 *d, int goal, int limit)
{
    int h=0, t=0, i;
    for (i=0; i<NC; i++) d[i] = FAR_AWAY;
    if (goal >= 0) { d[goal]=0; queue[t++]=goal; }
    else for (i=0; i<npads; i++) if (d[pads[i]]) { d[pads[i]]=0; queue[t++]=pads[i]; }
    while (h<t) {
        int c = queue[h++], x = c%CW, v = d[c]+1;
        if (v >= FAR_AWAY) break;
#define TRY(cond,n) if ((cond) && d[n]==FAR_AWAY && solid[n] <= limit) { d[n]=v; queue[t++]=n; }
        TRY(x>0, c-1) TRY(x<CW-1, c+1) TRY(c>=CW, c-CW) TRY(c<NC-CW, c+CW)
    }
}

static int clear_line(int x0, int y0, int x1, int y1)
{
    int dx=x1-x0, dy=y1-y0, n = iabs(dx)>iabs(dy)?iabs(dx):iabs(dy), i;
    s32 x=x0<<16, y=y0<<16, sx, sy;
    if (n < 2) return 1;
    sx = (dx<<16)/n*2; sy = (dy<<16)/n*2;
    for (i=2; i<n; i+=2) { x+=sx; y+=sy; if (!passable(pixel(R(x),R(y)))) return 0; }
    return 1;
}

static int cell_of(int x, int y)
{
    if (x<0) x=0; if (x>=W) x=W-1; if (y<0) y=0; if (y>=H) y=H-1;
    return (y>>3)*CW + (x>>3);
}

/* ---- flight model: mirrors one frame of the game's own ship update.
 * Returns impact damage, or -1 when it lands on a pad. ---- */
static int step(Body *b, int turn, int thrust)
{
    int p, hit;
    if (thrust) {
        b->vx += dirx(b->k)*8/5;            /* 0.1 * 65536 / 4096 */
        b->vy += diry(b->k)*8/5;
        if (b->vx >  VMAX) b->vx =  VMAX; if (b->vx < -VMAX) b->vx = -VMAX;
        if (b->vy >  VMAX) b->vy =  VMAX; if (b->vy < -VMAX) b->vy = -VMAX;
    }
    b->k += turn; if (b->k<0) b->k+=45; if (b->k>=45) b->k-=45;
    b->vy += GRAV; if (b->vy > VMAX) b->vy = VMAX;
    p = pixel(R(b->x+b->vx), R(b->y+b->vy));
    if (p == 0) { b->x += b->vx; b->y += b->vy; return 0; }
    if (ISPAD(p)) { b->vx = b->vy = 0; b->k = 0; return -1; }
    if (p == C_WATER) {
        b->vy -= WATER_A;
        if (b->vy < -WATER_V) b->vy = -WATER_V;
        if (b->vx < -WATER_V) b->vx = -WATER_V;
        if (b->vx >  WATER_V) b->vx =  WATER_V;
        b->x += b->vx; b->y += b->vy; return 0;
    }
    hit = R((iabs(b->vx)+iabs(b->vy))/5*12);
    b->vx = b->vy = 0;
    return hit;
}
static int turn_to(int k, int want)
{
    int d = want-k; if (d<0) d+=45;
    return d==0 ? 0 : d<=22 ? 1 : -1;
}
static int turn_dist(int a, int b){ int d=iabs(a-b); return d>22 ? 45-d : d; }

/* best heading index for a direction */
static int heading(s32 dx, s32 dy)
{
    int k, best=0; s32 bv=-0x7fffffff;
    while (iabs(dx)>2000 || iabs(dy)>2000) { dx/=2; dy/=2; }
    for (k=0; k<45; k++) { s32 v = dirx(k)*dx + diry(k)*dy; if (v>bv) { bv=v; best=k; } }
    return best;
}

/* ---- menu: SPACE in PLAYER SETUP ----
 * keyboard -> CPU easy -> medium -> jauts! -> (off) -> keyboard
 * ships 1 and 2 can not be switched off, ship 4 has joysticks instead of keys */
#define bot_para 0x26e7          /* our segment relative to the game code segment */
#ifndef STR_BASE
#error STR_BASE must be the offset of the menu glyph strings in the game code segment
#endif
static void menu_space(int row)
{
    u32 s = SHIP0 + row*SHIP_SIZE;
    int t = G16(s+S_CTRL), on = G8(s+S_ACTIVE), joy = G16(JOY_X) != 0xbad;
    if (row > 3) return;
    if (row >= 2 && !on) { on = 1; t = row==2 ? 0 : joy ? 2 : CT_EASY; }
    else if (t == CT_EASY)   t = CT_MEDIUM;
    else if (t == CT_MEDIUM) t = CT_JAUTS;
    else if (t == CT_JAUTS)   { t = row==3; if (row >= 2) on = 0; }
    else if (row==3 && t==2) t = 3;
    else t = CT_EASY;
    G16(s+S_CTRL) = t;
    if (row >= 2) G8(s+S_ACTIVE) = on;
    if (row < 3) {               /* glyph the menu shows when it is opened again */
        u16 cs; __asm__("movw %%cs,%w0" : "=r"(cs));
        cs -= bot_para;
        __asm__ volatile("movw %w0,%%gs\n\tmovb %b1,%%gs:(%2)"
                         : : "r"(cs), "q"(0x21+t), "r"(STR_BASE+row*2+1));
    }
}

/* ---- skill levels ---- */
static const struct {
    u8 react;      /* frames between decisions */
    u8 reload;     /* minimum frames between gun shots, plus up to the same again */
    u8 noise;      /* aiming error, in steps of 8 degrees either way */
    u8 sight;      /* how far it notices you */
    u8 special;    /* uses the special weapon on 1 of this many chances */
    u8 retreat;    /* damage (of 64) at which it flies home to repair */
} SKILL[3] = {
    { 7, 20, 3, 100, 24, 26 },      /* Easy   */
    { 4, 10, 2, 135,  6, 32 },      /* Medium */
    { 1,  2, 0, 170,  1, 36 },      /* Jauts! */
};

/* ---- per-frame control ---- */
static void init(void)
{
    int i;
    for (i=0; i<45; i++) {       /* cos(8k) = sin(90-8k); 90 is not a multiple of 8 */
        /* interpolate between sin(8j) and sin(8j+8) at +2 degrees */
        int j = (11-i+90)%45, n=(j+1)%45;
        COS8[i] = (SIN8[j]*3 + SIN8[n])/4;
    }
    for (i=0; i<NC; i++) scan_cell(i);
    for (i=0; i<4; i++) { brain[i].goal=-2; brain[i].age=0; }
    muzzle = iabs(real48(BULLET_VX_TAB + 90*6));   /* |v| at angle 0: cos = 1 */
    if (muzzle < FX(0.5) || muzzle > FX(30)) muzzle = FX(4);
    ready = 1;
}

static void control(u32 s)
{
    int id = (s-SHIP0)/SHIP_SIZE, i, n, ct = G16(s+S_CTRL), wpn = G8(s+S_WPN);
    int level = ct==CT_EASY ? 0 : ct==CT_JAUTS ? 2 : 1;
    Brain *m = &brain[id&3];
    u8 *d = dist[id&3];
    Body me; int px, py, dmg = G16(s+S_DMG), stat = G8(s+S_STAT);
    u32 t = 0; s32 best = 0x7fffffff;
    s32 ex=0, ey=0, evx=0, evy=0; int range=9999, see=0, aim=-1, aimerr=99;

    if (!ready) init();
    rng += G8(s) + G8(s+6);
    for (i=0; i<60; i++) {                       /* keep up with changing terrain */
        if (++scan >= NC) { scan = 0; }
        if (scan == 0 && (rnd()&1)) npads = 0;
        scan_cell(scan);
    }

    me.x=real48(s+S_X); me.y=real48(s+S_Y); me.vx=real48(s+S_VX); me.vy=real48(s+S_VY);
    { int a=((s16)G16(s+S_ANG)-90)%360; if (a<0) a+=360; me.k=((a+4)/8)%45; }
    px=R(me.x); py=R(me.y);

    for (i=S_UP; i<=S_SPECIAL; i++) G8(s+i) = 0;

    /* nearest living opponent; a cloaked one is only noticed when close */
    for (i=0; i<4; i++) {
        u32 o = SHIP0+i*SHIP_SIZE; s32 q;
        if (o==s || !G8(o+S_ACTIVE) || (s16)G16(o+S_DMG) >= DEAD) continue;
        q = iabs(R(real48(o+S_X))-px) + iabs(R(real48(o+S_Y))-py);
        if ((G8(o+S_STAT)&ST_CLOAK) && q > 50) q += 2000;
        if (q < best) { best=q; t=o; }
    }
    if (t) {
        ex=real48(t+S_X); ey=real48(t+S_Y); evx=real48(t+S_VX); evy=real48(t+S_VY);
        i=iabs(R(ex)-px); n=iabs(R(ey)-py);
        range = i>n ? i+n*3/8 : n+i*3/8;
        see = best < 2000 && range < SKILL[level].sight && clear_line(px,py,R(ex),R(ey));
    }

    /* lead the target: bullets inherit our speed and drop slightly */
    if (see) {
        s32 ax=0, ay=0; int f = 0, r;
        for (i=0; i<2; i++) {
            ax = (ex-me.x) + (evx-me.vx)*f; ay = (ey-me.y) + (evy-me.vy)*f - f*f*(65536/64);
            { int a=iabs(ax>>8), b=iabs(ay>>8); r = a>b ? a+b*3/8 : b+a*3/8; }
            f = r / ((muzzle>>8) ? (muzzle>>8) : 1); if (f>60) f=60;
        }
        if (--m->think <= 0) {                   /* human-like aiming error */
            m->think = 12 + (rnd()&15);
            m->noise = (int)(rnd()%(2*SKILL[level].noise+1)) - SKILL[level].noise;
        }
        aim = heading(ax>>8, ay>>8) + m->noise;
        if (aim<0) aim+=45; if (aim>=45) aim-=45;
        aimerr = turn_dist(me.k, aim);
    }

    /* retreat to a landing pad when badly hurt */
    if (dmg > SKILL[level].retreat && npads) m->heal = 1;
    if (t && dmg < 10) m->heal = 0;
    if (!t && npads) m->heal = 1;         /* the match ends when the winner lands */
    if (!npads || (dmg < 24 && see && range < 90)) m->heal = 0;

    { /* refresh the route */
        int goal = m->heal ? -1 : t ? cell_of(R(ex),R(ey)) : cell_of(px,py);
        if (--m->age <= 0 || (m->goal==-1) != (goal==-1)) {
            flood(d, goal, 0);
            /* no comfortable route: squeeze through the narrow gaps as well */
            if (d[cell_of(px,py)] == FAR_AWAY) flood(d, goal, 1);
            m->goal = goal; m->age = 10 + id*3;
        }
    }

    int wx=px, wy=py, here=cell_of(px,py), hold;
    { /* follow the field downhill while the straight line stays clear */
        int c=here;
        for (n=0; n<9; n++) {
            int x=c%CW, b=c, v=d[c], cx, cy;
            /* alternate axis order so that the path runs diagonally */
#define PICK(cond,q) if ((cond) && d[q]<v) { v=d[q]; b=q; }
            if (n&1) { PICK(x>0,c-1) PICK(x<CW-1,c+1) PICK(c>=CW,c-CW) PICK(c<NC-CW,c+CW) }
            else     { PICK(c>=CW,c-CW) PICK(c<NC-CW,c+CW) PICK(x>0,c-1) PICK(x<CW-1,c+1) }
            if (b==c) break;
            cx=(b%CW)*8+4; cy=(b/CW)*8+4;
            if (n && !clear_line(px,py,cx,cy)) break;
            c=b; wx=cx; wy=cy;
        }
        if (m->heal && d[c]==0) wy = (c/CW)*8+10;     /* settle down onto the pad */
    }
    hold = (wpn==12 || wpn==14) ? 12 : 55;            /* preferred fighting distance */
    if (see && !m->heal) { wx=R(ex); wy=R(ey); } else hold = 0;

    /* sitting on a pad while healing: just wait */
    if (m->heal && ISPAD(pixel(px,py+1))) return;

    /* No progress for a while and nobody to shoot at: fly to some random spot
     * in plain sight first, then look for another way round. */
    if (see) { m->clock = 0; m->lx = px; m->ly = py; }
    if (++m->clock >= 50) {
        if (iabs(px-m->lx) + iabs(py-m->ly) < 16)
            for (i=0; i<40; i++) {
                int x = px + (int)(rnd()%161) - 80, y = py + (int)(rnd()%141) - 90;
                if (iabs(x-px)+iabs(y-py) < 35 || pixel(x,y) || !clear_line(px,py,x,y)) continue;
                m->ex = x; m->ey = y; m->esc = 45; break;
            }
        m->clock = 0; m->lx = px; m->ly = py;
    }
    if (m->esc > 0) { m->esc--; wx = m->ex; wy = m->ey; hold = 0; if (see) m->esc = 0; }

    /* Try manoeuvres in the flight model, keep the best. */
    int bk=me.k, bth=0; s32 bs=0x7fffffff;
    {
        int want = heading(wx-px, wy-py), c, T = 22;
        for (c=0; c<22; c++) {
            Body b = me; int k, th, pen=0, j, near; s32 sc;
            if (c < 18) { k = want + (c>>1)*5; th = c&1; }  /* 9 headings, thrust / coast */
            else if (c==18) { k=0; th=1; }                  /* straight up */
            else if (c==19) { k=me.k; th=0; }
            else if (aim>=0) { k=aim; th=c&1; }
            else break;
            k %= 45;
            near = 9999;
            for (j=0; j<T; j++) {
                int tr = turn_to(b.k,k);
                int r = step(&b, tr, th && turn_dist(b.k,k)<=3);
                if (r > 0) pen += r*(40-j);
                if (r < 0) { if (!m->heal) pen += 30; break; }
            }
            i=iabs(R(b.x+b.vx*12)-wx); n=iabs(R(b.y+b.vy*12)-wy);
            near = i>n ? i+n*3/8 : n+i*3/8;
            sc = iabs(near-hold)*4 + pen*6;
            if (aim>=0 && !m->heal) sc += turn_dist(b.k,aim)*(range<110?14:7);
            if (pen==0 && (!passable(pixel(R(b.x+b.vx*8),R(b.y+b.vy*8))))) sc += 60;
            if (sc < bs) { bs=sc; bk=k; bth=th; }
        }
    }

    /* Slower pilots stick to a decision for a few frames. */
    if (--m->hold_t <= 0) {
        m->hold_t = SKILL[level].react;
        m->want_k = bk; m->want_th = bth;
    }
    i = turn_to(me.k, m->want_k);
    if (i>0) G8(s+S_LEFT)=1; else if (i<0) G8(s+S_RIGHT)=1;
    if (m->want_th && turn_dist(me.k,m->want_k)<=3) G8(s+S_UP)=1;

    /* ---- guns ---- the game wants the key released between shots */
    if (m->fire_t > 0) m->fire_t--;
    { int tol = range<30 ? 3 : range<70 ? 1 : 0;
      if (see && aimerr<=tol && m->fire_t==0) {
        G8(s+S_FIRE)=1;
        m->fire_t = SKILL[level].reload + rnd()%SKILL[level].reload;
      } }

    /* ---- special weapon ---- */
    if ((s16)G16(s+S_RELOAD) > 0 && wpn != 13 && wpn != 14) return;
    n = 0;
    switch (wpn) {
    case 2:  /* cloaker: switch on and stay hidden */
        n = !(stat&ST_CLOAK) && !(rnd()&31); break;
    case 3:  /* magnofilter: shield up in a fight, down otherwise (blocks docking) */
        n = ((stat&ST_MAGNO)!=0) != (see && !m->heal && range<130);
        n = n && !(rnd()&7); break;
    case 4:  /* rear turret */
        n = see && turn_dist((me.k+22)%45, aim)<=2; break;
    case 5: n = see && range<70; break;                              /* multicannon */
    case 7: case 8:                                                  /* mine, nucleus */
        n = t && range<90 && turn_dist(me.k, heading(R(ex)-px,R(ey)-py))>10; break;
    case 13: n = !(rnd()&63); break;                                 /* troopers */
    case 14: n = see && range<40 && aimerr<=4; break;                /* hell fire */
    case 15: n = see && range<150 && aimerr<=1; break;               /* machinegun */
    case 16: n = see && range<70; break;                             /* sonicboom */
    case 17: n = see && range<70 && aimerr<=3; break;                /* fan */
    case 18: n = see && range<35; break;                             /* toxic dump */
    case 20: n = see && range>25 && aimerr<=8; break;                /* missile */
    case 21: n = see && range>40 && range<120; break;                /* blackhole */
    case 12: case 0: case 1: break;                                  /* passive / none */
    default: n = see && range<130 && aimerr<=1; break;               /* aimed shots */
    }
    if (n && rnd()%SKILL[level].special == 0) G8(s+S_SPECIAL)=1;
}

/* ---- title screen: the floating "1.20" becomes "1.20" + "JAUTS!" ----
 * The game normally prints "1.20" with its marble font and grabs it as a
 * bitmap. We build the bitmap from the same font instead, with a second line. */
#define FONT_PTR  0x3ac0          /* far pointer to the 16x16 marble font */
#define TITLE_PTR 0xc95a          /* far pointer to the floating bitmap   */
#define TW 86
#define L1 16                     /* "1.20": full size  */
#define GAP 3                     /* rows between the lines */
#define L2 16                     /* "JAUTS!" */
static u8 title[4 + TW*(L1+GAP+L2)];

static u32 font_px(int ch, int x, int y)  /* glyphs are stored column by column */
{
    u32 v, p = G16(FONT_PTR) + ((ch-0x20)<<8) + x*16 + y; u16 seg = G16(FONT_PTR+2);
    __asm__ volatile("movw %w1,%%gs\n\tmovzbl %%gs:(%2),%0" : "=r"(v) : "r"(seg), "r"(p&0xffff));
    return v;
}
/* exclamation mark: the font has none, so use the stem of I and the full stop */
static u32 glyph(int ch, int x, int y)
{
    if (ch != '!') return font_px(ch, x, y);
    if (y <= 9) return font_px('I', x, y);
    return y >= 11 ? font_px('.', x+1, y) : 0;
}
static void span(int ch, int *a, int *b)
{
    int x, y; *a = 16; *b = -1;
    for (x=0; x<16; x++) for (y=0; y<16; y++) if (glyph(ch,x,y)) { if (x<*a) *a=x; if (x>*b) *b=x; }
}
static void build_title(void)
{
    static const char two[] = "JAUTS!";
    int i, x, y, w = 0, a, b, pos;
    u8 *px = title + 4;
    ((u16 *)title)[0] = TW; ((u16 *)title)[1] = L1+GAP+L2;
    for (i=0; i<4; i++)                                  /* exactly as the game prints it */
        for (x=0; x<16; x++) for (y=0; y<16; y++) {
            int tx = (TW-70)/2 + i*17 + x;
            if (tx < TW) { u32 v = font_px("1.20"[i], x, y); if (v) px[y*TW+tx] = v; }
        }
    for (i=0; two[i]; i++) { span(two[i], &a, &b); w += b-a+1 + (two[i+1] ? 1 : 0); }
    pos = (TW-w)/2;
    for (i=0; two[i]; i++) {
        span(two[i], &a, &b);
        for (x=a; x<=b; x++) for (y=0; y<L2; y++) {
            u32 v = glyph(two[i], x, (y*15+L2/2)/(L2-1) > 15 ? 15 : (y*15+L2/2)/(L2-1));
            if (v && pos+x-a < TW) px[(L1+GAP+y)*TW + pos+x-a] = v;
        }
        pos += b-a+2;
    }
    { u16 cs; __asm__("movw %%cs,%w0" : "=r"(cs)); G16(TITLE_PTR) = (u16)(u32)title; G16(TITLE_PTR+2) = cs; }
}

void bot_main(u32 fn, u32 row, u32 ship)
{
    if (fn == 0) control(ship);
    else if (fn == 1) menu_space(row);
    else if (fn == 2) build_title();
}
