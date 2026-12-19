# Instructions for an AI agent working in this repository

This is a game character built entirely by Python scripts in Blender: one body, one skeleton, two wardrobes (knight, samurai), weapons, 59 animation clips and a browser viewer. Your job here is usually one of: add a new set of clothes or armour, add a weapon, add a move, or fix how something sits or moves.

Read `docs/HOW-IT-WAS-MADE.md` once before changing anything. It explains every part and every mistake already made. `README.md` lists the pieces, moves, bones and known flaws.

## Setup

Needs Blender 5.3, Node 20+ and bash. Nothing else: Blender brings its own Python and numpy.

```bash
bash model/run.sh          # builds model/knight.blend and assets/*.glb, about 90 s
npm install                # once
bash build.sh              # packs the viewer into dist/index.html
python3 -m http.server -d dist 4874
```

**Windows and Linux:** everything works off a Mac. On Windows run the commands in Git Bash or WSL and point to Blender, for example `BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" bash model/run.sh`. On Linux `blender` on the PATH is found by itself. Check renders use whichever graphics card is there (OptiX, CUDA, HIP, oneAPI, Metal) and fall back to the processor. If `python3` is missing on Windows, `python -m http.server -d dist 4874` or `npx serve dist` does the same.

If Blender is not found, set `BLENDER=/path/to/blender`. `bash model/run.sh noexport` skips the `.glb` export and is faster while iterating.

The build prints one line per piece (`TRIS`), per clip (`CLIP`), per solved move (`SOLID`) and `DONE`. No `DONE` means it failed; the error line is printed.

## How the build is laid out

`model/build.py` runs everything, in this order. Each later script is `exec`'d inside it, so they all share one namespace: helpers defined earlier are simply available.

1. `build.py`: imports body, skeleton, clips from `model/library/`; `rig.add_bones`; hiding rules (`covers`); weight tools; `garment()`; jacket and mail
2. `wear.py` → `plate.py` → `harness.py` → `weapons.py` (knight)
3. `japan_wear.py` → `japan.py` (samurai)
4. `moves.solids`, `moves.halberd`, `moves.katana`, then `rig.bake` on every clip
5. Save and export. `pieces = [...]` is the list of what gets exported.

Units are metres. Front is -Y, Z is up, the body stands in a T-pose. The character's right side is -X, and right-side names end in `_r`.

## Rules that must not be broken

- **Do not edit `knight.blend` by hand.** It is rebuilt from scratch every time. Everything lives in the scripts.
- **One skeleton.** Never add a second armature. New bones go into `rig.py`, which also has to write their keys in `bake`.
- **Every piece is its own object**, bound to the shared skeleton, added to `pieces`.
- **Forged parts follow exactly one bone** (`plate`, `put`, `done`). **Laced or sewn parts follow the body** (`soft` in `japan.py`). Choosing wrong is the most common cause of poke-through.
- **Fit to what is actually worn underneath.** `fit(ray, nu, nv, trees, gap, ...)` takes the BVH trees of the layers below. Armour fitted to the wrong under-layer floats or sinks.
- **Build the right side, mirror to the left**, and swap `_r`/`_l` bone names both ways.
- **Every clip must pass through `rig.bake`**, or armour will not follow the helper bones.
- **No run-time physics.** Solve it in the build and save keys.
- **Look at it.** After every change render with `shots.py` and read the picture. Do not report a visual change as done without having looked.

## Recipe: a new set of clothes and armour

Copy the samurai as the pattern: `model/japan_wear.py` (clothes) and `model/japan.py` (armour and weapons). They are the shortest complete example.

1. Create `model/<name>_wear.py` and `model/<name>.py`; add two `exec(open(...))` lines in `build.py` next to the Japanese ones (clothes after `wear.py`, armour after `weapons.py`).
2. **Clothes:** `garment(name, grow, cuts, seam, material, hem, piece, rim, rimmat)` for the upper body, `legwear(name, grow, cuts, material, tile, hem, rim, shape, sole)` for legs and feet. `grow` is how far outside the body it sits (a number or a function of the point); `cuts` are planes or height rules that trim it. Make a BVH tree of each with `tree(obj)`; armour is fitted to those.
3. **Rigid armour:** write a ray function (from an axis outward: `torso_ray`, `leg_ray`, `arm_ray`, `around`, `face_ray`), pass it to `fit(...)` with the trees of the clothes under it, then `plate(bone, fn, nu, nv, size, mid, edges, trim, r, material=...)`. Finish a piece with `done(name)`.
4. **Laced armour:** `lamellar(bone, fn, nu, nv, rows, size, mid, edges)` then `soft(name)` if it should bend, `done(name)` if it is one stiff board.
5. Add every new object to `pieces` in `build.py` (plates added through `done`/`soft` are already in `plates`).
6. **Hiding rules:** in `covers(c, mine)` in `build.py`, say where the new clothes cover the skin and where the new armour covers the new clothes. Hide a little less than is covered.
7. **Viewer:** in `src/viewer.js` add the pieces to `ROWS`, add an outfit list and a set letter, and tag the new groups with `only(...)` so the set switch shows them.
8. Build, render a contact sheet of at least Idle, Guard, Run, Crouch, Roll, Strike from front and back, fix what shows.

