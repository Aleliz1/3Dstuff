import bpy
import bmesh
import json
import math
import os
import subprocess
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, "tools", "green-translation"))
import patch_convert as mesh

TEXT_POLYGON = [(-6.4, -3.3), (6, -3.3), (6, 4.4), (-4.3, 4.4), (-6.4, 0.9)]
BRAILLE_POLYGON = [(-8.6, -1.9), (8.6, -1.9), (8.6, 5.8), (-8.6, 5.8)]
BRAILLE_CELLS = [[2, 4], [2, 4, 6], [1, 4, 6]]
SURFACE = 16.0
FLOOR = 11.13
TEXT_ANGLE = math.radians(149)


def inside(point, polygon, tolerance=0):
    x, y = point
    return all(
        (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -tolerance
        for a, b in zip(polygon, polygon[1:] + polygon[:1])
    )


def text_local(x, y):
    c, s = math.cos(TEXT_ANGLE), math.sin(TEXT_ANGLE)
    return c * (x - 32) + s * (y - 1.2), -s * (x - 32) + c * (y - 1.2)


def text_world(x, y):
    c, s = math.cos(TEXT_ANGLE), math.sin(TEXT_ANGLE)
    return 32 + c * x - s * y, 1.2 + s * x + c * y


def braille_local(x, y):
    return y, -x


def braille_world(x, y):
    return -y, x


def cut_polygon(bm, polygon, cutoff):
    x0, x1 = min(p[0] for p in polygon), max(p[0] for p in polygon)
    y0, y1 = min(p[1] for p in polygon), max(p[1] for p in polygon)
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        normal = (a[1] - b[1], b[0] - a[0], 0)
        faces = []
        for face in bm.faces:
            xs = [v.co.x for v in face.verts]
            ys = [v.co.y for v in face.verts]
            if (
                max(v.co.z for v in face.verts) > cutoff
                and max(xs) >= x0 - 0.01 and min(xs) <= x1 + 0.01
                and max(ys) >= y0 - 0.01 and min(ys) <= y1 + 0.01
            ):
                faces.append(face)
        edges = {edge for face in faces for edge in face.edges}
        verts = {v for face in faces for v in face.verts}
        bmesh.ops.bisect_plane(
            bm, geom=list(verts) + list(edges) + faces, dist=0.000001,
            plane_co=(*a, 0), plane_no=normal, clear_inner=False, clear_outer=False,
        )
    removed = [
        face for face in bm.faces
        if min(v.co.z for v in face.verts) > cutoff
        and inside(face.calc_center_median()[:2], polygon, -0.00001)
    ]
    if not removed:
        raise RuntimeError("Patch contains no faces")
    bmesh.ops.delete(bm, geom=removed, context="FACES")
    edges = [edge for edge in bm.edges if len(edge.link_faces) == 1]
    adjacent = {}
    for edge in edges:
        for v in edge.verts:
            if abs(v.co.z - SURFACE) > 0.1:
                raise RuntimeError(f"Unexpected boundary height: {v.co[:]}")
        a, b = edge.verts
        adjacent.setdefault(a, []).append(b)
        adjacent.setdefault(b, []).append(a)
    if not adjacent or any(len(neighbors) != 2 for neighbors in adjacent.values()):
        raise RuntimeError("Patch boundary is not a simple loop")
    start = next(iter(adjacent))
    ring, previous, current = [start], None, start
    while True:
        a, b = adjacent[current]
        following = a if a != previous else b
        if following == start:
            break
        if following in ring:
            raise RuntimeError("Boundary intersects itself")
        ring.append(following)
        previous, current = current, following
    if len(ring) != len(adjacent):
        raise RuntimeError("Multiple patch boundaries")
    print("Removed faces", len(removed), "boundary vertices", len(ring), flush=True)
    return ring


def lettering(bm, boundary):
    command = ["node", os.path.join(mesh.work, "glyphs.mjs"), "IŚĆ"]
    shapes = json.loads(subprocess.run(
        command, check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout)
    points = [p for shape in shapes for ring in shape for p in ring]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
    scale = min(9.6 / (xmax - xmin), 5.5 / (ymax - ymin))
    openings = []
    for shape in shapes:
        tops, bottoms = [], []
        for ring in shape:
            coords = [
                (4.8 + (x - xmax) * scale, 0.2 + (y - (ymin + ymax) / 2) * scale)
                for x, y in ring
            ]
            if not all(inside(p, TEXT_POLYGON) for p in coords):
                raise RuntimeError("Lettering exceeds its patch")
            top = [bm.verts.new((x, y, SURFACE)) for x, y in coords]
            bottom = [bm.verts.new((x, y, FLOOR)) for x, y in coords]
            mesh.walls(bm, top, bottom)
            tops.append(top)
            bottoms.append(bottom)
        openings.append(tops[0])
        for island in tops[1:]:
            mesh.triangulate(bm, island, [], True)
        mesh.triangulate(bm, bottoms[0], bottoms[1:], True)
    mesh.triangulate(bm, boundary, openings, True, TEXT_POLYGON)


def braille(bm, boundary):
    dot_radius = 0.75
    dot_height = 0.67
    radius = math.sqrt(dot_radius ** 2 - (dot_radius - dot_height) ** 2)
    center_z = SURFACE + dot_height - dot_radius
    theta = math.acos((SURFACE - center_z) / dot_radius)
    holes = []
    for cell, dots in enumerate(BRAILLE_CELLS):
        for dot in dots:
            x = -7.45 + cell * 6.2 + (2.5 if dot >= 4 else 0)
            y = 4.25 - ((dot - 1) % 3) * 2.5
            first = mesh.circle(bm, x, y, SURFACE, radius)
            holes.append(first)
            previous = first
            for step in range(1, 8):
                angle = theta * (1 - step / 8)
                ring = mesh.circle(
                    bm, x, y, center_z + dot_radius * math.cos(angle),
                    dot_radius * math.sin(angle),
                )
                mesh.walls(bm, previous, ring)
                previous = ring
            apex = bm.verts.new((x, y, SURFACE + dot_height))
            for i in range(len(previous)):
                bm.faces.new((previous[i], previous[(i + 1) % len(previous)], apex))
    mesh.triangulate(bm, boundary, holes, True, BRAILLE_POLYGON)


def patch(bm, forward, inverse, polygon, cutoff, build):
    saved = {v: v.co.copy() for v in bm.verts}
    for v in bm.verts:
        v.co.x, v.co.y = forward(v.co.x, v.co.y)
    boundary = cut_polygon(bm, polygon, cutoff)
    build(bm, boundary)
    for v in bm.verts:
        v.co.x, v.co.y = inverse(v.co.x, v.co.y)
    for v, coordinates in saved.items():
        if v.is_valid:
            v.co = coordinates
    defects = sum(not edge.is_manifold for edge in bm.edges)
    if defects:
        raise RuntimeError(f"Patch produced {defects} non-manifold edges")


def main():
    destination = os.path.join(mesh.output, "go_v4_fixed_pl.stl")
    if os.path.exists(destination):
        raise RuntimeError(f"Refusing to overwrite {destination}")
    os.makedirs(mesh.output, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source = os.path.join(root, "Original English", "Red Symbols", "go_v4_fixed.stl")
    bpy.ops.wm.stl_import(filepath=source, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if any(not edge.is_manifold for edge in bm.edges):
        raise RuntimeError("English source has non-manifold edges")
    patch(bm, text_local, text_world, TEXT_POLYGON, 11.12, lettering)
    patch(bm, braille_local, braille_world, BRAILLE_POLYGON, 15.9, braille)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not edge.is_manifold for edge in bm.edges):
        raise RuntimeError("Final mesh has non-manifold edges")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(
        filepath=destination, export_selected_objects=True, forward_axis="Y", up_axis="Z",
    )
    print("Exported", destination, flush=True)


if __name__ == "__main__":
    main()
