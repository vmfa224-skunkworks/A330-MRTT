<!-- VMFA-224 Skunkworks, coffeeware: see LICENSE -->
# A330-200 MRTT / RCAF CC-330 Husky: reference numbers

Frame: **x = meters aft of the nose tip, y = meters left of the centerline, z = meters above the fuselage datum line (FDL)**. The FDL is the center of the
5.64 m circular section (proved by AC p75: jacked top 9.32, bottom 3.68, FDL 6.50). Fuselage level. Same numbers, machine readable: `dims.json`. Picture names are explained in `SOURCES.md`.
Confidence: **D** = Airbus drawing (printed, or typed in from the outline, +/-0.1 m), **P** = published text, **M** = measured on photos, **E** = estimated.
"AC pNN" = PDF page NN of the Airbus "A330 Aircraft Characteristics", Dec 01/26.

## Read this first
1. **Trent 700 nacelle is not round.** Sections A-A and B-B (AC p210) are a half circle above the axis and a deeper, nearly flat-bottomed lobe below
   (1.52-1.54 up, 1.62-1.72 down, 3.05-3.08 wide). Only the rear (C-C, x +5.60) is round.
2. **Short fin.** The MRTT height of 17.4 m matches the post-mod-48979 fin (8.80 m, tip z +11.62), not the 9.30 m one.
3. **Landing gear in the side drawing is up to 0.8 m too far forward.** Use the printed stations 6.67 and 28.85.
4. **RAAF KC-30A has GE engines** (short fan cowl, bare hot nozzle). RCAF has the Trent 772B: one long smooth cowl to a single round exit. Use the RAF pictures.
5. RAF Voyager has no boom, and a KC3 has a hose unit under the tail. RCAF: boom + two pods, no fuselage hose. Closest match: RAAF tail + RAF engines and pods.
6. The A330 MRTT+ (A330-800 based, 64 m span) is a different aircraft. The first new-build RCAF tanker (July 2026 photo) has the classic winglet and Trent 700.

## 1. Overall (AC p64, p65, p75; D)
Length 58.82, span 60.30, fuselage diameter 5.64, tailplane span 19.40, engines 18.74 apart (y 9.37), wheelbase 22.18, track 10.684, fin tip z +11.62.
Static on wheels (as drawn, near forward CG): ground z -5.04 at the nose gear, -5.21 at the main gear, fuselage 0.45 deg nose down.
Table range for the crown near the front: 7.56 to 7.75 m above ground; nacelle ground clearance 0.67 to 0.87 m; fin tip 17.21 to 17.73 m.

## 2. Fuselage
Nose (D: side AC p64, width AC p601; +/-0.05 m). Tip is 0.32 m BELOW the FDL. Crease at the windshield base at x 1.2, z +0.75.
| x | z top | z bottom | half width |
|---|---|---|---|
| 0.00 | -0.32 | -0.32 | 0.00 |
| 0.05 | -0.08 | -0.52 | 0.19 |
| 0.10 | 0.00 | -0.61 | 0.27 |
| 0.20 | 0.13 | -0.73 | 0.38 |
| 0.30 | 0.22 | -0.83 | 0.47 |
| 0.50 | 0.36 | -0.99 | 0.62 |
| 0.75 | 0.50 | -1.14 | 0.79 |
| 1.00 | 0.62 | -1.27 | 0.92 |
| 1.25 | 0.79 | -1.39 | 1.04 |
| 1.50 | 1.01 | -1.49 | 1.15 |
| 1.75 | 1.23 | -1.59 | 1.26 |
| 2.00 | 1.44 | -1.68 | 1.37 |
| 2.50 | 1.72 | -1.84 | 1.56 |
| 3.00 | 1.92 | -1.99 | 1.74 |
| 3.50 | 2.08 | -2.13 | 1.90 |
| 4.00 | 2.22 | -2.25 | 2.05 |
| 5.00 | 2.43 | -2.44 | 2.29 |
| 6.00 | 2.59 | -2.58 | 2.49 |
| 7.00 | 2.70 | -2.70 | 2.63 |
| 8.00 | 2.78 | -2.77 | 2.75 |
| 9.00 | 2.81 | -2.82 | 2.80 |
| 9.40 | 2.82 | -2.82 | 2.82 |

