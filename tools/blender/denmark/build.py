"""blender -b --factory-startup --python-exit-code 1 -P tools/blender/denmark/build.py"""
from pathlib import Path
import json
import struct
import sys
import bpy
SOURCE=Path(__file__).resolve().parent
sys.path.insert(0,str(SOURCE))
sys.path.insert(0,str(SOURCE.parent/'articulation'))
from native_preview import animate_parts
from ships import PROFILES, build_ship
from aircraft import build_aircraft
from finishes import LIVERIES

def apply_paint_tints(path):
    # Blender exports the shared wear image but omits the constant paint
    # multiplier from the native MixRGB node on some exporter versions.
    raw = path.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    manifest = json.loads(raw[20:20 + size])
    for entry in manifest['materials']:
        pbr = entry['pbrMetallicRoughness']
        name = entry['name']
        if 'baseColorTexture' in pbr and name not in LIVERIES and name not in ('Teak','white-ensign','kriegsmarine-ensign'):
            pbr['baseColorFactor'] = list(bpy.data.materials[name].diffuse_color)
    block = json.dumps(manifest, separators=(',', ':')).encode()
    block += b' ' * (-len(block) % 4)
    binary = raw[20 + size:]
    header = struct.pack('<4sIII4s', b'glTF', 2, 20 + len(block) + len(binary), len(block), b'JSON')
    path.write_bytes(header + block + binary)

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    output=SOURCE.parents[2]/'runtime/denmark'
    output.mkdir(exist_ok=True)
    order=[*PROFILES,'walrus','arado']
    collections={}
    airframes={}
    for key in ('walrus','arado',*PROFILES):
        collection=bpy.data.collections.new(key)
        bpy.context.scene.collection.children.link(collection)
        collections[key]=collection
        if key in PROFILES:
            build_ship(key,collection,airframes)
        else:
            build_aircraft(key,collection)
            airframes[key]=next(obj for obj in collection.objects if obj.name.startswith('Airframe'))
    for i,key in enumerate(order):
        collection=collections[key]
        bpy.ops.object.select_all(action='DESELECT')
        for obj in collection.objects:obj.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(output/(key+'.glb')),use_selection=True,
                export_animations=False,export_extras=True,export_cameras=False,export_lights=False,export_format='GLB',export_yup=True)
        apply_paint_tints(output/(key+'.glb'))
        for obj in collection.objects:
            if obj.parent is None:obj.location.x+=i*54
    animate_parts(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/'denmark-fleet.blend'),compress=True)
build()

