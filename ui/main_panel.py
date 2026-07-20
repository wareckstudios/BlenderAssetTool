"""Main BlenderTool panel in the 3D Viewport sidebar."""

import bpy

from ..assets.registry import get_asset_registry
from ..export.export_config import (
    EXPORT_MODE_ALL,
    get_asset_export_spec,
)
from ..materials.material_profiles import get_material_profile
from ..properties.material_tuning_properties import (
    get_material_tuning_property_group,
)
from ..properties.tool_properties import (
    SCENE_PROPERTY_NAME,
    get_asset_id_for_asset_type,
    get_profile_identifier_for_asset_type,
)
from ..utils.localization import (
    ENGLISH,
    UI_TRANSLATION_CONTEXT,
    asset_label_key,
    group_key,
    property_key,
    tr,
)
from .preferences import draw_language_selector, get_addon_preferences


def _localized_lod_summary(summary):
    """Render the stable stored LOD summary in the current UI language."""
    if not summary or "|" not in summary:
        return ""
    localized = []
    for entry in summary.split(";"):
        try:
            name, triangles, strategy = entry.split("|", 2)
        except ValueError:
            continue
        strategy_key = f"lod.strategy.{strategy.lower()}.label"
        strategy_label = tr(strategy_key)
        localized.append(
            tr(
                "lod.summary.level",
                name=name,
                triangles=triangles,
                strategy=strategy_label,
            )
        )
    return ", ".join(localized)


