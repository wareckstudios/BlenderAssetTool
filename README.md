# BlenderTool

**Procedural, reusable street assets for Blender, with a local pipeline to Unreal-ready FBX files and JSON metadata.**

BlenderTool is a Blender add-on for building consistent environment assets without
modelling every variation by hand. It combines parameterized generators, shared
style and material controls, level-of-detail generation, simple collision, and a
non-destructive export workflow in one sidebar panel. A versioned JSON batch
interface supports repeatable local automation and release checks.

> **Project status:** version `0.15.0`. The add-on is functional, but the public
> demo, repository license, and final Unreal Engine acceptance pass are still open
> release tasks. See [Known limitations](#known-limitations) and
> [License](#license).

## The problem

Populating a game environment involves more than producing visible meshes. Assets
also need a consistent visual language, predictable scale and pivots, stable names,
material slots, LODs, collision, and reliable export settings. Repeating this work
manually makes iteration slow and introduces small inconsistencies across an asset
set.

BlenderTool turns those decisions into reusable generator definitions. A user can
select an asset, adjust constrained parameters, regenerate a variation, and export
the result without altering the source objects during export.

## Highlights

- **Eight built-in asset types:** three street lamps, a park bench with two
  variants, a public trash can, a straight road, a 90-degree road curve, and a
  four-way road intersection.
- **Shared art direction:** `Grounded Stylized`, `More Realistic`, and
  `More Simplified` presets, plus role-based controls for supported metal, wood,
  glass, light, and surface materials.
- **Safe asset lifecycle:** multiple asset types and independent instances can
  coexist; Generate, Regenerate, Delete, and LOD actions use stable asset IDs and
  per-instance UUIDs.
- **Hybrid LOD pipeline:** LOD0 remains the source geometry. Park benches and all
  three road modules provide native LOD1-LOD3 generation; lamps and the trash can
  use a controlled fallback reducer.
- **Unreal-oriented export:** optional component merging, modifier application,
  simple UCX collision, separate LOD FBX files, and a JSON manifest.
- **Non-destructive operation:** export works on temporary evaluated copies and
  cleans them up afterward.
- **Atomic batch generation:** a versioned JSON format supports validation,
  generation, LODs, collision, FBX export, manifests, rollback, and machine-readable
  reports.
- **English and German UI:** the add-on language is stored independently of
  Blender's global interface language. Technical identifiers and generated output
  remain language-neutral.
- **Local by design:** the shipped add-on has no third-party Python packages,
  telemetry, cloud service, or network dependency.

## OpenAI Build Week

BlenderTool is being prepared for the
[OpenAI Build Week Challenge](https://openai.com/build-week/). The project was
developed through an AI-assisted workflow with ChatGPT, GPT-5.6, and Codex. The
tools supported different stages of the work; the project owner remained
responsible for requirements, art direction, review, and final decisions.

### AI-assisted development process

1. **Frame the problem with ChatGPT.** The starting point was an Unreal Engine
   environment that was playable but visually empty. Conversations with ChatGPT
   helped reframe the task from finding isolated third-party models to building a
   reusable Blender tool that could produce a consistent family of assets.
2. **Plan the system with GPT-5.6.** GPT-5.6 was used to reason about a modular
   pipeline and to break the work into bounded areas such as asset generators,
   shared styles and materials, LODs, export behavior, batch generation, and
   verification.
3. **Implement focused tasks with Codex.** Codex worked directly in the repository
   on scoped implementation, refactoring, testing, and documentation tasks. Each
   task was grounded in the existing code instead of treating the project as a
   one-shot code generation exercise.
4. **Verify the result in code and in Blender.** Automated headless tests, FBX
   roundtrips, packaging checks, and validation reports were used to catch
   regressions. The project owner also inspected the generated geometry,
   materials, controls, and export results in Blender.
5. **Iterate from evidence.** Failed tests, visual differences, unclear controls,
   or missing pipeline behavior became the input for the next focused ChatGPT or
   Codex task. The working loop was **plan -> implement -> test -> inspect ->
   refine**.

This collaboration was not autonomous end-to-end development. ChatGPT and Codex
accelerated planning, implementation, and diagnosis; the human contribution was
to define the problem, choose priorities, judge visual quality, verify behavior,
and decide which changes were accepted.

The add-on does **not** call an OpenAI model, the OpenAI API, or an OpenAI SDK. It
does not require an API key, an OpenAI account, or any OpenAI-related environment
variable. No prompt or project data is transmitted by BlenderTool at runtime.

The official challenge page says submissions should include a project description,
demo video, and code repository, and that judging considers technical
implementation, design and user experience, potential impact, and idea quality.
The final submission should therefore pair this repository with a concise demo and
an accurate account of how GPT-5.6 and Codex contributed to the work.

## Demo

> **Build Week media TODO**
>
> No submission-ready demo media is currently included in this repository. Before
> submission, add:
>
> 1. a short demo video showing Generate, Regenerate, material tuning, LODs,
>    FBX/JSON export, and the imported result in Unreal Engine;
> 2. a hero image showing several generated assets; and
> 3. a clear screenshot of the BlenderTool sidebar.
>
> Add only media you own or are licensed to publish. Then replace this notice with
> the final video link and images.

## How it works

```text
Blender sidebar or JSON batch specification
                    |
                    v
        immutable asset registry
                    |
                    v
      parameter validation + generator
                    |
                    v
 managed Blender objects, materials, and metadata
                    |
              optional LODs
                    |
                    v
 temporary export copies -> FBX + JSON manifest
```

Each registered `AssetDefinition` provides a stable identifier, variants,
parameter metadata, a generator factory, material roles, collision and export
behavior, validation rules, and capabilities. `BaseGenerator` implements shared
creation and ownership metadata. The export layer prepares temporary copies, adds
optional collision, writes the selected output, and removes temporary Blender data.

The batch layer uses the same registry and generator services as the UI. It
prevalidates the complete document before scene mutation. Runtime failures roll
back staged files and generated Blender data; the `REPLACE` policy uses a
same-filesystem staged replacement with backup restoration.

## Requirements and compatibility

| Component | Status |
| --- | --- |
| Blender 4.5.1 LTS | Declared minimum and the version required by the full release-candidate workflow |
| Blender 5.2.0 LTS | Smoke-tested with generation and FBX roundtrip; the release-candidate script is not configured for this version |
| Blender FBX exporter | Required only for FBX export; supplied with Blender |
| Unreal Engine | Optional consumer of exported files; no automatic import is included |
| Python packages | No external runtime packages |
| Network access | Not required |

Other Blender versions are not currently claimed as supported. Python 3 is needed
only when running repository packaging tools outside Blender; Blender's bundled
Python can be used.

## Installation

There is no published release archive in this repository yet. Build the
installation ZIP from the repository root:

```powershell
python tools/package_addon.py `
  --output "../BlenderTool-dist/BlenderTool-0.15.0.zip"
```

If `python` is not on `PATH`, use Blender's bundled Python executable instead:

```powershell
& "<path-to-Blender>/4.5/python/bin/python.exe" `
  tools/package_addon.py `
  --output "../BlenderTool-dist/BlenderTool-0.15.0.zip"
```

The output must be outside the source directory. The packaging tool creates a
deterministic archive with one top-level `BlenderTool` package and audits its
contents.

Install the archive in Blender:

1. Open **Edit > Preferences > Add-ons**.
2. Choose **Install from Disk...** and select `BlenderTool-0.15.0.zip`.
3. Enable **BlenderTool**.
4. In the 3D Viewport, press `N` and open the **BlenderTool** sidebar tab.

## Configuration and API-key safety

BlenderTool has no configuration file and reads no environment variables. In
particular, it does not need `OPENAI_API_KEY` or any other credential. Do not add
API keys, tokens, `.env` files, or account data to this repository or to a batch
specification.

The persistent user preference is the add-on interface language. Export settings
are stored in the Blender scene. Before exporting, select an existing output
directory; overwrite is disabled by default.

## Quick start: generate and export a lamp

1. Open a new Blender scene and the **BlenderTool** sidebar.
2. Under **Style Settings**, choose **Grounded Stylized**.
3. Under **Asset Generator**, choose **Classic Street Lamp** and select
   **Generate**.
4. Change a supported dimension such as **Total Height**, keep the generated asset
   selected, and choose **Regenerate**.
5. Optional: under **Materials**, adjust supported material values and choose
   **Apply Materials**.
6. Optional: under **Level of Detail (LOD)**, enable LOD generation, choose a
   quality profile, and select **Generate / Update LODs**.
7. Under **Unreal Export**, choose an existing directory. Keep component merging
   enabled if simple collision is required, select **Selected Asset**, and choose
   **Export Selected Asset**.

With the default manifest option enabled, the base export is:

```text
<export-directory>/SM_ClassicStreetLamp.fbx
<export-directory>/SM_ClassicStreetLamp.json
```

Generated LODs, when enabled for export, use
`SM_ClassicStreetLamp_LOD1.fbx` through `SM_ClassicStreetLamp_LOD3.fbx`.
Collision is exported once with the base FBX.

When more than one instance of an asset type exists, select the intended instance
before Regenerate, Delete, or LOD operations.

## Headless batch example

The repository includes a six-instance example at
[`examples/batches/build_week_demo.json`](examples/batches/build_week_demo.json).
From the repository root, validate it without generating scene assets or FBX files:

```powershell
$Blender = "<path-to-blender.exe>"

& $Blender `
  --background --factory-startup --python-exit-code 1 `
  --python tools/run_batch.py -- `
  --spec "examples/batches/build_week_demo.json" `
  --output "<new-output-directory>" `
  --mode validate `
  --report "<validation-report.json>"
```

Use `--mode run` to generate and export the batch. The included example uses the
`ERROR` overwrite policy, so its output directory must not already exist. Exit
codes are `0` for success, `2` for invalid input, `3` for a transaction or runtime
failure, and `4` for an unexpected internal failure.

See [Batch generation](docs/BATCH_GENERATION.md) for the complete schema,
validation rules, output layout, and failure behavior.

## Included assets

| Asset ID | Description | LOD implementation |
| --- | --- | --- |
| `classic_street_lamp` | Modern municipal lamp | Controlled fallback |
| `bad_street_lamp` | Economical curved-pole lamp | Controlled fallback |
| `rich_street_lamp` | Decorative hanging-lantern design | Controlled fallback |
| `park_bench` | `slatted_back` and `backless` variants | Native LOD1-LOD3 |
| `public_trash_can` | `flared_open_top` radial-slat design | Controlled fallback |
| `road_straight` | Grid-quantized two-lane road with optional sidewalks, curbs, and markings | Native LOD1-LOD3 |
| `road_curve` | Analytic 90-degree right curve with shared road connectors | Native LOD1-LOD3 |
| `road_intersection` | Four-way crossing with four compatible connectors | Native LOD1-LOD3 |

## Project structure

| Path | Purpose |
| --- | --- |
| `assets/` | Immutable definitions, registry, IDs, naming, and capabilities |
| `generators/` | Procedural geometry generators and shared generator lifecycle |
| `properties/` | Blender property groups and validated user parameters |
| `ui/` | Sidebar panels and add-on preferences |
| `styles/`, `materials/` | Shared style presets and role-based material system |
| `lod/` | Native/fallback LOD generation and quality evaluation |
| `roads/` | Shared modular-road contracts and analytic geometry |
| `export/` | Temporary export preparation, collision, FBX, and JSON manifests |
| `batch/` | Versioned validation, transactions, reporting, and CLI service |
| `examples/batches/` | Declarative batch examples |
| `tests/` | Blender headless, installation, batch, LOD, road, and export coverage |
| `tools/` | Packaging, batch entry point, capability report, and release workflow |
| `docs/` | Technical contracts, testing instructions, and release notes |

Developer documentation:

- [Adding a new asset](docs/ADDING_NEW_ASSET.md)
- [Architecture analysis](docs/ARCHITECTURE_ANALYSIS_0.11.md)
- [LOD system](docs/LOD_SYSTEM.md)
- [Modular road system](docs/ROAD_SYSTEM_TECHNICAL.md)
- [Testing](docs/TESTING.md)
- [Release process](docs/RELEASE_PROCESS.md)

## Testing and release checks

Run the primary headless smoke and FBX roundtrip test with a selected Blender
version:

```powershell
& "<path-to-blender.exe>" `
  --background --factory-startup --python-exit-code 1 `
  --python tests/blender_smoke_test.py
```

The complete release-candidate workflow is intentionally pinned to Blender 4.5.1
LTS. It compiles the source, runs the documented Blender and batch suites, executes
the representative batch, builds two byte-identical archives, and tests an
isolated ZIP installation:

```powershell
& "<path-to-Blender-4.5>/4.5/python/bin/python.exe" `
  tools/build_release_candidate.py `
  --blender "<path-to-Blender-4.5>/blender.exe" `
  --output-dir "<output-directory>"
```

On success, the output directory contains the tested ZIP plus
`release_report.json` and `release_report.md`. The workflow does not perform a Git
commit, upload, release, Devpost submission, or Unreal import.

## Privacy and security

- The runtime source contains no network client, telemetry, OpenAI API call, or
  third-party Python dependency.
- Generation operates in the current Blender file. Export and batch commands write
  only to paths selected by the user.
- UI export does not overwrite existing FBX or JSON files unless overwrite is
  explicitly enabled.
- Batch validation occurs before mutation. Atomic execution stages output and
  restores the previous output on a failed replacement.
- Export uses temporary copies and removes them after success or failure.
- JSON manifests contain asset parameters and technical metadata. Review them
  before sharing if custom instance names or local workflow details are sensitive.
- Never commit credentials, private `.blend` files, proprietary Unreal content, or
  generated release archives without an explicit reason and rights review.

## Known limitations

- Blender 4.5.1 LTS is the only version accepted by the automated release-candidate
  builder. Blender 5.2.0 LTS currently passes the smoke/FBX test but emits a
  deprecation warning for an API expected to change in Blender 6.0.
- The repository does not include automatic Unreal Engine import or a completed
  in-engine acceptance test. FBX files and manifests must be imported and checked
  manually.
- Collision is intentionally simple and requires merged export components.
- Lamps and the trash can do not yet have generator-native LOD geometry; they use
  the shared controlled fallback.
- The road kit currently includes a straight module, one canonical right curve,
  and a four-way intersection. Bridges and broader road-system integration are not
  implemented.
- Nanite, Unreal HLOD, streaming, cloud storage, distributed execution, signing,
  malware scanning, and public publishing are outside the current implementation.
- No public installation archive, demo link, or finalized project license is
  included yet.

## Roadmap

- Complete a visual Unreal Engine acceptance pass for connected modules.
- Add submission-ready demo media and concise before/after evidence.
- Add further modular road assets, including a bridge.
- Evaluate native LOD implementations for the remaining prop generators.
- Review Blender 6.0 API compatibility before claiming support.
- Select a repository license and establish a public release process.

## License

**No license has been selected yet.** Until a `LICENSE` file is added, the source
and media remain subject to default copyright restrictions; public visibility does
not grant permission to copy, modify, or redistribute them. The project owner must
choose and add an appropriate license before presenting the repository as open
source.

The licensing and provenance of every file under `docs/references/` must also be
confirmed before public distribution.

## Acknowledgements

BlenderTool is built with Blender's Python API, BMesh and Mathutils, Blender's FBX
exporter, and the Python standard library. Its export conventions target static
mesh workflows in Unreal Engine. GPT-5.6 and Codex supported the Build Week
planning and implementation workflow; they are not runtime dependencies.
