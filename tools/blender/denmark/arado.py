"""Exterior profiles for the Ar 196 A, with longitudinal coordinates toward the propeller."""
from math import cos, sin, tau

# y, half breadth, fuselage axis and half depth. The cockpit sill follows the
# upper longerons, while the afterbody tapers continuously into the fin.
STATIONS = [
    (-6.05,.052,2.05,.19), (-5.72,.19,2.06,.36), (-5.02,.28,2.07,.46),
    (-4.00,.395,2.09,.55), (-2.75,.51,2.12,.65), (-1.94,.565,2.14,.70),
    (-1.76,.58,2.15,.74), (-1.04,.625,2.16,.79), (.12,.67,2.18,.84),
    (.89,.69,2.20,.85), (1.50,.69,2.22,.85), (1.85,.69,2.25,.79),
    (2.32,.70,2.28,.75), (2.83,.735,2.30,.745), (3.02,.73,2.30,.73),
]
COCKPIT = (-1.76, 1.50)
DORSAL_HEIGHT = [(-6.05,2.24),(-4.00,2.64),(-2.75,2.74),(-1.76,2.78),
                 (1.50,2.91),(2.32,3.01),(2.83,3.045),(3.02,3.03)]

# Span fraction, leading edge and chord. The centre section has a relatively
# straight leading edge and the outboard panels narrow into rounded tips.
WING_PLAN = [
    (0,1.65,3.03), (.14,1.65,3.02), (.27,1.60,2.96), (.55,1.33,2.53),
    (.80,1.06,2.09), (.89,.94,1.90), (.945,.81,1.66),
    (.979,.65,1.34), (.995,.44,.91), (1,.085,.075),
]
TAIL_PLAN = [
    (0,-4.21,1.63), (.23,-4.29,1.55), (.58,-4.54,1.28),
    (.83,-4.78,1.04), (.94,-4.94,.82), (.987,-5.09,.53), (1,-5.31,.055),
]

# y, half breadth, keel and deck crown. The closely spaced stations form the
# step underneath; the upper deck remains continuous across the step.
FLOAT = [
    (-2.96,.28,.20,.62), (-2.73,.34,.17,.64), (-1.90,.405,.088,.663),
    (-.62,.473,-.045,.684), (-.51,.48,-.052,.685), (-.50,.48,-.262,.685),
    (.38,.502,-.286,.691), (1.62,.50,-.263,.708), (2.78,.477,-.19,.728),
    (3.65,.424,-.073,.752), (4.19,.353,.066,.77), (4.61,.25,.23,.76),
    (4.83,.14,.40,.715), (4.94,.026,.54,.635),
]


def float_and_struts(g, side, wing_surface, interpolate):
    x = side * 1.48
    section = [(0,0),(-.82,.22),(-1,.30),(-1,.73),(-.89,.89),
               (-.48,.975),(0,1),(.48,.975),(.89,.89),(1,.73),(1,.30),(.82,.22)]
    rings = [[(x+u*w,y,keel+v*(deck-keel)) for u,v in section] for y,w,keel,deck in FLOAT]
    first = len(g.faces)
    g.shell(rings,'Arado float paint',True)
    if 'Pale blue' not in g.materials:
        g.materials.append('Pale blue')
    for row in range(len(rings)-1):
        for edge in (0,1,10,11):
            g.indices[first+row*len(section)+edge] = g.materials.index('Pale blue')
        if FLOAT[row+1][0]-FLOAT[row][0]<.02:
            for edge in (0,1,10,11):
                g.smooth[first+row*len(section)+edge]=False
    def crown(y):
        return interpolate([(v[0],v[3]) for v in FLOAT],y)
    # Raised chine, top access covers and short nonslip treads.
    for edge in (2,10):
        g.tube([ring[edge] for ring in rings],.014,'Arado float paint',6)
    for yy in (-1.77,.50,2.56):
        g.ellipse(x,yy,crown(yy)-.017,.215,.235,.033,'Arado float paint',1,20)
        g.rod((x-.068,yy,crown(yy)+.029),(x+.068,yy,crown(yy)+.029),.014,'Iron',6)
    for yy in (-.23,.03,.29):
        g.box(x+side*.30,yy,crown(yy)-.045,.24,.068,.026,'Non-slip')
    # The short water rudder hangs from the squared-off stern of each float.
    blade = [(-2.97,.54),(-3.10,.56),(-3.22,.40),(-3.30,.15),(-3.23,.04),(-3.00,.085)]
    g.shell([[(x+dx,y,z) for y,z in blade] for dx in (-.034,.034)],'Float lacquer')
    g.rod((x,-2.98,.15),(x,-2.98,.63),.034,'Engine alloy',8)
    # Fore and aft trestles inclining into the lower wing. Streamlined
    # sections keep the supports narrow in front view and broad in profile.
    fore_y, aft_y = 1.88, -.76
    for yy, wy in ((fore_y,1.22),(aft_y,-.91)):
        z = crown(yy)
        foot = (x,yy,z-.016)
        strut(g,foot,(side*.47,wy,1.90),.135)
        strut(g,foot,(side*2.60,wy,wing_surface(side*2.60,wy,True)+.02),.115)
        g.block(x,yy,z-.025,.23,.30,.064,'Float lacquer',.18)
    for yy,wy in ((fore_y,-.91),(aft_y,1.22)):
        g.rod((x,yy,crown(yy)+.02),(side*2.58,wy,wing_surface(side*2.58,wy,True)),
              .013,'Iron',6)
    for i in (0,1,2):
        t=.24+i*.235
        px=x+(side*.47-x)*t
        yy=fore_y+(1.22-fore_y)*t
        zz=crown(fore_y)+(1.90-crown(fore_y))*t
        g.rod((px,yy,zz),(px+side*.27,yy,zz),.027,'Iron',7)


