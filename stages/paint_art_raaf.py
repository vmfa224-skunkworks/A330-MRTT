# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Masks for the livery raaf_a39_002, drawn like paint_art.py (own vector shapes after our reference photos + the open Montserrat font) into stages/paint_art/ as raaf_....
`_r` = the version for the right side: animals always face the nose, lettering is never mirrored. python3 stages/paint_art_raaf.py --fonts DIR (fonts: see paint_art.py)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageOps
F = Image.LANCZOS; SS = 4
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): import paint_art as A           # its letters and fonts (rewrites the Canadian masks with the same bytes)


def smooth(P, n=8):
    """closed Catmull-Rom curve through P; a point given as (x, y, 1) stays a corner"""
    out = []; m = len(P)
    for i in range(m):
        p0, p1, p2, p3 = (P[(i+k) % m] for k in (-1, 0, 1, 2)); a = lambda k: 0 if len(p1) > 2 else (p2[k]-p0[k])/2; b = lambda k: 0 if len(p2) > 2 else (p3[k]-p1[k])/2
        for j in range(n): t = j/n; out.append(tuple((2*t**3-3*t*t+1)*p1[k]+(t**3-2*t*t+t)*a(k)+(-2*t**3+3*t*t)*p2[k]+(t**3-t*t)*b(k) for k in (0, 1)))
    return out


def canvas(w, h): im = Image.new('L', (w*SS, h*SS)); return im, ImageDraw.Draw(im)
def both(im, name, h, mirror=True):
    """im = as seen on the LEFT side"""
    A.save(im, 'raaf_'+name, h)
    if mirror: A.save(ImageOps.mirror(im), 'raaf_'+name+'_r', h)


# kangaroo, facing right (traced by eye on raaf_a39_002_nose_right.jpg, 900 px crop: ring center (450, 459), radius 402)
K = [(199, 450, 1), (206, 455), (214, 478), (235, 492), (262, 493), (298, 474), (340, 438), (385, 399), (425, 379), (465, 378), (503, 393), (532, 422), (548, 450), (567, 457), (590, 452), (605, 440), (592, 432), (575, 415), (571, 410, 1), (592, 416), (610, 428), (622, 442), (646, 451), (668, 463), (683, 473), (680, 487), (655, 486), (632, 487), (612, 499), (590, 515),
     (566, 524), (545, 528), (532, 548), (521, 566), (507, 564), (502, 548, 1), (513, 551), (519, 540), (524, 512), (505, 510), (484, 516), (488, 550), (497, 592), (520, 610), (552, 630), (580, 641), (598, 662, 1), (572, 662), (548, 646), (505, 618), (478, 608), (474, 580), (470, 550), (457, 516), (430, 507), (400, 488), (372, 466), (345, 480), (300, 502), (262, 513), (228, 505), (207, 485), (200, 465)]
