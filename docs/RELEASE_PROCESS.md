# BlenderTool release-candidate process

The 0.15 release workflow creates a local audited candidate; it does not commit,
push, upload, publish, or import anything into Unreal Engine.

## Prerequisites

- Blender 4.5.1 LTS with its bundled Python and FBX add-on;
- a readable Git worktree (dirty state is allowed and reported);
- enough temporary disk space for isolated profiles, batch outputs and two ZIPs;
- no external Python or network dependencies.

Run from the repository root:

```powershell
& "C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe" `
  tools/build_release_candidate.py `
  --blender "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe" `
  --output-dir "<output-dir>"
```

## Automated stages

The command verifies repository metadata and version, compiles Python, runs all
documented add-on, generator, material, LOD, localization, export and FBX tests,
runs the dedicated straight, curve, and four-way-intersection contracts,
connected-module, road batch, save/reload, and roundtrip coverage,
runs batch validation/workflow/headless rollback coverage, executes the
representative batch, builds two archives in separate temporary directories,
requires identical bytes/SHA-256, and runs the existing isolated installation
test against exactly the first archive. That installed test verifies version,
activation, generator/LOD behavior, all three shipped road modules, and the
Phase-8.3 example batch/export through the batch service imported from the
installed package, then disables/removes the add-on and cleans the profile.

Only after every mandatory step passes is that already-tested first archive
copied to `<output-dir>/BlenderTool-0.15.0.zip`. It is not rebuilt afterward.
The tool writes `release_report.json` and `release_report.md` alongside it.

## Reports and interpretation

The JSON report records add-on, Blender and Python versions; Git commit and dirty
state; every command and result; representative batch result; capability matrix;
both package hashes; installed-ZIP result; archive name, size, file count and
SHA-256; warnings; and unperformed manual checks. `PASS` is emitted only after
all mandatory stages and the final copy succeed. Any failed mandatory stage
produces `FAIL`, does not publish a final ZIP, and preserves diagnostic reports.

## Manual release checks

The workflow does not claim visual art-direction approval, Unreal Editor import,
store metadata review, license review for future assets, signing, external
malware scanning, or public download verification. Perform applicable checks
manually before publishing. No GitHub Release, Devpost, Blender Extensions,
asset store, cloud storage, or Unreal project is modified automatically.
