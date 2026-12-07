# rest-common-materials

The materials of the simulations shared by the projects of
[rest-for-physics-toolkit](https://github.com/rest-for-physics-toolkit/rest-framework) (AlphaCAMM, IAXO,
LiquidO...), in a single file:

- their composition and density: the Geant4 NIST materials and those of `definitions` (other, LiquidO,
  gases), with the aliases of `aliases.json` (e.g. `Copper`, `Lead`, `StainlessSteel`);
- the optical properties of the scintillators, light guides, fibres and windows (`optical`), for the optical
  response tables of `restG4Optics` ([Optical properties](#optical-properties)).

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

writes `output/materials.xml`, checking the duplicated names, the references to undefined elements and the
optical properties (names, units, energies in increasing order). The CI (`.github/workflows/release.yml`)
runs it at each push and pull request and attaches it to the release of each tag.

A new material goes in the file of `definitions` it belongs to, its optical properties in a file of
`optical`. Its values are numbers: a material whose density depends on GDML variables (e.g. a gas at the
pressure of a simulation) would need every geometry to define them.

## Optical properties

Each file of `optical` gives the optical properties of one or more materials (attribute `materials`: names,
or patterns with `*`, e.g. `LiquidScintillator-HC+*`): `<matrix>` elements, the values of a property versus
the photon energy, and the `<property>` elements that `materials.py` adds to each of those materials. The
matrices go to a `<define>` before the `<materials>` of `materials.xml`.

```xml
<optical materials="BC408">
   <matrix name="BC408_RINDEX" coldim="2" values="2.0664e-06 1.58 ... 3.4440e-06 1.58"/>
   <property name="RINDEX" ref="BC408_RINDEX"/>
</optical>
```

- **Units**: those of Geant4, as GDML has no units for a matrix: energies in MeV (2.95e-06 is 2.95 eV, 420
  nm), lengths in mm, times in ns. A constant property (`WLSTIMECONSTANT`) is a matrix of one value
  (`coldim="1"`).
- **Properties**: `RINDEX`, `ABSLENGTH`, `RAYLEIGH`, `MIEHG`, `WLSABSLENGTH`, `WLSCOMPONENT`,
  `SCINTILLATIONCOMPONENT1` (the emission spectrum) and the constants `MIEHG_FORWARD`, `MIEHG_BACKWARD`,
  `MIEHG_FORWARD_RATIO`, `WLSTIMECONSTANT`, `WLSMEANNUMBERPHOTONS`: the same names in Geant4 10.7 and 11.
  `materials.py` rejects any other, as Geant4 would ignore a misspelled one without a warning. The light
  yield and the scintillation time profiles are not here: they are the `light` response of the
  `TRestDetectorMedium` of the analysis chain.
- **Surfaces** (wrapping, reflectors, couplings) depend on each detector: they are in the GDML geometry of the
  project (`<opticalsurface>`, `<skinsurface>`, `<bordersurface>`).
- **Values**: the data sheets of the manufacturers where they exist (the spectra read approximately from their
  curves), typical values otherwise; the comment of each file gives its sources and its placeholders.

The physics lists of `restG4` have no optical processes: there these properties change nothing.

| File | Materials | Properties |
|---|---|---|
| `BC408.xml` | `BC408` (plastic scintillator) | `RINDEX`, `ABSLENGTH`, emission |
| `PMMA.xml` | `G4_PLEXIGLASS`, `G4_LUCITE`, `Acrylic` (light guides, fibre cladding) | `RINDEX`, `ABSLENGTH` |
| `NaI.xml` | `G4_SODIUM_IODIDE` (NaI(Tl)) | `RINDEX`, `ABSLENGTH`, emission |
| `Glass.xml` | `G4_Pyrex_Glass` (photomultiplier windows) | `RINDEX`, `ABSLENGTH` |
| `Y11.xml` | `Y11` (core of the Kuraray Y-11 fibres) | `RINDEX`, `ABSLENGTH`, wavelength shifter |
| `LiquidScintillatorHC.xml` | `LiquidScintillator-HC+*` (LiquidO, opaque) | `RINDEX`, `ABSLENGTH`, `RAYLEIGH`, emission |

## Test

```
test/run.sh 2>&1 | tee test.log
```

generates `materials.xml` and checks its optical properties as the simulations read them:

- with ROOT (TGeo, as the readouts of rest-for-physics-toolkit): every property of every material, with its
  matrix (`test/prepare.py`, `test/CheckProperties.C`);
- with Geant4, by `restG4Optics`: the responses of three small optical cells, each one with light
  (`test/CheckResponse.C`): a BC408 bar with a PMMA light guide and the glass window of a photomultiplier
  (`Veto`), a NaI crystal with a window (`NaI`), and a Y11 fibre with PMMA cladding in the LiquidO
  scintillator (`Fibre`, captured light only if Y11 shifts it). Without `restG4Optics`
  (rest-for-physics-toolkit built with Geant4) this part is skipped with a warning.

The CI runs it in the image of rest-for-physics-toolkit (`ghcr.io/<owner>/rest:latest`, or the repository
variable `REST_IMAGE`) before generating the release asset.

## Release

1. Check the CI of `master` (the test passed, without the warning of `restG4Optics`; the artifact `materials`
   has the generated file).
2. `git tag v1.1 && git push origin v1.1`: the CI creates the release with `materials.xml`.

## Origin

Based on [rest-for-physics/materials](https://github.com/rest-for-physics/materials) (definitions and
`materials.py` by Luis Obis), with the materials of the rest-framework examples and of the LiquidO simulations
added.
