import {mainGunMounts, setGunAim} from './denmark-guns.mjs';
import {bindParts} from './exhibit-parts.mjs';
import * as T from '../runtime/vendor/fleet-three.mjs';

const vertexShader = `
attribute vec3 particle;
attribute float opening;
uniform float seconds;
uniform float pixels;
varying float age;
varying float seed;
varying float spin;
void main() {
    age=fract(particle.x+seconds*0.175);
    seed=particle.y;
    spin=particle.z;
    float spread=age*age;
    float lift=pow(age,.78);
    vec3 p=position;
    p.x += age*11.5 + sin(seed*5.1+age*4.4)*(0.35+spread*6.2);
    p.y += lift*15.2 + sin(age*3.14159)*2.4 + spread*cos(seed*3.3)*2.6;
    p.z -= age*(18.0+age*44.0) + sin(seed*6.9+age*2.2)*spread*5.6;
    vec4 mv=modelViewMatrix*vec4(p,1.0);
    gl_Position=projectionMatrix*mv;
    gl_PointSize=clamp(pixels*projectionMatrix[1][1]*(opening*(.80+spin*.24)+age*(12.5+spin*9.5))
                      /max(1.0,-mv.z),1.0,240.0);
}`;
const fragmentShader = `
uniform float seconds;
uniform vec3 litColor;
uniform vec3 coreColor;
varying float age;
varying float seed;
varying float spin;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){
    vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.0),f.x),f.y);
}
void main(){
    vec2 p=gl_PointCoord*2.0-1.0;
    float ang=(spin-.5)*6.283+age*(spin>.5?1.35:-1.35);
    float ca=cos(ang),sa=sin(ang);
    vec2 rp=vec2(p.x*ca-p.y*sa,p.x*sa+p.y*ca);
    vec2 uv=rp*2.8+vec2(seed*23.,age*3.2);
    float n=noise(uv)*.52+noise(uv*2.23)*.31+noise(uv*4.47)*.17;
    float edge=length(p*vec2(.90,1.0))+.72*(.5-n);
    float coreDensity=mix(.26,.13,smoothstep(0.,.58,age));
    float alpha=(1.0-smoothstep(.16,1.0,edge))*(coreDensity+.26*n)*smoothstep(0.,.048,age)*pow(1.-age,1.52);
    if(alpha<.005) discard;
    // Directional top-lit volume shading on each billowing smoke puff.
    float topLit=smoothstep(-.82,.78,-p.y+(n-.5)*.50);
    vec3 soot=mix(coreColor,litColor*.56,smoothstep(.04,.55,age));
    vec3 rim=mix(coreColor*1.75,litColor,smoothstep(.06,.68,age));
    vec3 color=mix(soot,rim,topLit*(.42+.40*smoothstep(.05,.62,age)));
    gl_FragColor=vec4(color,alpha);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
}`;

// Apply a realistic dark, glossy wet wave-lap zone and subtle waterline AO
// along the lower hull plating without modifying shared GLB template materials.
function applyWaterlineWetness(ship) {
    ship.updateMatrixWorld(true);
    const invRoot = ship.matrixWorld.clone().invert();
    const cloned = [];
    const cache = new Map();
    ship.traverse(node => {
        if (!node.isMesh || !node.material) return;
        const mats = Array.isArray(node.material) ? node.material : [node.material];
        const relMatrix = invRoot.clone().multiply(node.matrixWorld);
        const normalMat = new T.Matrix3().getNormalMatrix(relMatrix);
        let changed = false;
        const next = mats.map(mat => {
            if (!mat || !mat.isMeshStandardMaterial || mat.transparent || mat.name === 'Canopy glass') return mat;
            // Only apply wetness to meshes whose bounding box reaches near the waterline (y <= 3m).
            if (!node.geometry?.attributes?.position) return mat;
            if (!node.geometry.boundingBox) node.geometry.computeBoundingBox();
            const box = node.geometry.boundingBox.clone().applyMatrix4(relMatrix);
            if (box.min.y > 2.8) return mat;
            changed = true;
            const key = mat.uuid + '/' + relMatrix.elements.map(v => v.toFixed(3)).join(',');
            if (cache.has(key)) return cache.get(key);
            const m = mat.clone();
            m.customProgramCacheKey = () => 'denmark-waterline-wet-1';
            m.onBeforeCompile = shader => {
                shader.uniforms.hullRelMatrix = {value: relMatrix};
                shader.uniforms.hullNormMatrix = {value: normalMat};
                shader.vertexShader = shader.vertexShader
                    .replace('#include <common>',
                        '#include <common>\nuniform mat4 hullRelMatrix; uniform mat3 hullNormMatrix; varying vec3 vHullPos; varying vec3 vHullNorm;')
                    .replace('#include <begin_vertex>',
                        '#include <begin_vertex>\nvHullPos = (hullRelMatrix * vec4(transformed, 1.0)).xyz;\nvHullNorm = normalize(hullNormMatrix * objectNormal);');
                shader.fragmentShader = shader.fragmentShader
                    .replace('#include <common>',
                        '#include <common>\nvarying vec3 vHullPos; varying vec3 vHullNorm;')
                    .replace('#include <color_fragment>', `
#include <color_fragment>
float hullSide = 1.0 - smoothstep(0.55, 0.88, abs(normalize(vHullNorm).y));
float waveLap = 1.15 + 0.34 * sin(vHullPos.z * 0.13) + 0.19 * cos(vHullPos.z * 0.31 + 1.1);
float wetZone = hullSide * (1.0 - smoothstep(waveLap - 0.55, waveLap + 0.65, vHullPos.y)) * smoothstep(-2.4, -0.35, vHullPos.y);
float waterAO = hullSide * (1.0 - smoothstep(-0.2, 0.72, vHullPos.y)) * smoothstep(-1.4, -0.1, vHullPos.y);
float saltD = (vHullPos.y - (waveLap + 0.45)) * 2.1;
float saltBand = hullSide * exp(-saltD * saltD) * 0.08;
diffuseColor.rgb *= mix(vec3(1.0), vec3(0.60, 0.66, 0.69), wetZone);
diffuseColor.rgb *= 1.0 - 0.16 * waterAO;
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.52, 0.56, 0.57), saltBand);
`)
                    .replace('#include <roughnessmap_fragment>', `
#include <roughnessmap_fragment>
roughnessFactor = mix(roughnessFactor, 0.17, 0.84 * wetZone);
`);
            };
            cache.set(key, m);
            cloned.push(m);
            return m;
        });
        if (changed) node.material = Array.isArray(node.material) ? next : next[0];
    });
    return cloned;
}

