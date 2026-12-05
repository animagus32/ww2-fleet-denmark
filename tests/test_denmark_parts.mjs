import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

function glb(path) {
    const bytes=readFileSync(new URL('../'+path,import.meta.url));
    return JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));
}

function check(nodes,keys){
    const joints=nodes.filter(n=>n.extras?.part);
    assert.deepEqual([...new Set(joints.map(n=>n.extras.part))].sort(),keys.sort());
    for(const {extras} of joints){
        assert.ok(Math.abs(Math.hypot(...extras.axis)-1)<1e-5 && Number.isFinite(extras.travel));
        assert.equal(extras.view.length,3);
    }
}

test('Denmark Strait ships and seaplanes expose their control surfaces',()=>{
    for(const id of ['hood','wales','eugen','bismarck','arado','walrus'])
        check(glb('runtime/denmark/'+id+'.glb').nodes,['arado','walrus'].includes(id)?['rudder','elevator']:['rudder']);
});
