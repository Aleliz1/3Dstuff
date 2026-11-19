import bmesh
import bpy
import os
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(root, "tools", "red-translation"))
import relabel_red as common

sys.path.insert(0, os.path.dirname(__file__))
import relabel_yellow as generator

names = ("here", "more", "some", "what", "when", "where", "who", "why")
output_directory = (
    sys.argv[sys.argv.index("--") + 1]
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1
    else os.path.join(root, "Polish", "Yellow Symbols")
)


def load_mesh(path):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.wm.stl_import(filepath=path, forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    return obj, bm


def mesh_bounds(bm):
    return tuple(
        value
        for axis in range(3)
        for value in (min(vertex.co[axis] for vertex in bm.verts),
                      max(vertex.co[axis] for vertex in bm.verts))
    )


def dot_centers(bm, name, cells):
    expected = generator.braille_centers(cells)
    actual = common.find_source_braille(
        bm,
        name,
        {
            "surface": generator.SURFACE,
            "x_offset": 0.0,
            "braille_x_bounds": (11, 21),
            "braille_y_bounds": (-22, 22),
            "source_dot_count": len(expected),
        },
    )
    expected_sorted = sorted((round(x, 3), round(y, 3)) for x, y in expected)
    actual_sorted = sorted((round(x, 3), round(y, 3)) for x, y in actual)
    if actual_sorted != expected_sorted:
        raise RuntimeError(f"{name}: Braille centers do not match the approved cells")
    return len(actual)


for name in names:
    source_path = os.path.join(
        root, "Original English", "Yellow Symbols", name + "_v4_fixed.stl",
    )
    output_path = os.path.join(
        output_directory, name + "_v4_fixed_pl.stl",
    )
    if not os.path.isfile(output_path):
        raise FileNotFoundError(output_path)

    _, source = load_mesh(source_path)
    source_bounds = mesh_bounds(source)
    source_zero_area = sum(face.calc_area() <= 1e-12 for face in source.faces)
    source.free()

    _, result = load_mesh(output_path)
    result_bounds = mesh_bounds(result)
    if any(abs(a - b) > 0.01 for a, b in zip(source_bounds, result_bounds)):
        raise RuntimeError(f"{name}: bounding box differs from the English source")
    bad_edges = sum(not edge.is_manifold for edge in result.edges)
    if bad_edges:
        raise RuntimeError(f"{name}: {bad_edges} non-manifold edges")
    zero_area = sum(face.calc_area() <= 1e-12 for face in result.faces)
    if zero_area > source_zero_area:
        raise RuntimeError(
            f"{name}: zero-area faces increased from {source_zero_area} to {zero_area}"
        )
    dots = dot_centers(result, name, generator.specs[name]["cells"])
    print(
        name,
        f"bounds matched; manifold; zero-area {zero_area}/{source_zero_area}; "
        f"{dots} Braille dots at approved centers",
        flush=True,
    )
    result.free()