class BLENDERTOOL_PT_main_panel(bpy.types.Panel):
    """Display the shared BlenderTool controls."""

    bl_idname = "BLENDERTOOL_PT_main_panel"
    bl_label = "BlenderTool"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"

    def draw(self, context):
        layout = self.layout
        scene = getattr(context, "scene", None)
        settings = getattr(scene, SCENE_PROPERTY_NAME, None)

        preferences = get_addon_preferences(context)
        if preferences is not None:
            language_row = draw_language_selector(layout, preferences)
            language_row.scale_y = 0.85

        if settings is None:
            layout.label(
                text=tr("notice.settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        layout.label(text=tr("section.tools"), translate=False)
        actions = layout.column(align=True)
        actions.operator(
            "blendertool.generate_test_asset",
            text=tr("operator.test_asset.label"),
            translate=False,
            icon="CUBE",
        )
        actions.operator(
            "blendertool.delete_generated_assets",
            text=tr("operator.delete_all.label"),
            translate=False,
            icon="TRASH",
        )


class BLENDERTOOL_PT_style_settings(bpy.types.Panel):
    """Display generator-independent style controls as a collapsible section."""

    bl_idname = "BLENDERTOOL_PT_style_settings"
    bl_label = tr("panel.style", ENGLISH)
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 0

    def draw(self, context):
        layout = self.layout
        scene = getattr(context, "scene", None)
        settings = getattr(scene, SCENE_PROPERTY_NAME, None)

        if settings is None:
            layout.label(
                text=tr("notice.style_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        style = settings.style
        layout.use_property_split = True
        layout.use_property_decorate = False

        preset_box = layout.box()
        preset_box.prop(
            style,
            "preset",
            text=tr("field.preset"),
            translate=False,
        )
        if style.preset_modified:
            modified_row = preset_box.row()
            modified_row.alert = True
            modified_row.label(
                text=tr("notice.preset_modified"),
                translate=False,
                icon="INFO",
            )
        preset_box.operator(
            "blendertool.reset_style_preset",
            text=tr("operator.reset_preset.label"),
            translate=False,
            icon="FILE_REFRESH",
        )

        geometry_box = layout.box()
        geometry_box.label(text=tr("section.form_geometry"), translate=False)
        for name in (
            "detail_level",
            "proportion_realism",
            "shape_exaggeration",
            "geometry_smoothness",
            "polygon_density",
        ):
            geometry_box.prop(
                style,
                name,
                text=tr(f"style.{name}.label"),
                translate=False,
            )

        edge_box = layout.box()
        edge_box.label(text=tr("section.edges"), translate=False)
        for name in ("bevel_width", "bevel_segments", "edge_sharpness"):
            edge_box.prop(
                style,
                name,
                text=tr(f"style.{name}.label"),
                translate=False,
            )

        surface_box = layout.box()
        surface_box.label(text=tr("section.surface"), translate=False)
        for name in (
            "base_saturation",
            "surface_roughness",
            "metallic_strength",
            "wear_amount",
        ):
            surface_box.prop(
                style,
                name,
                text=tr(f"style.{name}.label"),
                translate=False,
            )


class BLENDERTOOL_PT_lamp_generator(bpy.types.Panel):
    """Display the selected registered asset and its parameters."""

    bl_idname = "BLENDERTOOL_PT_lamp_generator"
    bl_label = tr("panel.asset_generator", ENGLISH)
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 1

    def draw(self, context):
        layout = self.layout
        scene = getattr(context, "scene", None)
        settings = getattr(scene, SCENE_PROPERTY_NAME, None)

        if settings is None:
            layout.label(
                text=tr("notice.asset_settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(
            settings,
            "lamp_asset_type",
            text=tr("field.asset_type"),
            translate=False,
        )

        try:
            definition = get_asset_registry().get_by_selection_identifier(
                settings.lamp_asset_type
            )
            parameters = getattr(settings, definition.ui.property_group_name)
        except (AttributeError, RuntimeError) as exc:
            layout.label(
                text=tr("notice.unknown_asset"),
                translate=False,
                icon="ERROR",
            )
            return

        if len(definition.variants) > 1:
            layout.prop(
                settings,
                "asset_variant",
                text=tr("field.asset_variant"),
                translate=False,
            )
        try:
            active_variant = str(settings.asset_variant)
            definition.variant(active_variant)
        except (AttributeError, ValueError):
            active_variant = definition.default_variant

        for group in definition.ui.parameter_groups:
            group_parameters = tuple(
                parameter
                for parameter in definition.parameters
                if parameter.ui_group == group.identifier
                and parameter.ui_visible
                and parameter.is_visible_for_variant(active_variant)
            )
            if not group_parameters:
                continue
            parameter_box = layout.box()
            group_label = tr(group_key(definition.asset_id, group.identifier))
            parameter_box.label(
                text=tr(
                    "asset.parameters_for",
                    asset=tr(asset_label_key(definition.asset_id)),
                    group=group_label,
                ),
                translate=False,
            )
            for parameter in group_parameters:
                parameter_box.prop(
                    parameters,
                    parameter.name,
                    text=tr(property_key(definition.asset_id, parameter.name)),
                    translate=False,
                )

        actions = layout.column(align=True)
        generate = actions.operator(
            definition.ui.generate_operator,
            text=tr("operator.generate_asset.label"),
            translate=False,
            icon=definition.ui.icon,
        )
        regenerate = actions.operator(
            definition.ui.regenerate_operator,
            text=tr("operator.regenerate_asset.label"),
            translate=False,
            icon="FILE_REFRESH",
        )
        delete = actions.operator(
            "blendertool.delete_registered_asset",
            text=tr("operator.delete_asset.label"),
            translate=False,
            icon="TRASH",
        )
        delete.asset_id = definition.asset_id
        if definition.ui.generate_operator == "blendertool.generate_registered_asset":
            generate.asset_id = definition.asset_id
        if definition.ui.regenerate_operator == "blendertool.regenerate_registered_asset":
            regenerate.asset_id = definition.asset_id

class BLENDERTOOL_PT_material_tuning(bpy.types.Panel):
    """Display constrained material controls for the selected asset profile."""

    bl_idname = "BLENDERTOOL_PT_material_tuning"
    bl_label = tr("panel.materials", ENGLISH)
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 2
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        scene = getattr(context, "scene", None)
        settings = getattr(scene, SCENE_PROPERTY_NAME, None)
        if settings is None:
            layout.label(
                text=tr("notice.material_settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        try:
            profile_identifier = get_profile_identifier_for_asset_type(
                settings.lamp_asset_type
            )
            profile = get_material_profile(profile_identifier)
            definition = get_asset_registry().get_by_selection_identifier(
                settings.lamp_asset_type
            )
            tuning = get_material_tuning_property_group(
                context,
                profile_identifier,
            )
        except (RuntimeError, ValueError) as exc:
            layout.label(
                text=tr("notice.material_settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.label(
            text=tr(asset_label_key(definition.asset_id)),
            translate=False,
            icon="MATERIAL",
        )
        material_roles = set(definition.material_roles)

        if material_roles.intersection(
            {"METAL_PRIMARY", "METAL_DECORATIVE", "PAINTED_METAL", "FASTENER"}
        ):
            metal_box = layout.box()
            metal_box.label(text=tr("section.metal"), translate=False)
            for name in (
                "metal_hue_shift",
                "metal_brightness",
                "roughness_offset",
                "metallic_offset",
                "surface_structure_strength",
            ):
                metal_box.prop(
                    tuning,
                    name,
                    text=tr(f"material.{name}.label"),
                    translate=False,
                )

        if "WOOD" in material_roles:
            wood_box = layout.box()
            wood_box.label(text=tr("section.wood"), translate=False)
            for name in (
                "wood_brightness",
                "wood_saturation",
                "wood_roughness_offset",
                "wood_grain_strength",
                "wood_grain_scale",
                "wood_bump_strength",
                "wood_aging",
            ):
                wood_box.prop(
                    tuning,
                    name,
                    text=tr(f"material.{name}.label"),
                    translate=False,
                )

        if material_roles.intersection({"GLASS", "LIGHT_SOURCE"}):
            glass_box = layout.box()
            glass_box.label(text=tr("section.glass_light"), translate=False)
            for name in (
                "glass_roughness_offset",
                "glass_transmission_offset",
                "light_color",
                "emission_strength_scale",
            ):
                glass_box.prop(
                    tuning,
                    name,
                    text=tr(f"material.{name}.label"),
                    translate=False,
                )

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.apply_material_tuning",
            text=tr("operator.apply_materials.label"),
            translate=False,
            icon="CHECKMARK",
        )
        actions.operator(
            "blendertool.reset_material_defaults",
            text=tr("operator.reset_materials.label"),
            translate=False,
            icon="FILE_REFRESH",
        )


class BLENDERTOOL_PT_lod(bpy.types.Panel):
    """Display the minimal shared hybrid LOD configuration."""

    bl_idname = "BLENDERTOOL_PT_lod"
    bl_label = tr("panel.lod", ENGLISH)
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 3
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        settings = getattr(getattr(context, "scene", None), SCENE_PROPERTY_NAME, None)
        lod = getattr(settings, "lod", None)
        if lod is None:
            layout.label(
                text=tr("notice.lod_settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(
            lod,
            "enabled",
            text=tr("lod.enabled.label"),
            translate=False,
        )
        controls = layout.column()
        controls.enabled = lod.enabled
        controls.prop(
            lod,
            "profile",
            text=tr("lod.profile.label"),
            translate=False,
        )
        for index in (1, 2, 3):
            box = controls.box()
            row = box.row(align=True)
            row.prop(
                lod,
                f"lod{index}_enabled",
                text=f"LOD{index}",
                translate=False,
            )
            strategy = box.row()
            strategy.enabled = bool(getattr(lod, f"lod{index}_enabled"))
            strategy.prop(
                lod,
                f"lod{index}_strategy",
                text=tr("lod.strategy.label", index=index),
                translate=False,
            )
        try:
            definition = get_asset_registry().get_by_selection_identifier(
                settings.lamp_asset_type
            )
            native = definition.create_generator().supported_native_lod_indices()
            label = ", ".join(f"LOD{index}" for index in sorted(native)) or tr("lod.none")
            controls.label(
                text=tr("lod.native_levels", levels=label),
                translate=False,
                icon="INFO",
            )
        except Exception as exc:
            controls.label(
                text=tr("notice.unknown_asset"),
                translate=False,
                icon="ERROR",
            )
        actions = controls.column(align=True)
        actions.operator(
            "blendertool.generate_lods",
            text=tr("operator.generate_lods.label"),
            translate=False,
            icon="MOD_DECIM",
        )
        actions.operator(
            "blendertool.remove_lods",
            text=tr("operator.remove_lods.label"),
            translate=False,
            icon="TRASH",
        )
        status = layout.box()
        status_key = {
            "NOT_GENERATED": "lod.status.not_generated",
            "Not generated": "lod.status.not_generated",
            "ERROR": "lod.status.error",
            "PASS": "lod.status.pass",
        }.get(lod.last_status)
        status_value = tr(status_key) if status_key else lod.last_status
        status.label(
            text=f"{tr('section.status')}: {status_value}",
            translate=False,
        )
        summary = _localized_lod_summary(lod.last_summary)
        if summary:
            status.label(text=summary, translate=False)


class BLENDERTOOL_PT_unreal_export(bpy.types.Panel):
    """Display non-destructive FBX and manifest export controls."""

    bl_idname = "BLENDERTOOL_PT_unreal_export"
    bl_label = tr("panel.export", ENGLISH)
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 4
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        scene = getattr(context, "scene", None)
        settings = getattr(scene, SCENE_PROPERTY_NAME, None)
        export = getattr(settings, "unreal_export", None)
        if export is None:
            layout.label(
                text=tr("notice.export_settings_unavailable"),
                translate=False,
                icon="ERROR",
            )
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(
            export,
            "export_directory",
            text=tr("export.directory.label"),
            translate=False,
        )
        layout.prop(
            export,
            "export_mode",
            text=tr("export.mode.label"),
            translate=False,
        )

        options = layout.box()
        options.label(text=tr("section.export_preparation"), translate=False)
        options.prop(
            export,
            "merge_components",
            text=tr("export.merge.label"),
            translate=False,
        )
        options.prop(
            export,
            "apply_modifiers",
            text=tr("export.modifiers.label"),
            translate=False,
        )
        collision_row = options.row()
        collision_row.enabled = export.merge_components
        collision_row.prop(
            export,
            "generate_simple_collision",
            text=tr("export.collision.label"),
            translate=False,
        )
        lod_row = options.row()
        lod_row.enabled = bool(getattr(settings.lod, "enabled", False))
        lod_row.prop(
            export,
            "export_lods",
            text=tr("export.lods.label"),
            translate=False,
        )
        options.prop(
            export,
            "export_json_manifest",
            text=tr("export.manifest.label"),
            translate=False,
        )
        options.prop(
            export,
            "overwrite_existing_files",
            text=tr("export.overwrite.label"),
            translate=False,
        )

        preview = layout.box()
        preview.label(
            text=tr("section.expected_output"),
            translate=False,
            icon="FILE",
        )
        if export.export_mode == EXPORT_MODE_ALL:
            for definition in get_asset_registry().all():
                if not definition.supports("unreal_fbx_export"):
                    continue
                spec = get_asset_export_spec(definition.asset_id)
                preview.label(
                    text=f"{spec.folder_name}/{spec.fbx_filename}",
                    translate=False,
                    icon="DOT",
                )
        else:
            try:
                generator_id = get_asset_id_for_asset_type(
                    settings.lamp_asset_type
                )
                spec = get_asset_export_spec(generator_id)
                preview.label(text=spec.fbx_filename, translate=False, icon="DOT")
                if export.export_json_manifest:
                    preview.label(
                        text=spec.manifest_filename,
                        translate=False,
                        icon="DOT",
                    )
            except (RuntimeError, ValueError) as exc:
                preview.label(
                    text=tr("notice.unknown_asset"),
                    translate=False,
                    icon="ERROR",
                )

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.export_selected_lamp_type",
            text=tr("operator.export_selected.label"),
            translate=False,
            icon="EXPORT",
        )
        actions.operator(
            "blendertool.export_all_lamp_types",
            text=tr("operator.export_all.label"),
            translate=False,
            icon="EXPORT",
        )


_PANEL_LABEL_KEYS = {
    BLENDERTOOL_PT_style_settings: "panel.style",
    BLENDERTOOL_PT_lamp_generator: "panel.asset_generator",
    BLENDERTOOL_PT_material_tuning: "panel.materials",
    BLENDERTOOL_PT_lod: "panel.lod",
    BLENDERTOOL_PT_unreal_export: "panel.export",
}


def refresh_localized_metadata(language):
    """Update registered panel headers without re-registering classes."""
    for panel, key in _PANEL_LABEL_KEYS.items():
        panel.bl_translation_context = UI_TRANSLATION_CONTEXT
        panel.bl_label = tr(key, language)
    BLENDERTOOL_PT_main_panel.bl_translation_context = UI_TRANSLATION_CONTEXT
