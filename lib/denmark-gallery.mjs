import {shellCamera} from './fleet-exhibit/shell_camera.js';
import {onModelTap, pickModel} from './fleet-exhibit/model_pick.js';
import {bindParts,partControls} from './exhibit-parts.mjs';
import * as T from '../runtime/vendor/fleet-three.mjs';
import {asset, makeShip, model} from './denmark-strait-ships.mjs';
import {makeSea, vesselMotion, surfaceHeight} from './denmark-strait-sea.mjs';
import {ships} from './denmark-strait-data.mjs';
import {aimAt, gunElevation, launchExhibitSalvo, planAim, sampleRound, setRecoil} from './denmark-guns.mjs';
import {createSalvoPainter, SPLASH_LIFE} from './denmark-strait-effects.mjs';
import {createReplaySound} from './denmark-strait-audio.mjs';
import {shipDetails} from './denmark-ship-details.mjs';

const records = {
    hood: ['胡德', 'HMS HOOD · BATTLECRUISER', '低矮后甲板、两座烟囱和前部三脚桅构成修长的轮廓。', 'Allan C. Green 摄，1924 年 3 月 17 日。维多利亚州立图书馆藏，供舰体比例对照。', 'https://commons.wikimedia.org/wiki/File:HMS_Hood_(51)_-_March_17,_1924.png'],
    wales: ['威尔士亲王', 'HMS PRINCE OF WALES · BATTLESHIP', '从舰艏可见四联装炮塔后方较高的双联装炮塔。沿舰桥向后，两座烟囱之间的机库通向海象的横向弹射甲板。', '80-G-190724，1941 年 5 月 24 日之前。舰上正在吊运 Walrus。', 'https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/g100000/g190724c.htm'],
    eugen: ['欧根亲王', 'PRINZ EUGEN · HEAVY CRUISER', '窄舰体、单烟囱与中部航空设施，展现重巡洋舰的尺度。', 'NH 69735，约 1941 年初，基尔港。美国海军历史中心藏。', 'https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/h69000/h69735c.htm'],
    bismarck: ['俾斯麦', 'BISMARCK · BATTLESHIP', '四座双联装主炮塔沿中线布置，宽阔的舯部设有单烟囱和跨舰弹射架。', 'NH 69722，1941 年 5 月 24 日，交战中的俾斯麦，由欧根亲王号拍摄。', 'https://www.ibiblio.org/hyperwar/OnlineLibrary/photos/images/h69000/h69722c.htm'],
    walrus: ['海象 Mk I', 'SUPERMARINE WALRUS · AMPHIBIAN', '发动机高悬在两层机翼之间，推进式螺旋桨朝后。艇形机腹与可收起的主轮使它能在水陆之间转换。', 'IWM A 3868，英国海军部官方照片。威尔士亲王舰上吊运的海象。', 'https://commons.wikimedia.org/wiki/File:A_Supermarine_Walrus_amphibious_aircraft_being_hoisted_from_the_catapult_deck_of_HMS_PRINCE_OF_WALES.jpg'],
    arado: ['阿拉多 Ar 196', 'ARADO AR 196 A · FLOATPLANE', '低置单翼、长座舱盖与两具主浮筒。近看可见浮筒支撑、舱盖框和三叶螺旋桨。', 'NH 71324，约 1942 年，德舰弹射架上的 Ar 196 A-3，供机型对照。', 'https://commons.wikimedia.org/wiki/File:German_Arado_Ar_196A-3_on_the_catapult_of_a_German_warship,_circa_in_1942_(NH_71324).jpg'],
};
const $ = id => document.getElementById(id);
const canvas = $('gallery');
const stage = $('stage');
const audio = $('ambient');
const motor = $('motor');
const lens = $('lens');
const pressed = (id, state) => $(id).setAttribute('aria-pressed', String(state));
let current = 'hood', generation = 0, opened = false;
let details, painter, aimPlan, demo, manualTurn = null, manualElevation = null, gunClock = 0;
let lastTrial;
const fireButton = $('fire');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const shotCamera = shellCamera(reducedMotion);
const flightDirection = new T.Vector3(), flightPoint = new T.Vector3(), flightBounds = new T.Box3();
const salvoSound = createReplaySound(audio, () => {
    audible = false;
    pressed('sound',false);
    syncAudio();
});
let pending, object, propeller, propExposure, renderer, world, cam, orbit, sea, keyLight, hemiLight, skyFill, lowerFill;
let running = !reducedMotion, water = true, dusk = false, spinning = false, seconds = 0, previous = 0, frameId = 0;
let audible = false, trackZ = 0;

