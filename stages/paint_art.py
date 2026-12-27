# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Draws the markings of 330003 as coverage masks (white = marking) into stages/paint_art/. Own vector shapes + three open fonts.
The finished masks are part of the project; this is only needed to change them.
python3 stages/paint_art.py --fonts DIR        DIR holds Montserrat[wght].ttf, LibreBaskerville[wght].ttf and Lato-Semibold.ttf (Lato 2)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = sys.argv[sys.argv.index('--fonts')+1] if '--fonts' in sys.argv else sys.exit('give --fonts DIR'); OUT = H+'/stages/paint_art/'; os.makedirs(OUT, exist_ok=True)
SANS, SERIF, LATO = (os.path.join(F, n) for n in ('Montserrat[wght].ttf', 'LibreBaskerville[wght].ttf', 'Lato-Semibold.ttf'))
SS = 4


def font(path, px, wght): f = ImageFont.truetype(path, px); f.set_variation_by_axes([wght]); return f


def text(s, path, wght, h=256, track=0.):
    """tight mask of a line of text, capital height h pixels; track = extra space between letters in capital heights"""
    f = font(path, h*SS*2, wght); b = f.getbbox('H'); k = h*SS/(b[3]-b[1]); f = font(path, int(h*SS*2*k), wght); x = 0; im = Image.new('L', (int(len(s)*h*SS*2.2), h*SS*3)); d = ImageDraw.Draw(im)
    for i, c in enumerate(s):
        d.text((x+h*SS, h*SS), c, font=f, fill=255, anchor='ls' if 0 else None); x += f.getlength(s[i:i+2])-f.getlength(s[i+1:i+2])+track*h*SS
    return im.crop(im.getbbox())


HALF = [(0, 1.0), (.155, .70), (.20, .665), (.25, .672), (.445, .775), (.345, .235), (.355, .185), (.405, .185), (.66, .47), (.735, .315), (.77, .295), (1.06, .36), (.975, .08), (.99, .025), (1.09, -.03), (.60, -.43), (.585, -.475), (.635, -.64), (.10, -.545), (.055, -.56), (.045, -.60), (.075, -1.05), (0, -1.05)]


def leaf(d, cx, cy, h, fill=255):
    """maple leaf, h = full height, centered"""
    k = h/2.05; P = [(cx+x*k, cy-(y+.025)*k) for x, y in HALF]+[(cx-x*k, cy-(y+.025)*k) for x, y in HALF[::-1]]; d.polygon(P, fill=fill)


# Lato: its 3 has the round top of the photo
def digits(s, h=256, wght=500, gap=.13):
    G = []
    for c in s:
        g = text('0', SANS, wght, h) if c == '0' else None
        if g is None: f = ImageFont.truetype(LATO, h*SS*2); im = Image.new('L', (h*SS*3, h*SS*3)); ImageDraw.Draw(im).text((h*SS//2, 0), c, font=f, fill=255); g = im.crop(im.getbbox())
        G.append(g.resize((round(h*SS*(.80 if c == '0' else .66)), h*SS), Image.LANCZOS))
    W = Image.new('L', (sum(g.width for g in G)+int(gap*h*SS)*(len(G)-1), h*SS)); x = 0
    for g in G: W.paste(g, (x, 0)); x += g.width+int(gap*h*SS)
    return W


def save(im, name, h): im = im.resize((max(1, round(im.width*h/im.height)), h), Image.LANCZOS); im.save(OUT+name+'.png'); print(name, im.size)


def flag(w, h, bar, lf):
    im = Image.new('L', (w*SS, h*SS)); d = ImageDraw.Draw(im); d.rectangle([0, 0, bar*w*SS, h*SS], fill=255); d.rectangle([(1-bar)*w*SS, 0, w*SS, h*SS], fill=255); leaf(d, w*SS/2, h*SS/2, lf*h*SS); return im


save(digits('003'), 'no003', 200)
save(text('RCAF', SANS, 560, track=.06), 'rcaf', 200); save(text('ARC', SANS, 560, track=.06), 'arc', 200)
save(digits('330003'), 'serial', 128); save(text('NO TOW', SANS, 600, track=.05), 'notow', 64)
# roundel: ring and leaf
n = 400*SS; im = Image.new('L', (n, n)); d = ImageDraw.Draw(im); d.ellipse([0, 0, n-1, n-1], fill=255); q = n*.165; d.ellipse([q, q, n-q, n-q], fill=0); leaf(d, n/2, n/2, n*.50); save(im, 'roundel', 400)
save(flag(680, 328, .245, .72), 'flag', 256)
# wordmark: "Canada" with the small flag over the last a; the mask runs from the baseline to the top of the flag
t = text('Canada', SERIF, 400, h=200); top = Image.new('L', (t.width, round(t.height*1.0))); w = round(t.height*.68); h = round(w*.36); W = Image.new('L', (t.width, t.height+round(.02*t.height)))
W.paste(t, (0, W.height-t.height)); g = flag(w//SS, h//SS, .27, .85).resize((w, h), Image.LANCZOS); W.paste(g, (t.width-w+round(.02*w), 0)); save(W, 'canada', 300)
# small crest: crown, ring, wreath foot (no lettering is readable in the photos)
n = 100*SS; im = Image.new('L', (n, round(n*1.35))); d = ImageDraw.Draw(im); c = n/2; y = n*.85
d.ellipse([c-n*.42, y-n*.42, c+n*.42, y+n*.42], outline=255, width=round(n*.09)); d.ellipse([c-n*.2, y-n*.2, c+n*.2, y+n*.2], fill=170); d.polygon([(c-n*.22, n*.42), (c-n*.28, n*.16), (c-n*.1, n*.26), (c, n*.04), (c+n*.1, n*.26), (c+n*.28, n*.16), (c+n*.22, n*.42)], fill=230); save(im, 'crest', 128)
# pilot director letters (heavy, stretched to their size on the belly by paint_a330.director_letters)
for c in 'DFUA': save(text(c, SANS, 700), 'pdl'+c, 128)
