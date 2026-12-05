"""Visible upper-deck details for the 1941 exhibition models, in metres."""
from math import cos, sin, pi, tau

def _rot(x, y, cx, cy, yaw):
    c, s = cos(yaw), sin(yaw)
    dx, dy = x - cx, y - cy
    return cx + c * dx - s * dy, cy + s * dx + c * dy

def ladder(g, x, y, z, height):
    for side in (-1, 1):
        g.rod((x + side * .27, y, z), (x + side * .27, y - .18, z + height), .045, 'Iron', 6)
    count = max(2, round(height / .38))
    for j in range(count):
        f = (j + .5) / count
        g.rod((x - .27, y - .18 * f, z + height * f), (x + .27, y - .18 * f, z + height * f), .038, 'Painted edge', 5)

def float_rack(g, x, y, z, span=3.6):
    # Oval Carley float, open centre and woven lattice.
    points = [(x + .64 * cos(tau * i / 18), y + span * .5 * sin(tau * i / 18), z) for i in range(19)]
    g.tube(points, .185, 'Flax webbing', 8, caps=False)
    for i in range(-3, 4):
        f = i / 4
        g.rod((x - .52 * (1 - f * f) ** .5, y + span * .44 * f, z - .035),
              (x + .52 * (1 - f * f) ** .5, y + span * .44 * f, z - .035), .038, 'Canvas', 5)
    for dx in [-.28, 0, .28]:
        g.rod((x + dx, y - span * .42, z - .04), (x + dx, y + span * .42, z - .04), .035, 'Canvas', 5)

def searchlight(g, x, y, z, side, hooded=False):
    g.ellipse(x, y, z, .48, .48, .66, 'Splinter shield', .92, 14)
    g.ellipse(x, y, z + .64, .54, .54, .09, 'Iron', 1.0, 14)
    for dy in [-.39, .39]:
        g.rod((x, y + dy, z + .66), (x, y + dy, z + 1.28), .10, 'Iron', 7)
    g.rod((x - .54 * side, y, z + 1.22), (x + .48 * side, y, z + 1.32), .52, 'Upperworks', 16)
    g.rod((x - .58 * side, y, z + 1.21), (x - .52 * side, y, z + 1.22), .44, 'Iron', 14)
    g.rod((x + .47 * side, y, z + 1.32), (x + .54 * side, y, z + 1.33), .46, 'Lamp silver', 16)
    for dz in (-.20, 0, .20):
        g.rod((x + .56 * side, y - .42, z + 1.33 + dz), (x + .56 * side, y + .42, z + 1.33 + dz), .024, 'Iron', 5)
    if hooded:
        # Hinged German roll-back protective searchlight weather hood.
        rings = []
        for k in range(5):
            ang = -pi * .25 + k * pi * .30
            r = .66
            ring = []
            for j in range(11):
                phi = -pi * .5 + j * pi / 10
                px = x - side * (.08 + r * cos(phi) * cos(ang))
                py = y + r * sin(phi)
                pz = z + 1.22 + r * cos(phi) * sin(ang)
                ring.append((px, py, pz))
            rings.append(ring)
        g.shell(rings, 'Splinter shield', True, caps=False, closed=False)

def antenna(g, x, y, z, width, height):
    # Rectangular Seetakt FuMO 23 / Type 284 dipole mattress radar array.
    for zz in [z, z + height * .5, z + height]:
        g.rod((x - width * .5, y, zz), (x + width * .5, y, zz), .056, 'Iron', 6)
    for i in range(11):
        xx = x + (i / 10 - .5) * width
        g.rod((xx, y, z), (xx, y, z + height), .038, 'Radar brass', 5)
    for zz in [z + height * .25, z + height * .75]:
        g.rod((x - width * .48, y + .11, zz), (x + width * .48, y + .11, zz), .030, 'Radar brass', 5)
    for side in [-1, 1]:
        g.rod((x + side * width * .24, y - .82, z + height * .28), (x + side * .45 * width, y, z + height * .56), .085, 'Splinter shield', 6)
        g.rod((x + side * width * .24, y - .82, z + height * .72), (x + side * .45 * width, y, z + height * .56), .068, 'Splinter shield', 6)