Constant 2.82 radius section from x 9.4 to 36.7. Bottom upsweep starts near x 37, width taper near x 37.7. The crown stays straight to the fin.

Tail cone (D; +/-0.07 m; fin and tailplane removed):
| x | z top | z bottom | half width |
|---|---|---|---|
| 36.50 | 2.82 | -2.82 | 2.82 |
| 38.00 | 2.82 | -2.79 | 2.81 |
| 39.00 | 2.82 | -2.75 | 2.79 |
| 40.00 | 2.82 | -2.67 | 2.75 |
| 41.00 | 2.82 | -2.57 | 2.70 |
| 42.00 | 2.82 | -2.45 | 2.64 |
| 43.00 | 2.82 | -2.29 | 2.57 |
| 44.00 | 2.82 | -2.11 | 2.48 |
| 45.00 | 2.82 | -1.90 | 2.37 |
| 46.00 | 2.82 | -1.67 | 2.25 |
| 47.00 | 2.83 | -1.43 | 2.12 |
| 48.00 | 2.84 | -1.17 | 1.98 |
| 49.00 | 2.85 | -0.89 | 1.83 |
| 50.00 | 2.84 | -0.60 | 1.68 |
| 51.00 | 2.83 | -0.28 | 1.53 |
| 52.00 | 2.81 | 0.06 | 1.37 |
| 53.00 | 2.79 | 0.42 | 1.21 |
| 54.00 | 2.74 | 0.73 | 1.04 |
| 55.00 | 2.70 | 1.01 | 0.87 |
| 56.00 | 2.64 | 1.28 | 0.70 |
| 56.50 | 2.62 | 1.42 | 0.62 |
| 57.00 | 2.55 | 1.60 | 0.53 |
| 57.30 | 2.48 | 1.76 | 0.48 |

- Tail cone ends at x 57.51 (D). APU exhaust: round metal-lipped hole about 0.5 m, center z about +2.0, faces aft (E; see `voyager_rear_below.jpg`).
- Belly fairing (D): x 16.4 to 37.7, deepest z -3.24 from x 21 to 30, half width 3.15, flat bottom to y +/-2.1 with about 1.05 m corner radius. In side view the front edge is a
  curve from (16.7, -2.84) up through (17.5, -1.35) to (19.9, -0.31); the rear is a rounded tongue ending at x 37.7, z about -2.0 (`kc30_underside_hoses_boom.jpg`).
- Cabin windows (D): center z +0.88, 0.45 high, 0.27 wide, pitch 0.53, x 7.1 to 44.5 with gaps at doors 2 and 3; the line rises from x 42 aft. Paint, not geometry.
- Cockpit: 6 panes. Windshield side profile (1.2, 0.73) to (2.0, 1.17); side pane 1 x 1.96 to 2.53, side pane 2 x 2.65 to 3.22 with the rear upper corner cut off, z 0.64 to 1.19.
  Plan corner points in `dims.json`; true shapes in `ac_p135.png`, `ac_p123.png`, `voyager_nose_gear_pod.jpg`.
- Doors (D, center x / clear width x height / sill z): D1 5.85 / 1.07x1.93 / -0.18; D2 14.56 / 1.07x1.93 / -0.14; D3 32.77 / 0.81x1.85 / -0.04; D4 45.63 / 1.07x1.99 / +0.03.
  Cargo doors, right side only: 9.53 / 2.70 wide / -2.36; 38.98 / 2.72 wide / -2.26; bulk 42.01 / 0.95 wide / -2.11.

