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
    "here": {
        "label": "TUTAJ",
        "cells": [[2, 3, 4, 5], [1, 3, 6], [2, 3, 4, 5], [1], [2, 4, 5]],
        "source_dot_count": 11,
        "floor": 15.016,
    },
    "more": {
        "label": "WIĘCEJ",
        "cells": [[2, 4, 5, 6], [2, 4], [1, 5, 6], [1, 4], [1, 5], [2, 4, 5]],
        "source_dot_count": 12,
        "floor": 15.414,
    },
    "some": {
        "label": "TROCHĘ",
        "cells": [[2, 3, 4, 5], [1, 2, 3, 5], [1, 3, 5], [1, 4], [1, 2, 5], [1, 5, 6]],
        "source_dot_count": 11,
        "floor": 15.174,
    },
    "what": {
        "label": "CO",
        "cells": [[1, 4], [1, 3, 5]],
        "source_dot_count": 12,
        "floor": 15.048,
    },
    "when": {
        "label": "KIEDY",
        "cells": [[1, 3], [2, 4], [1, 5], [1, 4, 5], [1, 3, 4, 5, 6]],
        "source_dot_count": 13,
        "floor": 15.05,
    },
    "where": {
        "label": "GDZIE",
        "cells": [[1, 2, 4, 5], [1, 4, 5], [1, 3, 5, 6], [2, 4], [1, 5]],
        "source_dot_count": 15,
        "floor": 15.216,
    },
    "who": {
        "label": "KTO",
        "cells": [[1, 3], [2, 3, 4, 5], [1, 3, 5]],
        "source_dot_count": 10,
        "floor": 15.306,
    },
    "why": {
        "label": "DLACZEGO",
        "cells": [
            [1, 4, 5], [1, 2, 3], [1], [1, 4],
            [1, 3, 5, 6], [1, 5], [1, 2, 4, 5], [1, 3, 5],
        ],
        "source_dot_count": 12,
        "floor": 15.226,
    },
}

SURFACE = 19.95
DOT_STEP = 2.5
CELL_STEP = 6.2
LINE_STEP = 10.0
BRAILLE_BASE_X = 13.0
LINE_CELLS = 4
DOT_RADIUS = 0.75
DOT_HEIGHT = 0.67
DOT_SEGMENTS = 32
BRAILLE_REGION_CORNERS = (
    (12.0, -15.0),
    (31.6, -15.0),
    (31.6, 15.0),
    (12.0, 15.0),
)


def braille_centers(cells):
    centers = []
    for index, dots in enumerate(cells):
        row = index // LINE_CELLS
        column = index % LINE_CELLS
        cell_left = BRAILLE_BASE_X + column * CELL_STEP
        cell_top = 7.5 - row * LINE_STEP
        for dot in dots:
            centers.append((
                cell_left + (DOT_STEP if dot >= 4 else 0),
                cell_top - (DOT_STEP if dot >= 4 else 0),
            ))
    return centers


def add_braille_dots(bm, boundary, cells, patch_polygon):
    radius = math.sqrt(DOT_RADIUS ** 2 - (DOT_RADIUS - DOT_HEIGHT) ** 2)
    center_z = SURFACE + DOT_HEIGHT - DOT_RADIUS
    holes = []
    for index, dots in enumerate(cells):
        row = index // LINE_CELLS
        column = index % LINE_CELLS
        cell_left = BRAILLE_BASE_X + column * CELL_STEP
        cell_top = 7.5 - row * LINE_STEP
        for dot in dots:
            x = cell_left + (DOT_STEP if dot >= 4 else 0)
            y = cell_top - (DOT_STEP if dot >= 4 else 0)
            first = common.mesh.circle(bm, x, y, SURFACE, radius, DOT_SEGMENTS)
            holes.append(first)
            previous = first
            initial_angle = math.acos((SURFACE - center_z) / DOT_RADIUS)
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
            apex = bm.verts.new((x, y, SURFACE + DOT_HEIGHT))
            for side in range(len(previous)):
                bm.faces.new((
                    previous[side],
                    previous[(side + 1) % len(previous)],
                    apex,
                ))
    common.mesh.triangulate(bm, boundary, holes, True, False, 0.01)


def bounds(bm):
    return tuple(
        value
        for axis in range(3)
        for value in (min(vertex.co[axis] for vertex in bm.verts),
                      max(vertex.co[axis] for vertex in bm.verts))
    )


def convert(name, output_directory):
    spec = specs[name]
    source_path = os.path.join(
        root, "Original English", "Yellow Symbols", name + "_v4_fixed.stl",
    )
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
            "surface": SURFACE,
            "x_offset": 0.0,
            "text_x_bounds": (-30, 0),
            "text_y_bounds": (-30, 30),
        },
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
        SURFACE,
        lambda boundary: common.add_recessed_text(
            bm,
            boundary,
            text_shapes,
            SURFACE,
            spec["floor"],
            text_patch["polygon"],
        ),
        surface_tolerance=0.25,
    )

    braille_spec = {
        **spec,
        "surface": SURFACE,
        "x_offset": 0.0,
        "braille_x_bounds": (10, 25),
        "braille_y_bounds": (-18, 18),
    }
    source_dots = common.find_source_braille(bm, name, braille_spec)
    target_dots = braille_centers(spec["cells"])
    dot_patch = common.braille_hull(
        source_dots,
        target_dots,
        0.0,
        BRAILLE_REGION_CORNERS,
    )
    common.cut_patch(
        bm,
        dot_patch,
        SURFACE - 0.05,
        SURFACE,
        lambda boundary: add_braille_dots(
            bm, boundary, spec["cells"], dot_patch,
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
        "YELLOW_OUTPUT_DIR", os.path.join(root, "Polish", "Yellow Symbols"),
    )
    for model in names:
        if model not in specs:
            raise RuntimeError(f"Unknown yellow model: {model}")
        convert(model, output_directory)
