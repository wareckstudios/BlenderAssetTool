"""UI registration for BlenderTool."""

import bpy

from .main_panel import (
    BLENDERTOOL_PT_lamp_generator,
    BLENDERTOOL_PT_main_panel,
    BLENDERTOOL_PT_material_tuning,
    BLENDERTOOL_PT_lod,
    BLENDERTOOL_PT_style_settings,
    BLENDERTOOL_PT_unreal_export,
)


_CLASSES = (
    BLENDERTOOL_PT_main_panel,
    BLENDERTOOL_PT_style_settings,
    BLENDERTOOL_PT_lamp_generator,
    BLENDERTOOL_PT_material_tuning,
    BLENDERTOOL_PT_lod,
    BLENDERTOOL_PT_unreal_export,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
