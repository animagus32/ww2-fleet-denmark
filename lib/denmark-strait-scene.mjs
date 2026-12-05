import * as T from '../runtime/vendor/fleet-three.mjs';
import {shipPose, ships} from './denmark-strait-data.mjs';
import {positionReplayShip} from './denmark-strait-salvos.mjs';
import {makeSea} from './denmark-strait-sea.mjs';
import {makeShip} from './denmark-strait-ships.mjs';
import {shipDetails} from './denmark-ship-details.mjs';
import {createReplayEffects} from './denmark-strait-effects.mjs';
import {screenSecondsPerMinute, replayCues} from './denmark-strait-cues.mjs';

const clamp = T.MathUtils.clamp;
const smooth = T.MathUtils.smoothstep;

function makeHaze() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 256;
    const ctx = canvas.getContext('2d');
    // Multi-lobe scalloped cauliflower cloud silhouette for crisp turbulent smoke edges.
    for (let i = 0; i < 42; i++) {
        const a = i * 2.39996;
        const ring = i < 6 ? .18 : i < 20 ? .52 : .84;
        const spread = ring * 68 * (.78 + .35 * Math.sin(i * 5.3));
        const x = 128 + Math.cos(a) * spread;
        const y = 128 + Math.sin(a) * spread;
        const radius = i < 6 ? 44 : i < 20 ? 32 + (i % 4) * 5 : 22 + (i % 5) * 4;
        const alpha = i < 6 ? .34 : i < 20 ? .24 : .17;
        const color = ctx.createRadialGradient(x, y, radius * .15, x, y, radius);
        color.addColorStop(0, `rgba(255,255,255,${alpha})`);
        color.addColorStop(.55, `rgba(255,255,255,${alpha * .58})`);
        color.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = color;
        ctx.fillRect(0, 0, 256, 256);
    }
    return new T.CanvasTexture(canvas);
}

