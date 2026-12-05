import * as T from '../runtime/vendor/fleet-three.mjs';
import {recoilAt} from './denmark-strait-cues.mjs';
import {surfaceHeight} from './denmark-strait-sea.mjs';

// The rear ring of the moving sleeve sits inside the fixed canvas boot on each GLB.
function sleeveHinge(node, sign) {
    const geometry = node.geometry;
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    const {min, max} = geometry.boundingBox;
    const back = sign > 0 ? min.z : max.z;
    const ring = new T.Box3(), vertex = new T.Vector3();
    const positions = geometry.getAttribute('position');
    for (let i = 0; i < positions.count; i++) {
        vertex.fromBufferAttribute(positions, i);
        if (Math.abs(vertex.z - back) < (max.z - min.z) * .01) ring.expandByPoint(vertex);
    }
    return ring.getCenter(vertex);
}

export function mainGunMounts(ship) {
    const barrels = [];
    ship.traverse(node => {
        if (node.name.startsWith('ReplayBarrels_') && node.userData.muzzles) barrels.push(node);
    });
    return barrels.sort((a,b) => a.name.localeCompare(b.name)).map(node => {
        const tips = [], centre = new T.Vector3();
        const coordinates = node.userData.muzzles;
        for (let i = 0; i < coordinates.length; i += 3) {
            const tip = new T.Vector3().fromArray(coordinates, i);
            tips.push(tip);
            centre.add(tip);
        }
        const sign = Math.sign(tips[0].z);
        const socket = sleeveHinge(node, sign);
        const axis = centre.divideScalar(tips.length).sub(socket).normalize();
        const turret = node.parent;
        const cradle = new T.Group();
        cradle.name = node.name.replace('ReplayBarrels_', 'Elevation_');
        cradle.position.copy(turret.worldToLocal(node.localToWorld(socket)));
        turret.add(cradle);
        cradle.attach(node); // Preserve the authored pose; recoil stays local to the tilted sleeve.
        return {turret, cradle, node, tips, sign, axis, rest:node.position.clone(), restElevation:Math.asin(axis.y)};
    });
}

export function gunElevation(mount) {
    return mount.restElevation - mount.sign * mount.cradle.rotation.x;
}

export function setGunAim(mount, yaw, elevation) {
    mount.turret.rotation.y = yaw;
    mount.cradle.rotation.x = mount.sign * (mount.restElevation - elevation);
}

// Independent animation tracks share a short settling beat after the slower axis arrives.
function planAxis(from, to, start, speed, previous) {
    if (previous?.to === to) return previous;
    return {from, to, start, end:start + Math.abs(to - from) / speed};
}

export function planAim(from, to, start, previous) {
    const yaw = planAxis(from.yaw, to.yaw, start, .64, previous?.yaw);
    const elevation = planAxis(from.elevation, to.elevation, start, .24, previous?.elevation);
    const aligned = Math.max(yaw.end, elevation.end);
    return {yaw, elevation, start, aligned, ready:aligned + .16};
}

function angleAt(axis, time) {
    if (time >= axis.end) return axis.to;
    return T.MathUtils.lerp(axis.from, axis.to, T.MathUtils.smoothstep(time, axis.start, axis.end));
}

export function aimAt(plan, time) {
    return {yaw:angleAt(plan.yaw, time), elevation:angleAt(plan.elevation, time)};
}

export function setRecoil(mount, age) {
    mount.node.position.copy(mount.rest).addScaledVector(mount.axis, -1.7 * recoilAt(age));
}

// Two animation keyframes in the compressed Denmark scene. Span starts at the turret pivot.
const nearShot = {elevation:T.MathUtils.degToRad(-3), span:85, duration:1.4};
const farShot = {elevation:T.MathUtils.degToRad(22), span:1100, duration:3.4};

function shotBlend(elevation) {
    return T.MathUtils.clamp(T.MathUtils.inverseLerp(nearShot.elevation, farShot.elevation, elevation), 0, 1);
}

export function elevationForSceneSpan(span) {
    const blend = T.MathUtils.clamp(T.MathUtils.inverseLerp(nearShot.span, farShot.span, span), 0, 1);
    return T.MathUtils.lerp(nearShot.elevation, farShot.elevation, blend);
}

// Stagger the splash marks in the scene so neighbouring columns can be seen separately.
export function waterImpacts(centre, lateral, count, time, seaTime = time, seaMoving = true) {
    const depth = new T.Vector3(-lateral.z, 0, lateral.x);
    return Array.from({length:count}, (_, index) => {
        const slot = index - (count - 1) / 2;
        const delay = index * .14;
        const site = centre.clone().addScaledVector(lateral, slot * 24)
            .addScaledVector(depth, 5 * Math.sin(Math.PI * slot));
        site.y = surfaceHeight(site, seaTime + (seaMoving ? delay : 0));
        return {kind:'waterImpact', time:time + delay, site, variation:index};
    });
}

