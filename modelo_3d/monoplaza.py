"""Modela el monoplaza y crea f1.glb. Sus imágenes salen de autos.py.

Uso: blender -b --factory-startup --python-exit-code 1 --python modelo_3d/monoplaza.py
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent.parent / "mobile/assets/models"
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, metallic=0.0, rough=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value = (*color, 1)
    n.inputs["Metallic"].default_value = metallic
    n.inputs["Roughness"].default_value = rough
    return m


BODY = material("Carroceria", (0.75, 0.03, 0.03), 0.3, 0.25)
CARBON = material("Carbono", (0.015, 0.015, 0.02), 0.2, 0.45)
ACCENT = material("Detalle", (0.95, 0.55, 0.02), 0.2, 0.3)
RUBBER = material("Goma", (0.01, 0.01, 0.01), 0, 0.85)
METAL = material("Llanta", (0.35, 0.36, 0.38), 0.9, 0.3)
HELMET = material("Casco", (0.9, 0.9, 0.92), 0.1, 0.2)


def finish(ob, mat, bevel):
    ob.data.materials.append(mat)
    if bevel:
        b = ob.modifiers.new("Bisel", "BEVEL")
        b.width, b.segments = bevel, 3
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.modifiers.new("Normales", "WEIGHTED_NORMAL")
    return ob


def loft(name, sections, mat, bevel=0.03):
    """Cuerpo a lo largo de X. Sección: (x, y centro, ancho, z inferior, z superior)."""
    verts, faces = [], []
    for x, y, w, z0, z1 in sections:
        verts += [(x, y - w / 2, z0), (x, y + w / 2, z0), (x, y + w * 0.36, z1), (x, y - w * 0.36, z1)]
    for s in range(len(sections) - 1):
        a = s * 4
        faces += [(a + i, a + (i + 1) % 4, a + 4 + (i + 1) % 4, a + 4 + i) for i in range(4)]
    e = len(verts) - 4
    faces += [(3, 2, 1, 0), (e, e + 1, e + 2, e + 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return finish(ob, mat, bevel)


def box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object
    ob.name, ob.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(ob, mat, bevel)


def cylinder(name, a, b, radius, mat, bevel=0.0, verts=12):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=(b - a).length, location=(a + b) / 2)
    ob = bpy.context.object
    ob.name, ob.rotation_euler = name, (b - a).to_track_quat("Z", "Y").to_euler()
    return finish(ob, mat, bevel)


# El frente mira hacia +X. Medidas en metros.
loft("Monocasco", [(2.55, 0, .16, .20, .30), (1.9, 0, .28, .17, .42), (1.0, 0, .56, .10, .60), (.45, 0, .72, .08, .64)], BODY)
loft("Trasera", [(-.25, 0, .72, .08, .66), (-.45, 0, .62, .08, 1.02), (-1.2, 0, .46, .10, .80), (-2.3, 0, .20, .16, .42)], BODY)
loft("Cabina", [(.5, 0, .70, .08, .46), (-.3, 0, .72, .08, .46)], CARBON, .01)
box("Toma de aire", (-.41, 0, .90), (.08, .22, .13), CARBON)
box("Piso", (-.35, 0, .06), (3.1, 1.50, .04), CARBON)
for s in (1, -1):
    box("Borde cabina", (.1, .32 * s, .56), (.8, .08, .16), BODY, bevel=.03)
    loft("Ponton", [(.55, .50 * s, .44, .14, .52), (-.2, .52 * s, .48, .09, .54), (-1.5, .36 * s, .22, .09, .30)], BODY)
    box("Entrada ponton", (.56, .50 * s, .34), (.04, .30, .22), CARBON)
    box("Franja", (1.45, .185 * s, .43), (.8, .03, .06), ACCENT, (0, math.radians(11), math.radians(-9 * s)))
    box("Espejo", (.72, .52 * s, .70), (.06, .20, .09), BODY, bevel=.02)
    cylinder("Soporte espejo", (.72, .28 * s, .56), (.72, .45 * s, .68), .012, CARBON)

box("Aleron delantero", (2.62, 0, .13), (.34, 1.84, .03), BODY, (0, math.radians(6), 0))
box("Flap delantero 1", (2.45, 0, .20), (.18, 1.84, .02), ACCENT, (0, math.radians(20), 0))
box("Flap delantero 2", (2.32, 0, .27), (.14, 1.84, .02), CARBON, (0, math.radians(30), 0))
box("Aleron trasero", (-2.45, 0, .90), (.32, 1.02, .04), BODY, (0, math.radians(12), 0))
box("Flap trasero", (-2.62, 0, 1.00), (.18, 1.02, .03), ACCENT, (0, math.radians(35), 0))
box("Ala inferior", (-2.4, 0, .50), (.20, .96, .03), CARBON)
box("Difusor", (-2.1, 0, .16), (.5, .9, .05), CARBON, (0, math.radians(14), 0))
for s in (1, -1):
    box("Placa delantera", (2.48, .93 * s, .20), (.56, .025, .24), CARBON)
    box("Placa trasera", (-2.48, .52 * s, .78), (.48, .025, .62), CARBON)
    box("Pilar trasero", (-2.36, .08 * s, .62), (.12, .03, .56), CARBON)

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.14, location=(.0, 0, .74))
finish(bpy.context.object, HELMET, 0).name = "Casco"
box("Visera", (.115, 0, .75), (.06, .20, .06), CARBON, bevel=.02)

# Halo: arco sobre la cabina con su pilar central.
arc = [(-.28, .30, .82), (.1, .31, .87), (.42, .20, .87), (.55, 0, .86), (.42, -.20, .87), (.1, -.31, .87), (-.28, -.30, .82)]
curve = bpy.data.curves.new("Halo", "CURVE")
curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = "3D", .03, 2, 6
sp = curve.splines.new("NURBS")
sp.points.add(len(arc) - 1)
for p, c in zip(sp.points, arc):
    p.co = (*c, 1)
sp.use_endpoint_u, sp.order_u = True, 3
halo = bpy.data.objects.new("Halo", curve)
bpy.context.collection.objects.link(halo)
curve.materials.append(CARBON)
cylinder("Pilar halo", (.53, 0, .86), (.72, 0, .58), .022, CARBON)

for x, w, axle in ((1.75, .32, "D"), (-1.75, .42, "T")):
    for s in (1, -1):
        y = (1.0 - w / 2) * s
        cylinder(f"Neumatico {axle}", (x, y - w / 2, .36), (x, y + w / 2, .36), .36, RUBBER, .04, 40)
        cylinder(f"Llanta {axle}", (x, y, .36), (x, y + (w / 2 + .012) * s, .36), .23, METAL, .01, 32)
        cylinder(f"Tuerca {axle}", (x, y, .36), (x, y + (w / 2 + .035) * s, .36), .045, ACCENT, .005, 12)
        for dx in (-.28, .28):
            for z in (.24, .42):
                cylinder("Suspension", (x + dx, .12 * s, z), (x, y - w / 2 * s, z), .016, CARBON)

OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT / "f1.glb"), export_format="GLB", export_apply=True)
