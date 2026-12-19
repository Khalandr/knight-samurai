# How the knight and the samurai were made

Everything here was built in December 2026 on one MacBook, by scripts, in conversation with Claude Code. No mesh was pushed by hand, no cloth was simulated, no paid tool was used. This document is the whole method: what was built, in what order, what went wrong and what fixed it.

![Samurai close-ups](samurai-close.jpg)

## 1. The idea

A game character whose clothes and armour are separate objects, so a game can put on and take off any piece, recolour it, and play any move without parts poking through each other.

Three decisions shaped everything:

- **Take the human from a free library, build everything he wears and holds by script.** Bodies and walk cycles are hard to script; plates, straps and blades are easy.
- **One skeleton for everything.** Every piece is its own object bound to the same bones.
- **No physics at run time.** Whatever keeps things apart is worked out once and saved as ordinary keyframes, so any engine plays it.

## 2. Tools

| Tool | Used for |
|---|---|
| Blender 5.3, run headless (`blender --background --python`) | All modelling, weights, clips, export |
| Python with `bpy`, `bmesh`, `mathutils`, `numpy` | The scripts in `model/` |
| Quaternius Universal Animation Library (CC0) | Body mesh, skeleton, base clips |
| three.js 0.187, esbuild, gltf-transform | The browser viewer |
| Cycles on the laptop GPU | Check renders (`model/shots.py`) |

A full build takes about 90 seconds. That speed is the method: change a number, rebuild, render, look.

## 3. The scripts

`model/run.sh` runs `build.py`, which runs the others in this order.

| Script | What it does |
|---|---|
| `build.py` | Loads body, skeleton and clips. Holds the hiding rules, weight tools and the cloth maker. Makes jacket and mail. Bakes clips, saves `knight.blend`, exports every `.glb` |
| `shapes.py` | Helpers: materials, grey textures drawn in code, `mesh`, `shell` (a sheet with thickness), `fit` (a surface lying just outside other surfaces), `tube`, `rivet`, `join` |
| `rig.py` | Adds 53 helper bones and writes their keys into every clip |
| `wear.py` | Trousers, boots, mail hood, belt |
| `plate.py` | The plate arm: shoulder, upper arm, elbow, forearm, gauntlet |
| `harness.py` | Helmet, chest, waist, legs; mirrors the right side to the left |
| `weapons.py` | Sword, axe, mace, halberd, shield |
| `japan_wear.py` | Kosode, hakama, tabi, obi |
| `japan.py` | Samurai armour, katana, the swords at the hip |
| `solid.py` | Collision solver: keeps weapons and shield out of the body and floor |
| `moves.py` | Makes the two-handed halberd and katana clips and the shield versions of the others |
| `check.py`, `check_weapons.py` | Measure what sticks out, every frame of every clip |
| `shots.py` | Renders any clip, frame, angle and zoom, with chosen pieces hidden |

The scripts are dense on purpose: one line per part, so a whole piece of armour fits on a screen.

## 4. Skeleton and bones

The library skeleton has 65 bones in a T-pose, metres, front is -Y, Z up. It was made for a bare body, and two things in it break armour:

- **The whole forearm twist sits on the elbow** (up to 130 degrees). A rigid forearm plate on that bone spins through the arm.
- **Each joint is one bone.** A plate on the upper arm and a plate on the forearm have nothing between them that turns half as much.

`rig.py` adds bones that each take a share of a turn. They are computed from the library pose in every frame and saved as plain keys.

| Bones (each side) | Share |
|---|---|
| `shoulder_0` … `shoulder_4` | From about half to all of the upper arm's swing; for stacked shoulder plates |
| `armtwist_1`, `armtwist_2` | Half and all of the turn that points the elbow hinge the way it really bends |
| `elbow_a`, `elbow`, `elbow_b` | A quarter, half and three quarters of the elbow bend |
| `forearm_0`, `forearm_1`, `forearm_2` | Forearm with no twist, half, all of it |
| `cuff_0`, `cuff_1`, `cuff_2` | Shares of the wrist bend |
| `hip` | Most of the thigh swing; for plates hanging over the thigh |
| `thightwist_1`, `thightwist_2` | Half and all of the turn the library hides in the knee |
| `knee_a`, `knee`, `knee_b` | A quarter, half and three quarters of the knee bend |
| `ankle`, `toe` | Half of the foot and toe bend |
| `weapon_r`, `weapon_l` | The middle of the closed fist, Y along the weapon, Z the way the edge faces |
| `shield_l` | On the left hand, where the shield's handle sits |

Plus `chest` and `waist` between the spine bones. Total: 118 bones.

**Problem:** which way does the elbow bend when the arm is almost straight? The direction flips from frame to frame. **Fix:** smooth the bend direction over 15 frames before using it.

