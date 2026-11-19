import bpy
import bmesh
import os
import sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
output = (
    sys.argv[sys.argv.index("--") + 1]
    if "--" in sys.argv
    else os.path.join(root, "Polish", "Blue symbols")
)
specs = {
    "all": [[2, 4, 5, 6], [2, 3, 4], [1, 3, 5, 6], [1, 3, 4, 5, 6],
            [2, 3, 4], [2, 3, 4, 5], [1, 3], [1, 3, 5]],
    "different": [[2, 4], [1, 3, 4, 5], [1, 3, 4, 5], [1, 3, 4, 5, 6]],
    "finish": [[2, 3, 4], [1, 3], [1, 3, 5], [1, 4, 5, 6],
               [1, 4], [1, 3, 5, 6], [1, 3, 4, 5, 6], [1, 4, 6]],
    "good": [[1, 4, 5], [1, 3, 5], [1, 2], [1, 2, 3, 5], [1, 3, 5, 6], [1, 5]],
    "same": [[2, 3, 4, 5], [1], [1, 3], [2, 4], [], [2, 3, 4], [1], [1, 3, 4]],
}
surface = 22.0


def load(path):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.wm.stl_import(filepath=path, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bounds = (
        [min(vertex.co[i] for vertex in bm.verts) for i in range(3)],
        [max(vertex.co[i] for vertex in bm.verts) for i in range(3)],
    )
    defects = sum(not edge.is_manifold for edge in bm.edges)
    zero_area = sum(face.calc_area() == 0 for face in bm.faces)
    tree = BVHTree.FromBMesh(bm, epsilon=0)
    return bm, tree, bounds, defects, zero_area


def ray(tree, x, y):
    location, _, _, _ = tree.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)), 100)
    if location is None:
        raise RuntimeError(f"No surface at ({x}, {y})")
    return location.z


for name, cells in specs.items():
    source_path = os.path.join(root, "Original English", "Blue symbols", name + "_v4_fixed.stl")
    candidate_path = os.path.join(output, name + "_v4_fixed_pl.stl")
    original, _, source_bounds, _, _ = load(source_path)
    candidate, tree, candidate_bounds, defects, zero_area = load(candidate_path)
    if defects or zero_area:
        raise RuntimeError(f"{name}: {defects} non-manifold edges, {zero_area} zero-area faces")
    if any(
        abs(expected - actual) > 0.01
        for expected_bound, actual_bound in zip(source_bounds, candidate_bounds)
        for expected, actual in zip(expected_bound, actual_bound)
    ):
        raise RuntimeError(f"{name}: model bounds changed")

    first_cell_start = (6.2 * (len(cells) - 1) - 2.5) / 2
    for index, expected in enumerate(cells):
        cell_start = first_cell_start - index * 6.2
        for dot in range(1, 7):
            x = -12.0 + ((dot - 1) % 3) * 2.5
            y = cell_start + (2.5 if dot >= 4 else 0)
            height = ray(tree, x, y) - surface
            if dot in expected and not 0.63 < height < 0.71:
                raise RuntimeError(f"{name}: wrong raised dot in cell {index + 1}, position {dot}: {height}")
            if dot not in expected and abs(height) > 0.01:
                raise RuntimeError(f"{name}: unexpected raised dot in cell {index + 1}, position {dot}: {height}")

    print(name, "Braille verified", len(cells), "cells", flush=True)
    original.free()
    candidate.free()
