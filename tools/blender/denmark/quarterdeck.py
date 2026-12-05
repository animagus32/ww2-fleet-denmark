"""Visible stern fittings of the four May 1941 exhibition miniatures."""
from math import cos, pi, sin, tau

from fittings import ladder, up_launcher, ventilator


def hood_x_fittings(g, z, width, length, height):
    # The Foeth model and spring photograph show two separate grids along
    # the same turret edge. The grid beside the director was shortened.
    roof = z + height
    for start, cells in ((-length * .33, 2), (.85, 3)):
        for cell in range(cells):
            y = start + cell * 1.04
            outer = width * .514
            inner = outer - 1.05
            level = roof + .42 - .065 * y
            a, b = (inner, y, level), (outer, y, level)
            c, d = (outer, y+1.04, level-.068), (inner, y+1.04, level-.068)
            for p, q in ((a,b),(b,c),(d,a),(a,c),(b,d)):
                g.rod(p, q, .067, 'Painted edge', 6)
            if cell == cells-1:
                g.rod(c, d, .067, 'Painted edge', 6)
            g.rod((inner,y,level-.53), b, .075, 'Upperworks', 6)
    rear = -length * .484
    for x in (-2.15, 2.15):
        g.block(x, rear, z+.28, .52, .55, height-.32, 'Upperworks', .15)
        g.box(x, rear-.26, roof-.47, .36, .09, .24, 'Iron')
    g.block(0, rear-.51, roof-.25, 1.50, 1.38, .16, 'Non-slip', .10)
    for side in (-1, 1):
        g.rod((side*.58,rear,z+height-1.23), (side*.58,rear-1.13,roof-.24),
              .082, 'Splinter shield', 7)


def hood_rear_screens(g, height):
    # The end screens under the boat deck have open rectangular bays above
    # the lower bulkhead. The port opening is wider in the Association photos.
    end, front, top = -61.8, -54.8, 11.62
    deck = 8.52
    for side in (-1,1):
        inner, outer = 6.1, 11.63
        x = side*(inner+outer)/2
        width = outer-inner
        mid = (front+end)/2
        floor = min(height(end),height(front))-.14
        g.box(x,mid,floor,width,front-end,deck-floor,'Upperworks')
        g.box(x,mid,deck,width,front-end,.13,'Non-slip')
        g.box(side*inner,mid,deck,.17,front-end,top-deck,'Upperworks')
        g.box(x,front-.1,deck,width,.20,top-deck,'Upperworks')
        edge = .38 if side < 0 else .84
        g.box(side*(outer-edge/2),end+.1,deck,edge,.21,top-deck,'Upperworks')
        g.box(side*(inner+.43),end+.1,deck,.86,.21,top-deck,'Upperworks')
        g.box(x,end+.1,top-.37,width,.21,.37,'Upperworks')
        g.box(side*outer,front-1.8,deck,.18,3.6,top-deck,'Upperworks')
        g.box(x,mid,top-.08,width+.23,front-end+.16,.19,'Splinter shield')
        for dx in (inner+1.02,outer-.85):
            g.rod((side*dx,end,deck-1.01),(side*dx,end-.08,deck-1.01),
                  .21,'Iron',12)
        # Hooded vent and ladder fixed against the lower end screen.
        g.block(side*(outer-1.51),end-.24,deck-1.33,.86,.60,.91,'Splinter shield',.12)
        g.box(side*(outer-1.51),end-.54,deck-1.16,.70,.04,.59,'Iron')
        ladder(g,side*(inner+1.09),end-.16,height(end),deck-height(end)+.18)


def wales_y_fittings(g, roof):
    # Two separate positions across the wide rear half of the roof (FH1153).
    for x in (-3.44, 3.44):
        y = -2.85
        g.block(x,y,roof-.01,4.26,4.04,.18,'Non-slip',.25,1)
        outline = [(-.65,1),(-1,.68),(-1,-.73),(-.71,-1),(.71,-1),
                   (1,-.73),(1,.67),(.65,1)]
        rim = [(x+2.08*u,y+1.95*v,roof+.17) for u,v in outline]
        top = [(xx,yy,zz+.81) for xx,yy,zz in rim]
        g.shell([rim,top],'Splinter shield',closed=False,caps=False)
        g.tube(top,.066,'Painted edge',6)
        up_launcher(g,x,y,roof+.18)


def deck_hatch(g, x, y, z, width, length, raised=False):
    lip = .48 if raised else .19
    g.block(x,y,z-.045,width,length,lip,'Upperworks',.10,1)
    for side in (-1, 1):
        xx = x+side*width*.245
        g.box(xx,y,z+lip-.055,width*.473,length*.97,.095,'Non-slip')
        g.tube([(xx-.12,y,z+lip+.035),(xx-.12,y,z+lip+.13),
                (xx+.12,y,z+lip+.13),(xx+.12,y,z+lip+.035)],.032,'Iron',6)


