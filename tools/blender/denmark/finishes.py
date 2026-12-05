"""Bake material-specific colour, roughness and tangent normals into portable images."""
import bpy
import numpy as np

WALRUS_RIB_PITCH = .313
WALRUS_ROUNDELS = {'upper':(4.65,.04,.76),'lower':(4.55,-.25,.72)}

FAMILIES = {
    'Planked teak': ('Teak', 'Stained deck'),
    'Varnished grain': ('Boat timber','Thwart timber'),
    'Belt plating': ('Hull', 'Hood grey', 'Fleet hull', 'Dark end paint', 'False wave paint'),
    'Deckhouse paint': ('Upperworks', 'Splinter shield', 'Fleet upperworks', 'Fleet splinter', 'Fleet edge', 'Roof grey', 'Funnel black'),
    'Underwater coating': ('Graphite bottom', 'MacArthur grey', 'Oxide red'),
    'Waterline coating': ('Boot topping',),
    'Doped linen': ('Wing cloth grey', 'Wing cloth green', 'Wing cloth pale', 'Tail cloth green', 'Tail cloth dark',
                   'Walrus upper wing', 'Walrus lower wing'),
    'Airframe finish': ('Air green', 'Air sea grey', 'Pale blue', 'Float lacquer', 'Arado float paint'),
    'Painted aircraft alloy': ('Luftwaffe green','Maritime green','Arado cowling'),
    'Aircraft canopy': ('Canopy glass',),
    'Canvas weave': ('Canvas', 'Grey canvas', 'Flax webbing', 'Navy serge'),
    'Deck surfacing': ('Corticine', 'Non-slip'),
}
FAMILY = {material: family for family, materials in FAMILIES.items() for material in materials}


