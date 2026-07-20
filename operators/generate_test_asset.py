"""Operator that creates a simple test cube."""

import bpy

from ..generators.base_generator import BaseGenerator
from ..utils.localization import ENGLISH, log_exception, tr


TEST_OBJECT_NAME = "BlenderTool_TestCube"
TEST_MESH_NAME = "BlenderTool_TestCube_Mesh"
TEST_BEVEL_MODIFIER_NAME = "BlenderTool_StyleBevel"


class TestCubeGenerator(BaseGenerator):
    """Small smoke-test generator for the add-on foundation."""

    generator_id = "test_cube"

    _VERTICES = (
        (-1.0, -1.0, -1.0),
        (-1.0, -1.0, 1.0),
        (-1.0, 1.0, -1.0),
        (-1.0, 1.0, 1.0),
        (1.0, -1.0, -1.0),
        (1.0, -1.0, 1.0),
        (1.0, 1.0, -1.0),
        (1.0, 1.0, 1.0),
    )
    _FACES = (
        (0, 4, 6, 2),
        (1, 3, 7, 5),
        (0, 1, 5, 4),
        (2, 6, 7, 3),
        (0, 2, 3, 1),
        (4, 5, 7, 6),
    )

    def generate(self, context):
        collection = self.get_target_collection(context)
        style = self.get_style_settings(context)

        stylization = (
            (1.0 - style.proportion_realism) * 0.18
            + style.shape_exaggeration * 0.12
        )
        scale_x = 1.0 + stylization
        scale_y = 1.0 - stylization * 0.35
        scale_z = 1.0 + stylization * 0.15
        styled_vertices = tuple(
            (x * scale_x, y * scale_y, z * scale_z)
            for x, y, z in self._VERTICES
        )

        mesh = bpy.data.meshes.new(TEST_MESH_NAME)
        obj = None
        try:
            mesh.from_pydata(styled_vertices, (), self._FACES)
            mesh.update()
            obj = bpy.data.objects.new(TEST_OBJECT_NAME, mesh)
            collection.objects.link(obj)
            bevel = obj.modifiers.new(TEST_BEVEL_MODIFIER_NAME, "BEVEL")
            bevel.width = style.bevel_width
            bevel.segments = style.bevel_segments
            bevel.limit_method = "ANGLE"
            bevel.profile = 0.35 + (1.0 - style.edge_sharpness) * 0.30
            self.tag_generated_object(obj)
            return obj
        except Exception:
            if obj is not None:
                bpy.data.objects.remove(obj, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
            raise


class BLENDERTOOL_OT_generate_test_asset(bpy.types.Operator):
    """Create a tagged cube in the BlenderTool generated collection."""

    bl_idname = "blendertool.generate_test_asset"
    bl_label = tr("operator.test_asset.label", ENGLISH)
    bl_description = tr("operator.test_asset.description", ENGLISH)
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return getattr(context, "scene", None) is not None

    def execute(self, context):
        try:
            obj = TestCubeGenerator().generate(context)
        except Exception as exc:
            log_exception("test cube generation", exc)
            self.report({"ERROR"}, tr("error.test_asset"))
            return {"CANCELLED"}

        self.report({"INFO"}, tr("report.test_asset.generated", name=obj.name))
        return {"FINISHED"}
