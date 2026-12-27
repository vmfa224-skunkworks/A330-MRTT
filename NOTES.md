<!-- VMFA-224 Skunkworks, coffeeware: see LICENSE -->
# How the model is built

The whole aircraft is made by Python scripts in Blender. `layout.py` holds the shared numbers, `ref/dims.json` the measured ones with source and confidence. `build.py` runs all stages in order; every script also says at its top how to run it alone.

An "argument" or "value" is a DCS draw argument: a number from -1 to 1 with which the game moves a part. In the Blender files, frame 100 is value 0 and frame 200 is value 1.

## Frames

| Frame | Axes |
|---|---|
| Reference (`ref/`) | x meters aft of the nose tip, y left, z above the center of the body circle |
| Model (Blender) | +X forward, +Y left, +Z up; the nose is at X 28.00 |
| DCS | (forward, up, right) = model (X, Z, -Y) |

The wing is built in its flight shape: the tip stands higher than in the drawing (`layout.flex_z`).

## Stages

| Stage | Script | What it does |
|---|---|---|
| build | `build_a330.py`, `parts/` | Fuselage, wing, tail, engines with pods, and gear, connectors, 16 collision shells |
| uv | `stages/uv_a330.py` | One texture layout each for body, wing and engines |
| paint | `stages/paint_a330.py`, `paint_raaf.py` | Base colors and markings, one set per livery |
| detail | `stages/detail_a330.py` | Baked shading, panel lines, normal and RoughMet maps |
| hoses | `stages/add_hoses.py` | Hoses, couplings, baskets, pod lamps; line from `hose_geom.py`, shapes from `hose_bake_a330.json` |
| lights | `stages/lights_a330.py` | Lenses; with the exporter add-on also the light sprites (`add_fake_lights.py`) |
| motion | `stages/add_motion.py` | Turning fans and pod turbines, described in `motion_a330.py` |
| weather | `stages/weather_a330.py` | Wear on the finished pictures: seams, rivets, soot, streaks, dirt |
| checks | `stages/check_assembly.py`, `check_hoses.py` | Measure the finished file against `layout.py` and `entry.lua` |
| boom | `stages/add_boom.py`, `check_boom.py` | Second type: boom live, hoses stowed |
| lod | `stages/lod_a330.py` | Two lower levels of detail |
| finish | `stages/finish_a330.py` | Last check, exporter materials, `.edm` file |

The masks in `stages/paint_art/` are the output of `paint_art.py` and `paint_art_raaf.py`. Every run of `uv_a330.py` makes a new texture layout, so models and pictures of different builds do not fit together.

The levels of detail change at 300 and 1,000 m. They hold about 98,000, 31,000 and 10,700 triangles in the hose type and about 87,000, 29,000 and 9,700 in the boom type.

## Values that move parts

| Value | Hose type | Boom type |
|---|---|---|
| 0, 3, 5 | Nose, right and left gear | Same |
| 41 | Engine fans and pod turbines | Same |
| 42 | Left hose out, 0 to 1 | 0 to 0.7 lowers the boom, 0.741 to 1 extends the tube by 5.8 m |
| 43, 44 | Left hose up and right, 10° per unit | Boom up and right, 12.5° per unit |
| 71 | Right hose out, 0 to 1 | Ruddervators, 60° per unit |
| 47, 48 | Right hose up and right, 10° per unit | Not used |
| 72 | Pod lamps | Not used |
| 73, 74 | Not used | Pilot director lights, left and right strip |
| 370, 371 | Second link of the fans, stays at 0 for these types | Same |
| 950 to 955 | Extra hose shapes | Not used |

## Hoses

The line runs from the pod exit to the basket 25.5 m behind and 4.5 m below it, solved for 275 knots. The chain of 45 links starts at the basket and runs forward into the pod, so the basket always sits where the connector `Drogue1` or `Drogue2` is. Stowed, the basket lies folded 1.25 m inside the exit.

The pods show red over amber over green. Value 72 lights amber on both pods. Without it, a pod shows red and then green while its hose runs out. The order and the meaning of the lamps are estimates.

## Boom

In DCS a tanker is a boom tanker or a hose tanker, so the A330 is two aircraft types. The boom type keeps the pods with the baskets stowed. The ruddervators also trim themselves while the boom goes down. At contact value 42 is at 0.9. The game steers with the connectors `AIR_REFUELING_BOOM` and `AIR_REFUELING_BOOM_JOINT`.

Only one lamp per strip is lit at a time. Value 73 lights the left strip from front to rear, value 74 the right strip from rear to front.

## Fans

Each engine has 20 modeled blades. They make five turns while value 41 runs from 0 to 1, the pod turbines 24. The game holds value 41 still on the ground and with the gear down.

## Lights

| Light | Place | Basis |
|---|---|---|
| Red and green position lights | Leading edge, just inboard of the winglets | Airliner practice |
| White tail light | Lower rim of the APU exhaust | Photo |
| Red beacons | Crown and belly fairing | Guess |
| Landing lights | Wing root leading edge | Photo |

The lamps that shine on the fin at night are not part of the model. They are light sources in `entry.lua`.

## Flight numbers

Both types fly the same. Weights, thrust and drag in `mod/V224_A330MRTT/entry.lua` are worked out from public data of the A330-200 with Trent 772B engines:

- CAA type certificate data sheet A330: weights, wing area, thrust ([PDF](https://www.caa.co.uk/Documents/Download/3934/ca692457-336e-4190-840e-cd26cf498935/3855))
- Poll and Schumann aircraft parameters: drag ([pycontrails](https://github.com/contrailcirrus/pycontrails))
- Jenkinson, Simpkin and Rhodes, Civil Jet Aircraft Design: climb thrust, fuel consumption, tail areas, maximum lift ([data tables](https://booksite.elsevier.com/9780340741528/appendices/))
- BEA final report on flight AF447: attitude in cruise
- OpenAP: climb rate ([GitHub](https://github.com/junzis/openap))

## Known differences from the real aircraft

- The flaps, slats, ailerons, spoilers, rudder and elevators do not move.
- Both liveries have Rolls-Royce engines. The real KC-30A has General Electric engines.
- The bogies are level on approach. On the real aircraft they hang with the aft wheels low.
- While the gear moves, the main legs pass through the skin of the belly fairing.
- The boom, the pods and the RCAF paint are measured on photos. No close photo of the RCAF aircraft's right side was found.
- The colors, the number and the letters of the pilot director lamps are our choice.
