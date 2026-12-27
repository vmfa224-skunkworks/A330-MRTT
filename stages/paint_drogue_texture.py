# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""a330_drogue.png: texture of the hoses, couplings, spring guards, baskets and lamp lenses (material `Drogue`, stages/add_hoses.py and lights_a330.py).
python3 stages/paint_drogue_texture.py OUT.png [size=1024]     (needs numpy and PIL; no photo, no other texture goes in)
UV blocks (v up): hose u 0-.25 (v 0 in the pod, 1 at the guard) | coupling u .27-.48 | hub cap (.62, .02) | guard u .52-.73, v .30-.90 | lens swatches
u .752-.768 | basket u .77-.98: rim band v 0-.225 (outside 0-.10, edge -.15, inside -.225), ribs v .5-1.
Look: drogue_hornet_contact.jpg (905E: white coupling, coiled guard, dark steel ribs, pale fabric rim with a dark clip at every rib)."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
SS = 2; N = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; S = N*SS; rng = np.random.default_rng(330); img = np.zeros((S, S, 3), np.float32)+(70, 71, 72)


def box(u0, v0, u1, v1): return slice(round((1-v1)*S), round((1-v0)*S)), slice(round(u0*S), round(u1*S))
def grid(u0, v0, u1, v1): r = box(u0, v0, u1, v1); h, w = img[r].shape[:2]; return r, *np.meshgrid((np.arange(w)+.5)/w*(u1-u0)+u0, v1-(np.arange(h)+.5)/h*(v1-v0))
def noise(sh, k, a): h, w = sh; n = rng.normal(0, 1, (h//k+2, w//k+2)).astype(np.float32); return np.array(Image.fromarray(n).resize((w, h), Image.BICUBIC))*a
def put(r, g, tint=(1, 1, 1)): img[r] = g[..., None]*np.array(tint, np.float32)
def fill(u0, v0, u1, v1, c): img[box(u0, v0, u1, v1)] = c


# hose: black rubber with a warm tint, a white length band every 2.65 m, two close together near the pod end (last meters of hose), scuffs
r, U, V = grid(0, 0, .25, 1); g = 30+noise(U.shape, 8, 2)+noise(U.shape, 90, 3); put(r, g, (1.04, 1, .97))
for v in [k/10 for k in range(1, 10)]+[.225]: q = (np.abs(V-v) < .0042); img[r] = np.where(q[..., None], np.array((196, 195, 186))+noise(U.shape, 5, 7)[..., None], img[r])
fill(0, .985, .25, 1, (120, 120, 118))
# coupling along its profile: swivel (dark steel), white body with collar and scuffs, rim, throat
r, U, V = grid(.25, 0, .50, 1); g = np.select([V < .13, V < .17, V < .25, V < .54, V < .62, V < .80, V < .87], [92, 60, 150, 214, 206, 196, 150], 34.)+noise(U.shape, 10, 3)+noise(U.shape, 80, 5)
g = np.where(np.abs(V-.385) < .008, 96, g); g = np.where((np.abs(V-.33) < .02) & ((U*70 % 1) < .35), g-60, g); g = np.where((np.abs(V-.60) < .012) & (((U-.27)/.21*32 % 1) < .4), 84, g); put(r, g, (1, 1, .97))
# hub cap and spare block, spring guard: bright coils over dark hose, end fittings
fill(.50, 0, .75, 1, (30, 30, 31)); r, U, V = grid(.50, .30, .75, .90); t = ((V-.30)/.60*36+(U-.52)/.21) % 1; put(r, np.where(t < .55, 66+118*np.sin(np.pi*t/.55)**1.5, 26)+noise(U.shape, 12, 3), (1, .98, .92))
for a, b in ((.29, .345), (.855, .91)): fill(.50, a, .75, b, (128, 126, 120))
# basket rim: pale fabric, dark clip with two rivets at each of the 32 ribs; ribs: dark steel, brighter worn edges
fill(.75, 0, 1, .5, (52, 51, 49)); r, U, V = grid(.76, 0, .99, .232); t = ((U-.77)/.21*32+.5) % 1; g = 188+noise(U.shape, 6, 6)+noise(U.shape, 60, 9)-26*(V > .15); clip = np.abs(t-.5) < .20; g = np.where(clip, 58, g); g = np.where((np.abs(np.abs(t-.5)-.07) < .025) & (np.abs(V-.05) < .006), 150, g); put(r, g, (1, .99, .95))
r, U, V = grid(.75, .5, 1, 1); g = 74+noise(U.shape, 14, 5)+noise(U.shape, 90, 6)+34*np.clip((np.abs(U-.875)-.055)/.02, 0, 1)+22*np.exp(-((V-.56)/.05)**2); put(r, g, (1, .97, .92))
# lenses: the blocks add_hoses.py and lights_a330.py point at
fill(.748, 0, .772, 1, (60, 60, 62))
for v, c in ((.05, (255, 176, 40)), (.15, (92, 62, 24)), (.25, (70, 255, 110)), (.35, (22, 70, 36)), (.45, (255, 40, 40)), (.52, (80, 18, 18)), (.59, (255, 255, 250)), (.66, (120, 122, 124)), (.73, (40, 255, 60)), (.80, (72, 84, 76)), (.87, (40, 255, 90)), (.94, (16, 70, 34))): fill(.75, v, .77, v+.05, c)
# smoked glass with a hint of its color: director lamps when off (used by add_boom.py: red .425, amber .125, green .325)
for v, c in ((.10, (36, 29, 20)), (.30, (18, 32, 25)), (.40, (36, 20, 21))): fill(.75, v, .77, v+.05, c)
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((N, N), Image.LANCZOS); os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True); im.save(sys.argv[1]); print('DROGUE TEXTURE', sys.argv[1], im.size)