def bridge_wing(g, side, w, y, z):
    # Cantilevered bridge wing with splinter windbreak, pelorus, wing binoculars and knee brackets.
    x = side * w * .49
    g.block(x, y, z, 3.25, 5.2, .20, 'Corticine', .24)
    g.box(x, y + 2.52, z + .14, 2.55, .15, .94, 'Splinter shield')
    g.box(x + side * 1.48, y + .15, z + .14, .16, 3.35, .94, 'Splinter shield')
    # Wing flare coaming
    g.box(x, y + 2.60, z + 1.04, 2.62, .22, .10, 'Painted edge')
    for yy in [-1.32, 1.15]:
        g.rod((x - side * 1.75, y + yy, z - 1.18), (x + side * 1.28, y + yy, z - .06), .11, 'Upperworks', 6)
    # Gyro repeater / pelorus stand + wing binoculars
    g.ellipse(x + side * .42, y + .85, z + .18, .21, .21, .92, 'Iron', .9, 10)
    g.ellipse(x + side * .42, y + .85, z + 1.10, .25, .25, .12, 'Radar brass', .9, 10)
    for yy in [.68, 1.02]:
        g.rod((x - side * .12, y + yy, z + 1.06), (x + side * .32, y + yy, z + 1.14), .092, 'Gun steel', 8)
    g.rail([(x + side * 1.44, y - 1.52, z + .16), (x + side * .95, y - 2.40, z + .16), (x - side * .62, y - 2.40, z + .16)], .89)

def ventilator(g, x, y, z, radius):
    g.ellipse(x, y, z, radius * .68, radius * .68, .72, 'Splinter shield', .92, 14)
    g.ellipse(x, y, z + .66, radius, radius, .22, 'Upperworks', .72, 14)
    g.ellipse(x, y, z + .54, radius * .76, radius * .76, .08, 'Iron', 1.0, 14)

def cowl_vent(g, x, y, z, radius, facing=0):
    # Classic naval swan-neck cowl ventilator.
    g.ellipse(x, y, z, radius * .60, radius * .60, radius * 2.1, 'Splinter shield', .94, 12)
    c, s = cos(facing), sin(facing)
    h = z + radius * 2.1
    g.ellipsoid(x, y, h, radius * .76, radius * .76, radius * .74, 'Upperworks', 12)
    g.rod((x, y, h), (x + s * radius * 1.15, y + c * radius * 1.15, h + radius * .18), radius * .78, 'Upperworks', 12, radius * 1.05)
    g.rod((x + s * radius * 1.05, y + c * radius * 1.05, h + radius * .17),
          (x + s * radius * 1.18, y + c * radius * 1.18, h + radius * .19), radius * .86, 'Charcoal', 12)

def breakwater(g, y, z_fn, half_w, apex_dy=3.8, h=1.22):
    # V-shaped forecastle steel breakwater ahead of A turret.
    for side in (-1, 1):
        steps = 6
        pts_a, pts_b = [], []
        for i in range(steps + 1):
            t = i / steps
            px = side * half_w * t
            py = y + apex_dy * (1 - t)
            pz = z_fn(py) - .06
            # Slightly swept back upper edge
            pts_a.append((px, py, pz))
            pts_b.append((px, py - .28, pz + h * (1 - .14 * t)))
        g.shell([pts_a, pts_b], 'Splinter shield', False, caps=False, closed=False)
        # Back face thickness
        pts_c = [(px, py - .18, pz) for px, py, pz in pts_a]
        pts_d = [(px, py - .44, pz) for px, py, pz in pts_b]
        g.shell([pts_d, pts_c], 'Upperworks', False, caps=False, closed=False)
        g.shell([pts_b, pts_d], 'Painted edge', False, caps=False, closed=False)
        # Aft triangular gusset braces
        for k in (1, 3, 5):
            px, py, pz = pts_a[k]
            top_z = pts_b[k][2]
            g.quad([(px, py - .20, pz), (px, py - 1.05, pz), (px, py - .44, top_z - .08)], 'Splinter shield')

