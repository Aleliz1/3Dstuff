import bmesh
import bpy
import math
import os
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
red_tools = os.path.join(root, "tools", "red-translation")
sys.path.insert(0, red_tools)
import relabel_red as common

specs = {
    "he": {
        "label": "ON",
        "cells": [[1, 3, 5], [1, 3, 4, 5]],
        "source_dot_count": 5,
        "surface": 21.96,
        "floor": 17.036,
    },
    "i": {
        "label": "JA",
        "cells": [[2, 4, 5], [1]],
        "source_dot_count": 2,
        "surface": 21.96,
        "floor": 17.68,
        "text_min_vertices": 4,
        "text_window": (0.479, -4.964, 4.697, -2.83, 2.741),
    },
    "it": {
        "label": "ONO",
        "cells": [[1, 3, 5], [1, 3, 4, 5], [1, 3, 5]],
        "source_dot_count": 6,
        "surface": 21.96,
        "floor": 17.46,
        "text_min_vertices": 13,
        "text_window": (0.479, -4.964, 4.697, -2.83, 2.741),
    },
    "she": {
        "label": "ONA",
        "cells": [[1, 3, 5], [1, 3, 4, 5], [1]],
        "source_dot_count": 8,
        "surface": 21.96,
        "floor": 17.524,
    },
    "that": {
        "label": "TAMTO",
        "cells": [[2, 3, 4, 5], [1], [1, 3, 4], [2, 3, 4, 5], [1, 3, 5]],
        "source_dot_count": 12,
        "surface": 21.96,
        "floor": 17.568,
    },
    "you": {
        "label": "TY",
        "cells": [[2, 3, 4, 5], [1, 3, 4, 5, 6]],
        "source_dot_count": 11,
        "surface": 21.96,
        "floor": 17.578,
    },
}

DOT_STEP = 2.5
CELL_STEP = 6.2
BRAILLE_CENTER_Y = 16.65
DOT_RADIUS = 0.75
DOT_HEIGHT = 0.67
DOT_SEGMENTS = 32


def braille_centers(cells):
    first_cell = -(CELL_STEP * (len(cells) - 1) + DOT_STEP) / 2
    centers = []
    for index, dots in enumerate(cells):
        cell_start = first_cell + index * CELL_STEP
        for dot in dots:
            centers.append((
                cell_start + (DOT_STEP if dot >= 4 else 0),
                BRAILLE_CENTER_Y + DOT_STEP - ((dot - 1) % 3) * DOT_STEP,
            ))
    return centers


def add_braille_dots(bm, boundary, cells, surface, patch_polygon):
    radius = math.sqrt(DOT_RADIUS ** 2 - (DOT_RADIUS - DOT_HEIGHT) ** 2)
    center_z = surface + DOT_HEIGHT - DOT_RADIUS
    first_cell = -(CELL_STEP * (len(cells) - 1) + DOT_STEP) / 2
    holes = []
    for index, dots in enumerate(cells):
        cell_start = first_cell + index * CELL_STEP
        for dot in dots:
            x = cell_start + (DOT_STEP if dot >= 4 else 0)
            y = BRAILLE_CENTER_Y + DOT_STEP - ((dot - 1) % 3) * DOT_STEP
            first = common.mesh.circle(bm, x, y, surface, radius, DOT_SEGMENTS)
            holes.append(first)
            previous = first
            initial_angle = math.acos((surface - center_z) / DOT_RADIUS)
            for step in range(1, 9):
                angle = initial_angle * (1 - step / 9)
                ring = common.mesh.circle(
                    bm,
                    x,
                    y,
                    center_z + DOT_RADIUS * math.cos(angle),
                    DOT_RADIUS * math.sin(angle),
                    DOT_SEGMENTS,
                )
                common.mesh.walls(bm, previous, ring)
                previous = ring
            apex = bm.verts.new((x, y, surface + DOT_HEIGHT))
            for side in range(len(previous)):
                bm.faces.new((
                    previous[side],
                    previous[(side + 1) % len(previous)],
                    apex,
                ))
    common.mesh.triangulate(bm, boundary, holes, True, patch_polygon, 0.01)


