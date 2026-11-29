import bmesh
import bpy
import json
import math
import os
import subprocess
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
green_tools = os.path.join(root, "tools", "green-translation")
sys.path.insert(0, green_tools)
import patch_convert as mesh

specs = {
    "can": {
        "label": "MÓC",
        "cells": [[1, 3, 4], [3, 4, 6], [1, 4]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "do": {
        "label": "ROBIĆ",
        "cells": [[1, 2, 3, 5], [1, 3, 5], [1, 2], [2, 4], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "get": {
        "label": "DOSTAĆ",
        "cells": [[1, 4, 5], [1, 3, 5], [2, 3, 4], [2, 3, 4, 5], [1], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "help": {
        "label": "POMÓC",
        "cells": [[1, 2, 3, 4], [1, 3, 5], [1, 3, 4], [3, 4, 6], [1, 4]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "look": {
        "label": "PATRZEĆ",
        "cells": [[1, 2, 3, 4], [1], [2, 3, 4, 5], [1, 2, 3, 5], [1, 3, 5, 6], [1, 5], [1, 4, 6]],
        "surface": 21.36,
        "floor": 17.41,
        "x_offset": -42.412,
    },
    "make": {
        "label": "TWORZYĆ",
        "cells": [[2, 3, 4, 5], [2, 4, 5, 6], [1, 3, 5], [1, 2, 3, 5], [1, 3, 5, 6], [1, 3, 4, 5, 6], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
        "text_padding": 0.01,
    },
    "open": {
        "label": "OTWIERAĆ",
        "cells": [[1, 3, 5], [2, 3, 4, 5], [2, 4, 5, 6], [2, 4], [1, 5], [1, 2, 3, 5], [1], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "put": {
        "label": "POŁOŻYĆ",
        "cells": [[1, 2, 3, 4], [1, 3, 5], [1, 2, 6], [1, 3, 5], [1, 2, 3, 4, 6], [1, 3, 4, 5, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "stop": {
        "label": "PRZESTAĆ",
        "cells": [[1, 2, 3, 4], [1, 2, 3, 5], [1, 3, 5, 6], [1, 5], [2, 3, 4], [2, 3, 4, 5], [1], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
    "turn": {
        "label": "SKRĘCAĆ",
        "cells": [[2, 3, 4], [1, 3], [1, 2, 3, 5], [1, 5, 6], [1, 4], [1], [1, 4, 6]],
        "surface": 8.93,
        "floor": 4.08,
        "x_offset": 0.0,
    },
    "want": {
        "label": "CHCIEĆ",
        "cells": [[1, 4], [1, 2, 5], [1, 4], [2, 4], [1, 5], [1, 4, 6]],
        "surface": 15.99,
        "floor": 11.13,
        "x_offset": 0.0,
    },
}

source_cells = {
    "can": [[1, 4], [1], [1, 3, 4, 5]],
    "do": [[1, 4, 5], [1, 3, 5]],
    "get": [[1, 2, 4, 5], [1, 5], [2, 3, 4, 5]],
    "help": [[1, 2, 5], [1, 5], [1, 2, 3], [1, 2, 3, 4]],
    "look": [[1, 2, 3], [1, 3, 5], [1, 3, 5], [1, 3]],
    "make": [[1, 3, 4], [1], [1, 3], [1, 5]],
    "open": [[1, 3, 5], [1, 2, 3, 4], [1, 5], [1, 3, 4, 5]],
    "put": [[1, 2, 3, 4], [1, 3, 6], [2, 3, 4, 5]],
    "stop": [[2, 3, 4], [2, 3, 4, 5], [1, 3, 5], [1, 2, 3, 4]],
    "turn": [[2, 3, 4, 5], [1, 3, 6], [1, 2, 3, 5], [1, 3, 4, 5]],
    "want": [[2, 4, 5, 6], [1], [1, 3, 4, 5], [2, 3, 4, 5]],
}

DOT_STEP = 2.5
CELL_STEP = 6.2
BRAILLE_X = -6.0
DOT_RADIUS = 0.75
DOT_HEIGHT = 0.67
DOT_SEGMENTS = 32


def cross(origin, first, second):
    return (
        (first[0] - origin[0]) * (second[1] - origin[1])
        - (first[1] - origin[1]) * (second[0] - origin[0])
    )


def convex_hull(points):
    points = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    if len(points) < 3:
        raise RuntimeError("Patch needs at least three unique points")
    lower = []
    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper = []
    for point in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    hull = lower[:-1] + upper[:-1]
    if len(hull) < 3:
        raise RuntimeError("Patch hull is degenerate")
    return hull


def expand_hull(hull, padding):
    center_x = sum(point[0] for point in hull) / len(hull)
    center_y = sum(point[1] for point in hull) / len(hull)
    expanded = [
        (
            x + padding * (x - center_x) / math.hypot(x - center_x, y - center_y),
            y + padding * (y - center_y) / math.hypot(x - center_x, y - center_y),
        )
        for x, y in hull
    ]
    return convex_hull(expanded)


def inside_polygon(point, polygon, tolerance=0.00001):
    x, y = point
    inside = False
    for first, second in zip(polygon, polygon[1:] + polygon[:1]):
        if (
            abs(cross(first, second, point)) <= tolerance
            and min(first[0], second[0]) - tolerance <= x <= max(first[0], second[0]) + tolerance
            and min(first[1], second[1]) - tolerance <= y <= max(first[1], second[1]) + tolerance
        ):
            return True
        if (first[1] > y) != (second[1] > y):
            crossing_x = (second[0] - first[0]) * (y - first[1]) / (second[1] - first[1]) + first[0]
            if x < crossing_x:
                inside = not inside
    return inside


def polygon_area(polygon):
    return sum(
        first[0] * second[1] - second[0] * first[1]
        for first, second in zip(polygon, polygon[1:] + polygon[:1])
    ) / 2


def ordered_boundary(bm, cutoff, surface, surface_tolerance=0.1):
    edges = [edge for edge in bm.edges if len(edge.link_faces) == 1]
    if not edges:
        raise RuntimeError("Patch did not leave an open boundary")
    adjacency = {}
    for edge in edges:
        for vertex in edge.verts:
            if abs(vertex.co.z - surface) > surface_tolerance:
                raise RuntimeError(f"Unexpected patch boundary height: {tuple(vertex.co)}")
        first, second = edge.verts
        adjacency.setdefault(first, []).append(second)
        adjacency.setdefault(second, []).append(first)
    if any(len(neighbors) != 2 for neighbors in adjacency.values()):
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
        if following in ring:
            raise RuntimeError("Patch boundary intersects itself")
        ring.append(following)
        previous, current = current, following
    if len(ring) != len(adjacency):
        raise RuntimeError("Patch has multiple boundaries")
    return ring


def cut_patch(bm, polygon, cutoff, surface, build, surface_tolerance=0.1):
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
                and max(xs) >= x0 - 0.01 and min(xs) <= x1 + 0.01
                and max(ys) >= y0 - 0.01 and min(ys) <= y1 + 0.01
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
        and inside_polygon(face.calc_center_median()[:2], polygon)
    ]
    if not removed:
        raise RuntimeError("Patch contains no removable faces")
    bmesh.ops.delete(bm, geom=removed, context="FACES")
    boundary = ordered_boundary(bm, cutoff, surface, surface_tolerance)
    print(
        "Patch boundary",
        len(boundary),
        "corner error",
        max(
            min(math.hypot(vertex.co.x - x, vertex.co.y - y) for vertex in boundary)
            for x, y in polygon
        ),
        flush=True,
    )
    build(boundary)


def find_text_patch(bm, name, spec):
    floor = spec["floor"]
    x_offset = spec["x_offset"]
    if "text_x_bounds" in spec:
        x_min, x_max = spec["text_x_bounds"]
    else:
        x_min, x_max = spec.get("text_x_min", 15), float("inf")
    y_min, y_max = spec.get("text_y_bounds", (-float("inf"), float("inf")))
    faces = {
        face for face in bm.faces
        if all(
            abs(vertex.co.z - floor) < 0.01
            and x_min < vertex.co.x - x_offset < x_max
            and y_min < vertex.co.y < y_max
            for vertex in face.verts
        )
    }
    vertices = {vertex for face in faces for vertex in face.verts}
    if len(vertices) < spec.get("text_min_vertices", 20):
        raise RuntimeError(f"{name}: expected an engraved-text floor")

    points = [(vertex.co.x - x_offset, vertex.co.y) for vertex in vertices]
    mean_x = sum(x for x, _ in points) / len(points)
    mean_y = sum(y for _, y in points) / len(points)
    xx = sum((x - mean_x) ** 2 for x, _ in points)
    yy = sum((y - mean_y) ** 2 for _, y in points)
    xy = sum((x - mean_x) * (y - mean_y) for x, y in points)
    angle = 0.5 * math.atan2(2 * xy, xx - yy)
    cosine, sine = math.cos(angle), math.sin(angle)
    projected = [
        (
            cosine * (x - mean_x) + sine * (y - mean_y),
            -sine * (x - mean_x) + cosine * (y - mean_y),
        )
        for x, y in points
    ]
    local_hull = expand_hull(
        convex_hull(projected), spec.get("text_padding", 0.1),
    )
    u0 = min(point[0] for point in local_hull)
    u1 = max(point[0] for point in local_hull)
    v0 = min(point[1] for point in local_hull)
    v1 = max(point[1] for point in local_hull)
    world_hull = [
        (
            mean_x + x_offset + cosine * u - sine * v,
            mean_y + sine * u + cosine * v,
        )
        for u, v in local_hull
    ]
    return {
        "polygon": world_hull,
        "local_hull": local_hull,
        "center": (mean_x, mean_y),
        "angle": angle,
        "u_bounds": (u0, u1),
        "v_bounds": (v0, v1),
        "source_points": points,
    }


def read_glyphs(label):
    return json.loads(subprocess.run(
        ["node", os.path.join(green_tools, "glyphs.mjs"), label],
        cwd=green_tools,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout)


def place_text_shapes(shapes, patch, label, x_offset):
    points = [point for shape in shapes for ring in shape for point in ring]
    x0 = min(point[0] for point in points)
    x1 = max(point[0] for point in points)
    y0 = min(point[1] for point in points)
    y1 = max(point[1] for point in points)
    u0, u1 = patch["u_bounds"]
    v0, v1 = patch["v_bounds"]
    width = u1 - u0
    height = v1 - v0
    scale = min((width - 0.5) / (x1 - x0), (height - 0.5) / (y1 - y0))
    center_u = (u0 + u1) / 2
    center_v = (v0 + v1) / 2
    mean_x, mean_y = patch["center"]
    cosine, sine = math.cos(patch["angle"]), math.sin(patch["angle"])

    while scale > 0.2:
        local_shapes = [
            [
                [
                    (
                        center_u + (x - (x0 + x1) / 2) * scale,
                        center_v + (y - (y0 + y1) / 2) * scale,
                    )
                    for x, y in ring
                ]
                for ring in shape
            ]
            for shape in shapes
        ]
        if all(
            inside_polygon(point, patch["local_hull"], 0.0001)
            for shape in local_shapes for ring in shape for point in ring
        ):
            break
        scale *= 0.96
    else:
        raise RuntimeError(f"{label}: Polish text does not fit the source text area")

    world_shapes = []
    for shape in local_shapes:
        world_rings = []
        for ring in shape:
            world_rings.append([
                (
                    mean_x + x_offset + cosine * u - sine * v,
                    mean_y + sine * u + cosine * v,
                )
                for u, v in ring
            ])
        world_shapes.append(world_rings)
    return world_shapes, scale


def add_recessed_text(bm, boundary, world_shapes, surface, floor, patch_polygon):
    outer_rings = []
    for shape in world_shapes:
        top_rings = []
        bottom_rings = []
        for ring in shape:
            top = [bm.verts.new((x, y, surface)) for x, y in ring]
            bottom = [bm.verts.new((x, y, floor)) for x, y in ring]
            mesh.walls(bm, top, bottom)
            top_rings.append(top)
            bottom_rings.append(bottom)
        outer_rings.append(top_rings[0])
        for island in top_rings[1:]:
            mesh.triangulate(bm, island, [], True)
        mesh.triangulate(bm, bottom_rings[0], bottom_rings[1:], True)
    mesh.triangulate(bm, boundary, outer_rings, True, False, 0.01)


def find_source_braille(bm, name, spec):
    surface = spec["surface"]
    x_offset = spec["x_offset"]
    x_min, x_max = spec.get("braille_x_bounds", (-12, 10))
    y_min, y_max = spec.get("braille_y_bounds", (-float("inf"), float("inf")))
    candidates = {
        face for face in bm.faces
        if all(
            surface - 0.05 <= vertex.co.z <= surface + 1.5
            and x_min < vertex.co.x - x_offset < x_max
            and y_min < vertex.co.y < y_max
            for vertex in face.verts
        )
        and any(vertex.co.z > surface + 0.05 for vertex in face.verts)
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
        x0 = min(vertex.co.x - x_offset for vertex in vertices)
        x1 = max(vertex.co.x - x_offset for vertex in vertices)
        y0 = min(vertex.co.y for vertex in vertices)
        y1 = max(vertex.co.y for vertex in vertices)
        z0 = min(vertex.co.z for vertex in vertices)
        z1 = max(vertex.co.z for vertex in vertices)
        if x1 - x0 < 3 and y1 - y0 < 3 and z1 > surface + 0.5:
            centers.append(((x0 + x1) / 2, (y0 + y1) / 2))
    expected_count = (
        spec["source_dot_count"] if "source_dot_count" in spec
        else sum(len(cell) for cell in source_cells[name])
    )
    if len(centers) != expected_count:
        raise RuntimeError(
            f"{name}: expected {expected_count} source Braille dots, found {len(centers)}"
        )
    return centers


def braille_centers(cells):
    first_cell = -(CELL_STEP * (len(cells) - 1) + DOT_STEP) / 2
    centers = []
    for index, dots in enumerate(cells):
        for dot in dots:
            centers.append((
                BRAILLE_X + ((dot - 1) % 3) * DOT_STEP,
                first_cell + index * CELL_STEP + (DOT_STEP if dot >= 4 else 0),
            ))
    return centers


def braille_hull(source_centers, target_centers, x_offset, extra_centers=()):
    points = []
    for x, y in source_centers + target_centers + list(extra_centers):
        points.extend(
            (
                x + x_offset + math.cos(2 * math.pi * index / 32),
                y + math.sin(2 * math.pi * index / 32),
            )
            for index in range(32)
        )
    return expand_hull(convex_hull(points), 0.1)


def add_braille_dots(bm, boundary, cells, x_offset, surface, patch_polygon):
    radius = math.sqrt(DOT_RADIUS ** 2 - (DOT_RADIUS - DOT_HEIGHT) ** 2)
    center_z = surface + DOT_HEIGHT - DOT_RADIUS
    first_cell = -(CELL_STEP * (len(cells) - 1) + DOT_STEP) / 2
    holes = []
    for index, dots in enumerate(cells):
        cell_start = first_cell + index * CELL_STEP
        for dot in dots:
            x = x_offset + BRAILLE_X + ((dot - 1) % 3) * DOT_STEP
            y = cell_start + (DOT_STEP if dot >= 4 else 0)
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
    mesh.triangulate(bm, boundary, holes, True, patch_polygon, 0.01)


def bounds(bm):
    return tuple(
        value
        for axis in range(3)
        for value in (min(vertex.co[axis] for vertex in bm.verts),
                      max(vertex.co[axis] for vertex in bm.verts))
    )


def remove_collinear_degenerates(bm, preserved_faces):
    while True:
        degenerate = next(
            (
                face for face in bm.faces
                if face.calc_area() <= 1e-12
                and frozenset(tuple(vertex.co) for vertex in face.verts) not in preserved_faces
            ),
            None,
        )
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
        error = line_error(middle)
        if error > 0.000001:
            raise RuntimeError(f"Zero-area triangle is not collinear: {error}")
        bmesh.ops.dissolve_verts(
            bm,
            verts=[middle],
            use_face_split=False,
            use_boundary_tear=False,
        )
        bmesh.ops.triangulate(bm, faces=list(bm.faces))


def convert(name, output_directory):
    spec = specs[name]
    destination = os.path.join(output_directory, name + "_v4_fixed_pl.stl")
    if os.path.exists(destination):
        raise RuntimeError(f"Refusing to overwrite {destination}")
    os.makedirs(output_directory, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    source = os.path.join(root, "Original English", "Red Symbols", name + "_v4_fixed.stl")
    bpy.ops.wm.stl_import(filepath=source, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if any(not edge.is_manifold for edge in bm.edges):
        raise RuntimeError(f"{name}: English source is not manifold")
    source_bounds = bounds(bm)
    source_degenerate_faces = {
        frozenset(tuple(vertex.co) for vertex in face.verts)
        for face in bm.faces if face.calc_area() <= 1e-12
    }
    source_zero_area = len(source_degenerate_faces)

    text_patch = find_text_patch(bm, name, spec)
    text_shapes, text_scale = place_text_shapes(
        read_glyphs(spec["label"]), text_patch, spec["label"], spec["x_offset"],
    )
    cut_patch(
        bm,
        text_patch["polygon"],
        spec["floor"] - 0.02,
        spec["surface"],
        lambda boundary: add_recessed_text(
            bm, boundary, text_shapes, spec["surface"], spec["floor"], text_patch["polygon"],
        ),
        spec.get("surface_tolerance", 0.1),
    )

    source_dots = find_source_braille(bm, name, spec)
    target_dots = braille_centers(spec["cells"])
    dot_patch = braille_hull(source_dots, target_dots, spec["x_offset"])
    cut_patch(
        bm,
        dot_patch,
        spec["surface"] - 0.05,
        spec["surface"],
        lambda boundary: add_braille_dots(
            bm, boundary, spec["cells"], spec["x_offset"], spec["surface"], dot_patch,
        ),
    )

    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    remove_collinear_degenerates(bm, source_degenerate_faces)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    defects = sum(not edge.is_manifold for edge in bm.edges)
    zero_faces = [face for face in bm.faces if face.calc_area() <= 1e-12]
    zero_area = len(zero_faces)
    if defects or zero_area > source_zero_area:
        for face in zero_faces[:5]:
            print("Zero-area face", [tuple(vertex.co) for vertex in face.verts], flush=True)
        raise RuntimeError(
            f"{name}: {defects} non-manifold edges, "
            f"{zero_area} zero-area faces (source {source_zero_area})"
        )
    output_bounds = bounds(bm)
    if any(abs(before - after) > 0.01 for before, after in zip(source_bounds, output_bounds)):
        raise RuntimeError(f"{name}: bounding box changed: {source_bounds} -> {output_bounds}")

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(
        filepath=destination,
        export_selected_objects=True,
        forward_axis="Y",
        up_axis="Z",
    )
    print(
        name, "text scale", round(text_scale, 3), "Braille dots",
        len(target_dots), "exported", destination, flush=True,
    )


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:]
    output_directory = os.environ.get(
        "RED_OUTPUT_DIR", os.path.join(root, "Polish", "Red Symbols"),
    )
    for model in names:
        if model not in specs:
            raise RuntimeError(f"Unknown or protected red model: {model}")
        convert(model, output_directory)
