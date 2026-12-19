"""Pictures of the saved model. Run: blender -b model/knight.blend --python model/shots.py -- <folder> <samples> <clip:frame:yaw:zoom[:hide,hide]>..."""
import bpy, sys
from math import radians, sin, cos
from mathutils import Vector
sys.path.insert(0, bpy.path.abspath("//")); import rig
a = sys.argv[sys.argv.index("--") + 1:]; out, samples, shots = a[0], int(a[1]), a[2:]; s = bpy.context.scene; arm = bpy.data.objects["skeleton"]
def area(loc, at, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = col; o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
area((-2.4, -2.6, 3), (0, 0, 1.1), (1.6, 1.6), 95, (1, .98, .94)); area((2.8, -1.6, 2), (0, 0, 1.1), (.6, 2.2), 14); area((0, 1.4, 3.6), (0, 0, 1), (2.6, 1.6), 50)
def quad(n, p, c, e=0):
    me = bpy.data.meshes.new(n); me.from_pydata(p, [], [(0, 1, 2, 3)]); m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .6; me.materials.append(m); o = bpy.data.objects.new(n, me); s.collection.objects.link(o); return o
quad("floor", [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], (.76, .79, .83))
for x in (-2.2, 1.3): o = quad("card", [(x, -3.2, 0), (x + .6, -3.4, 0), (x + .6, -3.4, 3), (x, -3.2, 3)], (.01, .01, .01)); o.visible_camera = o.visible_shadow = o.visible_diffuse = False
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; b = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND"); b.inputs[0].default_value = (.95, .97, 1, 1); b.inputs[1].default_value = .55
s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = True; p = bpy.context.preferences.addons["cycles"].preferences; gpu = False
for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):        # whichever graphics card this machine has; none: the processor
    try: p.compute_device_type = kind; p.get_devices(); gpu = any(d.type != "CPU" for d in p.devices); break
    except Exception: pass
for d in p.devices: d.use = True
s.cycles.device = "GPU" if gpu else "CPU"; s.view_settings.view_transform = "Standard"; s.render.resolution_x = s.render.resolution_y = 1000
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c; c.data.lens = 85
for i, q in enumerate(shots):
    clip, f, yaw, zoom, *hide = q.split(":"); hide = hide[0].split(",") if hide and hide[0] else []
    if clip == "T":
        arm.animation_data_clear()
        for b in arm.pose.bones: b.matrix_basis.identity()
    else: rig.use(arm, bpy.data.actions[clip]); s.frame_set(int(f))
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = any(o.name.startswith(h) for h in hide)
    worn = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and not o.hide_render]; names = {o.name for o in worn}
    for o in worn:                               # the same zone rule the viewer uses
        for m in o.data.materials:
            if "__" in m.name: t = m.node_tree; k = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); k.inputs["Alpha"].default_value = 0 if names & set(m.name.split("__")[1:]) else 1
    bpy.context.view_layer.update(); at = {"1": Vector((0, 0, .95)), "2": None, "3": None, "4": None, "5": None, "6": None, "7": None, "8": Vector((0, -.2, 1.15)), "9": None, "0": None}[zoom]; dist = {"1": 5.6, "2": 2.3, "3": 1.7, "4": 1.1, "5": 2.2, "6": 1.5, "7": 2.6, "8": 8, "9": 1.1, "0": 1.5}[zoom]
    if at is None: at = arm.pose.bones[{"3": "upperarm_r", "5": "calf_r", "6": "Head", "7": "spine_02", "9": "weapon_r", "0": "shield_l"}.get(zoom, "lowerarm_r")].matrix.translation.copy()
    y = radians(float(yaw)); c.location = at + Vector((sin(y), -cos(y), .22)) * dist; c.rotation_euler = (at - c.location).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = f"{out}/s{i}.png"; bpy.ops.render.render(write_still=True)
