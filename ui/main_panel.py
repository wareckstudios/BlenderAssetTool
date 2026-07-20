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

        if settings is None:
            layout.label(text="Einstellungen nicht verfügbar", icon="ERROR")
            return

        layout.label(text="Werkzeuge")
        actions = layout.column(align=True)
        actions.operator("blendertool.generate_test_asset", icon="CUBE")
        actions.operator("blendertool.delete_generated_assets", icon="TRASH")


class BLENDERTOOL_PT_style_settings(bpy.types.Panel):
    """Display generator-independent style controls as a collapsible section."""

    bl_idname = "BLENDERTOOL_PT_style_settings"
    bl_label = "Style Settings"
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
            layout.label(text="Style-Einstellungen nicht verfügbar", icon="ERROR")
            return

        style = settings.style
        layout.use_property_split = True
        layout.use_property_decorate = False

        preset_box = layout.box()
        preset_box.prop(style, "preset")
        if style.preset_modified:
            modified_row = preset_box.row()
            modified_row.alert = True
            modified_row.label(text="Preset verändert", icon="INFO")
        preset_box.operator("blendertool.reset_style_preset", icon="FILE_REFRESH")

        geometry_box = layout.box()
        geometry_box.label(text="Form und Geometrie")
        geometry_box.prop(style, "detail_level")
        geometry_box.prop(style, "proportion_realism")
        geometry_box.prop(style, "shape_exaggeration")
        geometry_box.prop(style, "geometry_smoothness")
        geometry_box.prop(style, "polygon_density")

        edge_box = layout.box()
        edge_box.label(text="Kanten")
        edge_box.prop(style, "bevel_width")
        edge_box.prop(style, "bevel_segments")
        edge_box.prop(style, "edge_sharpness")

        surface_box = layout.box()
        surface_box.label(text="Oberflächenbasis")
        surface_box.prop(style, "base_saturation")
        surface_box.prop(style, "surface_roughness")
        surface_box.prop(style, "metallic_strength")
        surface_box.prop(style, "wear_amount")


class BLENDERTOOL_PT_lamp_generator(bpy.types.Panel):
    """Display the selected registered asset and its parameters."""

    bl_idname = "BLENDERTOOL_PT_lamp_generator"
    bl_label = "Asset Generator"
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
            layout.label(text="Lampen-Einstellungen nicht verfügbar", icon="ERROR")
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(settings, "lamp_asset_type", text="Asset Type")

        try:
            definition = get_asset_registry().get_by_selection_identifier(
                settings.lamp_asset_type
            )
            parameters = getattr(settings, definition.ui.property_group_name)
        except (AttributeError, RuntimeError) as exc:
            layout.label(text="Unbekannter Lampentyp", icon="ERROR")
            layout.label(text=str(exc))
            return

        if len(definition.variants) > 1:
            layout.prop(settings, "asset_variant", text="Variante")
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
                and parameter.is_visible_for_variant(active_variant)
            )
            if not group_parameters:
                continue
            parameter_box = layout.box()
            parameter_box.label(text=f"{definition.display_name} – {group.label}")
            for parameter in group_parameters:
                parameter_box.prop(parameters, parameter.name)

        actions = layout.column(align=True)
        generate = actions.operator(
            definition.ui.generate_operator,
            icon=definition.ui.icon,
        )
        regenerate = actions.operator(
            definition.ui.regenerate_operator,
            icon="FILE_REFRESH",
        )
        delete = actions.operator(
            "blendertool.delete_registered_asset",
            icon="TRASH",
        )
        delete.asset_id = definition.asset_id
        if definition.ui.generate_operator == "blendertool.generate_registered_asset":
            generate.asset_id = definition.asset_id
        if definition.ui.regenerate_operator == "blendertool.regenerate_registered_asset":
            regenerate.asset_id = definition.asset_id

