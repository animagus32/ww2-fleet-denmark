"""Exterior gunhouse shapes and fixed forecastle fittings."""
from math import cos, sin, tau
from fittings import up_launcher, ventilator


def hood_gunhouse(g, z, w, l, h, turret_index):
    # Rounded forward shoulders and roof falling gently towards the bow.
    outline = [(-.64,.94), (.64,.94), (.80,.86), (.94,.65), (1,.40),
               (1,-.55), (.89,-.91), (.64,-1), (-.64,-1), (-.89,-.91),
               (-1,-.55), (-1,.40), (-.94,.65), (-.80,.86)]
    def roof(y):
        return z+h-.065*y
    foot = [(u*w/2,v*l/2,z) for u,v in outline]
    crown = [(x*.98,y*.96,roof(y*.96)) for x,y,_ in foot]
    if turret_index >= 2:
        # The quarterdeck photo shows a softened shoulder and a short bevel
        # into the roof. Keep the face locally straight around the two collars.
        shoulder = [(x*.983,y*.963,roof(y*.963)-.36) for x,y,_ in foot]
        crown = [(x*.938,y*.924,roof(y*.924)) for x,y,_ in foot]
        g.shell([foot,shoulder,crown], 'Splinter shield', caps=False)
    else:
        g.shell([foot,crown], 'Splinter shield', caps=False)
    g.quad(crown,'Upperworks')
    g.quad(foot,'Upperworks')
    # Low rear overhang and the wing-shaped director housing with capped ends.
    g.block(0,-l*.34,z-.46,w*.81,l*.30,.51,'Splinter shield',.22,1)
    cy = -l*.35
    g.block(0,cy,roof(cy)-.06,w*.97,1.54,.76,'Upperworks',.24,.91)
    for s in (-1,1):
        g.block(s*w*.45,cy,roof(cy)+.03,w*.23,1.24,.56,'Splinter shield',.29)
        g.box(s*w*.46,cy+.595,roof(cy)+.20,.70,.08,.26,'Glazing')
    # Flush plate joints, fastener rows and a ladder on the forward face.
    for y in (-l*.19,l*.22):
        g.box(0,y,roof(y),w*.94,.04,.025,'Iron')
        for i in range(-9,10):
            g.ellipse(i*w*.049,y+.12,roof(y+.12),.067,.067,.052,'Upperworks',.8,6)
    for i in range(7):
        gz=z+.34+i*.43
        g.tube([(-.32,l*.463,gz),(-.32,l*.483,gz),(.32,l*.483,gz),(.32,l*.463,gz)],.046,'Iron',6)
    for x in (-w*.33,0,w*.33):
        g.box(x,l*.463,z+h*.48,.35,.19,.14,'Iron')
    if turret_index == 1:
        y = l*.08
        level = roof(y)+.36
        for dx in (-1.4,1.4):
            g.box(dx,y,roof(y)-.16,.20,3.5,.53,'Upperworks')
        g.ellipse(0,y,level,2.24,2.13,.18,'Non-slip',1,36)
        rim=[(2.23*cos(tau*i/36),y+2.12*sin(tau*i/36),level+.16) for i in range(34)]
        g.shell([rim,[(x,yy,zz+.95) for x,yy,zz in rim]],'Splinter shield',caps=False,closed=False)
        up_launcher(g,0,y,level+.18)
        for s in (-1,1):
            g.box(s*2.83,y,level,1.6,2.15,.17,'Non-slip')
            g.block(s*2.85,y,level+.16,1.16,1.52,.74,'Upperworks')


def german_gunhouse(g, ship, z, w, l, h, upper):
    heavy = ship == 'bismarck'
    # Bismarck has a broad, nearly rectangular crown. Eugen's angled side
    # plates rise higher at the centre and run into narrow forward shoulders.
    def ring(half_w, front, rear, cheek, level):
        return [(x*half_w,y,level) for x,y in
                [(-.82,front),(.82,front),(1,front-cheek),(1,-rear+cheek),
                 (.82,-rear),(-.82,-rear),(-1,-rear+cheek),(-1,front-cheek)]]
    base=ring(w*.5,l*.49,l*.51,l*.10,z)
    knee=ring(w*.5,l*.49,l*.51,l*.10,z+h*(.54 if heavy else .44))
    crown=ring(w*(.419 if heavy else .347),l*(.34 if heavy else .32),l*.43,l*.055,z+h)
    g.shell([base,knee,crown],'Upperworks',caps=False)
    g.quad(base,'Upperworks')
    g.quad(crown,'Roof grey' if heavy else 'Splinter shield')
    for y in (-l*.28,l*.18):
        span=w*(.80 if heavy else .66)
        g.box(0,y,z+h,span,.043,.031,'Splinter shield')
        for j in range(-7,8):
            g.ellipse(span*j/15,y+.09,z+h,.057,.057,.044,'Upperworks',.85,6)
    for s in (-1,1):
        # Side housings seat directly against the side plates. Anton's
        # short cover and Bruno's projecting ear are visible from above.
        cy=-l*(.23 if heavy else .26)
        reach=w*(.22 if upper else .044)
        sx=s*(w*.47+reach*.45)
        g.block(sx,cy,z+h*.39,reach+w*.09,l*(.19 if heavy else .17),
                h*.41,'Splinter shield',.20,.91)
        if upper:
            g.box(sx,cy+l*(.088 if heavy else .079),z+h*.51,reach*.61,.095,h*.15,'Iron')
        face_x=s*w*.30
        g.box(face_x,l*.488,z+h*.39,w*.12,.18,h*.19,'Splinter shield')
        # Raised grips on the shoulder, with short feet resting on the plate.
        for j in range(5):
            zz=z+.40+j*.44
            yy=cy+l*.18
            g.tube([(s*w*.494,yy-.23,zz),(s*w*.518,yy-.23,zz),
                    (s*w*.518,yy+.23,zz),(s*w*.494,yy+.23,zz)],.038,'Iron',6)