let parts;
const partMenu=partControls($('partSelect'),$('partTravel'),reframe=>{
    if(reframe)setView();
    schedule();
});
pressed('motion',running);$('motion').textContent=running?'暂停':'播放';

function figure(url, caption) {
    const fig = document.createElement('figure');
    const img = new Image();
    img.loading = 'lazy';
    img.src = url;
    img.alt = caption;
    const label = document.createElement('figcaption');
    label.textContent = caption;
    fig.append(img,label);
    return fig;
}
for (const [id,[name,english,note,credit,url]] of Object.entries(records)) {
    const card = document.createElement('button');
    card.className = 'card';
    card.dataset.id = id;
    card.setAttribute('aria-pressed','false');
    const img = new Image();
    img.src = asset(id + '-view.webp');
    img.alt = '';
    const label = document.createElement('span');
    label.textContent = name;
    card.append(img,label);
    card.onclick = () => select(id);
    $('cards').append(card);
    const sheet = document.createElement('section');
    sheet.className = 'sheet';
    const title = document.createElement('h3');
    title.textContent = name + ' · ' + english.split(' · ')[0];
    const pair = document.createElement('div');
    pair.className = 'pair';
    pair.append(figure(asset(id + '-view.webp'),'本展览模型'),figure(asset(id + '-archive.webp'),credit));
    const link = document.createElement('a');
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = '原始图注 ↗';
    const copy = document.createElement('p');
    copy.textContent = note;
    sheet.append(title,pair,copy,link);
    $('sheets').append(sheet);
}

const lightOffset = new T.Vector3(105,148,85);
async function init() {
    renderer = new T.WebGLRenderer({canvas,antialias:true});
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = T.PCFSoftShadowMap;
    world = new T.Scene();
    world.background = new T.Color(0x405359);
    cam = new T.PerspectiveCamera(36,1,.08,15000);
    orbit = new T.OrbitControls(cam,canvas);
    orbit.maxDistance = 1500;
    orbit.autoRotateSpeed = .66;
    orbit.addEventListener('change', schedule);
    hemiLight = new T.HemisphereLight(0xd6e3ea,0x34464e,1.16);
    world.add(hemiLight);
    skyFill = new T.DirectionalLight(0xb2cad6,.58);
    skyFill.position.set(-120,85,-90);
    world.add(skyFill);
    lowerFill = new T.DirectionalLight(0xd7e4ec,1.85);
    lowerFill.position.set(12,-10,-16);
    world.add(lowerFill);
    keyLight = new T.DirectionalLight(0xf6ece0,2.40);
    keyLight.position.set(125,95,155);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048,2048);
    keyLight.shadow.bias = -.00016;
    keyLight.shadow.normalBias = .035;
    world.add(keyLight,keyLight.target);
    painter = createSalvoPainter(world);
    sea = await makeSea(world,renderer);
    updateLighting();
}
function updateLighting() {
    if (!sea) return;
    // Align sun sky direction with directional keyLight for consistent water glint and ship shadows.
    sea.light(dusk, dusk ? [-.62, .16, -.77] : [.56, .38, .73]);
    lightOffset.copy(sea.uniforms.sunDir.value).multiplyScalar(225);
    keyLight.color.setHex(dusk ? 0xffbf7a : 0xf4eee4);
    keyLight.intensity = dusk ? 2.65 : 2.35;
    hemiLight.color.setHex(dusk ? 0xd9bfa8 : 0xd6e3ea);
    hemiLight.groundColor.setHex(dusk ? 0x2b363e : 0x34464e);
    hemiLight.intensity = dusk ? 1.05 : 1.16;
    skyFill.color.setHex(dusk ? 0xa3b9cb : 0xb2cad6);
    skyFill.intensity = dusk ? .76 : .56;
    skyFill.position.set(dusk ? 120 : -120, 80, dusk ? 115 : -90);
    world.fog = water && lens.value !== 'bottom'
        ? new T.FogExp2(dusk ? 0xc69b80 : 0xbac6cc, dusk ? .00038 : .00044)
        : null;
    renderer.toneMappingExposure = dusk ? 1.04 : 1.08;
    details?.setAtmosphere?.(dusk);
}
const anchorLocal=new T.Vector3(), anchorShift=new T.Vector3(), previousShift=new T.Vector3();
let followDeck=false;
const shipLenses = {full:'全舰',waterline:'水线',side:'正侧',top:'俯视',bow:'舰艏与锚链',foredeck:'前甲板与双炮塔',quarterdeck:'后甲板与舰艉炮塔',bridge:'舰桥近景',boats:'艇甲板',watch:'甲板值更',turret:'主炮转台',bottom:'船底与螺旋桨'};
const planeLenses = {full:'海面飞行',side:'正侧',front:'正面',top:'俯视',bottom:'机腹',cockpit:'座舱近景',skin:'蒙皮近景',floats:'浮筒近景'};

