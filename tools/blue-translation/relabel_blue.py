import bpy
import bmesh
import json
import math
import os
import subprocess
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(root, "tools", "green-translation"))
import patch_convert as mesh

SURFACE = 22.0
TEXT_FLOOR = {
    "all": 17.028,
    "different": 17.130,
    "finish": 17.002,
    "good": 17.198,
    "same": 17.028,
}
BRAILLE = {
    "all": ("WSZYSTKO", [[2, 4, 5, 6], [2, 3, 4], [1, 3, 5, 6], [1, 3, 4, 5, 6], [2, 3, 4], [2, 3, 4, 5], [1, 3], [1, 3, 5]]),
    "different": ("INNY", [[2, 4], [1, 3, 4, 5], [1, 3, 4, 5], [1, 3, 4, 5, 6]]),
    "finish": ("SKOŃCZYĆ", [[2, 3, 4], [1, 3], [1, 3, 5], [1, 4, 5, 6], [1, 4], [1, 3, 5, 6], [1, 3, 4, 5, 6], [1, 4, 6]]),
    "good": ("DOBRZE", [[1, 4, 5], [1, 3, 5], [1, 2], [1, 2, 3, 5], [1, 3, 5, 6], [1, 5]]),
    "same": ("TAKI SAM", [[2, 3, 4, 5], [1], [1, 3], [2, 4], [], [2, 3, 4], [1], [1, 3, 4]]),
}
BRAILLE_PATCH = [(-13.3, -26), (-5.7, -26), (-5.7, 26), (-13.3, 26)]
CELL_STEP = 6.2
DOT_COLUMN_STEP = 2.5
PATCHED_TEXT_MODELS = {"all", "finish", "good", "same"}


