# SPDX-License-Identifier: LGPL-2.1-or-later

# ***************************************************************************
# *   Copyright (c) 2026 FreeCAD contributors                               *
# *                                                                         *
# *   This file is part of the FreeCAD CAx development system.              *
# *                                                                         *
# *   This program is free software; you can redistribute it and/or modify  *
# *   it under the terms of the GNU Lesser General Public License (LGPL)    *
# *   as published by the FreeCAD Foundation; either version 2 of     *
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

__title__ = "FEM post-processing filter GUI unit tests"
__url__ = "https://www.freecad.org"

import unittest

import numpy as np
from PySide import QtWidgets
from vtkmodules.util import numpy_support as vtk_np
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import VTK_TETRA, vtkMultiBlockDataSet, vtkUnstructuredGrid

import FreeCAD
import FreeCADGui
import ObjectsFem

from femtest.app.support_utils import fcc_print


def _make_sample_grid(disp_vec, stress_tensor, vm_stress, max_abs_stress=None):
    grid = vtkUnstructuredGrid()
    pts = vtkPoints()
    pts.InsertNextPoint(0.0, 0.0, 0.0)
    pts.InsertNextPoint(10.0, 0.0, 0.0)
    pts.InsertNextPoint(0.0, 10.0, 0.0)
    pts.InsertNextPoint(0.0, 0.0, 10.0)
    grid.SetPoints(pts)
    grid.InsertNextCell(VTK_TETRA, 4, [0, 1, 2, 3])

    pd = grid.GetPointData()
    disp_arr = vtk_np.numpy_to_vtk(np.tile(disp_vec, (4, 1)).astype(float), deep=True)
    disp_arr.SetName("Displacement")
    pd.AddArray(disp_arr)

    if stress_tensor is not None:
        stress_arr = vtk_np.numpy_to_vtk(
            np.tile(stress_tensor, (4, 1)).astype(float), deep=True
        )
        stress_arr.SetName("Stress")
        pd.AddArray(stress_arr)

    vm_arr = vtk_np.numpy_to_vtk(np.full(4, vm_stress, dtype=float), deep=True)
    vm_arr.SetName("von Mises Stress")
    pd.AddArray(vm_arr)

    if max_abs_stress is not None:
        abs_arr = vtk_np.numpy_to_vtk(np.full(4, max_abs_stress, dtype=float), deep=True)
        abs_arr.SetName("Maximum Absolute Principal Stress")
        pd.AddArray(abs_arr)

    return grid