## Recipe: a new weapon

In a weapons section: model it around zero in weapon space (Z along the weapon, Y the way the edge faces, X across the flat; the grip is at zero) with `rev` (turned parts), `flat2` (blades), `wrapped` (wound grip), `tube`, `rivet`; then `weapon("weapon_<name>")`. Add it to `ARMS` in the viewer. One-handed weapons work with all existing one-handed moves at once.

## Recipe: a new move

**Two-handed, scripted** (see `halberd` and `katana` in `model/moves.py`): a move is a list of key poses `(time 0..1, 14 numbers)`: right-hand position (3), direction of the weapon (3), direction of the edge (3), then body turn and lean in degrees and hip shift x, y, z. Call `make(arm, B, name, base_clip, seconds, path, body, off=..., long=..., apart=...)`. `off` is where the left hand sits along the weapon relative to the right (negative = towards the pommel), `apart` its allowed range, `long` the weapon's extent for collision. Call your function from `build.py` next to `moves.katana`, add looping clips to `LOOPS`, add the names to `MOVES` in the viewer. Read the `SOLID` line: `moved N mm` is how far the solver had to move your path to keep it reachable and out of the body; a large number means the key poses ask for something impossible.

**From another source, on this skeleton:** put the `.glb` in `model/library/`, import it in `build.py` like `UAL2_Standard.glb`, add its name to `CLIPS`. It is baked and solved with the rest. Clips from a different skeleton need retargeting first; that is not built here.

## Looking at the result

```bash
blender -b model/knight.blend --python model/shots.py -- <out-folder> 20 "Guard:10:25:1:<hide>" "Run:8:200:5:<hide>"
```

Each shot is `clip:frame:yaw:zoom[:hide,hide]`. `T` as clip is the T-pose. Yaw 0 is from the front, 180 from behind. Zoom: `1` whole figure, `2` forearm, `3` shoulder, `4` forearm close, `5` shin, `6` head, `7` chest, `9` weapon, `0` shield. `hide` is a comma list of object-name prefixes not to draw; to see one wardrobe, hide the other's pieces (for the samurai: `jacket,mail,trousers,boots,hood,belt,helmet,plate_,weapon_sword,weapon_axe,weapon_mace,weapon_halberd,shield`).

`model/check.py` and `model/check_weapons.py` measure poke-through on every frame, but only know the knight's pieces. Extend their name lists before trusting them on new pieces.

In the viewer, `window.knight` exposes `wear`, `hold`, `play`, `toggle`, `worn`, `mixer` for testing from the console.

## Lessons already paid for

- Measure first, then shape around the measurements. Never place parts by eye.
- Thickness, rolled edges, rivets, straps and overlaps are what make it look made rather than drawn.
- Fine patterns (mail, quilting, lacing rows) are textures or material splits, not geometry.
- Steel looks like steel because of what it reflects: bright soft boxes and a few dark strips.
- Joint plates are concentric slices of balls; concentric balls cannot collide.
- The library puts the whole forearm twist on the elbow. Use `forearm_0/1/2`, `armtwist_1/2` and the other helper bones, never the raw library bones, for anything rigid near a joint.
- Both hands on one shaft do not hold it the same way; let the solver choose the side the second hand comes from.
- A shield is held by one handle in the fist. Arm straps cut through armour.
- Fix collisions in general with the solver, not move by move.
- Small per-frame corrections get stuck behind obstacles; search many poses per frame, pick a smooth route, then refine.
- Joint limits belong inside the solver.
- A suspicious constant number in a check is usually a fault in the check.
- Pictures miss single bad frames, numbers miss ugly poses. Use both.
- Armour copied from one wardrobe to another floats: refit it to the new clothes.
- A sash or belt that armour hangs from belongs to the armour and goes over it.
- Soft pieces near the crotch take weights from both legs and stretch; keep ties low and on the outside.
- Shared `.glb` files keep PNG textures; WebP and mesh compression are for the web page only.
- Export needs an active clip on the skeleton, or clips go missing.
- A canvas without a CSS width breaks the page on phones.

## What is hard here

- **A different body.** Many measurements of this mannequin are written into the scripts as numbers (shoulder at z 1.441, leg axis at x 0.089, and so on). A new body shape means re-measuring them. New wardrobes on this body are easy; a new body is a project.
- **Cloth that swings** (capes, long skirts) needs simulation; nothing here does that.
- **Weight:** about 980,000 triangles for all pieces. Reduce grid sizes (`nu`, `nv`) in the piece scripts for lighter versions.
