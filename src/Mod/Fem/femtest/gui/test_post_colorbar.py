# SPDX-License-Identifier: LGPL-2.1-or-later

import importlib.util
from os.path import join
import unittest

import FreeCAD
import FreeCADGui as Gui
import ObjectsFem
from femtest.app import support_utils as testtools


@unittest.skipUnless(
    "BUILD_FEM_VTK" in FreeCAD.__cmake__ and importlib.util.find_spec("pivy") is not None,
    "VTK post-processing or pivy is not available",
)
class TestPostColorBar(unittest.TestCase):
    def setUp(self):
        path = join(testtools.get_fem_test_home_dir(), "calculix", "box_static.FCStd")
        self.doc = FreeCAD.openDocument(path)
        self.doc.recompute()

    def tearDown(self):
        if self.doc and self.doc.Name in FreeCAD.listDocuments():
            FreeCAD.closeDocument(self.doc.Name)

    @staticmethod
    def _sample_vertex_colors(view_object):
        from pivy import coin

        sa = coin.SoSearchAction()
        sa.setType(coin.SoMaterial.getClassTypeId())
        sa.setInterest(coin.SoSearchAction.ALL)
        sa.apply(view_object.RootNode)
        for path in sa.getPaths():
            mat = path.getTail()
            n = mat.diffuseColor.getNum()
            if n > 4:
                return [
                    tuple(round(c, 3) for c in mat.diffuseColor[i].getValue())
                    for i in (0, n // 2, n - 1)
                ]
        return []

    def test_pipeline_none_field_does_not_clobber_filter_colors(self):
        res = [o for o in self.doc.Objects if o.isDerivedFrom("Fem::FemResultObject")][0]
        pipeline = ObjectsFem.makePostVtkResult(self.doc, [res], "Static")
        warp = ObjectsFem.makePostVtkFilterWarp(self.doc, pipeline, "Warp")
        self.doc.recompute()
        warp.Vector = "Displacement"
        warp.Factor = 1.0
        warp.ViewObject.DisplayMode = "Surface"
        self.doc.recompute()

        pipeline.ViewObject.Field = "None"
        pipeline.Visibility = False
        warp.Visibility = True
        warp.ViewObject.Field = "von Mises Stress"
        self.doc.recompute()

        initial_colors = self._sample_vertex_colors(warp.ViewObject)
        self.assertTrue(initial_colors)
        self.assertNotEqual(set(initial_colors), {(1.0, 0.0, 0.0)})

        # Showing Field=None pipeline must not reset shared color bar to (-0.5, 0.5)
        pipeline.Visibility = True
        warp.ViewObject.DisplayMode = "Surface with Edges"
        after_show_colors = self._sample_vertex_colors(warp.ViewObject)
        self.assertNotEqual(set(after_show_colors), {(1.0, 0.0, 0.0)})

        # Selecting a visible Field=None pipeline or changing NoneFieldColor
        # must preserve the active filter color range
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(self.doc.Name, pipeline.Name)
        pipeline.ViewObject.NoneFieldColor = (0.5, 0.5, 0.5)
        warp.ViewObject.DisplayMode = "Surface"
        after_select_colors = self._sample_vertex_colors(warp.ViewObject)
        self.assertNotEqual(set(after_select_colors), {(1.0, 0.0, 0.0)})

        # Hiding Field=None pipeline and clicking warp must preserve warp colors
        pipeline.Visibility = False
        Gui.Selection.clearSelection()
        Gui.Selection.addSelection(self.doc.Name, warp.Name)
        after_hide_colors = self._sample_vertex_colors(warp.ViewObject)
        self.assertNotEqual(set(after_hide_colors), {(1.0, 0.0, 0.0)})
