import bpy
import bmesh
import json
import math
import os
import subprocess
import sys
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

work = os.path.dirname(os.path.abspath(__file__))
root = os.path.abspath(os.path.join(work, "..", ".."))
output = os.path.join(work, "output")
specs = {
    "in": ("W", [[2,4,5,6]], 21.962),
    "on": ("NA", [[1,3,4,5],[1]], 21.964),
    "up": ("W GÓRĘ", [[2,4,5,6],[],[1,2,4,5],[3,4,6],[1,2,3,5],[1,5,6]], 21.964),
}

def area(ring):
    return sum(a.co.x*b.co.y-b.co.x*a.co.y for a,b in zip(ring,ring[1:]+ring[:1]))/2

def orient(ring, ccw):
    return ring if (area(ring)>0) == ccw else list(reversed(ring))

def triangulate(
    bm, outside, holes, upwards, preserve_boundary=False,
    boundary_tolerance=0.000316,
):
    outside=orient(outside,True)
    segments={}
    if preserve_boundary:
        xmin=min(v.co.x for v in outside)
        xmax=max(v.co.x for v in outside)
        ymin=min(v.co.y for v in outside)
        ymax=max(v.co.y for v in outside)
        corners=preserve_boundary if isinstance(preserve_boundary,list) else [(xmin,ymin),(xmax,ymin),(xmax,ymax),(xmin,ymax)]
        corner_indices=[]
        for x,y in corners:
            index=min(range(len(outside)),key=lambda i:(outside[i].co.x-x)**2+(outside[i].co.y-y)**2)
            if (outside[index].co.x-x)**2+(outside[index].co.y-y)**2>boundary_tolerance**2:
                raise RuntimeError("Patch corner not found")
            corner_indices.append(index)
        corner_indices.sort()
        if len(set(corner_indices))!=len(corners):
            raise RuntimeError("Patch corners are not distinct")
        for i,start in enumerate(corner_indices):
            end=corner_indices[(i+1)%len(corners)]
            chain=[outside[start]]
            index=(start+1)%len(outside)
            while index!=end:
                chain.append(outside[index])
                index=(index+1)%len(outside)
            chain.append(outside[end])
            segments[(chain[0],chain[-1])]=chain
            segments[(chain[-1],chain[0])]=list(reversed(chain))
        outside=[outside[i] for i in corner_indices]
    rings = [outside] + [orient(h,False) for h in holes]
    points = [v for ring in rings for v in ring]
    coordinates=[[[v.co.x,v.co.y] for v in ring] for ring in rings]
    command=["node",os.path.join(work,"triangulate.mjs")]
    indices=json.loads(subprocess.run(command,input=json.dumps(coordinates),check=True,capture_output=True,text=True,encoding="utf-8").stdout)
    expected = abs(area(rings[0])) - sum(abs(area(h)) for h in rings[1:])

    def measured_area(triangles):
        total=0
        degenerate=False
        for tri in triangles:
            a,b,c=(points[index].co for index in tri)
            cross=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)
            total+=abs(cross)/2
            degenerate |= abs(cross)<1e-10
        return total,degenerate

    actual,degenerate=measured_area(indices)
    if degenerate or abs(expected-actual)>max(1e-5,expected*1e-5):
        indices=tessellate_polygon([[v.co for v in ring] for ring in rings])
        actual,degenerate=measured_area(indices)
    if degenerate or abs(expected-actual)>max(1e-5,expected*1e-5):
        raise RuntimeError(f"Tessellation area mismatch {expected} {actual}")

    used={index for tri in indices for index in tri}
    offset=0
    for ring in rings:
        retained=[i for i in range(len(ring)) if offset+i in used]
        if len(retained)<3:
            raise RuntimeError("Triangulator discarded a boundary")
        for i,start in enumerate(retained):
            end=retained[(i+1)%len(retained)]
            chain=[ring[start]]
            index=(start+1)%len(ring)
            while index!=end:
                chain.append(ring[index])
                index=(index+1)%len(ring)
            chain.append(ring[end])
            if len(chain)>2:
                segments[(chain[0],chain[-1])]=chain
                segments[(chain[-1],chain[0])]=list(reversed(chain))
        offset+=len(ring)
    for tri in indices:
        verts = [points[i] for i in tri]
        a,b,c = (v.co for v in verts)
        cross = (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)
        if abs(cross)<1e-10:
            raise RuntimeError(f"Zero area tessellation triangle: {[tuple(v.co) for v in verts]}")
        if (cross>0) != upwards:
            verts.reverse()
        edges=[]
        for i in range(3):
            start,end=verts[i],verts[(i+1)%3]
            chain=segments.get((start,end),[start,end])
            dx=end.co.x-start.co.x
            dy=end.co.y-start.co.y
            length=dx*dx+dy*dy
            intermediates=set(chain[1:-1])
            for candidate in points:
                if candidate==start or candidate==end:
                    continue
                cx=candidate.co.x-start.co.x
                cy=candidate.co.y-start.co.y
                t=(cx*dx+cy*dy)/length
                if 1e-8<t<1-1e-8 and abs(cx*dy-cy*dx)<1e-9:
                    intermediates.add(candidate)
            if len(intermediates)==len(chain)-2:
                edges.append(chain)
            else:
                edges.append([start]+sorted(intermediates,key=lambda v:((v.co.x-start.co.x)*dx+(v.co.y-start.co.y)*dy)/length)+[end])
        if any(len(edge)>2 for edge in edges):
            center=bm.verts.new(sum((v.co for v in verts),Vector())/3)
            for edge in edges:
                for a,b in zip(edge,edge[1:]):
                    bm.faces.new((a,b,center))
        else:
            bm.faces.new(verts)
