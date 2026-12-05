"""Sculpted WWII Royal Navy and Kriegsmarine deck-watch figures, modelled in metres around planted boots."""
from math import cos, sin, exp, pi, tau, atan2, radians
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler


def _srgb_to_linear(hexcode):
    def ch(i):
        x = int(hexcode[i:i + 2], 16) / 255.0
        return ((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92
    return (ch(1), ch(3), ch(5), 1.0)


# Material specifications: name -> (hex, roughness, metallic, tex_family)
_CREW_MATS = {
    # Royal Navy uniforms & foul-weather gear (North Atlantic, May 1941)
    'Crew RN Duffle Camel': ('#937b58', 0.93, 0.0, 'CrewWool'),
    'Crew RN Duffle Navy':  ('#1d2a3a', 0.93, 0.0, 'CrewWool'),
    'Crew RN Watch Serge':  ('#1b2838', 0.92, 0.0, 'CrewWool'),
    'Crew RN Collar Blue':  ('#2f4863', 0.90, 0.0, 'CrewWool'),
    'Crew RN Lifevest':     ('#b0a488', 0.91, 0.0, 'CrewWool'),
    # Kriegsmarine uniforms & foul-weather gear (Operation Rheinuebung, May 1941)
    'Crew KM Colani Navy':  ('#151d29', 0.92, 0.0, 'CrewWool'),
    'Crew KM Leather Coat': ('#23282e', 0.46, 0.04, 'CrewLeather'),
    'Crew KM Oilskin Grey': ('#3a4348', 0.58, 0.02, 'CrewLeather'),
    'Crew KM Lifevest':     ('#ab8944', 0.90, 0.0, 'CrewWool'),
    # Shared garments & trim
    'Crew Navy Trousers':   ('#17202c', 0.93, 0.0, 'CrewWool'),
    'Crew Scarf White':     ('#ccc7b9', 0.93, 0.0, 'CrewWool'),
    'Crew Webbing':         ('#7f765e', 0.91, 0.0, 'CrewWool'),
    'Crew Cap White':       ('#cccac0', 0.87, 0.0, 'CrewWool'),
    'Crew Cap Ribbon':      ('#12161b', 0.84, 0.0, 'CrewWool'),
    'Crew Cap Visor':       ('#14171a', 0.22, 0.06, None),
    # Painted steel helmets
    'Crew RN Brodie Steel': ('#3c474c', 0.48, 0.24, 'CrewSteel'),
    'Crew KM M35 Steel':    ('#2e3941', 0.46, 0.24, 'CrewSteel'),
    # Anatomy & complexions (weathered North Atlantic matte-satin skin, zero plastic shine)
    'Crew Skin Fair':       ('#c09275', 0.66, 0.0, 'CrewSkin'),
    'Crew Skin Ruddy':      ('#b48266', 0.67, 0.0, 'CrewSkin'),
    'Crew Skin Warm':       ('#a7785d', 0.68, 0.0, 'CrewSkin'),
    'Crew Lip':             ('#8d5c4e', 0.64, 0.0, 'CrewSkin'),
    'Crew Eye Sclera':      ('#b6ada2', 0.34, 0.0, None),
    'Crew Eye Iris':        ('#1d1814', 0.16, 0.0, None),
    'Crew Hair Dark':       ('#241c16', 0.88, 0.0, 'CrewWool'),
    'Crew Hair Brown':      ('#453424', 0.88, 0.0, 'CrewWool'),
    'Crew Hair Sandy':      ('#655038', 0.88, 0.0, 'CrewWool'),
    'Crew Hair Grey':       ('#636360', 0.88, 0.0, 'CrewWool'),
    # Boots, gloves, straps, hardware, optics
    'Crew Boot Leather':    ('#1c1f21', 0.46, 0.03, 'CrewLeather'),
    'Crew Glove Leather':   ('#222426', 0.56, 0.02, 'CrewLeather'),
    'Crew Strap Leather':   ('#3a271b', 0.52, 0.02, 'CrewLeather'),
    'Crew Wood Toggle':     ('#61432c', 0.64, 0.0, None),
    'Crew Brass':           ('#a28648', 0.36, 0.72, None),
    'Crew Optic Body':      ('#1c2124', 0.42, 0.28, 'CrewSteel'),
    'Crew Optic Glass':     ('#19363f', 0.10, 0.14, None),
}

_UV_SCALE = {
    'CrewWool': 0.18,
    'CrewSkin': 0.22,
    'CrewLeather': 0.15,
    'CrewSteel': 0.24,
}


def _bake_crew_family(family):
    labels = [family + ' Base', family + ' Rough', family + ' Normal']
    if bpy.data.images.get(labels[0]):
        return [bpy.data.images[lbl] for lbl in labels]

    size = 256
    rng = np.random.default_rng(19410524 + sum(ord(c) for c in family))
    y, x = np.mgrid[:size, :size]

    def cloud(sx, sy):
        grid = rng.random((sy, sx))
        px, py = x * sx / size, y * sy / size
        a, b = px.astype(int), py.astype(int)
        u, v = px - a, py - b
        u, v = u * u * (3.0 - 2.0 * u), v * v * (3.0 - 2.0 * v)
        return ((grid[b, a] * (1.0 - u) + grid[b, (a + 1) % sx] * u) * (1.0 - v)
                + (grid[(b + 1) % sy, a] * (1.0 - u) + grid[(b + 1) % sy, (a + 1) % sx] * u) * v)

    fine = rng.normal(0.0, 0.011, (size, size))
    med = cloud(16, 16)
    broad = cloud(6, 6)

    if family == 'CrewWool':
        twill = 0.5 + 0.5 * np.sin((x + y) * np.pi / 2.5)
        cross = 0.5 + 0.5 * np.sin((x - y) * np.pi / 2.5)
        weave = 0.65 * twill + 0.35 * cross
        shade = 0.92 + 0.05 * broad + 0.04 * weave + fine
        rough = 0.88 + 0.05 * med + 0.03 * (1.0 - weave)
        relief = 0.14 * weave + 0.08 * med + fine * 1.2
    elif family == 'CrewSkin':
        pores = cloud(48, 48)
        shade = 0.94 + 0.04 * broad + 0.02 * med + fine * 0.5
        rough = 0.60 + 0.09 * med + 0.04 * pores
        relief = 0.04 * pores + 0.025 * med
    elif family == 'CrewLeather':
        pebble = cloud(36, 36)
        crease = 0.5 + 0.5 * np.sin(y * 0.14 + 3.2 * broad)
        shade = 0.91 + 0.06 * broad + 0.04 * pebble + fine * 0.7
        rough = 0.42 + 0.13 * med + 0.06 * pebble
        relief = 0.15 * pebble + 0.07 * crease
    else:  # CrewSteel
        stipple = cloud(42, 42)
        shade = 0.93 + 0.05 * broad + 0.03 * med + fine * 0.7
        rough = 0.41 + 0.12 * broad + 0.05 * stipple
        relief = 0.07 * stipple + 0.05 * med

    rgb = np.stack([shade, shade, shade], axis=-1)
    dx = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) * 0.55
    dy = (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * 0.55
    normals = np.stack([-dx, -dy, np.ones((size, size))], axis=-1)
    normals /= np.linalg.norm(normals, axis=-1, keepdims=True)

    maps = []
    for i, vals in enumerate([rgb, rough[:, :, None], normals * 0.5 + 0.5]):
        img = bpy.data.images.new(labels[i], width=size, height=size, alpha=False)
        img.colorspace_settings.name = 'sRGB' if i == 0 else 'Non-Color'
        pixels = np.ones((size, size, 4), np.float32)
        pixels[:, :, :3] = np.clip(vals, 0.0, 1.0)
        img.pixels.foreach_set(pixels.ravel())
        img.pack()
        maps.append(img)
    return maps


def _get_crew_material(name):
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    hexcode, rough, metallic, family = _CREW_MATS[name]
    color = _srgb_to_linear(hexcode)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    # build.py's apply_paint_tints writes diffuse_color into GLB baseColorFactor
    # for every material with a baseColorTexture, so keep it exact linear RGB.
    mat.diffuse_color = color
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metallic
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.30 if family == 'CrewSkin' else (0.24 if family == 'CrewWool' else 0.44)

    if family is not None:
        base_img, rough_img, norm_img = _bake_crew_family(family)

        def tex(img):
            node = nodes.new('ShaderNodeTexImage')
            node.image = img
            return node.outputs['Color']

        mult = nodes.new('ShaderNodeMixRGB')
        mult.blend_type = 'MULTIPLY'
        mult.inputs[0].default_value = 1.0
        mult.inputs[2].default_value = color
        links.new(tex(base_img), mult.inputs[1])
        links.new(mult.outputs[0], bsdf.inputs['Base Color'])
        links.new(tex(rough_img), bsdf.inputs['Roughness'])
        nmap = nodes.new('ShaderNodeNormalMap')
        nmap.inputs['Strength'].default_value = 0.34 if family == 'CrewSkin' else 0.62
        links.new(tex(norm_img), nmap.inputs['Color'])
        links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


class _CrewMesh:
    """Right-handed local mesh builder (+X right, +Y forward, +Z up) with UV tracking."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []
        self.mat_indices = []
        self.smooth = []

    def _mat_idx(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def add_quads(self, verts, quads, mat, smooth=True):
        start = len(self.vertices)
        self.vertices.extend((float(v[0]), float(v[1]), float(v[2])) for v in verts)
        mi = self._mat_idx(mat)
        for q in quads:
            self.faces.append(tuple(start + idx for idx in q))
            self.mat_indices.append(mi)
            self.smooth.append(smooth)

    def loft(self, rings, mat, smooth=True, cap_start=False, cap_end=False, closed=True):
        if len(rings) < 2:
            return
        n = len(rings[0])
        start = len(self.vertices)
        for ring in rings:
            self.vertices.extend((float(v[0]), float(v[1]), float(v[2])) for v in ring)
        mi = self._mat_idx(mat)
        cols = n if closed else n - 1
        for r in range(len(rings) - 1):
            a = start + r * n
            for i in range(cols):
                ni = (i + 1) % n
                self.faces.append((a + i, a + ni, a + ni + n, a + i + n))
                self.mat_indices.append(mi)
                self.smooth.append(smooth)
        if cap_start and closed:
            cx = sum(v[0] for v in rings[0]) / n
            cy = sum(v[1] for v in rings[0]) / n
            cz = sum(v[2] for v in rings[0]) / n
            c_idx = len(self.vertices)
            self.vertices.append((cx, cy, cz))
            for i in range(n):
                ni = (i + 1) % n
                self.faces.append((c_idx, start + ni, start + i))
                self.mat_indices.append(mi)
                self.smooth.append(smooth)
        if cap_end and closed:
            last = rings[-1]
            cx = sum(v[0] for v in last) / n
            cy = sum(v[1] for v in last) / n
            cz = sum(v[2] for v in last) / n
            c_idx = len(self.vertices)
            self.vertices.append((cx, cy, cz))
            base = start + (len(rings) - 1) * n
            for i in range(n):
                ni = (i + 1) % n
                self.faces.append((c_idx, base + i, base + ni))
                self.mat_indices.append(mi)
                self.smooth.append(smooth)

    def sweep(self, centers, radii, mat, n=12, fold_amp=0.0, fold_seed=0.0,
              cap_start=False, cap_end=False, up_hint=None, closed_loop=False):
        """Parallel-transport (Bishop frame) loft along a 3D curve — zero twist at joints."""
        pts = [Vector(c) for c in centers]
        m = len(pts)
        tangents = []
        for i in range(m):
            if closed_loop:
                t = pts[(i + 1) % m] - pts[(i - 1) % m]
            elif i == 0:
                t = pts[1] - pts[0]
            elif i == m - 1:
                t = pts[-1] - pts[-2]
            else:
                t = pts[i + 1] - pts[i - 1]
            tangents.append(t.normalized() if t.length > 1e-6 else Vector((0, 0, 1)))

        ref = Vector(up_hint) if up_hint is not None else Vector((0, 1, 0))
        u = ref - tangents[0] * ref.dot(tangents[0])
        if u.length < 1e-4:
            alt = Vector((1, 0, 0))
            u = alt - tangents[0] * alt.dot(tangents[0])
        u.normalize()
        v = tangents[0].cross(u).normalized()

        rings = []
        for i in range(m):
            if i > 0:
                if closed_loop and up_hint is not None:
                    # Keep frame aligned with up_hint around closed horizontal rings (belts, collars, scarves)
                    u = ref - tangents[i] * ref.dot(tangents[i])
                    if u.length > 1e-4:
                        u.normalize()
                    v = tangents[i].cross(u).normalized()
                else:
                    rot = tangents[i - 1].rotation_difference(tangents[i])
                    u = (rot @ u).normalized()
                    u = (u - tangents[i] * u.dot(tangents[i])).normalized()
                    v = tangents[i].cross(u).normalized()
            rad = radii[i]
            ru, rv = rad if isinstance(rad, tuple) else (rad, rad)
            ring = []
            for j in range(n):
                a = tau * j / n
                ripple = 1.0
                if fold_amp > 0.0 and 0 < i < m - 1:
                    ripple += fold_amp * (sin(3.0 * a + i * 0.72 + fold_seed)
                                          + 0.45 * cos(5.0 * a - i * 0.55 + fold_seed))
                ring.append(pts[i] + u * (ru * ripple * cos(a)) + v * (rv * ripple * sin(a)))
            rings.append(ring)
        if closed_loop:
            rings.append(rings[0])
            self.loft(rings, mat, True, cap_start=False, cap_end=False)
        else:
            self.loft(rings, mat, True, cap_start=cap_start, cap_end=cap_end)
        return rings

    def ellipsoid(self, center, rx, ry, rz, mat, n=12, segs=7, rot=None):
        c = Vector(center)
        rings = []
        for j in range(segs):
            th = -pi * 0.47 + j * (pi * 0.94) / (segs - 1)
            ct, st = cos(th), sin(th)
            ring = []
            for i in range(n):
                a = tau * i / n
                p = Vector((rx * ct * cos(a), ry * ct * sin(a), rz * st))
                if rot is not None:
                    p = rot @ p
                ring.append(c + p)
            rings.append(ring)
        self.loft(rings, mat, True, cap_start=True, cap_end=True)

    def box_part(self, center, sx, sy, sz, mat, rot=None, bevel=0.14):
        c = Vector(center)
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        k = 1.0 - bevel
        profile = [(-1, -k), (-k, -1), (k, -1), (1, -k), (1, k), (k, 1), (-k, 1), (-1, k)]
        rings = []
        for dz, sc in [(-hz, 0.88), (-hz * 0.76, 1.0), (hz * 0.76, 1.0), (hz, 0.88)]:
            ring = []
            for px, py in profile:
                p = Vector((px * hx * sc, py * hy * sc, dz))
                if rot is not None:
                    p = rot @ p
                ring.append(c + p)
            rings.append(ring)
        self.loft(rings, mat, True, cap_start=True, cap_end=True)

    def finish(self, name, collection):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for mname in self.materials:
            mesh.materials.append(_get_crew_material(mname))
        mesh.polygons.foreach_set('material_index', self.mat_indices)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()

        uv = mesh.uv_layers.new(name='CrewUV')
        for poly in mesh.polygons:
            nrm = poly.normal
            mname = self.materials[poly.material_index]
            fam = _CREW_MATS[mname][3]
            scale = _UV_SCALE.get(fam, 0.20)
            for li in poly.loop_indices:
                vx, vy, vz = mesh.vertices[mesh.loops[li].vertex_index].co
                if abs(nrm.z) > 0.72:
                    u_c, v_c = vx, vy
                elif abs(nrm.y) > 0.68:
                    u_c, v_c = vx, vz
                else:
                    u_c, v_c = vy, vz
                uv.data[li].uv = (u_c / scale, v_c / scale)

        ob = bpy.data.objects.new(name, mesh)
        collection.objects.link(ob)
        return ob


# ---------------------------------------------------------------------------
# Anatomical sculpting components (in local figure space: +X right, +Y fwd, +Z up)
# ---------------------------------------------------------------------------

# Non-uniform head azimuth angles (radians, 0 = +Y center face): dense every ~6 deg on face!
_HEAD_ANGLES = [
    0.0, 0.09, 0.18, 0.28, 0.40, 0.54, 0.72, 0.94, 1.20, 1.50, 1.85, 2.25, 2.68,
    pi,
    -2.68, -2.25, -1.85, -1.50, -1.20, -0.94, -0.72, -0.54, -0.40, -0.28, -0.18, -0.09,
]


def _sculpt_head(cm, origin, yaw, pitch, roll, skin_mat, hair_mat, headgear, british, seed):
    """Build an anatomically sculpted craniofacial head (~0.228m tall, ~0.148m wide) + headgear."""
    rot = Euler((radians(pitch), radians(roll), radians(yaw)), 'XYZ').to_matrix()
    orig = Vector(origin)

    def xform(pt):
        return orig + rot @ Vector(pt)

    # 1. Front-dense anatomical head & neck shell (26 radial x 20 vertical stations)
    stations = [
        # (z, rx, ry_front, ry_back, cy)
        (-0.065, 0.058, 0.056, 0.056, -0.008),  # lower neck inside collar/scarf
        (-0.028, 0.053, 0.052, 0.052, -0.006),  # mid neck
        (0.006,  0.050, 0.054, 0.050, -0.002),  # upper neck / throat
        (0.026,  0.042, 0.080, 0.054,  0.006),  # chin underside
        (0.042,  0.052, 0.089, 0.060,  0.006),  # chin prominence
        (0.056,  0.059, 0.087, 0.066,  0.005),  # labiomental crease
        (0.067,  0.064, 0.091, 0.072,  0.004),  # lower lip
        (0.074,  0.066, 0.088, 0.075,  0.004),  # mouth parting line
        (0.082,  0.068, 0.092, 0.079,  0.003),  # upper lip
        (0.093,  0.071, 0.090, 0.085,  0.003),  # subnasale / philtrum
        (0.104,  0.073, 0.092, 0.089,  0.002),  # nose tip / cheekbones
        (0.118,  0.074, 0.089, 0.094,  0.001),  # nasal dorsum / lower orbital rim
        (0.131,  0.074, 0.086, 0.096,  0.000),  # eye line / recessed sockets
        (0.145,  0.075, 0.091, 0.098, -0.001),  # supraorbital brow ridge
        (0.162,  0.075, 0.090, 0.098, -0.002),  # lower forehead
        (0.180,  0.074, 0.088, 0.096, -0.003),  # upper forehead
        (0.198,  0.068, 0.081, 0.090, -0.004),  # frontal bossing
        (0.215,  0.056, 0.066, 0.075, -0.005),  # parietal curve
        (0.227,  0.036, 0.043, 0.050, -0.006),  # upper crown
        (0.234,  0.015, 0.018, 0.020, -0.006),  # apex
    ]

    rings = []
    for z, rx, ry_f, ry_b, cy in stations:
        ring = []
        for a in _HEAD_ANGLES:
            sa, ca = sin(a), cos(a)
            ry = ry_f if ca >= 0 else ry_b
            x = rx * sa
            y = cy + ry * ca

            if ca > 0.05 and z > 0.018:
                afa = abs(a)

                # Deep recessed orbital sockets for realistic brow/eye shadow
                eye_sock = exp(-((afa - 0.36) / 0.16) ** 2 - ((z - 0.131) / 0.013) ** 2)
                y -= 0.015 * eye_sock

                # Supraorbital brow ridge overhang
                brow = exp(-((afa - 0.28) / 0.34) ** 2 - ((z - 0.146) / 0.009) ** 2)
                y += 0.0065 * brow

                # Prominent sculpted nose (bridge -> dorsum -> crisp tip -> alae)
                nose_bridge = exp(-(afa / 0.095) ** 2 - ((z - 0.125) / 0.016) ** 2)
                nose_tip = exp(-(afa / 0.110) ** 2 - ((z - 0.104) / 0.010) ** 2)
                nose_alae = exp(-((afa - 0.140) / 0.068) ** 2 - ((z - 0.098) / 0.007) ** 2)
                nose_under = exp(-(afa / 0.13) ** 2 - ((z - 0.093) / 0.005) ** 2)
                y += 0.017 * nose_bridge + 0.028 * nose_tip + 0.0085 * nose_alae - 0.006 * nose_under

                # Zygomatic cheekbones & subtle lower cheek hollow
                cheek = exp(-((afa - 0.60) / 0.22) ** 2 - ((z - 0.109) / 0.016) ** 2)
                hollow = exp(-((afa - 0.56) / 0.20) ** 2 - ((z - 0.072) / 0.018) ** 2)
                y += 0.0065 * cheek - 0.005 * hollow
                x += (0.0038 * cheek - 0.003 * hollow) * (1.0 if sa >= 0 else -1.0)

                # Sculpted mouth & chin
                mouth_w = exp(-(afa / 0.24) ** 2)
                u_lip = mouth_w * exp(-((z - 0.082) / 0.0055) ** 2)
                l_lip = mouth_w * exp(-((z - 0.067) / 0.0055) ** 2)
                part = mouth_w * exp(-((z - 0.074) / 0.0030) ** 2)
                chin = exp(-(afa / 0.25) ** 2 - ((z - 0.041) / 0.012) ** 2)
                y += 0.0055 * u_lip + 0.0050 * l_lip - 0.0050 * part + 0.0075 * chin

                # Mandibular jaw corner
                jaw = exp(-((afa - 1.05) / 0.22) ** 2 - ((z - 0.060) / 0.018) ** 2)
                x += 0.0045 * jaw * (1.0 if sa >= 0 else -1.0)

            ring.append(xform((x, y, z)))
        rings.append(ring)
    cm.loft(rings, skin_mat, True, cap_start=True, cap_end=True)

    # 2. Subtle sculpted lips sitting cleanly proud on mouth plane
    for z_l, dy_l, thick_l in ((0.081, 0.0985, 0.0034), (0.068, 0.0968, 0.0036)):
        l_pts = [xform((0.022 * sin(t), dy_l * cos(t * 0.68), z_l - 0.0014 * (t * t)))
                 for t in (-0.95, -0.45, 0.0, 0.45, 0.95)]
        cm.sweep(l_pts, [thick_l * 0.55, thick_l, thick_l * 1.05, thick_l, thick_l * 0.55],
                 'Crew Lip', n=7, cap_start=True, cap_end=True)

    # 3. Recessed eyes with sculpted upper/lower eyelids + arched eyebrows + pinna ears
    for s in (-1, 1):
        # Eyeball nested deep inside orbital socket (y=0.0725 so lids frame it cleanly!)
        eye_c = xform((s * 0.029, 0.0730, 0.130))
        cm.ellipsoid(eye_c, 0.0086, 0.0082, 0.0066, 'Crew Eye Sclera', n=10, segs=5, rot=rot)
        iris_c = xform((s * 0.029, 0.0795, 0.130))
        cm.ellipsoid(iris_c, 0.0050, 0.0028, 0.0048, 'Crew Eye Iris', n=10, segs=4, rot=rot)

        # Upper eyelid hood (eliminates bug-eyed cartoon look!)
        ulid = [
            xform((s * 0.018, 0.0805, 0.130)),
            xform((s * 0.024, 0.0825, 0.1342)),
            xform((s * 0.032, 0.0815, 0.1340)),
            xform((s * 0.040, 0.0775, 0.130)),
        ]
        cm.sweep(ulid, [0.0020, 0.0030, 0.0029, 0.0019], skin_mat, n=6, cap_start=True, cap_end=True)

        # Subtle lower eyelid rim
        llid = [
            xform((s * 0.019, 0.0800, 0.128)),
            xform((s * 0.029, 0.0810, 0.1255)),
            xform((s * 0.039, 0.0770, 0.1275)),
        ]
        cm.sweep(llid, [0.0016, 0.0021, 0.0016], skin_mat, n=6, cap_start=True, cap_end=True)

        # Arched eyebrow following supraorbital brow ridge
        brow_pts = [
            xform((s * 0.013, 0.0915, 0.1445)),
            xform((s * 0.026, 0.0915, 0.1480)),
            xform((s * 0.041, 0.0840, 0.1465)),
            xform((s * 0.051, 0.0735, 0.1415)),
        ]
        cm.sweep(brow_pts, [0.0026, 0.0034, 0.0029, 0.0018], hair_mat, n=6, cap_start=True, cap_end=True)

        # Sculpted pinna ear tucked cleanly against skull
        ear_rot = rot @ Euler((radians(-8), radians(s * 14), radians(-s * 16)), 'XYZ').to_matrix()
        cm.ellipsoid(xform((s * 0.074, -0.007, 0.118)), 0.0085, 0.0165, 0.0285, skin_mat, n=10, segs=6, rot=ear_rot)

    # 4. Short-cropped 1940s naval haircut (sits cleanly outside skull, high above brow!)
    hair_rings = []
    hair_levels = [
        # (z_back, rx, ry_back, z_front, ry_front)
        (0.090, 0.074, 0.094, 0.174, 0.091),  # tapered nape -> forehead hairline (well above brow!)
        (0.122, 0.077, 0.099, 0.178, 0.092),  # above ears
        (0.152, 0.079, 0.102, 0.184, 0.092),  # temples
        (0.180, 0.078, 0.101, 0.192, 0.091),  # upper temples
        (0.206, 0.068, 0.089, 0.210, 0.083),  # parietal
        (0.226, 0.045, 0.059, 0.226, 0.055),  # crown
    ]
    for z_back, rx, ry_b, z_front, ry_f in hair_levels:
        ring = []
        for i in range(20):
            a = tau * i / 20
            sa, ca = sin(a), cos(a)
            # Smooth transition from low nape (ca <= 0) to high forehead hairline (ca > 0.2)
            fb = max(0.0, min(1.0, (ca + 0.15) / 0.70))
            fb = fb * fb * (3.0 - 2.0 * fb)
            z_pt = z_back * (1.0 - fb) + z_front * fb
            # Subtle short sideburn tab just ahead of ear (0.0 < ca < 0.25)
            r_y = ry_f if ca >= 0 else ry_b
            ring.append(xform((rx * sa, -0.003 + r_y * ca, z_pt)))
        hair_rings.append(ring)
    cm.loft(hair_rings, hair_mat, True, cap_start=False, cap_end=True)

    # 5. Historically distinct WWII headgear
    _sculpt_headgear(cm, xform, rot, headgear, british, seed)
    return xform


def _sculpt_headgear(cm, xform, rot, headgear, british, seed):
    """Build authentic May 1941 RN / KM helmets, flat caps, and officer peaked caps."""
    if headgear == 'brodie':
        n = 24
        tilt = Euler((radians(-4.5), radians(2.0 if seed % 2 == 0 else -2.0), 0.0), 'XYZ').to_matrix()

        def hpt(x, y, z):
            return xform(Vector((0.0, 0.0, 0.185)) + tilt @ Vector((x, y, z - 0.185)))

        profile = [
            (0.168, 0.144, 0.158),
            (0.166, 0.153, 0.168),
            (0.172, 0.152, 0.167),
            (0.180, 0.116, 0.129),
            (0.194, 0.096, 0.111),
            (0.222, 0.091, 0.105),
            (0.244, 0.075, 0.088),
            (0.258, 0.044, 0.052),
            (0.263, 0.012, 0.015),
        ]
        rings = []
        for z, rx, ry in profile:
            ring = []
            for i in range(n):
                a = tau * i / n
                sa, ca = sin(a), cos(a)
                dz = -0.004 * (ca ** 2) if rx > 0.12 else 0.0
                ring.append(hpt(rx * sa, -0.003 + ry * ca, z + dz))
            rings.append(ring)
        cm.loft(rings, 'Crew RN Brodie Steel', True, cap_start=True, cap_end=True)

        strap = [
            xform((-0.079, 0.008, 0.166)),
            xform((-0.076, 0.032, 0.100)),
            xform((-0.048, 0.064, 0.036)),
            xform((0.0,    0.072, 0.022)),
            xform((0.048,  0.064, 0.036)),
            xform((0.076,  0.032, 0.100)),
            xform((0.079,  0.008, 0.166)),
        ]
        cm.sweep(strap, [(0.0038, 0.0018)] * len(strap), 'Crew Strap Leather', n=6)

    elif headgear == 'm35':
        n = 24
        tilt = Euler((radians(-3.0), 0.0, 0.0), 'XYZ').to_matrix()

        def hpt(x, y, z):
            return xform(Vector((0.0, 0.0, 0.185)) + tilt @ Vector((x, y, z - 0.185)))

        levels = [
            (0.00, 0.164, 0.102, 0.118, 0.120, 0.046, 0.014),
            (0.06, 0.169, 0.105, 0.122, 0.123, 0.044, 0.015),
            (0.18, 0.182, 0.097, 0.112, 0.113, 0.032, 0.006),
            (0.36, 0.198, 0.091, 0.106, 0.107, 0.010, 0.000),
            (0.58, 0.222, 0.089, 0.103, 0.105, 0.000, 0.000),
            (0.78, 0.244, 0.076, 0.088, 0.091, 0.000, 0.000),
            (0.92, 0.260, 0.048, 0.056, 0.058, 0.000, 0.000),
            (1.00, 0.267, 0.014, 0.016, 0.016, 0.000, 0.000),
        ]
        rings = []
        for _, bz, rx, ry_f, ry_b, drop, flare in levels:
            ring = []
            for i in range(n):
                a = tau * i / n
                sa, ca = sin(a), cos(a)
                side_back = max(0.0, min(1.0, (0.32 - ca) / 0.65))
                side_back = side_back * side_back * (3.0 - 2.0 * side_back)
                visor_fwd = max(0.0, (ca - 0.50) / 0.50) ** 1.5
                z_pt = bz - drop * side_back - 0.006 * visor_fwd
                r_x = rx + flare * side_back
                r_y = (ry_f + 0.016 * visor_fwd * (1.0 if drop > 0.03 else 0.3)) if ca >= 0 else (ry_b + flare * side_back)
                ring.append(hpt(r_x * sa, -0.004 + r_y * ca, z_pt))
            rings.append(ring)
        cm.loft(rings, 'Crew KM M35 Steel', True, cap_start=True, cap_end=True)

        strap = [
            xform((-0.079, 0.005, 0.156)),
            xform((-0.075, 0.032, 0.098)),
            xform((-0.047, 0.064, 0.036)),
            xform((0.0,    0.072, 0.022)),
            xform((0.047,  0.064, 0.036)),
            xform((0.075,  0.032, 0.098)),
            xform((0.079,  0.005, 0.156)),
        ]
        cm.sweep(strap, [(0.0038, 0.0018)] * len(strap), 'Crew Strap Leather', n=6)

    elif headgear in ('rn_flat', 'km_flat'):
        n = 22
        is_km = (headgear == 'km_flat')
        tilt = Euler((radians(-5.5), radians(4.0 if seed % 2 == 0 else -4.0), 0.0), 'XYZ').to_matrix()

        def cpt(x, y, z):
            return xform(Vector((0.0, 0.0, 0.188)) + tilt @ Vector((x, y, z - 0.188)))

        band_rings = []
        for z, rx, ry in [(0.172, 0.082, 0.099), (0.194, 0.085, 0.102), (0.203, 0.088, 0.105)]:
            band_rings.append([cpt(rx * sin(tau * i / n), -0.003 + ry * cos(tau * i / n), z) for i in range(n)])
        cm.loft(band_rings, 'Crew Cap Ribbon', True)

        crown_mat = 'Crew KM Colani Navy' if is_km else ('Crew Cap White' if seed % 3 != 0 else 'Crew RN Watch Serge')
        crown_rings = []
        crown_prof = [
            (0.202, 0.087, 0.104),
            (0.218, 0.114 if not is_km else 0.110, 0.126 if not is_km else 0.122),
            (0.233, 0.116 if not is_km else 0.112, 0.128 if not is_km else 0.124),
            (0.240, 0.100, 0.110),
            (0.243, 0.055, 0.062),
            (0.244, 0.012, 0.014),
        ]
        for z, rx, ry in crown_prof:
            crown_rings.append([cpt(rx * sin(tau * i / n), -0.003 + ry * cos(tau * i / n), z) for i in range(n)])
        cm.loft(crown_rings, crown_mat, True, cap_end=True)

        if is_km:
            cm.ellipsoid(cpt(0.0, 0.106, 0.193), 0.009, 0.0035, 0.009, 'Crew Brass', n=8, segs=4, rot=rot)
            for s in (-1, 1):
                rib = [
                    cpt(s * 0.016, -0.102, 0.180),
                    xform((s * 0.024, -0.108, 0.135)),
                    xform((s * 0.032, -0.105, 0.082)),
                    xform((s * 0.038 + 0.008 * s, -0.102, 0.032)),
                ]
                cm.sweep(rib, [(0.0095, 0.0014)] * len(rib), 'Crew Cap Ribbon', n=6)
        else:
            cm.ellipsoid(cpt(-0.085, 0.010, 0.186), 0.004, 0.014, 0.008, 'Crew Cap Ribbon', n=8, segs=4, rot=rot)

    else:  # 'rn_officer' or 'km_officer'
        n = 24
        is_km = (headgear == 'km_officer')
        tilt = Euler((radians(-4.5), radians(2.5), 0.0), 'XYZ').to_matrix()

        def opt(x, y, z):
            return xform(Vector((0.0, 0.0, 0.188)) + tilt @ Vector((x, y, z - 0.188)))

        band = []
        for z, rx, ry in [(0.172, 0.082, 0.099), (0.205, 0.085, 0.102)]:
            band.append([opt(rx * sin(tau * i / n), -0.002 + ry * cos(tau * i / n), z) for i in range(n)])
        cm.loft(band, 'Crew Cap Ribbon', True)

        cm.ellipsoid(opt(0.0, 0.105, 0.203), 0.014, 0.005, 0.013, 'Crew Brass', n=10, segs=5, rot=rot)
        cord = [opt(0.086 * sin(a), -0.001 + 0.104 * cos(a), 0.179) for a in (-1.3, -0.8, -0.35, 0.0, 0.35, 0.8, 1.3)]
        cm.sweep(cord, [0.0028] * len(cord), 'Crew Brass' if is_km else 'Crew Cap Visor', n=6)

        crown_mat = 'Crew Cap White'
        crown = []
        prof = [
            (0.204, 0.085, 0.102, 0.000),
            (0.228, 0.106, 0.122, 0.016 if is_km else 0.004),
            (0.248, 0.112, 0.128, 0.024 if is_km else 0.006),
            (0.256, 0.096, 0.112, 0.018 if is_km else 0.004),
            (0.260, 0.052, 0.062, 0.008 if is_km else 0.002),
            (0.261, 0.012, 0.014, 0.000),
        ]
        for z, rx, ry, lift in prof:
            ring = []
            for i in range(n):
                a = tau * i / n
                sa, ca = sin(a), cos(a)
                saddle = lift * (max(0.0, ca) ** 1.3 - 0.25 * (sa ** 2))
                ring.append(opt(rx * sa, -0.001 + ry * ca, z + saddle))
            crown.append(ring)
        cm.loft(crown, crown_mat, True, cap_end=True)

        visor_rows = []
        for k in range(5):
            v = k / 4.0
            row = []
            for j in range(13):
                a = -1.18 + 2.36 * j / 12.0
                sa, ca = sin(a), cos(a)
                ext = 0.056 * (max(0.0, ca) ** 1.25)
                row.append(opt((0.084 + 0.006 * v) * sa,
                               -0.001 + (0.099 + ext * v) * ca,
                               0.175 - 0.022 * v * (0.4 + 0.6 * max(0.0, ca)) - 0.004 * (1.0 - ca)))
            visor_rows.append(row)
        thick = Vector((0.0, 0.0, -0.0038))
        top_v = [p for r in visor_rows for p in r]
        bot_v = [p + rot @ thick for p in top_v]
        q_top = [(r * 13 + j, r * 13 + j + 1, (r + 1) * 13 + j + 1, (r + 1) * 13 + j)
                 for r in range(4) for j in range(12)]
        cm.add_quads(top_v, q_top, 'Crew Cap Visor', True)
        cm.add_quads(bot_v, [q[::-1] for q in q_top], 'Crew Cap Visor', True)
        cm.sweep(visor_rows[-1], [0.0024] * 13, 'Crew Cap Visor', n=6)


def _sculpt_leg_and_boot(cm, hip_pt, knee_pt, ankle_pt, foot_yaw, trouser_mat, seed):
    """Continuous curved trouser leg (tucked cleanly inside coat skirt) + contoured leather sea boot."""
    hp, kp, ap = Vector(hip_pt), Vector(knee_pt), Vector(ankle_pt)

    pts = [
        hp,
        hp.lerp(kp, 0.25),
        hp.lerp(kp, 0.58),
        hp.lerp(kp, 0.85),
        kp,
        kp.lerp(ap, 0.16),
        kp.lerp(ap, 0.48),
        kp.lerp(ap, 0.78),
        kp.lerp(ap, 0.94),
        ap + Vector((0, 0, -0.015)),
    ]
    # Keep upper thigh slightly trimmer so it never clips through the flared coat skirt
    radii = [
        (0.078, 0.082),
        (0.082, 0.086),
        (0.080, 0.084),
        (0.076, 0.079),
        (0.074, 0.078),
        (0.073, 0.077),
        (0.070, 0.074),
        (0.067, 0.071),
        (0.069, 0.072),
        (0.061, 0.064),
    ]
    cm.sweep(pts, radii, trouser_mat, n=14, fold_amp=0.042, fold_seed=seed,
             cap_start=True, cap_end=True, up_hint=Vector((0, 1, 0)))

    rot = Euler((0.0, 0.0, radians(foot_yaw)), 'XYZ').to_matrix()
    base = Vector((ap.x, ap.y, 0.0))

    def bpt(lx, ly, lz):
        return base + rot @ Vector((lx, ly, lz))

    n = 14
    boot_prof = [
        (0.000, 0.051, 0.176, 0.075),
        (0.022, 0.054, 0.182, 0.077),
        (0.036, 0.051, 0.173, 0.073),
        (0.062, 0.049, 0.144, 0.069),
        (0.090, 0.046, 0.086, 0.065),
        (0.125, 0.046, 0.057, 0.057),
        (0.175, 0.048, 0.054, 0.054),
    ]
    rings = []
    for lz, wx, fy, by in boot_prof:
        ring = []
        for i in range(n):
            a = tau * i / n
            sa, ca = sin(a), cos(a)
            w = wx * (1.02 if ca > 0 else 0.86)
            ly = fy * ca if ca >= 0 else by * ca
            ring.append(bpt(w * sa, ly, lz))
        rings.append(ring)
    cm.loft(rings[:2], 'Crew Cap Visor', False, cap_start=True)
    cm.loft(rings[1:], 'Crew Boot Leather', True, cap_end=True)


def _sculpt_torso_and_coat(cm, hip_shift, torso_yaw, torso_lean, coat_style, coat_mat,
                           has_lifevest, british, seed):
    """Build layered WWII North Atlantic naval coat with smooth sloping shoulders, real 3D collar/scarf & lapels."""
    rot_t = Euler((radians(torso_lean), 0.0, radians(torso_yaw)), 'XYZ').to_matrix()
    pivot = Vector((hip_shift, 0.0, 0.90))

    def tpt(lx, ly, lz):
        p = Vector((lx, ly, lz)) - Vector((0.0, 0.0, 0.90))
        return pivot + rot_t @ p

    is_long = coat_style in ('duffle', 'officer')
    z_hem = 0.63 if is_long else 0.72
    bulk = 1.07 if coat_style == 'duffle' else (1.03 if coat_style == 'officer' else 1.00)

    # Smooth anatomical torso + sloping trapezius (collar base sits cleanly at z=1.485)
    prof = [
        (z_hem,        0.236 * bulk, 0.166 * bulk, 0.164 * bulk,  0.004),  # flared coat hem
        (z_hem + 0.10, 0.218 * bulk, 0.152 * bulk, 0.152 * bulk,  0.003),  # upper thigh skirt
        (0.90,         0.198 * bulk, 0.140 * bulk, 0.140 * bulk,  0.002),  # hip
        (1.05,         0.172 * bulk, 0.128 * bulk, 0.122 * bulk,  0.004),  # natural waist
        (1.18,         0.194 * bulk, 0.138 * bulk, 0.130 * bulk,  0.006),  # lower ribcage
        (1.30,         0.218 * bulk, 0.146 * bulk, 0.134 * bulk,  0.006),  # broad chest
        (1.385,        0.220 * bulk, 0.130 * bulk, 0.124 * bulk,  0.002),  # upper chest / deltoid root
        (1.440,        0.168 * bulk, 0.102 * bulk, 0.102 * bulk, -0.002),  # smooth sloping trapezius
        (1.482,        0.098,        0.082,        0.082,        -0.005),  # neck/collar root
        (1.498,        0.072,        0.068,        0.068,        -0.006),  # inner throat taper
    ]

    def sample_torso(z_val):
        if z_val <= prof[0][0]:
            return prof[0][1:]
        if z_val >= prof[-1][0]:
            return prof[-1][1:]
        for k in range(len(prof) - 1):
            z0, z1 = prof[k][0], prof[k + 1][0]
            if z0 <= z_val <= z1:
                u = (z_val - z0) / (z1 - z0)
                return tuple(prof[k][j] * (1.0 - u) + prof[k + 1][j] * u for j in range(1, 5))
        return prof[-1][1:]

    def surface_pt(z_val, angle_rad, offset=0.0):
        wx, yf, yb, cy = sample_torso(z_val)
        sa, ca = sin(angle_rad), cos(angle_rad)
        ry = yf if ca >= 0 else yb
        return tpt((wx + offset) * sa, cy + (ry + offset) * ca, z_val)

    n = 26
    rings = []
    # Inner hem lip overhanging trousers
    wx0, yf0, yb0, cy0 = prof[0][1:]
    rings.append([tpt((wx0 - 0.020) * sin(tau * i / n),
                      cy0 + ((yf0 if cos(tau * i / n) >= 0 else yb0) - 0.020) * cos(tau * i / n),
                      z_hem + 0.035) for i in range(n)])
    for j, (z, wx, yf, yb, cy) in enumerate(prof):
        ring = []
        for i in range(n):
            a = tau * i / n
            sa, ca = sin(a), cos(a)
            ry = yf if ca >= 0 else yb
            drape = 1.0
            if j < 5:
                drape += 0.028 * (sin(4.0 * a + seed) + 0.45 * cos(6.0 * a - j * 0.55 + seed))
            # Subtle vertical coat front overlap line on lower skirt
            split = 0.005 * exp(-((a - 0.14) / 0.16) ** 2) if (ca > 0.7 and j < 6) else 0.0
            ring.append(tpt(wx * drape * sa, cy + (ry * drape + split) * ca, z))
        rings.append(ring)
    cm.loft(rings, coat_mat, True, cap_start=False, cap_end=True)

    # Coat-specific historical tailoring
    if coat_style == 'duffle':
        # 1. Draped hood across upper back
        hood_rings = []
        for t in (0.0, 0.25, 0.55, 0.82, 1.0):
            z_h = 1.485 - 0.21 * t
            w_h = 0.100 + 0.044 * sin(pi * t) - 0.042 * t
            d_h = 0.034 + 0.030 * sin(pi * t)
            _, _, yb_h, cy_h = sample_torso(z_h)
            base_y = cy_h - yb_h - 0.008
            ring = [tpt(w_h * cos(tau * i / 12),
                        base_y - d_h * (0.45 + 0.55 * max(0.0, sin(tau * i / 12))),
                        z_h + 0.014 * sin(tau * i / 12)) for i in range(12)]
            hood_rings.append(ring)
        cm.loft(hood_rings, coat_mat, True, cap_start=True, cap_end=True)

        # 2. Raised duffle throat collar ring (seamless closed loop, tall vertically & snug radially!)
        c_pts = [surface_pt(1.482, tau * i / 18, 0.010) for i in range(18)]
        cm.sweep(c_pts, [(0.022, 0.011)] * 18, coat_mat, n=8, up_hint=Vector((0, 0, 1)), closed_loop=True)

        # 3. Four wooden toggles + hemp rope loops down front placket
        for tz in (1.35, 1.24, 1.13, 1.02):
            p_l = surface_pt(tz, -0.22, 0.010)
            p_r = surface_pt(tz, 0.22, 0.010)
            p_c = surface_pt(tz, 0.0, 0.014)
            cm.sweep([p_l, p_c, p_r], [0.0042, 0.0042, 0.0042], 'Crew Webbing', n=6)
            tog_a = surface_pt(tz, -0.09, 0.019)
            tog_b = surface_pt(tz, 0.11, 0.019)
            cm.sweep([tog_a, tog_b], [0.0068, 0.0086], 'Crew Wood Toggle', n=7, cap_start=True, cap_end=True)

        # 4. Hip patch pockets
        for s in (-1, 1):
            pk_c = surface_pt(0.84, s * 0.58, 0.012)
            pk_rot = rot_t @ Euler((0.0, 0.0, -s * 0.55), 'XYZ').to_matrix()
            cm.box_part(pk_c, 0.125, 0.022, 0.145, coat_mat, rot=pk_rot, bevel=0.18)

    else:
        # Peacoat / Colani / Officer Bridge Greatcoat:
        # 1. Thick 3D folded storm collar wrapping cleanly around back & sides of neck (tall vertically, snug radially!)
        col_pts = [surface_pt(1.490, 0.42 + (tau - 0.84) * j / 14.0, 0.011) for j in range(15)]
        cm.sweep(col_pts, [(0.032, 0.012)] * len(col_pts), coat_mat, n=8,
                 cap_start=True, cap_end=True, up_hint=Vector((0, 0, 1)))

        # 2. Solid 3D woolen watch scarf wrapped seamlessly around neck + tucked V-bib
        if coat_style == 'officer' or seed % 2 == 0:
            neck_wrap = [tpt(0.068 * sin(tau * i / 20), -0.005 + 0.070 * cos(tau * i / 20), 1.496)
                         for i in range(20)]
            cm.sweep(neck_wrap, [(0.022, 0.015)] * 20, 'Crew Scarf White', n=8,
                     up_hint=Vector((0, 0, 1)), closed_loop=True)
            if not has_lifevest:
                bib_pts = [
                    surface_pt(1.482, 0.0, 0.013),
                    surface_pt(1.425, 0.0, 0.015),
                    surface_pt(1.360, 0.0, 0.013),
                    surface_pt(1.305, 0.0, 0.008),
                ]
                cm.sweep(bib_pts, [(0.011, 0.042), (0.012, 0.036), (0.010, 0.026), (0.007, 0.014)],
                         'Crew Scarf White', n=8, cap_start=True, cap_end=True, up_hint=Vector((0, 1, 0)))

        # 3. Solid 3D folded double-breasted coat lapels (omitted under lifejacket so zero clipping!)
        if not has_lifevest:
            for s in (-1, 1):
                lap_pts = [
                    surface_pt(1.472, s * 0.34, 0.017),
                    surface_pt(1.410, s * 0.38, 0.018),
                    surface_pt(1.345, s * 0.30, 0.016),
                    surface_pt(1.275, s * 0.16, 0.014),
                    surface_pt(1.225, s * 0.06, 0.010),
                ]
                cm.sweep(lap_pts, [(0.009, 0.032), (0.010, 0.042), (0.009, 0.038), (0.008, 0.026), (0.006, 0.014)],
                         coat_mat, n=8, cap_start=True, cap_end=True, up_hint=Vector((0, 1, 0)))

        # 4. Double row of dull gilt/brass naval anchor buttons
        if not has_lifevest:
            for bz in (1.25, 1.15, 1.05, 0.95):
                for s in (-1, 1):
                    bp = surface_pt(bz, s * 0.27, 0.010)
                    cm.ellipsoid(bp, 0.0085, 0.0042, 0.0085, 'Crew Brass', n=8, segs=4, rot=rot_t)

        # 5. Seamless snug waist belt (tall vertically 0.022, snug radially 0.008!)
        if coat_style == 'officer' or not has_lifevest:
            belt_pts = [surface_pt(1.035, tau * i / 24, 0.006) for i in range(24)]
            cm.sweep(belt_pts, [(0.023, 0.008)] * 24,
                     coat_mat if coat_style == 'officer' else 'Crew Boot Leather', n=8,
                     up_hint=Vector((0, 0, 1)), closed_loop=True)
            cm.box_part(surface_pt(1.035, 0.0, 0.013), 0.046, 0.010, 0.048, 'Crew Brass', rot=rot_t)

    # 6. Tailored quilted WWII North Atlantic kapok/cork lifejacket vest
    if has_lifevest:
        vest_mat = 'Crew RN Lifevest' if british else 'Crew KM Lifevest'
        v_rings = []
        for vz, voff in [(1.03, 0.018), (1.07, 0.032), (1.16, 0.034), (1.26, 0.034), (1.35, 0.028), (1.40, 0.015)]:
            ring = []
            for i in range(24):
                a = tau * i / 24
                sa, ca = sin(a), cos(a)
                side_cut = max(0.0, (abs(sa) - 0.68) / 0.32)
                front_split = max(0.0, (0.16 - abs(sa)) / 0.16) if ca > 0.2 else 0.0
                pad = voff * (1.0 - 0.75 * side_cut) * (1.0 - 0.60 * front_split)
                quilt = 0.004 * sin((vz - 1.03) * pi / 0.095)
                ring.append(surface_pt(vz, a, max(0.008, pad + quilt)))
            v_rings.append(ring)
        cm.loft(v_rings, vest_mat, True, cap_start=False, cap_end=False)

        for s in (-1, 1):
            sh_strap = [
                surface_pt(1.36, s * 0.42, 0.026),
                tpt(s * 0.118, 0.048, 1.462),
                tpt(s * 0.115, -0.048, 1.460),
                surface_pt(1.35, pi - s * 0.38, 0.026),
            ]
            cm.sweep(sh_strap, [(0.022, 0.012)] * len(sh_strap), vest_mat, n=8, cap_start=True, cap_end=True)
        # Wide stitched webbing waist & chest straps (tall vertically, snug radially!)
        for tz, toff in ((1.045, 0.026), (1.22, 0.036)):
            tie = [surface_pt(tz, tau * i / 24, toff if abs(cos(tau * i / 24)) > 0.30 else 0.013) for i in range(24)]
            cm.sweep(tie, [(0.016, 0.006)] * 24, 'Crew Webbing', n=6,
                     up_hint=Vector((0, 0, 1)), closed_loop=True)
        cm.box_part(surface_pt(1.045, 0.0, 0.030), 0.038, 0.010, 0.036, 'Crew Brass', rot=rot_t)

    return tpt, rot_t, surface_pt


def _sculpt_arm_and_hand(cm, shoulder_in, shoulder_out, elbow, wrist, hand_dir, palm_normal,
                         side, coat_mat, hand_mat, grip_mode, seed):
    """Smoothly blended deltoid shoulder -> curved coat sleeve -> cuff + closely-grouped sculpted hand."""
    s_in = Vector(shoulder_in)
    s_out = Vector(shoulder_out)
    el = Vector(elbow)
    wr = Vector(wrist)
    cuff = el.lerp(wr, 0.95)

    # Smooth rounded deltoid cap bridging trapezius slope into sleeve (eliminates square shelf!)
    sh_rot = Euler((0.0, radians(side * 22.0), 0.0), 'XYZ').to_matrix()
    cm.ellipsoid(s_in.lerp(s_out, 0.65) + Vector((0, 0, -0.006)), 0.072, 0.075, 0.072, coat_mat, n=12, segs=7, rot=sh_rot)

    # Rounded deltoid bridge nestled inside torso shoulder slope
    upper_mid = s_out.lerp(el, 0.24)
    arm_pts = [
        s_in,
        s_out + Vector((0, 0, -0.012)),
        upper_mid,
        s_out.lerp(el, 0.62),
        el,
        el.lerp(cuff, 0.28),
        el.lerp(cuff, 0.65),
        cuff,
        cuff.lerp(el, 0.09),
    ]
    arm_r = [
        (0.056, 0.062),  # tucked cleanly inside upper chest
        (0.068, 0.072),  # smooth rounded deltoid
        (0.068, 0.071),  # upper arm
        (0.062, 0.065),
        (0.060, 0.064),  # bent elbow fullness
        (0.058, 0.061),
        (0.054, 0.056),
        (0.056, 0.058),  # coat cuff edge
        (0.042, 0.043),  # recessed inner rim
    ]
    cm.sweep(arm_pts, arm_r, coat_mat, n=12, fold_amp=0.046, fold_seed=seed + side * 1.3,
             cap_start=True, cap_end=True, up_hint=Vector((0, 0, 1)))

    # Sculpted anatomical hand with naturally touching fingers
    fwd = Vector(hand_dir).normalized()
    p_nrm = Vector(palm_normal)
    p_nrm = p_nrm - fwd * p_nrm.dot(fwd)
    if p_nrm.length < 1e-4:
        p_nrm = fwd.cross(Vector((0, 0, 1)))
    p_nrm.normalize()
    across = fwd.cross(p_nrm).normalized()
    if across.dot(Vector((side, 0, 0))) < 0 and grip_mode == 'rest':
        across = -across

    palm_pts = [
        wr - fwd * 0.044,
        wr - fwd * 0.012,
        wr + fwd * 0.028,
        wr + fwd * 0.058,
        wr + fwd * 0.075,
    ]
    palm_radii = [
        (0.025, 0.021),
        (0.028, 0.020),
        (0.036, 0.018),
        (0.037, 0.016),
        (0.033, 0.013),
    ]
    palm_rings = []
    for pt, (rw, rt) in zip(palm_pts, palm_radii):
        palm_rings.append([pt + across * (rw * cos(tau * i / 10)) + p_nrm * (rt * sin(tau * i / 10))
                           for i in range(10)])
    cm.loft(palm_rings, hand_mat, True, cap_start=True, cap_end=True)

    # Closely-grouped fingers (no wide fork gaps!)
    knuckle_base = wr + fwd * 0.072
    for f_idx, (f_off, f_len, f_rad) in enumerate([
        (-0.0225, 0.066, 0.0084),
        (-0.0075, 0.072, 0.0087),
        (0.0075,  0.067, 0.0082),
        (0.0215,  0.055, 0.0072),
    ]):
        root = knuckle_base + across * f_off
        if grip_mode == 'point':
            if f_idx == 0:
                f_pts = [root, root + fwd * (f_len * 0.52), root + fwd * f_len]
            else:
                f_pts = [root, root + fwd * 0.024 + p_nrm * 0.018, root + fwd * 0.012 + p_nrm * 0.036]
        elif grip_mode == 'grip_bino':
            f_pts = [
                root,
                root + fwd * (f_len * 0.42) + p_nrm * 0.015,
                root + fwd * (f_len * 0.58) + p_nrm * 0.042,
                root + fwd * (f_len * 0.44) + p_nrm * 0.060,
            ]
        elif grip_mode == 'fold':
            f_pts = [root, root + fwd * (f_len * 0.48) + p_nrm * 0.012, root + fwd * (f_len * 0.82) + p_nrm * 0.030]
        else:
            f_pts = [root, root + fwd * (f_len * 0.50) + p_nrm * 0.012, root + fwd * (f_len * 0.80) + p_nrm * 0.030]
        f_rads = [f_rad * (1.0 - 0.26 * k / (len(f_pts) - 1)) for k in range(len(f_pts))]
        cm.sweep(f_pts, f_rads, hand_mat, n=6, cap_start=True, cap_end=True)

    # Opposable thumb
    t_root = wr + fwd * 0.028 - across * 0.030 + p_nrm * 0.007
    if grip_mode == 'grip_bino':
        t_pts = [t_root, t_root + fwd * 0.025 - across * 0.010 + p_nrm * 0.018,
                 t_root + fwd * 0.044 + across * 0.005 + p_nrm * 0.033]
    elif grip_mode == 'point':
        t_pts = [t_root, t_root + fwd * 0.026 + p_nrm * 0.016, t_root + fwd * 0.042 + across * 0.018 + p_nrm * 0.025]
    else:
        t_pts = [t_root, t_root + fwd * 0.026 - across * 0.006 + p_nrm * 0.012,
                 t_root + fwd * 0.048 + p_nrm * 0.022]
    cm.sweep(t_pts, [0.0102, 0.0090, 0.0072], hand_mat, n=6, cap_start=True, cap_end=True)


def _sculpt_binoculars(cm, head_xform, rot_h, mode='eyes', tpt=None, surface_pt=None):
    """Detailed WWII 7x50 naval binoculars (held at eyes or slung cleanly outside coat chest)."""
    if mode == 'eyes':
        for s in (-1, 1):
            bx = s * 0.034
            pts = [
                head_xform((bx, 0.098, 0.130)),
                head_xform((bx, 0.114, 0.130)),
                head_xform((bx * 1.55, 0.128, 0.128)),
                head_xform((bx * 1.65, 0.174, 0.128)),
                head_xform((bx * 1.58, 0.232, 0.128)),
                head_xform((bx * 1.58, 0.244, 0.128)),
            ]
            rads = [0.014, 0.016, 0.026, 0.029, 0.033, 0.031]
            cm.sweep(pts, rads, 'Crew Optic Body', n=12, cap_start=True, cap_end=True)
            g_a = head_xform((bx * 1.58, 0.238, 0.128))
            g_b = head_xform((bx * 1.58, 0.242, 0.128))
            cm.sweep([g_a, g_b], [0.025, 0.025], 'Crew Optic Glass', n=12, cap_start=False, cap_end=True)

        cm.sweep([head_xform((-0.050, 0.152, 0.128)), head_xform((0.050, 0.152, 0.128))],
                 [0.010, 0.010], 'Crew Optic Body', n=8, cap_start=True, cap_end=True)
        cm.ellipsoid(head_xform((0.0, 0.132, 0.132)), 0.012, 0.014, 0.012, 'Crew Optic Body', n=8, segs=4, rot=rot_h)

        strap_l = [
            head_xform((-0.076, 0.152, 0.116)),
            head_xform((-0.088, 0.082, 0.048)),
            head_xform((-0.084, 0.005, 0.015)),
            head_xform((-0.060, -0.072, 0.020)),
            head_xform((0.0,    -0.088, 0.024)),
            head_xform((0.060,  -0.072, 0.020)),
            head_xform((0.084,  0.005, 0.015)),
            head_xform((0.088,  0.082, 0.048)),
            head_xform((0.076,  0.152, 0.116)),
        ]
        cm.sweep(strap_l, [(0.0045, 0.0018)] * len(strap_l), 'Crew Strap Leather', n=6)
    else:
        # Slung cleanly outside the coat chest & lapels (ZERO chest clipping!)
        for s in (-1, 1):
            p0 = surface_pt(1.245, s * 0.24, 0.036)
            p1 = surface_pt(1.155, s * 0.26, 0.038)
            cm.sweep([p0, p1], [0.021, 0.028], 'Crew Optic Body', n=10, cap_start=True, cap_end=True)
        cm.sweep([surface_pt(1.215, -0.24, 0.036), surface_pt(1.215, 0.24, 0.036)],
                 [0.009, 0.009], 'Crew Optic Body', n=8)
        # Strap follows torso surface_pt at generous +0.026..0.034 clearance around collar
        strap = [
            surface_pt(1.240, -0.32, 0.034),
            surface_pt(1.335, -0.38, 0.032),
            surface_pt(1.425, -0.45, 0.030),
            surface_pt(1.488, -0.78, 0.028),
            surface_pt(1.495, -2.20, 0.026),
            surface_pt(1.495,  pi,   0.026),
            surface_pt(1.495,  2.20, 0.026),
            surface_pt(1.488,  0.78, 0.028),
            surface_pt(1.425,  0.45, 0.030),
            surface_pt(1.335,  0.38, 0.032),
            surface_pt(1.240,  0.32, 0.034),
        ]
        cm.sweep(strap, [(0.0042, 0.0018)] * len(strap), 'Crew Strap Leather', n=6)


# ---------------------------------------------------------------------------
# Role & uniform orchestration for 12 crew stations per ship
# ---------------------------------------------------------------------------

def _station_profile(index, pose, british):
    """Return historically authentic WWII North Atlantic wardrobe & complexion per station."""
    skins = ('Crew Skin Fair', 'Crew Skin Ruddy', 'Crew Skin Warm')
    hairs = ('Crew Hair Dark', 'Crew Hair Brown', 'Crew Hair Sandy', 'Crew Hair Grey')
    skin = skins[index % 3]
    hair = hairs[3] if index in (1, 6) else hairs[index % 3]

    if british:
        if index == 0:
            return dict(coat='peacoat', mat='Crew RN Watch Serge', lifevest=True,
                        headgear='brodie', gloved=True, skin=skin, hair=hair, chest_bino=False)
        if index == 1:
            return dict(coat='officer', mat='Crew RN Watch Serge', lifevest=False,
                        headgear='rn_officer', gloved=False, skin=skin, hair='Crew Hair Grey', chest_bino=True)
        if index == 2:
            return dict(coat='duffle', mat='Crew RN Duffle Camel', lifevest=False,
                        headgear='rn_flat', gloved=True, skin=skin, hair=hair, chest_bino=False)
        if pose == 'look':
            return dict(coat='duffle' if index % 2 else 'peacoat',
                        mat='Crew RN Duffle Camel' if index % 2 else 'Crew RN Duffle Navy',
                        lifevest=(index % 2 == 0), headgear='brodie', gloved=True,
                        skin=skin, hair=hair, chest_bino=False)
        if pose == 'talk':
            is_off = (index == 6)
            return dict(coat='officer' if is_off else 'duffle',
                        mat='Crew RN Watch Serge' if is_off else 'Crew RN Duffle Camel',
                        lifevest=False, headgear='rn_officer' if is_off else 'rn_flat',
                        gloved=not is_off, skin=skin, hair=hair, chest_bino=is_off)
        return dict(coat='duffle' if index % 2 == 0 else 'peacoat',
                    mat='Crew RN Duffle Camel' if index % 2 == 0 else 'Crew RN Duffle Navy',
                    lifevest=(index == 8), headgear='brodie' if index == 8 else 'rn_flat',
                    gloved=True, skin=skin, hair=hair, chest_bino=False)
    else:
        if index == 0:
            return dict(coat='peacoat', mat='Crew KM Colani Navy', lifevest=True,
                        headgear='m35', gloved=True, skin=skin, hair=hair, chest_bino=False)
        if index == 1:
            return dict(coat='officer', mat='Crew KM Leather Coat', lifevest=False,
                        headgear='km_officer', gloved=False, skin=skin, hair='Crew Hair Grey', chest_bino=True)
        if index == 2:
            return dict(coat='peacoat', mat='Crew KM Colani Navy', lifevest=False,
                        headgear='km_flat', gloved=True, skin=skin, hair=hair, chest_bino=False)
        if pose == 'look':
            return dict(coat='peacoat',
                        mat='Crew KM Oilskin Grey' if index % 2 else 'Crew KM Colani Navy',
                        lifevest=True, headgear='m35', gloved=True,
                        skin=skin, hair=hair, chest_bino=False)
        if pose == 'talk':
            is_off = (index == 6)
            return dict(coat='officer' if is_off else 'peacoat',
                        mat='Crew KM Leather Coat' if is_off else 'Crew KM Colani Navy',
                        lifevest=False, headgear='km_officer' if is_off else 'km_flat',
                        gloved=not is_off, skin=skin, hair=hair, chest_bino=is_off)
        return dict(coat='peacoat',
                    mat='Crew KM Oilskin Grey' if index == 8 else 'Crew KM Colani Navy',
                    lifevest=(index == 8), headgear='m35' if index == 8 else 'km_flat',
                    gloved=True, skin=skin, hair=hair, chest_bino=False)


def figure(cm, x, y, deck, angle, pose, british, scale, index=0):
    """Sculpt one complete ~1.76m WWII naval crew figure and place it into ship Blender space."""
    start = len(cm.vertices)
    prof = _station_profile(index, pose, british)
    coat_mat = prof['mat']
    hand_mat = 'Crew Glove Leather' if prof['gloved'] else prof['skin']
    mirror = 1 if (index % 2 == 0) else -1

    if pose == 'look':
        hip_shift = 0.015 * mirror
        torso_yaw = 4.0 * mirror
        torso_lean = 4.5
        stance_w = 0.160
        foot_fore = (0.040 * mirror, -0.036 * mirror)
    elif pose == 'talk':
        hip_shift = -0.020
        torso_yaw = -7.0
        torso_lean = 1.5
        stance_w = 0.140
        foot_fore = (0.048, -0.032)
    else:  # 'fold'
        hip_shift = 0.018 * mirror
        torso_yaw = 8.0 * mirror
        torso_lean = -1.5
        stance_w = 0.146
        foot_fore = (-0.032 * mirror, 0.044 * mirror)

    # 1. Legs & sea boots
    for k, s in enumerate((-1, 1)):
        fy = foot_fore[k]
        ankle = (s * stance_w + hip_shift * 0.25, fy, 0.135)
        knee = (s * (stance_w * 0.85) + hip_shift * 0.55, fy + 0.028, 0.495)
        hip = (s * 0.090 + hip_shift, -0.006, 0.900)
        foot_yaw = -s * (14.0 + (index % 3) * 3.0)
        _sculpt_leg_and_boot(cm, hip, knee, ankle, foot_yaw, 'Crew Navy Trousers', index * 3.1 + s)

    # 2. Layered torso & naval coat
    tpt, rot_t, surface_pt = _sculpt_torso_and_coat(
        cm, hip_shift, torso_yaw, torso_lean,
        prof['coat'], coat_mat, prof['lifevest'], british, index
    )

    # 3. Sculpted craniofacial head & historically authentic headgear
    head_origin = tpt(0.0, 0.004, 1.495)
    if pose == 'look':
        h_yaw, h_pitch, h_roll = 0.0, -3.0, 0.0
    elif pose == 'talk':
        h_yaw, h_pitch, h_roll = 6.0, 2.0, -2.5
    else:
        h_yaw, h_pitch, h_roll = -10.0 * mirror, -2.0, 2.0 * mirror
    head_xform = _sculpt_head(
        cm, head_origin, torso_yaw + h_yaw, torso_lean + h_pitch, h_roll,
        prof['skin'], prof['hair'], prof['headgear'], british, index
    )
    rot_h = Euler((radians(torso_lean + h_pitch), radians(h_roll), radians(torso_yaw + h_yaw)), 'XYZ').to_matrix()

    # 4. Binoculars
    if pose == 'look':
        _sculpt_binoculars(cm, head_xform, rot_h, mode='eyes')
    elif prof['chest_bino']:
        _sculpt_binoculars(cm, head_xform, rot_h, mode='chest', tpt=tpt, surface_pt=surface_pt)

    # 5. Articulated coat sleeves & sculpted hands (shoulders nestled smoothly into trapezius slope!)
    for s in (-1, 1):
        sh_in = tpt(s * 0.140, -0.006, 1.355)
        sh_out = tpt(s * 0.198, -0.004, 1.358)

        if pose == 'look':
            el = tpt(s * 0.298, 0.155, 1.242)
            wr = head_xform((s * 0.095, 0.152, 0.090))
            h_dir = (head_xform((s * 0.068, 0.172, 0.132)) - wr).normalized()
            p_nrm = Vector((-s * 0.85, -0.35, 0.25)).normalized()
            g_mode = 'grip_bino'
        elif pose == 'talk':
            if s == 1:
                el = tpt(0.268, 0.095, 1.150)
                wr = tpt(0.195, 0.342, 1.262)
                h_dir = Vector((-0.18, 0.94, 0.28)).normalized()
                p_nrm = Vector((-0.90, -0.20, 0.35)).normalized()
                g_mode = 'point'
            else:
                el = tpt(-0.264, 0.025, 1.132)
                wr = tpt(-0.135, 0.200, 1.150) if prof['chest_bino'] else tpt(-0.215, 0.125, 0.995)
                h_dir = Vector((0.72, 0.55, 0.35)).normalized() if prof['chest_bino'] else Vector((0.25, 0.50, -0.82)).normalized()
                p_nrm = Vector((0.35, -0.85, 0.25)).normalized()
                g_mode = 'rest'
        else:  # 'fold'
            if s == 1:
                el = tpt(0.258, 0.068, 1.118)
                wr = tpt(-0.112, 0.205, 1.176)
                h_dir = Vector((-0.95, -0.18, 0.14)).normalized()
                p_nrm = Vector((0.10, -0.95, -0.25)).normalized()
            else:
                el = tpt(-0.256, 0.062, 1.102)
                wr = tpt(0.102, 0.188, 1.112)
                h_dir = Vector((0.94, -0.16, 0.08)).normalized()
                p_nrm = Vector((-0.12, -0.96, 0.22)).normalized()
            g_mode = 'fold'

        _sculpt_arm_and_hand(
            cm, sh_in, sh_out, el, wr, h_dir, p_nrm,
            s, coat_mat, hand_mat, g_mode, index * 2.7
        )

    # Pure right-handed rotation (det = +1) into ship Blender space
    ca, sa = cos(angle), sin(angle)
    for i in range(start, len(cm.vertices)):
        lx, ly, lz = cm.vertices[i]
        bx = x + scale * (-ca * lx - sa * ly)
        by = -(y + scale * (-sa * lx + ca * ly))
        bz = deck + scale * lz
        cm.vertices[i] = (bx, by, bz)


def build_watch(id, collection, L, B, height):
    cm = _CrewMesh()
    group = [
        (.223, .394,  .95, 'look'), (.178, .385, -.85, 'talk'), (.220, .377,  2.7, 'fold'),
        (-.214, .38, -1.3, 'look'), (-.195, .365, .45, 'talk'), (.423, .064, 1.48, 'look'),
        (-.422, -.055, -.84, 'talk'), (-.409, -.068, 2.52, 'fold'), (.405, -.14, 1.1, 'fold'),
        (.249, -.354, 1.6, 'talk'), (.211, -.360, -1.5, 'fold'), (-.231, -.367, -2.0, 'look'),
    ]
    feet = []
    for i, (across, along, angle, pose) in enumerate(group):
        x, y = across * B, along * L
        deck = height(y)
        sc = 0.965 + 0.022 * (i % 4)
        figure(cm, x, y, deck, angle, pose, id in ('hood', 'wales'), sc, index=i)
        feet.extend((x, deck, y))
    ob = cm.finish('DeckWatch_' + id, collection)
    ob['feet'] = feet
    return ob