## 3. Wing (D: AC p601; z from the AC p64 front view)
| y | x LE | x TE | chord | z upper edge | z lower edge | t/c (E) |
|---|---|---|---|---|---|---|
| 0 | 17.98 | 29.92 | 11.94 | -0.71 | -2.4 | 0.15 |
| 2.82 | 19.73 | 30.23 | 10.5 | -0.49 | -2.05 | 0.15 |
| 4.28 | 20.64 | 30.39 | 9.75 | -0.38 | -1.81 | 0.148 |
| 6.5 | 22.02 | 30.63 | 8.61 | -0.21 | -1.25 | 0.132 |
| 8.445 | 23.22 | 30.85 | 7.63 | -0.06 | -0.87 | 0.12 |
| 9.37 | 23.8 | 31.13 | 7.33 | 0.01 | -0.71 | 0.117 |
| 11.5 | 25.12 | 31.84 | 6.72 | 0.18 | -0.45 | 0.112 |
| 13.94 | 26.63 | 32.66 | 6.03 | 0.37 | -0.18 | 0.108 |
| 17.0 | 28.53 | 33.79 | 5.26 | 0.61 | 0.14 | 0.105 |
| 19.6 | 30.14 | 34.75 | 4.61 | 0.81 | 0.4 | 0.102 |
| 23.705 | 32.69 | 36.28 | 3.59 | 1.13 | 0.79 | 0.1 |
| 26.5 | 34.42 | 37.42 | 3.0 | 1.34 | 1.04 | 0.1 |
| 28.81 | 35.86 | 38.37 | 2.51 | 1.52 | 1.24 | 0.1 |

- z columns are the edges of the front-view silhouette, so they include twist. y = 0 is extrapolated; below y 4.28 the real LE curves forward to x 18.52 at the fuselage (root fillet).
- LE sweep 31.8, quarter chord 30 (P). TE kink at y 8.45. Mean dihedral 5.6 deg. No published twist or airfoil: root setting about +4.5, tip about -1 (E).
- Tip (D): LE x 35.96, chord 2.46 at y 28.8. Printed root chord 10.56 at the fuselage side.
- Wing bending: drawn tip z about +1.4, winglet top +2.9. Jacked table: +1.05 and +2.46. In flight (two camera fits) the tip is 1.1 to 1.4 m HIGHER than drawn. The model uses the flight shape (`layout.flex_z`).
- Winglet (D): rises 1.5 m over y 28.85 to 30.15 (cant 41 deg from vertical, sharp fold), base chord 2.03, tip chord 0.73 at x 38.31 to 39.04.
- Flap track fairings, **4 per wing** (D): y 7.46, 10.88, 14.21, 17.65; about 5.6 m long, tails at x 31.95, 33.0, 33.95, 35.28 (1.1 to 1.6 m behind the TE); 0.53 wide; 0.38 to 0.57 deep.
  Boat shape, pointed front, widest at the TE, tail tapers to a blunt cut end. The pod pylon makes a visible FIFTH fairing at y 19.6. The third (y 14.21) carries a small rod at the tail.
- Moving surfaces (D): inner flap y 3.07 to 9.22, outer flap 9.22 to 19.6, ailerons 19.75 to 27.91 split at 23.99; 1 inner spoiler y 5.32 to 7.89, 5 outer y 9.22 to 19.6;
  slat joints y 8.9 / 9.5 (engine pylon), 12.8, 16.15, 19.0, 22.6, 25.8, 28.7. Hinge and slat lines in `dims.json`.

## 4. Tail (D)
- Fin: root LE x 47.09 at z 2.82, root chord 8.58, height 8.80, tip LE x 55.72, tip chord 3.10, LE sweep 44.4. Rudder hinge (52.97, 2.8) to (57.66, 11.62): 31% of chord at the root, about 38% at the tip.
  Dorsal fillet (45.3, 2.83), (46.0, 3.08), (47.5, 3.78), (48.8, 4.66). Thickness 0.84 at the root, 0.30 at the tip. Small radius on the tip front corner.
- Tailplane: LE from (y 1.52, x 51.07) to (y 8.55, x 55.69), then a rounded raked tip to TE tip (y 9.71, x 58.46; printed 58.37). TE root (y 0.74, x 55.79). LE sweep 33.3, dihedral 5.6.
  Mid-plane z about +1.75 at y 2.2 and +2.5 at the tip. Elevator hinge (y 1.20, x 54.58) to (y 8.77, x 57.41). Oval seal plate on the fuselage around the root.