def bounds(bm):
    return tuple(
        value
        for axis in range(3)
        for value in (min(vertex.co[axis] for vertex in bm.verts),
                      max(vertex.co[axis] for vertex in bm.verts))
    )


def apply_text_window(patch, window):
    angle, u0, u1, v0, v1 = window
    mean_x, mean_y = patch["center"]
    cosine, sine = math.cos(angle), math.sin(angle)
    projected = [
        (
            cosine * (x - mean_x) + sine * (y - mean_y),
            -sine * (x - mean_x) + cosine * (y - mean_y),
        )
        for x, y in patch["source_points"]
    ]
    u0 = min(u0, min(point[0] for point in projected) - 0.15)
    u1 = max(u1, max(point[0] for point in projected) + 0.15)
    v0 = min(v0, min(point[1] for point in projected) - 0.15)
    v1 = max(v1, max(point[1] for point in projected) + 0.15)
    patch["angle"] = angle
    patch["u_bounds"] = (u0, u1)
    patch["v_bounds"] = (v0, v1)
    patch["local_hull"] = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    patch["polygon"] = [
        (
            mean_x + cosine * u - sine * v,
            mean_y + sine * u + cosine * v,
        )
        for u, v in patch["local_hull"]
    ]


def convert(name, output_directory):
    spec = specs[name]
    source_path = os.path.join(root, "Original English", "White Symbols", name + "_v4_fixed.stl")
    destination = os.path.join(output_directory, name + "_v4_fixed_pl.stl")
    if os.path.exists(destination):
        raise RuntimeError(f"Refusing to overwrite {destination}")
    os.makedirs(output_directory, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.wm.stl_import(filepath=source_path, forward_axis="Y", up_axis="Z")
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

    text_patch = common.find_text_patch(
        bm,
        name,
        {
            **spec,
            "x_offset": 0.0,
            "text_x_min": 0.0,
        },
    )
    if "text_window" in spec:
        apply_text_window(text_patch, spec["text_window"])
    print(
        name,
        "text patch",
        "center", tuple(round(value, 3) for value in text_patch["center"]),
        "angle", round(text_patch["angle"], 3),
        "u", tuple(round(value, 3) for value in text_patch["u_bounds"]),
        "v", tuple(round(value, 3) for value in text_patch["v_bounds"]),
        flush=True,
    )
    text_shapes, text_scale = common.place_text_shapes(
        common.read_glyphs(spec["label"]),
        text_patch,
        spec["label"],
        0.0,
    )
    common.cut_patch(
        bm,
        text_patch["polygon"],
        spec["floor"] - 0.02,
        spec["surface"],
        lambda boundary: common.add_recessed_text(
            bm,
            boundary,
            text_shapes,
            spec["surface"],
            spec["floor"],
            text_patch["polygon"],
        ),
    )

    braille_spec = {
        **spec,
        "x_offset": 0.0,
        "braille_x_bounds": (-14, 14),
    }
    source_dots = common.find_source_braille(bm, name, braille_spec)
    target_dots = braille_centers(spec["cells"])
    dot_patch = common.braille_hull(source_dots, target_dots, 0.0)
    common.cut_patch(
        bm,
        dot_patch,
        spec["surface"] - 0.05,
        spec["surface"],
        lambda boundary: add_braille_dots(
            bm, boundary, spec["cells"], spec["surface"], dot_patch,
        ),
    )

    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    common.remove_collinear_degenerates(bm, source_degenerate_faces)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    defects = sum(not edge.is_manifold for edge in bm.edges)
    zero_area = sum(face.calc_area() <= 1e-12 for face in bm.faces)
    if defects or zero_area > len(source_degenerate_faces):
        raise RuntimeError(
            f"{name}: {defects} non-manifold edges, "
            f"{zero_area} zero-area faces (source {len(source_degenerate_faces)})"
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
        name,
        "text scale", round(text_scale, 3),
        "source dots", len(source_dots),
        "new dots", len(target_dots),
        "exported", destination,
        flush=True,
    )


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:]
    output_directory = os.environ.get(
        "WHITE_OUTPUT_DIR", os.path.join(root, "Polish", "White Symbols"),
    )
    for model in names:
        if model not in specs:
            raise RuntimeError(f"Unknown white model: {model}")
        convert(model, output_directory)
