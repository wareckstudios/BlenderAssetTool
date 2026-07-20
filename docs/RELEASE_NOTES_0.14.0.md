# BlenderTool 0.14.0

BlenderTool 0.14.0 is the stabilization and localization update for Blender
4.5.1 LTS. It introduces an add-on-local English/German interface without
changing generator geometry, technical identifiers, LOD behavior, Collision,
Unreal export conventions, or manifests.

## Interface localization

- English is the canonical default for new installations.
- German is available from the compact **Language** selector at the top of the
  main BlenderTool panel and from the add-on preferences.
- The selection uses one persistent `AddonPreferences.language` Enum with the
  stable identifiers `ENGLISH` and `GERMAN`.
- Panel and operator titles, buttons, property names and hover descriptions,
  Enum labels and descriptions, status text, warnings, and reports update
  immediately without re-registering the add-on.
- Missing translations fall back to English; unknown keys are returned in a
  controlled, non-throwing form so a panel cannot fail because of text lookup.
- All productive translations are centralized in `utils/localization.py`.

## Asset-neutral terminology

- The shared export mode now reads **Selected Asset** in English and
  **Ausgewähltes Asset** in German.
- **All Assets** replaces the obsolete **All Lamp Types** wording.
- Generic generator, material, LOD, validation, and export messages now use
  asset-neutral terminology.
- Historical internal IDs such as `lamp_asset_type`,
  `blendertool.export_selected_lamp_type`, and
  `blendertool.export_all_lamp_types` remain unchanged for `.blend`, script,
  and operator compatibility.

## Stability and tests

- Language switching rebinds RNA presentation metadata with identical property
  identifiers; Scene values are retained.
- LOD status storage now uses stable status identifiers and a neutral summary
  payload, translated only when drawn.
- User-facing operator failures are concise and localized, while technical
  exception details remain available in Blender's console.
- New tests cover English defaults, complete paired catalogs, controlled
  fallback, unknown keys, live ENGLISH → GERMAN → ENGLISH switching, localized
  RNA metadata and export terms, stable settings, and language-independent
  object, role, material-slot, LOD, filename, and manifest data.
- Installation coverage now includes disable/re-enable and localization-class
  cleanup.

No final public release package or batch-generation workflow is introduced by
this task; those remain part of roadmap task 6.
