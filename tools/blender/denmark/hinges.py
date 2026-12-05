"""Movable exterior surfaces. Mesh UVs are authored in place before re-centring."""
import bmesh
from mathutils import Matrix, Vector


def pivot(obj, xyz, part, axis, travel, view):
    obj.data.transform(Matrix.Translation(-Vector(xyz)))
    obj.location=xyz
    obj['part']=part
    obj['axis']=axis
    obj['travel']=travel
    obj['mode']='turn'
    obj['view']=view


def split_tail(obj, collection, hinge, part, axis):
    # Both halves retain the original UV loops, including the aircraft livery.
    flap=obj.copy()
    flap.data=obj.data.copy()
    flap.name=part.title()
    collection.objects.link(flap)
    for half,moving in ((obj,False),(flap,True)):
        bm=bmesh.new()
        bm.from_mesh(half.data)
        result=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                plane_co=hinge,plane_no=(0,1,0),dist=.00001,
                clear_inner=moving,clear_outer=not moving)
        edges=[edge for edge in result['geom_cut'] if isinstance(edge,bmesh.types.BMEdge) and edge.is_valid and edge.is_boundary]
        if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        bm.to_mesh(half.data)
        bm.free()
        half.data.update()
    pivot(flap,hinge,part,axis,18,[3.4,1.8,-3.5])