## 5. Engine: Trent 772B
- y 9.37. Top lip x 18.08, exit x 25.40, length 7.32, max height 3.20, width 3.05 to 3.08, exit diameter 1.89 (all D). Intake throat 2.26, fan 2.56 in the AC view (engine data usually say 2.47).
- Lip is scarfed: the top leads the bottom by about 0.2 m. Joints at 1.37, 3.07, 5.60 aft of the lip. Side profile and sections as points: `dims.json` `engine.*`.
- Axis z -2.62 (+/-0.06): from the RR clearance in AC p75 (bottom z -4.29).
- Lip is 5.7 m ahead of the wing LE at that span (23.80). The exit is under the wing, about 1.6 m behind the LE. Nacelle top to wing lower surface: about 0.4 m.
- Pylon (D plan): x 19.6 to beyond the wing LE, 0.42 wide, starts on top of the fan cowl; aft it becomes a long pointed fairing under the wing to about x 27.5 (`voyager_underside_pods_trent.jpg`).
- Look: polished bare lip, dark fan, black spinner with one yellow-white spiral, cowl painted aircraft gray, last ring bare metal on RAF; exit is a plain dark round hole.

## 6. Refueling pods (Cobham 905E): the spanwise station
**Pod centerline y = 19.6 m (+/-0.15), 65.0 % of the 30.15 m semi-span.** Two camera fits plus a hard-point argument (the fits share the same drawing coordinates, so they are not fully independent):
1. **Camera fit, RAAF underside photo** (`kc30_underside_hoses_boom.jpg`): a pinhole camera fitted to 16 points with known drawing coordinates
   (rms 2.8 px, about 0.13 m), then left and right pod solved as mirror images: nose y 19.68, tail 19.54, hose exit 19.58. Check point (fairing at 17.65): 17.65.
2. **Same on a different aircraft, camera and side** (`voyager_underside_pods_trent.jpg`, rms 2.5 px): nose 19.79, tail 19.65. Check 17.73 (so biased about +0.08).
3. **Hard point logic:** the pods are reported to use the A340 outboard engine position on the shared wing. Airbus A340 AC (Apr 2013, p50) prints 39.2 m between A340-200 outboard engines: **y 19.60**.
   The A340-300 page (`ac_a340_p48.png`) prints 38.54 m (19.27). The photos favor 19.6.
Plus a simple check: overhead photo `kc30_overhead_planform.jpg`, straight scaling between the flap fairings gives 19.32 and 19.41; it should read low because the pod is farther from the camera than the wing.
It also sits exactly at the flap / aileron junction (19.6 to 19.75), which the close-ups show. Confidence: high for 19.3 to 19.8, best value 19.6.

- Length 6.1 (+/-0.2) spinner to tail cap, diameter 0.80 (+/-0.05) (M). Nose x 28.7, that is 1.45 m AHEAD of the wing LE (30.14). **Tail x 34.8: level with the wing TE (34.75), not behind it** (+/-0.2).
- Height on the wing as drawn: axis z -0.89 at the nose, -0.60 at the tail (+/-0.2), so nose down 2 to 3.5 deg relative to the fuselage. Pod top is about 0.75 m under the wing lower surface.
- Pylon: about 0.3 m thick, LE at x 30.5 on the wing and 29.9 on the pod; on top it blends into a long fairing along the wing underside that ends blunt at x 35.1, 0.35 m behind the TE.
- Stations from the pod nose: 2-blade ram-air turbine, 0.6 m across, on a small spinner 0 to 0.15; ogive to full diameter at 1.2; ring joints 1.25, 2.1, 3.0; scoop on the side 3.1 to 3.7;
  drogue tunnel mouth 4.6 to 5.8 on the BOTTOM of the tail (a big oval scoop, drogue ribs visible inside); light windows 5.1 to 5.5; white tail cap 0.27 diameter at the end.