def rn_dct(g, x, y, z, size=2.3, radar=False):
    # Royal Navy Director Control Tower: boxy chamfered armored hood + protruding rangefinder arms.
    g.ellipse(x, y, z, size * .64, size * .64, 1.35, 'Splinter shield', .96, 16)
    g.box(x, y - .15, z + 1.32, size * 1.34, size * 1.48, 1.55, 'Upperworks', .95)
    g.box(x, y + size * .68, z + 2.22, size * .96, .16, .28, 'Glazing')
    g.box(x, y - .12, z + 2.86, size * 1.18, size * 1.24, .18, 'Splinter shield', .92)
    # Armored rangefinder crossbar protruding on both flanks
    g.rod((x - size * 1.48, y - .18, z + 2.28), (x + size * 1.48, y - .18, z + 2.28), .36, 'Upperworks', 12)
    for s in (-1, 1):
        g.box(x + s * size * 1.42, y - .18, z + 1.94, .68, .92, .72, 'Iron')
        g.box(x + s * size * 1.42, y + .28, z + 2.15, .42, .12, .26, 'Glazing')
    if radar:
        # Type 284 surface gunnery radar dipole mattress on roof mast.
        g.rod((x, y, z + 3.0), (x, y, z + 4.05), .16, 'Iron', 8)
        antenna(g, x, y + .42, z + 3.55, 4.2, 1.05)

def hacs(g, x, y, z, radar=False):
    # Royal Navy HACS Mk III*/IV High-Angle AA Director.
    g.ellipse(x, y, z, 1.18, 1.18, 1.45, 'Splinter shield', .94, 14)
    g.ellipse(x, y, z + 1.42, 1.32, 1.32, 1.18, 'Upperworks', .86, 16)
    g.ellipsoid(x, y, z + 2.55, 1.16, 1.16, .48, 'Upperworks', 14)
    g.rod((x - 2.15, y, z + 2.12), (x + 2.15, y, z + 2.12), .24, 'Splinter shield', 10)
    for s in (-1, 1):
        g.box(x + s * 2.10, y, z + 1.92, .38, .58, .44, 'Iron')
    if radar:
        g.rod((x, y, z + 2.95), (x, y, z + 3.65), .11, 'Iron', 7)
        antenna(g, x, y + .28, z + 3.25, 2.35, .72)

def german_director(g, x, y, z, size=2.6, radar=True):
    # Kriegsmarine 10.5m / 7m armored rotating rangefinder cupola (Drehhaube) + FuMO 23 mattress.
    g.ellipse(x, y, z, size * .68, size * .68, 1.55, 'Splinter shield', .96, 18)
    # Faceted domed rangefinder hood
    rings = []
    for dz, rx, ry in [(0, .78, .86), (.85, .82, .90), (1.65, .70, .78), (2.15, .44, .52)]:
        rings.append([(x + size * rx * cos(i * tau / 16), y - .12 + size * ry * sin(i * tau / 16), z + 1.52 + dz) for i in range(16)])
    g.shell(rings, 'Upperworks', True)
    # Long protruding stereo rangefinder tubes & armored optical end hoods
    span = size * 1.92
    g.rod((x - span, y - .10, z + 2.62), (x + span, y - .10, z + 2.62), .36, 'Upperworks', 12)
    for s in (-1, 1):
        g.box(x + s * span, y - .10, z + 2.24, .82, 1.14, .82, 'Splinter shield')
        g.box(x + s * span, y + .48, z + 2.48, .52, .12, .28, 'Glazing')
    # Periscope sighting hood on roof
    g.ellipse(x, y - .15, z + 3.62, .45, .52, .36, 'Iron', .85, 10)
    if radar:
        antenna(g, x, y + size * .88 + .24, z + 2.05, 4.45 if size >= 2.2 else 3.75, 1.58 if size >= 2.2 else 1.32)

