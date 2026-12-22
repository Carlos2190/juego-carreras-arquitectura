"""Aligera los modelos descargados de Sketchfab y los deja en mobile/assets/models/.

Los originales (ver CREDITOS.md) van en Juego_Carreras/ y no se suben al repo.
Uso: blender -b --factory-startup --python-exit-code 1 --python modelo_3d/preparar.py [-- porsche asx]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent.parent
D = bpy.data
# largo real en metros; qué piezas no se ven; cuántas caras se conservan (de 0 a 1) según el material;
# material: (color o None, metálico, rugosidad, opacidad)
CARS = {
    "porsche": {
        "file": "porsche_911_gt3.glb",
        "length": 4.548,
        "drop": ("INT_",),
        "keep": {"EXT_Rim.004": .5, "EXT_Carpaint.004": 1},
        "keep_default": .7,
        "materials": {
            "EXT_Carpaint.004": ((.80, .11, .004), .1, .22, 1),
            "EXT_Rim.004": ((.04, .04, .045), .7, .3, 1),
            "EXT_Glass_Windows.001": ((.004, .005, .006), 0, .04, 1),
            "EXT_Glass_Windows_black.001": ((.004, .004, .005), 0, .06, 1),
            "EXT_Glass_light_EXT.001": ((.5, .5, .5), 0, .03, .18),
            "EXT_Glass_Light_INT.001": ((.6, .003, .008), 0, .12, 1),
            "EXT_Front_Light.001": ((.85, .87, .9), .3, .2, 1),
        },
    },
    "asx": {
        "file": "mitsubishi_asx.glb",
        "length": 4.295,
        "drop": (),
        "keep": {"material": .10, "material_9": .35, "material_15": .22, "material_17": .3, "material_20": .3},
        "keep_default": .45,
        "materials": {
            "material_9": ((.42, .004, .008), .1, .2, 1),
            "material_15": ((.55, .56, .58), .8, .28, 1),
            "material_7": ((.75, .76, .78), .9, .2, 1),
            "material_2": ((.75, .76, .78), .9, .2, 1),
            "material_3": ((.004, .005, .006), 0, .04, 1),
            "material_13": ((.004, .005, .006), 0, .04, 1),
            "material_8": ((.10, .001, .002), 0, .06, .85),
            "material_14": ((.6, .6, .6), 0, .03, .2),
        },
    },
}


def prepare(name, car):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(HERE / car["file"]))
    meshes = [o for o in D.objects if o.type == "MESH"]
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    scale = car["length"] / max(max(p[i] for p in points) - min(p[i] for p in points) for i in range(3))
    by_material = {}
    for o in meshes:
        by_material.setdefault(o.data.materials[0].name, []).append(o)
    total = 0
    for material, group in by_material.items():
        if material.startswith(car["drop"]) if car["drop"] else False:
            continue
        # Una pieza por material: menos objetos, más rápido en el celular.
        bm = bmesh.new()
        for o in group:
            o.data.transform(Matrix.Scale(scale, 4) @ o.matrix_world)
            bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        mesh = D.meshes.new(material)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(D.materials[material])
        part = D.objects.new(f"{name}_{material}", mesh)
        bpy.context.scene.collection.objects.link(part)
        keep = car["keep"].get(material, car["keep_default"])
        if keep < 1:
            part.modifiers.new("Menos", "DECIMATE").ratio = keep
            bpy.context.view_layer.update()
            part.data = D.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            part.modifiers.clear()
        part.data.shade_smooth()
        part.data.set_sharp_from_angle(angle=math.radians(35))
        total += len(part.data.polygons)
    for o in [o for o in D.objects if not o.name.startswith(f"{name}_")]:
        D.objects.remove(o)
    for material, (color, metallic, roughness, alpha) in car["materials"].items():
        m = D.materials[material]
        node = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for key, value in (("Base Color", (*color, 1)), ("Metallic", metallic), ("Roughness", roughness), ("Alpha", alpha)):
            for link in list(node.inputs[key].links):
                m.node_tree.links.remove(link)
            node.inputs[key].default_value = value
        m.surface_render_method = "BLENDED" if alpha < 1 else "DITHERED"
    out = HERE / f"mobile/assets/models/{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_apply=True, export_texcoords=False)
    print("LISTO", name, total, "caras", round(out.stat().st_size / 1e6, 2), "MB")


for car_name in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else CARS:
    prepare(car_name, CARS[car_name])