class TestPostFilterGui(unittest.TestCase):
    fcc_print("import TestPostFilterGui")

    def setUp(self):
        if "BUILD_FEM_VTK" not in FreeCAD.__cmake__:
            self.skipTest("FEM was built without VTK support")
        self.document = FreeCAD.newDocument(self.__class__.__name__)

    def tearDown(self):
        try:
            if FreeCADGui.Control.activeDialog():
                FreeCADGui.Control.closeDialog()
            QtWidgets.QApplication.processEvents()
        finally:
            if getattr(self, "document", None) is not None:
                doc_name = self.document.Name
                self.document = None
                FreeCAD.closeDocument(doc_name)

    def test_00print(self):
        fcc_print(
            "\n{0}\n{1} run FEM TestPostFilterGui tests {2}\n{0}".format(
                100 * "*", 10 * "*", 57 * "*"
            )
        )

    def _select_and_check(self, dap, expected_units):
        FreeCADGui.ActiveDocument.setEdit(dap, 0)
        QtWidgets.QApplication.processEvents()
        panel = next(
            w
            for w in QtWidgets.QApplication.allWidgets()
            if w.objectName() == "TaskPostDataAtPoint"
        )
        combo = panel.findChild(QtWidgets.QComboBox, "Field")
        val_edit = panel.findChild(QtWidgets.QLineEdit, "ValueAtPoint")
        self.assertIsNotNone(combo)
        self.assertIsNotNone(val_edit)

        for field_name, unit_str in expected_units:
            idx = combo.findText(field_name)
            self.assertGreaterEqual(idx, 0, f"Missing field {field_name!r}")
            combo.setCurrentIndex(idx)
            combo.activated.emit(idx)
            QtWidgets.QApplication.processEvents()
            self.assertEqual(dap.Unit, unit_str)
            self.assertTrue(val_edit.text().endswith(f" {unit_str}"))

        FreeCADGui.Control.closeDialog()
        QtWidgets.QApplication.processEvents()

    def test_data_at_point_calculix_refactored_units(self):
        """Refactored SolverCalculiX pipelines keep mm/MPa units in DataAtPoint (#29755)."""
        analysis = ObjectsFem.makeAnalysis(self.document, "Analysis")
        solver = ObjectsFem.makeSolverCalculiX(self.document, "SolverCalculiX")
        analysis.addObject(solver)

        pipeline = self.document.addObject("Fem::FemPostPipeline", "SolverCalculiXResult")
        analysis.addObject(pipeline)
        solver.Results = [pipeline]

        mb = vtkMultiBlockDataSet()
        mb.SetBlock(
            0,
            _make_sample_grid(
                disp_vec=[0.5, 0.0, 0.0],
                stress_tensor=[150.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                vm_stress=150.0,
                max_abs_stress=150.0,
            ),
        )
        pipeline.Data = mb
        self.document.recompute()
        pipeline.ViewObject.DisplayMode = "Surface"

        dap = self.document.addObject("Fem::FemPostDataAtPointFilter", "DataAtPoint")
        pipeline.addObject(dap)
        dap.Center = FreeCAD.Vector(2.0, 2.0, 2.0)
        self.document.recompute()
        dap.ViewObject.DisplayMode = "Surface"

        self._select_and_check(
            dap,
            [
                ("von Mises Stress", "MPa"),
                ("Stress", "MPa"),
                ("Maximum Absolute Principal Stress", "MPa"),
                ("Displacement", "mm"),
            ],
        )

        # Reopening DataAtPoint with an active field must refresh stale units.
        dap.ViewObject.Field = "Displacement"
        dap.Unit = "m"
        FreeCADGui.ActiveDocument.setEdit(dap, 0)
        QtWidgets.QApplication.processEvents()
        panel = next(
            w
            for w in QtWidgets.QApplication.allWidgets()
            if w.objectName() == "TaskPostDataAtPoint"
        )
        val_edit = panel.findChild(QtWidgets.QLineEdit, "ValueAtPoint")
        self.assertEqual(dap.Unit, "mm")
        self.assertTrue(val_edit.text().endswith(" mm"))
        FreeCADGui.Control.closeDialog()
        QtWidgets.QApplication.processEvents()

    def test_data_at_point_branch_and_detached_calculix_units(self):
        """Branch filters and detached pipelines with Stress arrays also use MPa/mm."""
        pipeline = self.document.addObject("Fem::FemPostPipeline", "DetachedCalculiX")
        pipeline.Data = _make_sample_grid(
            disp_vec=[0.25, 0.0, 0.0],
            stress_tensor=[120.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            vm_stress=120.0,
        )
        branch = self.document.addObject("Fem::FemPostBranchFilter", "Branch")
        pipeline.addObject(branch)
        dap = self.document.addObject("Fem::FemPostDataAtPointFilter", "DataAtPointBranch")
        branch.addObject(dap)
        dap.Center = FreeCAD.Vector(2.0, 2.0, 2.0)
        self.document.recompute()
        pipeline.ViewObject.DisplayMode = "Surface"
        branch.ViewObject.DisplayMode = "Surface"
        dap.ViewObject.DisplayMode = "Surface"

        self._select_and_check(
            dap,
            [
                ("Stress", "MPa"),
                ("von Mises Stress", "MPa"),
                ("Displacement", "mm"),
            ],
        )

    def test_data_at_point_legacy_si_units(self):
        """Legacy SI pipelines retain Pa/m units in DataAtPoint."""
        analysis = ObjectsFem.makeAnalysis(self.document, "AnalysisSI")
        solver = ObjectsFem.makeSolverCalculiXCcxTools(self.document, "SolverCcxTools")
        analysis.addObject(solver)

        pipeline = self.document.addObject("Fem::FemPostPipeline", "LegacyResult")
        analysis.addObject(pipeline)
        solver.Results = [pipeline]

        pipeline.Data = _make_sample_grid(
            disp_vec=[0.0005, 0.0, 0.0],
            stress_tensor=None,
            vm_stress=150e6,
        )
        self.document.recompute()
        pipeline.ViewObject.DisplayMode = "Surface"

        dap = self.document.addObject("Fem::FemPostDataAtPointFilter", "DataAtPointSI")
        pipeline.addObject(dap)
        dap.Center = FreeCAD.Vector(2.0, 2.0, 2.0)
        self.document.recompute()
        dap.ViewObject.DisplayMode = "Surface"

        self._select_and_check(
            dap,
            [
                ("von Mises Stress", "Pa"),
                ("Displacement", "m"),
            ],
        )