def sl8_director(g, x, y, z, domed=True):
    # German SL-8 / SL-6 stabilized AA fire-control post ("Wackeltopf").
    g.ellipse(x, y, z, 1.24, 1.24, 1.55, 'Splinter shield', .92, 16)
    if domed:
        g.ellipse(x, y, z + 1.52, 1.56, 1.56, .22, 'Iron', 1.0, 18)
        g.ellipsoid(x, y, z + 2.22, 1.62, 1.62, 1.48, 'Upperworks', 18)
        g.rod((x - 2.25, y, z + 2.38), (x + 2.25, y, z + 2.38), .22, 'Splinter shield', 10)
        for s in (-1, 1):
            g.box(x + s * 2.20, y, z + 2.18, .36, .52, .42, 'Iron')
    else:
        # Aft open-top stabilized frame (as Bismarck carried in May 1941).
        g.ellipse(x, y, z + 1.50, 1.52, 1.52, .95, 'Splinter shield', 1.0, 16)
        g.ellipse(x, y, z + 1.72, 1.25, 1.25, .82, 'Charcoal', 1.0, 14)
        g.rod((x - 1.95, y, z + 2.55), (x + 1.95, y, z + 2.55), .20, 'Iron', 10)

def pom_pom(g, x, y, z, yaw=0):
    # Royal Navy Octuple 2-pdr Mk VIII "Pom-Pom" in circular splinter tub.
    g.ellipse(x, y, z, 2.05, 2.05, 1.05, 'Splinter shield', 1.0, 18)
    g.ellipse(x, y, z + .15, 1.82, 1.82, .92, 'Corticine', 1.0, 16)
    g.ellipse(x, y, z + .18, .76, .76, .88, 'Iron', .9, 12)
    # Gun carriage & twin 4-barrel water-cooled banks (8 barrels!)
    c, s = cos(yaw), sin(yaw)
    def p(lx, ly, lz):
        return (x + c * lx - s * ly, y + s * lx + c * ly, z + lz)
    g.box(x, y, z + 1.02, 1.28, 1.15, .68, 'Gun steel')
    for row_z in (1.28, 1.56):
        for col_x in (-.42, -.14, .14, .42):
            g.rod(p(col_x, .25, row_z), p(col_x, 2.25, row_z + .75), .068, 'Gun steel', 6, .048)

def up_launcher(g, x, y, z, yaw=0):
    # Royal Navy 20-barrel 7-inch UP (Unrotated Projectile) rocket launcher.
    g.ellipse(x, y, z, 1.35, 1.35, .52, 'Splinter shield', .92, 14)
    c, s = cos(yaw), sin(yaw)
    def p(lx, ly, lz):
        return (x + c * lx - s * ly, y + s * lx + c * ly, z + lz)
    # Armored operator side cab
    cx, cy = _rot(x + .95, y - .15, x, y, yaw)
    g.box(cx, cy, z + .50, .72, 1.45, 1.38, 'Upperworks')
    # Tilted multi-cell rectangular launcher box
    rings = []
    for dy, dz in [(-.65, .72), (.95, 1.95)]:
        rings.append([p(-.72, dy, dz - .42), p(.52, dy, dz - .42), p(.52, dy, dz + .46), p(-.72, dy, dz + .46)])
    g.shell(rings, 'Splinter shield', False)
    # Dark rocket-tube grid face
    g.quad([p(-.66, .97, 1.58), p(.46, .97, 1.58), p(.46, .97, 2.36), p(-.66, .97, 2.36)], 'Charcoal')

