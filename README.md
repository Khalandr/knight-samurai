# Knight and samurai

One mannequin, two wardrobes: a European knight and a Sengoku samurai. One skeleton, 40 moves (59 clips), every garment, plate and weapon its own object. Everything except the bare body and its basic moves is made by Python scripts in Blender; nothing was sculpted by hand.

![Knight](preview.jpg)
![Samurai](docs/samurai.jpg)

**How it was made, step by step, with every problem and its fix: [docs/HOW-IT-WAS-MADE.md](docs/HOW-IT-WAS-MADE.md).**

| File | Contents |
|---|---|
| `model/knight.blend` | Everything, ready to open: body, both sets of clothes and armour, weapons, 59 clips |
| `model/*.py` | The scripts that build all of it |
| `assets/knight.glb` | The same for a game engine, clips included |
| `assets/<piece>.glb` | One piece with a copy of the skeleton, no clips |
| `dist/index.html` | Browser viewer (after `npm install` and `bash build.sh`) |

Online: https://knight-viewer.vercel.app shows an older build with the knight only. The samurai set, the set switch and the katana moves are in this repository; build the viewer locally to see them.

## Pieces

- **Clothes:** `trousers`, `boots`, `jacket`, `belt`
- **Mail:** `mail` (shirt), `hood`
- **Armour:** `helmet`, `plate_chest`, `plate_waist`, and for each side (`_r`, `_l`) `plate_shoulder`, `plate_upperarm`, `plate_elbow`, `plate_forearm`, `plate_gauntlet`, `plate_thigh`, `plate_knee`, `plate_greave`, `plate_shoe`
- **Weapons:** `weapon_sword`, `weapon_axe`, `weapon_mace`, `weapon_halberd`, `shield`

Samurai set (Sengoku period, 1500s):

