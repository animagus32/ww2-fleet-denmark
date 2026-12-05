"""Aircraft profiles follow Ar 196 A and Walrus Mk I museum and model views."""
from math import pi,tau,sin,cos,sqrt
from mesh import Mesh
from hinges import split_tail
import arado
from finishes import WALRUS_RIB_PITCH

def fuselage(g,stations,mat,boat=False):
    rings=[]
    for y,w,z,h in stations:
        ring=[]
        for i in range(36):
            angle=tau*i/36
            xx=w*cos(angle); zz=h*sin(angle)
            if boat and zz<0:zz=-h*(1-abs(cos(angle))*.58)
            height=z+zz
            if boat and .34<=y<=2.6 and zz>0:
                inset=max(0,min(1,(1-abs(xx)/.66)*4))
                height=min(height,1.82-.38*inset)
            elif not boat and zz>.5*h:
                # The decking meets each end of the cockpit in a shallow arch.
                # Carry that arch into the next station instead of cutting a notch.
                crown=interpolate(arado.DORSAL_HEIGHT,y)
                height=z+.5*h+(min(z+h,crown)-z-.5*h)*(2*zz/h-1)
            ring.append((xx,y,height))
        rings.append(ring)
    start=len(g.faces)
    g.shell(rings,mat,True)
    for i in range(len(stations)-1):
        for j in range(36):
            underside=sin(tau*(j+.5)/36)<(-.42 if boat else -.36)
            fabric=not boat and stations[i+1][0]<=-1.7
            skin=('Wing cloth pale' if fabric else 'Pale blue') if underside else ('Tail cloth green' if fabric else mat)
            if skin not in g.materials:g.materials.append(skin)
            g.indices[start+i*36+j]=g.materials.index(skin)
    if not boat:
        # Remove the roof strip between the cockpit longerons, leaving a real
        # aperture. The full rings at the ends blend into foredeck and spine.
        for row in reversed(range(len(stations)-1)):
            if arado.COCKPIT[0]<=stations[row][0] and stations[row+1][0]<=arado.COCKPIT[1]:
                opening=slice(start+row*36+3,start+row*36+15)
                for values in (g.faces,g.indices,g.smooth):
                    del values[opening]
        for y in arado.COCKPIT:
            row=next(i for i,station in enumerate(stations) if station[0]==y)
            rim=rings[row][3:16]
            g.quad([*rim,(rim[-1][0],y,2.23),(rim[0][0],y,2.23)],'Cockpit lining')
        arado_skin_joints(g,rings,stations)

def arado_skin_joints(g,rings,stations):
    # Transfer each join and its fasteners from the actual skin facets.
    def skin(row,y,index,lift):
        t=(y-stations[row][0])/(stations[row+1][0]-stations[row][0])
        lower,upper=rings[row],rings[row+1]
        i=int(index);f=index-i
        a,b=i%36,(i+1)%36
        angle=tau*index/36
        x=(lower[a][0]*(1-f)+lower[b][0]*f)*(1-t)+(upper[a][0]*(1-f)+upper[b][0]*f)*t
        z=(lower[a][2]*(1-f)+lower[b][2]*f)*(1-t)+(upper[a][2]*(1-f)+upper[b][2]*f)*t
        return (x+lift*cos(angle),y,z+lift*sin(angle))
    for y in (-1.51,-.48,.37,1.76,2.49):
        row=next(i for i in range(len(stations)-1) if stations[i][0]<=y<stations[i+1][0])
        for i in (*range(0,15),*range(21,36)):
            if arado.COCKPIT[0]<y<arado.COCKPIT[1] and 3<=i<15:
                continue
            g.quad([skin(row,y+dy,j,.0045) for dy,j in
                    [(-.004,i),(-.004,i+1),(.004,i+1),(.004,i)]],'Arado skin join')
            for direction in (-1,1):
                cy=y+direction*.022
                ci=i+.34+(direction+1)*.15
                center=skin(row,cy,ci,.006)
                edge=[skin(row,cy+.009*cos(a*tau/6),ci+.082*sin(a*tau/6),.0048) for a in range(6)]
                for a,b in zip(edge,edge[1:]+edge[:1]):
                    g.quad([center,a,b],'Arado rivet head')