def aa_twin_105(g, x, y, z, yaw=0):
    # Kriegsmarine 10.5cm SK C/33 twin heavy AA on triaxial pedestal.
    g.ellipse(x, y, z, 1.42, 1.42, .85, 'Splinter shield', .92, 14)
    c, s = cos(yaw), sin(yaw)
    def p(lx, ly, lz):
        return (x + c * lx - s * ly, y + s * lx + c * ly, z + lz)
    # Sloped frontal splinter shield
    rings = [
        [p(-1.12, -.65, .85), p(1.12, -.65, .85), p(1.22, .85, .85), p(-1.22, .85, .85)],
        [p(-.95, -.55, 2.05), p(.95, -.55, 2.05), p(.95, .38, 2.12), p(-.95, .38, 2.12)],
    ]
    g.shell(rings, 'Upperworks', False)
    for ox in (-.36, .36):
        g.rod(p(ox, .45, 1.55), p(ox, 4.45, 2.95), .125, 'Gun steel', 8, .082)

def aa_light(g, x, y, z, twin=True, yaw=0):
    # German 3.7cm SK C/30 twin or 2cm FlaK 30 single mount in circular splinter tub.
    r = 1.48 if twin else 1.12
    g.ellipse(x, y, z, r, r, .92, 'Splinter shield', 1.0, 14)
    g.ellipse(x, y, z + .15, r * .84, r * .84, .80, 'Corticine', 1.0, 12)
    g.ellipse(x, y, z + .20, .38, .38, .92, 'Iron', .88, 10)
    c, s = cos(yaw), sin(yaw)
    def p(lx, ly, lz):
        return (x + c * lx - s * ly, y + s * lx + c * ly, z + lz)
    offsets = (-.16, .16) if twin else (0,)
    length = 2.35 if twin else 1.55
    for ox in offsets:
        g.rod(p(ox, .10, 1.24), p(ox, length, 1.24 + length * .34), .055 if twin else .042, 'Gun steel', 6, .036)

def torpedo_bank(g, x, y, z, side):
    # German triple 533mm G7a torpedo tube mount (Prinz Eugen amidships).
    g.ellipse(x, y, z, 1.25, 1.25, .42, 'Splinter shield', .96, 14)
    yaw = side * (pi * .36)
    c, s = cos(yaw), sin(yaw)
    def p(lx, ly, lz):
        return (x + c * lx - s * ly, y + s * lx + c * ly, z + lz)
    # Side operator armored hood
    hx, hy = _rot(x - side * .95, y - .4, x, y, yaw)
    g.box(hx, hy, z + .42, .65, 1.65, 1.18, 'Upperworks')
    for ox in (-.62, 0, .62):
        g.rod(p(ox, -3.4, .92), p(ox, 3.6, .92), .28, 'Gun steel', 10)
        g.rod(p(ox, 3.55, .92), p(ox, 3.72, .92), .30, 'Iron', 10)