- Lights: one dark curved window on each side of the tail taper with **3 round lamps stacked vertically** (seen in both close-ups). Colors were not visible unlit. By normal NATO practice red, amber, green (E).
- Hose exit (start of the hose): x 34.4, y 19.6, z about -0.95 (drawn wing shape; -0.51 in the flight pose).
- Also on the pod: a rectangular vane on one side, low blister bumps and two short rails on the belly near 2.1 to 3.0.

Hose and basket:
- 90 ft (27.4 m) maximum trail (P, Cobham), 185 to 350 kt. RAAF text says 27 m, one magazine 30 m.
- Fly-past with no receiver (M, camera fit): basket 25.5 m aft and 3.5 m below the exit in aircraft axes, almost straight with slight sag. In contact with a Super Hornet (M, plain scaling): about 24 m aft, 6 m below.
  So droop 8 to 14 deg below the fuselage axis; speed unknown in both.
- Drogue 0.73 m across (+/-0.07), 0.4 m deep, about 32 to 36 dark metal ribs with a fabric ring at the rim, white coupling 0.22 diameter, then a spring guard 1.05 m long, then black hose about 0.075 diameter (M).

## 7. Boom (ARBS), stowed (M)
Method: a pinhole camera fitted to each photo on door 4, windows, fin tip, rudder hinge, tail cone end and nose (rms about 2 px on the two far side views, 5 to 9 px on the close ones), then one shell shape fitted to
the boom's edges in six of them at once; edges agree within 0.15 m, mostly 0.05 m. Boom frame: s = meters aft of the pivot along the boom, top / bottom square to it.
- **Pivot x 46.43 (+/-0.15), z -1.94 (+/-0.15). Stowed 15.4 deg up (14.5 to 16.5).** Pivot to open aft mouth 11.76 m (11.5 to 12.1). Mouth center x 57.74, z +1.27: about 0.2 m behind the tail cone end (57.51) and 0.9 m below the APU exhaust center.
- **Section: a rounded box, slim and deep, NOT round.** Only 0.35 m wide for most of its length, 0.55 m deep in front growing to 0.85 m aft; narrow flat crown, near-flat sides, flat belly with a shallow keel plate (s 3.3 to 9.4).

| s | x | top | bottom | depth | width |
|---|---|---|---|---|---|
| 0.00 | 46.43 | +0.40 | -0.30 | 0.70 | 0.90 |
| 0.70 | 47.10 | +0.39 | -0.31 | 0.70 | 0.88 |
| 1.15 | 47.54 | +0.34 | -0.29 | 0.63 | 0.72 |
| 1.70 | 48.07 | +0.26 | -0.28 | 0.54 | 0.44 |
| 3.20 | 49.51 | +0.26 | -0.29 | 0.55 | 0.36 |
| 5.00 | 51.25 | +0.31 | -0.32 | 0.63 | 0.35 |
| 7.00 | 53.18 | +0.37 | -0.35 | 0.72 | 0.35 |
| 8.90 | 55.01 | +0.44 | -0.37 | 0.81 | 0.36 |
| 9.80 | 55.88 | +0.44 | -0.41 | 0.85 | 0.50 |
| 10.50 | 56.55 | +0.42 | -0.46 | 0.88 | 0.72 |
| 10.95 | 56.99 | +0.42 | -0.46 | 0.88 | 0.76 |
| 11.35 | 57.37 | +0.40 | -0.35 | 0.75 | 0.72 |
| 11.57 | 57.58 | +0.37 | -0.23 | 0.60 | 0.62 |
| 11.76 | 57.77 | +0.33 | -0.14 | 0.47 | 0.52 |

