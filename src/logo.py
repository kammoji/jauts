# Copyright (C) 2026 kammoji
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draws the JAUTS! logo: comic book explosion, lettering and a grinning face with a sweat drop."""
import math, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

K = 4                                   # supersampling
W, H = 1500, 560
random.seed(1995)
FONT = '/usr/share/fonts/truetype/ubuntu/Ubuntu[wdth,wght].ttf'   # Ubuntu font, Condensed Extra Bold
img = Image.new('RGBA', (W*K, H*K), (0, 0, 0, 0))

def burst(cx, cy, r_out, r_in, n, fill, outline, width, jitter=0.18, rot=0.0):
    pts = []
    for i in range(2*n):
        r = (r_out if i % 2 == 0 else r_in) * (1 + random.uniform(-jitter, jitter))
        a = rot + math.pi*i/n
        pts.append((cx + r*math.cos(a)*1.45, cy + r*math.sin(a)))
    d = ImageDraw.Draw(img)
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=outline, width=width, joint='curve')

# lettering
letters = [('J', -9, 1.00, -14), ('A', 5, 1.08, 6), ('U', -4, 0.98, -10), ('T', 7, 1.06, 10),
           ('S', -6, 1.02, -6), ('!', 12, 1.15, 0)]

def letter(ch, size, angle):
    f = ImageFont.truetype(FONT, int(230*K*size))
    f.set_variation_by_name('Condensed Extra Bold')
    pad = 60*K
    l, t, r, b = f.getbbox(ch)
    w, h = r-l+2*pad, b-t+2*pad
    # gradient fill clipped to the glyph
    mask = Image.new('L', (w, h)); ImageDraw.Draw(mask).text((pad-l, pad-t), ch, font=f, fill=255)
    grad = Image.new('RGBA', (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        v = y/h
        gd.line([(0, y), (w, y)], fill=(255, int(250-120*v), int(90-90*v), 255))
    glyph = Image.new('RGBA', (w, h)); glyph.paste(grad, (0, 0), mask)
    stroke = Image.new('RGBA', (w, h))
    ImageDraw.Draw(stroke).text((pad-l, pad-t), ch, font=f, fill=(0, 0, 0, 255), stroke_width=13*K, stroke_fill=(0, 0, 0, 255))
    shine = Image.new('L', (w, h)); ImageDraw.Draw(shine).text((pad-l-3*K, pad-t-5*K), ch, font=f, fill=110)
    shine = ImageChops.subtract(shine, ImageChops.offset(mask, -2*K, 7*K).point(lambda v: 255 if v else 0))
    out = Image.new('RGBA', (w, h))
    out.alpha_composite(stroke); out.alpha_composite(glyph)
    white = Image.new('RGBA', (w, h), (255, 255, 230, 0)); white.putalpha(ImageChops.multiply(shine, mask))
    out.alpha_composite(white)
    return out.rotate(angle, resample=Image.BICUBIC, expand=True), stroke.rotate(angle, resample=Image.BICUBIC, expand=True)

x = 120*K
base = H*K*0.52 + 10*K
placed = []
for ch, ang, size, dy in letters:
    g, st = letter(ch, size, ang)
    placed.append((g, st, int(x), int(base - g.height/2 + dy*K)))
    x += g.width - 125*K*size
left = min(px for g, st, px, py in placed)
right = max(px + st.width for g, st, px, py in placed) - 60*K   # minus the glyph padding
cx, cy = (left+right)/2, H*K*0.52
burst(cx+28*K, cy+26*K, 285*K, 190*K, 17, (0, 0, 0, 255), (0, 0, 0, 255), 1)        # drop shadow
burst(cx, cy, 285*K, 190*K, 17, (255, 214, 0, 255), (0, 0, 0, 255), 14*K)
burst(cx, cy, 205*K, 150*K, 15, (255, 106, 0, 255), (0, 0, 0, 255), 8*K, rot=0.2)
burst(cx, cy, 135*K, 100*K, 13, (230, 20, 30, 255), (0, 0, 0, 0), 1, rot=0.5)

# speed dots
d = ImageDraw.Draw(img)
for _ in range(60):
    a = random.uniform(0, 2*math.pi); r = random.uniform(300, 380)*K
    x, y = cx + r*math.cos(a)*1.45, cy + r*math.sin(a)
    if 0 < x < W*K and 0 < y < H*K:
        s = random.uniform(4, 10)*K
        d.ellipse((x-s-3*K, y-s-3*K, x+s+3*K, y+s+3*K), fill=(0, 0, 0, 255))
        d.ellipse((x-s, y-s, x+s, y+s), fill=(255, 150, 0, 255))

for g, st, px, py in placed:                     # shadows first, then letters
    sh = Image.new('RGBA', st.size, (0, 0, 0, 0)); sh.putalpha(st.getchannel('A'))
    img.alpha_composite(sh, (px+14*K, py+14*K))
for g, st, px, py in placed:
    img.alpha_composite(g, (px, py))

# grinning face with sweat drop
fr = 150*K
fx, fy = right + fr + 10*K, H*K*0.50
d = ImageDraw.Draw(img)
d.ellipse((fx-fr+14*K, fy-fr+14*K, fx+fr+14*K, fy+fr+14*K), fill=(0, 0, 0, 255))
face = Image.new('RGBA', (2*fr, 2*fr))
fd = ImageDraw.Draw(face)
for i in range(fr, 0, -1):                       # radial gradient
    v = i/fr
    fd.ellipse((fr-i - 25*K*(1-v), fr-i - 35*K*(1-v), fr+i - 25*K*(1-v), fr+i - 35*K*(1-v)),
               fill=(255, int(200+45*(1-v)), int(40+90*(1-v)**2), 255))
m = Image.new('L', (2*fr, 2*fr)); ImageDraw.Draw(m).ellipse((0, 0, 2*fr-1, 2*fr-1), fill=255)
face.putalpha(m)
img.alpha_composite(face, (int(fx-fr), int(fy-fr)))
d = ImageDraw.Draw(img)
d.ellipse((fx-fr, fy-fr, fx+fr, fy+fr), outline=(0, 0, 0, 255), width=12*K)
# happy squeezed eyes
for ex in (-55, 55):
    e = fx + ex*K; ey = fy - 40*K
    d.arc((e-36*K, ey-26*K, e+36*K, ey+38*K), 200, 340, fill=(60, 30, 10, 255), width=14*K)
# wide open grin
mx0, mx1, my0, my1 = fx-95*K, fx+95*K, fy-5*K, fy+110*K
mouth = Image.new('L', img.size); md = ImageDraw.Draw(mouth)
md.chord((mx0, my0-110*K, mx1, my1), 0, 180, fill=255)
img.alpha_composite(Image.composite(Image.new('RGBA', img.size, (110, 25, 25, 255)), Image.new('RGBA', img.size, (0, 0, 0, 0)), mouth))
teeth = Image.new('L', img.size); ImageDraw.Draw(teeth).rectangle((mx0, my0, mx1, my0+34*K), fill=255)
img.alpha_composite(Image.composite(Image.new('RGBA', img.size, (255, 255, 255, 255)), Image.new('RGBA', img.size, (0, 0, 0, 0)), ImageChops.multiply(teeth, mouth)))
tongue = Image.new('L', img.size); ImageDraw.Draw(tongue).ellipse((fx-60*K, my1-62*K, fx+60*K, my1+30*K), fill=255)
img.alpha_composite(Image.composite(Image.new('RGBA', img.size, (240, 80, 90, 255)), Image.new('RGBA', img.size, (0, 0, 0, 0)), ImageChops.multiply(tongue, mouth)))
d = ImageDraw.Draw(img)
d.chord((mx0, my0-110*K, mx1, my1), 0, 180, outline=(60, 20, 10, 255), width=9*K)
d.line((mx0+10*K, my0, mx1-10*K, my0), fill=(60, 20, 10, 255), width=9*K)
# sweat drop on the right temple
sx, sy = fx + 118*K, fy - 112*K
drop = []
for i in range(101):
    t = 2*math.pi*i/100
    drop.append((sx + 40*K*math.sin(t)*math.sin(t/2)**1.2, sy - 58*K*math.cos(t)))
d.polygon(drop, fill=(110, 190, 255, 255))
d.line(drop + [drop[0]], fill=(0, 0, 0, 255), width=8*K, joint='curve')
d.ellipse((sx+4*K, sy+10*K, sx+18*K, sy+34*K), fill=(235, 248, 255, 255))

img = img.resize((W, H), Image.LANCZOS)
img = img.crop(img.getbbox())
img.save(sys.argv[1] if len(sys.argv) > 1 else 'jauts-logo.png', optimize=True)
print(img.size)