// A short exposure of the painted blades. The metal hub stays on the airframe.
function flightPropeller(blades, count) {
    if (!propExposure) {
        const material = new T.ShaderMaterial({
            uniforms: {bladeCount: {value: count}},
            side: T.DoubleSide, transparent: true, depthWrite: false,
            vertexShader: `varying vec2 disc;
                void main() {
                    disc = uv * 2.0 - 1.0;
                    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
                }`,
            fragmentShader: `varying vec2 disc;
                uniform float bladeCount;
                void main() {
                    float r = length(disc);
                    float sweep = cos((atan(disc.x, disc.y) - 0.19 + 0.10*r) * bladeCount);
                    float chord = smoothstep(0.10, 0.29, r) * (1.0 - smoothstep(0.84, 1.0, r));
                    float alpha = chord * (0.09 + 0.49 * smoothstep(-0.48, 0.98, sweep));
                    if (alpha < 0.008) discard;
                    gl_FragColor = vec4(vec3(0.022, 0.025, 0.024), alpha);
                    #include <tonemapping_fragment>
                    #include <colorspace_fragment>
                }`,
        });
        propExposure = new T.Mesh(new T.PlaneGeometry(1,1), material);
        propExposure.name = 'Flight propeller exposure';
    }
    const points = blades.geometry.getAttribute('position');
    let radius = 0;
    for (let i = 0; i < points.count; i++) {
        radius = Math.max(radius, Math.hypot(points.getX(i), points.getY(i)));
    }
    propExposure.scale.setScalar(2 * radius);
    propExposure.position.copy(blades.position);
    propExposure.quaternion.copy(blades.quaternion);
    propExposure.material.uniforms.bladeCount.value = count;
    blades.parent.add(propExposure);
}
function projection() {
    if (!renderer || !canvas.clientWidth || !canvas.clientHeight) return;
    cam.aspect = canvas.clientWidth / canvas.clientHeight;
    cam.updateProjectionMatrix();
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);
}
function setView() {
    if (!object) return;
    const isShip = Boolean(ships[current]);
    const span = isShip ? ships[current].length : current === 'walrus' ? 14 : 12.5;
    const fit = Math.max(1.05,1.84 / cam.aspect);
    const view = lens.value;
    trackZ = 0;
    const y = isShip ? 11 : 15;
    let target = [0,y,0];
    let delta;
    $('traverse-control').hidden = $('elevation-control').hidden = view !== 'turret';
    const close=partMenu.key&&parts?.lens(partMenu.key);
    $('note').textContent = view === 'turret' && !close
        ? '调节炮塔转角和炮管仰角，点击主炮试射。' + (water ? '镜头会跟随炮弹至落水，再回到炮位。' : '')
        : records[current][2];
    if(close){
        target=close.aim.slice();
        if(!isShip)target[1]+=14;
        delta=close.eye.map((v,i)=>v-close.aim[i]);
    } else if (view === 'foredeck') {
        target = [0,13,details.forward.z-3];
        delta = [32,19,34];
    } else if (view === 'quarterdeck') {
        target = [0,10,{hood:-81,wales:-76,bismarck:-70,eugen:-64}[current]];
        delta = [32,19,-34];
    } else if (view === 'aviation') {
        target = [0,17,-17];
        delta = [31,16,-19];
    } else if (view === 'watch') {
        target=details.watch.toArray();
        delta=[-5.1,2.02,3.75];
    } else if (view === 'turret') {
        target=details.forward.toArray();
        target[2] += .46 * details.mounts[0].tips[0].z;
        delta = [37,13,10];
    } else if (view === 'bridge') {
        target = [0,24,current === 'eugen' ? 22 : 30];
        delta = [32,10,30];
    } else if (view === 'boats') {
        target = details.boat.toArray();
        delta = [8.2,6.5,3.8];
    } else if (view === 'bow') {
        target = [0,9,span*.388];
        delta = [19,12,20];
    } else if (view === 'bottom' && isShip) {
        target = details.stern?.toArray() ?? [0,-6,-span*.385];
        target[2] -= span*.036;
        delta = [span*.073,-span*.04,-span*.14];
    } else if (view === 'skin') {
        const cloth=current==='walrus';
        target=cloth ? [3.95,18.12,-.14] : [.36,16.06,3.15];
        delta=cloth ? [2.1,1.52,2.4] : [2.64,1.32,2.72];
    } else if (view === 'cockpit' || view === 'floats') {
        target = [0,view === 'cockpit' ? 16.9 : 14.8,view === 'cockpit' ? 1.2 : .25];
        delta = view === 'cockpit' ? [4.6,2.1,4.1] : [6.2,-.5,5.4];
    } else if (view === 'waterline') {
        target = [0,11,span*.04];
        delta = [span*.63,span*.061,span*.45];
    } else if (view === 'side') delta = [span*1.06,0,0];
    else if (view === 'front') delta = [0,0,span*1.6];
    else if (view === 'top') delta = [0,span*(isShip ? 1.84 : 1.55),.001];
    else if (view === 'bottom') delta = [0,-span*1.55,.001];
    else delta = isShip ? [span*.72,span*.20,span*.47] : [span*.71,span*.36,span*.78];
    followDeck=isShip && (!!close || ['watch','turret','bridge','bow','boats','aviation','foredeck','quarterdeck'].includes(view));
    anchorLocal.set(...target);
    previousShift.set(0,0,0);
    orbit.target.set(...target);
    cam.position.set(...delta).multiplyScalar(fit).add(orbit.target);
    orbit.minDistance = isShip ? 2.5 : .8;
    orbit.maxPolarAngle = view === 'bottom' || (isShip&&close) || !water ? Math.PI : Math.PI*.495;
    orbit.update();
    sea.visible(water && view !== 'bottom' && !(isShip&&close));
    world.fog = water && view !== 'bottom' && !(isShip&&close)
        ? new T.FogExp2(dusk ? 0xc69b80 : 0xbac6cc, dusk ? .00038 : .00044)
        : null;
    lowerFill.visible = view === 'bottom'||Boolean(isShip&&close);
    const shadowSpan = isShip ? Math.min(153,cam.position.distanceTo(orbit.target)*1.02) : 12;
    Object.assign(keyLight.shadow.camera,{left:-shadowSpan,right:shadowSpan,top:shadowSpan,bottom:-shadowSpan,far:500});
    keyLight.shadow.camera.updateProjectionMatrix();
    syncAudio();
    schedule();
}
function aimTurret(mount, yawDegrees, elevationDegrees) {
    const from = {yaw:mount.sign * mount.turret.rotation.y, elevation:gunElevation(mount)};
    const target = {
        yaw:yawDegrees == null ? from.yaw : T.MathUtils.degToRad(yawDegrees),
        elevation:elevationDegrees == null ? from.elevation : T.MathUtils.degToRad(elevationDegrees),
    };
    aimPlan = planAim(from, target, gunClock, aimPlan);
    if (!running) previous = 0;
    schedule();
}

