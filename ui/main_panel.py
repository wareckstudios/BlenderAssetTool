"""Main BlenderTool panel in the 3D Viewport sidebar."""

import bpy

from ..export.export_config import (
    ALL_LAMP_GENERATOR_IDS,
    EXPORT_MODE_ALL,
    get_asset_export_spec,
)
from ..materials.material_profiles import get_material_profile
from ..properties.material_tuning_properties import (
    get_material_tuning_property_group,
)
from ..properties.tool_properties import (
    BAD_STREET_LAMP_ASSET_TYPE,
    CLASSIC_STREET_LAMP_ASSET_TYPE,
    RICH_STREET_LAMP_ASSET_TYPE,
    SCENE_PROPERTY_NAME,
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
    """Display the selected lamp generator and its dimensions."""

    bl_idname = "BLENDERTOOL_PT_lamp_generator"
    bl_label = "Lamp Generator"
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

        if settings.lamp_asset_type == CLASSIC_STREET_LAMP_ASSET_TYPE:
            self._draw_classic_street_lamp(layout, settings.classic_street_lamp)
        elif settings.lamp_asset_type == BAD_STREET_LAMP_ASSET_TYPE:
            self._draw_bad_street_lamp(layout, settings.bad_street_lamp)
        elif settings.lamp_asset_type == RICH_STREET_LAMP_ASSET_TYPE:
            self._draw_rich_street_lamp(layout, settings.rich_street_lamp)
        else:
            layout.label(text="Unbekannter Lampentyp", icon="ERROR")

    @staticmethod
    def _draw_classic_street_lamp(layout, dimensions):
        size_box = layout.box()
        size_box.label(text="Classic Street Lamp – Maße (Meter)")
        size_box.prop(dimensions, "total_height")
        size_box.prop(dimensions, "pole_bottom_diameter")
        size_box.prop(dimensions, "pole_top_diameter")
        size_box.prop(dimensions, "base_width")
        size_box.prop(dimensions, "base_height")
        size_box.prop(dimensions, "head_length")
        size_box.prop(dimensions, "head_width")
        size_box.prop(dimensions, "head_height")
        size_box.prop(dimensions, "head_overhang")
        size_box.prop(dimensions, "light_panel_length")
        size_box.prop(dimensions, "light_panel_width")
        size_box.prop(dimensions, "pole_sides")

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.generate_classic_street_lamp",
            icon="OUTLINER_OB_LIGHT",
        )
        actions.operator(
            "blendertool.regenerate_classic_street_lamp",
            icon="FILE_REFRESH",
        )

    @staticmethod
    def _draw_bad_street_lamp(layout, dimensions):
        size_box = layout.box()
        size_box.label(text="Bad Street Lamp – Maße (Meter)")
        size_box.prop(dimensions, "total_height")
        size_box.prop(dimensions, "pole_bottom_diameter")
        size_box.prop(dimensions, "pole_top_diameter")
        size_box.prop(dimensions, "base_width")
        size_box.prop(dimensions, "base_height")
        size_box.prop(dimensions, "straight_height")
        size_box.prop(dimensions, "curve_radius")
        size_box.prop(dimensions, "horizontal_overhang")
        size_box.prop(dimensions, "head_length")
        size_box.prop(dimensions, "head_width")
        size_box.prop(dimensions, "head_height")
        size_box.prop(dimensions, "glass_dome_length")
        size_box.prop(dimensions, "glass_dome_height")
        size_box.prop(dimensions, "pole_sides")

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.generate_bad_street_lamp",
            icon="OUTLINER_OB_LIGHT",
        )
        actions.operator(
            "blendertool.regenerate_bad_street_lamp",
            icon="FILE_REFRESH",
        )

    @staticmethod
    def _draw_rich_street_lamp(layout, dimensions):
        size_box = layout.box()
        size_box.label(text="Rich Street Lamp – Maße (Meter)")
        size_box.prop(dimensions, "total_height")
        size_box.prop(dimensions, "main_shaft_diameter")
        size_box.prop(dimensions, "lower_pole_diameter")
        size_box.prop(dimensions, "upper_pole_diameter")
        size_box.prop(dimensions, "base_width")
        size_box.prop(dimensions, "base_height")
        size_box.prop(dimensions, "base_steps")
        size_box.prop(dimensions, "detail_ring_count")
        size_box.prop(dimensions, "arm_length")
        size_box.prop(dimensions, "arm_thickness")
        size_box.prop(dimensions, "arm_curvature")
        size_box.prop(dimensions, "support_thickness")
        size_box.prop(dimensions, "lantern_width")
        size_box.prop(dimensions, "lantern_height")
        size_box.prop(dimensions, "lantern_depth")
        size_box.prop(dimensions, "roof_overhang")
        size_box.prop(dimensions, "glass_frame_thickness")
        size_box.prop(dimensions, "pole_sides")

        actions = layout.column(align=True)
        actions.operator(
            "blendertool.generate_rich_street_lamp",
            icon="OUTLINER_OB_LIGHT",
        )
        actions.operator(
            "blendertool.regenerate_rich_street_lamp",
            icon="FILE_REFRESH",
        )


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

        metal_box = layout.box()
        metal_box.label(text="Metall")
        metal_box.prop(tuning, "metal_hue_shift")
        metal_box.prop(tuning, "metal_brightness")
        metal_box.prop(tuning, "roughness_offset")
        metal_box.prop(tuning, "metallic_offset")
        metal_box.prop(tuning, "surface_structure_strength")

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


class BLENDERTOOL_PT_unreal_export(bpy.types.Panel):
    """Display non-destructive FBX and manifest export controls."""

    bl_idname = "BLENDERTOOL_PT_unreal_export"
    bl_label = "Unreal Export"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderTool"
    bl_parent_id = "BLENDERTOOL_PT_main_panel"
    bl_order = 3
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
        options.prop(export, "export_json_manifest")
        options.prop(export, "overwrite_existing_files")

        preview = layout.box()
        preview.label(text="Expected Output", icon="FILE")
        if export.export_mode == EXPORT_MODE_ALL:
            for generator_id in ALL_LAMP_GENERATOR_IDS:
                spec = get_asset_export_spec(generator_id)
                preview.label(
                    text=f"{spec.folder_name}/{spec.fbx_filename}",
                    icon="DOT",
                )
        else:
            try:
                generator_id = get_profile_identifier_for_asset_type(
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
