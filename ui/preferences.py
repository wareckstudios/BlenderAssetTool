"""Persistent BlenderTool preferences and live language switching."""

import bpy
from bpy.props import EnumProperty

from ..utils.localization import (
    DEFAULT_LANGUAGE,
    ENGLISH,
    GERMAN,
    normalize_language,
    set_active_language,
    tag_redraw,
    tr,
)


_LANGUAGE_ITEMS_CACHE = ()


def _language_items(_preferences, context):
    global _LANGUAGE_ITEMS_CACHE
    selected = normalize_language(
        getattr(_preferences, "language", None)
        if _preferences is not None
        else DEFAULT_LANGUAGE
    )
    _LANGUAGE_ITEMS_CACHE = (
        (
            ENGLISH,
            "English",
            tr("language.english.description", selected),
        ),
        (
            GERMAN,
            "German",
            tr("language.german.description", selected),
        ),
    )
    return _LANGUAGE_ITEMS_CACHE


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


class BLENDERTOOL_AddonPreferences(bpy.types.AddonPreferences):
    """Store presentation-only preferences in Blender's add-on configuration."""

    bl_idname = __package__.split(".", 1)[0]

    language: EnumProperty(
        name=tr("language.label", ENGLISH),
        description=tr("language.description", ENGLISH),
        items=(
            (
                ENGLISH,
                "English",
                tr("language.english.description", ENGLISH),
            ),
            (
                GERMAN,
                "German",
                tr("language.german.description", ENGLISH),
            ),
        ),
        default=DEFAULT_LANGUAGE,
        update=_language_updated,
    )

    def draw(self, _context):
        self.layout.prop(
            self,
            "language",
            text=tr("language.label", self.language),
        )


def refresh_localized_metadata(language):
    BLENDERTOOL_AddonPreferences.language = EnumProperty(
        name=tr("language.label", language),
        description=tr("language.description", language),
        items=_language_items,
        update=_language_updated,
    )


def register():
    bpy.utils.register_class(BLENDERTOOL_AddonPreferences)


def unregister():
    bpy.utils.unregister_class(BLENDERTOOL_AddonPreferences)