function fireMount(mount) {
    if (!mount || demo || fireButton.hidden) return;
    const currentYaw = T.MathUtils.radToDeg(mount.sign * mount.turret.rotation.y);
    const yaw = manualTurn ?? (manualElevation !== null ? currentYaw : (currentYaw > 0 ? -26 : 26));
    const elevation = manualElevation ?? (gunElevation(mount) > T.MathUtils.degToRad(10) ? 5 : 16);
    aimTurret(mount, yaw, elevation);
    demo = {mount, once:!running, nextImpact:0};
    const result = $('trial-result');
    result.hidden = lastTrial?.mount !== mount;
    if (!result.hidden) result.value = '上次 ' + lastTrial.summary;
    fireButton.disabled = $('traverse').disabled = $('elevation').disabled = true;
    fireButton.textContent = '调炮中';
}
fireButton.onclick = () => fireMount(details?.mounts[0]);
const clearGunHover = onModelTap(canvas, event => {
    if (!opened || fireButton.hidden || demo) return;
    const hit = pickModel(event, canvas, cam, object);
    for (let node = hit?.object; node; node = node.parent) {
        const mount = details.mounts.find(m => m.turret === node);
        if (mount) return {label:'点击主炮发射', activate:() => fireMount(mount)};
    }
});

function clearGunDemo() {
    clearGunHover();
    shotCamera.stop();
    if (demo) setRecoil(demo.mount, -1);
    demo = aimPlan = manualTurn = manualElevation = null;
    lastTrial = null;
    $('trial-result').hidden = true;
    gunClock = 0;
    fireButton.textContent = '主炮发射';
    fireButton.disabled = $('traverse').disabled = $('elevation').disabled = false;
    if (painter) { painter.begin(); painter.end(); }
}