export function launchExhibitSalvo(mount, time, seaSeconds, seaMoving) {
    const blend = shotBlend(gunElevation(mount));
    const span = T.MathUtils.lerp(nearShot.span, farShot.span, blend);
    const duration = T.MathUtils.lerp(nearShot.duration, farShot.duration, blend);
    mount.node.updateWorldMatrix(true, false);
    const forward = mount.axis.clone().transformDirection(mount.node.matrixWorld);
    forward.y = 0;
    const end = mount.turret.getWorldPosition(new T.Vector3()).addScaledVector(forward.normalize(), span);
    const seaAtImpact = seaSeconds + (seaMoving ? duration : 0);
    end.y = surfaceHeight(end, seaAtImpact);
    const lateral = new T.Vector3(1,0,0).transformDirection(mount.node.matrixWorld);
    lateral.y = 0;
    const impacts = waterImpacts(end, lateral.normalize(), mount.tips.length, time + duration, seaAtImpact, seaMoving);
    return launchSalvo(mount, end, time, impacts);
}

// Capture world-space origins once, before recoil. The ship can keep sailing under the smoke.
export function launchSalvo(mount, centre, time, impacts) {
    mount.node.updateWorldMatrix(true, false);
    const axis = mount.axis.clone().transformDirection(mount.node.matrixWorld);
    const elevation = gunElevation(mount);
    const blend = shotBlend(elevation);
    const pivot = mount.turret.getWorldPosition(new T.Vector3());
    const span = Math.hypot(centre.x - pivot.x, centre.z - pivot.z);
    const rounds = mount.tips.map((tip, index) => {
        const impact = impacts[index], end = impact.site;
        const start = tip.clone().applyMatrix4(mount.node.matrixWorld);
        const reach = start.distanceTo(end);
        const first = start.clone().addScaledVector(axis, reach * .34);
        const last = start.clone().lerp(end, .69);
        last.y += span * .15 * blend;
        return {start, first, last, impact, trailLength:Math.min(12, reach*.016)};
    });
    return {time, lastImpactTime:impacts.at(-1).time, rounds, axis, centre, elevation, span};
}

// A cubic animation curve leaves each individual tube along its own bore.
export function sampleRound(round, t, position, direction) {
    const {start, first, last, impact:{site:end}} = round;
    const u = 1 - t;
    position.copy(start).multiplyScalar(u*u*u).addScaledVector(first, 3*u*u*t)
        .addScaledVector(last, 3*u*t*t).addScaledVector(end, t*t*t);
    direction.copy(start).multiplyScalar(-u*u).addScaledVector(first, u*u-2*u*t)
        .addScaledVector(last, 2*u*t-t*t).addScaledVector(end, t*t).normalize();
}

let shellGeometry, shellMaterial, trailGeometry, trailMaterial;
export function shellModel() {
    if (!shellGeometry) {
        // Revolved silhouette, from the flat base and copper band to the pointed cap.
        const rings = [[-.92,.01,0xffaa53],[-.91,.24,0xffcb82],[-.77,.28,0x4e514a],
            [-.72,.31,0xcd9058],[-.59,.31,0xc79759],[-.56,.28,0x697068],
            [.21,.28,0x72786e],[.52,.24,0x959585],[.77,.15,0xa5a391],[.99,.008,0xbebaa3]];
        const positions = [], colors = [], indices = [];
        const sides = 16;
        for (const [i,[y,r,tint]] of rings.entries()) {
            const color = new T.Color(tint);
            for (let j = 0; j < sides; j++) {
                const a = j*2*Math.PI/sides;
                positions.push(r*Math.sin(a), y, r*Math.cos(a));
                colors.push(color.r,color.g,color.b);
                if (!i) continue;
                const b = (i-1)*sides+j, c = (i-1)*sides+(j+1)%sides;
                indices.push(b,c,b+sides,c,c+sides,b+sides);
            }
        }
        shellGeometry = new T.BufferGeometry();
        shellGeometry.setAttribute('position',new T.Float32BufferAttribute(positions,3));
        shellGeometry.setAttribute('color',new T.Float32BufferAttribute(colors,3));
        shellGeometry.setIndex(indices);
        shellGeometry.computeVertexNormals();
        shellMaterial = new T.MeshStandardMaterial({vertexColors:true,metalness:.38,roughness:.48});
        trailGeometry = new T.CylinderGeometry(.13,.01,1,8,1,true);
        const strip = document.createElement('canvas');
        strip.width = 1;
        strip.height = 64;
        const ctx = strip.getContext('2d');
        const fade = ctx.createLinearGradient(0,0,0,64);
        fade.addColorStop(0,'rgba(255,209,132,.88)');
        fade.addColorStop(.4,'rgba(255,146,63,.37)');
        fade.addColorStop(1,'rgba(222,85,32,0)');
        ctx.fillStyle = fade;
        ctx.fillRect(0,0,1,64);
        trailMaterial = new T.MeshBasicMaterial({map:new T.CanvasTexture(strip),transparent:true,
            blending:T.AdditiveBlending,depthWrite:false});
    }
    const body = new T.Mesh(shellGeometry,shellMaterial);
    body.name = 'Naval shell';
    body.add(new T.Mesh(trailGeometry,trailMaterial));
    return body;
}
