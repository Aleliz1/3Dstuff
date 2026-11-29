import bpy
import bmesh
import os

try:
    from scipy.optimize import linear_sum_assignment
except ImportError:
    linear_sum_assignment = None

root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
path = os.path.join(root, "Polish", "Yellow Symbols", "not_v4_fixed_pl.stl")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=path, forward_axis="Y", up_axis="Z")
obj = bpy.context.selected_objects[0]
bm = bmesh.new()
bm.from_mesh(obj.data)

candidates = {
    face for face in bm.faces
    if all(10 < vertex.co.x < 22 and -15 < vertex.co.y < 15 for vertex in face.verts)
    and any(vertex.co.z > 20.0 for vertex in face.verts)
}
components = []
while candidates:
    seed = candidates.pop()
    component = {seed}
    stack = [seed]
    while stack:
        face = stack.pop()
        for edge in face.edges:
            for neighbor in edge.link_faces:
                if neighbor in candidates:
                    candidates.remove(neighbor)
                    component.add(neighbor)
                    stack.append(neighbor)
    vertices = {vertex for face in component for vertex in face.verts}
    xs = [vertex.co.x for vertex in vertices]
    ys = [vertex.co.y for vertex in vertices]
    zs = [vertex.co.z for vertex in vertices]
    if max(xs) - min(xs) < 3.5 and max(ys) - min(ys) < 3.5:
        components.append((
            ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2),
            vertices,
        ))

if len(components) != 8:
    raise RuntimeError(f"Expected 8 source dots, found {len(components)}")

targets = [
    (13.0, 7.5),
    (13.0, 2.5),
    (15.5, 5.0),
    (15.5, 2.5),
    (19.2, 5.0),
    (21.7, 5.0),
    (25.4, 7.5),
    (27.9, 2.5),
]
centers = [center for center, _ in components]
if linear_sum_assignment is not None:
    import numpy as np
    cost = np.array([
        [(old_x - target_x) ** 2 + (old_y - target_y) ** 2
         for target_x, target_y in targets]
        for old_x, old_y in centers
    ])
    rows, cols = linear_sum_assignment(cost)
    mapping = [(rows[index], cols[index]) for index in range(len(rows))]
else:
    from itertools import permutations
    best = None
    best_cost = float("inf")
    for permutation in permutations(range(8)):
        cost = sum(
            (centers[index][0] - targets[permutation[index]][0]) ** 2
            + (centers[index][1] - targets[permutation[index]][1]) ** 2
            for index in range(8)
        )
        if cost < best_cost:
            best_cost = cost
            best = permutation
    mapping = [(index, best[index]) for index in range(8)]

for old_index, target_index in mapping:
    old_x, old_y = centers[old_index]
    target_x, target_y = targets[target_index]
    dx = target_x - old_x
    dy = target_y - old_y
    for vertex in components[old_index][1]:
        vertex.co.x += dx
        vertex.co.y += dy

bmesh.ops.triangulate(bm, faces=list(bm.faces))
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bad_edges = sum(not edge.is_manifold for edge in bm.edges)
bm.to_mesh(obj.data)
bm.free()
if bad_edges:
    raise RuntimeError(f"Relayout produced {bad_edges} non-manifold edges")

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.wm.stl_export(
    filepath=path,
    export_selected_objects=True,
    forward_axis="Y",
    up_axis="Z",
)
print("Relayout complete", flush=True)
