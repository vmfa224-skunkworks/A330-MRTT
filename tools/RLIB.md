<!-- VMFA-224 Skunkworks, coffeeware: see LICENSE -->
# rlib for the A330: how to use it (details in the docstrings)

`import rlib as R` (parts/ scripts: put `ROOT/tools` and `ROOT` on sys.path). You own a bmesh (`b = R.new()`), helpers add CLOSED, outward
shells to it, `R.make_object` links it. No modifiers, booleans or unwrap; seams and sharp edges are marked. +X FORWARD, +Y left, +Z up, m.
Drawings count x AFT of the nose: always convert with `layout.X(x)`. **Cabin windows, slat and panel lines are paint: no geometry.**

| Airliner helpers | |
| --- | --- |
| `P = Planform(rows, te, camber, n, brk, winglet, axis, tip)` | rows `(y, x_le, x_te, z, twist_deg, thickness_ratio)`, left side. Straight edges between rows (a row = a kink), z / twist / thickness smooth. `te` in METERS. `axis='z'`: fin or vertical pylon, rows `(z, x_le, x_te, y, toe, tc)`. Tails: `camber=0`. Add `layout.flex_z(y)` to z yourself |
| `P.build(b, n=40, keep=[...])` | adds the solid; every row gets a ring; put flap side cuts in `keep` |
| `P.chord(y, f)`, `P.skin(y, f)` -> (upper, lower), `P.at(y)`, `P.ring(y)` | hinge points; where a pylon, fairing or pod meets the skin |
| `winglet=dict(tip=(x_le, y, z), chord=, tc=, blend=, base=(x_le, chord))` | last row = CORNER of wing line and winglet line; edges rounded over `blend` m each side; `base` = narrower winglet root |
| `cut_flap(wing, y0, y1, hinge0, hinge1, gap, side_gap, nose, normal)` -> `(bmesh, Hinge)` | flap, aileron, elevator, rudder (`normal=(0,0,1)`, y0 / y1 = z): own solid with round nose in a slot that follows it |
| `fairing(b, p0, p1, rows, close=(a, b), count, n)` | flap track / belly fairing, pylon, canoe, pod body: rows `(s, half_width, above, below[, m_top, m_bot])` along p0 -> p1; `close` rounds the ends over a, b meters |
| `nacelle(b, origin, r_lip, throat, fan, outer, nozzle, te, scarf, sections)` | hollow cowl, one closed ring. origin = axis at the TOP lip, x aft of it as drawn. `outer=dict(top=, bottom=, width=)` + `sections=[(x, section_AA), ...]` = the Trent's real lobed shape (numbers in layout.ENGINE). Raises if the duct breaks through |
| `loft_sections(b, [(x, pts), ...], n, count, half, origin)`, `section_ring` | body through arbitrary closed sections, resampled by arc length. `half=True`: drawn half sections `[(z, half_width)]`, the dims.json format |
| `fan(b, origin, x, r)`, `exhaust_plug(b, origin, x, r, r_plug, length)` | dark inserts: put them in a separate `..._dark` object |
| `table(rows, kind, breaks, nose=x)` | with `nose=`: interpolates over sqrt(distance): a ROUND nose from rows that start at 0 |
| `xring(x, half_w, z_top, z_bot, z_wide, count, m_top, m_bot)` | fuselage ring. Index 0 belly, count/4 left, count/2 crown |
| `depth_inside(points, bvh(body))` | bury test: >= 0.05 for every point of a root ring |

