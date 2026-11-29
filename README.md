# 3D Communication Symbols

This project aims to make 3D communication symbols available in many
languages. Polish translations are currently available, with lettering and
Braille in Polish, and contributions for additional languages are welcome.
The original English models come from
[Project Core's 3D Symbols](https://project-core.com/communication-systems/#tab-3dsymbols).
As stated on the source page, the models are licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The [Polish models](Polish/) are organised by print colour, just like the
[original English models](Original%20English/):
[Blue](Polish/Blue%20symbols/), [Green](Polish/Green%20Symbols/),
[Red](Polish/Red%20Symbols/), [White](Polish/White%20Symbols/), and
[Yellow](Polish/Yellow%20Symbols/).

## Before printing

The models still need slicer and tactile review. Inspect each model in a slicer
and have a Polish Braille reader check a test print before use.
Generated Braille geometry follows the dimensional ranges in
[ISO 17049:2013](https://standards.iteh.ai/catalog/standards/iso/324db3ce-3b08-420c-af93-d12684a2e98c/iso-17049-2013);
see [technical notes](TRANSLATION_NOTES.md#iso-170492013-braille-geometry).
The `like`, `not`, and `go` models have been prepared as the priority European
test-print set. Each one replaces the US English Braille geometry with the
ISO 17049:2013-compatible Polish Braille layout.

The existing `like` model has a known mesh issue and needs extra review before
printing. The Braille on the existing `like` and `not` models has not been
independently validated. See the [technical notes](TRANSLATION_NOTES.md#existing-model-assessment)
for details.

## Model list

**Progress: 36 of 36 models translated; 0 pending.**
Select an English model name to open its Polish STL. The file names retain the
English name and add `_pl`.

- **Translated (review pending):** Polish text and Braille have been generated
  and checked, but slicer and tactile review are still needed.
- **Translated (user-confirmed):** The user confirmed the existing translation;
  its Braille has not been independently validated.

| Print colour | English model | Polish word | Status |
| --- | --- | --- | --- |
| Blue | [all](Polish/Blue%20symbols/all_v4_fixed_pl.stl) | wszystko | Translated (review pending) |
| Blue | [different](Polish/Blue%20symbols/different_v4_fixed_pl.stl) | inny | Translated (review pending) |
| Blue | [finish](Polish/Blue%20symbols/finish_v4_fixed_pl.stl) | skończyć | Translated (review pending) |
| Blue | [good](Polish/Blue%20symbols/good_v4_fixed_pl.stl) | dobrze | Translated (review pending) |
| Blue | [same](Polish/Blue%20symbols/same_v4_fixed_pl.stl) | taki sam | Translated (review pending) |
| Green | [in](Polish/Green%20Symbols/in_v4_fixed_pl.stl) | w | Translated (review pending) |
| Green | [on](Polish/Green%20Symbols/on_v4_fixed_pl.stl) | na | Translated (review pending) |
| Green | [up](Polish/Green%20Symbols/up_v4_fixed_pl.stl) | w górę | Translated (review pending) |
| Red | [can](Polish/Red%20Symbols/can_v4_fixed_pl.stl) | móc | Translated (review pending) |
| Red | [do](Polish/Red%20Symbols/do_v4_fixed_pl.stl) | robić | Translated (review pending) |
| Red | [get](Polish/Red%20Symbols/get_v4_fixed_pl.stl) | dostać | Translated (review pending) |
| Red | [go](Polish/Red%20Symbols/go_v4_fixed_pl.stl) | iść | Translated (review pending) |
| Red | [help](Polish/Red%20Symbols/help_v4_fixed_pl.stl) | pomóc | Translated (review pending) |
| Red | [like](Polish/Red%20Symbols/like_v4_fixed_pl.stl) | lubię | Translated (user-confirmed) |
| Red | [look](Polish/Red%20Symbols/look_v4_fixed_pl.stl) | patrzeć | Translated (review pending) |
| Red | [make](Polish/Red%20Symbols/make_v4_fixed_pl.stl) | tworzyć | Translated (review pending) |
| Red | [open](Polish/Red%20Symbols/open_v4_fixed_pl.stl) | otwierać | Translated (review pending) |
| Red | [put](Polish/Red%20Symbols/put_v4_fixed_pl.stl) | położyć | Translated (review pending) |
| Red | [stop](Polish/Red%20Symbols/stop_v4_fixed_pl.stl) | przestać | Translated (review pending) |
| Red | [turn](Polish/Red%20Symbols/turn_v4_fixed_pl.stl) | skręcać | Translated (review pending) |
| Red | [want](Polish/Red%20Symbols/want_v4_fixed_pl.stl) | chcieć | Translated (review pending) |
| White | [he](Polish/White%20Symbols/he_v4_fixed_pl.stl) | on | Translated (review pending) |
| White | [i](Polish/White%20Symbols/i_v4_fixed_pl.stl) | ja | Translated (review pending) |
| White | [it](Polish/White%20Symbols/it_v4_fixed_pl.stl) | ono | Translated (review pending) |
| White | [she](Polish/White%20Symbols/she_v4_fixed_pl.stl) | ona | Translated (review pending) |
| White | [that](Polish/White%20Symbols/that_v4_fixed_pl.stl) | tamto | Translated (review pending) |
| White | [you](Polish/White%20Symbols/you_v4_fixed_pl.stl) | ty | Translated (review pending) |
| Yellow | [here](Polish/Yellow%20Symbols/here_v4_fixed_pl.stl) | tutaj | Translated (review pending) |
| Yellow | [more](Polish/Yellow%20Symbols/more_v4_fixed_pl.stl) | więcej | Translated (review pending) |
| Yellow | [not](Polish/Yellow%20Symbols/not_v4_fixed_pl.stl) | nie | Translated (user-confirmed) |
| Yellow | [some](Polish/Yellow%20Symbols/some_v4_fixed_pl.stl) | trochę | Translated (review pending) |
| Yellow | [what](Polish/Yellow%20Symbols/what_v4_fixed_pl.stl) | co | Translated (review pending) |
| Yellow | [when](Polish/Yellow%20Symbols/when_v4_fixed_pl.stl) | kiedy | Translated (review pending) |
| Yellow | [where](Polish/Yellow%20Symbols/where_v4_fixed_pl.stl) | gdzie | Translated (review pending) |
| Yellow | [who](Polish/Yellow%20Symbols/who_v4_fixed_pl.stl) | kto | Translated (review pending) |
| Yellow | [why](Polish/Yellow%20Symbols/why_v4_fixed_pl.stl) | dlaczego | Translated (review pending) |

## Contributing a translation

Anyone is welcome to contribute a translation into any language. Add a new
top-level language folder that mirrors the
[original English folder structure](Original%20English/) and uses the same
print-colour folder names:

- `Blue symbols/`
- `Green Symbols/`
- `Red Symbols/`
- `White Symbols/`
- `Yellow Symbols/`

Place each translated STL in the matching colour folder and keep the English
model key in the filename. Append an appropriate language code to the existing
`v4_fixed` name, for example:

```text
Spanish/Blue symbols/all_v4_fixed_es.stl
Polish/Red Symbols/go_v4_fixed_pl.stl
```

Keep the original model, dimensions, print orientation, recesses, and mounting
features unchanged. Replace both the English lettering and English Braille,
and include accurate lettering and Braille for the target language. Review
every generated model in a slicer and, where possible, have a native reader
with knowledge of the relevant Braille system check a test print.

Please describe the language, translation choices, and review status in the
pull request. Update the README model list and technical notes for the models
you add.

## More information

See the [technical notes](TRANSLATION_NOTES.md) for Braille cells, checks,
generation instructions, and guidance for future translations.
