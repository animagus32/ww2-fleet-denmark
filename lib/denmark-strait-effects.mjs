import * as T from '../runtime/vendor/fleet-three.mjs';
import {surfaceHeight} from './denmark-strait-sea.mjs';
import {replaySalvos} from './denmark-strait-salvos.mjs';
import {sampleRound, shellModel} from './denmark-guns.mjs';
import {gunSmokeTexture} from './fleet-gun-cues.mjs';

export const SPLASH_LIFE = 2.05;
const flashDiameters = [2.4,5.2,7.2,4.4];
const flashColors = [0xfff6d2,0xffd682,0xff8e30,0xd9561c];

function texture(kind) {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 128;
    const ctx = canvas.getContext('2d');
    if (kind === 'jet') {
        // Crisp vertical ballistic water-spray plume texture for heavy shell splashes.
        for (let i = 0; i < 24; i++) {
            const x = 64 + Math.sin(i * 3.91) * (6 + (i % 5) * 4.5);
            const y = 20 + (i / 24) * 90;
            const rx = 10 + (i % 4) * 4.5;
            const ry = 22 + (i % 3) * 10;
            ctx.save();
            ctx.translate(x, y);
            ctx.scale(1, ry / rx);
            const g = ctx.createRadialGradient(0, 0, 0, 0, 0, rx);
            g.addColorStop(0, 'rgba(255,255,255,.34)');
            g.addColorStop(.5, 'rgba(255,255,255,.15)');
            g.addColorStop(1, 'rgba(255,255,255,0)');
            ctx.fillStyle = g;
            ctx.fillRect(-rx, -rx, rx * 2, rx * 2);
            ctx.restore();
        }
        return new T.CanvasTexture(canvas);
    }
    const ring = kind === 'ring';
    const gradient = ctx.createRadialGradient(64,64,0,64,64,63);
    const stops = ring ? [[0,0],[.54,0],[.69,.18],[.82,.64],[.92,.22],[1,0]]
        : [[0,1],[.15,.99],[.31,.82],[.57,.32],[1,0]];
    for (const [x,a] of stops) gradient.addColorStop(x,'rgba(255,255,255,' + a + ')');
    ctx.fillStyle = gradient;
    ctx.fillRect(0,0,128,128);
    return new T.CanvasTexture(canvas);
}