- Yoke: the first meter is a rounded barrel 0.9 m wide, then a neck down to the slim box by s 1.7. The swelling begins just ahead of the ruddervators (s 9), is widest at s 11 (0.76 m), then the belly is cut up at a slant to the open mouth (0.47 high, 0.52 wide).
- Hinge housing: shovel-shaped fairing on the keel, x 43.5 to 46.75, 0.94 m wide, belly level at z -2.33; the joint with the boom leans (top x 46.75, bottom 46.25).
- Stand-off (clear gap skin to boom crown, true side view): touching at the yoke, 0.05 at x 47.8, 0.09 at 49.8, 0.13 at 52.1 to 52.9, 0.23 at 54.4, 0.26 at 55.7. Small pegs near x 50.7, 51.7, 54.3 and a latch block near 52.4 bridge it; a long shallow trough runs in the tail cone above it (not measured).
- Ruddervators: two straight blades, near-black, at x 56.0 to 56.9; roots at s 10.6; V half angle 47 deg from vertical (+/-3), swept 4 deg aft of square to the boom (0 to 8), chord 0.78 (+/-0.05), exposed span 1.75, tip to tip 3.2 (3.1 to 3.35). Dark collar plate at each root.
- Inner tube: retracted when stowed, only its end shows inside the mouth. Extended (`boom_lowered_rear_primer.jpg`), colors from the mouth aft: yellow, green with yellow chevrons, yellow, orange-red chevrons, orange-red, white; white collar; bare metal nozzle. Pivot to nozzle 17.4 m measured there; 17.8 m published for the EADS boom (Flight International).
- Colors: housing and shell aircraft gray like the tail cone, no bands. RSAF puts a white roundel and unit name on the ruddervators; the RAAF ones are plain black.
- No operator window: remote vision. Camera housing: box on the keel at x 36.9 just behind the belly fairing.
- Not found: an Airbus figure for shell length, width or depth; a head-on or straight-below close-up (width comes from three operator-camera pictures scaled on the ruddervator tips, +/-0.05 m).

## 8. MRTT-only details
- Two long dark strips (pilot director lights for boom receivers) under the forward belly: x 8.6 to 15.3, y +/-0.9, z -2.7 (M).
- Teardrop blisters: on each cheek just behind the cockpit (x about 4.2, z about +0.2, E), and two on each lower rear side at x 43.4 and 46.6 (M). Function not confirmed by a source.
- Formation strips: groups of black/yellow bars below the front windows (x about 7.6 to 10), again near door 4, and one slanted bar on the fin (`voyager_nose_gear_pod.jpg`, `kc30_side_boom_deployed.jpg`).
- Crown: blade antennas, a white oval satcom dome near x 10 to 12, on RAF a long HF rail near x 18 to 22. Belly: several blades between the fairing and the boom.
- Receiver-view stripes: black-white-black line along the pod bottom, one on the wing underside each side of the pod, and a long keel line on the belly (RAF/RAAF; orange-red on RAAF). RCAF version unknown.
- Night: pod tail lamps, wing and engine flood lights, formation strips, belly strips. Airbus also tested hose-length LEDs in the pod tail in 2016; not known to be fitted.

## 9. Landing gear (D)
- Nose: x 6.67, 2 wheels 0.71 apart, tires 1050x395R16, retracts FORWARD. Two long front doors are closed with gear down (open only in transit); two small rear doors stay open.
- Main: x 28.85, y +/-5.342, bogie axles 1.981 apart, wheels 1.397 apart, tires 1400x530R23, retracts INBOARD. Leg fairing door hangs on the outboard side of the leg; big belly door hinged at y 1.10,
  bay x 26.79 to 30.75, opens 81 deg, closed again when down. Folding side stay goes inboard (`ac_p156.png`).
- In the air the bogie hangs **aft wheels low** (about 53 deg from level): front axle (28.15, z -4.05), rear axle (29.34, z -5.63) (D, AC p151; clear in `voyager_landing_gear_down.jpg`).
- Extended length of the nose leg: not resolved; AC p151 dimension A (1.56) could not be interpreted safely.