def baked(name):
    labels = [name, name + ' roughness', name + ' normal']
    if bpy.data.images.get(name):
        return [bpy.data.images[label] for label in labels]

    w, h = (1024, 512) if name in ('Belt plating', 'Planked teak') else (512, 256)
    rng = np.random.default_rng(19410524)
    y, x = np.mgrid[:h, :w]
    def cloud(sx, sy):
        grid = rng.random((sy,sx))
        px, py = x*sx/w, y*sy/h
        a, b = px.astype(int), py.astype(int)
        u, v = px-a, py-b
        u, v = u*u*(3-2*u), v*v*(3-2*v)
        return ((grid[b,a]*(1-u)+grid[b,(a+1)%sx]*u)*(1-v)
                +(grid[(b+1)%sy,a]*(1-u)+grid[(b+1)%sy,(a+1)%sx]*u)*v)

    fine = rng.normal(0,.008,(h,w))
    medium, broad = cloud(26,16), cloud(7,5)
    if name == 'Planked teak':
        row = y//16
        # Strictly longitudinal holystoned teak grain (stretched fore-and-aft, zero transverse wave arcs).
        fiber_fine = cloud(3, 460)
        fiber_mid = cloud(5, 210)
        grain = fiber_fine * .62 + fiber_mid * .38
        board = rng.random(h//16)[row]
        board_warm = rng.uniform(-.020, .022, h//16)[row]
        butt_x = (x + row*197) % 341
        butt = (butt_x < 2)
        plank_id = ((x + row*197) // 341 + row*17) % 64
        plank_var = rng.uniform(-.042, .042, 64)[plank_id]
        caulk = (y%16==0) | butt
        wear = .95 + .07*cloud(4, 3) + .03*cloud(9, 6)
        shade = (.84 + .105*board + plank_var + .085*(grain - .5) + fine*.75) * wear
        shade *= np.where(caulk, .48, 1.0)
        # Weathered North Atlantic holystoned teak: subtle cool-bleached to warm-honey variation.
        r_ch = shade * (.572 + board_warm)
        g_ch = shade * (.530 + board_warm*.55)
        b_ch = shade * (.462 - board_warm*.4)
        rgb = np.stack([r_ch, g_ch, b_ch], -1)
        # Moisture pools in seams; the raised crown of a worn board stays drier.
        damp=np.clip((cloud(4,12)-.48)*2.3,0,1)
        rgb*=1-.135*damp[:,:,None]
        rough=np.clip(.76+.08*board+.07*grain-.29*damp+caulk*.065,.37,.94)
        relief = .20*grain - caulk*.44 + .04*plank_var
    elif name == 'Varnished grain':
        grain=cloud(6,100)
        shade=.86+.12*grain+.018*np.sin(y*1.3+4*cloud(4,12))
        rgb=np.stack([shade,shade,shade],-1)
        rough=.47+.17*grain
        relief=.09*grain
    elif name == 'Doped linen':
        warp=.5+.5*np.cos(x*np.pi*.5)
        weft=.5+.5*np.cos(y*np.pi*.5)
        weave=warp*weft
        shade=.955+.028*medium+.039*weave+fine*.36
        rgb=np.stack([shade,shade,shade],-1)
        rough=.62+.13*broad+.10*weave
        relief=.062*weave+.097*medium
    elif name == 'Canvas weave':
        weave = np.sin(x*np.pi*.5)*np.sin(y*np.pi*.5)
        shade = .93+.035*medium+fine*.55+weave*.039
        rgb = np.stack([shade,shade,shade],-1)
        rough = .83+.085*medium+.023*weave
        relief = weave*.083+.06*medium
    elif name == 'Painted aircraft alloy':
        streaks=cloud(8,31)
        rough=.32+.20*broad+.065*streaks+.04*medium
        relief=.14*broad+.15*medium+.053*streaks+fine*.52
        rgb=np.ones((h,w,3))
    elif name == 'Aircraft canopy':
        polish=cloud(7,4)
        smudges=np.clip((cloud(19,9)-.56)*2,0,1)
        rough=.040+.039*polish+.045*smudges
        relief=.012*polish+.011*medium
        rgb=np.ones((h,w,3))
    elif name == 'Waterline coating':
        # Damp boot-topping with salt-crust mottling, tidal scum band and subtle hull seams.
        v_frac = y / float(h)
        scum = np.exp(-((v_frac - .52 + .08*(broad-.5))/.14)**2) * (.45 + .55*medium)
        joint = (y%64==0) | ((x + (y//64)*71)%170==0)
        shade = .88 + .07*broad + .035*medium + fine - .055*joint + .085*scum
        rgb = np.stack([shade*(1-.03*scum), shade*(1+.02*scum), shade*(1+.01*scum)], -1)
        rough = .24 + .18*medium + .22*scum + .08*(1-v_frac)
        relief = medium*.12 - joint*.10 + scum*.09 + fine*.6
    elif name == 'Underwater coating':
        # Anti-fouling hull plating with roller patina and strake joints.
        row = y//42
        seam = (x + row*67)%170
        joint = (seam==0) | (y%42==0)
        plate_id = ((x + row*67)//170 + row*13) % 48
        pvar = rng.uniform(-.028,.028,48)[plate_id]
        shade = .90 + .075*broad + .032*medium + pvar + fine - .05*joint
        rgb = np.stack([shade, shade*(1-.015*broad), shade*(1-.02*broad)], -1)
        rough = .66 + .12*medium + .05*broad
        relief = medium*.14 - joint*.11 + fine*1.8
    elif name == 'Deck surfacing':
        # Corticine / non-slip deck strips with brass retaining seams and traffic wear.
        strip = (x%64==0) | (y%64==0)
        shade = .90 + .07*broad + .035*medium + fine - .06*strip
        rgb = np.stack([shade, shade, shade], -1)
        rough = .83 + .09*medium + .04*broad - .05*strip
        relief = medium*.11 - strip*.14 + fine*3.4
    elif name == 'Airframe finish':
        panel = ((x%128==0)|(y%128==0))
        rivet = ((x%12==1)&(y%128==3)) | ((x%128==3)&(y%12==1))
        shade = .945+.037*medium+.02*broad+fine-.085*panel+.035*rivet
        rgb = np.stack([shade,shade,shade],-1)
        rough = .36+.20*medium+.06*broad
        relief = -.29*panel+.23*rivet+.07*medium
    elif name == 'Deckhouse paint':
        # Finer superstructure steel bulkheads, weld ribs, soot & rain-streaked matte naval paint.
        row = y//42
        seam = (x + row*53)%128
        joint = (seam==0) | (y%42==0)
        rib = (x%32==16)
        plate_id = ((x + row*53)//128 + row*11) % 64
        pvar = rng.uniform(-.026,.026,64)[plate_id]
        grime = np.zeros((h,w))
        rust = np.zeros((h,w))
        for _ in range(36):
            cx, cy = rng.integers(0,w), rng.integers(0,h)
            age = ((cy-y)%h)/rng.uniform(16,84)
            dx = (x-cx+.9*np.sin(age*3.8+cx)+w/2)%w-w/2
            streak = np.exp(-(dx/(.8+1.8*np.maximum(0,1-age)))**2 - 3.1*age)*(age<1)
            if rng.random() < .42:
                rust = np.maximum(rust, streak)
            else:
                grime = np.maximum(grime, streak)
        rust *= .42
        grime *= .34
        shade = .935 + .048*broad + .032*medium + pvar + fine - .058*joint + .018*rib - .11*grime
        rgb = np.stack([shade*(1-.05*rust), shade*(1-.26*rust), shade*(1-.42*rust)], -1)
        rough = .70 + .12*medium + .05*broad + .14*rust + .08*grime
        relief = -.12*joint + .05*rib + .05*medium + .04*pvar
    else:
        # Belt plating: staggered warship hull strakes, subtle frame oil-canning,
        # per-plate tonal shift, salt haze, and weeping iron-oxide rust streaks.
        row = y//42
        seam = (x + row*113)%256
        joint = (seam==0) | (y%42==0)
        lap = (y%42==1)
        rivet = ((seam==3)&(y%8<2)) | ((y%42==3)&(x%11<2))
        plate_id = ((x + row*113)//256 + row*19) % 96
        pvar = rng.uniform(-.038,.038,96)[plate_id]
        rvar = rng.uniform(-.055,.055,96)[plate_id]
        # Subtle oil-canning wave between vertical hull frames (~1.2m spacing).
        oil_can = np.sin(x * (2*np.pi / 44.0)) * np.sin(y * (2*np.pi / 42.0)) * .065
        run = np.zeros((h,w))
        salt = np.clip((cloud(16,12)-.52)*2.1, 0, 1) * .16
        for _ in range(74):
            cx = rng.integers(0,w)
            cy = int(rng.integers(0, h//42)) * 42 + int(rng.integers(0, 6))
            age = ((cy-y)%h)/rng.uniform(18,108)
            dx = (x-cx+1.2*np.sin(age*4.2+cx)+w/2)%w-w/2
            run = np.maximum(run, np.exp(-(dx/(.75+2.3*np.maximum(0,1-age)))**2 - 2.9*age)*(age<1))
        run *= .68
        shade = .925 + .055*broad + .035*medium + pvar + fine - .078*joint + .028*lap + .034*rivet + .05*salt
        rgb = np.stack([shade*(1-.05*run), shade*(1-.31*run), shade*(1-.49*run)], -1)
        rough = np.clip(.71 + .11*medium + rvar + .15*run + .08*salt, .65, .95)
        relief = -.16*joint + .07*lap + .08*rivet + oil_can + .06*medium

    dx = (np.roll(relief,-1,1)-np.roll(relief,1,1))*.5
    dy = (np.roll(relief,-1,0)-np.roll(relief,1,0))*.5
    normals = np.stack([-dx,-dy,np.ones((h,w))],axis=-1)
    normals /= np.linalg.norm(normals,axis=-1,keepdims=True)
    maps = []
    for i,values in enumerate([rgb,rough[:,:,None],normals*.5+.5]):
        img = bpy.data.images.new(labels[i],width=w,height=h,alpha=False)
        img.colorspace_settings.name = 'sRGB' if i==0 else 'Non-Color'
        pixels = np.ones((h,w,4),np.float32)
        pixels[:,:,:3] = np.clip(values,0,1)
        img.pixels.foreach_set(pixels.ravel())
        img.pack()
        maps.append(img)
    return maps


# Large paint fields run across the whole airframe. Microscopic weave and
# sheet joints use the separate, metre-scaled UV set.
LIVERIES = {'Wing cloth grey':'Walrus linen','Wing cloth green':'Walrus linen','Air sea grey':'Walrus alloy',
            'Walrus upper wing':'Walrus linen upper','Walrus lower wing':'Walrus linen lower',
            'Tail cloth green':'Arado linen','Luftwaffe green':'Arado alloy','Maritime green':'Arado alloy',
            'Arado cowling':'Arado alloy'}
WALRUS_WING_PAINT = {'Walrus upper wing','Walrus lower wing'}

def livery(name):
    existing=bpy.data.images.get(name)
    if existing:return existing
    size=1536
    py,px=np.mgrid[:size,:size]
    y,x=py/size,px/size
    rng=np.random.default_rng(196)
    if name.startswith('Walrus'):
        # The wing plan UV stores true longitudinal distance for the roundels.
        paint_y=y+.133 if name=='Walrus linen upper' else y
        pattern=np.sin((1.72*x+1.17*paint_y)*2*np.pi+.62*np.sin(paint_y*13))+ .63*np.sin(12*paint_y-7*x)
        colors=[(.289,.334,.351),(.342,.365,.307)]
        mask=np.clip(pattern*17+.5,0,1)
    else:
        # Angular splinter fields with straight edges crossing wing panels.
        mask=np.zeros(x.shape,dtype=bool)
        for shift in (-1,0,1):
            u=x+shift
            mask |= ((u+.46*y>.26)&(u-.21*y<.32)&(y-.66*u>.02))
            mask |= ((u-.54*y>.28)&(u+.32*y<.98)&(y+.38*u>.44))
        colors=[(.214,.274,.259),(.283,.318,.263)]
    weather=.974+.023*np.sin(17*x+5*y)*np.sin(8*x-16*y)+rng.normal(0,.008,x.shape)
    if name=='Walrus alloy':
        # Short, staggered skin joints, paired fasteners and paint feathering.
        row=py//85
        seam=(px+row*48)%154
        joint=(seam==0)|(py%85==0)
        heads=((seam==3)&(py%9<2))|((py%85==3)&(px%9<2))
        shoulder=(seam==1)|(py%85==1)
        weather+=-.17*joint+.10*heads+.033*shoulder
    elif name=='Arado alloy':
        weather+=.025*np.sin(25*x+17*y)+.027*np.sin(81*y+10*x)*np.sin(13*x-3*y)
    elif name=='Arado linen':
        bay=px%40
        weather+=.019*np.cos(bay*np.pi/20)+.026*(bay<2)
    mask=mask[:,:,None]
    rgb=np.asarray(colors[0])*(1-mask)+np.asarray(colors[1])*mask
    if name.startswith('Walrus linen'):
        wing_x=(x-.5)*15
        crown=(.5+.5*np.cos(wing_x*2*np.pi/WALRUS_RIB_PITCH))**6
        weather+=.040*crown-.018*(1-crown)+.014*np.sin(wing_x*19+y*28)
        if name.endswith(('upper','lower')):
            underside=name.endswith('lower')
            cx,cy,r=WALRUS_ROUNDELS['lower' if underside else 'upper']
            distance=np.hypot(abs(wing_x)-cx,(y-.5)*16-cy)
            if underside:rgb[:]=(.647,.694,.647)
            bands=[(1,(41,61,88)),(.60,(221,220,204)),(.20,(155,71,61))] if underside else [
                   (1,(41,61,88)),(.40,(155,71,61))]
            for fraction,color in bands:
                edge=np.clip((r*fraction-distance)*95+.5,0,1)[:,:,None]
                rgb=rgb*(1-edge)+np.asarray(color)*edge/255
    rgb*=weather[:,:,None]
    img=bpy.data.images.new(name,width=size,height=size,alpha=False)
    pixels=np.ones((size,size,4),np.float32);pixels[:,:,:3]=rgb
    img.pixels.foreach_set(pixels.ravel());img.pack()
    return img

def prepare(mat):
    family = FAMILY.get(mat.name)
    if not family:
        return
    base,rough,normal = baked(family)
    nodes,links = mat.node_tree.nodes,mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    def texture(image):
        node = nodes.new('ShaderNodeTexImage')
        node.image = image
        return node.outputs['Color']
    if mat.name in LIVERIES:
        painted=nodes.new('ShaderNodeTexImage')
        painted.image=livery(LIVERIES[mat.name])
        uv=nodes.new('ShaderNodeUVMap')
        uv.uv_map='Wing plan' if mat.name in WALRUS_WING_PAINT else 'Livery'
        links.new(uv.outputs['UV'],painted.inputs['Vector'])
        links.new(painted.outputs['Color'],shader.inputs['Base Color'])
    elif mat.name!='Canopy glass':
        multiplier = nodes.new('ShaderNodeMixRGB')
        multiplier.blend_type = 'MULTIPLY'
        multiplier.inputs[0].default_value = 1
        multiplier.inputs[2].default_value = (1,1,1,1) if mat.name=='Teak' else mat.diffuse_color
        links.new(texture(base),multiplier.inputs[1])
        links.new(multiplier.outputs[0],shader.inputs['Base Color'])
    links.new(texture(rough),shader.inputs['Roughness'])
    bump = nodes.new('ShaderNodeNormalMap')
    links.new(texture(normal),bump.inputs['Color'])
    links.new(bump.outputs['Normal'],shader.inputs['Normal'])