def strut(g, foot, head, chord):
    sections = []
    for point in (foot,head):
        x,y,z=point
        sections.append([(x+chord*u,y+chord*v,z) for u,v in
                         [(0,1),(.30,.63),(.33,.15),(.16,-.62),
                          (0,-1),(-.16,-.62),(-.33,.15),(-.30,.63)]])
    g.shell(sections,'Luftwaffe green',True)


def canopy_rings(interpolate):
    # Sill points land on the same rings as the opening in the fuselage.
    def sill(y):
        w,axis,h=[interpolate([(s[0],s[i]) for s in STATIONS],y) for i in (1,2,3)]
        return w*cos(tau/12),axis+h*.5
    rings=[]
    for y,rise,rake in [(-1.76,.36,.09),(-1.21,.81,.14),(-.69,.84,0),
                        (-.06,.86,0),(.53,.86,0),(.96,.85,0),(1.50,.82,-.40)]:
        w,z=sill(y)
        rings.append([(w*a,y+rake*b,z+rise*b) for a,b in
                      [(-1,0),(-.92,.68),(-.69,.96),(0,1),(.69,.96),(.92,.68),(1,0)]])
    return rings


def wing_joints(g, side, surface, interpolate):
    half_span=6.22
    def point(f,t):
        x=side*half_span*f
        lead=interpolate([(a,y) for a,y,w in WING_PLAN],f)
        chord=interpolate([(a,w) for a,y,w in WING_PLAN],f)
        y=lead-t*chord
        return (x,y,surface(x,y)+.004)
    # Narrow panel lines seated on the airfoil at the folding joint and
    # trailing surfaces. Follow the same stations as the visible wing skin.
    for f in (.27,.55,.89):
        limit=.97 if f==.27 else .76
        for a,b in zip((.05,.18,.34,.65),(.18,.34,.65,limit)):
            g.quad([point(f-.0008,a),point(f+.0008,a),point(f+.0008,b),point(f-.0008,b)],
                   'Arado skin join')
    for (f,_,__),(ff,_,__) in zip(WING_PLAN[2:],WING_PLAN[3:]):
        if ff>.98:
            break
        g.quad([point(f,.773),point(ff,.773),point(ff,.778),point(f,.778)],'Arado skin join')

def wing_root(g, side, surface, interpolate):
    # The fillet spreads over the inner wing, then narrows into the fabric
    # fuselage behind its trailing edge. Both edges follow the adjoining skins.
    rings=[]
    for y,reach,rise in [(1.59,.05,.03),(1.28,.20,.16),(.83,.28,.23),
                         (.24,.36,.27),(-.49,.37,.29),(-1.00,.33,.27),
                         (-1.29,.26,.23),(-1.37,.20,.21)]:
        w,axis,h=[interpolate([(s[0],s[i]) for s in STATIONS],y) for i in (1,2,3)]
        outer=w+reach
        deck=surface(side*outer,y)
        z=deck+rise
        inner=w*max(0,1-((z-axis)/h)**2)**.5
        rings.append([(side*(inner-.012),y,z),
                      (side*(inner+(outer-inner)*.25),y,deck+rise*.42),
                      (side*(inner+(outer-inner)*.58),y,deck+rise*.13),
                      (side*outer,y,deck+.004)])
    g.shell(rings,'Luftwaffe green',True,caps=False,closed=False)
