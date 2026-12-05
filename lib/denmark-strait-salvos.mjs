import * as T from '../runtime/vendor/fleet-three.mjs';
import {ships, shipPose} from './denmark-strait-data.mjs';
import {screenSecondsPerMinute, replayCues} from './denmark-strait-cues.mjs';
import {vesselMotion, surfaceHeight} from './denmark-strait-sea.mjs';
import {aimAt, elevationForSceneSpan, launchSalvo, planAim, setGunAim, setRecoil, waterImpacts} from './denmark-guns.mjs';

const shipIds = Object.keys(ships);
export function positionReplayShip({id, ship, model}, seconds) {
    const minute = seconds / screenSecondsPerMinute;
    const pose = shipPose(ship, minute);
    const immersion = id === 'hood' ? T.MathUtils.smoothstep(minute, 10, 10.85) : 0;
    const motion = vesselMotion(pose.x, pose.z, pose.heading, ship.length, seconds);
    model.position.set(pose.x, motion.height - immersion * 58, pose.z);
    model.rotation.set(-motion.pitch + immersion * .55, pose.heading,
        Math.sin(seconds * .78 + shipIds.indexOf(id) * 2) * .022 - immersion * .5, 'YXZ');
    model.visible = immersion < .92;
    return {...pose, length:ship.length * (1 - immersion)};
}

function impactMarks(cue, vessel) {
    const pose = positionReplayShip(vessel, cue.time);
    const along = 33 * Math.sin(cue.time);
    const across = (cue.variation % 2 ? -1 : 1) * (vessel.ship.beam*.5 + 24 + 17*Math.abs(Math.sin(cue.time*2)));
    const water = new T.Vector3(pose.x + Math.sin(pose.heading)*along + Math.cos(pose.heading)*across,
        0, pose.z + Math.cos(pose.heading)*along - Math.sin(pose.heading)*across);
    water.y = surfaceHeight(water,cue.time);
    const alongHull = new T.Vector3(Math.sin(pose.heading), 0, Math.cos(pose.heading));
    const blast = cue.kind === 'blastImpact';
    const site = cue.kind === 'waterImpact' ? water :
        vessel.model.localToWorld(new T.Vector3(cue.variation ? 9 : -7, blast ? 20 : 13, blast ? -15 : -24));
    return {site, water, alongHull};
}

export function replaySalvos(fleet) {
    const vessels = new Map(fleet.map(vessel => [vessel.id, vessel]));
    const tracks = new Map(fleet.flatMap(({details}) => details.mounts.map(mount => [mount, []])));
    const salvos = new Map(), soundCues = [];
    for (const cue of replayCues) {
        if (cue.kind !== 'cannon') continue;
        const {site, water, alongHull} = impactMarks(cue.impact, vessels.get(cue.impact.ship));
        const vessel = vessels.get(cue.ship);
        positionReplayShip(vessel, cue.time);
        const local = vessel.model.worldToLocal(site.clone());
        const candidates = vessel.details.mounts.filter(m => m.sign === (local.z >= 0 ? 1 : -1));
        if (!candidates.length) continue;
        const mount = candidates[cue.variation % candidates.length];
        const dx = local.x - mount.turret.position.x, dz = local.z - mount.turret.position.z;
        const yaw = Math.atan2(mount.sign * dx, mount.sign * dz);
        const track = tracks.get(mount);
        const previous = track.at(-1);
        const from = previous?.target ?? {yaw:0, elevation:mount.restElevation};
        const pivot = mount.turret.getWorldPosition(new T.Vector3());
        const span = Math.hypot(site.x - pivot.x, site.z - pivot.z);
        const target = {yaw, elevation:elevationForSceneSpan(span)};
        const lead = planAim(from, target, 0).ready;
        const start = Math.max(previous ? previous.time + .78 : 0, cue.time - lead);
        const aim = planAim(from, target, start);
        if (aim.ready > cue.time + 1e-6) continue;
        setGunAim(mount, target.yaw, target.elevation);
        mount.node.updateWorldMatrix(true, false);
        if (alongHull.dot(new T.Vector3(1,0,0).transformDirection(mount.node.matrixWorld)) < 0) alongHull.negate();
        const impacts = waterImpacts(water, alongHull, mount.tips.length, cue.impact.time);
        // One round carries the scripted hull hit. Its companions land alongside the target.
        if (cue.impact.kind !== 'waterImpact') impacts[0] = {...cue.impact, site};
        const salvo = launchSalvo(mount, site, cue.time, impacts);
        track.push({time:cue.time, aim, target});
        salvos.set(cue, salvo);
        soundCues.push({...cue, site:salvo.rounds[0].start}, ...impacts);
    }
    function poseAt(seconds) {
        for (const [mount, track] of tracks) {
            const entry = track.findLast(entry => entry.aim.start <= seconds);
            const pose = entry ? aimAt(entry.aim, seconds) : {yaw:0, elevation:mount.restElevation};
            setGunAim(mount, pose.yaw, pose.elevation);
            setRecoil(mount, entry ? seconds - entry.time : -1);
        }
    }
    poseAt(0);
    return {salvos, soundCues:soundCues.sort((a,b) => a.time - b.time), poseAt};
}
