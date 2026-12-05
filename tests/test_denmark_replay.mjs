import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {BufferGeometry, Float32BufferAttribute, Group, Mesh, Vector3} from '../runtime/vendor/fleet-three.mjs';
import {aimAt, gunElevation, launchExhibitSalvo, mainGunMounts, planAim, sampleRound, setGunAim} from '../lib/denmark-guns.mjs';
import {positionReplayShip, replaySalvos} from '../lib/denmark-strait-salvos.mjs';
import {shipPose, ships} from '../lib/denmark-strait-data.mjs';
import {surfaceHeight} from '../lib/denmark-strait-sea.mjs';
import {recoilAt, replayCues, screenSecondsPerMinute} from '../lib/denmark-strait-cues.mjs';

test('battle models retain separate moving tubes and muzzle anchors inside the barrel ends', async () => {
    for (const [ship,counts] of Object.entries({hood:[2,2,2,2],wales:[4,2,4],eugen:[2,2,2,2],bismarck:[2,2,2,2]})) {
        const raw = await readFile(new URL('../runtime/denmark/'+ship+'.glb',import.meta.url));
        const art = JSON.parse(raw.subarray(20,20+raw.readUInt32LE(12)));
        const watch=art.nodes.find(node=>node.extras?.feet);
        const bridge=art.nodes.find(node=>node.extras?.exhaustOutlets);
        assert.equal(watch.extras.feet.length,12*3,ship);
        assert.equal(bridge.extras.exhaustOutlets.length,['hood','wales'].includes(ship) ? 8 : 4,ship);
        assert.equal(art.nodes.filter(n=>n.extras?.sideMount).length,{hood:7,wales:8,eugen:6,bismarck:6}[ship]);
        const mounts = art.nodes.filter(n=>n.name?.startsWith('ReplayBarrels_')).sort((a,b)=>a.name.localeCompare(b.name));
        assert.deepEqual(mounts.map(m=>m.extras.muzzles.length/3),counts,ship);
        for (const mount of mounts) {
            const pivot=art.nodes.find(n=>n.name===mount.name.replace('ReplayBarrels_','Turret_'));
            assert.ok(pivot.children.includes(art.nodes.indexOf(mount)),mount.name);
            assert.ok(Math.abs(pivot.translation[2])>30);
            const part = art.meshes[mount.mesh].primitives[0];
            const bounds = art.accessors[part.attributes.POSITION];
            const tips = mount.extras.muzzles;
            for (let i=0;i<tips.length;i+=3) {
                const end = tips[i+2]>0 ? bounds.max[2] : bounds.min[2];
                assert.ok(Math.abs(end-tips[i+2])<.06);
                assert.ok(tips[i]>=bounds.min[0] && tips[i]<=bounds.max[0]);
            }
        }
    }
});

test('replay has a quiet approach and reproducible recoil at paused or revisited times', () => {
    assert.ok(replayCues.every((cue,i)=>!i || cue.time>=replayCues[i-1].time));
    assert.ok(replayCues[0].time >= 3*screenSecondsPerMinute);
    assert.ok(replayCues.some(c=>c.time===10*screenSecondsPerMinute && c.kind==='blastImpact'));
    assert.deepEqual([-.1,0,.1,.78,5].map(recoilAt),[0,0,1,0,0]);
    assert.ok(recoilAt(.2)>recoilAt(.5));
});

test('both axes must finish, regardless of which takes longer or is retargeted', () => {
    const rest = {yaw:0, elevation:0};
    for (const target of [{yaw:.01,elevation:.36}, {yaw:.48,elevation:.02}]) {
        const plan = planAim(rest, target, 2);
        assert.deepEqual(aimAt(plan, 1), rest);
        const early = Math.min(plan.yaw.end, plan.elevation.end);
        assert.notDeepEqual(aimAt(plan, early), target);
        assert.ok(plan.ready > Math.max(plan.yaw.end, plan.elevation.end));
        assert.deepEqual(aimAt(plan, plan.ready), target);
        const changed = planAim(aimAt(plan, early), {...target, yaw:-.48}, early, plan);
        assert.equal(changed.elevation, plan.elevation);
        assert.notEqual(changed.yaw, plan.yaw);
    }
});