**Rule that follows:** a clip made on the original skeleton has no keys for the helper bones. Run `rig.bake(skeleton, action, loop)` on it or the armour will not follow.

## 5. Clothes

Cloth is made from the body itself.

1. **Copy the body, remesh it into one closed skin, inflate it** by the thickness of the garment (`closed_body`, `inflate`).
2. **Cut it** with planes and height rules: collar, cuffs, hem (`cut`). The kosode's V collar is a height rule that dips in the middle of the chest.
3. **Add hems and rolled rims** along the cut edges (`hems`, `rims`).
4. **Weights:** every point takes the weights of the nearest place on the body, then they are smoothed over the cloth (`cloth_weights`, `refine`). Fingers, head and feet never pull on cloth.
5. **Texture:** quilting, mail rings, twill and leather are grey pictures drawn in code and laid over the surface. Mail is a texture, not half a million rings.

Layers are made in order, each one grown outside the one below: jacket, then mail over it, then plates over both.

## 6. Plates

A hard plate follows **exactly one bone**. It never bends, so it never stretches into a rubber shape.

- **`fit()`** is the main tool. It shoots rays outward from an axis, finds the outermost cloth, smooths that distance, and adds a gap. The result is a surface that lies just outside everything under it. Chest, back, thigh, shin and sleeve plates are all made this way.
- **`shell()`** gives that surface a thickness. **`plate()`** adds rolled edges and rivets and binds it to a bone.
- **Joint plates are slices of balls** centred on the joint, each a little smaller than the one above it. Shoulder lames and elbow lames slide over each other at any angle because concentric balls cannot collide.
- **The right side is built, the left is mirrored**, bone names swapped.

- **The clothed arm is an oval, not a circle.** It is measured as a smooth oval at 46 places along the arm, and the arm tubes are built on that, never smaller than the cloth.
- **Near a knee or elbow the tubes are kept between two ball shapes** that the joint plates run on, so a deep bend does not drive a joint plate into the tube above or below it.

## 7. Hiding what is covered

Skin under a jacket will poke through in some pose no matter how good the weights are. So covered parts are simply not drawn.

The rule lives in the **material name**. `covers()` in `build.py` decides, for every face, which pieces lie safely over it, and the face gets a material named for them: `body__jacket__mail` is skin that is hidden while the jacket or the mail is worn. A game needs one rule: do not draw a material whose name lists a worn piece.

**Problem:** hiding exactly what a plate covers leaves holes when the body bends. **Fix:** hide a little less than the plate covers.

## 8. Weapons

- The inside of the closed fist was measured and a bone put there. Every weapon is modelled around zero, in its own space: Z along the weapon, Y the way the edge faces.
- Turned parts (pommels, hafts, scabbard mouths) come from `rev()`, flat forged parts (blades, axe heads) from `flat2()`, wound grips from `wrapped()`.
- **Problem:** the shield first had arm straps; they cut through the armour and the board looked like it floated. **Fix:** one handle held in the fist, as on real shields of that kind.

## 9. Moves

**From the library:** 28 clips, renamed (`Sword_Attack` → `Strike` and so on). They were made for a bare body with empty hands.

**Made here** (`moves.py`): two-handed moves. A move is a short list of key poses of the *weapon* — where the right hand is, which way the shaft points, which way the edge faces — plus turn, lean and shift of the body. From that:

1. The legs are re-solved so the feet stay planted while the hips move.
2. The spine turns and leans; the head keeps looking at the enemy.
3. `solid.two_hands` finds, for every frame, hand positions on the shaft, wrist rolls and elbow swivels that are reachable, within joint limits, out of the body, and smooth over time.

Eight halberd clips and four katana clips are made this way.

**Problem:** both hands were given the same turn on the shaft, and the left wrist bent to 126 degrees. **Fix:** the front hand may take the shaft from any of four sides; the solver tries all and keeps the easiest. The body stands side-on for the halberd.

**The katana** reuses the same machinery with three numbers changed: the left hand sits 12 cm *below* the right (at the end of the grip, not up the shaft), the blade is 76 cm, and the stance is square to the enemy.

![Katana moves](katana-moves.jpg)

## 10. Keeping things solid

The library moves swing an empty hand through where a sword, a shield and a steel thigh now are.

`solid.py` treats the body as capsules sized to the armour, the shield as a curved board, weapons as lines with thickness, the floor as a plane. For each clip it moves the weapon arm so nothing overlaps while staying close to the original pose.

