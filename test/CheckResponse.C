// A response of restG4Optics with light (test/run.sh):
//   root -l -b -q 'test/CheckResponse.C("output/test/Veto.root", "bar")'
// The graph must exist and have a point above 0: the light crossed the materials (with RINDEX) and, for the
// fibre, was shifted by Y11. Exit code 1 on a failure.

#include <TFile.h>
#include <TGraph.h>
#include <TMath.h>
#include <TSystem.h>

#include <iostream>
#include <memory>

void CheckResponse(const char* fileName, const char* name) {
    std::unique_ptr<TFile> file(TFile::Open(fileName, "READ"));
    auto* graph = file ? file->Get<TGraph>(name) : nullptr;
    if (!graph || graph->GetN() == 0) {
        std::cerr << "CheckResponse: no graph " << name << " in " << fileName << std::endl;
        gSystem->Exit(1);
    }
    const double maximum = TMath::MaxElement(graph->GetN(), graph->GetY());
    std::cout << "CheckResponse: " << name << ", maximum " << maximum << std::endl;
    if (!(maximum > 0)) {
        std::cerr << "CheckResponse: " << name << " without light" << std::endl;
        gSystem->Exit(1);
    }
}
