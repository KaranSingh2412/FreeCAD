# SPDX-License-Identifier: LGPL-2.1-or-later

# ***************************************************************************
# *   Copyright (c) 2018 Bernd Hahnebach <bernd@bimstatik.org>              *
# *                                                                         *
# *   This file is part of the FreeCAD CAx development system.              *
# *                                                                         *
# *   This program is free software; you can redistribute it and/or modify  *
# *   it under the terms of the GNU Lesser General Public License (LGPL)    *
# *   as published by the Free Software Foundation; either version 2 of     *
# *   the License, or (at your option) any later version.                   *
# *   for detail see the LICENCE text file.                                 *
# *                                                                         *
# *   This program is distributed in the hope that it will be useful,       *
# *   but WITHOUT ANY WARRANTY; without even the implied warranty of        *
# *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         *
# *   GNU Library General Public License for more details.                  *
# *                                                                         *
# *   You should have received a copy of the GNU Library General Public     *
# *   License along with this program; if not, write to the Free Software   *
# *   Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA  02111-1307  *
# *   USA                                                                   *
# *                                                                         *
# ***************************************************************************

__title__ = "Solver elmer FEM unit tests"
__author__ = "Bernd Hahnebach"
__url__ = "https://www.freecad.org"

import unittest
from os.path import join

import FreeCAD

from femsolver.elmer import writer
from . import support_utils as testtools
from .support_utils import fcc_print
from .support_utils import get_namefromdef