function makeAtmosphere(scene, texture) {
    const clouds = Array.from({length: 68}, (_, i) => {
        const material = new T.SpriteMaterial({map: texture, depthWrite: false});
        material.rotation = i * 2.39;
        const cloud = new T.Sprite(material);
        scene.add(cloud);
        return cloud;
    });
    const flashes = Array.from({length: 8}, (_, i) => {
        const material = new T.SpriteMaterial({
            map: texture, depthWrite: false, blending: T.AdditiveBlending,
        });
        material.rotation = i * 1.7;
        const sprite = new T.Sprite(material);
        scene.add(sprite);
        return sprite;
    });
    const {hood} = ships;
    const fireTime = replayCues.find(cue => cue.kind === 'impact' && cue.ship === 'hood').time;
    const blastTime = replayCues.find(cue => cue.kind === 'blastImpact').time;
    const wreck = shipPose(hood, blastTime / screenSecondsPerMinute);
    return (poses, minute, seconds) => {
        const fire = smooth(seconds, fireTime, fireTime + 1.0) * (1 - smooth(minute, 9.9, 10.35));
        const blastFlash = smooth(seconds, blastTime, blastTime + .15) * (1 - smooth(minute, 10.12, 10.65));
        const loss = smooth(seconds, blastTime, blastTime + .56) * (1 - .22 * smooth(minute, 12, 14));
        clouds.forEach((cloud, i) => {
            const seed = Math.sin(i * 9.771);
            const seed2 = Math.cos(i * 6.413);
            const cycle = (i * .137 + seconds * .036) % 1;
            const lean = .32 + cycle;
            const alpha = Math.sin(cycle * Math.PI);
            cloud.material.rotation = i * 2.39 + cycle * (seed > 0 ? 1.4 : -1.4);
            if (i < 22) {
                const pose = poses[0];
                cloud.position.set(pose.x + lean * 52 + seed * 12, 13 + cycle * 74, pose.z + seed2 * 16 + cycle * 21);
                cloud.scale.set(14 + 62 * cycle, 12 + 54 * cycle, 1);
                const glowing = i % 6 === 0 && cycle < .35;
                cloud.material.color.setHex(glowing ? 0xd96e28 : cycle < .32 ? 0x25282b : 0x454c50);
                cloud.material.opacity = alpha * fire * (glowing ? .80 : .74);
            } else if (i < 42) {
                // Turbulent twisting lower stem with warm orange-lit underbelly during detonation.
                const billow = Math.sin(cycle * 9. + i * 3.1) * (14 + 26 * cycle);
                cloud.position.set(
                    wreck.x + lean * 54 + seed * 24 + billow,
                    10 + Math.pow(cycle, .82) * 118,
                    wreck.z + seed2 * 24 + cycle * 24 + Math.cos(i * 4.3) * 16 * cycle,
                );
                const w = (24 + cycle * 64) * (.78 + .42 * Math.abs(seed));
                const h = w * (.82 + .32 * Math.abs(seed2));
                cloud.scale.set(w, h, 1);
                const underLit = blastFlash > .08 && cycle < .46 && (i % 3 !== 0);
                cloud.material.color.setHex(underLit ? (cycle < .24 ? 0xb55a24 : 0x614231) : (cycle < .30 ? 0x222528 : 0x353b3f));
                cloud.material.opacity = alpha * loss * (underLit ? .86 : .78);
            } else {
                // Wide spreading cauliflower mushroom crown drifting downwind in broken masses.
                const angle = i * 2.39996;
                const spreadR = 26 + cycle * 95;
                cloud.position.set(
                    wreck.x + 56 + cycle * 112 + Math.cos(angle) * spreadR,
                    92 + Math.pow(cycle, .68) * 96 + seed * 22,
                    wreck.z + 24 + cycle * 44 + Math.sin(angle) * spreadR * .75,
                );
                const w = (42 + cycle * 108) * (.75 + .45 * Math.abs(seed2));
                const h = w * (.66 + .25 * Math.abs(seed));
                cloud.scale.set(w, h, 1);
                cloud.material.color.setHex(i % 4 === 0 ? 0x5c6469 : cycle < .45 ? 0x303539 : 0x4b5358);
                cloud.material.opacity = alpha * loss * (.62 + .18 * Math.abs(seed));
            }
            cloud.visible = cloud.material.opacity > .015;
        });
        flashes.forEach((sprite, i) => {
            const flicker = .76 + .24 * Math.sin(seconds * 13.7 + i * 2.9);
            if (i < 2) {
                const pose = poses[0];
                sprite.position.set(pose.x + (i ? 6 : -4), 17 + i * 5, pose.z - 8 + i * 6);
                sprite.scale.setScalar((16 + i * 7) * flicker);
                sprite.material.color.setHex(i ? 0xff7b28 : 0xffbe66);
                sprite.material.opacity = fire * .65 * flicker;
            } else {
                const k = i - 2;
                sprite.position.set(wreck.x + Math.sin(k * 2.1) * 18, 18 + k * 20, wreck.z + Math.cos(k * 2.1) * 18);
                sprite.scale.set((54 + k * 24) * (.85 + .3 * blastFlash), (48 + k * 26) * (.85 + .3 * blastFlash), 1);
                sprite.material.color.setHex(k < 2 ? 0xffd584 : k < 4 ? 0xff842c : 0xd94b16);
                sprite.material.opacity = blastFlash * (.92 - k * .11) * flicker;
            }
            sprite.visible = sprite.material.opacity > .015;
        });
    };
}

