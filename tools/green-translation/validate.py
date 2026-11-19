import bpy
import bmesh
import math
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

work=os.path.dirname(os.path.abspath(__file__))
root=os.path.abspath(os.path.join(work,"..",".."))
specs={
    "in":([[2,4,5,6]],21.962),
    "on":([[1,3,4,5],[1]],21.964),
    "up":([[2,4,5,6],[],[1,2,4,5],[3,4,6],[1,2,3,5],[1,5,6]],21.964),
}

def load(file):
    bpy.ops.wm.stl_import(filepath=file,forward_axis="Y",up_axis="Z")
    obj=bpy.context.selected_objects[0]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    stats={
        "vertices":len(bm.verts),
        "triangles":len(bm.faces),
        "nonmanifold_edges":sum(not e.is_manifold for e in bm.edges),
        "zero_area_faces":sum(f.calc_area()==0 for f in bm.faces),
        "volume":bm.calc_volume(),
        "min":[min(v.co[i] for v in bm.verts) for i in range(3)],
        "max":[max(v.co[i] for v in bm.verts) for i in range(3)],
    }
    bvh=BVHTree.FromBMesh(bm,epsilon=0)
    return bm,bvh,stats

def hit(tree,position,direction):
    location,_,_,_=tree.ray_cast(Vector(position),Vector(direction),100)
    return location

for name,(cells,surface) in specs.items():
    source=os.path.join(root,"Original English","Green Symbols",name+"_v4_fixed.stl")
    candidate=os.path.join(work,"output",name+"_v4_fixed_pl.stl")
    original,src,srcstats=load(source)
    result,dst,dststats=load(candidate)
    print(name,"source",srcstats,"candidate",dststats,flush=True)
    if dststats["nonmanifold_edges"]:
        raise RuntimeError("Export has non-manifold edges")
    if any(abs(a-b)>0.00001 for field in ("min","max") for a,b in zip(srcstats[field],dststats[field])):
        raise RuntimeError("Model bounds changed")
    start=-(6.2*(len(cells)-1)+2.5)/2
    expected_centers=[]
    for i,expected in enumerate(cells):
        for dot in range(1,7):
            x=start+i*6.2+(2.5 if dot>=4 else 0)
            y=19.5-((dot-1)%3)*2.5
            if dot in expected:
                expected_centers.append((x,y))
            point=hit(dst,(x,y,40),(0,0,-1))
            if point is None:
                raise RuntimeError("Missing Braille surface")
            height=point.z-surface
            if (dot in expected and not 0.63<height<0.71) or (dot not in expected and abs(height)>0.01):
                raise RuntimeError(f"Incorrect Braille dot cell={i} dot={dot} height={height}")
    for xi in range(-47,48):
        x=xi*0.4
        for yi in range(33,52):
            y=yi*0.4
            point=hit(dst,(x,y,40),(0,0,-1))
            if point is None:
                raise RuntimeError("Missing surface in Braille region")
            if point.z>surface+0.03 and not any((x-dx)**2+(y-dy)**2<0.9**2 for dx,dy in expected_centers):
                raise RuntimeError(f"Unexpected raised feature in Braille strip at {x},{y}")
    tested=0
    worst=0
    for x in range(-24,25,2):
        for y in range(-24,25,2):
            if (-20.1<=x<=23.1 and -24.1<=y<=-17.3) or (-19.1<=x<=19.1 and 12.6<=y<=21.1):
                continue
            for position,direction in [((x,y,40),(0,0,-1)),((x,y,-5),(0,0,1))]:
                a,b=hit(src,position,direction),hit(dst,position,direction)
                if (a is None)!=(b is None):
                    raise RuntimeError(f"Unexpected changed surface {position}")
                if a is not None:
                    diff=(a-b).length
                    worst=max(worst,diff)
                    if diff>0.005:
                        raise RuntimeError(f"Unexpected changed surface {position}: {diff}")
                tested+=1
    for y in range(-24,25,2):
        for z in range(1,21,2):
            if (-24.1<=y<=-17.3 and z>17.15) or (12.6<=y<=21.1 and z>surface-0.01):
                continue
            for position,direction in [((-35,y,z),(1,0,0)),((35,y,z),(-1,0,0))]:
                a,b=hit(src,position,direction),hit(dst,position,direction)
                if (a is None)!=(b is None):
                    raise RuntimeError(f"Unexpected changed side {position}")
                if a is not None:
                    diff=(a-b).length
                    worst=max(worst,diff)
                    if diff>0.005:
                        raise RuntimeError(f"Unexpected changed side {position}: {diff}")
                tested+=1
    print(name,"braille cells checked",len(cells),"surface rays",tested,"max delta",worst,flush=True)
    original.free()
    result.free()