export function createSalvoPainter(scene, haze = gunSmokeTexture()) {
    const shells = [];
    const tangent = new T.Vector3(), up = new T.Vector3(0,1,0);
    let shellCount = 0;
    const glow = texture('glow');
    const foam = texture('ring');
    const jet = texture('jet');
    const plane = new T.PlaneGeometry(1,1);
    const pools = {light:[], smoke:[], jet:[], ring:[]};
    const counts = {light:0, smoke:0, jet:0, ring:0};
    const point = new T.Vector3();
    const spray = new T.Vector3();
    function stamp(kind,p,w,h,color,opacity,rotation=0) {
        const index = counts[kind]++;
        let item = pools[kind][index];
        if (!item) {
            if (kind === 'ring') {
                item = new T.Mesh(plane,new T.MeshBasicMaterial({map:foam,transparent:true,depthWrite:false}));
                item.rotation.x = -Math.PI/2;
            } else {
                const light = kind === 'light';
                const map = light ? glow : kind === 'jet' ? jet : haze;
                item = new T.Sprite(new T.SpriteMaterial({map,depthWrite:false,
                    ...(light ? {blending:T.AdditiveBlending} : {})}));
            }
            pools[kind].push(item);
            scene.add(item);
        }
        item.visible = true;
        item.material.color.setHex(color);
        item.material.opacity = opacity;
        if (item.isSprite) item.material.rotation = rotation;
        item.position.copy(p);
        item.scale.set(w,h,1);
    }
    function drawSplash(site, age, seconds, seed) {
        const water = surfaceHeight(site, seconds);
        const t = Math.min(1,age/1.68);
        const rise = Math.sin(Math.PI*Math.pow(t,.56));
        const height = rise*(42+8*Math.cos(seed));
        point.copy(site); point.y = water+.75;
        // Double concentric expanding surface boil & shockwave rings.
        const outerD = 8+age*24;
        const innerD = 5+age*12;
        stamp('ring',point,outerD,outerD,0xdde7ea,.82*(1-age/SPLASH_LIFE));
        stamp('ring',point,innerD,innerD,0xeef3f4,.74*Math.max(0,1-age/1.35));
        if (t>=1) return;
        // Tall ballistic central geyser + secondary angled spray jets.
        spray.set(point.x,water+height*.52,point.z);
        stamp('jet',spray,7+8*t,height+5,0xeef4f5,(1-t*t)*.96,0);
        for (let i=0;i<8;i++) {
            const angle = i*2.399 + seed;
            const spread = 2.5+10.5*t;
            const colH = height*(.46+.24*Math.sin(angle*1.7));
            spray.set(point.x+Math.cos(angle)*spread+age*2.2,water+colH*.48,point.z+Math.sin(angle)*spread+age*1.4);
            stamp(i<4 ? 'jet' : 'smoke',spray,i<4 ? 4.5+6.5*t : 9+11*t,colH+3,
                i%3 ? 0xe4eef0 : 0xb8c8ce,(1-t*t)*(i<4 ? .90 : .62),.32*Math.cos(angle));
        }
        // Churning white base collar & lingering wind-drifted spray mist.
        spray.set(point.x+age*3.5,water+5+4*t,point.z+age*2.0);
        stamp('smoke',spray,14+16*t,9+7*t,0xd9e4e7,Math.min(1,t*6)*(1-t)*.74,seed);
    }
    function firing(salvo, seconds) {
        const age = seconds - salvo.time;
        if (age < 0) return;
        const {rounds, axis} = salvo;
        for (const round of rounds) {
            if (seconds >= round.impact.time) continue;
            const t = age / (round.impact.time - salvo.time);
            let body = shells[shellCount++];
            if (!body) {
                body = shellModel();
                shells.push(body);
                scene.add(body);
            }
            body.visible = true;
            sampleRound(round, t, body.position, tangent);
            body.quaternion.setFromUnitVectors(up, tangent);
            const trail = body.children[0];
            const length = Math.min(round.trailLength, round.start.distanceTo(body.position)*.45);
            trail.position.y = -.92 - length/2;
            trail.scale.y = length;
        }
        if (age >= 1.25) return;
        const flash = Math.max(0,1-age/.27);
        if (flash) {
            for (const {start} of rounds) {
                // A searing white-yellow throat expands into billowing amber propellant gas.
                for (let lobe=0;lobe<4;lobe++) {
                    point.copy(start).addScaledVector(axis,.8+lobe*(1.6+age*4.6));
                    point.y += lobe*.20;
                    const diameter = flashDiameters[lobe]*(.62+.42*flash);
                    stamp('light',point,diameter,diameter*.88,flashColors[lobe],flash*(1-lobe*.12));
                }
            }
        }
        // Thick expanding brown-ochre / warm-grey cordite smoke drifting downwind.
        for (let i=0;i<5;i++) {
            point.copy(rounds[i%rounds.length].start).addScaledVector(axis,2.8+i*2.1+age*(9.5+i*1.2));
            point.x += Math.sin(i*2.4+salvo.time)*age*3.5 + age*4.2;
            point.y += age*(3.6+i*.95);
            const size = 6.5+age*(10.5+i*2.4);
            const tint = i<2 ? 0x8f8270 : 0x9ea3a4;
            stamp('smoke',point,size,size*.80,tint,Math.min(1,age/.08)*(1-age/1.25)*(.78-i*.06),i*1.9+age*.7);
        }
    }
    function hit(site, age, large) {
        point.copy(site);
        const size = large ? 78 : 26;
        if (age<.38) {
            stamp('light',point,size,size*.80,0xffba5c,1-age/.38);
            stamp('light',point,size*.52,size*.52,0xfff3c8,Math.max(0,1-age/.20));
        }
        for (let k=0;k<(large ? 3 : 2);k++) {
            spray.set(point.x+(k-1)*size*.14,point.y+age*(14+k*6),point.z+Math.sin(k*2.3)*size*.12);
            stamp('smoke',spray,size*(.48+age*(.95+k*.2)),size*(.68+age*(1.1+k*.2)),
                k===0 ? 0x2d2925 : 0x4f4b46,(1-age/1.4)*(.92-k*.14),k*1.6+age*.5);
        }
    }
    function impacts(salvo, seconds, seaSeconds, showWater = true) {
        for (const {impact} of salvo.rounds) {
            const age = seconds - impact.time;
            if (age < 0) continue;
            if (impact.kind === 'waterImpact') {
                if (showWater && age < SPLASH_LIFE)
                    drawSplash(impact.site, age, seaSeconds, impact.time + impact.variation * 2.4);
            } else if (age < 1.4) hit(impact.site, age, impact.kind === 'blastImpact');
        }
    }
    function begin() {
        shellCount = 0;
        for (const key of Object.keys(counts)) counts[key] = 0;
    }
    function end() {
        for (let i=shellCount; i<shells.length; i++) shells[i].visible=false;
        for (const key of Object.keys(pools))
            for (let i=counts[key];i<pools[key].length;i++) pools[key][i].visible=false;
    }
    return {begin, end, firing, impacts};
}

export function createReplayEffects(scene, fleet, haze) {
    const {salvos, soundCues, poseAt} = replaySalvos(fleet);
    const painter = createSalvoPainter(scene, haze);
    const point = new T.Vector3();
    function render(seconds) {
        poseAt(seconds);
        painter.begin();
        for (const salvo of salvos.values()) {
            if (seconds < salvo.time) break;
            if (seconds >= salvo.lastImpactTime + SPLASH_LIFE) continue;
            painter.firing(salvo, seconds);
            painter.impacts(salvo, seconds, seconds);
        }
        painter.end();
    }
    function spatial(cue,camera) {
        point.copy(cue.site).applyMatrix4(camera.matrixWorldInverse);
        const distance = point.length();
        return {pan:T.MathUtils.clamp(point.x/(distance+1),-.88,.88),
            level:.38+.62/(1+distance/390),cutoff:2200+8600/(1+distance/360)};
    }
    return {render, spatial, soundCues};
}