export function shipDetails(ship) {
    const parts=bindParts(ship);
    let outlets, feet;
    const boat=new T.Vector3(0,12,-15);
    const mounts=mainGunMounts(ship), sideMounts=[], screws=[];
    const screwAxis=new T.Vector3(0,0,1), spin=new T.Quaternion();
    const up=new T.Vector3(0,1,0), yaw=new T.Quaternion();
    ship.traverse(node=>{
        if (node.userData.exhaustOutlets) outlets=node.userData.exhaustOutlets;
        if (node.userData.boatView) boat.fromArray(node.userData.boatView);
        if (node.userData.feet) feet=node.userData.feet;
        if (node.userData.sideMount) sideMounts.push({node,home:node.quaternion.clone()});
        if (node.userData.screwHand) screws.push({node,home:node.quaternion.clone(),hand:node.userData.screwHand});
    });
    const wetMaterials = applyWaterlineWetness(ship);
    const positions=[],particles=[],openings=[];
    const count = 44;
    for (let i=0;i<(outlets?.length || 0);i+=4) {
        for (let j=0;j<count;j++) {
            positions.push(outlets[i],outlets[i+1],outlets[i+2]);
            particles.push((j+.135*i)/count,(j*.618+i*.173)%1,(j*.7549+.34)%1);
            openings.push(outlets[i+3]);
        }
    }
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3));
    geometry.setAttribute('particle',new T.Float32BufferAttribute(particles,3));
    geometry.setAttribute('opening',new T.Float32BufferAttribute(openings,1));
    const uniforms={
        seconds:{value:0},
        pixels:{value:1},
        litColor:{value:new T.Color(0x6d797f)},
        coreColor:{value:new T.Color(0x282e33)},
    };
    const material=new T.ShaderMaterial({uniforms,vertexShader,fragmentShader,transparent:true,depthWrite:false});
    const plume=new T.Points(geometry,material);
    plume.name='FunnelExhaust';
    plume.frustumCulled=false;
    ship.add(plume);
    const watch=new T.Vector3();
    if (feet) for (let i=0;i<9;i+=3) watch.add(new T.Vector3().fromArray(feet,i));
    watch.multiplyScalar(1/3);watch.y+=1.05;
    const forward=new T.Vector3(0,12,mounts[0]?.turret.position.z || 65);
    const stern=new T.Vector3();
    for (const {node} of screws) {
        stern.y+=node.position.y/screws.length;
        stern.z+=node.position.z/screws.length;
        stern.x=Math.max(stern.x,node.position.x*.64);
    }
    function setAtmosphere(dusk) {
        uniforms.litColor.value.setHex(dusk ? 0x997d68 : 0x6d797f);
        uniforms.coreColor.value.setHex(dusk ? 0x2c2624 : 0x282e33);
    }
    function update(time,pixels,aim,pose) {
        parts.update(time,pose);
        uniforms.seconds.value=time;uniforms.pixels.value=pixels;
        const turn = aim?.yaw ?? T.MathUtils.degToRad(22*Math.sin(time*.19));
        if (aim !== null) for (const mount of mounts) {
            setGunAim(mount, mount.sign * turn, aim?.elevation ?? mount.restElevation);
        }
        yaw.setFromAxisAngle(up,turn*.45);
        for (const {node,home} of sideMounts) node.quaternion.copy(home).multiply(yaw);
        for (const {node,home,hand} of screws) {
            spin.setFromAxisAngle(screwAxis,time*2.1*hand);
            node.quaternion.copy(home).multiply(spin);
        }
        return turn;
    }
    function dispose() {
        ship.remove(plume);material.dispose();geometry.dispose();
        for (const m of wetMaterials) m.dispose();
    }
    return {mounts,parts,watch,boat,forward,stern:screws.length ? stern : null,update,setAtmosphere,dispose};
}
