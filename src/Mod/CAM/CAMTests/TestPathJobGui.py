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

"""GUI unit tests for the CAM Job task panel."""

import unittest
from unittest.mock import patch

import FreeCAD
import Part

import Path.Main.Gui.Job as PathJobGui
import Path.Main.Job as PathJob
import Path.Tool.Controller as PathToolController


class TestPathJobTaskPanel(unittest.TestCase):
    def setUp(self):
        self.doc = FreeCAD.newDocument("TestPathJobTaskPanel")
        box = self.doc.addObject("Part::Feature", "Box")
        box.Shape = Part.makeBox(20, 20, 10)
        self.job = PathJob.Create("Job", [box])
        self.other_job = PathJob.Create("OtherJob", [box])
        self.doc.recompute()

        vobj = self.job.ViewObject
        if vobj.Proxy is None:
            vobj.Proxy = PathJobGui.ViewProvider(vobj)
        self.panel = PathJobGui.TaskPanel(vobj, False)
        vobj.Proxy.taskPanel = self.panel
        self.panel.open()
        self.panel.setupUi("Tools")
        self._closed = False

    def tearDown(self):
        if not self._closed:
            self.panel.reject()
        FreeCAD.closeDocument(self.doc.Name)

    def test_tool_table_updates_when_tc_added_externally(self):
        """Adding a tool controller while the Job panel is open refreshes its tool table."""
        before = self.panel.form.toolControllerList.rowCount()

        tc = PathToolController.Create("TC: External")
        self.job.Proxy.addToolController(tc)

        self.assertEqual(self.panel.form.toolControllerList.rowCount(), before + 1)
        labels = [
            self.panel.form.toolControllerList.item(row, 0).text()
            for row in range(self.panel.form.toolControllerList.rowCount())
        ]
        self.assertIn(tc.Label, labels)

    def test_other_job_tc_does_not_refresh_panel(self):
        """Tool controllers added to another job do not trigger a refresh on this panel."""
        tc = PathToolController.Create("TC: Other")
        with patch.object(self.panel, "updateToolController") as update_mock:
            self.other_job.Proxy.addToolController(tc)
            update_mock.assert_not_called()

    def test_update_tc_disconnected_on_cleanup(self):
        """Closing the Job panel disconnects it from updateTC notifications."""
        self.panel.reject()
        self._closed = True

        tc = PathToolController.Create("TC: AfterClose")
        with patch.object(self.panel, "updateToolController") as update_mock:
            self.job.Proxy.addToolController(tc)
            update_mock.assert_not_called()