function drawGunDemo() {
    if (!demo) return;
    const {mount} = demo;
    if (!demo.salvo && gunClock >= aimPlan.ready) {
        const salvo = demo.salvo = launchExhibitSalvo(mount, gunClock, seconds, running);
        if (lens.value === 'turret' && water && !partMenu.key) {
            const flight = salvo.lastImpactTime - salvo.time;
            const impact = {root:object, position:salvo.centre, projectile:new T.Vector3(), scale:.88,
                arrival:flight, duration:flight + SPLASH_LIFE};
            shotCamera.follow({origin:salvo.rounds[0].start, direction:salvo.axis, impact, age:0}, cam);
        }
        salvoSound.play({kind:'cannon',variation:0});
        fireButton.textContent = '已发射';
    }
    const salvo = demo.salvo;
    if (!salvo) return;
    const {rounds} = salvo;
    // Even a trial fired with the sea paused can resume before the last shell lands.
    for (const {impact} of rounds) {
        const remaining = Math.max(0, impact.time - gunClock);
        impact.site.y = surfaceHeight(impact.site, seconds + (running ? remaining : 0));
    }
    const follow = shotCamera.shot;
    if (follow) {
        if (lens.value !== 'turret' || !water || partMenu.key) shotCamera.stop();
        else {
            follow.age = gunClock - salvo.time;
            flightBounds.makeEmpty();
            for (const round of rounds) {
                const t = Math.min(1, follow.age / (round.impact.time - salvo.time));
                sampleRound(round, t, flightPoint, flightDirection);
                flightBounds.expandByPoint(flightPoint);
            }
            flightBounds.getCenter(follow.impact.projectile);
            const approach = T.MathUtils.smoothstep(follow.age / follow.impact.arrival, .4, .92);
            const width = flightBounds.getSize(flightPoint).length();
            follow.impact.scale = Math.max(.88 + width / 15, T.MathUtils.lerp(.88, 4.5, approach));
            follow.impact.position.y = surfaceHeight(salvo.centre, seconds);
        }
    }
    setRecoil(mount, gunClock - salvo.time);
    painter.firing(salvo, gunClock);
    painter.impacts(salvo, gunClock, seconds, water && lens.value !== 'bottom' && !partMenu.key);
    while (demo.nextImpact < rounds.length && gunClock >= rounds[demo.nextImpact].impact.time) {
        salvoSound.play(rounds[demo.nextImpact].impact);
        demo.nextImpact++;
        if (demo.nextImpact === rounds.length) {
            const summary = Math.round(T.MathUtils.radToDeg(salvo.elevation)) + '° · 中心落距 ' +
                (salvo.span / ships[current].length).toFixed(1) + ' 个舰长';
            const result = $('trial-result');
            result.value = '本次 ' + summary + (lastTrial?.mount === mount ? '　上次 ' + lastTrial.summary : '');
            result.hidden = false;
            lastTrial = {mount, summary};
        }
    }
    if (gunClock >= salvo.lastImpactTime + SPLASH_LIFE) {
        shotCamera.stop();
        demo = null;
        fireButton.disabled = $('traverse').disabled = $('elevation').disabled = false;
        fireButton.textContent = '主炮发射';
    }
}
function schedule() {
    if (opened && !document.hidden && !frameId) frameId = requestAnimationFrame(draw);
}
function draw(now) {
    frameId = 0;
    if (!opened || !object || !sea) return;
    const dt = previous ? Math.min(.12,(now-previous)/1000) : 0;
    previous = now;
    if (running) seconds += dt;
    if (running || demo?.once || (!demo && aimPlan && gunClock < aimPlan.aligned)) gunClock += dt;
    painter.begin();
    const ship = ships[current];
    const inspection = ['front','side','top','bottom'].includes(lens.value);
    let poses = [];
    if (ship) {
        const aim = aimPlan ? aimAt(aimPlan, gunClock) : undefined;
        const turn = details.update(seconds, canvas.height, aim);
        if (lens.value === 'turret') {
            const yaw = Math.round(T.MathUtils.radToDeg(turn));
            const elevation = Math.round(T.MathUtils.radToDeg(gunElevation(details.mounts[0])));
            $('traverse').value = manualTurn ?? yaw;
            $('traverse-angle').value = yaw + '°';
            $('elevation').value = manualElevation ?? elevation;
            $('elevation-angle').value = elevation + '°';
        }
        const m = vesselMotion(0,0,0,ship.length,seconds);
        object.position.y = water && !inspection ? m.height : 0;
        object.rotation.x = water && !inspection ? -m.pitch : 0;
        object.rotation.z = water && !inspection ? .011*Math.sin(seconds*.68) : 0;
        drawGunDemo();
        if (followDeck) {
            anchorShift.copy(anchorLocal);
            object.localToWorld(anchorShift).sub(anchorLocal);
            cam.position.sub(previousShift).add(anchorShift);
            orbit.target.sub(previousShift).add(anchorShift);
            previousShift.copy(anchorShift);
        }
        poses = [{x:0,z:0,heading:0,length:ship.length}];
    } else {
        const fly = lens.value === 'full'&&!partMenu.key;
        const z = fly ? seconds*9 : 0;
        cam.position.z += z-trackZ;
        orbit.target.z += z-trackZ;
        object.position.z = trackZ = z;
        object.position.y = 14 + (fly ? .32*Math.sin(seconds*.6) : 0);
        object.rotation.z = fly ? .075*Math.sin(seconds*.51) : 0;
        parts?.update(seconds,{turn:object.rotation.z*5,pitch:.16*Math.sin(seconds*.43)});
        if (propeller) {
            propExposure.visible = fly && running;
            propeller.visible = !propExposure.visible;
            propExposure.rotation.z = seconds * 21;
            propeller.rotation.z = fly ? seconds * 21 : 0;
        }
    }
    painter.end();
    keyLight.target.position.copy(orbit.target);
    keyLight.position.copy(orbit.target).add(lightOffset);
    orbit.autoRotate = spinning && !shotCamera.shot;
    orbit.update(dt);
    const camera = shotCamera.frame(cam,orbit.target) ? shotCamera.camera : cam;
    sea.update(camera,seconds,poses);
    renderer.render(world,camera);
    if (running || spinning || demo?.once || (!demo && aimPlan && gunClock < aimPlan.aligned)) schedule();
}
function syncAudio() {
    salvoSound.setActive(opened && audible && !document.hidden);
    motor.volume = .36;
    if (opened && audible && !document.hidden && !ships[current] && running && !partMenu.key && lens.value === 'full')
        motor.play().catch(() => {});
    else motor.pause();
}
async function select(id) {
    const token = ++generation;
    clearGunDemo();
    fireButton.hidden = true;
    opened = true;
    $('intro').hidden = $('cover').hidden = true;
    $('home').hidden = canvas.hidden = $('gallery-ui').hidden = false;
    $('loading').textContent = '正在打开模型…';
    $('loading').hidden = false;
    try {
        pending ||= init().catch(error => { pending = null; throw error; });
        const [,next] = await Promise.all([pending,ships[id] ? makeShip(id) : model(id)]);
        if (token !== generation) return;
        details?.dispose();
        if (object) world.remove(object);
        object = next;
        details=ships[id] ? shipDetails(object) : null;
        details?.setAtmosphere?.(dusk);
        parts=details?.parts??bindParts(object);partMenu.bind(parts);
        fireButton.hidden = !details?.mounts.length;
        canvas.setAttribute('aria-label', '三维藏品，可拖动旋转，滚轮或双指缩放' +
            (fireButton.hidden ? '' : '，点击主炮塔或炮管可发射'));
        world.add(object);
        current = id;
        propExposure?.removeFromParent();
        propeller = null;
        if (!ships[id]) object.traverse(node => { if (node.name.startsWith('Propeller')) propeller = node; });
        if (propeller) flightPropeller(propeller, id === 'walrus' ? 4 : 3);
        const [name,english] = records[id];
        $('name').textContent = name;
        $('english').textContent = english;
        for (const b of $('cards').children) b.setAttribute('aria-pressed',String(b.dataset.id === id));
        const lenses = id === 'wales' ? {...shipLenses, aviation:'机库与吊机'} : (ships[id] ? shipLenses : planeLenses);
        lens.replaceChildren(...Object.entries(lenses).map(([key,label]) => new Option(label,key)));
        seconds = previous = 0;
        projection();
        setView();
        $('loading').hidden = true;
    } catch (error) {
        if (token !== generation) return;
        console.warn('舰队模型加载失败',error);
        $('loading').textContent = '三维模型未能打开。可重选藏品，或在「模型资料」查看对照图片。';
    }
}
function home() {
    ++generation;
    clearGunDemo();
    opened = false;partMenu.bind(null);
    if (frameId) cancelAnimationFrame(frameId);
    frameId = previous = 0;
    audible = false;
    syncAudio();
    pressed('sound',false);
    $('intro').hidden = $('cover').hidden = false;
    $('home').hidden = canvas.hidden = $('gallery-ui').hidden = $('loading').hidden = true;
    for (const b of $('cards').children) b.setAttribute('aria-pressed','false');
}
$('enter').onclick = () => select(current);
$('home').onclick = home;
$('info').onclick = () => $('archive').showModal();
$('motion').onclick = () => {
    running = !running;
    if (demo) demo.once = false;
    pressed('motion',running);
    $('motion').textContent = running ? '暂停' : '播放';
    previous = 0;
    syncAudio();
    schedule();
};
$('orbit').onclick = () => { spinning = !spinning; pressed('orbit',spinning); schedule(); };
$('water').onclick = () => {
    water = !water;
    pressed('water',water);
    setView();
};
$('light').onclick = () => { dusk = !dusk; pressed('light',dusk); updateLighting(); schedule(); };
$('sound').onclick = () => {
    audible = !audible;
    pressed('sound',audible);
    syncAudio();
};
lens.onchange = () => {
    partMenu.clear();
    if (!demo) aimPlan = manualTurn = manualElevation = null;
    setView();
};
$('traverse').oninput = () => {
    manualTurn = $('traverse').valueAsNumber;
    aimTurret(details.mounts[0], manualTurn, manualElevation);
};
$('elevation').oninput = () => {
    manualElevation = $('elevation').valueAsNumber;
    aimTurret(details.mounts[0], manualTurn, manualElevation);
};
for (const [id,amount] of [['in',.77],['out',1.3]]) {
    $(id).onclick = () => {
        if (!object) return;
        const offset = cam.position.clone().sub(orbit.target);
        offset.setLength(T.MathUtils.clamp(offset.length()*amount,orbit.minDistance,orbit.maxDistance));
        cam.position.copy(orbit.target).add(offset);
        orbit.update();
        schedule();
    };
}
$('expand').onclick = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (stage.classList.contains('expanded')) stage.classList.remove('expanded');
    else try { await stage.requestFullscreen(); } catch { stage.classList.add('expanded'); }
};
document.addEventListener('keydown',e => { if (e.key === 'Escape') stage.classList.remove('expanded'); });
document.addEventListener('visibilitychange',() => { previous = 0; syncAudio(); schedule(); });
new ResizeObserver(() => { projection(); if (opened && object) setView(); }).observe(canvas);
const initial = location.hash.slice(1);
if (Object.hasOwn(records,initial)) select(initial);

