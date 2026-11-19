import bpy
import bmesh
import os
import sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relabel_go as model


def load(file):
    bpy.ops.wm.stl_import(filepath=file, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    stats = {
        "triangles": len(bm.faces),
        "bad_edges": sum(not edge.is_manifold for edge in bm.edges),
        "min": [min(v.co[i] for v in bm.verts) for i in range(3)],
        "max": [max(v.co[i] for v in bm.verts) for i in range(3)],
    }
    return bm, BVHTree.FromBMesh(bm), stats


def ray(tree, position, direction):
    return tree.ray_cast(Vector(position), Vector(direction), 150)[0]


source = os.path.join(model.root, "Original English", "Red Symbols", "go_v4_fixed.stl")
candidate = os.path.join(model.mesh.output, "go_v4_fixed_pl.stl")
original, src, before = load(source)
result, dst, after = load(candidate)
print("Source", before, "Result", after, flush=True)
if after["bad_edges"] or before["min"] != after["min"] or before["max"] != after["max"]:
    raise RuntimeError("Topology or bounding box mismatch")

expected = ({2, 4}, {2, 4, 6}, {1, 4, 6})
centers = []
for cell, dots in enumerate(expected):
    for dot in range(1, 7):
        u = -7.45 + cell * 6.2 + (2.5 if dot >= 4 else 0)
        v = 4.25 - ((dot - 1) % 3) * 2.5
        x, y = -v, u
        point = ray(dst, (x, y, 40), (0, 0, -1))
        if point is None:
            raise RuntimeError("Missing Braille surface")
        height = point.z - 16
        if dot in dots:
            centers.append((x, y))
            if not 0.63 < height < 0.71:
                raise RuntimeError(f"Missing dot: cell {cell}, dot {dot}")
        elif abs(height) > 0.06:
            raise RuntimeError(f"Unexpected dot: cell {cell}, dot {dot}")
for xi in range(-14, 5):
    for yi in range(-21, 22):
        x, y = xi * 0.4, yi * 0.4
        point = ray(dst, (x, y, 40), (0, 0, -1))
        if point is None:
            raise RuntimeError("Missing Braille-strip surface")
        if point.z > 16.06 and not any((x-dx)**2 + (y-dy)**2 < 0.9**2 for dx, dy in centers):
            raise RuntimeError(f"Stray raised feature at {x},{y}")

tested, maximum = 0, 0


def compare(position, direction):
    global tested, maximum
    a, b = ray(src, position, direction), ray(dst, position, direction)
    if (a is None) != (b is None):
        raise RuntimeError(f"Changed surface at {position}")
    if a is not None:
        distance = (a-b).length
        maximum = max(maximum, distance)
        if distance > 0.005:
            raise RuntimeError(f"Geometry changed outside patches: {position}, {distance}")
    tested += 1


for x in range(-9, 43):
    for y in range(-29, 30):
        u, v = model.text_local(x, y)
        if model.inside((u, v), model.TEXT_POLYGON, 0.05):
            continue
        u, v = model.braille_local(x, y)
        if model.inside((u, v), model.BRAILLE_POLYGON, 0.05):
            continue
        compare((x, y, 40), (0, 0, -1))
        compare((x, y, -10), (0, 0, 1))
for y in range(-28, 29, 2):
    for z in range(-5, 23, 2):
        if z >= 11:
            continue
        compare((-20, y, z), (1, 0, 0))
        compare((55, y, z), (-1, 0, 0))

print("Verified 8 dots for iść; all 18 dot positions; stray-feature grid.", flush=True)
print("Unchanged-geometry rays", tested, "maximum delta", maximum, flush=True)
original.free()
result.free()
