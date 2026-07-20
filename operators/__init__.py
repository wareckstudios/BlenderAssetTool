"""Operator registration for BlenderTool."""

import bpy

from .delete_generated_assets import BLENDERTOOL_OT_delete_generated_assets
from .generate_bad_street_lamp import (
    BLENDERTOOL_OT_generate_bad_street_lamp,
    BLENDERTOOL_OT_regenerate_bad_street_lamp,
)
from .generate_classic_street_lamp import (
    BLENDERTOOL_OT_generate_classic_street_lamp,
    BLENDERTOOL_OT_regenerate_classic_street_lamp,
)
from .generate_test_asset import BLENDERTOOL_OT_generate_test_asset
from .generic_asset import (
    BLENDERTOOL_OT_delete_registered_asset,
    BLENDERTOOL_OT_generate_registered_asset,
    BLENDERTOOL_OT_regenerate_registered_asset,
)
from .generate_rich_street_lamp import (
    BLENDERTOOL_OT_generate_rich_street_lamp,
    BLENDERTOOL_OT_regenerate_rich_street_lamp,
)
from .reset_style_preset import BLENDERTOOL_OT_reset_style_preset
from .material_tuning import (
    BLENDERTOOL_OT_apply_material_tuning,
    BLENDERTOOL_OT_reset_material_defaults,
)
from .export_unreal_asset import (
    BLENDERTOOL_OT_export_all_lamp_types,
    BLENDERTOOL_OT_export_selected_lamp_type,
)
from .lod import BLENDERTOOL_OT_generate_lods, BLENDERTOOL_OT_remove_lods
from ..utils.localization import UI_TRANSLATION_CONTEXT, asset_label_key, tr


_CLASSES = (
    BLENDERTOOL_OT_generate_test_asset,
    BLENDERTOOL_OT_generate_registered_asset,
    BLENDERTOOL_OT_regenerate_registered_asset,
    BLENDERTOOL_OT_delete_registered_asset,
    BLENDERTOOL_OT_delete_generated_assets,
    BLENDERTOOL_OT_reset_style_preset,
    BLENDERTOOL_OT_apply_material_tuning,
    BLENDERTOOL_OT_reset_material_defaults,
    BLENDERTOOL_OT_export_selected_lamp_type,
    BLENDERTOOL_OT_export_all_lamp_types,
    BLENDERTOOL_OT_generate_lods,
    BLENDERTOOL_OT_remove_lods,
    BLENDERTOOL_OT_generate_classic_street_lamp,
    BLENDERTOOL_OT_regenerate_classic_street_lamp,
    BLENDERTOOL_OT_generate_bad_street_lamp,
    BLENDERTOOL_OT_regenerate_bad_street_lamp,
    BLENDERTOOL_OT_generate_rich_street_lamp,
    BLENDERTOOL_OT_regenerate_rich_street_lamp,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)


def refresh_localized_metadata(language):
    """Update registered operator names and hover descriptions in place."""
    for operator in _CLASSES:
        operator.bl_translation_context = UI_TRANSLATION_CONTEXT

    simple = (
        (BLENDERTOOL_OT_generate_test_asset, "operator.test_asset"),
        (BLENDERTOOL_OT_generate_registered_asset, "operator.generate_asset"),
        (BLENDERTOOL_OT_regenerate_registered_asset, "operator.regenerate_asset"),
        (BLENDERTOOL_OT_delete_registered_asset, "operator.delete_asset"),
        (BLENDERTOOL_OT_delete_generated_assets, "operator.delete_all"),
        (BLENDERTOOL_OT_reset_style_preset, "operator.reset_preset"),
        (BLENDERTOOL_OT_apply_material_tuning, "operator.apply_materials"),
        (BLENDERTOOL_OT_reset_material_defaults, "operator.reset_materials"),
        (BLENDERTOOL_OT_export_selected_lamp_type, "operator.export_selected"),
        (BLENDERTOOL_OT_export_all_lamp_types, "operator.export_all"),
        (BLENDERTOOL_OT_generate_lods, "operator.generate_lods"),
        (BLENDERTOOL_OT_remove_lods, "operator.remove_lods"),
    )
    for operator, prefix in simple:
        operator.bl_label = tr(f"{prefix}.label", language)
        operator.bl_description = tr(f"{prefix}.description", language)

    lamp_operators = (
        (
            BLENDERTOOL_OT_generate_classic_street_lamp,
            "operator.generate_classic.label",
            "operator.generate_lamp.description",
            "classic_street_lamp",
        ),
        (
            BLENDERTOOL_OT_regenerate_classic_street_lamp,
            "operator.regenerate_classic.label",
            "operator.regenerate_lamp.description",
            "classic_street_lamp",
        ),
        (
            BLENDERTOOL_OT_generate_bad_street_lamp,
            "operator.generate_bad.label",
            "operator.generate_lamp.description",
            "bad_street_lamp",
        ),
        (
            BLENDERTOOL_OT_regenerate_bad_street_lamp,
            "operator.regenerate_bad.label",
            "operator.regenerate_lamp.description",
            "bad_street_lamp",
        ),
        (
            BLENDERTOOL_OT_generate_rich_street_lamp,
            "operator.generate_rich.label",
            "operator.generate_lamp.description",
            "rich_street_lamp",
        ),
        (
            BLENDERTOOL_OT_regenerate_rich_street_lamp,
            "operator.regenerate_rich.label",
            "operator.regenerate_lamp.description",
            "rich_street_lamp",
        ),
    )
    for operator, label_key, description_key, asset_id in lamp_operators:
        operator.bl_label = tr(label_key, language)
        operator.bl_description = tr(
            description_key,
            language,
            asset=tr(asset_label_key(asset_id), language),
        )
