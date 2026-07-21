# BlenderTool — Jury Evaluation Guide

This guide provides the shortest path for evaluating BlenderTool. For complete
technical documentation, architecture, batch usage, and limitations, see the
[README](README.md).

## Project at a glance

**BlenderTool** is a Blender add-on that generates configurable street assets and
prepares them for use in an Unreal Engine workflow. It addresses the repetitive
work behind environment assets: consistent proportions and style, stable naming,
materials, LODs, simple collision, FBX export, and JSON metadata.

The current version includes:

- three street-lamp designs;
- a park bench with two variants;
- a public trash can;
- straight, curved, and four-way-intersection road modules;
- shared style and material controls;
- hybrid LOD generation;
- non-destructive FBX and JSON export; and
- atomic JSON batch generation for repeatable local workflows.

**Suggested evaluation time:** 5–10 minutes.

## Submission links

- **Demo video:** `https://youtu.be/mBtfSjlDzDQ`
- **Code repository:** `https://github.com/wareckstudios/BlenderAssetTool`

Replace both placeholders before uploading or sharing this guide.

## Requirements

- Blender 4.5.1 LTS, or Blender 5.2.0 LTS for the tested interactive workflow
- No external Python packages
- No network connection
- No OpenAI API key or other credential
- An existing writable directory if FBX export will be tested

The full automated release-candidate process is pinned to Blender 4.5.1 LTS.

## Installation

### From a prepared ZIP

Use `BlenderTool-0.15.0.zip` if it is supplied with the submission or published as
a release asset.

1. Open Blender.
2. Go to **Edit > Preferences > Add-ons**.
3. Select **Install from Disk...**.
4. Choose `BlenderTool-0.15.0.zip` and enable **BlenderTool**.
5. Return to the 3D Viewport, press `N`, and open the **BlenderTool** tab.

### Build the ZIP from the repository

Run this command from the repository root with Python 3:

```powershell
python tools/package_addon.py `
  --output "../BlenderTool-dist/BlenderTool-0.15.0.zip"
```

Blender's bundled Python can be used when `python` is not available on `PATH`:

```powershell
& "<path-to-Blender>/4.5/python/bin/python.exe" `
  tools/package_addon.py `
  --output "../BlenderTool-dist/BlenderTool-0.15.0.zip"
```

The output must be outside the repository's source directory. Install the created
ZIP using the steps above.

## Five-minute evaluation workflow

### 1. Generate an asset

1. Start with a new Blender scene.
2. Open the **BlenderTool** sidebar.
3. Under **Style Settings**, select **Grounded Stylized**.
4. Under **Asset Generator**, select **Classic Street Lamp**.
5. Choose **Generate**.

Expected result: a complete multi-part street lamp appears in the scene with
managed object names, materials, metadata, and a predictable ground-level pivot.

### 2. Create a reproducible variation

1. Keep the generated lamp selected.
2. Change **Total Height** or another supported dimension.
3. Choose **Regenerate**.

Expected result: the selected instance is replaced with a variation using the new
parameters. Other generated assets in the scene remain untouched.

### 3. Test style and material controls

1. Switch between **Grounded Stylized**, **More Realistic**, and
   **More Simplified**.
2. Regenerate the selected asset to inspect the style changes.
3. Under **Materials**, modify a supported value and choose
   **Apply Materials**.

Expected result: style presets change generator detail consistently. Material
changes can be applied without rebuilding the geometry.

### 4. Generate LODs

1. Open **Level of Detail (LOD)**.
2. Enable LOD generation.
3. Select the **Balanced** quality profile.
4. Choose **Generate / Update LODs**.

Expected result: LOD1–LOD3 are created and associated with the selected source
instance. LOD0 remains unchanged.

### 5. Export for Unreal Engine

1. Create or select an existing writable output directory.
2. Open **Unreal Export** and select that directory.
3. Keep **Merge Components**, **Generate Simple Collision**, and
   **Export JSON Manifest** enabled.
4. Enable LOD export if LODs were generated.
5. Choose **Selected Asset**, then **Export Selected Asset**.

Expected base output:

```text
SM_ClassicStreetLamp.fbx
SM_ClassicStreetLamp.json
```

When LOD export is enabled, additional files use names such as
`SM_ClassicStreetLamp_LOD1.fbx`. Simple collision is included with the base FBX.
The source scene should remain unchanged by export.

## Recommended features to inspect

- Generate multiple asset types and independent instances in one scene.
- Compare the three shared style presets on the Rich Street Lamp.
- Inspect material roles and structured object names in the Outliner.
- Generate the Straight Road, Road Curve, and Four-Way Road Intersection and
  compare their compatible connector profiles.
- Review the exported JSON manifest for parameters, dimensions, pivot, materials,
  collision, and LOD metadata.
- Review `examples/batches/build_week_demo.json` for the declarative batch format.

## How ChatGPT, GPT-5.6, and Codex were used

The project followed an iterative AI-assisted development process:

1. **ChatGPT helped frame the problem.** The initial need was to populate a
   playable but visually empty Unreal environment with coherent assets. The idea
   evolved from finding individual models into building a reusable generator.
2. **GPT-5.6 supported system planning.** It helped reason about the modular
   pipeline and break the work into focused areas such as generators, shared
   styles, materials, LODs, export, batch processing, and verification.
3. **Codex worked on scoped repository tasks.** It assisted with implementation,
   refactoring, tests, diagnosis, and documentation while using the existing code
   as context.
4. **Automated and visual checks provided evidence.** Headless Blender tests, FBX
   roundtrips, validation, and packaging checks were combined with manual review
   of geometry and controls inside Blender.
5. **The project owner made the decisions.** Requirements, priorities, art
   direction, visual assessment, and acceptance of changes remained human-led.

The working loop was:

```text
plan -> implement -> test -> inspect -> refine
```

This is a development workflow. BlenderTool itself does not call ChatGPT, an
OpenAI model, the OpenAI API, or an OpenAI SDK at runtime.

## Technical evidence

- Asset behavior is defined through an immutable registry rather than duplicated
  UI-specific logic.
- UI and JSON batch workflows use the same generators and validation services.
- Export operates on temporary evaluated copies and cleans them up afterward.
- Batch execution validates first and stages output atomically.
- The repository contains headless tests for generators, lifecycle, materials,
  LODs, localization, roads, batch rollback, packaging, installation, FBX export,
  and FBX roundtrip.

## Known limitations

- Unreal Engine import and final in-engine acceptance are manual steps.
- Collision is deliberately simple and requires merged components during export.
- Lamps and the trash can use the controlled fallback LOD generator rather than
  native generator-specific LOD geometry.
- The road kit does not yet include bridges or automatic placement in Unreal.
- The repository currently requires final public demo links and a selected
  project license.

## Further documentation

- [Full project README](README.md)
- [Testing](docs/TESTING.md)
- [Batch generation](docs/BATCH_GENERATION.md)
- [LOD system](docs/LOD_SYSTEM.md)
- [Road-system technical contract](docs/ROAD_SYSTEM_TECHNICAL.md)
- [Release process](docs/RELEASE_PROCESS.md)