SECTIONS=[(0,.94),(.24,1),(.55,.89),(.83,.72),(.94,.57),(.988,.31),(1,.045)]
AIRFOIL=[(0,0),(.05,.062),(.18,.098),(.34,.11),(.65,.066),(.97,.008),(1,0)]
UNDERSIDE=[(0,0),(.07,-.025),(.31,-.033),(.72,-.018),(1,0)]

def interpolate(points,x):
    for (a,v),(b,w) in zip(points,points[1:]):
        if x<=b:return v+(w-v)*max(0,(x-a)/(b-a))
    return points[-1][1]

def wing(g,span,chord,y,z,upper,lower,sweep=.55,dihedral=.22,plan=None):
    fabric=upper in ('Wing cloth grey','Walrus upper wing')

    def rib_relief(x,t,below):
        if not fabric:return 0
        crown=(.5+.5*cos(tau*x/WALRUS_RIB_PITCH))**4
        tension=max(0,sin(pi*t))**1.4
        tape=.0019*crown
        sag=.0057*(1-crown)
        return tension*(sag-tape)*(.60 if below else -1)

    if plan:
        leads=[(f,lead) for f,lead,width in plan]
        chords=[(f,width) for f,lead,width in plan]
    def section(f):
        if plan:
            return interpolate(leads,f),interpolate(chords,f)
        return y+chord*.5-f**1.6*sweep,interpolate(SECTIONS,f)*chord

    def surface(x,along,lower_face=False):
        f=abs(2*x/span)
        lead,width=section(f)
        profile=UNDERSIDE if lower_face else AIRFOIL
        t=(lead-along)/width
        return z+dihedral*f+interpolate(profile,t)*width+rib_relief(x,t,lower_face)

    fractions={row[0] for row in (plan or SECTIONS)}
    if fabric:
        spacing=WALRUS_RIB_PITCH/8
        fractions.update(i*spacing/(span/2) for i in range(1,int((span/2)/spacing)+1))
    fractions=sorted(fractions)
    for side in [-1,1]:
        rings=[]
        for fraction in fractions:
            lead,width=section(fraction)
            x=side*span/2*fraction
            base=z+dihedral*fraction
            coords=[(0,0),(.05,.062),(.18,.098),(.34,.11),(.65,.066),(.97,.008),(1,0),(.72,-.018),(.31,-.033),(.07,-.025)]
            rings.append([(x,lead-t*width,base+h*width+rib_relief(x,t,k>=6))
                          for k,(t,h) in enumerate(coords)])
        start=len(g.faces)
        if fabric or plan:
            g.shell(rings,upper,smooth=True,caps=bool(plan))
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            for k in range(len(a)):
                mat=upper if k<6 else lower
                if not fabric and j in (2,4) and k in (2,3,4) and upper=='Luftwaffe green':
                    mat='Maritime green'
                if upper=='Luftwaffe green' and fractions[j]>=.27 and k in (5,6):
                    mat='Tail cloth green' if k==5 else 'Wing cloth pale'
                if fabric or plan:
                    if mat not in g.materials:g.materials.append(mat)
                    g.indices[start+j*len(a)+k]=g.materials.index(mat)
                else:
                    n=(k+1)%len(a)
                    g.quad([a[k],a[n],b[n],b[k]],mat)
    return surface