class TestSolverElmer(unittest.TestCase):
    fcc_print("import TestSolverElmer")

    # ********************************************************************************************
    def setUp(self):
        # setUp is executed before every test

        # new document
        self.document = FreeCAD.newDocument(self.__class__.__name__)

        # more inits
        self.pre_dir_name = "solver_elmer_"
        self.ending = ".sif"
        self.infilename = "case"
        self.test_file_dir = join(testtools.get_fem_test_home_dir(), "elmer")
        # set Units
        # since in Elmer writer the FreeCAD pref is used, here we need to set the FreeCAD pref
        # the use of FreeCAD.Units.setScheme would not take affect because the pref is not changed
        # see https://forum.freecad.org/viewtopic.php?t=48451
        param = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Units")
        self.saved_unit_schema = param.GetInt("UserSchema")

    # ********************************************************************************************
    def tearDown(self):
        # set back unit unit schema
        param = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Units")
        unit_schema = param.GetInt("UserSchema")
        if unit_schema != self.saved_unit_schema:
            fcc_print(f"Reset unit schema back to {self.saved_unit_schema}")
            param = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Units")
            param.SetInt("UserSchema", self.saved_unit_schema)

        # tearDown is executed after every test
        FreeCAD.closeDocument(self.document.Name)
        fcc_print("")

    # ********************************************************************************************
    def test_00print(self):
        # since method name starts with 00 this will be run first
        # this test just prints a line with stars

        fcc_print(
            "\n{0}\n{1} run FEM TestSolverElmer tests {2}\n{0}".format(
                100 * "*", 10 * "*", 55 * "*"
            )
        )

    # ********************************************************************************************
    def set_unit_schema(self, new_unit_schema=0):
        fcc_print(
            "\nSaved unit schema: {}. Set unit schema to {}.".format(
                self.saved_unit_schema, new_unit_schema
            )
        )
        param = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Units")
        param.SetInt("UserSchema", new_unit_schema)

    # ********************************************************************************************
    def test_box_static_0_mm(self):
        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s

        # set up the Elmer static analysis example
        from femexamples.boxanalysis_static import setup

        setup(self.document, "elmer", test_mode=True)

        # for information:
        # elmer needs gmsh mesho object
        # FIXME error message on Python solver run
        # the examples do use a gmsh mesh object thus ok

        base_name = get_namefromdef("test_")
        analysis_dir = testtools.get_fem_test_tmp_dir(self.pre_dir_name + base_name)

        # save the file
        save_fc_file = join(analysis_dir, base_name + ".FCStd")
        # fcc_print("Save FreeCAD file to {}...".format(save_fc_file))
        self.document.saveAs(save_fc_file)

        # write input files
        # fcc_print("Checking FEM input file writing for Elmer solver framework solver ...")
        w = writer.Writer(self.document.SolverElmer, analysis_dir, testmode=True)
        w.write_solver_input()

        fcc_print("Test writing STARTINFO file")
        startinfo_given = join(self.test_file_dir, "ELMERSOLVER_STARTINFO")
        startinfo_totest = join(analysis_dir, "ELMERSOLVER_STARTINFO")
        # fcc_print("Comparing {} to {}".format(startinfo_given, startinfo_totest))
        ret = testtools.compare_files(startinfo_given, startinfo_totest)
        self.assertFalse(ret, f"STARTINFO write file test failed.\n{ret}")

        fcc_print("Test writing case file")
        casefile_given = join(self.test_file_dir, base_name + self.ending)
        casefile_totest = join(analysis_dir, self.infilename + self.ending)
        # fcc_print("Comparing {} to {}".format(casefile_given, casefile_totest))
        ret = testtools.compare_files(casefile_given, casefile_totest)
        self.assertFalse(ret, f"case write file test failed.\n{ret}")

    # ********************************************************************************************
    def test_ccxcantilever_faceload_0_mm(self):
        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s
        from femexamples.ccx_cantilever_faceload import setup

        setup(self.document, "elmer", test_mode=True)
        self.input_file_writing_test(get_namefromdef("test_"))

    # ********************************************************************************************
    def test_ccxcantilever_faceload_1_si(self):
        fcc_print("")
        self.set_unit_schema(1)  # SI-units m/kg/s
        from femexamples.ccx_cantilever_faceload import setup

        setup(self.document, "elmer", test_mode=True)
        self.input_file_writing_test(get_namefromdef("test_"))

    # ********************************************************************************************
    def test_ccxcantilever_nodeload_0_mm(self):
        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s
        from femexamples.ccx_cantilever_nodeload import setup

        setup(self.document, "elmer", test_mode=True)
        self.input_file_writing_test(get_namefromdef("test_"))

    # ********************************************************************************************
    def test_ccxcantilever_prescribeddisplacement_0_mm(self):
        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s
        from femexamples.ccx_cantilever_prescribeddisplacement import setup

        setup(self.document, "elmer", test_mode=True)
        self.input_file_writing_test(get_namefromdef("test_"))

    # ********************************************************************************************
    def input_file_writing_test(self, base_name):
        self.document.recompute()

        # get analysis working directory and save FreeCAD file
        working_dir = testtools.get_fem_test_tmp_dir(self.pre_dir_name + base_name)
        save_fc_file = join(working_dir, base_name + ".FCStd")
        # fcc_print("Save FreeCAD file to {} ...".format(save_fc_file))
        self.document.saveAs(save_fc_file)

        # write input file
        w = writer.Writer(self.document.SolverElmer, working_dir)
        w.write_solver_input()

        # compare input file with the given one
        inpfile_given = join(self.test_file_dir, base_name + self.ending)
        inpfile_totest = join(working_dir, self.infilename + self.ending)
        # fcc_print("Comparing {}  to  {}".format(inpfile_given, inpfile_totest))
        ret = testtools.compare_inp_files(inpfile_given, inpfile_totest)
        self.assertFalse(ret, f"Elmer write_inp_file for {base_name} test failed.\n{ret}")

    # ********************************************************************************************
    def test_heat_total_power_rejects_zero_volume(self):
        import Fem
        import ObjectsFem
        import Part

        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s

        doc = self.document
        face_obj = doc.addObject("Part::Feature", "Face")
        face_obj.Shape = Part.makePlane(10, 10)
        doc.recompute()

        analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
        solver = ObjectsFem.makeSolverElmer(doc, "SolverElmer")
        solver.CoordinateSystem = "Cartesian 2D"
        analysis.addObject(solver)
        ObjectsFem.makeEquationHeat(doc, solver)

        mat = ObjectsFem.makeMaterialSolid(doc, "MaterialSolid")
        mat.Material = {
            "Name": "Copper",
            "Density": "8960 kg/m^3",
            "ThermalConductivity": "398 W/m/K",
            "SpecificHeat": "385 J/kg/K",
        }
        mat.References = [(face_obj, ("Face1",))]
        analysis.addObject(mat)

        bhs = ObjectsFem.makeConstraintBodyHeatSource(doc, "BodyHeatSource")
        bhs.Mode = "Total Power"
        bhs.TotalPower = "10 W"
        bhs.References = [(face_obj, ("Face1",))]
        analysis.addObject(bhs)

        mesh = ObjectsFem.makeMeshGmsh(doc, "FEMMeshGmsh")
        mesh.Shape = face_obj
        fem_mesh = Fem.FemMesh()
        fem_mesh.addNode(0, 0, 0, 1)
        fem_mesh.addNode(10, 0, 0, 2)
        fem_mesh.addNode(10, 10, 0, 3)
        fem_mesh.addNode(0, 10, 0, 4)
        fem_mesh.addFace([1, 2, 3], 1)
        fem_mesh.addFace([1, 3, 4], 2)
        group = fem_mesh.addGroup("Face1", "Face")
        fem_mesh.addGroupElements(group, [1, 2])
        mesh.FemMesh = fem_mesh
        analysis.addObject(mesh)
        doc.recompute()

        working_dir = testtools.get_fem_test_tmp_dir(
            self.pre_dir_name + get_namefromdef("test_")
        )
        w = writer.Writer(solver, working_dir, testmode=True)
        with self.assertRaisesRegex(writer.WriteError, "Total Power.*non-zero volume"):
            w.write_solver_input()

    # ********************************************************************************************
    def test_heat_total_power_solid_body(self):
        import Fem
        import ObjectsFem
        import Part

        fcc_print("")
        self.set_unit_schema(0)  # mm/kg/s

        doc = self.document
        box_obj = doc.addObject("Part::Feature", "Box")
        box_obj.Shape = Part.makeBox(10, 10, 10)  # 1000 mm^3 = 1e-6 m^3
        doc.recompute()

        analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
        solver = ObjectsFem.makeSolverElmer(doc, "SolverElmer")
        analysis.addObject(solver)
        ObjectsFem.makeEquationHeat(doc, solver)

        mat = ObjectsFem.makeMaterialSolid(doc, "MaterialSolid")
        mat.Material = {
            "Name": "Copper",
            "Density": "1000 kg/m^3",
            "ThermalConductivity": "398 W/m/K",
            "SpecificHeat": "385 J/kg/K",
        }
        mat.References = [(box_obj, ("Solid1",))]
        analysis.addObject(mat)

        bhs = ObjectsFem.makeConstraintBodyHeatSource(doc, "BodyHeatSource")
        bhs.Mode = "Total Power"
        bhs.TotalPower = "2 W"
        bhs.References = [(box_obj, ("Solid1",))]
        analysis.addObject(bhs)

        mesh = ObjectsFem.makeMeshGmsh(doc, "FEMMeshGmsh")
        mesh.Shape = box_obj
        fem_mesh = Fem.FemMesh()
        fem_mesh.addNode(0, 0, 0, 1)
        fem_mesh.addNode(10, 0, 0, 2)
        fem_mesh.addNode(0, 10, 0, 3)
        fem_mesh.addNode(0, 0, 10, 4)
        fem_mesh.addVolume([1, 2, 3, 4], 1)
        group = fem_mesh.addGroup("Solid1", "Volume")
        fem_mesh.addGroupElements(group, [1])
        mesh.FemMesh = fem_mesh
        analysis.addObject(mesh)
        doc.recompute()

        working_dir = testtools.get_fem_test_tmp_dir(
            self.pre_dir_name + get_namefromdef("test_")
        )
        w = writer.Writer(solver, working_dir, testmode=True)
        w.write_solver_input()

        with open(join(working_dir, self.infilename + self.ending), encoding="utf-8") as f:
            sif_text = f.read()
        # 2 W / (1000 kg/m^3 * 1e-6 m^3) = 2000 W/kg
        self.assertIn("Heat Source = Real 2000.0", sif_text)
