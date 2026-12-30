# Take it apart: research notes (30 December 2026)

Basis column: **documented** (a source says it about the KM or, for the engine, the VD-7 family), **Lun** or **Orlyonok** (documented there, borrowed for the KM), **typical** (normal for this kind of aircraft, not sourced), **estimate** (our own reading, mostly from `render/km/shape.py`, which was measured from photographs). "none" means no web source.

Show the difference on screen. A visitor should be able to tell a documented piece from a borrowed or invented one.

## Read this first

- No cutaway, structural drawing or internal layout of the KM was found. Almost everything inside hull, wing and tail is borrowed or typical.
- Frame, rib, spar and stringer counts for the KM: **not found**. Do not print a count.
- A KM hydro-ski: **not found**. Lun and Orlyonok have one; Kachur describes the KM bottom as ship-like with many steps. Do not draw a ski on the KM.
- Kachur and others say the bottom had many steps. Our model has one (52.7 m aft of the nose).
- Engine thrust is disputed: front engines 9.5 t each and cruise VD-7KM 16 t each (Kachur), against 13 t for all ten (vodnyimir; 127.5 kN in Wikipedia).
- Side finding for `facts.md`: vodnyimir says the 1980 crash was a fall onto the **right** wing; Old Machine Press says it rolled **left**.