def circle(bm, x, y, z, radius, count=32):
    phase=x*1.231+y*2.713
    return [bm.verts.new((x+radius*math.cos(2*math.pi*i/count+phase), y+radius*math.sin(2*math.pi*i/count+phase), z)) for i in range(count)]

def walls(bm, top, bottom):
    for i in range(len(top)):
        j=(i+1)%len(top)
        bm.faces.new((top[i], top[j], bottom[j], bottom[i]))

def cut_patch(bm, bounds, cutoff, surface):
    x0,x1,y0,y1 = bounds
    for normal,coordinate in [((1,0,0),x0),((1,0,0),x1),((0,1,0),y0),((0,1,0),y1)]:
        point = (coordinate,0,0) if normal[0] else (0,coordinate,0)
        faces=[]
        for face in bm.faces:
            xs=[v.co.x for v in face.verts]
            ys=[v.co.y for v in face.verts]
            if max(v.co.z for v in face.verts)>cutoff and max(xs)>=x0-0.01 and min(xs)<=x1+0.01 and max(ys)>=y0-0.01 and min(ys)<=y1+0.01:
                faces.append(face)
        edges={edge for face in faces for edge in face.edges}
        verts={vert for face in faces for vert in face.verts}
        geom=list(verts)+list(edges)+faces
        bmesh.ops.bisect_plane(bm,geom=geom,dist=0.000001,plane_co=point,plane_no=normal,clear_inner=False,clear_outer=False)
    remove=[]
    for face in bm.faces:
        c=face.calc_center_median()
        if x0+1e-5<c.x<x1-1e-5 and y0+1e-5<c.y<y1-1e-5 and min(v.co.z for v in face.verts)>cutoff:
            remove.append(face)
    if not remove:
        raise RuntimeError("Patch contained no faces")
    bmesh.ops.delete(bm,geom=remove,context="FACES")
    boundary=[edge for edge in bm.edges if len(edge.link_faces)==1]
    if not boundary:
        raise RuntimeError("No patch boundary")
    for edge in boundary:
        for v in edge.verts:
            x,y,z=v.co
            if abs(z-surface)>0.005 or not (
                abs(x-x0)<0.0001 or abs(x-x1)<0.0001 or abs(y-y0)<0.0001 or abs(y-y1)<0.0001):
                raise RuntimeError(f"Unexpected open edge at {v.co[:]}")
    adjacent={}
    for e in boundary:
        a,b=e.verts
        adjacent.setdefault(a,[]).append(b)
        adjacent.setdefault(b,[]).append(a)
    if any(len(neighbors)!=2 for neighbors in adjacent.values()):
        raise RuntimeError("Patch boundary is not a simple loop")
    start=boundary[0].verts[0]
    ring=[start]
    previous=None
    current=start
    while True:
        a,b=adjacent[current]
        next_vertex=a if a!=previous else b
        if next_vertex==start:
            break
        if next_vertex in ring:
            raise RuntimeError("Boundary loop intersects itself")
        ring.append(next_vertex)
        previous,current=current,next_vertex
    if len(ring)!=len(adjacent):
        raise RuntimeError("Multiple patch boundaries")
    print("Removed",len(remove),"faces; patch boundary vertices",len(ring),flush=True)
    return ring

