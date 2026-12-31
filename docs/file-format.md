---
title: File Format Versions
---

# File Format Versions

An HB Model saved to HBJSON records which Honeybee-PH file format it uses. The number is
separate from the package version. It goes up only when older versions can no longer read
new files correctly.

| Format | Written by | In the file |
|---|---|---|
| 1 | Honeybee-PH 1.x | No `format_version`. Building Segments are in `bldg_segments`. |
| 2 | Honeybee-PH 2.x | `format_version: 2` in the Model's `ph` and `ph_hvac` properties. Building Segments are in `building_segments`. |

Honeybee-PH 2.x reads both formats and always writes format 2. The Python property is
still `model.properties.ph.bldg_segments`.

Inside an HB Model, a Shade or Face whose `ph` and `ph_hvac` properties hold only default
values writes neither dict, so both keys can be absent from its `properties`. A non-zero
`id_num` is still written, in `ph`. An Aperture always writes its `ph` dict,
because versions up to 2.0.7 cannot load an HB Room's Aperture without it.

## "Saved by a newer version of Honeybee-PH"

The file uses a later format than the installed version knows. Nothing was loaded and the
file is not damaged. Update, then load it again:

- **Rhino / Grasshopper:** download and run the latest `hbph_installer.ghx` from the
  [releases page](https://github.com/PH-Tools/honeybee_grasshopper_ph/releases/latest),
  then restart Rhino.
- **Python:** `pip install --upgrade honeybee-ph PHX`

## "Failed to apply ph properties to the Model: 'bldg_segments'"

Honeybee-PH 1.x shows this for a format 2 file. It has no version check, so it stops at the
first key it cannot find. Update to 2.x in the same way.

## Standalone HB Rooms

Only an HB Model carries `format_version`. HB Rooms saved on their own do not, and
Honeybee-PH 1.x loads HB Rooms saved by 2.x without their Thermal Bridges and without a
message. Save an HB Model to share work between versions.

## Applying properties to an existing Model

To load an edited, reordered, or duplicate-identifier HBJSON dictionary, construct a fresh
Model with `Model.from_dict(data)` and keep the original Model until loading succeeds.

Direct calls to `model.properties.ph.apply_properties_from_dict(data)` and
`model.properties.ph_hvac.apply_properties_from_dict(data)` are supported only
when `data` matches the host Model's geometry hierarchy, record types, counts, order, and
Model-wide unique identifiers per host kind across Rooms, Faces, Apertures, Doors, and
Shades. Mismatched geometry order, missing or duplicate identifiers, wrong record types, or
validation errors raised while reading property values abort before any attribute on the
host Model is modified.
