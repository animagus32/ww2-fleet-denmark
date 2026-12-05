"""Exhibition miniatures. Heights describe external silhouettes, in metres."""
from math import atan2, sin, cos, pi, tau
from mesh import Mesh
from hinges import pivot
from forecastle import eugen_spray_screen, fabric_collar, forward_deck, german_gunhouse, hood_gunhouse
from quarterdeck import hood_x_fittings, quarterdeck, wales_y_fittings
from crew import build_watch
from fittings import (
    aa_light, aa_twin_105, antenna, breakwater, bridge_wing, ensign,
    german_director, hacs, ladder, pom_pom, ready_use, rn_dct,
    searchlight, sl8_director, torpedo_bank, up_launcher, weather_deck,
)

# length, beam, amidships freeboard, forward bridge, funnels, main mounts, aft tower
PROFILES = {
    'hood': (262, 32, 6.0, 35, [(20, 18.6, 7.8, 11.0), (1, 18.8, 7.8, 11.1)], [(74, 2, 0), (59.5, 2, 4.75), (-69.8, 2, 4.85), (-86, 2, 0)], -42),
    'wales': (227, 31, 7.2, 30, [(2, 20.4, 7.2, 10.1), (-36, 19.6, 6.6, 9.5)], [(69, 4, 0), (49, 2, 5), (-73, 4, -.38)], -54),
    'bismarck': (251, 36, 7.1, 17, [(-1, 16.4, 9.6, 13.3)], [(69, 2, 0), (49.8, 2, 5.0), (-58, 2, 4.65), (-77.4, 2, 0)], -37),
    'eugen': (212, 22, 6.0, 24, [(-6, 20.8, 6.8, 11.8)], [(66, 2, 0), (47, 2, 3.75), (-50, 2, 3.65), (-64.4, 2, 0)], -39),
}

# Longitudinal sections with fine entries, deck sheer and rounded bilges.
STATIONS = [
    (-.5, .018, .1), (-.491, .27, .12), (-.473, .46, .13), (-.43, .65, .05),
    (-.36, .83, 0), (-.25, .96, 0), (-.14, 1, 0), (0, 1, .04),
    (.14, .99, .12), (.24, .917, .2), (.32, .78, .34), (.39, .56, .55),
    (.448, .33, .75), (.482, .136, .91), (.5, .004, 1),
]

def half_beam(L, B, y):
    f = y / L
    for (a, w0, _), (b, w1, __) in zip(STATIONS, STATIONS[1:]):
        if f <= b:
            t = max(0, min(1, (f - a) / (b - a)))
            return (w0 * (1 - t) + w1 * t) * B * .5
    return STATIONS[-1][1] * B * .5

def deck_height(id, L, D, y):
    f = y / L
    for (a, _, h0), (b, __, h1) in zip(STATIONS, STATIONS[1:]):
        if f <= b:
            step0 = -1.65 if id == 'hood' and a < -.22 else 0
            step1 = -1.65 if id == 'hood' and b < -.22 else 0
            t = max(0, (f - a) / (b - a))
            return D + (3.5 * h0 + step0) * (1 - t) + (3.5 * h1 + step1) * t
    return D + 3.5

def _anchor(g, px, py, pz, side):
    # Elliptical hawsepipe bolster plate + stockless Admiralty/Hall anchor housed on the bow flare.
    g.ellipse(px, py, pz, .42, .68, .10, 'Iron', 1.0, 14)
    g.rod((px - .16 * side, py, pz), (px + .15 * side, py, pz), .52, 'Iron', 16)
    g.rod((px + .12 * side, py, pz), (px + .17 * side, py, pz), .34, 'Charcoal', 14)
    # Anchor shank + crown + twin beveled flukes
    g.rod((px + .19 * side, py, pz + .10), (px + .50 * side, py - .74, pz - 1.66), .17, 'Charcoal', 10)
    g.ellipsoid(px + .49 * side, py - .76, pz - 1.72, .24, .42, .22, 'Iron', 10)
    for dy in (-1, 1):
        root = (px + .48 * side, py - .76, pz - 1.64)
        g.rod(root, (px + .46 * side, py - .76 + dy * .82, pz - 1.38), .16, 'Iron', 9)
        g.quad([
            (px + .46 * side, py - .76 + dy * .48, pz - 1.54),
            (px + .46 * side, py - .76 + dy * 1.08, pz - 1.38),
            (px + .43 * side, py - .76 + dy * .92, pz - .68),
            (px + .44 * side, py - .76 + dy * .56, pz - .92),
        ], 'Charcoal')