## 1. Hull

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Welded hull skin, AMg-61 aluminium-magnesium alloy | Keeps water out and carries the load | 92 m or 97.4 m long; KM skin thickness not found (Lun 4 to 12 mm) | documented; thickness Lun | [Kachur](https://kpopov.ru/military/lun.htm) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Riveted upper structure, D16 aircraft alloy | Saves weight above the water line | extent not found | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Frames, stringers, pressed panels | Hold the hull's shape and take wave blows | counts not found; pressed panels and profiles were made for the KM | panels documented; frames typical | [Kachur](https://kpopov.ru/military/lun.htm) |
| Watertight bulkheads | Stop one leak flooding the whole boat | KM not found; Lun has 10 compartments | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Decks | Give floors for crew and equipment | KM not found; Lun has 3 | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Stepped planing bottom | Breaks the water's grip on take-off | several steps reported; positions not found | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Fuel tanks low in the hull | Store fuel | at least 4 (the fourth was holed in a 1966 grounding) | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Cockpit, anchors and winches | Where the craft is flown and moored | 3 t anchors; crew 3, 5 or 7 to 8 by source | documented | [Kachur](https://kpopov.ru/military/lun.htm) |

## 2. Wing

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Spars (several) | Main beams that carry the lift to the hull | KM not found; Lun wing is multi-spar | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Ribs | Give the wing its cross-section shape | not found | typical | none |
| Lower skin, welded AMg-61 | Faces the water and spray | 37.6 m span, 662.5 m2 area | documented | [Kachur](https://kpopov.ru/military/lun.htm) [Wikipedia](https://en.wikipedia.org/wiki/Caspian_Sea_Monster) |
| Upper skin, riveted D16 | Forms the top of the wing | chord about 17.6 m to 18.5 m | documented; chord estimate | [Kachur](https://kpopov.ru/military/lun.htm) |
| Watertight wing box | Adds buoyancy at rest | the KM's wings were watertight; inner divisions not found | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Fuel tanks and pipes | Feed the engines | in the wing (pipes broke in 1980); Lun uses 4 wing compartments | documented; count Lun | [vodnyimir](https://vodnyimir.ru/ekranoplany-alekseeva-kaspiiskii-monstr-lun-orlenok.html) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Access hatches on top | Let crews inspect inside | seen in photographs; count not found | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Removable outer panels | Came off so the craft could be towed | 2 | documented | [Kachur](https://kpopov.ru/military/lun.htm) |

## 3. Flaps

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Inner flap | Closes the back of the air cushion | 1 per side, about 6.1 m by 2.75 m | count documented; size estimate | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Outer flap (also likely worked as aileron) | Closes the cushion; may control roll | 1 per side, about 7.75 m by 2.75 m | size estimate; aileron use Orlyonok | [airwar Orlyonok](http://airwar.ru/enc/sea/orlenok.html) |
| Riveted flap structure | Light framework of sheet and profiles | Lun flaps are riveted, 12 sections in all | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Hinges and track fairings | Carry the flap and cover its brackets | positions from our model | estimate | none |
| Hydraulic actuators | Push the flaps down | not found | Orlyonok (hydraulic system) | [airwar Orlyonok](http://airwar.ru/enc/sea/orlenok.html) |

## 4. Floats / end plates

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| End plate | Slows air escaping round the wingtip | 2, about 22 m long, reaching keel level | plate documented; size estimate | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Planing foot (narrow boat bottom) | Floats and skims when it touches water | about 0.8 m wide | estimate | none |
| All-metal welded shell | Takes water impact | Lun end plates are welded | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Frames inside | Stop the shell buckling | not found | typical | none |
| Watertight cells | Keep buoyancy if punctured | not found | typical | none |

## 5. Front engines and pylon

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| VD-7 turbojets | Blow under the wing to lift the craft off | 8, four per side | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) [Kachur](https://kpopov.ru/military/lun.htm) |
| Horizontal pylon (stub wing) | Holds the engines out from the hull | 1 per side; engines 5.3, 7.1, 8.9 and 10.6 m from centre | pylon documented; positions estimate | [Kachur](https://kpopov.ru/military/lun.htm) |
| Nacelle | Streamlined case round each engine | about 5.6 m long, 1.86 m across | estimate | none |
| Intake lip and spray cover | Let air in and keep water out | covers fitted to all engines by 1979 | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Fuel feed and engine controls | Supply and throttle each engine | redesigned when engines went from 6 to 8 | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Engine mounts | Pass thrust into the pylon | not found | typical | none |

## 6. Tilting nozzles

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Tilting jet nozzle | Turns the exhaust down under the wing for take-off | 8; tilt angle not found | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Pivot joint and seal | Lets the nozzle swing without leaking gas | not found | typical | none |
| Actuator | Swings the nozzle | drive type not found | typical | none |
| Jet pipe | Carries hot gas from turbine to nozzle | about 1 m diameter | estimate | none |
| Nozzle fairing | Smooths the outside round the joint | shape from our model | estimate | none |

Orlyonok nozzles could also send the jet over the wing in cruise ([airwar Orlyonok](http://airwar.ru/enc/sea/orlenok.html)). That is not documented for the KM.

## 7. Tail cruise engines

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| VD-7KM turbojet | Drives the craft forward in flight | 2; 16 t each by Kachur | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Afterburner | Burns extra fuel behind the turbine for more push | 1 per engine; Kachur reports the cruise engines' afterburner flame | documented (one author) | [Kachur](https://kpopov.ru/military/lun.htm) |
| Long nacelle | Houses engine, afterburner and jet pipe | about 8.8 m long, 1.86 m across | estimate | none |
| Intake spray deflector | Keeps spray out of the intake | 1 per engine | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |
| Mounting to fin, later a mast over the cockpit | Holds the engines high and dry | moved by 1978 or 1979 | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) [Kachur](https://kpopov.ru/military/lun.htm) |
| Heat shield on rudder | Protects the rudder from the exhaust | 1 panel behind the engines | documented | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |

## 8. Fin and rudder

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Multi-spar fin, one piece with the hull | Holds the tailplane high | top about 22 m above keel | height documented; spars Lun; joint Orlyonok | [Kachur](https://kpopov.ru/military/lun.htm) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) [airwar Orlyonok](http://airwar.ru/enc/sea/orlenok.html) |
| Skin of welded pressed panels | Stiff outer surface | Lun fin | Lun (KM source says D16 and riveted) | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) [Kachur](https://kpopov.ru/military/lun.htm) |
| Lower rudder section | Steers in water at low speed | runs down into the water | documented; two sections Lun | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Upper rudder section | Steers in flight | split heights from our model | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Rudder hinges and hydraulic drive | Move the rudder | not found | Orlyonok (hydraulic) | [airwar Orlyonok](http://airwar.ru/enc/sea/orlenok.html) |
| Fin cap and lights | Fairs the joint with the tailplane | not found | typical | none |

## 9. Stabiliser and elevators

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Stabiliser halves, set in a V | Keep pitch and heading steady | 37 m span, about 20 degrees dihedral | documented | [Wikipedia](https://en.wikipedia.org/wiki/Caspian_Sea_Monster) [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) [Kachur](https://kpopov.ru/military/lun.htm) |
| Spars and ribs | Carry the air loads | counts not found | typical | none |
| D16 riveted skin | Outer surface | KM; Lun stabiliser area 227 m2 for scale | documented | [Kachur](https://kpopov.ru/military/lun.htm) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Removable outer part | Came off for the tow to Kaspiysk | split line not found | documented | [Kachur](https://kpopov.ru/military/lun.htm) |
| Foam tip faced with glass fibre | Light, non-metal wingtip | Lun only | Lun | [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |
| Elevators | Raise or lower the nose | large; Lun has 4 sections per side | documented; sections Lun | [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) [Lun](https://xn--80aafy5bs.xn--p1ai/aviamuseum/aviatsiya/sssr/ekranoplany/ekranoplany-kb-r-e-alekseeva/udarnyj-ekranoplan-raketonosets-lun) |

## B. The engine: Dobrynin VD-7 (RD-7)

Single-shaft axial turbojet, designed from 1952. Front engines: VD-7, not adapted for sea use. Cruise engines: VD-7KM. A technical description of the VD-7KM itself was **not found**.

| Fact | Value | Note | Source |
|---|---|---|---|
| Compressor | axial, 9 stages, first stage supersonic, adjustable inlet guide vanes | family | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) [aviapediya](https://aviapediya.ru/223) |
| Pressure ratio | 11.2 (VD-7B) or 14.2 (RD-7M) | differs by version | [aviapediya](https://aviapediya.ru/223) [airwar RD-7](http://www.airwar.ru/enc/engines/rd7.html) |
| Combustor | can-annular, 14 flame tubes | family | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Turbine | axial, 2 stages | family | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) [aviapediya](https://aviapediya.ru/223) |
| Length / diameter | 4.85 m / 1.33 m | listed for RD-7M, the afterburning version; VD-7KM not found | [airwar RD-7](http://www.airwar.ru/enc/engines/rd7.html) [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Dry weight | 2,765 kg | Wikipedia infobox, version not stated | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Air flow | 187 kg/s (VD-7) | | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Thrust | over 11,000 kgf dry (VD-7); 13,000 kgf with afterburner | KM figures disputed, see top | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Afterburner in KM | yes on cruise engines (Kachur); none reported on front engines | one author | [Kachur](https://kpopov.ru/military/lun.htm) |
| Accessory gearbox | not found for the VD-7 | a later engine from the same bureau (RD36-51A) used a separate one; do not transfer this | [aviapediya](https://aviapediya.ru/223) |

| Piece | What it does | Count / size | Basis | Source |
|---|---|---|---|---|
| Intake cone and front bearing housing | Guides air in and holds the front of the shaft | shape not found | typical | none |
| Inlet guide vanes (adjustable) | Set the angle of air meeting the first blades | 1 ring; vane count not found | documented | [aviapediya](https://aviapediya.ru/223) |
| Compressor rotor | Squeezes the air | 9 bladed discs; blade counts not found | documented | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Compressor stator case | Straightens air between the rotor stages | stator rows; assume one per stage | typical | none |
| Flame tubes and outer casing | Burn fuel in the squeezed air | 14 tubes in one ring | documented | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Fuel nozzles and igniters | Spray fuel and light it | counts not found | typical | none |
| Turbine (nozzle guide vanes and rotors) | Takes power from the gas to spin the compressor | 2 stages | documented | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Main shaft and bearings | Joins turbine to compressor | 1 shaft; bearing count not found | single shaft documented | [ru.wikipedia RD-7](https://ru.wikipedia.org/wiki/%D0%A0%D0%94-7) |
| Accessory drive with pumps and starter | Runs fuel, oil and power units | layout not found | typical | none |
| Jet pipe, afterburner and nozzle | Speed the gas out; tilting nozzle in front, afterburner at the tail | afterburner inner parts not found | documented and typical | [Kachur](https://kpopov.ru/military/lun.htm) [OMP](https://oldmachinepress.com/2019/11/05/alexeyev-km-ekranoplan-caspian-sea-monster/) |

Do not copy inner details (blade counts, bearing positions) from other engines without labelling them as illustrative.

## D. Free head starts

Licences and face counts below come from the Sketchfab public API on 30 December 2026. Sketchfab downloads need a free account. Nothing was downloaded and no model was opened, so **whether parts are separate is not checked** for any of them.

| Model | Licence | Faces | Verdict |
|---|---|---|---|
| [KM "Caspian Sea Monster", helijah](https://sketchfab.com/3d-models/km-caspian-sea-monster-78de2c2921064278a320aa9f5add63fb) | CC Attribution | 21,572 | Does not beat ours. No evidence of internals; ours is measured from photographs and already split |
| [Soviet Lun Ekranoplane](https://sketchfab.com/3d-models/none-178e3302dd4c49988972e207dfb99412) | CC Attribution | 680,098 | Wrong craft and heavy |
| [Turbofan Jet Engine Cutaway, Chirag Hemaria](https://sketchfab.com/3d-models/turbofan-jet-engine-cutaway-7fcae608fb2d45b9bb5139b9d5612ef7) | CC Attribution | 3,462,380 | Wrong engine type (turbofan), far too heavy |
| [Turbofan Engine Cutaway](https://sketchfab.com/3d-models/turbofan-engine-cutaway-aerospace-3d-model-2bfdca9d3d144969883543287039a1d5) | CC Attribution | 422,128 | High-bypass turbofan, would mislead |
| [Whittle engine scan](https://sketchfab.com/3d-models/none-1bfa04dc469644ab992d934c85be0340) | CC BY-NC-SA | 451,281 | Phone scan, centrifugal compressor, non-commercial |
| [CGTrader free KM](https://cgtrader.com/free-3d-models/aircraft/historic/km-caspian-sea-monster) | "Editorial No AI" (from a search summary) | not checked | Licence unsuitable |
| [Printables turbojet cutaway](https://www.printables.com/model/1054814-turbojet-engine-radial-compressor-cutaway-model) | not checked | not checked | Radial compressor, unlike the VD-7 |

Not searched in this pass: Thingiverse, GrabCAD, FlightGear, NASA 3D Resources, Wikimedia Commons 3D files. **Best route: build the VD-7 ourselves** from the facts above (rings of blades, 14 tubes, two turbine discs). It is mostly repeated shapes, small and fully labelled.

| Tool | Version | Licence | Use |
|---|---|---|---|
| [three](https://www.npmjs.com/package/three) | 0.188.0 (already used) | MIT | Exploding needs no extra library: move each piece along a set vector |
| [camera-controls](https://github.com/yomotsu/camera-controls) | 3.1.2, 376 kB unpacked | MIT | Smooth zoom to a selected part (`fitToBox` or `fitToSphere`, check the docs). Recommended |
| [@tweenjs/tween.js](https://www.npmjs.com/package/@tweenjs/tween.js) | 25.0.0, 224 kB unpacked | MIT | Timing for the explode, if wanted |
| [gsap](https://gsap.com/standard-license) | 3.15.1, 6.3 MB unpacked | GSAP standard no-charge licence (not open source) | Only if staged timelines are needed |
| [three-mesh-bvh](https://www.npmjs.com/package/three-mesh-bvh) | 0.10.1 | MIT | Faster picking; not needed at our polygon count |

Unpacked size is the npm package, not what ships to the browser.