- **Clothes:** `kosode` (wrapped shirt), `hakama` (trousers), `tabi` (socks), `obi` (sash)
- **Armour:** `kabuto` (helmet with crest and neck guard), `menpo` (face mask), `do` (cuirass with its own sash), `kusazuri` (skirt panels), and for each side `sode` (shoulder shield), `kote` (sleeve), `haidate` (thigh guard), `suneate` (shin guard)
- **Weapons:** `weapon_katana` in the hand, `daisho` (the katana's scabbard and the short sword at the left hip)

## Weapons and moves

| Moves | For |
|---|---|
| Idle, Walk, Run, Sprint, Crouch, Crouch idle, Roll, Jump, Fall, Land, Climb, Push, Punch, Dance | General |
| Hit, Hit head, Knockback, Death | Being hit |
| Guard, Strike, Combo, Heavy, Lunge, Block, Chop | One-handed: sword, axe, mace |
| Shield guard, Bash, Charge | Shield on the left arm |
| Halberd guard, Halberd walk, Halberd run, Halberd jump, Halberd fall, Halberd land, Thrust, Cleave | Halberd, two hands |
| Katana guard, Katana overhead cut, Katana diagonal cut, Katana thrust | Katana, two hands |

Weapons are fixed to the bones `weapon_r` (middle of the right fist, Y along the weapon, Z the way the edge faces) and `shield_l` (left hand, the handle sits in the fist). `weapon_l` is the same spot in the left fist. Show one hand weapon at a time, and no shield with the halberd. The halberd and katana clips are made by `model/moves.py`. The katana also works with all one-handed moves.

**With the shield on, play the shield version of a move:** `Run shield` instead of `Run`, and so on. All general and one-handed moves have one, except Climb, Push and the four for being hit. Shield guard, Bash and Charge are already made for it.

## Solid objects

`model/solid.py` keeps things from passing through each other. The body is a set of capsules sized to the armour, the shield a curved board, weapons lines with thickness, the floor a plane. For each clip it first tries hundreds of arm poses in every frame, takes the cheapest smooth way through them, then refines all frames together. Wrists and elbows have limits. The result is ordinary keys, so the game needs no physics for it.

It knows only the clips it was run on. Blending between clips, aiming and hits in the game can still cause contact; there use the engine's own colliders and arm IK.

## Using it in a game

1. Import `knight.glb`, or `body.glb` plus the pieces you want. All files have identical bones. Attach every piece to the body's skeleton and drop the copies.
2. Play a clip on that skeleton. All pieces follow. No scripts are needed for the armour.
3. Hide what is covered. A material name such as `body__jacket__mail` means: do not draw this part while `jacket` or `mail` is worn. This is the one rule to code.
4. Recolour with one value: the base colour of `linen`, `wool`, `steel`, `leather`, `brass`, `silk`, `lacquer` or `lace`. The textures are grey.

## Why it does not poke through

- **Hard plates follow one bone each.** They never bend.
- **Joint plates are parts of balls** around the joint, each slightly smaller than the one above, so they slide over each other.
- **Extra bones share the movement.** `shoulder_0..4`, `elbow_a/elbow/elbow_b`, `armtwist`, `forearm`, `cuff`, `hip`, `thightwist`, `knee_a/knee/knee_b`, `ankle`, `toe`, `waist` and `chest` each take part of a turn. They are ordinary keyframes inside every clip.
- **Cloth takes its weights from the body**, then they are smoothed.
- **Covered parts are not drawn**, so they cannot show.

## New animations

A clip made on the original Quaternius skeleton has no keys for the extra bones. In Blender run `rig.bake(skeleton, action, loop)` from `model/rig.py`; it writes them into the clip. Without it the armour will not follow correctly.

## New pieces

Model it over the T-pose in `knight.blend`. Plate: give all its points to one bone. Cloth: follow `garment()` in `model/build.py`. Then run `model/check.py`, which looks at every frame of every clip and lists what sticks out. For weapons run `model/check_weapons.py`.

## Rebuild

`bash model/run.sh` builds the model (Blender 5.3, about 90 seconds). `npm install` once, then `bash build.sh` packs the viewer into `dist/index.html` (17 MB, one file). Serve `dist/` with any static server, for example `python3 -m http.server -d dist`.

## Known flaws

Measured with everything worn, every frame of short clips and every second frame of long ones. Plates do cut into each other in places, mostly where one slides under another:

- **In every clip:** the upper arm plates touch the sides of the chest plate, because the arms hang close to the body. The shoe lames and the ankle touch slightly.
- **Bending forward** (Run, Crouch, Strike, Roll): the chest plate sinks into the waist plate, and the thigh plates meet the waist plates.
- **Deep folds** (Roll, Combo, Punch): knees, elbows and chest pass through each other. The original moves were made for a bare body.
- **Strike, Combo and Punch:** the helmet meets a shoulder plate or a hand.
- Cloth and mail showing through a plate stays under 8 percent of any main plate, mostly mail entering at an edge. At the heel it is up to 15 percent. Fingers brush cloth in Roll.
- **Weapons and shield:** checked on the real meshes every second frame, 25 of 35 clips have no contact. The others touch for a few frames: the shield meets a knee or thigh in Run, Combo, Heavy and Lunge; the axe and mace brush the shield in Heavy; the sword brushes a thigh in Charge and the right shoulder in Punch; the weapons brush a knee, thigh or the helmet in Roll; the axe brushes the waist plate in Combo.
- **Axe** lands partly on its flat side in Combo and Heavy, which are sword moves. Strike suits it better.
- The mail stretches visibly at the shoulder when an arm reaches far across the body.
- All 51 pieces together are about 980,000 triangles. Fine for one hero, too heavy for a crowd.
- **Samurai set:** checked by eye in renders of ten moves, not by `check.py`, which only knows the European plates. The hakama read as fitted trousers, not the wide pleated shape. Skirt panels and thigh guards follow the body but do not swing on their own. The left hand takes the katana grip from a different side in each two-handed move, so blending between them may flip it.
- No capes or long skirts, which need cloth simulation.
- The knight set was tested in Blender, the browser and Godot 4.8. Not in Unity or Unreal. The samurai set was tested in Blender and the browser only.

## Source

Body, skeleton and original clips: [Universal Animation Library](https://quaternius.com/) by Quaternius, CC0. Clothes, armour, weapons, halberd and katana moves, textures and extra bones are made by the scripts here, written with Claude Code.
