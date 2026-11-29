import bmesh
import bpy
import math
import os
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
green_tools = os.path.join(root, "tools", "green-translation")
sys.path.insert(0, green_tools)
import patch_convert as mesh

DOT_RADIUS = 0.75
DOT_HEIGHT = 0.67
DOT_STEP = 2.5
CELL_STEP = 6.2
DOT_SEGMENTS = 32


def inside(point, polygon):
    x, y = point
    inside = False
    for first, second in zip(polygon, polygon[1:] + polygon[:1]):
        if (first[1] > y) != (second[1] > y):
            crossing_x = (
                (second[0] - first[0]) * (y - first[1])
                / (second[1] - first[1])
                + first[0]
            )
            if x < crossing_x:
                inside = not inside
    return inside


def cut_patch(bm, polygon, cutoff, surface):
    x0 = min(point[0] for point in polygon)
    x1 = max(point[0] for point in polygon)
    y0 = min(point[1] for point in polygon)
    y1 = max(point[1] for point in polygon)
    for first, second in zip(polygon, polygon[1:] + polygon[:1]):
        normal = (first[1] - second[1], second[0] - first[0], 0)
        faces = []
        for face in bm.faces:
            xs = [vertex.co.x for vertex in face.verts]
            ys = [vertex.co.y for vertex in face.verts]
            if (
                max(vertex.co.z for vertex in face.verts) > cutoff
                and max(xs) >= x0 - 0.01
                and min(xs) <= x1 + 0.01
                and max(ys) >= y0 - 0.01
                and min(ys) <= y1 + 0.01
            ):
                faces.append(face)
        geom = list({vertex for face in faces for vertex in face.verts})
        geom.extend({edge for face in faces for edge in face.edges})
        geom.extend(faces)
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            dist=0.000001,
            plane_co=(first[0], first[1], 0),
            plane_no=normal,
            clear_inner=False,
            clear_outer=False,
        )
    removed = [
        face for face in bm.faces
        if min(vertex.co.z for vertex in face.verts) > cutoff
        and inside(face.calc_center_median()[:2], polygon)
    ]
    if not removed:
        raise RuntimeError("Patch contains no removable faces")
    bmesh.ops.delete(bm, geom=removed, context="FACES")

    boundary_edges = [edge for edge in bm.edges if len(edge.link_faces) == 1]
    adjacency = {}
    for edge in boundary_edges:
        for vertex in edge.verts:
            if abs(vertex.co.z - surface) > 1.0:
                raise RuntimeError(
                    f"Unexpected patch boundary height: {tuple(vertex.co)}"
                )
        first, second = edge.verts
        adjacency.setdefault(first, []).append(second)
        adjacency.setdefault(second, []).append(first)
    if not adjacency or any(len(neighbors) != 2 for neighbors in adjacency.values()):
        raise RuntimeError("Patch boundary is not a simple loop")
    start = next(iter(adjacency))
    ring = [start]
    previous = None
    current = start
    while True:
        first, second = adjacency[current]
        following = first if first != previous else second
        if following == start:
            break
        ring.append(following)
        previous, current = current, following
    if len(ring) != len(adjacency):
        raise RuntimeError("Patch has multiple boundaries")
    return ring


def add_dots(bm, boundary, polygon, surface, positions):
    radius = math.sqrt(DOT_RADIUS ** 2 - (DOT_RADIUS - DOT_HEIGHT) ** 2)
    center_z = surface + DOT_HEIGHT - DOT_RADIUS
    holes = []
    for x, y in positions:
        first = mesh.circle(bm, x, y, surface, radius, DOT_SEGMENTS)
        holes.append(first)
        previous = first
        initial_angle = math.acos((surface - center_z) / DOT_RADIUS)
        for step in range(1, 9):
            angle = initial_angle * (1 - step / 9)
            ring = mesh.circle(
                bm,
                x,
                y,
                center_z + DOT_RADIUS * math.cos(angle),
                DOT_RADIUS * math.sin(angle),
                DOT_SEGMENTS,
            )
            mesh.walls(bm, previous, ring)
            previous = ring
        apex = bm.verts.new((x, y, surface + DOT_HEIGHT))
        for side in range(len(previous)):
            bm.faces.new((
                previous[side],
                previous[(side + 1) % len(previous)],
                apex,
            ))
    mesh.triangulate(bm, boundary, holes, True, False, 0.01)


def update_model(source_path, destination, surface, cutoff, polygon, positions):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.wm.stl_import(filepath=source_path, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = cut_patch(bm, polygon, cutoff, surface)
    add_dots(bm, boundary, polygon, surface, positions)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    defects = sum(not edge.is_manifold for edge in bm.edges)
    if defects:
        raise RuntimeError(f"Final mesh has {defects} non-manifold edges")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    bpy.ops.wm.stl_export(
        filepath=destination,
        export_selected_objects=True,
        forward_axis="Y",
        up_axis="Z",
    )


like_source = os.path.join(root, "Polish", "Red Symbols", "like_v4_fixed_pl.stl")
like_destination = like_source
like_polygon = [(-50, -15), (-42, -15), (-42, 15), (-50, 15)]
like_cells = [[1, 2, 3], [1, 3, 6], [1, 2], [2, 4], [1, 5, 6]]
first_cell = -(CELL_STEP * (len(like_cells) - 1) + DOT_STEP) / 2
like_positions = []
for index, dots in enumerate(like_cells):
    y = first_cell + index * CELL_STEP
    for dot in dots:
        like_positions.append((
            -48.412 + ((dot - 1) % 3) * DOT_STEP,
            y + (DOT_STEP if dot >= 4 else 0),
        ))

not_source = os.path.join(root, "Polish", "Yellow Symbols", "not_v4_fixed_pl.stl")
not_destination = not_source
not_polygon = [(12, -15), (31.6, -15), (31.6, 15), (12, 15)]
not_cells = [[1, 3, 4, 5], [2, 4], [1, 5]]
not_positions = []
for index, dots in enumerate(not_cells):
    x = 13.0 + index * CELL_STEP
    for dot in dots:
        not_positions.append((
            x + (DOT_STEP if dot >= 4 else 0),
            7.5 - (DOT_STEP if dot >= 4 else 0),
        ))

update_model(
    like_source,
    like_destination,
    22.096,
    21.686,
    like_polygon,
    like_positions,
)
update_model(
    not_source,
    not_destination,
    19.95,
    19.90,
    not_polygon,
    not_positions,
)
