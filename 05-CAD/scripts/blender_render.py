"""Headless Blender render of the machine from exports/render/meshes (export_render_meshes.py).

Studio look in the manner of SolidWorks PhotoView: Cycles, physically based materials from
module_palette.json (machined steel metallic, castings rough, painted housings and frame
satin), soft key and fill lights, a shadow-catching floor, and thin Freestyle edge lines.

Run:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P blender_render.py -- \
      --view iso --out ../exports/render/machine_iso.png [--samples 96] [--hide frame,guarding]

Views: iso (front-left, above), iso_rear, front, side, top. Orthographic camera, framed to the
visible parts.
"""
import argparse
import json
import math
import pathlib
import sys

import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
MESHES = HERE.parent / "exports" / "render" / "meshes"
PALETTE = json.loads((HERE / "module_palette.json").read_text())

# metallic, roughness per colour key (paint is dielectric; machined and ground steel are metal)
FINISH = {
    "steel": (1.0, 0.28), "gear": (1.0, 0.35), "bearing": (0.6, 0.4), "screen": (0.9, 0.45),
    "cast": (0.3, 0.6), "rubber": (0.0, 0.75), "motor": (0.0, 0.35), "frame": (0.0, 0.45),
    "housing": (0.0, 0.4), "guard": (0.0, 0.35), "hoist": (0.0, 0.35),
}
VIEWS = {  # camera direction (from target toward camera)
    "iso": (-1.0, -1.15, 0.85), "iso_rear": (1.0, 1.15, 0.85),
    "front": (0.0, -1.0, 0.0), "side": (-1.0, 0.0, 0.0), "top": (0.0, 0.0, 1.0),
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--view", default="iso", choices=sorted(VIEWS))
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--hide", default="")
    p.add_argument("--only", default="")
    p.add_argument("--size", default="2400x1700")
    p.add_argument("--no-edges", action="store_true")
    p.add_argument("--exploded", default="", help="sheet key in exports/parts/exploded_offsets.json")
    return p.parse_args(argv)


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def material(key):
    name = f"m_{key}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    r, g, b = (srgb_to_linear(v) for v in PALETTE["colour"][key])
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    metallic, rough = FINISH[key]
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return m


def load(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    manifest = json.loads((MESHES / "manifest.json").read_text())
    hide = {h for h in a.hide.split(",") if h}
    offsets = {}
    if a.exploded:
        offsets = json.loads((MESHES.parents[1] / "parts" / "exploded_offsets.json").read_text())[a.exploded]
    only = {o for o in a.only.split(",") if o}
    objs = []
    for label, key in manifest.items():
        if label in hide or (only and label not in only):
            continue
        bpy.ops.wm.stl_import(filepath=str(MESHES / f"{label}.stl"), global_scale=0.001)
        ob = bpy.context.selected_objects[0]
        ob.name = label
        if label in offsets:
            ob.location = Vector(offsets[label]) * 0.001
        ob.data.materials.append(material(key))
        if label == "frame":
            separate_coincident(ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30))
        except (AttributeError, RuntimeError):
            bpy.ops.object.shade_flat()
        objs.append(ob)
    return objs


def separate_coincident(ob):
    """The frame is one mesh of members that touch face to face; coincident faces render as black
    patches. Each member is inflated by its own few tenths of a millimetre (picture only)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    mm = 1.0 if max(abs(c) for v in bm.verts for c in v.co) > 20 else 0.001  # mesh units per mm
    left, k = set(bm.verts), 0
    while left:
        stack, island = [left.pop()], []
        while stack:
            v = stack.pop()
            island.append(v)
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in left:
                    left.remove(other)
                    stack.append(other)
        for v in island:
            v.co += v.normal * (0.08 * (k % 7) * mm)
        k += 1
    print(f"frame: {k} separate pieces")
    bm.to_mesh(ob.data)
    bm.free()


def bounds(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in objs:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def stage(objs, a):
    lo, hi = bounds(objs)
    centre, size = (lo + hi) / 2, (hi - lo)
    radius = size.length / 2
    scene = bpy.context.scene

    # floor that only catches shadows
    bpy.ops.mesh.primitive_plane_add(size=radius * 12, location=(centre.x, centre.y, lo.z))
    bpy.context.object.is_shadow_catcher = True

    # camera
    d = Vector(VIEWS[a.view]).normalized()
    cam_data = bpy.data.cameras.new("cam")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = centre + d * radius * 4
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    w, h = (int(v) for v in a.size.split("x"))
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.camera = cam
    bpy.context.view_layer.update()
    # fit: project the box corners onto the camera plane
    inv = cam.matrix_world.inverted()
    pts = [inv @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    span_x = max(p.x for p in pts) - min(p.x for p in pts)
    span_y = max(p.y for p in pts) - min(p.y for p in pts)
    cam_data.ortho_scale = max(span_x, span_y * w / h) * 1.08

    # lights: large soft key, fill, rim
    for name, loc, power, sz in (("key", (-1.2, -1.6, 2.2), 420, 4.0),
                                 ("fill", (1.8, -0.6, 1.0), 140, 5.0),
                                 ("rim", (0.6, 2.0, 2.4), 180, 3.0)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size = power * radius ** 2, sz * radius
        lo_ = bpy.data.objects.new(name, ld)
        lo_.location = centre + Vector(loc) * radius * 1.6
        lo_.rotation_euler = (centre - lo_.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo_)

    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.92, 0.93, 0.95, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if not a.no_edges:
        scene.render.use_freestyle = True
        scene.render.line_thickness_mode = "ABSOLUTE"
        scene.render.line_thickness = 0.9 * w / 2400
        ls = scene.view_layers[0].freestyle_settings.linesets[0]
        ls.select_by_visibility = True
        ls.select_crease = True
        ls.select_silhouette = True
        ls.select_border = True
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("edges")
        ls.linestyle.color = (0.08, 0.08, 0.09)
        scene.view_layers[0].freestyle_settings.crease_angle = math.radians(140)


def main():
    a = args()
    objs = load(a)
    stage(objs, a)
    out = pathlib.Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    anchors = part_anchors(objs)
    dx, dy = flatten_on_white(out)
    anchors = {k: (round(x - dx, 1), round(y - dy, 1)) for k, (x, y) in anchors.items()}
    out.with_suffix(".anchors.json").write_text(json.dumps(anchors, indent=0))
    print(f"wrote {out}")


def part_anchors(objs):
    """Pixel position (x right, y down, full frame) of a point of each part that the camera SEES:
    the visible face centre nearest the middle of the visible ones, so a callout leader ends on the
    part it names. A part with nothing visible is left out."""
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    w, h = scene.render.resolution_x, scene.render.resolution_y
    depsgraph = bpy.context.evaluated_depsgraph_get()
    toward = scene.camera.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    out = {}
    for ob in objs:
        faces = ob.data.polygons
        seen = []
        for face in (faces[n] for n in range(0, len(faces), max(1, len(faces) // 3000))):
            p = ob.matrix_world @ face.center
            hit = scene.ray_cast(depsgraph, p + toward * 20.0, -toward)
            if hit[0] and hit[4].name == ob.name and (hit[1] - p).length < 0.002:
                u = world_to_camera_view(scene, scene.camera, p)
                seen.append((u.x * w, (1 - u.y) * h))
        if not seen:
            print(f"no visible point: {ob.name}")
            continue
        mx = sorted(x for x, _ in seen)[len(seen) // 2]
        my = sorted(y for _, y in seen)[len(seen) // 2]
        out[ob.name] = min(seen, key=lambda q: (q[0] - mx) ** 2 + (q[1] - my) ** 2)
    return out


def flatten_on_white(path):
    """The film is transparent so the floor only shows shadow; put it on white for print."""
    import numpy as np
    img = bpy.data.images.load(str(path))
    px = np.array(img.pixels[:]).reshape(-1, 4)
    solid = px[:, 3].copy()  # parts are opaque; the floor's shadow is only partly so
    a = px[:, 3:4]
    px[:, :3] = px[:, :3] * a + (1.0 - a)
    px[:, 3] = 1.0
    # crop to the content plus a margin (Blender stores rows bottom-up)
    w, h = img.size
    grid = px.reshape(h, w, 4)
    ink = np.where(solid.reshape(h, w) > 0.6)
    shift = (0, 0)  # pixels removed at the left and at the top (y down)
    if ink[0].size:
        m = int(0.03 * max(w, h))
        r0, r1 = max(ink[0].min() - m, 0), min(ink[0].max() + m, h - 1)
        c0, c1 = max(ink[1].min() - m, 0), min(ink[1].max() + m, w - 1)
        grid = np.ascontiguousarray(grid[r0:r1 + 1, c0:c1 + 1])
        img.scale(c1 - c0 + 1, r1 - r0 + 1)
        px = grid.reshape(-1, 4)
        shift = (c0, h - 1 - r1)
    img.pixels[:] = px.ravel()
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return shift


main()
