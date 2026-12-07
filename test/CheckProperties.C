// The optical properties of materials.xml as ROOT reads them (test/run.sh):
//   root -l -b -q 'test/CheckProperties.C("output/test/Veto.gdml", "output/test/properties.txt")'
// Each line of the list (test/prepare.py): material property matrix rows columns first-value last-value.
// The material must have the property with that matrix, and the matrix those dimensions and values. Exit
// code 1 on a failure.

#include <TGDMLMatrix.h>
#include <TGeoManager.h>
#include <TGeoMaterial.h>
#include <TSystem.h>

#include <cmath>
#include <fstream>
#include <iostream>
#include <string>

void CheckProperties(const char* geometry, const char* list) {
    TGeoManager::Import(geometry);
    if (!gGeoManager) {
        std::cerr << "CheckProperties: cannot read " << geometry << std::endl;
        gSystem->Exit(1);
    }
    std::ifstream input(list);
    std::string material, property, matrixName;
    size_t rows, columns;
    double first, last;
    int checked = 0, failed = 0;
    while (input >> material >> property >> matrixName >> rows >> columns >> first >> last) {
        checked++;
        const auto fail = [&](const std::string& reason) {
            std::cerr << "CheckProperties: " << material << " " << property << ": " << reason << std::endl;
            failed++;
        };
        const TGeoMaterial* geoMaterial = gGeoManager->GetMaterial(material.c_str());
        if (!geoMaterial) {
            fail("material not found");
            continue;
        }
        const char* reference = geoMaterial->GetPropertyRef(property.c_str());
        if (!reference) reference = geoMaterial->GetConstPropertyRef(property.c_str());
        if (!reference || matrixName != reference) {
            fail("property not found, or not referring to " + matrixName);
            continue;
        }
        const auto differs = [](double a, double b) { return std::abs(a - b) > 1e-9 * std::abs(b); };
        if (rows == 1 && columns == 1) {
            // A constant property (a matrix of one value) is a constant of ROOT, not a TGDMLMatrix
            Bool_t error = false;
            const double value = geoMaterial->GetConstProperty(property.c_str(), &error);
            if (error || differs(value, first)) fail("constant " + matrixName + " not found or different");
            continue;
        }
        const TGDMLMatrix* matrix = gGeoManager->GetGDMLMatrix(matrixName.c_str());
        if (!matrix || matrix->GetRows() != rows || matrix->GetCols() != columns) {
            fail("matrix " + matrixName + " not found or with other dimensions");
            continue;
        }
        if (differs(matrix->Get(0, 0), first) || differs(matrix->Get(rows - 1, columns - 1), last)) {
            fail("values of " + matrixName + " differ");
        }
    }
    std::cout << "CheckProperties: " << checked << " properties checked, " << failed << " failed"
              << std::endl;
    if (checked == 0 || failed > 0) gSystem->Exit(1);
}