def inside(point, polygon, tolerance=0):
    x, y = point
    return all(
        (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= -tolerance
        for a, b in zip(polygon, polygon[1:] + polygon[:1])
    )


def cut_polygon(bm, polygon, cutoff, surface):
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
        geom = list({v for face in faces for v in face.verts})
        geom += list({edge for face in faces for edge in face.edges})
        geom += faces
        bmesh.ops.bisect_plane(
            bm, geom=geom, dist=0.000001, plane_co=(*a, 0), plane_no=normal,
            clear_inner=False, clear_outer=False,
        )
    removed = [
        face for face in bm.faces
        if min(v.co.z for v in face.verts) > cutoff
        and inside(face.calc_center_median()[:2], polygon, -0.00001)
    ]
    if not removed:
        raise RuntimeError(
            f"Patch contains no faces above z={cutoff}; "
            f"bounds=({x0}, {x1}, {y0}, {y1})"
        )
    bmesh.ops.delete(bm, geom=removed, context="FACES")
    boundary_edges = [edge for edge in bm.edges if len(edge.link_faces) == 1]
    adjacent = {}
    for edge in boundary_edges:
        for vertex in edge.verts:
            if abs(vertex.co.z - surface) > 0.1:
                raise RuntimeError(f"Unexpected boundary height: {vertex.co[:]}")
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
            raise RuntimeError("Patch boundary intersects itself")
        ring.append(following)
        previous, current = current, following
    if len(ring) != len(adjacent):
        raise RuntimeError("Patch has multiple boundaries")
    return ring


def fill_surface(bm, boundary):
    bm.faces.new(boundary)


def patch(bm, forward, inverse, polygon, cutoff, build):
    saved = {vertex: vertex.co.copy() for vertex in bm.verts}
    for vertex in bm.verts:
        vertex.co.x, vertex.co.y = forward(vertex.co.x, vertex.co.y)
    boundary = cut_polygon(bm, polygon, cutoff, SURFACE)
    build(bm, boundary)
    for vertex in bm.verts:
        vertex.co.x, vertex.co.y = inverse(vertex.co.x, vertex.co.y)
    for vertex, coordinates in saved.items():
        if vertex.is_valid:
            vertex.co = coordinates
    defects = sum(not edge.is_manifold for edge in bm.edges)
    if defects:
        raise RuntimeError(f"Patch produced {defects} non-manifold edges")


def text_transform(bm, name):
    points = [v.co.copy() for v in bm.verts if 16.9 <= v.co.z <= 17.4 and v.co.x > 0]
    if len(points) < 20:
        raise RuntimeError(f"Expected engraved-text floor, found {len(points)} vertices")
    mx = sum(p.x for p in points) / len(points)
    my = sum(p.y for p in points) / len(points)
    xx = sum((p.x - mx) ** 2 for p in points)
    yy = sum((p.y - my) ** 2 for p in points)
    xy = sum((p.x - mx) * (p.y - my) for p in points)
    angle = 0.5 * math.atan2(2 * xy, xx - yy)
    c, s = math.cos(angle), math.sin(angle)
    projected = [(c * p.x + s * p.y, -s * p.x + c * p.y) for p in points]
    u0, u1 = min(p[0] for p in projected), max(p[0] for p in projected)
    v0, v1 = min(p[1] for p in projected), max(p[1] for p in projected)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    center_x, center_y = c * cu - s * cv, s * cu + c * cv
    width, height = u1 - u0, v1 - v0

    def convex_hull(local_points, padding):
        unique = sorted(set((round(x, 6), round(y, 6)) for x, y in local_points))

        def cross(origin, a, b):
            return (a[0] - origin[0]) * (b[1] - origin[1]) - (a[1] - origin[1]) * (b[0] - origin[0])

        lower = []
        for point in unique:
            while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
                lower.pop()
            lower.append(point)
        upper = []
        for point in reversed(unique):
            while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
                upper.pop()
            upper.append(point)
        hull = lower[:-1] + upper[:-1]
        hx = sum(p[0] for p in hull) / len(hull)
        hy = sum(p[1] for p in hull) / len(hull)
        return [
            (x + padding * (x - hx) / math.hypot(x - hx, y - hy),
             y + padding * (y - hy) / math.hypot(x - hx, y - hy))
            for x, y in hull
        ]

    glyph_patches = []
    if name in PATCHED_TEXT_MODELS:
        floor_faces = {
            face for face in bm.faces
            if all(abs(vertex.co.z - TEXT_FLOOR[name]) < 0.002 and vertex.co.x > 0 for vertex in face.verts)
        }
        while floor_faces:
            seed = floor_faces.pop()
            component = {seed}
            stack = [seed]
            while stack:
                face = stack.pop()
                for edge in face.edges:
                    for neighbor in edge.link_faces:
                        if neighbor in floor_faces:
                            floor_faces.remove(neighbor)
                            component.add(neighbor)
                            stack.append(neighbor)
            vertices = {vertex for face in component for vertex in face.verts}
            local = [
                (c * vertex.co.x + s * vertex.co.y - cu,
                 -s * vertex.co.x + c * vertex.co.y - cv)
                for vertex in vertices
            ]
            glyph_patches.append(convex_hull(local, 0.05))

    def forward(x, y):
        return c * (x - center_x) + s * (y - center_y), -s * (x - center_x) + c * (y - center_y)

    def inverse(u, v):
        return center_x + c * u - s * v, center_y + s * u + c * v

    label_height = min(3.2, height - 0.4)
    text_polygon = [
        (-width / 2 + 0.1, -label_height / 2),
        (width / 2 - 0.1, -label_height / 2),
        (width / 2 - 0.1, label_height / 2),
        (-width / 2 + 0.1, label_height / 2),
    ]
    return forward, inverse, text_polygon, glyph_patches, width, height, label_height


def refill_engraving(obj, inverse, width, height, floor):
    half_width, half_height = width / 2 + 0.35, height / 2 + 0.35
    corners = [
        (-half_width, -half_height), (half_width, -half_height),
        (half_width, half_height), (-half_width, half_height),
    ]
    vertices = []
    for z in (floor - 0.02, SURFACE):
        vertices.extend((*inverse(u, v), z) for u, v in corners)
    faces = [
        (3, 2, 1, 0), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    data = bpy.data.meshes.new("Engraving refill")
    data.from_pydata(vertices, [], faces)
    data.update()
    filler = bpy.data.objects.new("Engraving refill", data)
    bpy.context.collection.objects.link(filler)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new(name="Refill English engraving", type="BOOLEAN")
    modifier.operation = "UNION"
    modifier.solver = "EXACT"
    modifier.object = filler
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(filler, do_unlink=True)
    check = bmesh.new()
    check.from_mesh(obj.data)
    defects = sum(not edge.is_manifold for edge in check.edges)
    check.free()
    if defects:
        raise RuntimeError(f"Refilling the English engraving produced {defects} non-manifold edges")


def apply_boolean(target, operand, operation):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name=operation.title(), type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(operand, do_unlink=True)
    check = bmesh.new()
    check.from_mesh(target.data)
    defects = sum(not edge.is_manifold for edge in check.edges)
    check.free()
    if defects:
        raise RuntimeError(f"{operation} produced {defects} non-manifold edges")


def carve_text_boolean(obj, inverse, label, width, height, floor):
    glyph_file = os.path.join(mesh.work, "glyphs.mjs")
    shapes = json.loads(subprocess.run(
        ["node", glyph_file, label], cwd=mesh.work, check=True, capture_output=True,
        text=True, encoding="utf-8",
    ).stdout)
    points = [point for shape in shapes for ring in shape for point in ring]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
    scale = min((width - 0.4) / (xmax - xmin), (min(3.2, height - 0.4) - 0.4) / (ymax - ymin))
    bm = bmesh.new()
    for shape in shapes:
        tops, bottoms = [], []
        for ring in shape:
            coords = [
                ((x - (xmin + xmax) / 2) * scale, (y - (ymin + ymax) / 2) * scale)
                for x, y in ring
            ]
            top = [bm.verts.new((x, y, SURFACE + 0.1)) for x, y in coords]
            bottom = [bm.verts.new((x, y, floor - 0.1)) for x, y in coords]
            mesh.walls(bm, top, bottom)
            tops.append(top)
            bottoms.append(bottom)
        mesh.triangulate(bm, tops[0], tops[1:], True)
        mesh.triangulate(bm, bottoms[0], bottoms[1:], False)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    defects = sum(not edge.is_manifold for edge in bm.edges)
    if defects:
        bm.free()
        raise RuntimeError(f"Polish text cutter has {defects} non-manifold edges")
    for vertex in bm.verts:
        vertex.co.x, vertex.co.y = inverse(vertex.co.x, vertex.co.y)
    data = bpy.data.meshes.new("Polish text cutter")
    bm.to_mesh(data)
    bm.free()
    data.update()
    cutter = bpy.data.objects.new("Polish text cutter", data)
    bpy.context.collection.objects.link(cutter)
    apply_boolean(obj, cutter, "DIFFERENCE")
    print("Created recessed text", label, "at scale", round(scale, 3), flush=True)


def add_text(bm, forward, inverse, label, width, height, floor):
    glyph_file = os.path.join(mesh.work, "glyphs.mjs")
    shapes = json.loads(subprocess.run(
        ["node", glyph_file, label], cwd=mesh.work, check=True, capture_output=True,
        text=True, encoding="utf-8",
    ).stdout)
    points = [point for shape in shapes for ring in shape for point in ring]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
    label_height = min(3.2, height - 0.4)
    scale = min((width - 0.4) / (xmax - xmin), (label_height - 0.4) / (ymax - ymin))
    for shape in shapes:
        points = [point for ring in shape for point in ring]
        x0, x1 = min(p[0] for p in points), max(p[0] for p in points)
        y0, y1 = min(p[1] for p in points), max(p[1] for p in points)
        margin = 0.2
        polygon = [
            ((x0 - (xmin + xmax) / 2) * scale - margin, (y0 - (ymin + ymax) / 2) * scale - margin),
            ((x1 - (xmin + xmax) / 2) * scale + margin, (y0 - (ymin + ymax) / 2) * scale - margin),
            ((x1 - (xmin + xmax) / 2) * scale + margin, (y1 - (ymin + ymax) / 2) * scale + margin),
            ((x0 - (xmin + xmax) / 2) * scale - margin, (y1 - (ymin + ymax) / 2) * scale + margin),
        ]

        def carve(bmesh_data, boundary):
            tops, bottoms = [], []
            for ring in shape:
                coords = [
                    ((x - (xmin + xmax) / 2) * scale, (y - (ymin + ymax) / 2) * scale)
                    for x, y in ring
                ]
                top = [bmesh_data.verts.new((x, y, SURFACE)) for x, y in coords]
                bottom = [bmesh_data.verts.new((x, y, floor)) for x, y in coords]
                mesh.walls(bmesh_data, top, bottom)
                tops.append(top)
                bottoms.append(bottom)
            for island in tops[1:]:
                mesh.triangulate(bmesh_data, island, [], True)
            mesh.triangulate(bmesh_data, bottoms[0], bottoms[1:], True)
            mesh.triangulate(bmesh_data, boundary, [tops[0]], True, polygon)

        patch(bm, forward, inverse, polygon, floor - 0.02, carve)
    print("Created text", label, "at scale", round(scale, 3), flush=True)


def add_text_combined(bm, boundary, polygon, label, width, height, floor):
    glyph_file = os.path.join(mesh.work, "glyphs.mjs")
    shapes = json.loads(subprocess.run(
        ["node", glyph_file, label], cwd=mesh.work, check=True, capture_output=True,
        text=True, encoding="utf-8",
    ).stdout)
    points = [point for shape in shapes for ring in shape for point in ring]
    xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
    ymin, ymax = min(p[1] for p in points), max(p[1] for p in points)
    scale = min((width - 0.4) / (xmax - xmin), (height - 0.4) / (ymax - ymin))
    openings = []
    for shape in shapes:
        tops, bottoms = [], []
        for ring in shape:
            coords = [
                ((x - (xmin + xmax) / 2) * scale, (y - (ymin + ymax) / 2) * scale)
                for x, y in ring
            ]
            top = [bm.verts.new((x, y, SURFACE)) for x, y in coords]
            bottom = [bm.verts.new((x, y, floor)) for x, y in coords]
            mesh.walls(bm, top, bottom)
            tops.append(top)
            bottoms.append(bottom)
        openings.append(tops[0])
        for island in tops[1:]:
            mesh.triangulate(bm, island, [], True)
        mesh.triangulate(bm, bottoms[0], bottoms[1:], True)
    mesh.triangulate(bm, boundary, openings, True, polygon)
    print("Created text", label, "at scale", round(scale, 3), flush=True)


def add_braille(bm, boundary, cells):
    dot_radius = 0.75
    dot_height = 0.67
    radius = math.sqrt(dot_radius ** 2 - (dot_radius - dot_height) ** 2)
    center_z = SURFACE + dot_height - dot_radius
    theta = math.acos((SURFACE - center_z) / dot_radius)
    slots = len(cells)
    first_cell_start = (CELL_STEP * (slots - 1) - DOT_COLUMN_STEP) / 2
    holes = []
    for index, dots in enumerate(cells):
        cell_start = first_cell_start - index * CELL_STEP
        for dot in dots:
            x = -12.0 + ((dot - 1) % 3) * DOT_COLUMN_STEP
            y = cell_start + (DOT_COLUMN_STEP if dot >= 4 else 0)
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
    mesh.triangulate(bm, boundary, holes, True, BRAILLE_PATCH)
    print("Created Braille dots", len(holes), flush=True)


def erase_source_braille(bm):
    candidates = {
        face for face in bm.faces
        if all(
            SURFACE + 0.05 < vertex.co.z < SURFACE + 1.5
            and -14.5 < vertex.co.x < -5.5
            for vertex in face.verts
        )
    }
    centers = []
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
        x0, x1 = min(v.co.x for v in vertices), max(v.co.x for v in vertices)
        y0, y1 = min(v.co.y for v in vertices), max(v.co.y for v in vertices)
        centers.append(((x0 + x1) / 2, (y0 + y1) / 2))
    if not centers:
        raise RuntimeError("Could not isolate source Braille dots")
    print("Found source Braille dots", len(centers), flush=True)
    for x, y in centers:
        polygon = [
            (x + math.cos(2 * math.pi * i / 32), y + math.sin(2 * math.pi * i / 32))
            for i in range(32)
        ]
        patch(
            bm, lambda px, py: (px, py), lambda px, py: (px, py), polygon,
            SURFACE - 0.01,
            fill_surface,
        )


def remove_collinear_degenerates(bm):
    while True:
        degenerate = next((face for face in bm.faces if face.calc_area() <= 1e-12), None)
        if degenerate is None:
            return
        if len(degenerate.verts) != 3:
            raise RuntimeError("Cannot repair a non-triangle zero-area face")
        vertices = list(degenerate.verts)
        def line_error(vertex):
            others = [candidate for candidate in vertices if candidate != vertex]
            return abs(
                (vertex.co - others[0].co).length
                + (vertex.co - others[1].co).length
                - (others[0].co - others[1].co).length
            )

        middle = min(vertices, key=line_error)
        others = [vertex for vertex in vertices if vertex != middle]
        error = abs(
            (middle.co - others[0].co).length
            + (middle.co - others[1].co).length
            - (others[0].co - others[1].co).length
        )
        if error > 0.000001:
            raise RuntimeError(f"Zero-area triangle is not collinear: {error}")
        bmesh.ops.dissolve_verts(
            bm, verts=[middle], use_face_split=False, use_boundary_tear=False,
        )
        bmesh.ops.triangulate(bm, faces=list(bm.faces))


def convert(name):
    label, cells = BRAILLE[name]
    output_directory = os.environ.get(
        "BLUE_OUTPUT_DIR", os.path.join(root, "Polish", "Blue symbols"),
    )
    destination = os.path.join(output_directory, name + "_v4_fixed_pl.stl")
    if os.path.exists(destination):
        raise RuntimeError(f"Refusing to overwrite {destination}")
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source = os.path.join(root, "Original English", "Blue symbols", name + "_v4_fixed.stl")
    bpy.ops.wm.stl_import(filepath=source, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if any(not edge.is_manifold for edge in bm.edges):
        raise RuntimeError(f"English source {name} has non-manifold edges")
    before = (
        min(v.co.x for v in bm.verts), max(v.co.x for v in bm.verts),
        min(v.co.y for v in bm.verts), max(v.co.y for v in bm.verts),
        min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts),
    )
    text_forward, text_inverse, text_polygon, glyph_patches, text_width, source_text_height, text_height = text_transform(bm, name)
    if name in PATCHED_TEXT_MODELS:
        for glyph_patch in glyph_patches:
            patch(
                bm, text_forward, text_inverse, glyph_patch, TEXT_FLOOR[name] - 0.02,
                fill_surface,
            )
        patch(
            bm, text_forward, text_inverse, text_polygon, TEXT_FLOOR[name] - 0.02,
            lambda bmesh_data, boundary:
                add_text_combined(
                    bmesh_data, boundary, text_polygon, label, text_width, text_height, TEXT_FLOOR[name],
                ),
        )
    else:
        bm.free()
        refill_engraving(obj, text_inverse, text_width, source_text_height, TEXT_FLOOR[name])
        carve_text_boolean(
            obj, text_inverse, label, text_width, source_text_height, TEXT_FLOOR[name],
        )
        bm = bmesh.new()
        bm.from_mesh(obj.data)
    erase_source_braille(bm)
    patch(
        bm, lambda x, y: (x, y), lambda x, y: (x, y), BRAILLE_PATCH,
        SURFACE - 0.01, lambda bmesh_data, boundary: add_braille(bmesh_data, boundary, cells),
    )
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    remove_collinear_degenerates(bm)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    defects = sum(not edge.is_manifold for edge in bm.edges)
    zero_area = sum(face.calc_area() <= 1e-12 for face in bm.faces)
    if defects or zero_area:
        raise RuntimeError(
            f"Final {name} mesh has {defects} non-manifold edges and {zero_area} zero-area faces"
        )
    after = (
        min(v.co.x for v in bm.verts), max(v.co.x for v in bm.verts),
        min(v.co.y for v in bm.verts), max(v.co.y for v in bm.verts),
        min(v.co.z for v in bm.verts), max(v.co.z for v in bm.verts),
    )
    if any(abs(a - b) > 0.01 for a, b in zip(before, after)):
        raise RuntimeError(f"{name} bounding box changed: {before} -> {after}")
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
    for model in sys.argv[sys.argv.index("--") + 1:]:
        convert(model)
