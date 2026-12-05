import {EXHIBIT_SCALE, loadOcean, lightFleetMaterials, createBowSpray} from './fleet-ocean.mjs';
import {hullOnSwell, waterHeightAt} from './fleet-bow-spray.mjs';

export function surfaceHeight(site, seconds) {
    return EXHIBIT_SCALE * waterHeightAt(site.x / EXHIBIT_SCALE, site.z / EXHIBIT_SCALE, seconds);
}

export function vesselMotion(x, z, heading, length, seconds) {
    const scale = EXHIBIT_SCALE;
    const motion = hullOnSwell(x/scale, z/scale, Math.PI/2-heading, length/scale, 1.8, seconds);
    return {height: motion.heave*scale, pitch: motion.pitch, spray: motion.spray};
}

export async function makeSea(scene, renderer) {
    const ocean = await loadOcean(EXHIBIT_SCALE);
    lightFleetMaterials(scene, renderer, ocean);
    scene.add(ocean.dome, ocean.surface);
    const {uniforms} = ocean;
    const sprayHeight = {value:1};
    const forHull = createBowSpray(sprayHeight, uniforms);
    const plumes = [];
    let shown = true;
    function light(dusk, sunOverride = null) {
        if (sunOverride) uniforms.sunDir.value.set(...sunOverride).normalize();
        else uniforms.sunDir.value.set(dusk ? -.76 : -.61, dusk ? .15 : .34, -.72).normalize();
        uniforms.horizonColor.value.setHex(dusk ? 0xd9a176 : 0xbac6cc);
        uniforms.zenithColor.value.setHex(dusk ? 0x4b5f73 : 0x6b7f8d);
        uniforms.lightColor.value.setHex(dusk ? 0xffc688 : 0xe8ece8);
        uniforms.waterColor.value.setHex(dusk ? 0x091620 : 0x0b1b24);
        uniforms.scatterColor.value.setHex(dusk ? 0x132b34 : 0x16333c);
        uniforms.hazeDensity.value = dusk ? .00046 : .00056;
        uniforms.seaChop.value = dusk ? 1.18 : 1.28;
        uniforms.cloudCover.value = dusk ? .72 : .96;
        scene.environmentIntensity = dusk ? .44 : .35;
    }
    light(false);
    return {
        light,
        uniforms,
        visible(on) {
            shown = on;
            ocean.dome.visible = ocean.surface.visible = on;
        },
        update(camera, seconds, poses) {
            ocean.time.value = seconds;
            ocean.dome.position.copy(camera.position);
            ocean.surface.position.set(camera.position.x, 0, camera.position.z);
            ocean.styles.fill(0);
            sprayHeight.value = renderer.domElement.height;
            plumes.forEach(p => { if (p) p.spray.visible = false; });
            poses.forEach(({x,z,heading,length},i) => {
                if (length <= 1) return;
                ocean.hulls.set([x,z,Math.sin(heading),Math.cos(heading)],i*4);
                ocean.styles.set([length,.96,1,.48],i*4);
                if (!plumes[i]) {
                    plumes[i] = forHull(1);
                    scene.add(plumes[i].spray);
                }
                const plume = plumes[i];
                const m = vesselMotion(x,z,heading,length,seconds);
                plume.spray.visible = shown && m.spray > .010;
                plume.power.value = m.spray;
                plume.clock.value = seconds;
                plume.spray.position.set(x,m.height,z);
                plume.spray.rotation.set(0,heading-Math.PI/2,m.pitch,'YXZ');
                plume.spray.material.uniforms.span.value = length;
            });
        },
    };
}