def canopy(g,y,z,half,depth,height,open_aft=False):
    if open_aft:
        rings=arado.canopy_rings(interpolate)
    else:
        stations=[(-.5,.80,.35),(-.33,.99,.95),(-.10,1,1),(.15,1,1),(.32,.97,.93),(.50,.77,.21)]
        rings=[[(half*width*a,y+depth*t,z+height*rise*b) for a,b in
                [(-1,0),(-.96,.61),(-.65,.97),(0,1),(.65,.97),(.96,.61),(1,0)]]
               for t,width,rise in stations]
    frame='Luftwaffe green' if open_aft else 'Air sea grey'
    for i,ring in enumerate(rings):
        if i==0 and open_aft:continue
        for a,b in zip(ring,ring[1:]):g.rod(a,b,.021,frame,7)
    for side in (0,6):
        for a,b in zip(rings,rings[1:]):
            g.rod(a[side],b[side],.026,'Canopy seal',8)
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(6):
            if not (i==0 and open_aft):g.quad([a[j],b[j],b[j+1],a[j+1]],'Canopy glass')
        for j in [0,2,4,6]:
            if i!=0 or j in (0,6) or not open_aft:g.rod(a[j],b[j],.016,frame,6)
    if open_aft:
        for side in (0,6):
            rail=[(x*1.01,yy,zz+.033) for x,yy,zz in (r[side] for r in rings)]
            g.tube(rail,.023,'Machined rim',7)
        # The rear bay is open above the coaming; its aft bulkhead joins the lining.
        rail=rings[0]
        _,yy,zz=rail[0]
        g.block(0,yy,zz-.35,half*1.63,.12,.42,'Cockpit lining',.16)
    for ring in ([rings[-1]] if open_aft else [rings[0],rings[-1]]):
        g.quad(ring,'Canopy glass')
    g.block(0,y,z-.37,half*1.60,depth*.83,.035,'Cockpit lining',.22)
    for side in (-1,1):
        g.block(side*half*.81,y,z-.35,.043,depth*.72,.32,'Cockpit lining',.18)
        for dy in (-.23,0,.22):
            g.rod((side*half*.785,y+depth*dy,z-.31),(side*half*.80,y+depth*dy,z-.012),.017,frame,6)
    seats=[(0,y-.20*depth),(0,y+.16*depth)] if open_aft else [(-half*.40,y),(half*.40,y)]
    for x,yy in seats:
        facing=-1 if open_aft and yy<y else 1
        g.ellipsoid(x,yy,z-.165,.165,.201,.055,'Seat leather',14)
        g.ellipsoid(x,yy-facing*.177,z+.009,.16,.045,.227,'Seat leather',14)
        g.rod((x,yy+facing*.21,z-.29),(x,yy+facing*.16,z+.012),.020,'Engine alloy',9)
        g.rod((x-.054,yy+facing*.16,z+.018),(x+.054,yy+facing*.16,z+.018),.019,'Charcoal',8)
    panel_y=y+depth*.31
    g.block(0,panel_y,z+.05,half*1.48,.12,.25,'Cockpit lining',.20)
    for j in range(5):
        xx=(j-2)*half*.229
        g.rod((xx,panel_y-.052,z+.214),(xx,panel_y-.083,z+.214),.049,'Machined rim',14)
        g.rod((xx,panel_y-.079,z+.214),(xx,panel_y-.087,z+.214),.038,'Charcoal',14)
        g.rod((xx-.015,panel_y-.089,z+.202),(xx+.015,panel_y-.089,z+.227),.003,'White',5)
    for xx,yy in seats:
        facing=-1 if open_aft and yy<y else 1
        for side in (-1,1):
            g.rod((xx+side*.096,yy-facing*.114,z+.191),(xx+side*.071,yy-facing*.139,z-.098),.016,'Flax webbing',7)

