---
title: Face properties
---

# Face properties

## `face.properties.ph.opaque_shading_factor`

The Opaque Shading Factor is the dimensionless fraction of incident solar radiation
that reaches the opaque part of a Face. Set it separately on each Face, even when
two Faces share a Construction.

```python
sheltered_wall.properties.ph.opaque_shading_factor = 0.4
exposed_wall.properties.ph.opaque_shading_factor = None
```

| Value | Effect |
| --- | --- |
| `None` (default) | Clear the override and leave the export default in effect. |
| `0.0` | Fully shaded. |
| `0.4` | Retain 40% of incident solar radiation. |
| `1.0` | Explicitly apply no reduction. |

The setter accepts finite numbers from 0 to 1 inclusive. Booleans, strings and
values outside that range raise `ValueError`. The factor is independent of solar
absorptance and window shading. Honeybee-PH does not infer it from geometry.

Standalone Face and Model HBJSON store the value at
`properties.ph.opaque_shading_factor`, including zero when `id_num` is zero.
Both omit the field when unset. In a Model, a Face with no override and a zero
ID omits the entire `ph` block. Loading either form of missing data clears a
previous override.