class BLENDERTOOL_PT_material_tuning(bpy.types.Panel):
    """Display constrained material controls for the selected lamp profile."""

    bl_idname = "BLENDERTOOL_PT_material_tuning"
    bl_label = "Material Tuning"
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
            layout.label(text="Material-Einstellungen nicht verfügbar", icon="ERROR")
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
            layout.label(text=str(exc), icon="ERROR")
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.label(text=profile.label, icon="MATERIAL")
        material_roles = set(definition.material_roles)

        if material_roles.intersection(
            {"METAL_PRIMARY", "METAL_DECORATIVE", "PAINTED_METAL", "FASTENER"}
        ):
            metal_box = layout.box()
            metal_box.label(text="Metall")
            metal_box.prop(tuning, "metal_hue_shift")
            metal_box.prop(tuning, "metal_brightness")
            metal_box.prop(tuning, "roughness_offset")
            metal_box.prop(tuning, "metallic_offset")
            metal_box.prop(tuning, "surface_structure_strength")

        if "WOOD" in material_roles:
            wood_box = layout.box()
            wood_box.label(text="Holz")
            wood_box.prop(tuning, "wood_brightness")
            wood_box.prop(tuning, "wood_saturation")
            wood_box.prop(tuning, "wood_roughness_offset")
            wood_box.prop(tuning, "wood_grain_strength")
            wood_box.prop(tuning, "wood_grain_scale")
            wood_box.prop(tuning, "wood_bump_strength")
            wood_box.prop(tuning, "wood_aging")

        if material_roles.intersection({"GLASS", "LIGHT_SOURCE"}):
            glass_box = layout.box()
            glass_box.label(text="Glas und Licht")
            glass_box.prop(tuning, "glass_roughness_offset")
            glass_box.prop(tuning, "glass_transmission_offset")
            glass_box.prop(tuning, "light_color")
            glass_box.prop(tuning, "emission_strength_scale")

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.apply_material_tuning",
            icon="CHECKMARK",
        )
        actions.operator(
            "blendertool.reset_material_defaults",
            icon="FILE_REFRESH",
        )


class BLENDERTOOL_PT_lod(bpy.types.Panel):
    """Display the minimal shared hybrid LOD configuration."""

    bl_idname = "BLENDERTOOL_PT_lod"
    bl_label = "Level of Detail"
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
            layout.label(text="LOD settings unavailable", icon="ERROR")
            return
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(lod, "enabled")
        controls = layout.column()
        controls.enabled = lod.enabled
        controls.prop(lod, "profile")
        for index in (1, 2, 3):
            box = controls.box()
            row = box.row(align=True)
            row.prop(lod, f"lod{index}_enabled")
            strategy = box.row()
            strategy.enabled = bool(getattr(lod, f"lod{index}_enabled"))
            strategy.prop(lod, f"lod{index}_strategy")
        try:
            definition = get_asset_registry().get_by_selection_identifier(
                settings.lamp_asset_type
            )
            native = definition.create_generator().supported_native_lod_indices()
            label = ", ".join(f"LOD{index}" for index in sorted(native)) or "none"
            controls.label(text=f"Native levels: {label}", icon="INFO")
        except Exception as exc:
            controls.label(text=str(exc), icon="ERROR")
        actions = controls.column(align=True)
        actions.operator("blendertool.generate_lods", icon="MOD_DECIM")
        actions.operator("blendertool.remove_lods", icon="TRASH")
        status = layout.box()
        status.label(text=f"Status: {lod.last_status}")
        if lod.last_summary:
            status.label(text=lod.last_summary)


class BLENDERTOOL_PT_unreal_export(bpy.types.Panel):
    """Display non-destructive FBX and manifest export controls."""

    bl_idname = "BLENDERTOOL_PT_unreal_export"
    bl_label = "Unreal Export"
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
            layout.label(text="Unreal-Export nicht verfügbar", icon="ERROR")
            return

        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(export, "export_directory")
        layout.prop(export, "export_mode")

        options = layout.box()
        options.label(text="Export Preparation")
        options.prop(export, "merge_components")
        options.prop(export, "apply_modifiers")
        collision_row = options.row()
        collision_row.enabled = export.merge_components
        collision_row.prop(export, "generate_simple_collision")
        lod_row = options.row()
        lod_row.enabled = bool(getattr(settings.lod, "enabled", False))
        lod_row.prop(export, "export_lods")
        options.prop(export, "export_json_manifest")
        options.prop(export, "overwrite_existing_files")

        preview = layout.box()
        preview.label(text="Expected Output", icon="FILE")
        if export.export_mode == EXPORT_MODE_ALL:
            for definition in get_asset_registry().all():
                if not definition.supports("unreal_fbx_export"):
                    continue
                spec = get_asset_export_spec(definition.asset_id)
                preview.label(
                    text=f"{spec.folder_name}/{spec.fbx_filename}",
                    icon="DOT",
                )
        else:
            try:
                generator_id = get_asset_id_for_asset_type(
                    settings.lamp_asset_type
                )
                spec = get_asset_export_spec(generator_id)
                preview.label(text=spec.fbx_filename, icon="DOT")
                if export.export_json_manifest:
                    preview.label(text=spec.manifest_filename, icon="DOT")
            except (RuntimeError, ValueError) as exc:
                preview.label(text=str(exc), icon="ERROR")

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.export_selected_lamp_type",
            icon="EXPORT",
        )
        actions.operator(
            "blendertool.export_all_lamp_types",
            icon="EXPORT",
        )