async function loadGunFleet() {
    return Promise.all(Object.entries(ships).map(async ([id, ship]) => {
        const raw = await readFile(new URL('../runtime/denmark/'+id+'.glb',import.meta.url));
        const jsonEnd = 20 + raw.readUInt32LE(12);
        const {nodes, meshes, accessors, bufferViews} = JSON.parse(raw.subarray(20,jsonEnd));
        const model = new Group();
        for (const turret of nodes.filter(n => n.name.startsWith('Turret_'))) {
            const pivot = new Group();
            const barrels = turret.children.map(i => nodes[i]).find(n => n.extras?.muzzles);
            const primitive = meshes[barrels.mesh].primitives[0];
            const attr = accessors[primitive.attributes.POSITION], view = bufferViews[attr.bufferView];
            const offset = raw.byteOffset + jsonEnd + 8 + view.byteOffset + (attr.byteOffset ?? 0);
            const vertices = new Float32Array(raw.buffer, offset, attr.count * 3);
            const geometry = new BufferGeometry();
            geometry.setAttribute('position', new Float32BufferAttribute(vertices, 3));
            const tubes = new Mesh(geometry);
            pivot.name = turret.name;
            pivot.position.fromArray(turret.translation);
            tubes.name = barrels.name;
            tubes.userData = barrels.extras;
            model.add(pivot);
            pivot.add(tubes);
        }
        return {id, ship, model, details:{mounts:mainGunMounts(model)}};
    }));
}

test('raising the same exhibit mount lifts its arc and carries the splash farther along the same bearing', async () => {
    const fleet = await loadGunFleet();
    const mount = fleet.find(vessel => vessel.id === 'wales').details.mounts[0];
    const point = new Vector3(), tangent = new Vector3();
    const pivot = mount.turret.getWorldPosition(new Vector3());
    let previous;
    for (const degrees of [-3, 2, 12, 20, 22]) {
        setGunAim(mount, .26, degrees * Math.PI / 180);
        const shot = launchExhibitSalvo(mount, 4, 13, false);
        const round = shot.rounds[0];
        const heading = shot.centre.clone().sub(pivot);
        heading.y = 0;
        const span = heading.length();
        const flight = round.impact.time - shot.time;
        let peak = -Infinity;
        for (let i = 0; i <= 100; i++) {
            sampleRound(round, i/100, point, tangent);
            peak = Math.max(peak, point.y);
        }
        for (const {impact} of shot.rounds) assert.equal(impact.site.y, surfaceHeight(impact.site, 13));
        assert.ok(Math.abs(span - shot.span) < 1e-7);
        assert.deepEqual(point, round.impact.site);
        assert.ok(tangent.y < 0);
        if (previous) {
            assert.ok(peak > previous.peak && span > previous.span && flight > previous.flight);
            assert.ok(heading.clone().normalize().dot(previous.heading) > .999999);
        }
        previous = {peak, span, flight, heading:heading.normalize()};
        const moving = launchExhibitSalvo(mount, 4, 13, true);
        for (const {impact} of moving.rounds)
            assert.ok(Math.abs(impact.site.y - surfaceHeight(impact.site, 13 + impact.time - moving.time)) < 1e-7);
    }
});

