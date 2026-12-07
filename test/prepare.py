#!/usr/bin/python3
# Inputs of the ROOT check of the optical properties (test/run.sh):
#   python3 test/prepare.py <materials.xml> <geometry.gdml> <output directory>
# writes <output directory>/<geometry>.gdml, the geometry with the entity of materials.xml inlined (ROOT does
# not read external entities), and <output directory>/properties.txt, one line per property of a material:
#   material property matrix rows columns first-value last-value

import os
import re
import sys
import xml.etree.ElementTree as ET

materials_file, geometry_file, output = sys.argv[1:4]
os.makedirs(output, exist_ok=True)

with open(materials_file) as f:
    materials_text = f.read()
with open(geometry_file) as f:
    geometry = f.read()
geometry = re.sub(r"<!DOCTYPE gdml \[.*?\]>", "", geometry, flags=re.DOTALL)
assert "&materials;" in geometry, f"'{geometry_file}' does not include &materials;"
geometry = geometry.replace("&materials;", materials_text)
with open(os.path.join(output, os.path.basename(geometry_file)), "w") as f:
    f.write(geometry)

# materials.xml has two top elements (<define> and <materials>): parsed inside a root
root = ET.fromstring("<root>" + materials_text + "</root>")
matrices = {}
for matrix in root.iter("matrix"):
    values = matrix.attrib["values"].split()
    columns = int(matrix.attrib["coldim"])
    matrices[matrix.attrib["name"]] = (len(values) // columns, columns, values[0], values[-1])

lines = []
for material in root.iter("material"):
    for prop in material.findall("property"):
        rows, columns, first, last = matrices[prop.attrib["ref"]]
        lines.append(f"{material.attrib['name']} {prop.attrib['name']} {prop.attrib['ref']} {rows} {columns} "
                     f"{first} {last}")
assert lines, f"'{materials_file}' has no optical properties"
with open(os.path.join(output, "properties.txt"), "w") as f:
    f.write("\n".join(lines) + "\n")
print(f"{len(lines)} properties of {len({line.split()[0] for line in lines})} materials")