def engine(g,y,z,radius,pusher):
    sign=-1 if pusher else 1
    face=y+sign*.39
    if pusher:
        g.ellipsoid(0,y,z,radius*.72,.48,radius*.72,'Air sea grey',24)
    else:
        contour=[(-.41,.90),(-.34,1),(.19,1.015),(.34,.96),(.40,.86),(.38,.78),(.22,.77)]
        rings=[[(sin(tau*j/40)*radius*r,y+d,z+cos(tau*j/40)*radius*r) for j in range(40)] for d,r in contour]
        g.shell(rings,'Arado cowling',True,caps=False)
    g.rod((0,face-sign*.20,z),(0,face-sign*.17,z),radius*.74,'Charcoal',28)
    for i in range(9):
        a=tau*i/9
        def radial(r,dy=0):return (sin(a)*r,face-sign*(.14+dy),z+cos(a)*r)
        g.rod(radial(.16),radial(radius*.87),.089,'Engine alloy',12,.109)
        for j in range(5 if pusher else 8):
            rr=radius*(.41+j*(.081 if pusher else .052))
            g.rod(radial(rr),radial(rr+.015),.121,'Machined rim' if pusher else 'Gun steel',12)
        if not pusher:
            for side in (-1,1):
                def pushrod(r,offset):
                    x,y,z0=radial(r)
                    return (x+side*offset*cos(a),y+.096,z0-side*offset*sin(a))
                g.rod(pushrod(.19,.033),pushrod(radius*.81,.078),.017,'Engine alloy',8)
        if not pusher:
            g.ellipsoid(sin(a)*radius*.97,y-.035,z+cos(a)*radius*.97,.087,.228,.078,'Luftwaffe green',12)
    g.ellipsoid(0,face,z,.245,.172,.245,'Engine alloy',18)
    axis=y+sign*.57
    if pusher:
        g.ellipsoid(0,axis,z,.176,.192,.176,'Machined rim',16)
    else:
        spinner=[[(r*cos(tau*j/32),axis+dy,z+r*sin(tau*j/32)) for j in range(32)]
                 for dy,r in [(-.095,.22),(.02,.304),(.11,.30),(.21,.252),(.32,.15),(.365,.035)]]
        g.shell(spinner,'Arado cowling',True)
        # Individual cowling flaps overlap the firewall fairing.
        for j in range(16):
            a,b=tau*(j+.06)/16,tau*(j+.94)/16
            g.quad([(r*radius*sin(t),y+dy,z+r*radius*cos(t))
                    for t,dy,r in [(a,-.295,1.005),(b,-.295,1.005),
                                   (b,-.49,1.018),(a,-.49,1.018)]],'Arado cowling')
    for side in (-1,1):
        g.rod((side*radius*.66,y-.22,z-.22),(side*radius*.92,y-.51,z-.26),.086,'Exhaust bronze',12)
    return axis

def propeller(col,y,z,blades):
    g=Mesh()
    for i in range(blades):
        a=tau*i/blades+.19
        rings=[]
        if blades==3:
            profile=[(.15,.05,.00),(.32,.069,.018),(.55,.114,.042),(.87,.16,.07),
                     (1.13,.154,.084),(1.32,.113,.095),(1.44,.060,.097),(1.47,.013,.097)]
            edges=[(-1,0),(-.68,.029),(0,.036),(.69,.023),(1,0),(.54,-.025),(-.58,-.026)]
        else:
            profile=[(.15,.065,.0),(.47,.136,.028),(.92,.145,.055),(1.23,.095,.075),(1.29,.027,.075)]
            edges=[(-1,0),(-.7,.037),(1,0),(.75,-.035)]
        for r,w,pitch in profile:
            rings.append([(r*sin(a)+s*w*cos(a),dy+pitch*s,r*cos(a)-s*w*sin(a)) for s,dy in edges])
        g.shell(rings,'Charcoal',True)
    ob=g.finish('Propeller',col);ob.location=(0,-y,z)

def insignia(g,point,radius,british,location):
    # Project the insignia onto the real wing/fuselage cross section. Separate
    # adjacent rings avoid stacked, flat disks floating above the leading edge.
    if british:
        rings={'upper':[(1,'Roundel blue'),(.40,'Red')],
               'lower':[(1,'Roundel blue'),(.60,'White'),(.20,'Red')],
               'side':[(1,'Signal yellow'),(5/7,'Roundel blue'),(3/7,'White'),(1/7,'Red')]}[location]
        for j,(outer,mat) in enumerate(rings):
            inner=rings[j+1][0] if j+1<len(rings) else 0
            steps=max(1,round((outer-inner)*radius/.065))
            for band in range(steps):
                r0=outer+(inner-outer)*band/steps
                r1=outer+(inner-outer)*(band+1)/steps
                for k in range(48):
                    a=k*tau/48;b=(k+1)*tau/48
                    def at(angle,r):return point(radius*r*cos(angle),radius*r*sin(angle))
                    face=[at(a,r0),at(b,r0),at(b,r1)]
                    if r1>1e-6:face.append(at(a,r1))
                    g.quad(face,mat)
    else:
        edges=sorted({-1,-.87,-.37,-.205,0,.205,.37,.87,1,*[i/10 for i in range(-10,11)]})
        for x,xx in zip(edges,edges[1:]):
            for y,yy in zip(edges,edges[1:]):
                u,v=abs((x+xx)/2),abs((y+yy)/2)
                if min(u,v)>.37:continue
                mat='Black' if min(u,v)<.205 or max(u,v)>.87 else 'White'
                g.quad([point(a*radius,b*radius) for a,b in [(x,y),(xx,y),(xx,yy),(x,yy)]],mat)