def hull(id, L, B, D, collection):
    g = Mesh()
    dark = 'Hood grey' if id == 'hood' else 'Hull'
    draught = B * .28
    def station(s):
        t, w, r = s
        quarter = -1.65 if id == 'hood' and t < -.22 else 0
        return (t * L, w * B / 2, D + 3.5 * r + quarter)
    stations = list(map(station, STATIONS))
    bottom = {'hood': 'Graphite bottom', 'wales': 'MacArthur grey'}.get(id, 'Oxide red')
    def section(y, w, h, width, level, side):
        fore = max(0, min(1, (y / L - .395) / .105)) ** 2
        aft = max(0, min(1, (-y / L - .375) / .125)) ** 2
        rakings = {'hood': (3.5, 5.2), 'wales': (4.8, 3.6), 'bismarck': (6.2, 4.6), 'eugen': (5.9, 4.3)}
        r, s = rakings[id]
        along = y + (s * aft - r * fore) * (1 - level) + (6.0 * aft - 2.9 * fore) * max(0, -level)
        z = level * (h if level >= 0 else draught * (1 - .74 * aft - .49 * fore))
        if level < 0:
            t = max(0, min(1, (-y / L - .19) / .29))
            run = t * t * (3 - 2 * t)
            width *= 1 - .74 * run * min(1, -level * 1.7)
            z *= 1 - .62 * run
        return (side * w * width, along, z)
    coating = [(1, -.13), (.97, -.50), (.84, -.81), (.55, -.97), (.03, -1)]
    underside = []
    for y, w, h in stations:
        underside.append([section(y, w, h, width, level, -1) for width, level in coating]
                         + [section(y, w, h, width, level, 1) for width, level in reversed(coating)])
    g.shell(underside, bottom, smooth=True, caps=False, closed=False)
    for end in (underside[0], underside[-1]):
        g.quad(end, bottom)

    # Stern deadwood skeg fairing along underwater centreline.
    skeg_y0, skeg_y1 = -L * .45, -L * .24
    g.shell([
        [(-.24, skeg_y0, -draught * .58), (.24, skeg_y0, -draught * .58), (.36, skeg_y1, -draught * .92), (-.36, skeg_y1, -draught * .92)],
        [(-.32, skeg_y0, -draught * .18), (.32, skeg_y0, -draught * .18), (.52, skeg_y1, -draught * .25), (-.52, skeg_y1, -draught * .25)],
    ], bottom, False)

    for side in [-1, 1]:
        # Each longitudinal ribbon shares its corner positions with the next.
        for m, band in [(dark, [(1, 1), (1.015, .3), (1.01, .03)]), ('Boot topping', [(1.01, .03), (1.00, -.13)])]:
            for (wa, za), (wb, zb) in zip(band, band[1:]):
                rings = []
                for y, w, h in stations:
                    def p(width, z): return section(y, w, h, width, z, side)
                    rings.append([p(wa, za), p(wb, zb)])
                for k in range(len(rings) - 1):
                    paint = m
                    if id == 'bismarck' and m == dark and (stations[k + 1][0] <= -L * .36 or stations[k][0] >= L * .39):
                        paint = 'Dark end paint'
                    g.quad([rings[k][0], rings[k][1], rings[k + 1][1], rings[k + 1][0]], paint)
                for idx in [0, -1]:
                    a, b = rings[idx]
                    g.quad([a, b, (0, b[1], b[2]), (0, a[1], a[2])], m)

        # Underwater bilge keel along midships turn of bilge (stations -0.25..+0.24).
        bk_in, bk_out = [], []
        for y, w, h in stations[5:10]:
            p_in = section(y, w, h, .84, -.81, side)
            bk_in.append(p_in)
            bk_out.append((p_in[0] + side * .52, p_in[1], p_in[2] - .42))
        g.shell([bk_in, bk_out], bottom, False, caps=False, closed=False)
        bk_in2 = [(px, py, pz + .14) for px, py, pz in bk_in]
        g.shell([bk_out, bk_in2], bottom, False, caps=False, closed=False)

        # Proud external main armor belt strake on capital ships (midships citadel).
        if id in ('hood', 'wales', 'bismarck'):
            belt_lo, belt_hi = [], []
            for y, w, h in stations[4:11]:
                belt_lo.append(section(y, w, h, 1.024, .04, side))
                belt_hi.append(section(y, w, h, 1.028, .54, side))
            g.shell([belt_lo, belt_hi], dark, False, caps=False, closed=False)
            belt_ledge = [section(y, w, h, 1.008, .56, side) for y, w, h in stations[4:11]]
            g.shell([belt_hi, belt_ledge], 'Splinter shield', False, caps=False, closed=False)

        # Continuous external degaussing cable (MES / DG coil) along hull sheer.
        dg_pts = [section(y, w, h, 1.018, .85 if id == 'eugen' else .88, side) for y, w, h in stations[1:-1]]
        g.tube(dg_pts, .115, 'Degaussing', 6, caps=False)

        # Crisp rubbing strake / sheer molding along deck edge.
        sheer_pts = [section(y, w, h, 1.006, .985, side) for y, w, h in stations[1:-1]]
        g.tube(sheer_pts, .09, 'Splinter shield', 5, caps=False)

        corners = [(side * w * .982, y, h - .012) for y, w, h in stations]
        g.rail(corners)
        for k in range(1, len(stations)):
            y, w, h = stations[k]; yy, ww, hh = stations[k - 1]
            g.quad([(0, yy, hh), (side * ww, yy, hh), (side * w, y, h), (0, y, h)], 'Stained deck' if id == 'wales' else 'Teak')

        if id == 'bismarck':
            # Painted bow wave on the hull side, distinct from the water shader.
            last = None
            for f, level in [(0.323, .04), (.332, .105), (.343, .22), (.355, .32), (.367, .38), (.376, .31), (.379, .06)]:
                y = L * f
                j = next(i for i, v in enumerate(stations) if v[0] >= y)
                lo, hi = stations[j - 1], stations[j]
                u = (y - lo[0]) / (hi[0] - lo[0])
                w = lo[1] + u * (hi[1] - lo[1]); h = lo[2] + u * (hi[2] - lo[2])
                edge = [section(y, w, h, 1.016 + .004 * min(k, .3) / .3, k, side) for k in [.034, level]]
                if last: g.quad([last[0], last[1], edge[1], edge[0]], 'False wave paint')
                last = edge

        # Stockless bower anchors housed against the flared bow under hawsepipes.
        y, w, h = stations[-3]
        px, py, pz = section(y, w, h, 1.022, .71, side)
        _anchor(g, px, py, pz, side)
        if id == 'hood' and side == 1:
            # HMS Hood famously carried a second starboard sheet anchor right aft of the bower anchor.
            y2, w2, h2 = stations[-3]
            y_aft = y2 - 4.4
            w_aft = w2 + 1.55
            h_aft = h2 - .42
            px2, py2, pz2 = section(y_aft, w_aft, h_aft, 1.020, .71, side)
            _anchor(g, px2, py2, pz2, side)

        # Double staggered rows of portholes seated flush against the local flared hull skin & normal!
        def place_porthole(yy, w, h, dz, r_rim, r_glass, slope_x, slope_y):
            level = max(.16, (h - dz) / h)
            # Match exact hull ribbon width interpolation between (1.000, 1.0) and (1.015, 0.3).
            wf = (1.000 + .015 * (1.0 - level) / .70) if level >= .30 else (1.010 + .005 * (level - .03) / .27)
            px, py, pz = section(yy, w, h, wf, level, side)
            # Local outward horizontal normal perpendicular to hull side tangent (slope_x, slope_y).
            nx, ny = side * slope_y, -side * slope_x
            nlen = (nx * nx + ny * ny) ** .5 or 1.0
            nx, ny = nx / nlen, ny / nlen
            g.rod((px - nx * .09, py - ny * .09, pz), (px + nx * .055, py + ny * .055, pz), r_rim, 'Iron', 8)
            g.rod((px + nx * .052, py + ny * .052, pz), (px + nx * .068, py + ny * .068, pz), r_glass, 'Glazing', 8)

        pitch = 3.2 if id == 'eugen' else 3.6
        for i in range(1, len(stations)):
            y0, w0, h0 = stations[i - 1]; y1, w1, h1 = stations[i]
            dy_seg = y1 - y0
            dw_seg = side * (w1 - w0)
            for idx_y in range(int(y0 // pitch + 1), int(y1 // pitch + 1)):
                yy = idx_y * pitch
                t = (yy - y0) / dy_seg; w = w0 + (w1 - w0) * t; h = h0 + (h1 - h0) * t
                if w < 3.6: continue
                place_porthole(yy, w, h, 1.55, .225, .152, dw_seg, dy_seg)
                # Lower staggered porthole row where freeboard is tall enough (forecastle/midships)
                if h > 5.8 and (idx_y % 2 == 0) and abs(yy) > L * .10 and yy < L * .41:
                    yy2 = yy + pitch * .5
                    if yy2 < y1:
                        t2 = (yy2 - y0) / dy_seg; w2 = w0 + (w1 - w0) * t2; h2 = h0 + (h1 - h0) * t2
                        if w2 >= 4.2:
                            place_porthole(yy2, w2, h2, 3.08, .205, .138, dw_seg, dy_seg)
    g.finish('Hull, rubbing strakes and sheer • ' + id, collection)

    g = Mesh()
    german = id in ('bismarck', 'eugen')
    screws = [(-.24, -.36), (0, -.445), (.24, -.36)] if german else [(-.29, -.34), (-.15, -.405), (.15, -.405), (.29, -.34)]
    for index, (across, along) in enumerate(screws):
        x, y, z = across * B, along * L, -draught * .80
        shaft_length = .12 * L
        rise = draught * .29
        g.rod((x, y, z), (x, y + shaft_length, z + rise), .34, 'Iron', 16)
        # Tapered shaft bossing where shaft emerges from hull
        g.rod((x, y + shaft_length * .72, z + rise * .72), (x, y + shaft_length * 1.04, z + rise * 1.04), .52, bottom, 14, .78)
        bearing_z = z + rise * 1.85 / shaft_length
        g.rod((x, y + 1.3, bearing_z), (x, y + 2.4, bearing_z), .46, bottom, 18)
        if across:
            for spread in (-1, 1):
                g.rod((x, y + 1.85, bearing_z), (x * .79 + spread * .76, y + 4.1, -.10), .16, bottom, 10, .24)
        rotor = Mesh()
        rotor.ellipsoid(0, 0, 0, .50, 1.03, .50, 'Bronze', 18)
        hand = 1 if across > 0 else -1
        radius_scale = .89 if id == 'eugen' else 1.0
        for blade in range(3):
            a = blade * tau / 3
            rings = []
            for radius, width, twist in [(.32, .19, 0), (.87, .42, .07), (1.57, .59, .25), (2.03, .38, .44), (2.12, .09, .52)]:
                angle = a + hand * twist
                rings.append([(radius_scale * (radius * cos(angle) - edge * width * sin(angle)), offset + hand * edge * .22,
                    radius_scale * (radius * sin(angle) + edge * width * cos(angle))) for edge, offset in [(-1, 0), (-.6, .13), (1, 0), (.65, -.11)]])
            rotor.shell(rings, 'Bronze', True)
        wheel = rotor.finish(f'Screw_{id}_{index}', collection)
        wheel.location = (x, -y, z)
        wheel.rotation_euler.x = -atan2(rise, shaft_length)
        wheel['screwHand'] = hand
    for x in ([-1.85, 1.85] if id in ('wales', 'bismarck') else [0]):
        y = -L * .46
        g.rod((x, y, -draught * .80), (x, y, .2), .32, bottom, 12)
        sections = []
        for depth, fore, aft, width in [(.23, 1.3, 3.2, .38), (.38, 1.45, 4.0, .46), (.89, .60, 4.35, .33), (.94, .32, 3.65, .22)]:
            sections.append([(x, y + fore, -draught * depth), (x + width, y + .28, -draught * depth),
                (x + .075, y - aft, -draught * depth), (x - .075, y - aft, -draught * depth), (x - width, y + .28, -draught * depth)])
        blade=Mesh()
        blade.shell(sections,bottom,True)
        pivot(blade.finish(f'Stern blade {x:g}',collection),(x,-y,-draught*.57),
              'rudder',[0,1,0],22,[10,1.8,-11])
        g.rod((x,y,-draught*.28),(x,y,-draught*.23),.45,bottom,18)
    g.finish('Shaft bearings and rudders • ' + id, collection)

def shelter(g, x, y, z, w, l, h, kind='Upperworks', cut=.25, windows=True, rail=True, boxy=False):
    if boxy:
        g.box(x, y, z, w, l, h, kind, .99)
        g.box(x, y, z + h - .14, w * 1.045, l * 1.035, .32, 'Splinter shield', 1.0)
    else:
        g.block(x, y, z, w, l, h, kind, cut, .93)
        g.block(x, y, z + h - .15, w * 1.07, l * 1.045, .34, 'Splinter shield', cut)
    if windows:
        for side in [-1, 1]:
            count = max(2, int(l // 2.1))
            for i in range(count):
                yy = y - l * .36 + (i + .5) * l * .72 / count
                g.box(x + side * w * .482, yy, z + h * .69, .14, 1.02, min(.76, h * .27), 'Glazing')
        fcount = max(3, int(w // 1.35))
        for i in range(fcount):
            xx = x - w * .38 + (i + .5) * w * .76 / fcount
            g.box(xx, y + l * .482, z + h * .68, .82, .18, min(.74, h * .27), 'Glazing')
    if rail:
        for side in [-1, 1]:
            if boxy:
                g.rail([(x + side * w * .505, y - l * .46, z + h + .18), (x + side * w * .505, y + l * .46, z + h + .18),
                        (x, y + l * .46, z + h + .18)], .89)
            else:
                g.rail([(x + side * w * .51, y - l * .36, z + h + .18), (x + side * w * .51, y + l * .36, z + h + .18),
                        (x + side * w * .40, y + l * .49, z + h + .18), (x, y + l * .49, z + h + .18)], .89)
    return z + h

def lattice(g, a, b, width):
    # Four corner chords and cross bracing for a tapered boat/aircraft crane.
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    offsets = [Vector((dx * width, 0, dz * width)) for dx, dz in [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]]
    for i, o in enumerate(offsets):
        p = offsets[(i + 1) % 4]; g.rod(a + o, b + o * .42, .11, 'Splinter shield', 6)
        for j in range(6):
            t = j / 6; u = (j + 1) / 6
            g.rod(a.lerp(b, t) + o * (1 - .58 * t), a.lerp(b, u) + p * (1 - .58 * u), .068, 'Splinter shield', 5)
    # Crane hook block & hoist fall
    g.rod(b, (b.x, b.y, b.z - 3.1), .052, 'Iron', 5)
    g.ellipsoid(b.x, b.y, b.z - 3.25, .18, .22, .26, 'Iron', 8)

def boat(g, x, y, z, length, beam, covered, davits=False):
    def half_width(t):
        return beam * .5 * (.025 + .975 * max(0, cos(pi * t)) ** .72) * (1 - .17 * t)
    def sheer(t):
        return .38 * (2 * t) ** 4 + .10 * t
    def at(t, across, height):
        return (x + half_width(t) * across, y + t * length, z + height + sheer(t))
    stations = [i / 32 for i in range(-16, 17)]
    section = [(0, 0), (-.57, .14), (-.88, .48), (-1, .96), (-.96, 1.0), (-.91, .92),
               (-.79, .49), (-.49, .23), (0, .17), (.49, .23), (.79, .49), (.91, .92),
               (.96, 1.0), (1, .96), (.88, .48), (.57, .14)]
    g.shell([[at(t, s, h) for s, h in section] for t in stations], 'Boat enamel', True)
    for side in (-1, 1):
        gunwale = []
        for t in stations:
            px, py, pz = at(t, side * .97, .99)
            gunwale.append([(px + .049 * cos(i * tau / 8), py, pz + .044 * sin(i * tau / 8)) for i in range(8)])
        g.shell(gunwale, 'Varnished wood', True)
    for j in range(-2, 3):
        g.block(x + j * beam * .09, y, z + .28, beam * .083, length * (.65 - .04 * abs(j)), .055, 'Boat timber')
    for j in range(-2, 3):
        t = j * .143
        g.block(x, y + t * length, z + .74 + sheer(t), 1.88 * half_width(t), .25, .095, 'Thwart timber', .035, 1)
    if covered:
        sections = []
        for i in range(25):
            t = -.19 + .51 * i / 24
            arch = .37 - .072 * sin(pi * i / 6) ** 2
            top = [at(t, cos(j * pi / 12) * .985, 1 + arch * sin(j * pi / 12)) for j in range(13)]
            sections.append(top + [at(t, -.99, .91), at(t, .99, .91)])
        g.shell(sections, 'Canvas', True)
    else:
        for side in (-1, 1):
            xx = x + side * beam * .23
            g.rod((xx, y - .29 * length, z + .86), (xx, y + .15 * length, z + .89), .036, 'Varnished wood', 8)
            g.ellipsoid(xx, y + .20 * length, z + .90, .092, .065 * length, .032, 'Boat timber', 12)
    if davits:
        for dy in (-2.5, 2.5):
            yy = y + dy
            g.rod((x, yy, z + 3.9), (x, yy, z + 1.61), .035, 'Flax webbing', 7)
            g.ellipsoid(x, yy, z + 1.58, .073, .098, .125, 'Iron', 10)
            for side in (-1, 1):
                g.rod((x, yy, z + 1.50), at(dy / length, side * .97, .99), .027, 'Flax webbing', 6)

def _hood_funnel_mouth(g, y, z, width, length):
    # The black flange surrounds an open uptake; the walking surface lies below the cage.
    rx, ry = width * .466, length * .466
    angles = [tau * i / 36 for i in range(36)]

    def ring(scale, height):
        return [(rx * scale * cos(a), y + ry * scale * sin(a), z + height) for a in angles]

    g.shell([ring(1.0, -.35), ring(1.045, -.12), ring(1.045, .14), ring(.96, .14)],
            'Funnel black', caps=False)
    g.shell([ring(.96, .14), ring(.96, -2.10)], 'Charcoal', caps=False)
    g.ellipse(0, y, z - 2.18, rx * .965, ry * .965, .08, 'Charcoal', 1, 36)
    g.shell([ring(.96, -.72), ring(.83, -.72)], 'Iron', caps=False)
    g.box(0, y, z - .75, .54, ry * 1.9, .08, 'Iron')

    # One fore-and-aft arch carries the transverse ribs; every foot lands on the flange.
    rise = .96
    arc = [pi * i / 16 for i in range(17)]
    g.tube([(0, y + ry * cos(a), z + .14 + rise * sin(a)) for a in arc],
           .085, 'Funnel black', 8)
    for offset in (-.72, -.36, 0, .36, .72):
        span = (1 - offset ** 2) ** .5
        g.tube([(rx * span * cos(a), y + ry * offset, z + .14 + rise * span * sin(a))
                for a in arc], .065, 'Funnel black', 8)


def _funnels(id, g, D, funnels, british):
    outlets = []
    for f_idx, (y, h, w, l) in enumerate(funnels):
        g.ellipse(0, y, D + 2.8, w * .61, l * .56, 3.0, 'Splinter shield', .96, 28)
        rake = .112 if id == 'hood' else .018 if id == 'wales' else .072
        def stack_y(level): return y - (level - 5) * rake
        rings = []
        for level, scale in [(5, 1.0), (h * .52, .97), (h - 2.3, .935)]:
            rings.append([(w * .5 * scale * cos(i * tau / 36), stack_y(level) + l * .5 * scale * sin(i * tau / 36), D + level) for i in range(36)])
        g.shell(rings, 'Upperworks', True)
        # The upper casing continues to the flange in fleet grey on both British ships.
        band_rings = []
        for level, scale in [(h - 2.35, .942), (h + .15, .932)]:
            band_rings.append([(w * .5 * scale * cos(i * tau / 36), stack_y(level) + l * .5 * scale * sin(i * tau / 36), D + level) for i in range(36)])
        g.shell(band_rings, 'Upperworks' if british else 'Funnel black', True, caps=False)
        for ht in [7.2, h * .52, h - 2.4]:
            g.ellipse(0, stack_y(ht), D + ht, w * .502, l * .501, .20, 'Splinter shield', 1, 28)
        original_y = y
        top_y = stack_y(h)
        if id == 'hood':
            _hood_funnel_mouth(g, top_y, D + h, w, l)
        else:
            # Recessed dark interior throat + clinker screen bars
            g.ellipse(0, top_y, D + h - .55, w * .45, l * .45, .65, 'Charcoal', .98, 28)
            for i in range(-3, 4):
                xx = i * w * .105; length = l * .40 * max(0.05, 1 - (i * .25) ** 2) ** .5
                g.rod((xx, top_y - length, D + h + .22), (xx, top_y + length, D + h + .22), .09, 'Iron', 6)
            for j in range(-2, 3):
                yy_bar = top_y + j * l * .16
                half_x = w * .40 * max(0.05, 1 - (j * .36) ** 2) ** .5
                g.rod((-half_x, yy_bar, D + h + .22), (half_x, yy_bar, D + h + .22), .07, 'Iron', 5)
        # External funnel maintenance ribs & ladder
        for j in range(8):
            angle = tau * j / 8
            xx = w * .48 * cos(angle); yy = top_y + l * .48 * sin(angle)
            g.rod((xx, yy, D + h - 3.2), (xx * .95, top_y + (yy - top_y) * .95, D + h - .6), .078, 'Splinter shield', 6)
        ladder(g, -.7, top_y - l * .472, D + 6, h - 6.8)
        # Twin external steam waste pipes + siren whistle on forward/side faces
        for side in (-1, 1):
            px_base = side * w * .46
            g.rod((px_base, original_y - .18 * l, D + 5), (px_base * .95, top_y - .18 * l, D + h - .8), .28, 'Splinter shield', 10)
            g.rod((side * w * .18, original_y + .49 * l, D + 5.2), (side * w * .17, top_y + .47 * l, D + h - 1.1), .18, 'Iron', 8)
            # Siren / steam whistle horn
            if f_idx == 0:
                g.rod((side * w * .22, top_y + .49 * l, D + h - 2.6), (side * w * .22, top_y + .54 * l, D + h - 1.6), .11, 'Radar brass', 8)
        if not british:
            # Iconic sloped German funnel cap cowl (silver-aluminium on Bismarck, grey on Eugen).
            cap_rings = []
            for height, taper in [(0, 1.0), (1.2, .96), (3.1, .78)]:
                cap_rings.append([(w * .51 * taper * cos(i * tau / 32), top_y + l * .51 * taper * sin(i * tau / 32) - height * .36,
                                   D + h + height + height * .30 * sin(i * tau / 32)) for i in range(32)])
            g.shell(cap_rings, 'Aluminium cap' if id == 'bismarck' else 'Splinter shield', True, caps=False)
        elif id == 'wales':
            # Rolled rim around an open uptake; leave the clinker screen visible from above.
            rim = [(w*.468*cos(tau*i/36), top_y+l*.468*sin(tau*i/36), D+h+.15) for i in range(37)]
            g.tube(rim, .14, 'Funnel black', 8)
        outlets.extend((0, D + h + (.38 if british else 3.12), top_y - (0 if british else 1.12), w * .40))

        # Funnel-side searchlight galleries / Prince of Wales distinctive aft funnel collar platform!
        if id == 'wales' and f_idx == 1:
            # Prominent circular collar platform halfway up Prince of Wales's aft funnel (visible in 80-G-190724!).
            col_z = D + h * .50
            col_y = stack_y(h * .50)
            g.ellipse(0, col_y, col_z, w * .74, l * .64, .34, 'Non-slip', 1.0, 24)
            rim = [(w*.73*cos(tau*i/32), col_y+l*.63*sin(tau*i/32), col_z+.32) for i in range(32)]
            g.shell([rim, [(x, y, z+.92) for x, y, z in rim]], 'Splinter shield', caps=False)
            for i in range(16):
                dx, dy = cos(tau*i/16), sin(tau*i/16)
                g.quad([(w*.48*dx, col_y+l*.49*dy, col_z-1.15),
                        (w*.72*dx, col_y+l*.62*dy, col_z),
                        (w*.48*dx, col_y+l*.49*dy, col_z)], 'Upperworks')
            for s in (-1, 1):
                sx = s * (w * .56)
                searchlight(g, sx, col_y + 1.0, col_z + .36, s, hooded=False)
                g.rod((s * w * .46, col_y, col_z - 2.6), (s * w * .72, col_y, col_z), .15, 'Splinter shield', 6)
        elif id != 'hood':
            for s in [-1, 1]:
                x = s * (w * .47 + 1.32)
                plat_z = D + h * .48
                plat_y = stack_y(h * .48)
                g.block(x, plat_y, plat_z, 2.85, 4.15, .28, 'Corticine', .30)
                g.box(x + s * 1.32, plat_y, plat_z + .24, .14, 3.6, .88, 'Splinter shield')
                searchlight(g, x, plat_y, plat_z + .29, s, hooded=(not british))
                g.rod((s * w * .44, plat_y, plat_z - 2.35), (x + s * .92, plat_y, plat_z), .14, 'Splinter shield', 6)
    return outlets

def _wales_bridge(g, by, base):
    # The two galleries project from a continuous tower with clipped forward corners.
    def outline(width, fore, aft, shoulder):
        return [(-width, by + aft), (width, by + aft), (width, by + shoulder),
                (.68 * width, by + fore), (-.68 * width, by + fore), (-width, by + shoulder)]

    tower = outline(6.6, 9.8, -10, 6.5)
    g.prism(tower, base, base + 10.1, 'Upperworks')
    for side in (-1, 1):
        # Full-height access trunk and dogged door on the aft face of the tower.
        x = side * 4.25
        g.box(x, by-10.09, base+.2, 1.02, .18, 1.95, 'Splinter shield')
        g.rod((x-.38, by-10.21, base+1.18), (x+.16, by-10.21, base+1.18), .045, 'Iron')
        for y in (-7.2, -4.4, 0, 3.7):
            for dz in (3.5, 7.5):
                g.rod((side * 6.57, by + y, base + dz), (side * 6.74, by + y, base + dz),
                      .22, 'Iron', 12)
        # Carley floats, their slatted floors and retaining straps on the outer bulkhead.
        for dy in (-4, -.9, 2.2):
            x, y, z = side * 6.85, by + dy, base + 1.76
            ring = [(x, y + .89 * cos(tau*i/24), z + 1.45 * sin(tau*i/24)) for i in range(25)]
            g.tube(ring, .20, 'Grey canvas', 8)
            for j in (-.4, 0, .4):
                g.rod((x, y+j, z-1.16), (x, y+j, z+1.16), .075, 'Boat timber', 6)
            for j in (-.62, .62):
                g.rod((x+side*.20, y-.85, z+j), (x+side*.20, y+.85, z+j), .07, 'Iron', 6)

    for dz, width, fore, aft, cabin_w, cabin_fore in [
            (10, 9.2, 11.5, -10.4, 5.9, 9.5), (13.25, 7.8, 10.8, -8.3, 4.4, 7.6)]:
        floor = base + dz
        rim = outline(width, fore, aft, fore - 3)
        g.prism(rim, floor, floor + .27, 'Non-slip')
        cabin = outline(cabin_w, cabin_fore, aft + 1, cabin_fore - 2.2)
        g.prism(cabin, floor + .27, floor + 3.25, 'Upperworks')
        for a, b in zip(rim, rim[1:] + rim[:1]):
            g.quad([(*a, floor+.25), (*b, floor+.25), (*b, floor+1.32), (*a, floor+1.32)], 'Splinter shield')
            g.rod((*a, floor+1.32), (*b, floor+1.32), .07, 'Painted edge', 6)
        # Glazing follows each facet, including the angled corner lights.
        for a, b in zip(cabin[1:], cabin[2:] + cabin[:1]):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = (dx*dx + dy*dy)**.5
            if dz > 10 and min(a[1], b[1]) < by-6:
                # The upper house has enclosed sides behind the forward lookout.
                continue
            bays = max(1, round(length / 1.45))
            for i in range(bays):
                ends = [(a[0]+dx*t+.035*dy/length, a[1]+dy*t-.035*dx/length)
                        for t in ((i+.10)/bays, (i+.90)/bays)]
                p, q = ends
                g.quad([(*p, floor+1.66), (*q, floor+1.66), (*q, floor+2.49), (*p, floor+2.49)], 'Glazing')
        for side in (-1, 1):
            for dy in (-6, -1, 4):
                g.rod((side*(6.5 if dz == 10 else 5.86), by+dy, floor-1.65),
                      (side*(width-.16), by+dy, floor), .13, 'Upperworks', 7)
    ladder(g, 0, by-10.15, base, 10)
    roof = base + 16.5
    g.prism(outline(4.7, 8, -7.8, 5.4), roof, roof+.26, 'Non-slip')
    rn_dct(g, 0, by+1.2, roof+.26, 2.55, radar=True)
    for side in (-1, 1):
        x, y, z = side*6.9, by-5.4, base+13.53
        g.ellipse(x, y, z-.30, 2, 2.35, .34, 'Splinter shield', 1, 20)
        hacs(g, x, y, z, radar=True)
    return roof+.26


def _wales_hangars(g, deck):
    # Side-by-side bays opening aft onto the athwartships aircraft deck.
    back, front, roof = -12.2, 6.5, deck+5.55
    length = front-back
    mid = (front+back)/2
    g.box(0, mid, roof, 15.8, length+.4, .30, 'Non-slip')
    g.box(0, front, deck, 15.6, .25, 5.55, 'Upperworks')
    for x in (-7.72, 0, 7.72):
        g.box(x, mid, deck, .23, length, 5.55, 'Upperworks')
    for side in (-1, 1):
        x = side*3.87
        g.box(x, mid, deck, 7.5, length, .10, 'Non-slip')
        for dy in (-10, -6, -2, 2):
            g.box(x, dy, roof-.3, 7.6, .18, .32, 'Splinter shield')
        # Port shutter down, starboard partly raised to expose the interior framing.
        rows = 17 if side < 0 else 4
        for row in range(rows):
            g.box(x, back, roof-(row+1)*.32, 7.47, .16, .31, 'Splinter shield')
        for dx in (-1.15, 1.15):
            g.box(x+dx, mid-1.2, deck+.11, .15, length+2, .11, 'Iron')
        for dx in (-3.44, 3.44):
            for dy in (-10, -6, -2, 2):
                g.box(x+dx, dy, deck+.10, .20, .24, 5.40, 'Splinter shield')
                g.rod((x+dx, dy, roof-1.2), (x+dx*.74, dy, roof-.30), .10, 'Splinter shield', 6)
            g.ellipsoid(x+dx, back+.6, roof-.62, .15, .18, .22, 'Lamp silver', 10)
        for dx in (-3.64, 3.64):
            g.box(x+dx, back, deck, .13, .30, 5.55, 'Iron')


def midships(id, g, L, B, D, by, funnels, ay, collection, airframes):
    british = id in ('hood', 'wales')
    # Foundations penetrate the local sheer underneath the upper deck.
    g.block(0, -7, D - 1.95, B * .713, L * .378, 2.02, 'Upperworks', .25, 1)
    g.block(0, by - 5, D - .1, B * .63, 25.7, 3.21, 'Upperworks', .25, 1)
    top_deck = shelter(g, 0, -7, D - .1, B * .72, L * .38, 3.0, windows=False, boxy=(id == 'wales'))
    if id == 'hood':
        g.block(0, -7, top_deck + .20, B * .67, L * .36, .045, 'Non-slip')
        g.block(0, 2, top_deck + .25, B * .45, L * .23, .045, 'Corticine')
        g.block(0, -L * .176, top_deck + .26, B * .53, L * .066, .045, 'Teak')
    shelter(g, 0, by - 5, D + 2.9, B * .64, 26, 4.1, windows=(id != 'wales'), rail=(id != 'hood'), boxy=(id == 'wales'))

    # Ship-specific forward superstructure & bridge architecture!
    z = D + 7.0
    if id == 'wales':
        z = _wales_bridge(g, by, z)
        for side in (-1, 1):
            # Forward octuple 2-pdr pom-poms cleanly between the two forward 5.25" turrets (y=26 and y=9)!
            px, py = side * B * .315, 17.5
            g.ellipse(px, py, D + 3.0, 2.05, 2.05, 4.15, 'Upperworks', 1.0, 18)
            pom_pom(g, px, py, D + 7.12, yaw=side * .75)

    elif id == 'hood':
        # HMS Hood's iconic tiered open navigating bridge + integrated conning tower + wide tripod spotting top!
        tiers = [
            (.52, 15.5, 3.8, -1.0, False),
            (.50, 12.8, 3.4, 1.0, True),   # Signal & Admiral's open bridge
            (.56, 11.4, 2.3, 2.2, False),  # Wide Compass Platform
            (.34, 8.2, 2.6, 1.0, True),    # Upper bridge / HACS base
        ]
        for n, (width, depth, height, offset, opened) in enumerate(tiers):
            y = by + offset
            base = z
            if opened:
                g.block(0, y, z, B * width * 1.16, depth * 1.16, .30, 'Corticine', .32)
                z = shelter(g, 0, y - .55, z + .28, B * width * .68, depth * .68, height - .28, cut=.32, rail=False)
                for side in (-1, 1):
                    for dy in (-.34, 0, .35):
                        xx = side * B * width * .47
                        g.rod((xx, y + depth * dy, base + .20), (xx, y + depth * dy, z), .11, 'Upperworks', 6)
                g.block(0, y, z - .17, B * width * 1.09, depth * 1.09, .24, 'Splinter shield', .28)
            else:
                z = shelter(g, 0, y, z, B * width, depth, height, cut=.30, windows=True)
            for side in (-1, 1):
                xx = side * B * width * (.36 if opened else .47)
                g.block(xx, y - depth * .22, base + .13, .13, .98, min(1.94, height * .82), 'Iron', .2)
                if n in (1, 2):
                    bridge_wing(g, side, B * width, y + .3, base + .14)
                if n == 0:
                    ready_use(g, xx + side * .6, y - depth * .13, base + .15, side)
            ladder(g, -B * width * .24, y - depth * .492, base, height)
        # Integrated armored Conning Tower directly behind B turret (connected cleanly to bridge glacis!)
        g.box(0, 44.0, D + 2.9, 10.4, 11.5, 4.2, 'Upperworks', .95)
        g.box(0, 45.8, D + 7.0, 8.2, 7.6, 2.6, 'Splinter shield', .96)
        g.ellipse(0, 47.6, D + 1.2, 3.65, 4.15, 8.9, 'Fleet upperworks', .92, 24)
        g.ellipse(0, 47.6, D + 10.0, 3.55, 4.02, .45, 'Splinter shield', .98, 24)
        for xx in [-1.85, -.62, .62, 1.85]:
            g.box(xx, 51.18, D + 8.95, .86, .16, .30, 'Glazing')
        rn_dct(g, 0, 47.6, D + 10.42, 1.85, radar=False)
        # Forward HACS Mk III* directors seated cleanly ON TOP of upper bridge roof!
        for side in (-1, 1):
            hacs(g, side * 3.6, by + 0.6, z + .05, radar=False)

    elif id == 'bismarck':
        # Bismarck's iconic German stepped pyramid Aufbauten + armored Kommandostand + twin 10.5m rangefinder domes!
        g.box(0, by + 11.2, D + 2.9, 12.2, 10.5, 4.3, 'Upperworks', .94)
        g.ellipse(0, by + 13.4, D + 7.1, 3.6, 4.2, 3.8, 'Splinter shield', .92, 20)
        for xx in (-1.9, -.65, .65, 1.9):
            g.box(xx, by + 17.25, D + 9.65, .82, .16, .28, 'Glazing')
        german_director(g, 0, by + 13.4, D + 10.85, 2.45, radar=True)

        tiers = [
            (.52, 19.5, 3.2, -1.8, False),
            (.47, 16.5, 3.2, -2.8, True),   # Overhanging Admiral's / Navigating Bridge
            (.39, 13.5, 3.8, -4.0, False),
            (.30, 10.5, 4.6, -5.0, False),
            (.26, 8.2, 3.4, -5.4, False),   # Armored foretop control column
        ]
        for n, (width, depth, height, offset, opened) in enumerate(tiers):
            y = by + offset
            base = z
            if opened:
                g.block(0, y, z, B * width * 1.15, depth * 1.15, .30, 'Corticine', .32)
                z = shelter(g, 0, y - .55, z + .28, B * width * .70, depth * .70, height - .28, cut=.32, rail=False)
                for side in (-1, 1):
                    for dy in (-.34, 0, .35):
                        xx = side * B * width * .47
                        g.rod((xx, y + depth * dy, base + .20), (xx, y + depth * dy, z), .11, 'Upperworks', 6)
                g.block(0, y, z - .17, B * width * 1.08, depth * 1.08, .24, 'Splinter shield', .28)
            else:
                z = shelter(g, 0, y, z, B * width, depth, height, cut=.30, windows=(n >= 2))
                if n < 2:
                    for side in (-1, 1):
                        for dy in (-.28, 0, .28):
                            xx = side * B * width * .48
                            g.rod((xx - .10 * side, y + dy * depth, base + height * .64),
                                  (xx + .10 * side, y + dy * depth, base + height * .64), .22, 'Glazing', 8)
            for side in (-1, 1):
                xx = side * B * width * (.36 if opened else .47)
                g.block(xx, y - depth * .23, base + .13, .13, .98, min(1.94, height * .82), 'Iron', .2)
                if n in (1, 3):
                    bridge_wing(g, side, B * width, y + .25, base + .12)
                if n == 0:
                    ready_use(g, xx + side * .6, y - depth * .13, base + .15, side)
            ladder(g, -B * width * .24, y - depth * .492, base, height)
        # Upper foretop 10.5m rangefinder cupola + FuMO 23 radar mattress!
        german_director(g, 0, by - 5.4, z, 2.72, radar=True)
        # Forward domed SL-8 stabilized AA directors on clear outboard sponson columns!
        for side in (-1, 1):
            sx, sy = side * 8.4, by + 6.4
            g.ellipse(sx, sy, D + 7.0, 1.38, 1.38, 3.25, 'Upperworks', .95, 16)
            sl8_director(g, sx, sy, D + 10.22, domed=True)
            aa_light(g, side * 5.4, by + 11.5, D + 7.1, twin=True, yaw=side * .6)
            aa_light(g, side * 5.8, by - 4.5, D + 13.5, twin=False, yaw=side * .9)

    else:  # eugen
        # Prinz Eugen's sleek Admiral Hipper stepped cruiser bridge + giant SL-6/8 dome + FuMO 23!
        g.ellipse(0, by + 7.2, D + 6.9, 2.65, 3.1, 3.1, 'Splinter shield', .92, 18)
        for xx in (-1.3, 0, 1.3):
            g.box(xx, by + 10.08, D + 9.1, .68, .15, .26, 'Glazing')
        german_director(g, 0, by + 7.2, D + 9.95, 1.75, radar=False)

        tiers = [
            (.60, 15.5, 3.6, -1.0, False),
            (.54, 12.2, 3.2, 0.0, False),
            (.48, 10.4, 3.4, -1.0, True),   # Overhanging open Admiral's / Navigating Bridge
            (.34, 7.8, 4.4, -2.0, False),   # Tall tubular foretop control tower
        ]
        for n, (width, depth, height, offset, opened) in enumerate(tiers):
            y = by + offset
            base = z
            if opened:
                g.block(0, y, z, B * width * 1.18, depth * 1.18, .28, 'Corticine', .30)
                z = shelter(g, 0, y - .50, z + .26, B * width * .68, depth * .68, height - .26, cut=.32, rail=False)
                for side in (-1, 1):
                    for dy in (-.34, 0, .35):
                        xx = side * B * width * .48
                        g.rod((xx, y + depth * dy, base + .20), (xx, y + depth * dy, z), .105, 'Upperworks', 6)
                g.block(0, y, z - .16, B * width * 1.10, depth * 1.10, .24, 'Splinter shield', .28)
            else:
                z = shelter(g, 0, y, z, B * width, depth, height, cut=.30, windows=(n >= 1))
            for side in (-1, 1):
                xx = side * B * width * (.36 if opened else .47)
                g.block(xx, y - depth * .22, base + .13, .13, .95, min(1.9, height * .82), 'Iron', .2)
                if n in (1, 2):
                    bridge_wing(g, side, B * width, y + .25, base + .12)
                if n == 0:
                    ready_use(g, xx + side * .55, y - depth * .12, base + .15, side)
            ladder(g, -B * width * .24, y - depth * .492, base, height)
        # Upper foretop 7m rangefinder cupola + FuMO 23 radar mattress!
        german_director(g, 0, by - 2.0, z, 2.05, radar=True)
        # Iconic giant hemispherical SL-6/8 AA director domes ("Wackeltöpfe", seen prominently in NH 69735!).
        for side in (-1, 1):
            sl8_director(g, side * B * .26, by - 10.5, D + 6.9, domed=True)
            # Forward 3.7cm twin AA cleanly outboard on shelter deck ahead of bridge!
            aa_light(g, side * B * .29, by + 9.2, D + 3.1, twin=True, yaw=side * .6)

    # Foremast, tripod struts, spotting tops, yardarms & signal halyards!
    mast = by - {'hood': 2, 'wales': 12.5, 'bismarck': 9.5, 'eugen': 13.5}[id]
    top = z + {'hood': 18.5, 'wales': 14.5, 'bismarck': 12.5, 'eugen': 12.5}[id]
    mast_rake = {'hood': 0.0, 'wales': 1.9, 'bismarck': 0.6, 'eugen': 0.7}[id]
    if id == 'hood':
        # Heavy tripod legs rising into Hood's wide winged spotting top!
        for s in [-1, 1]:
            g.rod((s * 6.2, mast - 8.2, D + 3), (0, mast, top - 7.5), .72, 'Splinter shield', 12, .38)
        # Wide winged spotting top / control top (unmistakable in Allan C. Green 1924 & 1941 photos!)
        g.box(0, mast + .4, top - 8.8, 12.6, 3.6, 1.15, 'Splinter shield', .96)
        shelter(g, 0, mast, top - 7.8, 7.2, 5.4, 2.75, cut=.28, windows=True)
        rn_dct(g, 0, mast + .2, top - 5.05, 1.95, radar=False)
        # Upper star-shell / signal platform just below main yard
        g.box(0, mast, top - 11.8, 6.2, 4.2, .30, 'Corticine')
        g.rail([(-3.0, mast - 2.0, top - 11.5), (-3.0, mast + 2.0, top - 11.5),
                (3.0, mast + 2.0, top - 11.5), (3.0, mast - 2.0, top - 11.5)], .85)
    elif id == 'wales':
        # Raked tripod foremast cleanly behind Queen Anne's Mansion (matches 80-G-190724!).
        for side in [-1, 1]:
            g.rod((side * 4.9, mast - 6.2, D + 5.2), (0, mast - mast_rake * .62, top - 6.5), .48, 'Upperworks', 10, .26)
        # Crow's nest & HF/DF platform
        g.ellipse(0, mast - mast_rake * .62, top - 6.6, 1.45, 1.45, 1.1, 'Splinter shield', 1.0, 14)
    else:
        # Braced German tubular pole foremast with crow's nest platform
        for side in [-1, 1]:
            g.rod((side * 3.2, mast - 4.5, D + 7.0), (0, mast - mast_rake * .55, top - 6.0), .32, 'Splinter shield', 8, .18)
        g.ellipse(0, mast - mast_rake * .55, top - 6.2, 1.25, 1.25, .95, 'Splinter shield', 1.0, 14)

    g.rod((0, mast, D + 10), (0, mast - mast_rake, top), .64, 'Splinter shield', 12, .16)
    if id == 'hood':
        # Hood's tall slender needle topgallant pole mast (visible in Allan C. Green & 1941 photos).
        g.rod((0, mast, top - .2), (0, mast, top + 5.8), .16, 'White', 8, .055)
    for ht_frac, ht_off, span in [(.68, top - 7.2, B * .36), (.84, top - 3.5, B * .23), (.96, top - .9, 2.5)]:
        yy_yard = mast - mast_rake * ht_frac
        g.rod((-span, yy_yard, ht_off), (span, yy_yard, ht_off), .13, 'Iron', 8, .085)
        for s in [-1, 1]:
            g.rod((s * span, yy_yard, ht_off), (0, yy_yard - .1, ht_off + 2.2), .030, 'Iron', 5)
            for i in range(1, 4):
                g.rod((s * span * i / 4, yy_yard, ht_off), (s * B * .26, by - 2, D + 14), .024, 'Iron', 5)

    # Funnels (raked stacks, black caps, clinker grilles, steam pipes, sirens, searchlight collars!)
    outlets = _funnels(id, g, D, funnels, british)

    # Midships aviation / boat-deck / AA complexes!
    if id == 'hood':
        # Searchlight tower nestled between the two funnels (visible in hood-archive.webp!).
        g.box(0, 10.6, D + 3.0, 4.6, 5.2, 6.2, 'Upperworks', .95)
        g.box(0, 10.6, D + 9.2, 5.8, 5.8, .30, 'Corticine')
        for s in (-1, 1):
            searchlight(g, s * 1.9, 10.6, D + 9.5, s, hooded=False)
        # Shallow shelter deck aft of funnels with boats + iconic May 1941 Pom-Poms & UP rocket launchers!
        shelter(g, 0, -12, D + 3.0, B * .46, 18.5, 2.55, rail=True)
        for side in [-1, 1]:
            boat(g, side * 3.25, -12, D + 5.73, 11.0, 2.54, side < 0)
            g.block(side * 3.0, -11, D + 5.38, 2.6, 5.7, .38, 'Iron')
            # Octuple 2-pdr Pom-Poms abreast forward funnel + UP rocket launchers abreast after funnel!
            pom_pom(g, side * B * .32, 11.0, D + 3.1, yaw=side * .8)
            up_launcher(g, side * B * .32, -3.5, D + 3.1, yaw=side * .7)
            up_launcher(g, side * B * .28, -22.5, D + 3.1, yaw=side * 1.1)
        pom_pom(g, 0, -24.5, D + 5.6, yaw=pi)
        up_launcher(g, 0, -30.5, D + 5.6, yaw=pi)
    else:
        if id == 'wales':
            _wales_hangars(g, top_deck + .2)
        else:
            hangar_y = 1.3 if id == 'bismarck' else -13.7
            for side in [-1, 1]:
                xx = side * B * (.238 if id == 'bismarck' else .115)
                shelter(g, xx, hangar_y, D + 3.15, B * .228, 9, 3.3, rail=False)
                g.block(xx, hangar_y - 4.43, D + 3.22, B * .182, .13, 2.91, 'Iron')
                for row in range(8):
                    g.box(xx, hangar_y - 4.53, D + 3.28 + row * .35, B * .173, .09, .24, 'Splinter shield')
        if id == 'bismarck':
            # Bismarck's 8 twin 10.5cm SK C/33 heavy AA mounts on dedicated raised sponsons (4 per side!)
            for side in (-1, 1):
                for aa_y, aa_z in [(20.0, D + 7.0), (9.0, D + 7.0), (-14.5, D + 6.6), (-24.5, D + 6.6)]:
                    ax = side * B * .295
                    g.ellipse(ax, aa_y, D + 3.0, 1.55, 1.55, aa_z - (D + 3.0), 'Upperworks', 1.0, 14)
                    aa_twin_105(g, ax, aa_y, aa_z, yaw=side * pi * .42)
        elif id == 'wales':
            # Prince of Wales aft pair of octuple 2-pdr pom-poms + aft HACS directors!
            for side in (-1, 1):
                pom_pom(g, side * B * .25, -45.5, D + 3.1, yaw=side * 1.2)
                hacs(g, side * 4.4, ay + 4.5, D + 8.1, radar=True)
        elif id == 'eugen':
            # Prinz Eugen's 4 triple 533mm torpedo tube launchers (2 per side on weather deck, clear of crew!)
            for side in (-1, 1):
                for ty in (-11.0, -21.5):
                    torpedo_bank(g, side * B * .355, ty, D + 3.08, side)
                # Aft 3.7cm twin AA cleanly seated atop hangar roofs!
                aa_light(g, side * B * .15, -13.5, D + 6.55, twin=True, yaw=side * .8)

    # Aft control tower & aft fire-control directors!
    g.block(0, ay, min(D - 1.7, deck_height(id, L, D, ay) - .2), B * .505, 11.9, 3.82, 'Upperworks', .25, 1)
    az = shelter(g, 0, ay, D + 2, B * .51, 12, 6, boxy=(id == 'wales'))
    az = shelter(g, 0, ay, az, B * .32, 9, 3.5, boxy=(id == 'wales'))
    if british:
        rn_dct(g, 0, ay, az, 2.05, radar=(id == 'wales'))
        if id == 'hood':
            hacs(g, 0, ay + 7.2, D + 8.1, radar=False)
    else:
        german_director(g, 0, ay, az, 2.15 if id == 'bismarck' else 1.78, radar=(id == 'bismarck'))
        if id == 'bismarck':
            # Bismarck's aft pair of open-top stabilized SL-8 AA directors!
            for side in (-1, 1):
                sl8_director(g, side * 5.8, ay - 2.0, D + 8.0, domed=False)
                aa_light(g, side * 5.2, ay + 5.2, D + 8.0, twin=True, yaw=side * 1.1)

    # Aft mainmast, tripod struts, gaff & period Ensign!
    aft_mast = {'hood': -34, 'bismarck': -21}.get(id, ay - 3)
    aft_top = {'hood': 50, 'bismarck': 47, 'eugen': 40}.get(id, top - 5.5)
    aft_rake = {'hood': 0.0, 'wales': 1.8, 'bismarck': 1.4, 'eugen': 1.2}[id]
    g.rod((0, aft_mast, D + 3), (0, aft_mast - aft_rake * .78, aft_top - 9), .50, 'Splinter shield', 12, .28)
    g.rod((0, aft_mast - aft_rake * .78, aft_top - 9), (0, aft_mast - aft_rake, aft_top), .23, 'White' if id == 'hood' else 'Upperworks', 10, .075)
    for s in [-1, 1]:
        g.rod((s * 4.1, aft_mast - 6, D + 4), (0, aft_mast - aft_rake * .68, aft_top - 13), .48, 'Splinter shield', 10, .28)
    g.rod((-6.2, aft_mast - aft_rake * .70, aft_top - 12), (6.2, aft_mast - aft_rake * .70, aft_top - 12), .15, 'Iron', 8, .09)
    ensign(collection, g, aft_mast - aft_rake * .78, aft_top - 9, british)

    # Wireless aerial wires, boats, davits, cranes & searchlight wings!
    for side in [-1, 1]:
        for j in [0, 1]:
            g.rod((side * (.45 + j * .55), mast - mast_rake * .88, top - 4 - j),
                  (side * (.45 + j * .55), aft_mast - aft_rake * .82, aft_top - 7 - j), .040, 'Iron', 5)
        boat_positions = {'hood': [-16.7, -28.8], 'wales': [-2, -40], 'bismarck': [-20, -30], 'eugen': [-2.35, -31.7]}
        for j, y in enumerate(boat_positions[id]):
            x = side * B * .29
            for yy in [y - 2.5, y + 2.5]:
                g.block(x, yy, top_deck + .12, 1.91, .43, D + 4.10 - (top_deck + .12), 'Varnished wood')
                for off in (-.84, .84):
                    g.rod((x + off, yy, top_deck + .27), (x + off * .82, yy, D + 4.56), .12, 'Iron', 8)
            boat(g, x, y, D + 4, 8.1 + j * 1.3, 2.15 + j * .23, j == 1, davits=True)
            if side == 1 and j == 0:
                collection['boatView'] = [x, D + 4.69, y]
            for yy in [y - 2.5, y + 2.5]:
                g.tube([(x - side * 1.4, yy, D + 3), (x - side * 1.7, yy, D + 7.25), (x, yy, D + 7.9)], .13, 'Iron', 7, caps=True)
            for dy in [-3.9, 4.0]: ready_use(g, side * B * .31, y + dy, D + 3.1, side)
        for y in [by + 5, ay]:
            x = side * B * .235
            searchlight(g, x, y, D + 9.8, side, hooded=(not british))
            g.block(x, y, D + 9.52, 2.95, 3.75, .28, 'Corticine', .37)
            for yy in (y - 1.27, y + 1.27):
                g.rod((x - side * .49, yy, deck_height(id, L, D, yy) - .1), (x - side * .49, yy, D + 9.59), .16, 'Splinter shield', 7)
            for yy in [-1.0, 1.0]: g.rod((x - side * 1.4, y + yy, D + 7.7), (x + side * .87, y + yy, D + 9.5), .11, 'Upperworks', 6)
        if id == 'eugen':
            # Aft rangefinder cupola / director dome on Eugen
            sl8_director(g, side * B * .30, ay + 5, D + 3.02, domed=True)
        if id == 'wales':
            # Crane houses flank the aft edge of the aviation deck; jibs stow forward.
            x, cy = side * 8.3, -28.5
            g.ellipse(x, cy, top_deck+.13, 1.60, 1.60, 3.85, 'Splinter shield', .90, 24)
            g.block(x, cy, top_deck+3.92, 2.95, 3.85, 2.10, 'Upperworks', .25)
            foot = (x, cy+.9, top_deck+5.3)
            head = (side*8.65, -8.2, top_deck+9.1)
            lattice(g, foot, head, 1.42)
            apex = (x, cy-.78, top_deck+9.95)
            for dx in (-.96, .96):
                g.rod((x+dx, cy-1.45, top_deck+5.9), apex, .14, 'Upperworks', 7)
                g.rod((x+dx, cy+1.38, top_deck+5.9), apex, .12, 'Upperworks', 7)
                g.rod(apex, (head[0]+dx*.27, head[1], head[2]+.2), .045, 'Iron', 6)
            continue
        cy = -9 if id != 'hood' else -23
        g.ellipse(side * B * .29, cy, top_deck + .11, 1.04, 1.04, D + 8 - (top_deck + .11), 'Splinter shield', .96, 16)
        g.box(side * B * .29, cy, D + 7.5, 2.1, 2.4, 1.2, 'Upperworks')  # Crane machinery cab
        lattice(g, (side * B * .29, cy, D + 8.3), (side * B * .45, cy - 10.5, D + 15.5), 1.25)

    # Transverse aviation catapult & fitted wooden aircraft cradles (Wales, Bismarck, Eugen).
    if id != 'hood':
        y = {'bismarck': -13, 'eugen': -21, 'wales': -18}[id]
        carriage_x = 3.5 if id == 'bismarck' else 0
        if id == 'eugen':
            g.ellipse(0, y, D + 2.92, 2.05, 2.05, 1.0, 'Splinter shield', 1.0, 18)
        if id != 'eugen':
            for side in [-1, 1]:
                x = side * B * .31
                g.block(x, y, top_deck + .06, 1.04, 2.2, D + 4 - (top_deck + .06), 'Splinter shield')
        for yy in [y - .85, y + .85]:
            g.rod((-B * .44, yy, D + 4), (B * .44, yy, D + 4), .16, 'Iron', 7)
        for i in range(-7, 8):
            g.rod((i * B * .052, y - .85, D + 4), ((i + 1) * B * .052, y + .85, D + 4), .095, 'Splinter shield', 5)
        aircraft = airframes['walrus' if id == 'wales' else 'arado']
        rise = D + (4.52 if id == 'wales' else 4.80)
        contacts = []
        for local_x in [-1.3, 1.3]:
            x = carriage_x + local_x
            g.block(x, y, D + 4.12, .44, 3.78, .23, 'Iron')
            for across in ([-.43, .43] if id == 'wales' else [-1.48, 1.48]):
                corners = []
                for dx, dy in [(-.20, -.105), (.20, -.105), (.20, .105), (-.20, .105)]:
                    hit, loc, _, _ = aircraft.ray_cast((across - dy, -(local_x + dx), -4), (0, 0, 1))
                    if not hit: raise ValueError(f'Missing aircraft support at {id}, {x}, {across}')
                    corners.append((x + dx, y - across + dy, rise + loc.z + .012))
                g.shell([[(xx, yy, D + 4.32) for xx, yy, zz in corners], corners], 'Varnished wood')
                xx, yy, zz = corners[0]
                contacts.extend((xx, zz, yy))
        collection['aircraftMount'] = [carriage_x, rise, y]
        collection['aircraftContacts'] = contacts
    return outlets

def _wales_gunhouse(g, x, y, z, w, l, h, d, turret_index):
    # FH1153's separate roof and floor pieces give the plan; IWM A 3905
    # shows the raised transverse plate joint and the two wing-like end hoods.
    roof = z + h
    def ring(sx, sy, level):
        return [(x + w*.5*px*sx, y + d*l*.5*py*sy, level) for px, py in
                [(-.71,1), (.71,1), (.97,.73), (1,.38), (.95,-.47),
                 (.82,-.91), (.56,-1), (-.56,-1), (-.82,-.91), (-.95,-.47),
                 (-1,.38), (-.97,.73)]]
    eave = ring(.97, .95, roof)
    g.shell([ring(.98, 1, z), ring(1, 1, z+h*.71), eave], 'Splinter shield')
    g.prism([(px, py) for px, py, _ in eave], roof, roof+.07, 'Roof grey')
    # A 3905 shows large flush plates with rows of raised heads close to their edges.
    for fraction, span in ((-.22, .454), (.22, .461)):
        cy, hw = y + d*l*fraction, w*span
        g.box(x, cy, roof+.07, 2*hw, .046, .034, 'Iron')
        pairs = round(2*hw/.50)
        for i in range(pairs+1):
            xx = x - hw + 2*hw*i/pairs
            for dy in (-.13, .13):
                g.ellipse(xx, cy+dy, roof+.073, .071, .071, .049, 'Splinter shield', .74, 6)
    for side in (-1, 1):
        ey = y - d*l*.28
        # Armoured side hoods project from the upper wall just below roof level.
        ex = x + side * w*.50
        g.block(ex, ey, roof-1.22, w*.27, 2.70, 1.14, 'Upperworks', .27, .94)
        g.box(ex+side*w*.085, ey+d*1.26, roof-.88, .82, .12, .39, 'Iron')
        g.box(ex+side*w*.085, ey+d*1.33, roof-.78, .52, .05, .15, 'Glazing')
        for j in range(13):
            t = j/12
            xx = x+side*w*(.447+.017*t)
            g.ellipse(xx, y+d*l*(-.24+t*.53), roof+.071, .07, .07, .046, 'Splinter shield', .76, 6)
        # Grab irons follow the rear access panel, clear of the side projection.
        xx, yy = x+side*w*.18, y-d*l*.501
        g.box(xx, yy, z+.40, 1.02, .14, 1.71, 'Upperworks')
        for j in range(8):
            zz = z+.36+j*.40
            g.tube([(xx-.29, yy, zz), (xx-.29, yy-d*.21, zz),
                    (xx+.29, yy-d*.21, zz), (xx+.29, yy, zz)], .045, 'Iron', 6)
    if turret_index == 1:
        # The May fit has a shielded position on B roof, visible on the scale model.
        cy = y-d*l*.14
        g.ellipse(x, cy, roof+.08, 2.18, 2.07, .15, 'Non-slip', 1, 28)
        rim = [(x+2.18*cos(tau*i/28), cy+2.07*sin(tau*i/28), roof+.20)
               for i in range(27)]  # opening for access
        g.shell([rim, [(px, py, pz+.78) for px, py, pz in rim]], 'Splinter shield', caps=False, closed=False)
        up_launcher(g, x, cy, roof+.22, yaw=0 if d > 0 else pi)


def _faceted_turret(g, x, y, z0, w, l, h, direction, ship, turret_index):
    if ship == 'hood':
        hood_gunhouse(g, z0, w, l, h, turret_index)
        if turret_index == 2:
            hood_x_fittings(g, z0, w, l, h)
    elif ship == 'wales':
        _wales_gunhouse(g, x, y, z0, w, l, h, direction, turret_index)
        if turret_index == 2:
            wales_y_fittings(g, z0 + h + .07)
    else:
        german_gunhouse(g, ship, z0, w, l, h, turret_index != 0)


def mount(g, x, y, base, w, l, count, direction, secondary=False, ship=None, barrels=None, turret_index=0):
    h = 1.55 if secondary else (3.65 if ship == 'wales' else 3.50)
    if not secondary:
        h = {'hood':3.68, 'bismarck':4.10, 'eugen':2.93}.get(ship, h)
    z0 = base + 1.50
    if secondary:
        # Ship-authentic secondary turret / shielded AA mount profiles!
        if ship == 'hood':
            # Open-backed curved RN Mk XIX twin 4-inch HA gunshield!
            rings = []
            for dz, scale in [(0, 1.0), (h * .85, .96), (h, .86)]:
                pts = [(x + w * .48 * scale * cos(ang), y + l * .45 * scale * sin(ang), z0 + dz)
                       for ang in [-.35 * pi + i * 1.70 * pi / 10 for i in range(11)]]
                rings.append(pts)
            g.shell(rings, 'Splinter shield', True, caps=False, closed=False)
            g.ellipse(x, y, z0, w * .34, w * .34, h * .55, 'Iron', .9, 10)
        elif ship == 'wales':
            # Boxy faceted RN 5.25-inch Mk I dual-purpose twin turret!
            g.box(x, y, z0, w * .94, l * 1.02, h * .82, 'Splinter shield', .96)
            g.box(x, y - .12, z0 + h * .80, w * .84, l * .88, h * .24, 'Upperworks', .90)
            g.box(x, y + l * .12, z0 + h * 1.02, w * .38, l * .34, .28, 'Upperworks')
        elif ship == 'eugen':
            # Open-backed curved Kriegsmarine 10.5cm SK C/33 twin heavy AA shield on pedestal!
            g.ellipse(x, y, z0, w * .36, w * .36, h * .48, 'Iron', .92, 12)
            rings = [
                [(x - w * .48, y - l * .22, z0 + .35), (x + w * .48, y - l * .22, z0 + .35),
                 (x + w * .52, y + l * .44, z0 + .35), (x - w * .52, y + l * .44, z0 + .35)],
                [(x - w * .42, y - l * .18, z0 + h), (x + w * .42, y - l * .18, z0 + h),
                 (x + w * .42, y + l * .26, z0 + h + .12), (x - w * .42, y + l * .26, z0 + h + .12)],
            ]
            g.shell(rings, 'Upperworks', False)
        else:
            # Bismarck sloped twin 15cm SK C/28 secondary turret!
            g.block(x, y, z0, w, l * 1.08, h, 'Splinter shield', .28, .80)
            g.block(x, y, z0 + h - .05, w * .76, l * .82, .16, 'Roof grey', .30)
            for s in (-1, 1):
                g.box(x + s * w * .46, y - .15 * l, z0 + h * .58, .42, .68, .44, 'Upperworks')
    else:
        _faceted_turret(g, x, y, z0, w, l, h, direction, ship, turret_index)

    tubes = g if barrels is None else barrels
    muzzles = []
    elev = .72 if (secondary and ship in ('hood', 'eugen')) else (.48 if (secondary and ship == 'wales') else .37)
    wales_main = ship == 'wales' and not secondary
    for n in range(count):
        xx = x + (n - (count - 1) / 2) * w * (.145 if count >= 3 else .235)
        start = y + direction * l * .31
        length = w * (1.06 if secondary else 1.40)
        r = w * (.036 if secondary else .038)
        if wales_main:
            xx = x + (n - (count - 1) / 2) * 2.65
            start = y + direction * l * .365
            length, r = 15.9, .42
        z_trunnion = base + h * .82 + 1.32
        z_tip = z_trunnion + elev
        if not secondary and not wales_main:
            face = y+l*(.458 if ship=='hood' else .49)
            if ship!='hood':
                # The narrow reveal follows the sloping face instead of standing proud of it.
                knee = .54 if ship=='bismarck' else .44
                lip = []
                for frac, half_width in ((.20,.66),(.25,.97),(knee,.97),(.89,.86),(.93,.64)):
                    t=max(0,(frac-knee)/(1-knee))
                    yy=face+.045-l*(.15 if ship=='bismarck' else .17)*t
                    lip.append([(xx+s*r*1.64*half_width,yy,z0+h*frac) for s in (-1,1)])
                g.shell(lip,'Iron',caps=False,closed=False)
            def face_at_height(zz):
                fraction = (zz-z0)/h
                if ship == 'hood':
                    return y+l*.47*(1-.04*fraction)
                return face-l*(.15 if ship=='bismarck' else .17)*max(0,(fraction-knee)/(1-knee))
            fabric_collar(g,xx,face_at_height,start+length*.24,z_trunnion+.06,r,
                          'Canvas' if ship=='eugen' else 'Grey canvas')
        elif wales_main:
            # A 3905: short, dark collars where the painted tubes meet the face.
            face = y + direction*l*.492
            g.box(xx, face, z_trunnion-.86, 1.40, .22, 1.62, 'Iron')
            # Curved grey cover inside each coaming; the joint reads as a narrow reveal.
            cover = []
            for dy, dz in ((.12, -.79), (.24, -.48), (.29, .02), (.23, .48), (.12, .74)):
                cover.append([(xx+offset, face+direction*dy, z_trunnion+dz) for offset in (-.62, .62)])
            g.shell(cover, 'Upperworks', True, caps=False, closed=False)
            g.rod((xx, face, z_trunnion), (xx, start+direction*length*.23, z_trunnion+elev*.23),
                  .67, 'Grey canvas', 16, .52)
        muzzles.extend((xx, z_tip, start + direction * length))
        # Stepped chased naval gun barrel inside ReplayBarrels (ends at exact start + direction * length!)
        p0 = (xx, start + direction * length * .19, z_trunnion + elev * .19)
        p1 = (xx, start + direction * length * .46, z_trunnion + elev * .46)
        p2 = (xx, start + direction * length * .78, z_trunnion + elev * .78)
        p3 = (xx, start + direction * length * .982, z_trunnion + elev * .982)
        p4 = (xx, start + direction * length, z_tip)
        barrel_mat = 'Gun steel' if secondary else 'Upperworks'
        tubes.rod(p0, p1, r * 1.12, barrel_mat, 12, r * .94)
        tubes.rod(p1, p2, r * .91, barrel_mat, 12, r * .76)
        tubes.rod(p2, p3, r * .74, barrel_mat, 12, r * .64)
        if wales_main:
            # A recessed mouth keeps the silhouette and the existing mesh endpoint.
            def mouth_ring(pos, radius):
                return [(pos[0]+radius*cos(i*tau/16), pos[1], pos[2]+radius*sin(i*tau/16)) for i in range(16)]
            inset = (p4[0], p4[1]-direction*.28, p4[2])
            tubes.shell([mouth_ring(p3,r*.71), mouth_ring(p4,r*.66), mouth_ring(p4,r*.42),
                         mouth_ring(inset,r*.42)], barrel_mat, True, caps=False)
        else:
            tubes.rod(p3, p4, r * .71, barrel_mat, 12, r * .66)

    return muzzles

def _wales_forecastle(g, L, B, D):
    # A 3905: low square vent heads and spars stowed along the deck edge.
    for side in (-1, 1):
        for y, offset in [(55, 8.2), (58, 8.2), (67, 8.8), (77.3, 5.9)]:
            x = side*offset
            z = deck_height('wales', L, D, y)
            g.box(x, y, z-.03, .73, .74, .60, 'Splinter shield')
            g.block(x, y, z+.53, 1.04, 1.10, .50, 'Upperworks', .09, 1)
            for j in (-1, 0, 1):
                g.box(x+j*.22, y, z+1.033, .10, .72, .043, 'Iron')
        for j in (0, 1):
            ends = []
            for y in (56.3, 72.8):
                x = side*(half_beam(L, B, y)-1.22-j*.38)
                z = deck_height('wales', L, D, y)
                g.block(x, y, z-.02, .50, .40, .29, 'Non-slip')
                ends.append((x, y, z+.35))
            g.rod(*ends, .12, 'Splinter shield', 10, .085)
    for y in (78.6, 94.2):
        z = deck_height('wales', L, D, y)
        g.block(0, y, z-.05, 1.56, 1.82, .24, 'Upperworks', .12)
        g.box(0, y, z+.18, 1.58, 1.80, .08, 'Non-slip')
        for x in (-.56,.56):
            g.rod((x, y-.48, z+.30), (x, y+.48, z+.30), .05, 'Painted edge', 6)



def deck_gear(g, id, L, B, D):
    # Locate the breakwater against the local sheer ahead of A turret.
    bw_y = {'hood': 86.8, 'wales': 78.8, 'bismarck': 84.5, 'eugen': 73.2}[id]
    bw_apex = 3.6 if id in ('hood', 'bismarck') else 2.4
    bw_hw = B * (.24 if id in ('hood', 'bismarck') else (.185 if id == 'wales' else .215))
    if id == 'wales':
        bw_y, bw_apex = 80.1, 4.55
        bw_hw = half_beam(L, B, bw_y) - .85
        _wales_forecastle(g, L, B, D)
    else:
        bw_hw = half_beam(L, B, bw_y) - (1.3 if id == 'eugen' else 1.6)
    if id == 'eugen':
        eugen_spray_screen(g, PROFILES[id][5][0][0], lambda y: deck_height(id, L, D, y))
    else:
        breakwater(g, bw_y, lambda y: deck_height(id, L, D, y), bw_hw, bw_apex, 1.24)

    for side in [-1, 1]:
        x = side * B * .108
        cap_y = L * (.386 if id == 'wales' else .366)
        cap_z = deck_height(id, L, D, cap_y)
        g.ellipse(x, cap_y, cap_z, 1.15, 1.15, .75, 'Iron', 1.0, 16)
        g.ellipse(x, cap_y, cap_z + .70, 1.29, 1.29, .26, 'Splinter shield', 1.0, 16)
        if id in ('bismarck','eugen'):
            for i in range(12):
                a=tau*i/12
                g.rod((x+1.16*cos(a),cap_y+1.16*sin(a),cap_z+.07),
                      (x+1.07*cos(a),cap_y+1.07*sin(a),cap_z+.72),.089,'Upperworks',7)
            g.ellipse(x,cap_y,cap_z+.94,.39,.39,.16,'Iron',.88,18)
        # Anchor chain compressor / stopper + deck hawse plate
        st_y = L * .405
        st_z = deck_height(id, L, D, st_y)
        g.box(x + side * .62, st_y, st_z, .82, 1.25, .42, 'Iron')
        # Continuous-tube alternating horizontal and vertical anchor chain links!
        end_y = L * .447
        # The oval deck lip contains the last link even where the cruiser's bow narrows.
        end_x = side * min(abs(x)+1.35, half_beam(L, B, end_y)-.88)
        end_z = deck_height(id, L, D, end_y)
        g.ellipse(end_x, end_y, end_z-.035, .56, .84, .14, 'Iron', 1, 20)
        lip = [(end_x+.51*cos(tau*j/24), end_y+.77*sin(tau*j/24), end_z+.14) for j in range(25)]
        g.tube(lip, .095, 'Splinter shield', 8)
        for i in range(28):
            f = i / 27
            cy = (cap_y + 1.25) * (1-f) + end_y*f
            cx = x*(1-f) + end_x*f
            cz = deck_height(id, L, D, cy) + (.119 if i % 2 else .235)
            ring = [(cx + .17 * cos(j * tau / 8) * (1 if i % 2 else .28), cy + .54 * sin(j * tau / 8),
                     cz + (.04 if i % 2 else .16) * cos(j * tau / 8)) for j in range(9)]
            g.tube(ring, .080, 'Iron', 5, caps=False)
        for pos in [.342 if id == 'wales' else .355, .402, -.415, -.38]:
            xx = side * B * (.19 if pos > 0 else .22)
            z = deck_height(id, L, D, L * pos)
            g.block(xx, L * pos, z, 1.9, 2.8, .20, 'Splinter shield')
            for dy in [-.62, .62]:
                g.ellipse(xx, L * pos + dy, z + .1, .32, .32, .72, 'Iron', 1.08, 12)
    for y in ([] if id == 'bismarck' else [L * .45, -L * .46]):
        g.rod((0, y, D + 2.8 if y > 0 else deck_height(id, L, D, y)), (0, y, D + (9 if y > 0 else 6)), .12, 'Splinter shield', 8, .065)

def build_ship(id, collection, airframes):
    L, B, D, by, funnels, turrets, ay = PROFILES[id]
    hull(id, L, B, D, collection)
    g = Mesh()
    outlets = midships(id, g, L, B, D, by, funnels, ay, collection, airframes)
    bridge = g.finish('Bridge decks, boat deck and rig • ' + id, collection)
    bridge['exhaustOutlets'] = outlets
    bridge['boatView'] = list(collection['boatView'])
    if id != 'hood':
        bridge['aircraftMount'] = list(collection['aircraftMount'])
        bridge['aircraftContacts'] = list(collection['aircraftContacts'])
    def height(y): return deck_height(id, L, D, y)
    g = Mesh(); deck_gear(g, id, L, B, D); weather_deck(g, L, B, height, lambda y: half_beam(L, B, y), wales=(id == 'wales'))
    if id != 'wales':
        forward_deck(g, id, turrets[1][0], B, height)
    quarterdeck(g, id, L, turrets, height)
    for index, (y, n, high) in enumerate(turrets):
        if id == 'wales':
            width, length = (9.9, 13.2) if n == 2 else (13.8, 16.7)
        else:
            width, length = {'hood':(12.2,13.5),'bismarck':(12.8,15.9),'eugen':(8.2,10.6)}[id]
        z = height(y) + high
        footing = min(height(y + dy) for dy in (-width * .49, 0, width * .49)) - .25
        g.ellipse(0, y, footing, width * .435, width * .435, z + 1.62 - footing, 'Splinter shield', 1, 36)
        # Armor collar ring around barbette base
        if id != 'hood' or index >= 2:
            g.ellipse(0, y, footing, width * .465, width * .465, .42, 'Upperworks', .95, 28)
        body, barrels = Mesh(), Mesh()
        tips = mount(body, 0, 0, z, width, length, n, 1, ship=id, barrels=barrels, turret_index=index)
        if y < 0:
            # Turn the miniature about its vertical pivot before parenting.
            for mesh in (body, barrels):
                mesh.vertices = [(-vx, -vy, vz) for vx, vy, vz in mesh.vertices]
            tips = [v for i in range(len(tips)-3, -1, -3)
                    for v in (-tips[i], tips[i+1], -tips[i+2])]
        turret = body.finish(f"Turret_{id}_{index}", collection)
        turret.location.y = -y
        barrel_group = barrels.finish(f"ReplayBarrels_{id}_{index}", collection)
        barrel_group.parent = turret
        barrel_group["muzzles"] = tips
    def side_mount(x, y, z, width, yaw, label):
        g.ellipse(x, y, z - 1.12, width * .44, width * .44, 2.79, 'Splinter shield', 1, 22)
        head = Mesh()
        mount(head, 0, 0, z, width, 4.5, 2, 1, True, id)
        pivot = head.finish(f'SideTurret_{id}_{label}', collection)
        pivot.location = (x, -y, 0)
        pivot.rotation_euler.z = yaw
        pivot['sideMount'] = True
    for s in [-1, 1]:
        ys = {'wales': [26, 9, -33, -48], 'hood': [20, -10, -35], 'bismarck': [31, 1, -38], 'eugen': [6, -25, -39]}[id]
        for i, y in enumerate(ys):
            x = s * B * .355
            floor = height(y) - .12
            g.ellipse(x, y, floor, 2.34, 2.69, D + 3.19 - floor, 'Upperworks', 1, 20)
            side_mount(x, y, D + 4.2, 4.2 if id != 'eugen' else 3.3, s * pi * .48, f'{s}_{i}')
    if id == 'hood':
        g.ellipse(0, -55.4, height(-55.4) - .2, 2.48, 2.58, D + 1.88 - height(-55.4) + .2, 'Upperworks', 1, 24)
        side_mount(0, -55.4, D + 2.9, 4.2, pi, 'aft')
    g.finish('Forecastle chains, turret shells and fittings • ' + id, collection)
    build_watch(id, collection, L, B, height)
