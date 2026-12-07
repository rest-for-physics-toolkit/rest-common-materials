#!/usr/bin/python3
# Author: Luis Antonio Obis Aparicio (@lobis)

# usage: running the script (python3 generate_materials.py) will process all files in 'xml_files' sequentially
# and produce a merged file named 'filename' after checking for duplicates (raising exception in that case)

import fnmatch
import glob
import os
import xml.etree.ElementTree as ET
import json

# One file with all the definitions (output/materials.xml): read by the GDML geometries of the projects
files_to_generate = {
    "output/materials.xml": ["definitions/NIST.xml", "definitions/other.xml", "definitions/liquidO.xml",
                             "definitions/gases.xml"],
}

# Optical properties (README, "Optical properties"): the files of 'optical', added to the materials they name
optical_files = sorted(glob.glob("optical/*.xml"))

# Optical properties accepted, the same names in Geant4 10.7 and 11: Geant4 adds an unknown name as a new
# property without a warning, so a misspelled or renamed one would be ignored by the optical physics
material_properties = {
    "RINDEX", "ABSLENGTH", "RAYLEIGH", "MIEHG", "WLSABSLENGTH", "WLSCOMPONENT", "SCINTILLATIONCOMPONENT1",
}
constant_properties = {
    "MIEHG_FORWARD", "MIEHG_BACKWARD", "MIEHG_FORWARD_RATIO", "WLSTIMECONSTANT", "WLSMEANNUMBERPHOTONS",
}


def add_optical_properties(materials, files):
    """Adds the <property> of each file of 'optical' to the materials it names (attribute 'materials': names
    or patterns with *) and returns the <define> with their <matrix>"""
    define = ET.Element("define")
    matrices = {}
    by_name = {child.attrib["name"]: child for child in materials if child.tag == "material"}
    with_property = set()
    for optical_file in files:
        root = ET.parse(optical_file).getroot()
        assert root.tag == "optical", f"'{optical_file}': the root element must be <optical>"
        patterns = root.attrib.get("materials", "").split()
        assert patterns, f"'{optical_file}': no 'materials' attribute"
        names = []
        for pattern in patterns:
            matched = sorted(name for name in by_name if fnmatch.fnmatchcase(name, pattern))
            assert matched, f"'{optical_file}': '{pattern}' matches no material"
            names += [name for name in matched if name not in names]
        properties = []
        for child in root:
            if child.tag == "matrix":
                name = child.attrib["name"]
                assert name not in matrices and name not in by_name, f"'{name}' is duplicated!"
                coldim = int(child.attrib["coldim"])
                values = [float(value) for value in child.attrib["values"].split()]
                if coldim == 2:
                    energies = values[0::2]
                    assert len(values) % 2 == 0 and len(values) >= 4, f"'{name}': pairs (energy, value)"
                    increasing = all(a < b for a, b in zip(energies, energies[1:]))
                    assert increasing, f"'{name}': energies not increasing"
                    in_mev = all(0 < energy < 1e-4 for energy in energies)
                    assert in_mev, f"'{name}': energies in MeV (eV * 1e-6)"
                else:
                    assert coldim == 1 and len(values) == 1, f"'{name}': coldim 2, or 1 with one value"
                matrices[name] = coldim
                child.attrib["values"] = " ".join(child.attrib["values"].split())
                define.append(child)
            elif child.tag == "property":
                properties.append(child)
            else:
                raise Exception(f"'{optical_file}': unexpected <{child.tag}>")
        for prop in properties:
            name, ref = prop.attrib["name"], prop.attrib["ref"]
            assert ref in matrices, f"'{optical_file}': '{ref}' is not a <matrix> defined before"
            expected = material_properties if matrices[ref] == 2 else constant_properties
            assert name in expected, f"'{optical_file}': '{name}' is not a property accepted with coldim " \
                                     f"{matrices[ref]}: {sorted(expected)}"
        for material in names:
            for index, prop in enumerate(properties):
                key = (material, prop.attrib["name"])
                assert key not in with_property, f"'{material}' has the property '{key[1]}' twice"
                with_property.add(key)
                # the properties first, as in the GDML schema
                by_name[material].insert(index, ET.Element("property", **prop.attrib))
    return define


def validate_and_merge(filename, xml_files):
    references = set()
    materials = ET.Element("materials")
    for xml_file in xml_files:
        # assert all files exist
        assert (os.path.isfile(xml_file)
                ), f"'{os.path.abspath(xml_file)}' does not exist"

        tree = ET.parse(xml_file)
        root = tree.getroot()
        for child in root:
            # element, isotope, material...
            for prop in child:
                if ("ref" in prop.attrib.keys()):
                    # check all 'ref' point to references defined before
                    assert prop.attrib["ref"] in references, f"'{prop.attrib['ref']}' not in references, probably not defined before!"
            name = child.attrib["name"]
            if (name in references):
                raise Exception(f"'{name}' is duplicated!")

            references.add(name)
        materials.extend(root)

    # the optical properties before the aliases, so that an alias has them too
    define = add_optical_properties(materials, optical_files)

    # process aliases defined in 'aliases.json'
    alias_elements = ET.Element("root")

    with open('aliases.json') as json_file:
        aliases = json.load(json_file)
        for material, alias_list in aliases.items():
            # assert (material in references), f"'{material}' is not a valid reference, probably not defined before"
            if material not in references:
                continue
            for alias in alias_list:
                assert (
                    alias not in references), f"'{alias}' is not a valid alias, it has been used before"
                references.add(alias)
                for child in materials:
                    if (child.attrib["name"] == material):
                        # we matched the alias, we copy the material and change its name to match our alias
                        alias_attrib = child.attrib.copy()
                        alias_attrib["name"] = alias
                        material_alias = ET.SubElement(
                            alias_elements, child.tag, **alias_attrib)
                        for subchild in child:
                            ET.SubElement(material_alias,
                                          subchild.tag, **subchild.attrib)

    materials.extend(alias_elements)

    try:
        # write pretty: the <define> of the optical properties (if any) and the <materials>, the content
        # of the entity of a GDML geometry
        from xml.dom import minidom

        lines = []
        for element in ([define] if len(define) else []) + [materials]:
            s = minidom.parseString(ET.tostring(element)).toprettyxml(indent="   ")
            lines += [line for line in s.split('\n') if line.strip() and not line.startswith("<?xml")]
        lines.insert(0, "")
        """
        # add custom header using the version file
        with open("version", "r") as f:
            version = f.readlines()[0].strip("\n").strip("\t").strip(" ")
            print(f"increasing version of '{filename}' from '{version}'...")
            version_split = version.split(".")
            # increase minor version number
            version_split[2] = str(int(version_split[2]) + 1)
            version = ".".join(version_split)
            print(f"...to '{version}'")

        #lines[0] = "<?xml version=\"" + version + "\" encoding=\"UTF-8\" ?>"
        """
        s = "\n".join(lines)
        with open(filename, "w") as f:
            f.write(s + "\n")

    except Exception as e:
        print(e)
        raise


if __name__ == "__main__":

    for filename, xml_files in files_to_generate.items():
        print(filename, xml_files)
        validate_and_merge(filename, xml_files)

"""
    # increase version file
    with open("version", "r") as f:
        version = f.readlines()[0].strip("\n").strip("\t").strip(" ")
        print(f"increasing version file from '{version}'...")
        version_split = version.split(".")
        # increase minor version number
        version_split[2] = str(int(version_split[2]) + 1)
        version = ".".join(version_split)
        print(f"...to '{version}'")

    with open("version", "w") as fw:
        fw.write(version + "\n")  # update the version tracking file
"""
