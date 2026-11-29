# Polish translation: technical notes

These notes contain the Braille cells, mesh checks, and generation workflows
for the Polish models. For model links, translation status, and printing
cautions, see the [README](README.md).

The [Polish](Polish/) folder mirrors the print-colour folders in
[Original English](Original%20English/). Keep the English originals unchanged.
Polish filenames retain the English model key and add `_pl`, for example
`go_v4_fixed_pl.stl`.

## Model details and checks

### ISO 17049:2013 Braille geometry

The applicable standard is [ISO 17049:2013](https://standards.iteh.ai/catalog/standards/iso/324db3ce-3b08-420c-af93-d12684a2e98c/iso-17049-2013),
*Accessible design - Application of Braille on signage, equipment and
appliances*. Its relevant ranges are:

- vertical dot spacing: 2.2-2.8 mm
- horizontal dot spacing: 2.0-2.8 mm
- Braille cell spacing: 5.1-6.8 mm
- line spacing: 10.0-15.0 mm
- dot base diameter: 1.0-1.7 mm
- perpendicular dot height: 0.3-0.7 mm; the standard recommends more than
  0.5 mm for outdoor use and transport vehicles
- dot profile: rounded, not flat or pointed

The repository's current values remain the practical implementation baseline:

- dot base diameter: 1.50 mm
- dot height: 0.67 mm
- horizontal dot spacing: 2.50 mm
- horizontal Braille-cell pitch: 6.20 mm
- standard sphere count and apex profile checked by ray sampling

This geometry is used by the Blue, Green, Red, White, Yellow, and `go`
generators. It defines the target mesh geometry; final tactile legibility also
depends on slicer nozzle settings, material, print orientation, and real tactile
review. All current chosen dimensions fall within the ISO ranges above.

### Blue models: wording and checks

The approved Polish labels are uppercase in the recessed lettering; Braille is
lowercase. The space in `taki sam` is represented by a blank Braille cell.

| English | Polish | Braille cells | Dot numbers per cell |
| --- | --- | --- | --- |
| all | wszystko | ⠺⠎⠵⠽⠎⠞⠅⠕ | 2456, 234, 1356, 13456, 234, 2345, 13, 135 |
| different | inny | ⠊⠝⠝⠽ | 24, 1345, 1345, 13456 |
| finish | skończyć | ⠎⠅⠕⠹⠉⠵⠽⠩ | 234, 13, 135, 1456, 14, 1356, 13456, 146 |
| good | dobrze | ⠙⠕⠃⠗⠵⠑ | 145, 135, 12, 1235, 1356, 15 |
| same | taki sam | ⠞⠁⠅⠊⠀⠎⠁⠍ | 2345, 1, 13, 24, blank, 234, 1, 134 |

The English lettering and raised Braille were replaced while retaining the
symbols, print-colour assignment, and original bounding boxes. Rendered text
was visually inspected; every Braille cell and dot position was checked
geometrically. All five exported STLs have closed, consistently oriented
triangle edges and no exactly zero-area triangles. These checks do not prove
printability or tactile legibility. **Inspect the models in a slicer and have a
Polish Braille reader check a print before use.**

The blue-specific generator and validator are in
[tools/blue-translation](tools/blue-translation/). They use Blender 4.5 and the
Node.js helpers/dependencies in `tools/green-translation`. The generator is
calibrated to these five blue models only and refuses to overwrite outputs.
To generate a fresh candidate batch from the workspace root, set
`BLUE_OUTPUT_DIR` to a new folder, then run:

```powershell
$env:BLUE_OUTPUT_DIR = 'tools\blue-translation\output'
blender --background --factory-startup --python-exit-code 1 --python tools\blue-translation\relabel_blue.py -- all different finish good same
blender --background --factory-startup --python-exit-code 1 --python tools\blue-translation\validate.py -- tools\blue-translation\output
```

Run `node tools\green-translation\topology.mjs <candidate.stl>` on each
candidate as a separate exact-coordinate topology check.

### Green models: wording and checks

The user confirmed these Polish labels. The engraved lettering is uppercase;
Braille uses lowercase, as in the English originals. A blank cell separates the
two words in `w górę`.

| English | Polish | Braille cells | Dot numbers per cell |
| --- | --- | --- | --- |
| in | w | ⠺ | 2456 |
| on | na | ⠝⠁ | 1345, 1 |
| up | w górę | ⠺⠀⠛⠬⠗⠱ | 2456, blank, 1245, 346, 1235, 156 |

The original recessed English text and raised English Braille were replaced;
the central symbols and print-colour assignment were retained. All three
exported STLs have the same bounding boxes as their English originals. Their
triangle edges were checked for closed, consistently oriented adjacency;
1,414 sampled rays per model outside the edited areas matched the originals
within 0.000006 STL coordinate units. Braille dot centres, empty dot positions,
and a sampled grid for stray raised features were checked. Rendered lettering
was visually inspected.

An exact-coordinate check found 4, 4 and 2 zero-area triangles in `in`, `on`
and `up`, respectively, matching the counts in their corresponding originals.
These checks do not prove printability or tactile legibility. **Inspect the
models in a slicer and have a Polish Braille reader check a print before use.**

The green-specific generation and validation scripts are in
[tools/green-translation](tools/green-translation/). They use Blender 4.5,
Node.js, the Windows Arial font, and the locked npm dependencies. From that
folder, run `npm ci`, then:

```powershell
blender --background --factory-startup --python-exit-code 1 --python patch_convert.py -- in on up
blender --background --factory-startup --python-exit-code 1 --python validate.py
node topology.mjs output\in_v4_fixed_pl.stl
node topology.mjs output\on_v4_fixed_pl.stl
node topology.mjs output\up_v4_fixed_pl.stl
```

The generator writes to its ignored `output` folder and refuses to overwrite
existing outputs. It is calibrated to these three green models only; inspect and
adapt the geometry before using its approach on another colour.

### Red models: wording and checks

The approved Polish labels are uppercase in the recessed lettering; Braille is
lowercase.

| English | Polish | Braille cells | Dot numbers per cell |
| --- | --- | --- | --- |
| can | móc | ⠍⠬⠉ | 134, 346, 14 |
| do | robić | ⠗⠕⠃⠊⠩ | 1235, 135, 12, 24, 146 |
| get | dostać | ⠙⠕⠎⠞⠁⠩ | 145, 135, 234, 2345, 1, 146 |
| help | pomóc | ⠏⠕⠍⠬⠉ | 1234, 135, 134, 346, 14 |
| look | patrzeć | ⠏⠁⠞⠗⠵⠑⠩ | 1234, 1, 2345, 1235, 1356, 15, 146 |
| make | tworzyć | ⠞⠺⠕⠗⠵⠽⠩ | 2345, 2456, 135, 1235, 1356, 13456, 146 |
| open | otwierać | ⠕⠞⠺⠊⠑⠗⠁⠩ | 135, 2345, 2456, 24, 15, 1235, 1, 146 |
| put | położyć | ⠏⠕⠣⠕⠯⠽ | 1234, 135, 126, 135, 12346, 13456 |
| stop | przestać | ⠏⠗⠵⠑⠎⠞⠁⠩ | 1234, 1235, 1356, 15, 234, 2345, 1, 146 |
| turn | skręcać | ⠎⠅⠗⠱⠉⠁⠩ | 234, 13, 1235, 156, 14, 1, 146 |
| want | chcieć | ⠉⠓⠉⠊⠑⠩ | 14, 125, 14, 24, 15, 146 |

The recessed English text and raised English Braille were replaced while
retaining the raised symbols, print-colour assignment, and original bounding
boxes. All eleven STLs pass an exact-coordinate triangle-edge check with zero
bad edges; source and output zero-area-triangle counts match. For `help`,
`look`, `make`, `open`, and `want`, the source and output each retain 1, 4, 1,
1, and 1 zero-area triangles, respectively. All six Braille positions in every
cell, source-dot removal, and blank positions were checked geometrically.
Rendered lettering and preserved symbols were visually inspected. Between
41,704 and 46,500 sampled rays per model outside the edited patches matched the
English originals within 0.0000153 STL coordinate units. These checks do not
prove printability or tactile legibility. **Inspect the models in a slicer and
have a Polish Braille reader check a print before use.**

The red-specific generator is in
[tools/red-translation](tools/red-translation/). It uses Blender 4.5 and the
Node.js glyph and triangulation helpers in `tools/green-translation`; Blender's
polygon tessellator is used as a fallback when a patch fails its area or
degeneracy check.
The generator is calibrated to these eleven red models and refuses to overwrite
existing outputs. To generate a fresh candidate batch from the workspace root,
set `RED_OUTPUT_DIR` to a new folder, then run:

```powershell
$env:RED_OUTPUT_DIR = 'tools\red-translation\output'
blender --background --factory-startup --python-exit-code 1 --python tools\red-translation\relabel_red.py -- can do get help look make open put stop turn want
```

### White models: wording and checks

The user approved these translations. Lettering is uppercase; Polish Braille
uses lowercase cells.

| English | Polish | Braille cells | Dot numbers per cell |
| --- | --- | --- | --- |
| he | on | ⠕⠝ | 135, 1345 |
| i | ja | ⠚⠁ | 245, 1 |
| it | ono | ⠕⠝⠕ | 135, 1345, 135 |
| she | ona | ⠕⠝⠁ | 135, 1345, 1 |
| that | tamto | ⠞⠁⠍⠞⠕ | 2345, 1, 134, 2345, 135 |
| you | ty | ⠞⠽ | 2345, 13456 |

The recessed English text and raised English Braille were replaced while
retaining the central symbols, white print-colour assignment, and original
bounding boxes. The six exported STLs have closed, consistently oriented
triangle edges and no exactly zero-area triangles. Braille dot counts and
positions were checked geometrically; between 3,896 and 4,300 sampled rays per
model outside the edited patches matched the English originals within 0.000023
STL coordinate units. Rendered lettering and preserved symbols were visually
inspected. These checks do not prove printability or tactile legibility.
**Inspect the models in a slicer and have a Polish Braille reader check a print
before use.**

The white-specific generator is in
[tools/white-translation](tools/white-translation/). It uses Blender 4.5,
Node.js glyph helpers in `tools/green-translation`, and shared mesh helpers
from `tools/red-translation`. It refuses to overwrite existing outputs. To
generate a fresh candidate batch from the workspace root, set
`WHITE_OUTPUT_DIR` to a new folder, then run:

```powershell
$env:WHITE_OUTPUT_DIR = 'tools\white-translation\output'
blender --background --factory-startup --python-exit-code 1 --python tools\white-translation\relabel_white.py -- he i it she that you
```

### Yellow models: wording and checks

The eight new Polish labels were user-approved. Lettering is uppercase; Polish
Braille uses lowercase cells. The earlier `not` → `nie` model remains
user-confirmed and was not modified; its Braille has not been independently
validated.

| English | Polish | Braille cells | Dot numbers per cell |
| --- | --- | --- | --- |
| here | tutaj | ⠞⠥⠞⠁⠚ | 2345, 136, 2345, 1, 245 |
| more | więcej | ⠺⠊⠱⠉⠑⠚ | 2456, 24, 156, 14, 15, 245 |
| some | trochę | ⠞⠗⠕⠉⠓⠱ | 2345, 1235, 135, 14, 125, 156 |
| what | co | ⠉⠕ | 14, 135 |
| when | kiedy | ⠅⠊⠑⠙⠽ | 13, 24, 15, 145, 13456 |
| where | gdzie | ⠛⠙⠵⠊⠑ | 1245, 145, 1356, 24, 15 |
| who | kto | ⠅⠞⠕ | 13, 2345, 135 |
| why | dlaczego | ⠙⠇⠁⠉⠵⠑⠛⠕ | 145, 123, 1, 14, 1356, 15, 1245, 135 |

The English lettering and Braille were replaced while retaining the central
symbols, yellow print-colour assignment, and original bounding boxes. All
eight outputs have closed triangle edges, no newly introduced exactly
zero-area triangles, and Braille dot counts and centers matching the approved
cells. Rendered text and symbols were visually inspected. These checks do not
prove printability or tactile legibility. **Inspect the models in a slicer and
have a Polish Braille reader check a print before use.**

The yellow-specific generator and validator are in
[tools/yellow-translation](tools/yellow-translation/). They use Blender 4.5,
Node.js glyph helpers in `tools/green-translation`, and shared mesh helpers in
`tools/red-translation`. The generator refuses to overwrite existing outputs.
To generate a fresh candidate batch from the workspace root, set
`YELLOW_OUTPUT_DIR` to a new folder, then run:

```powershell
$env:YELLOW_OUTPUT_DIR = 'tools\yellow-translation\output'
blender --background --factory-startup --python-exit-code 1 --python tools\yellow-translation\relabel_yellow.py -- here more some what when where who why
blender --background --factory-startup --python-exit-code 1 --python tools\yellow-translation\validate_yellow.py -- tools\yellow-translation\output
```

Run `node tools\green-translation\topology.mjs <candidate.stl>` on each
candidate for an additional exact-coordinate topology check.

### GO revision: iść

The user requested the infinitive `iść` instead of `idź`. The revised model has
recessed **IŚĆ** lettering and lowercase Polish Braille **⠊⠪⠩** (dots **24,
246, 146**). Both [the root copy](go_v4_fixed_pl.stl) and the colour-matched
Polish copy were updated.

The model was rebuilt from the English original because the previous Polish
mesh had 487 non-manifold edges. The revised STL has 110738 triangles, no
non-manifold edges in an exact-coordinate adjacency check, no exactly zero-area
triangles, and the same bounding box as both previous versions. All 18 possible
Braille dot positions were checked (8 dots present), along with a grid for stray
raised features. Outside the edited areas, 6,180 sampled rays matched the English
original within 0.000008 STL coordinate units. The lettering was inspected in a
render. Slicer and tactile review are still required.

The revision uses [tools/relabel_go.py](tools/relabel_go.py) and the existing
green-tool dependencies. With those dependencies installed, run from the
workspace root:

```powershell
blender --background --factory-startup --python-exit-code 1 --python tools\relabel_go.py
blender --background --factory-startup --python-exit-code 1 --python tools\validate_go.py
node tools\green-translation\topology.mjs tools\green-translation\output\go_v4_fixed_pl.stl
```

The generator writes to the ignored green-tool `output` folder and refuses to
overwrite an existing candidate. It does not replace the two delivered copies.

### Existing-model assessment

The existing `like` and `not` outputs were copied, not moved, from the workspace root.
Their SHA-256 hashes match the root copies. The root files remain untouched;
use the colour-matched Polish copies for this project going forward.

Both pass binary STL record-count/length checks and contain only finite
normal and vertex coordinates. These checks do **not** establish watertightness,
correct lettering, correct Braille, or printability.

| Model | Triangles | Exactly zero-area triangles | Geometric extents (STL coordinate units) |
| --- | ---: | ---: | --- |
| like | 114996 | 24 | 52.020 x 59.000 x 26.250 |
| not | 49012 | 0 | 59.000 x 59.000 x 27.730 |

**Mesh review needed:** the existing `like` model has 24 exactly zero-area
triangles. They were not altered in this organisational batch. Review the mesh
in a slicer or mesh-validation tool before printing; this is separate from its
user-confirmed translation status.

**First-print geometry check:** `like`, `not`, and `go` now use rounded
Braille dots within the ISO 17049:2013 dimensional ranges:

| Model | Braille dots | Dot spacing | Cell pitch | Dot height | Mesh check |
| --- | ---: | --- | --- | --- | --- |
| like | 13 | 2.50 mm | 6.20 mm | 0.67 mm | 0 non-manifold edges |
| not | 8 | 2.50 mm | 6.20 mm | 0.66-0.68 mm | 0 non-manifold edges |
| go | 8 | 2.50 mm | 6.20 mm | 0.67 mm | 0 non-manifold edges |

These first-print models retain their Polish lettering and Braille, replace the
US English source geometry, and keep the original symbol, dimensions, and model
orientation. Final printability and tactile readability still require slicer
review and a Polish Braille reader test print.

### Resume instructions

All 36 models are translated. Slicer and tactile review are still outstanding.
For future additions or revisions:

1. Work on one or two models at a time rather than the whole collection.
2. Use standard Polish Braille and infinitive verb labels, as agreed with the
   user. Confirm ambiguous vocabulary before generating geometry (for example
   `get`, `turn`, `it`, `that`, and `some`). Record the chosen Polish spelling
   and Braille cells here for each newly translated model.
3. Inspect the English STL's orientation, recessed text, Braille location and
   symbol geometry. Replace both the English lettering and English Braille,
   retaining the recessed/negative-extrusion text treatment, original symbol,
   dimensions, mounting features, and print orientation. Include Polish
   diacritics in the lettering and the corresponding Polish Braille cells.
4. Use and adapt the colour-specific workflow for the chosen originals; model
   coordinates are not universal. No editable CAD source is present. On the
   machine used for these batches, `python` resolved to a Windows Store alias;
   the tested workflow used Blender's bundled Python.
5. Save each output under the matching print-colour folder in `Polish`, using
   `<english-key>_v4_fixed_pl.stl`. Never mark a renamed/copied English mesh as
   translated.
6. Check that the old English features are gone, inspect Polish text and Braille
   visually/tactually as appropriate, and validate mesh integrity and slicer
   output. Record what was actually checked, including any outstanding review.
7. Update the [model list](README.md#model-list), progress count, and these notes.
