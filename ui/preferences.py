"""Persistent BlenderTool preferences and live language switching."""

import bpy
from bpy.props import EnumProperty

from ..utils.localization import (
    DEFAULT_LANGUAGE,
    ENGLISH,
    GERMAN,
    UI_TRANSLATION_CONTEXT,
    set_active_language,
    tag_redraw,
    tr,
)


def get_addon_preferences(context=None):
    """Return BlenderTool's single persistent preference object when available."""
    current_context = context or bpy.context
    preferences = getattr(current_context, "preferences", None)
    addons = getattr(preferences, "addons", None)
    package_name = __package__.split(".", 1)[0]
    addon = addons.get(package_name) if addons is not None else None
    return getattr(addon, "preferences", None)


def apply_language(language):
    """Refresh visible RNA metadata in place without re-registering the add-on."""
    selected = set_active_language(language)
    from .. import operators, properties
    from . import main_panel

    properties.refresh_localized_metadata(selected)
    operators.refresh_localized_metadata(selected)
    main_panel.refresh_localized_metadata(selected)
    refresh_localized_metadata(selected)
    tag_redraw()


def _language_updated(preferences, _context):
    apply_language(preferences.language)


class BLENDERTOOL_OT_language_help(bpy.types.Operator):
    """Provide a live-localized tooltip without rebinding preference RNA."""

    bl_idname = "blendertool.language_help"
    bl_label = tr("language.label", ENGLISH)
    bl_description = tr("language.description", ENGLISH)
    bl_translation_context = UI_TRANSLATION_CONTEXT
    bl_options = {"INTERNAL"}

    def execute(self, _context):
        return {"CANCELLED"}


def draw_language_selector(layout, preferences):
    """Draw the persistent selector with text owned only by BlenderTool."""
    row = layout.row(align=True)
    row.prop(
        preferences,
        "language",
        text=tr("language.label", preferences.language),
        translate=False,
    )
    row.operator(
        BLENDERTOOL_OT_language_help.bl_idname,
        text="",
        translate=False,
        icon="QUESTION",
    )
    return row


class BLENDERTOOL_AddonPreferences(bpy.types.AddonPreferences):
    """Store presentation-only preferences in Blender's add-on configuration."""

    bl_idname = __package__.split(".", 1)[0]

    language: EnumProperty(
        name=tr("language.label", ENGLISH),
        description="",
        translation_context=UI_TRANSLATION_CONTEXT,
        items=(
            (ENGLISH, tr("language.english.label", ENGLISH), ""),
            (GERMAN, tr("language.german.label", ENGLISH), ""),
        ),
        default=DEFAULT_LANGUAGE,
        update=_language_updated,
    )

    def draw(self, _context):
        draw_language_selector(self.layout, self)


def refresh_localized_metadata(language):
    """Update visible help metadata without rebinding persistent preference RNA."""
    BLENDERTOOL_OT_language_help.bl_label = tr("language.label", language)
    BLENDERTOOL_OT_language_help.bl_description = tr(
        "language.description",
        language,
    )
    BLENDERTOOL_OT_language_help.bl_translation_context = UI_TRANSLATION_CONTEXT


def register():
    bpy.utils.register_class(BLENDERTOOL_OT_language_help)
    bpy.utils.register_class(BLENDERTOOL_AddonPreferences)


def unregister():
    bpy.utils.unregister_class(BLENDERTOOL_AddonPreferences)
    bpy.utils.unregister_class(BLENDERTOOL_OT_language_help)
