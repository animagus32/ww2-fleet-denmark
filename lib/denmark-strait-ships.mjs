import {GLTFLoader} from '../runtime/vendor/fleet-three.mjs';

const embedded = JSON.parse(document.getElementById('denmark-assets')?.textContent || '{}');
const cache = new Map();
const loader = new GLTFLoader();
export function asset(key) {
    return embedded[key] || 'runtime/denmark/' + key;
}

export function model(key) {
    if (!cache.has(key)) {
        const loading = loader.loadAsync(asset(key + '.glb')).then(({scene}) => {
            scene.traverse(node => {
                if (!node.isMesh) return;
                const materials = [].concat(node.material);
                const glazing = materials.every(material => material.name === 'Canopy glass');
                node.castShadow = node.receiveShadow = !glazing;
                for (const material of materials) {
                    if (material.map) material.map.anisotropy = 8;
                }
            });
            return scene;
        });
        cache.set(key, loading.catch(error => { cache.delete(key); throw error; }));
    }
    return cache.get(key).then(template => template.clone(true));
}

// Legacy GLBs have no authored mount. Keep their original parking coordinates.
export const aviation = {
    wales:{id:'walrus',y:11.71,z:-18},
    eugen:{id:'arado',y:10.77,z:-20},
    bismarck:{id:'arado',y:11.87,z:-13},
};

export async function makeShip(id, {exhibit = true} = {}) {
    const mount = exhibit || id === 'wales' ? aviation[id] : null;
    const [ship, plane] = await Promise.all([model(id), mount ? model(mount.id) : null]);
    if (plane) {
        plane.userData.stowed=true;
        plane.rotation.y = Math.PI / 2;
        plane.position.set(0,mount.y,mount.z);
        ship.traverse(node => {
            if (node.userData.aircraftMount) plane.position.fromArray(node.userData.aircraftMount);
        });
        ship.add(plane);
    }
    return ship;
}