def wing_mark(g,surface,x,y,r,british,lower=False):
    offset=-.012 if lower else .012
    def point(u,v):
        return (x+u,y+v,surface(x+u,y+v,lower)+offset)
    insignia(g,point,r,british,'lower' if lower else 'upper')

def side_mark(g,stations,s,y,z,r,british):
    def point(u,v):
        t=y+u;height=z+v
        w,axis,h=[interpolate([(row[0],row[i]) for row in stations],t) for i in (1,2,3)]
        width=w*sqrt(max(.035,1-((height-axis)/h)**2))
        if british and height<axis:width=max(0,min(w,(height-axis+h)*w/(.58*h)))
        return (s*(width+.019),t,height)
    insignia(g,point,r,british,'side')

def build_aircraft(id,col):
    g=Mesh();walrus=id=='walrus'
    main='Air sea grey' if walrus else 'Luftwaffe green'
    if walrus:
        stations=[(-6.84,.065,1.18,.16),(-6.04,.31,1.16,.47),(-4.25,.49,1.07,.60),
            (-1.8,.74,.88,.76),(-.34,.89,1,.95),(.42,.89,1,.99),(1.65,.88,1.04,1.03),
            (2.57,.8,1.02,.93),(3.58,.66,1.0,.84),(4.62,.11,1.02,.42)]
        fuselage(g,stations,main,True)
        # Planing step, chine and separate forward cockpit coaming.
        g.block(0,.53,.11,1.42,2.78,.23,'Pale blue',.35,.94)
        canopy(g,1.54,1.79,.67,2.13,.72)
        for center,rx,ry in [(3.29,.385,.423),(-2.63,.321,.406)]:
            rings=[]
            for factor,lift in [(1,.017),(.94,.060),(.87,.045),(.85,.024)]:
                ring=[]
                for j in range(32):
                    a=tau*j/32;xx=rx*factor*cos(a);yy=center+ry*factor*sin(a)
                    w,axis,h=[interpolate([(r[0],r[i]) for r in stations],yy) for i in (1,2,3)]
                    ring.append((xx,yy,axis+h*sqrt(max(0,1-(xx/w)**2))+lift))
                rings.append(ring)
            g.shell(rings,'Air sea grey',True,caps=False)
            xx,yy,zz=rings[-1][0]
            axis=interpolate([(r[0],r[2]+r[3]) for r in stations],center)
            for j in range(32):
                g.quad([(0,center,axis+.04),rings[-1][j],rings[-1][(j+1)%32]],'Cockpit lining')
        lower=wing(g,13.45,2.65,-.18,1.07,'Wing cloth grey','Walrus lower wing',.32,.11)
        upper=wing(g,13.97,2.69,.08,3.95,'Walrus upper wing','Wing cloth pale',.34,.10)
        for s in [-1,1]:
            for x in [2.65,5.58]:
                for y in [-.9,.79]:
                    a=(s*x,y-.13,lower(s*x,y-.13)-.01);b=(s*(x+.25),y+.16,upper(s*(x+.25),y+.16,True)+.02)
                    g.rod(a,b,.048,main,8)
                g.rod((s*x,-.95,1.36),(s*(x+.25),.89,4.03),.014,'Iron',5)
            for x0,x1 in [(2.65,5.86),(.65,2.90)]:
                for y in [-.77,.72]:
                    g.rod((s*x0,y,1.37),(s*x1,y+.08,4.0),.014,'Iron',5)
            for yy in [-.42,.65]:g.rod((s*.86,yy,1.67),(s*.40,yy-.38,2.97),.079,main)
            fuselage_shift(g,s*5.42,-.08,.45,2.24,.38,.47)
            for yy in [-.60,.48]:g.rod((s*5.42,yy,.64),(s*5.42,yy,1.24),.058,main)
            # Retracted amphibious wheels visible along the boat hull.
            g.rod((s*.78,1.05,1.07),(s*1.03,1.05,1.07),.43,'Charcoal',22)
            g.rod((s*1.03,1.05,1.07),(s*1.065,1.05,1.07),.21,'Splinter shield',16)
            side_mark(g,stations,s,-3.08,1.19,.34,True)
        axis=engine(g,-.15,3.11,.62,True);propeller(col,axis,3.11,4)
    else:
        stations=arado.STATIONS
        fuselage(g,stations,main)
        canopy(g,-.13,2.63,.565,3.26,.85,open_aft=True)
        upper=wing(g,12.44,3.03,.14,1.82,main,'Pale blue',dihedral=.28,plan=arado.WING_PLAN)
        for s in (-1,1):
            arado.float_and_struts(g,s,upper,interpolate)
            arado.wing_joints(g,s,upper,interpolate)
            arado.wing_root(g,s,upper,interpolate)
            wing_mark(g,upper,s*4.14,.28,.74,False)
            wing_mark(g,upper,s*4.14,.03,.74,False,True)
            side_mark(g,stations,s,-3.28,2.13,.43,False)
        axis=engine(g,3.03,2.31,.815,False);propeller(col,axis,2.31,3)
    tail=-5.91 if walrus else -5.48
    base=1.4 if walrus else 1.96
    tail_height=base+1.27 if walrus else base+.25
    tailplane=Mesh()
    wing(tailplane,5.36 if walrus else 4.45,1.27,tail,tail_height,
         'Wing cloth grey' if walrus else main,'Wing cloth pale' if walrus else 'Pale blue',.38,.06,plan=None if walrus else arado.TAIL_PLAN)
    split_tail(tailplane.finish('Stabilizer',col),col,(0,-tail+.29,tail_height+.035),'elevator',[1,0,0])
    if walrus:
        for side in (-1,1):
            g.rod((side*.28,tail+.24,base+.05),(side*1.64,tail+.08,tail_height+.04),.052,main,8)
    rings=[]
    profile=([(0,1.05,-.57),(.45,.77,-.64),(1.25,.29,-.64),(1.66,-.10,-.54),(1.74,-.26,-.42)] if walrus
             else [(0,1.57,-.54),(.32,1.23,-.57),(.72,.91,-.58),(1.39,.61,-.56),
                   (1.78,.43,-.48),(1.99,.28,-.34),(2.10,.13,-.20),(2.13,.02,-.11)])
    for h,fwd,aft in profile:
        rings.append([(-.065,tail+fwd,base+h),(.065,tail+fwd,base+h),(.045,tail+aft,base+h),(-.045,tail+aft,base+h)])
    fin=Mesh()
    fin.shell(rings,'Wing cloth grey' if walrus else 'Tail cloth green')
    split_tail(fin.finish('Fin',col),col,(0,-tail+.31,base+.85),'rudder',[0,1,0])
    mast_foot=(0,1.35,2.41) if walrus else (0,1.10,3.46)
    mast_top=(0,1.32,3.74) if walrus else (0,.94,4.09)
    g.rod(mast_foot,mast_top,.031,'Iron')
    g.rod(mast_top,(0,tail-.24,base+(1.66 if walrus else 2.00)),.009,'Iron',5)
    g.finish('Airframe, glazing, floats and markings • '+id,col)

FLOAT_SECTIONS=[(-.5,.02,.14),(-.38,.48,.47),(-.10,.88,.80),(-.08,.94,1),(.21,1,.97),(.41,.60,.64),(.5,.035,.29)]
def fuselage_shift(g,x,y,z,length,width,height):
    rings=[]
    for t,w,h in FLOAT_SECTIONS:
        rings.append([(x+s*w*width/2,y+t*length,z+v*h*height) for s,v in [(0,-.49),(-.67,-.38),(-1,-.14),(-1,.22),(-.67,.4),(0,.49),(.67,.4),(1,.22),(1,-.14),(.67,-.38)]])
    start=len(g.faces)
    g.shell(rings,'Pale blue',True)
    if 'Float lacquer' not in g.materials:g.materials.append('Float lacquer')
    for i in range(len(rings)-1):
        for j in (3,4,5,6):
            g.indices[start+10*i+j]=g.materials.index('Float lacquer')

