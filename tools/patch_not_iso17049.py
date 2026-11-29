import bpy
import bmesh
import math
import os
from mathutils import Vector

root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
path = os.path.join(root, "Polish", "Yellow Symbols", "not_v4_fixed_pl.stl")
surface = 19.95
dot_radius = 0.75
dot_height = 0.67

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=path, forward_axis="Y", up_axis="Z")
obj = bpy.context.selected_objects[0]


def boolean_difference(target, cutter):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name="Braille patch cutter", type="BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def boolean_union(target, operand):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name="ISO Braille dot", type="BOOLEAN")
    modifier.operation = "UNION"
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(operand, do_unlink=True)


bpy.ops.mesh.primitive_cube_add(
    size=1,
    location=((12.0 + 31.6) / 2, 0, (surface + 30) / 2),
)
cutter = bpy.context.active_object
cutter.dimensions = (19.6, 30.0, 30.0 - surface)
cutter.update_tag()
bpy.context.view_layer.update()
boolean_difference(obj, cutter)

positions = [
    (13.0, 7.5),
    (13.0, 2.5),
    (15.5, 7.5),
    (15.5, 5.0),
    (15.5, 2.5),
    (19.2, 5.0),
    (21.7, 5.0),
    (25.4, 7.5),
    (25.4, 2.5),
    (27.9, 7.5),
    (27.9, 2.5),
]

# EN/ISO-compatible 10-dot case: remove duplicate N/E dot positions,
# then retain the exact eight dots for NIE.
positions = [
    (13.0, 7.5),
    (13.0, 2.5),
    (15.5, 5.0),
    (15.5, 2.5),
    (19.2, 5.0),
    (21.7, 5.0),
    (25.4, 7.5),
    (27.9, 2.5),
]

center_z = surface + dot_height - dot_radius
for x, y in positions:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=16,
        radius=dot_radius,
        location=(x, y, center_z),
    )
    sphere = bpy.context.active_object
    boolean_union(obj, sphere)

bm = bmesh.new()
bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
bmesh.ops.triangulate(bm, faces=list(bm.faces))
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
defects = sum(not edge.is_manifold for edge in bm.edges)
bm.to_mesh(obj.data)
bm.free()

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.wm.stl_export(
    filepath=path,
    export_selected_objects=True,
    forward_axis="Y",
    up_axis="Z",
)
print("Patched not Braille", len(positions), "dots", flush=True)