- **Problem:** nudging each frame a little away from contact got stuck behind obstacles; in Roll the sword stayed 133 mm deep. **Fix:** try hundreds of arm poses in every frame, pick the cheapest smooth route through them, then refine all frames together. Result: 3–4 mm.
- **Problem:** the solver found poses no arm can make. **Fix:** wrist and elbow limits inside the solver.
- **Why not live physics:** the result must be the same every time and must not jitter.
- **Carrying a shield needs its own version of each move**, so every one-handed clip has a second copy solved with the shield arm (`Run shield`).

## 11. The samurai set

Built in one session on top of all the above, as a second wardrobe on the same body, bones and clips.

- **Clothes** reuse `garment()` and `legwear()` with new cuts and materials.
- **Rigid armour** (helmet, mask, cuirass, shin guards, sleeves) reuses `fit()` and `plate()`.
- **Laced armour** is new. `lamellar()` builds a plate as rows of black lacquer with coloured lacing along each row, and each row leans out so the next starts under it.

What went wrong in the first version, and the fixes:

| Problem | Cause | Fix |
|---|---|---|
| Shoulder shields and upper-arm plates floated in the air | They were built on the arm measurements of the knight's thick padded jacket and mail | Fit them to the kosode with `fit()` and a new `arm_ray` |
| Thigh guards sank into the trousers when the legs moved | Rigid on one bone, while the cloth under them bends | New `soft()`: laced armour is not rigid; every point follows the body under it, like cloth |
| Skirt panels cut into the thighs | Same | Same; the panels now bend with hips and thighs |
| The sash knot cut through the skirt panels | The cloth sash was under the armour | As on real armour, the sash is tied *over* the cuirass and belongs to it; the plain cloth sash is hidden while the cuirass is worn |
| Shoulder shield rows fanned out like spikes | Six rows on five bones with very different swing | Top two rows swing a little less, the rest follow the arm fully |
| Thigh ties stretched between the legs | A tie near the crotch took weights from both legs | One tie, lower, on the outside and back only |
| Mirrored soft pieces moved with the wrong leg | Only `_r` bone names were renamed | Swap `_r` and `_l` both ways |

The lesson: **rigid plates for what is forged in one piece, body-following weights for what is laced or sewn.** European plate is the first kind; most Japanese armour is the second.

## 12. The viewer

`src/viewer.js` is about 110 lines of three.js; `build.sh` packs model and code into one self-contained `dist/index.html`.

- **Lighting:** steel looks like steel because of what it reflects. The environment is a small scene of bright soft boxes and a few dark strips, turned into a reflection map (PMREM). One warm directional light casts a soft shadow onto an invisible shadow-catching floor. Neutral tone mapping keeps colours honest.
- **Dressing:** the hiding rule from section 7 is one line. A piece is drawn if it is worn and no worn piece is listed in its material name.
- **Sets:** a Knight / Samurai switch shows only that set's outfits, pieces, weapons and colours. Move and Fight are shared.
- **Colours:** textures are grey, so recolouring is one multiply: jacket, steel, lacing, kosode.
- **Moves:** with the shield on, the shield version of a move plays. A move brings the weapon it needs.
- **Camera:** follows the hips. Click a piece on the figure to take it off.
- **Packing:** textures to WebP and meshes to meshopt for the page only (48 MB → 17 MB). The shared `.glb` files keep PNG so every program opens them.

**Problem:** on a phone the page was too wide and no button could be tapped. **Cause:** a canvas without a CSS width. **Fix:** `canvas { width: 100% }`. Found only by opening the published link at phone size.

## 13. Checking

- `shots.py` renders any pose from any angle in a few seconds. Every change was looked at, not assumed.
- `check.py` measures cloth showing through plates and plates cutting plates, every frame of every clip. `check_weapons.py` does the same for weapons on the real meshes.
- Pictures alone miss single bad frames; numbers alone miss ugly poses. Both are needed.
- **A suspicious constant number is often the check itself.** The mace was "inside the body" in every frame; the fault was in the check.
- Simple solids are for solving. The result is checked on the real meshes.

## 14. What it is not

- Not a cloth simulation. No capes, no swinging skirts.
- Not light: about 980,000 triangles for all pieces. One hero, not a crowd.
- Plates still overlap in deep bends (Roll, Combo). The list is in the README.
- The samurai set has been checked by eye only.

## 15. Doing it again

1. Get the body, skeleton and moves from a library. Do not script a human.
2. Measure before shaping: the fist, the clothed arm, the joint centres.
3. Add bones that share turns before making any plate.
4. Build one arm completely, in every move, before the rest of the armour.
5. Cloth from the body; plates fitted outside the cloth; hide what is covered.
6. Decide per piece: forged (one bone) or laced (follows the body).
7. Solve contact once, in general, and save it as keys.
8. Render, look, measure, fix. Every first version had visible faults.
