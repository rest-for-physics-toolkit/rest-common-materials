#!/bin/bash
# Test of the optical properties of materials.xml (README, "Test"), from the root of the repository:
#   test/run.sh 2>&1 | tee test.log
# 1. materials.py generates output/materials.xml.
# 2. ROOT reads it (TGeo, the Veto geometry with the materials inlined): every property of every material,
#    with its matrix (test/prepare.py, test/CheckProperties.C).
# 3. Geant4 reads it: restG4Optics computes the responses of three optical cells (Veto, NaI, Fibre: BC408,
#    PMMA, glass, NaI, Y11 and the LiquidO scintillator), each one with light (test/CheckResponse.C). Needs
#    restG4Optics (rest-for-physics-toolkit with Geant4); without it this step is skipped with a warning.
# Exit code 1 on a failure.
set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p output/test
python3 materials.py
python3 test/prepare.py output/materials.xml test/Veto.gdml output/test
root -l -b -q 'test/CheckProperties.C("output/test/Veto.gdml", "output/test/properties.txt")'

if ! command -v restG4Optics > /dev/null; then
    echo "::warning::restG4Optics not found: the optical properties were not checked with Geant4"
    exit 0
fi
for cell in Veto:bar NaI:crystal Fibre:fibre; do
    config=${cell%%:*}
    response=${cell##*:}
    rm -f "output/test/${config}.root"
    restG4Optics "test/${config}.yaml"
    root -l -b -q "test/CheckResponse.C(\"output/test/${config}.root\", \"${response}\")"
done
echo "test/run.sh: optical properties checked with ROOT and Geant4"
