# rest-common-materials

The Geant4 materials shared by the projects of
[rest-for-physics-toolkit](https://github.com/rest-for-physics-toolkit/rest-framework) (AlphaCAMM,
LiquidO...), in a single file: the Geant4 NIST materials and those of `definitions` (other, LiquidO, gases),
with the aliases of `aliases.json` (e.g. `Copper`, `Lead`, `StainlessSteel`).

Only the sources are in the repository. `materials.xml` is the asset of each release (a tag `v*`), so a
project reads a fixed version of it by URL, as an entity of its GDML geometry:

```xml
<!DOCTYPE gdml [
<!ENTITY materials SYSTEM "https://github.com/rest-for-physics-toolkit/rest-common-materials/releases/download/v1.0/materials.xml">
]>
```

rest-for-physics-toolkit downloads a URL once and keeps it in `$REST_HOME/.rest/download` (it works offline
afterwards, e.g. in the nodes of a cluster).

Part of the shared resources of rest-for-physics-toolkit (topic `rest-common`): materials (this repository),
[rest-common-transport](https://github.com/rest-for-physics-toolkit/rest-common-transport) (electron
transport tables) and [rest-common-readouts](https://github.com/rest-for-physics-toolkit/rest-common-readouts)
(detector readouts).

## Generation

```
mkdir -p output && python3 materials.py
```

writes `output/materials.xml`, checking the duplicated names and the references to undefined elements. The
CI (`.github/workflows/release.yml`) runs it at each push and pull request and attaches it to the release of
each tag.

A new material goes in the file of `definitions` it belongs to. Its values are numbers: a material whose
density depends on GDML variables (e.g. a gas at the pressure of a simulation) would need every geometry to
define them.

## Release

1. Check the CI of `master` (the artifact `materials` has the generated file).
2. `git tag v1.1 && git push origin v1.1`: the CI creates the release with `materials.xml`.

## Origin

Based on [rest-for-physics/materials](https://github.com/rest-for-physics/materials) (definitions and
`materials.py` by Luis Obis), with the materials of the rest-framework examples and of the LiquidO simulations
added.