export async function createScene(canvas, labels, invalidate) {
    const renderer = new T.WebGLRenderer({canvas, antialias: true, alpha: false});
    renderer.setPixelRatio(Math.min(1.65, window.devicePixelRatio));
    renderer.toneMapping = T.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.10;
    const scene = new T.Scene();
    const camera = new T.PerspectiveCamera(44, 1, 1.2, 14000);
    const controls = new T.OrbitControls(camera, canvas);
    controls.enablePan = false;
    controls.minDistance = 86;
    controls.maxDistance = 2400;
    controls.maxPolarAngle = Math.PI * .48;
    controls.addEventListener('change', invalidate);
    scene.fog = new T.FogExp2(0xa6b3b9, .00054);
    scene.add(new T.HemisphereLight(0xc8d8e0, 0x35444b, 1.24));
    const daybreak = new T.DirectionalLight(0xffe6c2, 2.25);
    daybreak.position.set(-755, 290, -640);
    const fill = new T.DirectionalLight(0xa7c2ce, .62);
    fill.position.set(420, 170, 480);
    scene.add(daybreak, fill);
    const fleet = await Promise.all(Object.entries(ships).map(async ([id, ship]) => {
        const model = await makeShip(id,{exhibit:false});
        const marker = document.createElement('span');
        marker.className = 'ship-marker';
        marker.style.setProperty('--side', `var(--${ship.side})`);
        marker.textContent = ship.name;
        labels.append(marker);
        scene.add(model);
        return {id, ship, model, marker, details:shipDetails(model)};
    }));
    const sea = await makeSea(scene, renderer);
    sea.light(false, [-.61, .28, -.74]);
    renderer.toneMappingExposure = 1.10;
    const texture = makeHaze();
    const haze = makeAtmosphere(scene, texture);
    const effects = createReplayEffects(scene, fleet, texture);
    const point = new T.Vector3();
    const aim = new T.Vector3();
    const follow = new T.Vector3();
    let previousView;
    let width = 0;
    let height = 0;

    function openView(view, selected, poses) {
        const deckView = view !== 'overview';
        controls.enabled = !deckView;
        if (deckView) return;
        if (selected) {
            const {x, z} = poses[fleet.findIndex(({id}) => id === selected)];
            follow.set(x, 0, z);
            controls.target.set(x, 13, z);
            camera.position.set(x + 244, 68, z + 145);
        } else {
            controls.target.set(-166, 7, -119);
            camera.position.set(734, 115, 572);
        }
        controls.update();
    }

    function render(minute, view, selected) {
        const size = canvas.getBoundingClientRect();
        if (!size.width || !size.height) return;
        if (width !== size.width || height !== size.height) {
            width = size.width;
            height = size.height;
            renderer.setSize(width, height, false);
            camera.aspect = width / height;
            camera.updateProjectionMatrix();
        }
        const deckView = view !== 'overview';
        const fov = (deckView ? 51 : 44) + Math.max(0, 1.30 - camera.aspect) * 24;
        if (camera.fov !== fov) {
            camera.fov = fov;
            camera.updateProjectionMatrix();
        }
        const seconds = minute * screenSecondsPerMinute;
        const poses = fleet.map(vessel => {
            const pose = positionReplayShip(vessel, seconds);
            const next = shipPose(vessel.ship, minute+.02);
            vessel.details.update(seconds,canvas.height,null,{turn:Math.sin(next.heading-pose.heading)*100});
            return pose;
        });
        const nextView = selected ? `ship:${selected}` : view;
        if (previousView !== nextView) {
            openView(view, selected, poses);
            previousView = nextView;
        } else if (selected) {
            const {x, z} = poses[fleet.findIndex(({id}) => id === selected)];
            const dx = x - follow.x;
            const dz = z - follow.z;
            camera.position.x += dx;
            camera.position.z += dz;
            controls.target.x += dx;
            controls.target.z += dz;
            follow.set(x, 0, z);
        }
        if (view === 'guns') {
            const model = fleet[1].model;
            const framing = Math.max(1,1.8/camera.aspect);
            camera.position.copy(model.localToWorld(point.set(35*framing,13+12*framing,74+6*framing)));
            camera.lookAt(model.localToWorld(aim.set(0,13,74)));
        } else if (deckView) {
            const british = view === 'wales';
            const model = fleet[british ? 1 : 2].model;
            model.updateMatrixWorld(true);
            camera.position.copy(model.localToWorld(point.set(british ? -11.0 : 10.7, british ? 25 : 18, british ? 38 : -44)));
            const target = british ? (minute < 10.6 ? poses[0] : shipPose(ships.hood, 10)) : poses[3];
            aim.set(target.x, british ? 19 : 15, target.z);
            camera.lookAt(aim);
        }
        sea.update(camera, seconds, poses);
        haze(poses, minute, seconds);
        effects.render(seconds);
        renderer.render(scene, camera);
        fleet.forEach(({id, model, marker}) => {
            point.copy(model.position);
            point.y += 50;
            point.project(camera);
            const inFrame = model.visible && id !== view && !(view === 'guns' && id === 'wales') && point.z < 1
                && Math.abs(point.x) < .91 && Math.abs(point.y) < .74;
            marker.hidden = !inFrame;
            if (inFrame) {
                const edge = marker.offsetWidth / 2 + 6;
                marker.style.left = `${clamp((.5 + point.x * .5) * width, edge, width - edge)}px`;
                marker.style.top = `${50 - point.y * 50}%`;
            }
        });
    }
    return {render, soundCues:effects.soundCues, soundPosition:cue => effects.spatial(cue,camera)};
}