| General helpers | |
| --- | --- |
| `table(rows, kind)` -> `f(x)`, `spread(a, b, n, ends, keep)`, `rings_between` | spline PARAMETERS, not rings. kind `catmull`, `pchip` (no overshoot), `cubic` (best highlights), `linear` |
| `hull_section`, `superellipse`, `rounded_poly`, `rect`, `circle`, `resample`; `supercritical`, `naca4`, `place_airfoil` | 2D sections (airfoil `te` is a CHORD FRACTION here) |
| `loft(b, rings, sharp, seam, sharp_rings, cap0, cap1, cap_depth)` | caps `flat round tip point open` |
| `sweep`, `tube(b, pts, r, sides, bend)`, `revolve(b, [(s, r)], seg, origin, axis, closed, warp)`, `tire`, `hub`, `box` | gear, struts, round parts |
| `cut_control` | as cut_flap but a flat slot wall: leaves an opening of nose radius + gap (0.2 m on this wing). Prefer `cut_flap` |
| `cut_well(b, outline, direction, depth, floor)`, `cut_door(skin, outline, direction, thick, gap, hinge_edge)`, `cut_spoiler` | gear wells and doors: `skin = b.copy()` BEFORE cut_well; two calls = two leaves |
| `bridge`, `fix_outward`, `join`, `mirrored`, `transform`, `bvh`, `project_ring` | joins; right side = `R.mirrored(b)`, never a negative scale |
| `make_object(name, b, mat, parent, pivot, sharp_deg)` | name `a330_<family>_<part>`; `pivot = hinge.matrix()` |
| `normals_from(obj, skin)` | the uncut skin's shading around flaps, doors, spoilers |
| `check_object`, `check_scene(open_ok, budget)` | raises with every fault; lists meshes with other names as NOT CHECKED |

Wing order: build -> `skin = w.copy()` -> cut_flap / cut_spoiler -> make_object(sharp_deg=40) -> normals_from(o, skin) -> check_scene.

## Gotchas
- `make_object` and `join` FREE the bmesh (`free=False` keeps it): mirror BEFORE making the left object.
- Triangles, per piece: `fairing` defaults ~2,400, `count=20, n=8, close_seg=5` ~700; 26-blade fan ~2,000 (`blades=`); nacelle seg=56 ~4,900
  (`seg`, `n_out`, `lip_seg`); 44-ring wing half ~7,700 (`n=28` points per side). Two of each: plan against `layout.BUDGET`.
- `z` of a Planform row = chord line at 25 % chord (`z_at`), not the leading edge or the skin.
- `tip='round'`: outermost point exactly on the last row, but LE and TE corners end ~half that roll earlier (3-6 cm on the fin).
- Fairings and pylons: bury at least 50 mm; no coincident faces. Do not let a buried part come out of the other side of a thin wing.
- The plane of a cut must pass through solid wing: hinge at 0.65-0.80 chord. Side cuts of neighbors: leave >= 0.1 m between them.
- `fairing` pointed ends lie at mid height of the last row, not on the line. A fast change in any profile row shows as a dent.
- `nacelle`: dims.json gives sections as `[z, half_width]` (top to bottom). Leave out bottom rows closer to the lip than ~0.3 m (scarf).
- Hinge.matrix(): local Y runs p0 -> p1 (y0 < y1): positive rotation = trailing edge UP on the left wing. Right side: mirror p0, p1 yourself.
- Outlines for wells, doors, spoilers: convex, wholly on the skin; the outermost skin facing `direction` is cut. Verts within 1 mm of a cut
  plane snap onto it: no real detail below 2 mm.
- Wells: check depth against the other skin yourself; self-crossing shells are found by sampling (> 5 % fails, less warns: treat a warn as a fault).
- Round nose loft: first rings at 0.015, 0.06, 0.14, 0.27 m, then `spread(..., 'start')`, `cap0='point', cap_depth=.015`.
- Objects may be posed when checked; separate shells in one object may interpenetrate. Nothing needs auto smooth; the exporter reads corner normals.

## Renders
`blender -b F.blend -P tools/render_r.py -- --out DIR --clay --views receiver_left,underside`
EEVEE, 0.6-1.0 s a view at 1600x900 plus ~5 s start. Views: receiver_left receiver_right receiver_close_left front34 rear34_left_low side_left
top underside front gear_nose gear_main_left engine_left pod_left_close tail_boom nose_close wing_root_left, `demo` (fits any scene).
`--only a330_wing`, `--hide PREFIX`, `--wire`, `--cam "n=x,y,z:tx,ty,tz:lens"`, `--args "0=1,3=1,5=1"`. `--clay --cull-show`: back faces RED, any
red is a fault. Cameras come from `layout.py` through `frame.py`.

Self test: `blender -b --python-exit-code 1 -P tools/test_rlib.py`.