def forward_deck(g, ship, b_y, beam, height):
    """Fixed deck structures, separate from the moving display turrets."""
    z=height(b_y)
    if ship == 'hood':
        # Upright vent trunks follow the B barbette and terminate below its rim.
        for s in (-1,1):
            for angle in (-.91,-.44,.10,.66):
                x,y=s*5.7*cos(angle),b_y+5.7*sin(angle)
                base=height(y)-.04
                tall=2.65+.48*cos(2*angle)
                g.block(x,y,base,.94,1.04,.68,'Splinter shield',.15,.78)
                g.box(x,y,base+.65,.72,.80,tall-.65,'Upperworks')
                g.block(x,y,base+tall-.05,.86,.95,.33,'Splinter shield')
            x,y=s*6.6,b_y+2.6
            ventilator(g,x,y,height(y),.48)
            # Wing breakwaters at the barbette sides, with tall aft brackets.
            a=(s*6.3,b_y+1.5)
            b=(s*(beam*.42),b_y-2.9)
            rim=[(*a,height(a[1])),(*b,height(b[1]))]
            g.shell([rim,[(x,y-.22,zz+1.31) for x,y,zz in rim]],'Splinter shield',caps=False,closed=False)
            for t in (.17,.51,.84):
                x,y=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
                g.quad([(x,y-.19,height(y)+1.26),(x,y-.88,height(y)),(x,y,height(y))],'Upperworks')
        return
    heavy = ship=='bismarck'
    # Continuation of the shelter deck, rounded around the front of B turret.
    w=beam*(.288 if heavy else .37)
    radius=w*(.58 if heavy else .60)
    aft=b_y-(21 if heavy else 18)
    deck_z=z+(3.42 if heavy else 3.05)
    plan=[(-w,aft),(w,aft),(w,b_y-3.8)]
    plan.extend((radius*cos(i*tau/32),b_y+radius*sin(i*tau/32)) for i in range(17))
    plan.append((-w,b_y-3.8))
    g.prism(plan,min(height(aft),z)-.2,deck_z,'Upperworks')
    g.prism(plan,deck_z,deck_z+.16,'Non-slip')
    for s in (-1,1):
        for dy in (-5,-8.4,-11.8):
            x=s*(w+.04)
            g.rod((x,b_y+dy,deck_z-.82),(x+s*.08,b_y+dy,deck_z-.82),
                  .20 if heavy else .15,'Iron',12)
        g.rail([(s*(w-.22),aft+.4,deck_z+.16),(s*(w-.22),b_y-4.0,deck_z+.16)],.82)
        # Watertight door and grab rail along the return of the deckhouse.
        yy=b_y-7
        g.block(s*(w+.07),yy,height(yy)+.12,.17,.93,1.83,'Splinter shield',.18)
        g.rod((s*(w+.18),yy-.18,height(yy)+1.01),
              (s*(w+.18),yy+.18,height(yy)+1.01),.045,'Iron',7)
        for dz in (.83,1.45):
            g.rod((s*(w+.11),yy-5,z+dz),(s*(w+.11),yy-1.3,z+dz),.05,'Painted edge',6)
        # Paired upright cowls on the curved face below Eugen's higher turret.
        if not heavy:
            x=s*radius*.39
            yy=b_y+radius*.925
            base=height(yy)
            g.block(x,yy,base-.04,.87,.68,deck_z-base-.44,'Upperworks',.15)
            g.block(x,yy,deck_z-.66,1.02,.90,.56,'Splinter shield')
            g.box(x,yy+.44,deck_z-.54,.69,.11,.25,'Iron')
        y=b_y+8.8
        x=s*(radius+1.05)
        # Low coamed skylights on Bismarck; smaller flush hatch covers on Eugen.
        for dy in (0,3):
            base=height(y+dy)-.035
            g.block(x,y+dy,base,1.35,1.85,.31,'Splinter shield',.10,1)
            g.box(x,y+dy,base+.29,1.32,1.79,.10,'Non-slip')
            if heavy:
                for dx in (-.32,.32):
                    g.box(x+dx,y+dy,base+.39,.46,1.36,.08,'Glazing')


def eugen_spray_screen(g, a_y, height):
    # Low screen sweeping around the base of Anton on Berger's 1:350 model.
    foot=[]
    for i in range(25):
        angle=tau*(i/24*.63-.065)
        x,y=5.3*cos(angle),a_y+6.65*sin(angle)
        foot.append((x,y,height(y)-.04))
    lip=[(x,y,z+.78) for x,y,z in foot]
    g.shell([foot,lip],'Splinter shield',caps=False,closed=False)
    g.tube(lip,.067,'Painted edge',6)
    for x,y,z in foot[2:-2:4]:
        g.quad([(x,y,z+.73),(x*.92,a_y+(y-a_y)*.92,z),(x,y,z)],'Upperworks')


def fabric_collar(g, x, face_at_height, end, z, radius, material):
    rings=[]
    for t,scale in [(0,1.57),(.12,1.65),(.32,1.42),(.46,1.52),(.70,1.18),(.82,1.26),(1,1.13)]:
        ring=[]
        for i in range(24):
            a=tau*i/24
            pleat=1+.075*sin(6*a+t*3)
            zz=z+radius*scale*pleat*sin(a)-.13*(1-t)*sin(t*tau/2)
            start=face_at_height(zz)-.12
            ring.append((x+radius*scale*pleat*cos(a),start+(end-start)*t,zz))
        rings.append(ring)
    g.shell(rings,material,True)