## 10. Paint: 330003 (M, from two left-side photos; nothing on the right side was found close up)
- Overall one medium neutral gray, semi-gloss: fuselage, wings, tail, nacelles. The radome is the same gray. Fin looks lighter only from sun angle. No cheat line. Exact paint code not found; sRGB start (140,143,143) (E).
- Unpainted or light: slat and nacelle lips (bare metal), white window surrounds. Winglets same gray. White antennas and satcom dome on the crown.
- **Low visibility**, all markings dark gray, about (88,92,92) (E). Left side, x / center z / size:
  "003" on the nose 2.1-3.3 / -0.6 / 0.46 high; "RCAF" 7.75-9.72 / -0.95 / 0.5 high; **roundel** (ring + maple leaf) center 10.28 / -0.92 / 1.2 diameter; "ARC" 11.0-12.4 / -0.95 / 0.5 high;
  "Canada" wordmark 21.4-26.3 / +1.7 (above the windows) / capital 0.95 high; small crest above the first window (7.15, +1.5).
  Fin: Canadian flag in two grays 52.4-54.1 / +6.9 / 0.82 high, serial "330003" under it 0.23 high. "003" also on the nose gear door. "RCAF ARC" is the title: there is no "ROYAL CANADIAN AIR FORCE" lettering.
- Not verified: right side, roundels on the wings, underside serials.
- The first real RCAF MRTT flew 2026-07-02 in primer (orange-brown), pod pylons fitted in green primer, NO pods, boom fitted. Its final paint is not published.
- Pods elsewhere: aircraft gray with dark ring lines, black-white-black belly stripe, white tail cap; RAF pod number on the nose cone.

## 10b. Paint: RAAF KC-30A A39-002 (M, camera fit of `kc30_side_boom_deployed.jpg`, 3.2 px rms; numbers in `dims.json` `markings_raaf_a39_002`)
- One light neutral gray all over, clearly lighter than 330003: sRGB about (154,158,157) (E, against the C-17 in `kc30_overhead_planform.jpg`). Radome and fin leading edge the same gray. Markings a darker blue-gray; titles, serial and emblem very faint
  on A39-002, nearly black on later aircraft (A39-005, `raaf_a39_005_side_right.jpg`).
- Kangaroo roundel 1.45 m, center x 9.88, z -1.30, both sides, animal toward the nose; 1.0 m roundels on both wings, top and bottom, y about 25. Slanted title "ROYAL AUSTRALIAN AIR FORCE" x 19.4 to 28.2 above the windows. Flag at x 7.0, left side only.
- Fin: 33 Squadron heron in a compass ring (1.3 m ring, center x 53.6, z 7.6), two-row strip light behind it, "A39-002" low at x 50.7 to 51.7, z 3.6.
- Strip lights (dark row over yellow row): three groups below the front windows, three ahead of door 4, a pair on each winglet, the fin strip.
- Keel line black / **amber** / black, 0.42 m wide, x 11.3 to 42.9 (amber in the ground close-up, orange-red only in the hazy 2014 air picture). Pod and wing stripes are black / cream / black, not orange. White cap on the pod tail.
- Boom gray, ruddervators black; yellow and red bands only on the telescopic tube, hidden when stowed. Engines are General Electric; the fan cowl shows three slightly different grays.
- Five cabin windows behind door 3 (x 33.8 to 35.9). The drawing's winglet and the wing in the 330003 photos hide them.

## 11. Ten things that say "A330 MRTT" from behind and below a wing pod
1. Slim gray pod on a deep pylon, tail level with the wing trailing edge. 2. Big oval scoop under the pod tail with the basket ribs inside, three lamps each side, white end cap.
3. A row of four boat-shaped flap fairings inboard of the pod, plus the short pylon fairing tail beside it. 4. Black-white-black stripes on the wing underside either side of the pod.
5. One huge smooth nacelle with a plain dark round exit, well inboard. 6. Sharp canted winglet far outboard and high because the wing flexes up. 7. Fat rounded belly fairing under a clean round fuselage.
8. Long upswept tail cone with the boom tucked along it. 9. Two black V ruddervators at the very end. 10. Rounded raked tailplane tips and the tall swept fin with a curved dorsal fillet.

## 12. Gaps
Airfoil, twist and true thickness; engine toe and pitch; paint code; RCAF right side, wing and pod markings; pod lamp colors; published pod dimensions and dimensions of the boom's shell (none found, measured); nose leg extended length; undeflected (jig) wing shape.