def aft_gallery(g, ship, y, high, height):
    heavy = ship == 'bismarck'
    radius = 8.72 if heavy else 5.13
    front = y + (17.7 if heavy else 11.7)
    deck = height(y) + high - (.89 if heavy else .56)
    # Rounded end of the deckhouse around Caesar, tapering toward the stern.
    outline = [(-radius,front),(-radius,y+.7)]
    outline.extend((radius*cos(pi+i*pi/28), y+.7+radius*sin(pi+i*pi/28))
                   for i in range(1,29))
    outline.append((radius,front))
    g.prism(outline,height(y)-.18,deck,'Upperworks')
    g.prism(outline,deck,deck+.16,'Teak' if heavy else 'Non-slip')
    rail = [(x*.988,yy,deck+.16) for x,yy in outline]
    g.rail(rail,.82,2.18)
    for side in (-1, 1):
        x = side*radius
        for dy in (1.65,4.20,6.75):
            yy = y+dy
            g.rod((x-side*.07,yy,deck-.89),(x+side*.08,yy,deck-.89),
                  .225 if heavy else .17,'Iron',12)
        # Projecting doorframe with dogs and a shallow eave.
        yy = y + 3.0
        g.block(x,yy,height(yy)+.13,.24,.94,1.80,'Splinter shield',.10)
        g.box(x,yy,height(yy)+1.92,.42,1.12,.10,'Painted edge')
        g.rod((x+side*.14,yy-.25,height(yy)+1.02),
              (x+side*.14,yy+.05,height(yy)+1.02),.045,'Iron',6)
        if heavy:
            # The rails turn into a solid waist abaft the side deck on the
            # 1:100 miniature. The outboard reels sit against that return.
            wall = [(x,y+1.0,deck+.16),(x,y+7.8,deck+.16)]
            g.shell([wall,[(xx,v,h+.74) for xx,v,h in wall]],
                    'Splinter shield',caps=False,closed=False)
            yy, xx = y+1.1, x+side*.85
            base = height(yy)
            for end in (-.58,.58):
                g.block(xx,yy+end,base-.04,1.08,.21,.78,'Splinter shield',.12)
                g.rod((xx,yy+end-.06,base+.80),(xx,yy+end+.06,base+.80),
                      .68,'Iron',18)
            g.rod((xx,yy-.54,base+.80),(xx,yy+.54,base+.80),.49,'Flax webbing',18)
    ladder(g,0,y+.68-radius-.06,height(y),deck-height(y)+.17)


def quarterdeck(g, ship, length, turrets, height):
    y = turrets[-1][0]
    if ship in ('bismarck','eugen'):
        cy, _, high = turrets[-2]
        aft_gallery(g,ship,cy,high,height)
    if ship == 'hood':
        hood_rear_screens(g,height)
        # Centreline hatch immediately abaft Y and two vents visible in Eaves.
        deck_hatch(g,0,y-8.15,height(y-8.15),2.2,2.38)
        deck_hatch(g,-3.45,-61.7,height(-61.7),1.45,2.30)
        for x, yy, radius in ((0,y-15.2,.81),(-3.3,y-17.8,.48),(2.1,y-9.5,.40)):
            ventilator(g,x,yy,height(yy)-.025,radius)
        # Aft fairlead lip at the quarterdeck centreline.
        yy = -length*.479
        lip = [(1.01*cos(i*tau/26),yy+.56*sin(i*tau/26),height(yy)+.07) for i in range(27)]
        g.ellipse(0,yy,height(yy)-.03,1.01,.56,.10,'Iron',1,26)
        g.tube(lip,.12,'Splinter shield',8)
    elif ship == 'wales':
        # Broad working deck under the four barrels; low coamings outboard.
        for side in (-1,1):
            for dy in (-2.2,3.5):
                yy = y + dy
                deck_hatch(g,side*8.77,yy,height(yy),1.04,1.43)
        # Low enclosed after position on the May kit's quarterdeck plan.
        yy = -length*.443
        outline = [(-1.58,yy-2.95),(1.58,yy-2.95),(1.77,yy+2.20),
                   (1.18,yy+2.93),(-1.18,yy+2.93),(-1.77,yy+2.20)]
        z = height(yy)
        g.prism(outline,z-.12,z+.14,'Non-slip')
        rim = [(*p,z+.13) for p in outline]
        g.shell([rim,[(x,v,h+.78) for x,v,h in rim]],'Splinter shield',caps=False)
        g.ellipse(0,yy+.82,z+.14,.82,.82,.48,'Upperworks',.93,20)
        g.block(0,yy+.82,z+.61,1.17,1.52,.66,'Upperworks')
        g.rod((0,yy+.40,z+1.12),(0,yy-1.72,z+1.34),.094,'Iron',10)
    elif ship == 'bismarck':
        # Van Beek's stern close-up shows two large rectangular covers just
        # abaft Dora, then two reels standing across the quarterdeck.
        for side in (-1,1):
            yy = y-10.4
            deck_hatch(g,side*4.35,yy,height(yy),2.38,3.32,raised=True)
            for dy in (-13.1,-17.4):
                yy = y+dy
                deck_hatch(g,side*2.45,yy,height(yy),.87,1.67)
    else:
        # Keep the narrow cruiser quarterdeck open between isolated hatches.
        for x, dy, w, l in ((0,-9.1,1.43,1.93),(2.80,-16.8,1.1,1.47),
                            (-2.8,-16.8,1.1,1.47),(0,-21.7,1.37,2.02)):
            deck_hatch(g,x,y+dy,height(y+dy),w,l)