im, d = canvas(400, 400); c = 200*SS; k = c/402
d.ellipse([0, 0, 2*c-1, 2*c-1], fill=255); r = c*.665; d.ellipse([c-r, c-r, c+r, c+r], fill=0); d.polygon([(c+(x-445)*k, c+(y-478)*k) for x, y in smooth(K)], fill=255)
both(ImageOps.mirror(im), 'roundel', 400)
# squadron emblem: heron through a compass ring (left side: beak to the left), after the 13 x enlargement of kc30_side_boom_deployed.jpg; ring center (1660, 393), radius 222
B1 = [(1436, 318, 1), (1470, 324), (1520, 338), (1552, 350), (1590, 372), (1618, 374), (1642, 350), (1660, 300), (1680, 235), (1715, 180), (1770, 135), (1848, 95, 1), (1822, 160), (1795, 220), (1762, 265), (1742, 290), (1740, 330), (1722, 375), (1722, 420), (1745, 450), (1800, 480), (1925, 533, 1), (1850, 522), (1782, 502), (1800, 535), (1870, 612, 1), (1800, 560), (1740, 510), (1690, 485), (1672, 462), (1655, 430), (1610, 400), (1560, 372), (1500, 345)]
B2 = [(1566, 428, 1), (1592, 455), (1622, 484, 1), (1590, 520), (1545, 565), (1510, 620), (1478, 672, 1), (1474, 610), (1478, 545), (1492, 498), (1530, 474)]
BELLY = [(1470, 332), (1530, 385), (1570, 432), (1610, 478), (1650, 494), (1690, 486)]
im, d = canvas(620, 665); T = lambda p: ((p[0]-1350)*SS, (p[1]-45)*SS); o = T((1660, 393)); R = 222*SS; w = 9*SS
d.ellipse([o[0]-R, o[1]-R, o[0]+R, o[1]+R], outline=255, width=w)
for a in (90, 180, 0):                                             # three spear heads outside the ring: down, left, right
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); q = lambda u, v: (o[0]+(ca*u-sa*v)*SS, o[1]+(sa*u+ca*v)*SS); d.polygon([q(224, -12), q(252, -26), q(310, 0), q(252, 26), q(224, 12)], fill=255)
top = lambda x, y: (o[0]+x*SS, o[1]-(222+y)*SS)                     # fleur-de-lis on top
d.polygon([top(*p) for p in ((-6, -28), (-8, 34), (-13, 62), (0, 112), (13, 62), (8, 34), (6, -28))], fill=255); d.rectangle([*top(-22, 34), *top(22, 24)], fill=255)
for s in (-1, 1): d.line([top(s*x, y) for x, y in ((7, 34), (20, 58), (36, 62), (46, 46), (42, 32))], fill=255, width=12*SS, joint='curve')
d.polygon([T(p) for p in smooth(BELLY+[(1660, 430), (1560, 370)])], fill=0)
for q in (B1, B2): d.polygon([T(p) for p in smooth(q)], fill=255)
d.line([T(p) for p in BELLY], fill=255, width=6*SS, joint='curve')
both(im, 'emblem', 400)
# title and serial
t = A.text('ROYAL AUSTRALIAN AIR FORCE', A.SANS, 560, h=160, track=.10); s = .20*t.height; im = Image.new('L', (t.width+round(s), t.height)); im.paste(t, (0, 0)); im = im.transform(im.size, Image.AFFINE, (1, .20, -s, 0, 1, 0), resample=Image.BICUBIC); both(im, 'title', 200, False)
both(A.text('A39-002', A.SANS, 520, h=200, track=.08), 'serial', 128, False); both(A.digits('002'), 'no002', 200, False)
# flag (left side only: union toward the nose): dark field = marking, crosses and stars stay skin
im, d = canvas(600, 300); W, H = 600*SS, 300*SS; d.rectangle([0, 0, W, H], fill=255); uw, uh = W/2, H/2; L_ = lambda p, w, f: d.line([(p[0]*uw, p[1]*uh), (p[2]*uw, p[3]*uh)], fill=f, width=round(w*uh))
for p in ((0, 0, 1, 1), (0, 1, 1, 0)): L_(p, .20, 40); L_(p, .07, 255)
L_((.5, 0, .5, 1), .36, 40); L_((0, .5, 1, .5), .36, 40); L_((.5, 0, .5, 1), .20, 255); L_((0, .5, 1, .5), .20, 255); d.rectangle([uw, 0, W, H], fill=255); d.rectangle([0, uh+1, W, H], fill=255)


def star(x, y, r, n=7): d.polygon([(x*W+r*W*(1 if i % 2 == 0 else .45)*math.sin(math.pi*i/n), y*H-r*W*(1 if i % 2 == 0 else .45)*math.cos(math.pi*i/n)) for i in range(2*n)], fill=40)


star(.25, .75, .075); [star(*p, .035) for p in ((.75, .17), (.63, .44), (.86, .37), (.75, .83))]; star(.80, .54, .02, 5)
both(im, 'flag', 200, False)
