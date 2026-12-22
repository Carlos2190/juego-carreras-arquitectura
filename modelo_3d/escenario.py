"""Crea los fondos, los objetos junto a la pista y las texturas del suelo (mobile/assets/race).

Uso: blender -b --factory-startup --python-exit-code 1 --python modelo_3d/escenario.py [-- textures props sea mountains city]
"""
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, noise

RACE = Path(__file__).resolve().parent.parent / "mobile/assets/race"
D = bpy.data


def scene(samples, transparent, fmt, exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = samples, transparent
    s.render.film_transparent = transparent
    i = s.render.image_settings
    i.file_format, i.quality = fmt, 88
    i.color_mode = "RGBA" if fmt == "PNG" else "RGB"
    s.view_settings.view_transform, s.view_settings.exposure = "AgX", exposure
    s.view_settings.look = "AgX - Medium High Contrast" if transparent else "AgX - High Contrast"
    s.world = D.worlds.new("Cielo")
    s.world.use_nodes = True
    cam = s.camera = D.objects.new("Camara", D.cameras.new("Camara"))
    s.collection.objects.link(cam)
    cam.data.clip_end = 1e5
    return s


def sun(energy, rot, color=(1, 1, 1)):
    o = D.objects.new("Sol", D.lights.new("Sol", "SUN"))
    o.data.energy, o.data.angle, o.data.color = energy, .02, color
    o.rotation_euler = [math.radians(a) for a in rot]
    bpy.context.scene.collection.objects.link(o)
    return o


def mat(name, color, glow=0.0, rough=.8, vary=0.0):
    m = D.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links
    b = next(x for x in n if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = glow
    if vary:
        # Cada hoja o piedra con un tono algo distinto.
        geo, hsv = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeHueSaturation")
        rng = n.new("ShaderNodeMapRange")
        rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 1 - vary, 1 + vary
        hsv.inputs["Color"].default_value = (*color, 1)
        link.new(geo.outputs["Random Per Island"], rng.inputs["Value"])
        link.new(rng.outputs["Result"], hsv.inputs["Value"])
        link.new(hsv.outputs["Color"], b.inputs["Base Color"])
    return m


def mesh(name, verts, faces, m, smooth=False):
    me = D.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = D.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def boxes(name, items, m):
    v, f = [], []
    for x, y, z, sx, sy, sz in items:
        i = len(v)
        v += [(x + a * sx / 2, y + b * sy / 2, z + c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        f += [tuple(i + k for k in q) for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return mesh(name, v, f, m)


def tube(path, radii, sides=10):
    v, f = [], []
    for k, (p, r) in enumerate(zip(path, radii)):
        v += [(p[0] + r * math.cos(i * math.tau / sides), p[1] + r * math.sin(i * math.tau / sides), p[2]) for i in range(sides)]
        if k:
            a = (k - 1) * sides
            f += [(a + i, a + (i + 1) % sides, a + sides + (i + 1) % sides, a + sides + i) for i in range(sides)]
    return v, f


# ---------------------------------------------------------------- texturas
def tile_noise(n, slope, seed):
    """Ruido que se repite sin costuras, porque se arma con frecuencias enteras."""
    rng = np.random.default_rng(seed)
    fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    freq = np.hypot(fx, fy)
    freq[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) / freq ** slope).real
    return (a - a.mean()) / a.std()


def save_texture(name, rgb):
    n = rgb.shape[0]
    img = D.images.new(name, n, n)
    img.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1), np.ones((n, n))]).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = str(RACE / f"{name}.jpg"), "JPEG"
    img.save()


def textures():
    n = 512
    fine, mid, big = tile_noise(n, 0, 1), tile_noise(n, .9, 2), tile_noise(n, 1.8, 3)

    def paint(name, base, *layers):
        out = np.ones((n, n, 3)) * np.array(base)
        for field, amount in layers:
            out += field[..., None] * np.array(amount)
        save_texture(name, out)

    u = (np.arange(n) + .5) / n * 2 - 1
    # Asfalto a todo lo ancho: goma de las llantas en los carriles y orillas con polvo.
    rubber = sum(np.exp(-((np.abs(u) - c) / .07) ** 2) for c in (.16, .5, .82))
    lane = np.tile(-rubber * .045, (n, 1)) * (1 + .25 * big)
    paint("asphalt", (.36, .365, .38), (fine, [.045] * 3), (mid, [.018] * 3), (big, [.014] * 3), (lane, [1] * 3))
    ripple = np.sin((np.arange(n)[:, None] / n * 26 + big * .35) * math.tau)
    paint("sand", (.86, .73, .50), (fine, (.028, .026, .022)), (mid, (.03, .03, .028)), (ripple, (.018, .018, .016)), (big, (.02, .022, .022)))
    blades = (np.roll(fine, 1, 0) + fine + np.roll(fine, -1, 0) + np.roll(fine, 2, 0)) / 2
    paint("grass", (.27, .43, .15), (blades, (.055, .065, .03)), (mid, (.035, .04, .015)), (big, (.04, .02, .01)))
    grid = np.zeros((n, n))
    grid[::128], grid[1::128], grid[:, ::128], grid[:, 1::128] = 1, 1, 1, 1
    paint("concrete", (.27, .28, .36), (fine, [.02] * 3), (mid, [.02] * 3), (big, [.018] * 3), (grid, [-.09] * 3))


# ---------------------------------------------------------------- objetos
def daylight(s, night=False):
    back = next(x for x in s.world.node_tree.nodes if x.type == "BACKGROUND")
    back.inputs[0].default_value = (.35, .38, .8, 1) if night else (.55, .72, 1, 1)
    back.inputs[1].default_value = .22 if night else .75
    sun(.5 if night else 4, (-40, 28, 0), (.75, .8, 1) if night else (1, .95, .86))


def shot(s, name, target_z, height, size, dist=60, side=0.0, up=5):
    """Cámara lejana; `height` es la altura en metros que abarca la imagen."""
    c = s.camera
    c.location = (side, dist, up)
    c.rotation_euler = (Vector((0, 0, target_z)) - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.sensor_fit, c.data.sensor_height, c.data.lens = "VERTICAL", 24, 24 * c.location.length / height
    s.render.resolution_x, s.render.resolution_y = size
    s.render.filepath = str(RACE / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    # La sombra se desvanece antes de los lados, para que no se vea cortada.
    img = D.images.load(s.render.filepath)
    px = np.empty(size[0] * size[1] * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(size[1], size[0], 4)
    x = np.arange(size[0])
    low = px[:size[1] // 5]
    low[..., 3] *= np.clip(np.minimum(x, x[::-1]) / (size[0] * .1), 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.save()


def quad_leaf(v, f, at, along, side, length, width):
    i = len(v)
    v += [at, at + along * length * .45 + side * width / 2, at + along * length, at + along * length * .45 - side * width / 2]
    f.append((i, i + 1, i + 2, i + 3))


def props():
    R = random.Random(7)
    s = scene(48, True, "PNG", -.35)
    daylight(s)
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.is_shadow_catcher = True

    path = [(1.1 * (t / 12) ** 2, 0, 7.6 * t / 12) for t in range(13)]
    parts = [mesh("Tronco", *tube(path, [.26 - .1 * t / 12 + (.035 if t % 2 else 0) for t in range(13)]), mat("Tronco", (.23, .15, .08)), True)]
    v, f = [], []
    top = Vector(path[-1])
    for n in range(20):
        a, lift, size = n * 2.4, R.uniform(-.1, .95), R.uniform(2.9, 3.7)
        out = Vector((math.cos(a), math.sin(a), 0))
        spine = [top + out * size * k + Vector((0, 0, lift * 2.2 * k - (1.5 + lift) * 1.35 * k * k)) for k in [j / 26 for j in range(27)]]
        for j in range(2, 26):
            along = (spine[j + 1] - spine[j]).normalized()
            cross = along.cross(Vector((0, 0, 1))).normalized()
            for sg in (-1, 1):
                d = (along * .55 + cross * sg + Vector((0, 0, -.45))).normalized()
                quad_leaf(v, f, spine[j], d, along, 1.0 * math.sin(math.pi * (j / 27 * .82 + .12)), .11)
    parts.append(mesh("Hojas", v, f, mat("Palma", (.07, .20, .035), rough=.5, vary=.45)))
    parts.append(mesh("Cocos", *tube([top + Vector((0, 0, z)) for z in (-.45, -.25, 0)], (.12, .32, .15)), mat("Coco", (.12, .06, .02)), True))
    shot(s, "palm", 4.6, 11, (560, 640))
    [D.objects.remove(o) for o in parts]

    parts = [mesh("Tronco", *tube([(0, 0, 0), (0, 0, 9)], (.24, .03)), mat("Corteza", (.10, .06, .035)))]
    v, f = [], []
    for k in range(30):
        z = 1.1 + 7.9 * k / 30
        reach = 2.35 * (1 - k / 30) ** .85 + .15
        for b in range(11):
            a = R.uniform(0, math.tau)
            out = Vector((math.cos(a), math.sin(a), -.32)).normalized()
            cross = out.cross(Vector((0, 0, 1))).normalized()
            size = reach * R.uniform(.75, 1.08)
            for j in range(9):
                at = Vector((0, 0, z)) + out * size * j / 9
                for sg in (-1, 0, 1):
                    quad_leaf(v, f, at, (out + cross * sg * .9 + Vector((0, 0, R.uniform(-.35, .1)))).normalized(), cross if sg == 0 else out, .42 * (1.1 - .5 * j / 9), .10)
    parts.append(mesh("Agujas", v, f, mat("Pino", (.028, .085, .03), rough=.65, vary=.5)))
    shot(s, "pine", 4.7, 10.6, (480, 720))
    [D.objects.remove(o) for o in parts]

    v, f = [], []
    for _ in range(4200):
        d = Vector((R.gauss(0, 1), R.gauss(0, 1), abs(R.gauss(0, 1)))).normalized()
        at = Vector((d.x * 1.25, d.y * .9, d.z * 1.0 + .1)) * R.uniform(.72, 1.05)
        quad_leaf(v, f, at, (d + Vector([R.uniform(-.7, .7) for _ in range(3)])).normalized(), d.cross(Vector((R.random(), R.random(), 1))).normalized(), .24, .1)
    parts = [mesh("Mata", v, f, mat("Mata", (.075, .15, .03), vary=.5))]
    shot(s, "bush", .7, 2.2, (480, 300))
    [D.objects.remove(o) for o in parts]

    parts = []
    for x, y, r in ((0, 0, 1), (1.15, .4, .55), (-1.0, .5, .42)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=r, location=(x, y, r * .45))
        o = bpy.context.object
        for p in o.data.vertices:
            q = p.co + Vector((x * 9, y * 5, 3))
            p.co *= 1 + .38 * noise.fractal(q * 1.3 / r, 1, 2, 5) * .6 + .1 * noise.cell(q * 2.2 / r)
        o.data.materials.append(mat("Roca", (.13, .12, .11)))
        parts.append(o)
    shot(s, "rock", .75, 2.5, (520, 320))
    [D.objects.remove(o) for o in parts]

    # Tribuna: gradas que miran a la pista (hacia +Y), con público.
    grey, white, dark = mat("Concreto", (.42, .43, .46)), mat("Blanco", (.85, .85, .88), rough=.4), mat("Oscuro", (.03, .035, .05), rough=.4)
    parts = [boxes("Gradas", [(0, -1.1 * i, .5 + .4 * i, 16, 1.1, 1 + .8 * i) for i in range(7)], grey),
             boxes("Techo", [(0, -3.4, 8.6, 16.6, 8, .22)], white), boxes("Borde", [(0, .65, 8.45, 16.7, .12, .7)], mat("Rojo", (.65, .02, .02), rough=.35)),
             boxes("Postes", [(x, -7, 4.3, .25, .25, 8.6) for x in (-7.8, -2.6, 2.6, 7.8)], dark),
             boxes("Valla", [(0, .75, .65, 16.4, .12, 1.3)], mat("Valla", (.02, .07, .35), rough=.35)),
             boxes("Letrero", [(x, .83, .7, 2.2, .05, .6) for x in (-6, -2, 2, 6)], white)]
    people = [[] for _ in range(7)]
    heads = []
    for i in range(7):
        for j in range(33):
            if R.random() < .9:
                x, z = -7.7 + .48 * j + R.uniform(-.06, .06), 1.3 + .8 * i + R.uniform(-.04, .1)
                people[R.randrange(7)].append((x, -1.1 * i, z, .36, .26, .62))
                heads.append((x, -1.1 * i, z + .45, .2, .2, .24))
    for k, c in enumerate(((.6, .03, .03), (.75, .4, .03), (.04, .13, .55), (.8, .8, .8), (.05, .3, .1), (.03, .03, .04), (.7, .15, .3))):
        parts.append(boxes("Publico", people[k], mat(f"Ropa{k}", c)))
    parts.append(boxes("Cabezas", heads, mat("Piel", (.45, .24, .15), vary=.5)))
    shot(s, "stand", 4.4, 11, (1024, 600), dist=46, side=-34, up=8)

    # Ciudad de noche: la luz sale de las ventanas y los faroles.
    s = scene(64, True, "PNG", .5)
    daylight(s, night=True)
    for name, w, floors, tint in (("tower", 6.4, 13, (.05, .06, .10)), ("tower_b", 8.4, 9, (.10, .06, .06))):
        h = floors * 1.75
        cols = int(w / 1.05)
        wins = [((c - (cols - 1) / 2) * 1.05, 3.03, 1.5 + r * 1.75) for r in range(floors - 1) for c in range(cols)]
        R.shuffle(wins)
        a, b = len(wins) * 4 // 10, len(wins) * 6 // 10
        wall = lambda ws: [(x, y, z + .4, .74, .06, 1.15) for x, y, z in ws]
        parts = [boxes("Torre", [(0, 0, h / 2, w, 6, h), (0, 0, h + .3, w + .3, 6.3, .5), (w * .2, 0, h + 1.2, w * .35, 3, 1.6)], mat("Fachada", tint, rough=.5)),
                 boxes("Pisos", [(0, 3.02, 1 + r * 1.75, w, .16, .1) for r in range(floors)], mat("Losa", (.16, .16, .2))),
                 boxes("Calida", wall(wins[:a]), mat("Calida", (1, .42, .10), .9)), boxes("Fria", wall(wins[a:b]), mat("Fria", (.35, .62, 1), .6)),
                 boxes("Apagada", wall(wins[b:]), mat("Vidrio", (.03, .05, .09), rough=.1)),
                 boxes("Local", [(0, 3.05, .55, w * .9, .1, .9)], mat("Local", (1, .06, .35) if name == "tower" else (.02, .55, 1), 1.6))]
        shot(s, name, h * .53, h * 1.17, (440, 800) if name == "tower" else (600, 720), dist=70, side=-12, up=6)
        [D.objects.remove(o) for o in parts]
    parts = [mesh("Poste", *tube([(0, 0, 0), (0, 0, 7)], (.09, .06)), mat("Metal", (.2, .2, .23), rough=.3)),
             boxes("Brazo", [(-.9, 0, 7, 1.9, .09, .09)], mat("Metal", (.2, .2, .23), rough=.3)), boxes("Foco", [(-1.7, 0, 6.9, .7, .3, .14)], mat("Foco", (1, .75, .4), 14))]
    shot(s, "lamp", 3.7, 7.8, (256, 640))


# ---------------------------------------------------------------- fondos
class Sky:
    """Cielo por nodos: degradado según la altura, nubes, sol o luna y estrellas."""

    def __init__(self, s, stops, clouds, cloud_dark, amount, disc, disc_color, disc_size, glow, stars=0.0):
        t = s.world.node_tree
        self.n, self.link = t.nodes, t.links.new
        back = next(x for x in self.n if x.type == "BACKGROUND")
        coord = self.n.new("ShaderNodeTexCoord").outputs["Generated"]
        sep = self.node("ShaderNodeSeparateXYZ", coord)
        ramp = self.n.new("ShaderNodeValToRGB")
        self.link(sep.outputs["Z"], ramp.inputs[0])
        e = ramp.color_ramp.elements
        e[0].position, e[0].color = stops[0][0], (*stops[0][1], 1)
        e[1].position, e[1].color = stops[-1][0], (*stops[-1][1], 1)
        for at, c in stops[1:-1]:
            e.new(at).color = (*c, 1)
        # Techo de nubes: la dirección proyectada sobre un plano da perspectiva real.
        over = self.math("ADD", self.math("MAXIMUM", sep.outputs["Z"], 0), .09)
        flat = self.n.new("ShaderNodeCombineXYZ")
        self.link(self.math("DIVIDE", sep.outputs["X"], over), flat.inputs[0])
        self.link(self.math("DIVIDE", sep.outputs["Y"], over), flat.inputs[1])
        shape, lit = self.fbm(flat.outputs[0]), self.fbm(self.offset(flat.outputs[0], disc))
        cover = self.smooth(shape, 1 - amount, 1.16 - amount)
        thin = self.smooth(self.math("MULTIPLY", sep.outputs["Z"], 1), .015, .10)
        shade = self.smooth(self.math("SUBTRACT", lit, shape), -.05, .13)
        cloud = self.mix(shade, (*clouds, 1), (*cloud_dark, 1))
        color = self.mix(self.math("MULTIPLY", self.math("MULTIPLY", cover, thin), .93), ramp.outputs[0], cloud)
        dot = self.n.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        norm = self.n.new("ShaderNodeVectorMath")
        norm.operation = "NORMALIZE"
        self.link(coord, norm.inputs[0])
        self.link(norm.outputs[0], dot.inputs[0])
        dot.inputs[1].default_value = disc
        near = self.math("MAXIMUM", dot.outputs["Value"], 0)
        for power, force in glow:
            color = self.add(color, disc_color, self.math("MULTIPLY", self.math("POWER", near, power), force))
        color = self.add(color, disc_color, self.math("MULTIPLY", self.smooth(near, math.cos(disc_size * 1.12), math.cos(disc_size)), 5 if not stars else 1.2))
        if stars:
            v = self.n.new("ShaderNodeTexVoronoi")
            v.inputs["Scale"].default_value = 95
            self.link(coord, v.inputs["Vector"])
            clear = self.math("SUBTRACT", 1, cover)
            point = self.math("MULTIPLY", self.smooth(v.outputs["Distance"], .10, .03), self.math("MULTIPLY", clear, self.smooth(sep.outputs["Z"], .12, .45)))
            color = self.add(color, (.9, .92, 1), self.math("MULTIPLY", point, stars))
        self.link(color, back.inputs[0])

    def node(self, kind, value):
        n = self.n.new(kind)
        self.link(value, n.inputs[0])
        return n

    def math(self, op, a, b):
        n = self.n.new("ShaderNodeMath")
        n.operation = op
        for socket, x in zip(n.inputs, (a, b)):
            if isinstance(x, (int, float)):
                socket.default_value = x
            else:
                self.link(x, socket)
        return n.outputs[0]

    def smooth(self, x, low, high):
        n = self.n.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.link(x, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = low, high
        return n.outputs["Result"]

    def offset(self, v, disc):
        n = self.n.new("ShaderNodeVectorMath")
        self.link(v, n.inputs[0])
        n.inputs[1].default_value = Vector((disc[0], disc[1], 0)).normalized() * .16
        return n.outputs[0]

    def fbm(self, v):
        n = self.n.new("ShaderNodeTexNoise")
        self.link(v, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = .62, 9, .56
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.n.new("ShaderNodeMix")
        n.data_type = "RGBA"
        self.link(fac, n.inputs[0])
        for socket, x in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(x, tuple):
                socket.default_value = x
            else:
                self.link(x, socket)
        return n.outputs[2]

    def add(self, color, tint, force):
        n = self.n.new("ShaderNodeMix")
        n.data_type, n.blend_type, n.clamp_factor = "RGBA", "ADD", False
        self.link(force, n.inputs[0])
        self.link(color, n.inputs[6])
        n.inputs[7].default_value = (*tint, 1)
        return n.outputs[2]


def haze(m, color, far):
    """Lo lejano se funde con el aire."""
    n, link = m.node_tree.nodes, m.node_tree.links
    out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    surface = out.inputs[0].links[0].from_socket
    air, blend, cam = n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeCameraData")
    air.inputs[0].default_value = (*color, 1)
    rng = n.new("ShaderNodeMapRange")
    rng.inputs["From Max"].default_value, rng.inputs["To Max"].default_value = far, .9
    link.new(cam.outputs["View Distance"], rng.inputs["Value"])
    link.new(rng.outputs["Result"], blend.inputs[0])
    link.new(surface, blend.inputs[1])
    link.new(air.outputs[0], blend.inputs[2])
    link.new(blend.outputs[0], out.inputs[0])
    return m


def terrain(rings, height, m, start=0.0):
    """Relieve en semicírculo delante de la cámara; height(x, y, t) da la altura en metros."""
    v, f, cols = [], [], 900
    for k, r in enumerate(rings):
        for j in range(cols):
            a = math.pi * (-.05 + 1.1 * j / (cols - 1))
            x, y = r * math.cos(a), r * math.sin(a)
            v.append((x, y, height(x, y, k / (len(rings) - 1))))
        if k:
            a = (k - 1) * cols
            f += [(a + j, a + j + 1, a + cols + j + 1, a + cols + j) for j in range(cols - 1)]
    return mesh("Relieve", v, f, m, True)


def ridge(x, y, scale, seed):
    p = Vector((x / scale, y / scale, seed))
    return noise.ridged_multi_fractal(p, .9, 2.1, 7, 1.0, 2.0) / 2.2


def pano(s, name, low):
    c = s.camera
    c.data.type, c.data.panorama_type = "PANO", "EQUIRECTANGULAR"
    c.data.latitude_min, c.data.latitude_max = math.radians(low), math.radians(low + 45)
    c.data.longitude_min, c.data.longitude_max = math.radians(-90), math.radians(90)
    c.location, c.rotation_euler = (0, 0, 30), (math.radians(90), 0, 0)
    s.render.resolution_x, s.render.resolution_y = 4096, 1024
    s.render.filepath = str(RACE / f"{name}.jpg")
    bpy.ops.render.render(write_still=True)


def direction(az, el):
    az, el = math.radians(90 - az), math.radians(el)
    return (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))


def light_from(d, energy, color):
    o = sun(energy, (0, 0, 0), color)
    o.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()


def sea():
    s = scene(20, False, "JPEG", -.45)
    d = direction(12, 17)
    Sky(s, ((-.05, (.50, .60, .68)), (0, (1.3, .62, .26)), (.10, (.95, .68, .50)), (.28, (.20, .46, .88)), (.75, (.03, .16, .55))),
        (1.5, 1.12, .82), (.55, .42, .46), .50, d, (1, .82, .55), .03, ((900, 1.6), (40, .35), (6, .18)))
    light_from(d, 3, (1, .85, .65))
    water = mat("Agua", (.004, .13, .20), rough=.12)
    n, link = water.node_tree.nodes, water.node_tree.links
    wave, bump, coord = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump"), n.new("ShaderNodeTexCoord")
    wave.inputs["Scale"].default_value, wave.inputs["Detail"].default_value = .05, 6
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .5, 4
    link.new(coord.outputs["Object"], wave.inputs["Vector"])
    link.new(wave.outputs[0], bump.inputs["Height"])
    link.new(bump.outputs[0], next(x for x in n if x.type == "BSDF_PRINCIPLED").inputs["Normal"])
    mesh("Mar", [(-6e4, 0, 0), (6e4, 0, 0), (6e4, 6e4, 0), (-6e4, 6e4, 0)], [(0, 1, 2, 3)], water)

    def island(x, y, t):
        a = math.degrees(math.atan2(y, x))
        shape = sum(h * math.exp(-((a - c) / w) ** 2) for c, w, h in ((133, 13, 1), (112, 6, .45), (38, 9, .75), (170, 14, 1.1), (8, 12, 1.0)))
        return math.sin(math.pi * t) * shape * (260 + 620 * ridge(x, y, 2600, 4)) - 25
    terrain([5200 + 130 * k for k in range(22)], island, haze(mat("Isla", (.10, .14, .06), rough=1), (.95, .62, .42), 13000))
    pano(s, "sky_sea", -2.5)


def mountains():
    s = scene(24, False, "JPEG", -.1)
    d = direction(-38, 34)
    Sky(s, ((-.05, (.55, .66, .72)), (0, (.80, .88, .95)), (.12, (.48, .68, .92)), (.35, (.16, .38, .78)), (.8, (.05, .17, .5))),
        (1.7, 1.68, 1.65), (.52, .60, .74), .47, d, (1, .95, .85), .025, ((900, 1.4), (30, .2)))
    light_from(d, 4, (1, .94, .84))
    rock = mat("Montana", (.2, .2, .2), rough=1)
    n, link = rock.node_tree.nodes, rock.node_tree.links
    geo, pos, nor, ramp = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    link.new(geo.outputs["Position"], pos.inputs[0])
    link.new(geo.outputs["Normal"], nor.inputs[0])
    mixer = n.new("ShaderNodeMath")
    mixer.operation = "MULTIPLY_ADD"
    link.new(nor.outputs["Z"], mixer.inputs[0])
    mixer.inputs[1].default_value = 900
    link.new(pos.outputs["Z"], mixer.inputs[2])
    rng = n.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 700, 4300
    link.new(mixer.outputs[0], rng.inputs["Value"])
    link.new(rng.outputs["Result"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = .12, (.035, .075, .025, 1), .72, (.85, .88, .93, 1)
    for at, c in ((.30, (.06, .085, .04, 1)), (.38, (.17, .155, .14, 1)), (.62, (.20, .19, .19, 1))):
        e.new(at).color = c
    link.new(ramp.outputs[0], next(x for x in n if x.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    haze(rock, (.50, .68, .95), 34000)
    terrain([3000 + 85 * k for k in range(80)], lambda x, y, t: (t ** .9) * math.sin(math.pi * min(t * .62 + .06, 1)) * 4600 * ridge(x, y, 3600, 2) - 60, rock)
    hill = haze(mat("Bosque", (.030, .070, .022), rough=1), (.45, .62, .70), 16000)
    terrain([900 + 60 * k for k in range(30)], lambda x, y, t: math.sin(math.pi * t) * (40 + 130 * (noise.fractal(Vector((x / 900, y / 900, 1)), .9, 2, 6) + .5)) + 7 * noise.noise(Vector((x / 14, y / 14, 0))) - 5, hill)
    pano(s, "sky_mountains", -1)


def city():
    s = scene(32, False, "JPEG", .3)
    d = direction(14, 27)
    Sky(s, ((-.05, (.10, .05, .12)), (0, (.80, .26, .24)), (.09, (.42, .13, .30)), (.25, (.09, .055, .20)), (.7, (.008, .012, .06))),
        (.34, .15, .26), (.05, .035, .10), .50, d, (.95, .93, 1), .035, ((500, .5), (24, .10)), stars=1.6)
    light_from(d, .35, (.7, .75, 1))
    R = random.Random(11)
    groups = [[], [], []]
    lights = [[], [], []]
    for k in range(430):
        a, r = R.uniform(-.05, math.pi + .05), R.uniform(420, 1900)
        tall = 45 + 210 * R.random() ** 2.6 * (1.25 - .5 * abs(a - math.pi / 2))
        w = R.uniform(26, 58)
        x, y = r * math.cos(a), r * math.sin(a)
        g = k % 3
        groups[g].append((x, y, tall / 2, w, w, tall))
        # Ventanas en las caras que miran a la cámara.
        for axis in (0, 1):
            face = (x, y)[axis]
            if abs(face) < w:
                continue
            step = R.choice((5, 6.5))
            for z in np.arange(6, tall - 4, step):
                for u in np.arange(-w / 2 + 3, w / 2 - 2, step):
                    if R.random() < .42:
                        q = -math.copysign(w / 2 + .3, face)
                        lights[R.choice((0, 0, 1, 2))].append((x + (q if axis == 0 else u), y + (u if axis == 0 else q), z, .3 if axis == 0 else 2.6, 2.6 if axis == 0 else .3, 2.4))
    air = (.34, .11, .20)
    for g, c in zip(groups, ((.03, .03, .06), (.05, .035, .06), (.025, .04, .07))):
        boxes("Edificios", g, haze(mat("Edificio", c, rough=.4), air, 3600))
    for g, c, power in zip(lights, ((1, .58, .24), (.65, .82, 1), (1, .8, .55)), (1.7, 1.2, 1.1)):
        boxes("Ventanas", g, haze(mat("Ventana", c, power), air, 5200))
    pano(s, "sky_city", -1)


STEPS = {"textures": textures, "props": props, "sea": sea, "mountains": mountains, "city": city}
for step in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else STEPS:
    STEPS[step]()
    print("LISTO", step)
