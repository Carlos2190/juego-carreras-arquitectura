"""Crea las imágenes de los autos (carrera y selector) desde mobile/assets/models/*.glb.

Uso: blender -b --factory-startup --python-exit-code 1 --python modelo_3d/autos.py [-- car f1 ...]
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ASSETS = Path(__file__).resolve().parent.parent / "mobile/assets"
# Giro para que el frente mire hacia -Y, que es hacia donde se avanza en la carrera.
YAW = {"car": 0, "f1": -90, "porsche": 0, "asx": 90}
# Rivales: el Camaro con otra pintura.
RIVALS = {"rival_red": (.55, .008, .008), "rival_blue": (.008, .07, .55), "rival_yellow": (.8, .36, .006)}
D = bpy.data


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 32, True
    s.render.film_transparent = True
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = next(l for l in ("AgX - Medium High Contrast", "None") if l in [i.identifier for i in type(s.view_settings).bl_rna.properties["look"].enum_items] or l == "None")
    s.view_settings.exposure = .2
    # Cielo con horizonte claro: es lo que se refleja en la pintura.
    w = s.world = D.worlds.new("Cielo")
    w.use_nodes = True
    n, link = w.node_tree.nodes, w.node_tree.links
    back = next(x for x in n if x.type == "BACKGROUND")
    coord, split, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    half = n.new("ShaderNodeMapRange")
    half.inputs["From Min"].default_value = -1
    link.new(coord.outputs["Generated"], split.inputs[0])
    link.new(split.outputs["Z"], half.inputs["Value"])
    link.new(half.outputs["Result"], ramp.inputs[0])
    link.new(ramp.outputs[0], back.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (.05, .05, .055, 1)
    e[1].position, e[1].color = 1, (.10, .24, .6, 1)
    for at, c in ((.49, (.13, .13, .14, 1)), (.51, (.42, .43, .45, 1)), (.56, (.22, .32, .5, 1)), (.75, (.5, .62, .85, 1))):
        e.new(at).color = c
    sun = D.objects.new("Sol", D.lights.new("Sol", "SUN"))
    sun.data.energy, sun.data.angle = 3.2, .03
    sun.rotation_euler = (math.radians(-38), math.radians(20), 0)
    s.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.is_shadow_catcher = True
    # Suelo oscuro como el asfalto: si no, la pintura refleja un piso blanco.
    floor = D.materials.new("Asfalto")
    floor.use_nodes = True
    f = next(x for x in floor.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    f.inputs["Base Color"].default_value, f.inputs["Roughness"].default_value = (.05, .05, .055, 1), 1
    bpy.context.object.data.materials.append(floor)
    cam = s.camera = D.objects.new("Camara", D.cameras.new("Camara"))
    s.collection.objects.link(cam)
    return s


def load(name):
    before = set(D.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / f"models/{name}.glb"))
    pivot = D.objects.new("Giro", None)
    bpy.context.scene.collection.objects.link(pivot)
    parts = [o for o in D.objects if o not in before and o is not pivot]
    for o in parts:
        if o.parent is None:
            o.parent = pivot
    pivot.rotation_euler.z = math.radians(YAW[name])
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts if o.type == "MESH" for c in o.bound_box]
    low, high = (Vector(f(p[i] for p in pts) for i in range(3)) for f in (min, max))
    # Centrado, sobre el suelo y con la cola siempre a la misma distancia de la cámara.
    pivot.location = (-(low.x + high.x) / 2, 2.4 - high.y, -low.z)
    print("MEDIDAS", name, high - low)
    return pivot


def shot(s, path, loc, target, lens, size, shift=0.0):
    c = s.camera
    c.location, c.data.lens, c.data.shift_y = loc, lens, shift
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = size
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    # La sombra se desvanece antes del borde, para que no se vea cortada.
    img = D.images.load(str(path))
    w, h = size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    px[..., 3] *= np.outer(*(np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .07), 0, 1) for n in (h, w)))
    img.pixels.foreach_set(px.ravel())
    img.save()
    D.images.remove(img)


def rear(s, pivot, name, turns=(0,)):
    # Gira sobre el centro del auto, no sobre el origen del modelo.
    base = pivot.rotation_euler.z
    hold = D.objects.new("Eje", None)
    s.collection.objects.link(hold)
    pivot.parent = hold
    for i, turn in enumerate(turns):
        hold.rotation_euler.z = math.radians(turn)
        shot(s, ASSETS / f"race/{name}{f'_{i}' if len(turns) > 1 else ''}.png", (0, 9, 2.5), (0, 0, .66), 86, (1024, 768))
    hold.rotation_euler.z = 0
    pivot.rotation_euler.z = base


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(YAW)
for car in args:
    scene = studio()
    p = load(car)
    rear(scene, p, car, (0, 5, 10))
    shot(scene, ASSETS / f"models/{car}.png", (5.4, -6.9, 1.9), (0, -.25, .55), 47, (960, 540))
    if car == "car":
        paint = next(m for m in D.materials if m.name.startswith("material"))
        node = next(n for n in paint.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for link in list(node.inputs["Base Color"].links):
            paint.node_tree.links.remove(link)
        for name, color in RIVALS.items():
            node.inputs["Base Color"].default_value = (*color, 1)
            rear(scene, p, name)