def weather_deck(g, L, B, height, half_beam=None, *, wales=False):
    def hb(y):
        return half_beam(y) if half_beam is not None else B * .45
    for sign in [-1, 1]:
        vent_stations = [-.35, -.32] if wales else [-.35, -.32, .32, .348, .368]
        for i, t in enumerate(vent_stations):
            yy = L * t
            x = sign * min(B * (.15 + (i % 2) * .058), max(1.2, hb(yy) - 1.35))
            z = height(yy) - .035
            if i in (0, 3):
                cowl_vent(g, x, yy, z, .38 + (i % 2) * .08, facing=sign * .4)
            else:
                ventilator(g, x, yy, z, .43 + (i % 2) * .13)
        for y in [-L * .17, -L * .094, L * .124]:
            x = sign * min(B * .414, hb(y) - 1.05)
            for offset in (-1.13, 1.13):
                z = height(y + offset) - .035
                g.block(x, y + offset, z, 1.28, .20, .48, 'Splinter shield')
            float_rack(g, x, y, height(y) + .55)
        # Forecastle & quarterdeck armored hatches with coamings (strictly inside tapered deck).
        for t in (.422, -.435):
            yy = L * t
            hx = sign * min(B * .105, max(1.1, hb(yy) - 1.65))
            hz = height(yy) - .02
            g.box(hx, yy, hz, 1.35, 1.65, .28, 'Splinter shield')
            g.box(hx, yy, hz + .26, 1.44, 1.74, .07, 'Iron')
        # Fairlead chocks seated cleanly inside the tapered bow & stern sheer railing!
        for t in (.428, .456, -.446):
            yy = L * t
            edge = hb(yy)
            if edge < 1.8:
                continue
            fx = sign * (edge - .72)
            fz = height(yy) - .02
            g.box(fx, yy, fz, .44, 1.22, .34, 'Iron')
        # Cable drum and bearing stands (continuous helical tube saves ~35k verts vs rod segments).
        for t in [-.387, .33 if wales else .39]:
            x = sign * (hb(L*t)-1.5 if wales and t > 0 else B*.147)
            z = height(L * t) - .025
            for a in [-1, 1]:
                g.block(x + a * .66, L * t, z, .21, 1.03, .78, 'Splinter shield')
                g.rod((x + a * .56, L * t, z + .77), (x + a * .66, L * t, z + .77), .57, 'Iron', 16)
            g.rod((x - .55, L * t, z + .77), (x + .55, L * t, z + .77), .43, 'Flax webbing', 16)
            turns = 10
            steps = turns * 12
            helix = [
                (x - .51 + j * (1.02 / steps), L * t + .435 * cos(tau * j / 12), z + .77 + .435 * sin(tau * j / 12))
                for j in range(steps + 1)
            ]
            g.tube(helix, .046, 'Flax webbing', 6, caps=False)

def ready_use(g, x, y, z, side):
    # Recessed stowage locker, handles, drain and angled weather hood.
    g.block(x, y, z, 1.06, 1.7, 1.22, 'Splinter shield', .06)
    g.block(x + side * .51, y, z + .11, .08, 1.46, .96, 'Upperworks', .08)
    for dy in [-.46, .46]:
        g.rod((x + side * .58, y + dy - .11, z + .64), (x + side * .58, y + dy + .11, z + .64), .034, 'Iron', 5)
    g.block(x, y, z + 1.18, 1.15, 1.80, .11, 'Painted edge', .08)

def ensign(collection, g, y, z, british):
    """Hang the period ensign from the gaff with a continuous two-sided UV cloth."""
    from pathlib import Path
    import bpy
    cloth = 'white-ensign' if british else 'kriegsmarine-ensign'
    mat = bpy.data.materials.get(cloth)
    if not mat:
        mat = bpy.data.materials.new(cloth)
        mat.use_nodes = True
        mat.diffuse_color = (.86, .86, .82, 1)
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Roughness'].default_value = .87
        image = bpy.data.images.load(str(Path(__file__).with_name(cloth + '.png')), check_existing=True)
        image.pack()
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    width = 4.2
    height = width * (.5 if british else .6)
    g.rod((0, y, z - 1.0), (0, y - 3.0, z + .36), .077, 'Splinter shield', 8)
    g.rod((0, y - 3, z + .36), (0, y - 3, z - height - .32), .019, 'Iron', 5)
    cols, rows = 16, 6
    verts = []; uvs = []; faces = []
    for row in range(rows + 1):
        v = row / rows
        for col in range(cols + 1):
            u = col / cols
            verts.append((u * (.55 + .47 * sin(7 * u + .55 * v)), -y + 3 + width * u, z - height * v - .38 * u + u * .17 * sin(5 * u + .4 * v)))
            uvs.append((u, 1 - v))
    for row in range(rows):
        for col in range(cols):
            i = row * (cols + 1) + col
            faces.append((i, i + 1, i + cols + 2, i + cols + 1))
    mesh = bpy.data.meshes.new(cloth)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    layer = mesh.uv_layers.new()
    for poly in mesh.polygons:
        poly.use_smooth = True
        for i in poly.loop_indices:
            layer.data[i].uv = uvs[mesh.loops[i].vertex_index]
    collection.objects.link(bpy.data.objects.new(cloth, mesh))
