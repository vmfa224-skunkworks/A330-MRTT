# VMFA-224 Skunkworks, coffeeware: see LICENSE
"""Glow picture of the light sprites.   python3 stages/fakelight_texture.py OUT.png
1024 x 256, four columns red | green | white | amber (u 0-.25-.5-.75-1). Additive: black = nothing, bright core with a soft halo."""
import os, sys, numpy as np
from PIL import Image
W, H = 1024, 256; C = W // 4
COLS = [(1.0, 0.12, 0.08), (0.1, 1.0, 0.35), (1.0, 1.0, 1.0), (1.0, 0.65, 0.1)]
y, x = np.mgrid[0:H, 0:C]; r = np.hypot((x - C / 2 + .5) / (C / 2), (y - H / 2 + .5) / (H / 2))
core = np.clip(1 - r / 0.26, 0, 1) ** 1.2; halo = np.exp(-(r / 0.55) ** 2) * (r < 1)
img = np.zeros((H, W, 3))
for i, c in enumerate(COLS):
    for k in range(3): img[:, i * C:(i + 1) * C, k] = np.clip(halo * c[k] + core * (0.6 + 0.4 * c[k]), 0, 1)
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True); Image.fromarray((img * 255).astype(np.uint8)).save(sys.argv[1]); print('wrote', sys.argv[1])