def add_braille(bm, boundary, cells, surface):
    dot_radius=0.75
    dot_height=0.67
    base_radius=math.sqrt(dot_radius**2-(dot_radius-dot_height)**2)
    center_z=surface+dot_height-dot_radius
    theta=math.acos((surface-center_z)/dot_radius)
    start=-(6.2*(len(cells)-1)+2.5)/2
    holes=[]
    for i,dots in enumerate(cells):
        for dot in dots:
            x=start+i*6.2+(2.5 if dot>=4 else 0)
            y=19.5-((dot-1)%3)*2.5
            first=circle(bm,x,y,surface,base_radius)
            holes.append(first)
            prior=first
            for step in range(1,8):
                angle=theta*(1-step/8)
                ring=circle(bm,x,y,center_z+dot_radius*math.cos(angle),dot_radius*math.sin(angle))
                walls(bm,prior,ring)
                prior=ring
            apex=bm.verts.new((x,y,surface+dot_height))
            for j in range(len(prior)):
                bm.faces.new((prior[j],prior[(j+1)%len(prior)],apex))
    triangulate(bm,boundary,holes,True,True)
    print("Created Braille dots",len(holes),flush=True)

def add_text(bm, boundary, label, surface):
    cmd=["node",os.path.join(work,"glyphs.mjs"),label]
    shapes=json.loads(subprocess.run(cmd,check=True,capture_output=True,text=True,encoding="utf-8").stdout)
    outer_holes=[]
    for shape in shapes:
        tops=[]
        bottoms=[]
        for coords in shape:
            top=[bm.verts.new((x,y,surface)) for x,y in coords]
            bottom=[bm.verts.new((x,y,17.198)) for x,y in coords]
            tops.append(top)
            bottoms.append(bottom)
            walls(bm,top,bottom)
        outer_holes.append(tops[0])
        for island in tops[1:]:
            triangulate(bm,island,[],True)
        triangulate(bm,bottoms[0],bottoms[1:],True)
    triangulate(bm,boundary,outer_holes,True,True)
    print("Created text",label,"shapes",len(shapes),flush=True)

def convert(name):
    label,cells,surface=specs[name]
    os.makedirs(output,exist_ok=True)
    dest=os.path.join(output,name+"_v4_fixed_pl.stl")
    if os.path.exists(dest):
        raise RuntimeError(f"Refusing to overwrite {dest}")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source=os.path.join(root,"Original English","Green Symbols",name+"_v4_fixed.stl")
    bpy.ops.wm.stl_import(filepath=source,forward_axis="Y",up_axis="Z")
    obj=bpy.context.selected_objects[0]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    before=sum(1 for e in bm.edges if not e.is_manifold)
    if before:
        raise RuntimeError(f"Source has {before} non-manifold edges")
    boundary=cut_patch(bm,(-20,23,-24,-17.4),17.15,surface)
    add_text(bm,boundary,label,surface)
    text_defects=[e for e in bm.edges if not e.is_manifold]
    print("Text patch edge defects",len(text_defects),flush=True)
    if text_defects:
        raise RuntimeError("Text patch has non-manifold edges")
    boundary=cut_patch(bm,(-19,19,12.7,21),surface-0.01,surface)
    add_braille(bm,boundary,cells,surface)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    defects=[e for e in bm.edges if not e.is_manifold]
    print("Final edge defects",len(defects),flush=True)
    if defects:
        raise RuntimeError(f"Candidate has {len(defects)} non-manifold edges")
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.wm.stl_export(filepath=dest,export_selected_objects=True,forward_axis="Y",up_axis="Z")
    print("Exported",dest,flush=True)

if __name__=="__main__":
    for model in sys.argv[sys.argv.index("--")+1:]:
        convert(model)