test('every staged salvo settles on its mark, leaves the model muzzles and reaches its own impact', async () => {
    const fleet = await loadGunFleet();
    // The attachment point stays put as bow and stern tubes tilt in opposite local directions.
    for (const {details} of fleet) for (const mount of details.mounts) {
        const hinge = mount.node.worldToLocal(mount.cradle.getWorldPosition(new Vector3()));
        const base = mount.node.localToWorld(hinge.clone());
        for (const angle of [-.05, .38]) {
            setGunAim(mount, 0, angle);
            assert.ok(mount.node.localToWorld(hinge.clone()).distanceTo(base) < 1e-7);
            const direction = mount.axis.clone().transformDirection(mount.node.matrixWorld);
            assert.ok(Math.abs(Math.asin(direction.y) - angle) < 1e-7);
            assert.equal(Math.sign(direction.z), mount.sign);
        }
        setGunAim(mount, 0, mount.restElevation);
    }
    const {salvos, soundCues, poseAt} = replaySalvos(fleet);
    const cues = replayCues.filter(cue => cue.kind === 'cannon');
    assert.equal(salvos.size, cues.length);
    const soundsPerSalvo = [...salvos.values()].map(s => 1 + s.rounds.length);
    assert.equal(soundCues.length, soundsPerSalvo.reduce((a,b) => a+b));
    assert.ok(soundCues.every((cue,i) => !i || soundCues[i-1].time <= cue.time));
    const point = new Vector3(), tangent = new Vector3();
    for (const cue of cues) {
        const shot = salvos.get(cue);
        const vessel = fleet.find(v => v.id === cue.ship);
        positionReplayShip(vessel, cue.time);
        poseAt(cue.time);
        const mount = vessel.details.mounts.find(m => m.node.localToWorld(m.tips[0].clone()).distanceTo(shot.rounds[0].start) < 1e-7);
        assert.ok(mount, cue.ship+' at '+cue.time);
        assert.equal(shot.rounds.length, mount.tips.length);
        const trained = mount.turret.rotation.y;
        const elevation = gunElevation(mount);
        assert.ok(elevation > mount.restElevation);
        const bore = mount.axis.clone().transformDirection(mount.node.matrixWorld);
        assert.ok(bore.dot(shot.axis) > .999999);
        const pivot = mount.turret.getWorldPosition(new Vector3());
        const site = shot.centre;
        const exhibit = launchExhibitSalvo(mount, cue.time, cue.time, true);
        assert.ok(Math.abs(exhibit.span - Math.hypot(site.x-pivot.x, site.z-pivot.z)) < 1e-7);
        assert.equal(shot.rounds[0].impact.time, cue.impact.time);
        if (cue.impact.kind === 'waterImpact') assert.equal(site.y, surfaceHeight(site, cue.impact.time));
        const end = vessel.model.worldToLocal(shot.centre.clone()).sub(mount.turret.position);
        assert.ok(Math.abs(trained - Math.atan2(mount.sign*end.x, mount.sign*end.z)) < 1e-9);
        poseAt(cue.time - .12);
        assert.equal(mount.turret.rotation.y, trained);
        assert.equal(gunElevation(mount), elevation);
        assert.deepEqual(mount.node.position, mount.rest);
        const muzzleBefore = mount.node.localToWorld(mount.tips[0].clone());
        poseAt(cue.time + .1);
        const stroke = mount.node.localToWorld(mount.tips[0].clone()).sub(muzzleBefore);
        assert.ok(stroke.clone().normalize().dot(bore) < -.999999);
        assert.ok(mount.node.position.clone().sub(mount.rest).dot(mount.axis) < -1.69);
        poseAt(cue.time + .8);
        assert.deepEqual(mount.node.position, mount.rest);
        poseAt(cue.time);
        assert.equal(mount.turret.rotation.y, trained);
        assert.equal(gunElevation(mount), elevation);
        assert.deepEqual(mount.node.position, mount.rest);
        for (const [i, round] of shot.rounds.entries()) {
            sampleRound(round, 0, point, tangent);
            assert.ok(point.distanceTo(mount.node.localToWorld(mount.tips[i].clone())) < 1e-7);
            assert.ok(tangent.dot(shot.axis) > .999999);
            sampleRound(round, 1, point, tangent);
            const {impact} = round;
            assert.deepEqual(point, impact.site);
            assert.ok(soundCues.includes(impact));
            assert.equal(impact.kind, i === 0 ? cue.impact.kind : 'waterImpact');
            if (impact.kind === 'waterImpact') {
                assert.equal(impact.site.y, surfaceHeight(impact.site, impact.time));
                const victim = ships[cue.impact.ship], pose = shipPose(victim, impact.time / screenSecondsPerMinute);
                const across = (point.x-pose.x)*Math.cos(pose.heading) - (point.z-pose.z)*Math.sin(pose.heading);
                assert.ok(Math.abs(across) > victim.beam/2);
            } else {
                assert.deepEqual(impact.site, shot.centre);
                assert.equal(impact.time, cue.impact.time);
            }
            if (i > 0) assert.ok(impact.time > shot.rounds[i-1].impact.time);
            for (const other of shot.rounds.slice(0,i))
                assert.ok(Math.hypot(point.x-other.impact.site.x, point.z-other.impact.site.z) > 12);
            assert.ok(tangent.y < 0);
        }
    }
});

test('exhibit salvos have one splash per barrel around the selected range on bow and stern mounts', async () => {
    const fleet = await loadGunFleet();
    for (const {details} of fleet) for (const mount of details.mounts) {
        setGunAim(mount, .28, .22);
        const shot = launchExhibitSalvo(mount, 2, 10, false);
        assert.equal(shot.rounds.length, mount.tips.length);
        const centre = new Vector3(), point = new Vector3(), tangent = new Vector3();
        for (const [index, round] of shot.rounds.entries()) {
            const {impact} = round;
            assert.equal(impact.kind, 'waterImpact');
            sampleRound(round, 0, point, tangent);
            assert.ok(point.distanceTo(mount.node.localToWorld(mount.tips[index].clone())) < 1e-7);
            sampleRound(round, 1, point, tangent);
            assert.deepEqual(point, impact.site);
            centre.add(point);
            if (index) {
                const previous = shot.rounds[index-1].impact;
                assert.ok(impact.time > previous.time);
                assert.ok(impact.site.distanceTo(previous.site) > 12);
            }
        }
        centre.divideScalar(shot.rounds.length);
        assert.ok(Math.hypot(centre.x-shot.centre.x, centre.z-shot.centre.z) < 1e-7);
        assert.equal(shot.lastImpactTime, shot.rounds.at(-1).impact.time);
    }
});
