# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 FreeCAD contributors
# SPDX-FileNotice: Part of the FreeCAD project.

################################################################################
#                                                                              #
#   FreeCAD is free software: you can redistribute it and/or modify            #
#   it under the terms of the GNU Lesser General Public License as             #
#   published by the Free Software Foundation, either version 2.1              #
#   of the License, or (at your option) any later version.                     #
#                                                                              #
#   FreeCAD is distributed in the hope that it will be useful,                 #
#   but WITHOUT ANY WARRANTY; without even the implied warranty                #
#   of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.                    #
#   See the GNU Lesser General Public License for more details.                #
#                                                                              #
#   You should have received a copy of the GNU Lesser General Public           #
#   License along with FreeCAD. If not, see https://www.gnu.org/licenses       #
#                                                                              #
################################################################################

"""GUI unit tests for CAM operation task panels."""

import unittest

from PySide import QtGui

import FreeCAD
import Part

import Path.Main.Gui.Job as PathJobGui
import Path.Main.Job as PathJob
import Path.Op.Gui.Base as PathOpGui
import Path.Op.Gui.Profile as PathProfileGui
import Path.Op.Profile as PathProfile


class _RecomputeObserver:
    def __init__(self):
        self.doc_recomputes = 0
        self.obj_recomputes = []

    def slotRecomputedDocument(self, doc):
        self.doc_recomputes += 1

    def slotRecomputedObject(self, obj):
        self.obj_recomputes.append(obj.Name)


class TestPathOpTaskPanelReject(unittest.TestCase):
    def setUp(self):
        self.doc = FreeCAD.newDocument("TestPathOpTaskPanelReject")
        box = self.doc.addObject("Part::Feature", "Box")
        box.Shape = Part.makeBox(20, 20, 10)
        self.job = PathJob.Create("Job", [box])
        if self.job.ViewObject.Proxy is None:
            self.job.ViewObject.Proxy = PathJobGui.ViewProvider(self.job.ViewObject)
        self.op = PathProfile.Create("Profile", parentJob=self.job)
        self.op.ViewObject.Proxy = PathOpGui.ViewProvider(
            self.op.ViewObject, PathProfileGui.Command.res
        )
        self.doc.recompute()

    def tearDown(self):
        FreeCAD.closeDocument(self.doc.Name)

    def _reject_and_count(self, op, delete_on_reject):
        op.ViewObject.Proxy.deleteOnReject = delete_on_reject
        op.ViewObject.Proxy.setEdit(op.ViewObject, 0)
        panel = op.ViewObject.Proxy.panel
        observer = _RecomputeObserver()
        FreeCAD.addDocumentObserver(observer)
        try:
            panel.reject(resetEdit=False)
        finally:
            FreeCAD.removeDocumentObserver(observer)
        return observer

    def test_reject_existing_op_does_not_recompute(self):
        """Canceling an edit on an existing operation skips document recompute."""
        observer = self._reject_and_count(self.op, delete_on_reject=False)
        self.assertEqual(observer.doc_recomputes, 0)
        self.assertEqual(observer.obj_recomputes, [])
        self.assertIsNotNone(self.doc.getObject("Profile"))

    def test_reject_new_op_removes_without_recompute(self):
        """Canceling a new operation removes it without triggering a document recompute."""
        observer = self._reject_and_count(self.op, delete_on_reject=True)
        self.assertEqual(observer.doc_recomputes, 0)
        self.assertEqual(observer.obj_recomputes, [])
        self.assertIsNone(self.doc.getObject("Profile"))

    def test_reject_after_apply_reverts_without_recompute(self):
        """Canceling after Apply aborts the transaction without recomputing again."""
        original_stepover = self.op.Stepover
        self.op.ViewObject.Proxy.deleteOnReject = False
        self.op.ViewObject.Proxy.setEdit(self.op.ViewObject, 0)
        panel = self.op.ViewObject.Proxy.panel
        self.op.Stepover = 42
        panel.clicked(QtGui.QDialogButtonBox.Apply)

        observer = _RecomputeObserver()
        FreeCAD.addDocumentObserver(observer)
        try:
            panel.reject(resetEdit=False)
        finally:
            FreeCAD.removeDocumentObserver(observer)

        self.assertEqual(observer.doc_recomputes, 0)
        self.assertEqual(observer.obj_recomputes, [])
        self.assertEqual(self.op.Stepover, original_stepover)
