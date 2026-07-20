"""Headless coverage for BlenderTool's independent ENGLISH/GERMAN UI."""

import ast
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.metadata import (  # noqa: E402
    ASSET_ID_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    LOD_INDEX_PROPERTY,
)
from BlenderTool.export.export_config import (  # noqa: E402
    EXPORT_MODE_SELECTED,
    UnrealExportConfig,
    get_asset_export_spec,
)
from BlenderTool.export.export_preparation import prepared_asset  # noqa: E402
from BlenderTool.export.manifest_writer import build_manifest  # noqa: E402
from BlenderTool.generators.park_bench_generator import (  # noqa: E402
    PARK_BENCH_GENERATOR_ID,
)
from BlenderTool.materials.material_tuning import MATERIAL_TUNING_SPECS  # noqa: E402
from BlenderTool.operators.export_unreal_asset import (  # noqa: E402
    BLENDERTOOL_OT_export_selected_lamp_type,
)
from BlenderTool.properties.export_properties import _export_mode_items  # noqa: E402
from BlenderTool.properties.tool_properties import (  # noqa: E402
    PARK_BENCH_ASSET_TYPE,
    _registered_asset_type_items,
    _registered_asset_variant_items,
)
from BlenderTool.styles.style_config import STYLE_PARAMETER_NAMES  # noqa: E402
from BlenderTool.ui.main_panel import (  # noqa: E402
    BLENDERTOOL_PT_lamp_generator,
    BLENDERTOOL_PT_main_panel,
    BLENDERTOOL_PT_style_settings,
    BLENDERTOOL_PT_unreal_export,
)
from BlenderTool.ui.preferences import (  # noqa: E402
    BLENDERTOOL_AddonPreferences,
    BLENDERTOOL_OT_language_help,
    apply_language,
)
from BlenderTool.utils.collection_utils import get_generated_objects  # noqa: E402
from BlenderTool.utils.localization import (  # noqa: E402
    DEFAULT_LANGUAGE,
    ENGLISH,
    ENGLISH_TEXT,
    GERMAN,
    GERMAN_TEXT,
    TRANSLATION_KEYS,
    UI_TRANSLATION_CONTEXT,
    asset_label_key,
    translate_from_catalogs,
    tr,
    group_key,
    property_key,
    variant_key,
)


class _RecordingLayout:
    """Minimal UILayout double that records text and translation controls."""

    def __init__(self, calls=None):
        self.calls = calls if calls is not None else []

    def _child(self):
        return _RecordingLayout(self.calls)

    def row(self, **_kwargs):
        return self._child()

    def column(self, **_kwargs):
        return self._child()

    def box(self):
        return self._child()

    def label(self, **kwargs):
        self.calls.append(("label", kwargs))

    def prop(self, *_args, **kwargs):
        self.calls.append(("prop", kwargs))

    def operator(self, *_args, **kwargs):
        self.calls.append(("operator", kwargs))
        return SimpleNamespace()


def _draw_calls(panel, context):
    layout = _RecordingLayout()
    panel.draw(SimpleNamespace(layout=layout), context)
    return tuple(layout.calls)


def _draw_preferences_calls(language):
    layout = _RecordingLayout()
    preferences = SimpleNamespace(layout=layout, language=language)
    BLENDERTOOL_AddonPreferences.draw(preferences, bpy.context)
    return tuple(layout.calls)


def _call_texts(calls):
    return tuple(kwargs.get("text") for _kind, kwargs in calls)


def _assert_translation_disabled(calls):
    assert calls
    for kind, kwargs in calls:
        assert "text" in kwargs, (kind, kwargs)
        assert kwargs.get("translate") is False, (kind, kwargs)


def _settings_snapshot(settings):
    return {
        "asset_type": settings.lamp_asset_type,
        "variant": settings.asset_variant,
        "preset": settings.style.preset,
        "detail_level": float(settings.style.detail_level),
        "bench_width": float(settings.park_bench.total_width),
        "material_brightness": float(
            settings.park_bench_material_tuning.wood_brightness
        ),
        "export_directory": settings.unreal_export.export_directory,
        "export_mode": settings.unreal_export.export_mode,
        "merge_components": bool(settings.unreal_export.merge_components),
        "export_manifest": bool(settings.unreal_export.export_json_manifest),
        "lod_enabled": bool(settings.lod.enabled),
        "lod_profile": settings.lod.profile,
        "lod1_enabled": bool(settings.lod.lod1_enabled),
        "lod2_enabled": bool(settings.lod.lod2_enabled),
        "lod3_enabled": bool(settings.lod.lod3_enabled),
        "lod1_strategy": settings.lod.lod1_strategy,
    }


def _technical_snapshot(context, export_directory):
    objects = tuple(get_generated_objects(PARK_BENCH_GENERATOR_ID))
    object_state = tuple(
        sorted(
            (
                obj.name,
                obj.get(ASSET_ID_PROPERTY),
                obj.get(COMPONENT_ROLE_PROPERTY),
                int(obj.get(LOD_INDEX_PROPERTY, 0)),
                tuple(
                    material.name
                    for material in getattr(obj.data, "materials", ())
                    if material is not None
                ),
            )
            for obj in objects
        )
    )
    spec = get_asset_export_spec(PARK_BENCH_GENERATOR_ID)
    config = UnrealExportConfig(
        export_directory=str(export_directory),
        export_mode=EXPORT_MODE_SELECTED,
        merge_components=True,
        apply_modifiers=True,
        generate_simple_collision=True,
        export_json_manifest=True,
        overwrite_existing_files=True,
        export_lods=False,
    )
    with prepared_asset(context, PARK_BENCH_GENERATOR_ID, config) as prepared:
        manifest = build_manifest(context, prepared, config)
    definition = BlenderTool.assets.registry.get_asset_registry().get(
        PARK_BENCH_GENERATOR_ID
    )
    return {
        "asset_id": definition.asset_id,
        "selection_identifier": definition.ui.selection_identifier,
        "variant_ids": tuple(variant.identifier for variant in definition.variants),
        "parameter_ids": tuple(parameter.name for parameter in definition.parameters),
        "material_roles": definition.material_roles,
        "fbx_filename": spec.fbx_filename,
        "manifest_filename": spec.manifest_filename,
        "objects": object_state,
        "manifest_keys": tuple(sorted(manifest)),
        "manifest_asset_id": manifest["asset_id"],
        "manifest_components": tuple(
            entry["name"] for entry in manifest["components"]
        ),
    }


def _test_catalogs_and_generic_export_terms():
    assert DEFAULT_LANGUAGE == ENGLISH
    assert TRANSLATION_KEYS == frozenset(ENGLISH_TEXT)
    assert set(ENGLISH_TEXT) == set(GERMAN_TEXT)
    assert all(ENGLISH_TEXT[key] for key in TRANSLATION_KEYS)
    assert all(GERMAN_TEXT[key] for key in TRANSLATION_KEYS)
    assert tr("field.selected_asset", ENGLISH) == "Selected Asset"
    assert tr("field.selected_asset", GERMAN) == "Ausgewähltes Asset"
    assert tr("language.label", ENGLISH) == "Language"
    assert tr("language.label", GERMAN) == "Sprache"
    assert tr("language.english.label", ENGLISH) == "English"
    assert tr("language.english.label", GERMAN) == "English"
    assert tr("language.german.label", ENGLISH) == "Deutsch"
    assert tr("language.german.label", GERMAN) == "Deutsch"
    assert tr("section.tools", ENGLISH) == "Tools"
    assert tr("section.tools", GERMAN) == "Werkzeuge"
    assert tr("section.edges", ENGLISH) == "Edges"
    assert tr("section.edges", GERMAN) == "Kanten"
    assert tr("unknown.translation.key", GERMAN) == "unknown.translation.key"
    custom_catalogs = {
        ENGLISH: {"fallback.probe": "English fallback"},
        GERMAN: {},
    }
    assert (
        translate_from_catalogs("fallback.probe", GERMAN, custom_catalogs)
        == "English fallback"
    )

    generic_sources = (
        PROJECT_ROOT / "properties" / "export_properties.py",
        PROJECT_ROOT / "operators" / "export_unreal_asset.py",
        PROJECT_ROOT / "ui" / "main_panel.py",
    )
    forbidden = (
        "Selected Lamp Type",
        "Selected Lamp",
        "All Lamp Types",
        "Lamp Type",
        "Lamp Generator",
    )
    for source in generic_sources:
        text = source.read_text(encoding="utf-8")
        for phrase in forbidden:
            assert phrase not in text, (source, phrase)

    literal_key_pattern = re.compile(r"\btr\(\s*[\"']([^\"']+)[\"']")
    used_literal_keys = set()
    for directory in ("ui", "operators", "properties"):
        for source in (PROJECT_ROOT / directory).glob("*.py"):
            used_literal_keys.update(
                literal_key_pattern.findall(source.read_text(encoding="utf-8"))
            )
    assert used_literal_keys.issubset(TRANSLATION_KEYS), sorted(
        used_literal_keys - TRANSLATION_KEYS
    )


def _test_ui_layout_translation_audit():
    """Every explicit add-on UI string must bypass Blender's global catalog."""
    guarded_methods = {"label", "operator", "prop"}
    for source in (PROJECT_ROOT / "ui").glob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr not in guarded_methods:
                continue
            text_keyword = next(
                (keyword for keyword in node.keywords if keyword.arg == "text"),
                None,
            )
            assert text_keyword is not None, (source, node.lineno, node.func.attr)
            translate_keyword = next(
                (keyword for keyword in node.keywords if keyword.arg == "translate"),
                None,
            )
            assert translate_keyword is not None, (source, node.lineno, node.func.attr)
            assert isinstance(translate_keyword.value, ast.Constant), (
                source,
                node.lineno,
                node.func.attr,
            )
            assert translate_keyword.value.value is False, (
                source,
                node.lineno,
                node.func.attr,
            )

    for source in (PROJECT_ROOT / "ui").glob("*.py"):
        assert "prop_tabs_enum" not in source.read_text(encoding="utf-8")

    report_count = 0
    for source in (PROJECT_ROOT / "operators").glob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
        for node in ast.walk(tree):
            if (
                not isinstance(node, ast.Call)
                or not isinstance(node.func, ast.Attribute)
                or node.func.attr != "report"
            ):
                continue
            report_count += 1
            assert len(node.args) >= 2, (source, node.lineno)
            message = node.args[1]
            assert any(
                isinstance(child, ast.Call)
                and isinstance(child.func, ast.Name)
                and child.func.id == "tr"
                for child in ast.walk(message)
            ), (source, node.lineno)
    assert report_count > 0


def _assert_visible_rna_contexts(settings):
    property_groups = [
        settings,
        settings.style,
        settings.unreal_export,
        settings.lod,
    ]
    registry = BlenderTool.assets.registry.get_asset_registry()
    for definition in registry.all():
        property_groups.append(getattr(settings, definition.ui.property_group_name))
        property_groups.append(
            getattr(settings, definition.ui.material_tuning_property_name)
        )

    seen = set()
    for properties in property_groups:
        rna = properties.bl_rna
        if rna.identifier in seen:
            continue
        seen.add(rna.identifier)
        for prop in rna.properties:
            if (
                prop.identifier == "rna_type"
                or prop.is_hidden
                or not prop.is_runtime
                or prop.type == "POINTER"
            ):
                continue
            assert prop.translation_context == UI_TRANSLATION_CONTEXT, (
                rna.identifier,
                prop.identifier,
                prop.translation_context,
            )


def _assert_localized_rna_metadata(settings, language):
    assert settings.bl_rna.properties["lamp_asset_type"].name == tr(
        "field.asset_type",
        language,
    )
    assert settings.bl_rna.properties["asset_variant"].name == tr(
        "field.asset_variant",
        language,
    )
    for name in STYLE_PARAMETER_NAMES:
        prop = settings.style.bl_rna.properties[name]
        assert prop.name == tr(f"style.{name}.label", language)
        assert prop.description == tr(f"style.{name}.description", language)
    for name in MATERIAL_TUNING_SPECS:
        prop = settings.park_bench_material_tuning.bl_rna.properties[name]
        assert prop.name == tr(f"material.{name}.label", language)
        assert prop.description == tr(f"material.{name}.description", language)

    export_keys = {
        "export_directory": "export.directory",
        "export_mode": "export.mode",
        "merge_components": "export.merge",
        "apply_modifiers": "export.modifiers",
        "generate_simple_collision": "export.collision",
        "export_json_manifest": "export.manifest",
        "overwrite_existing_files": "export.overwrite",
        "export_lods": "export.lods",
    }
    for name, key in export_keys.items():
        prop = settings.unreal_export.bl_rna.properties[name]
        assert prop.name == tr(f"{key}.label", language)
        assert prop.description == tr(f"{key}.description", language)

    registry = BlenderTool.assets.registry.get_asset_registry()
    for definition in registry.all():
        properties = getattr(settings, definition.ui.property_group_name)
        for parameter in definition.parameters:
            prop = properties.bl_rna.properties[parameter.name]
            assert prop.name == tr(
                property_key(definition.asset_id, parameter.name),
                language,
            )
            assert prop.description == tr(
                property_key(definition.asset_id, parameter.name, "description"),
                language,
            )


def _assert_language_combination(settings, blender_language, addon_language):
    view = bpy.context.preferences.view
    view.language = blender_language
    view.use_translate_interface = True
    view.use_translate_tooltips = True
    apply_language(addon_language)

    expected = {
        ENGLISH: ("Language", "Tools", "Edges"),
        GERMAN: ("Sprache", "Werkzeuge", "Kanten"),
    }[addon_language]
    forbidden = {
        ENGLISH: ("Sprache", "Werkzeuge", "Kanten"),
        GERMAN: ("Language", "Tools", "Edges"),
    }[addon_language]

    preference_calls = _draw_preferences_calls(addon_language)
    main_calls = _draw_calls(BLENDERTOOL_PT_main_panel, bpy.context)
    style_calls = _draw_calls(BLENDERTOOL_PT_style_settings, bpy.context)
    _assert_translation_disabled(preference_calls)
    _assert_translation_disabled(main_calls)
    _assert_translation_disabled(style_calls)
    visible_texts = (
        _call_texts(preference_calls)
        + _call_texts(main_calls)
        + _call_texts(style_calls)
    )
    for text in expected:
        assert text in visible_texts, (blender_language, addon_language, text)
    for text in forbidden:
        assert text not in visible_texts, (blender_language, addon_language, text)

    translation = bpy.app.translations.pgettext_iface
    if blender_language == "de_DE" and addon_language == ENGLISH:
        assert translation("Language") == "Sprache"
        assert translation("Tools") == "Werkzeuge"
        assert translation("Edges") == "Kanten"
    for text in expected:
        assert translation(text, UI_TRANSLATION_CONTEXT) == text

    language_rna = BLENDERTOOL_AddonPreferences.bl_rna.properties["language"]
    assert language_rna.translation_context == UI_TRANSLATION_CONTEXT
    assert translation(language_rna.name, language_rna.translation_context) == (
        language_rna.name
    )
    assert settings.bl_rna.properties["lamp_asset_type"].translation_context == (
        UI_TRANSLATION_CONTEXT
    )
    assert BLENDERTOOL_OT_language_help.bl_translation_context == (
        UI_TRANSLATION_CONTEXT
    )
    assert BLENDERTOOL_OT_language_help.bl_label == expected[0]
    assert BLENDERTOOL_OT_language_help.bl_description == tr(
        "language.description",
        addon_language,
    )
    assert (
        bpy.app.translations.pgettext_tip(
            BLENDERTOOL_OT_language_help.bl_description,
            BLENDERTOOL_OT_language_help.bl_translation_context,
        )
        == BLENDERTOOL_OT_language_help.bl_description
    )

    for panel in BlenderTool.ui._CLASSES:
        assert panel.bl_translation_context == UI_TRANSLATION_CONTEXT
        assert translation(panel.bl_label, panel.bl_translation_context) == panel.bl_label
    for operator in BlenderTool.operators._CLASSES:
        assert operator.bl_translation_context == UI_TRANSLATION_CONTEXT
        assert (
            translation(operator.bl_label, operator.bl_translation_context)
            == operator.bl_label
        )

    _assert_visible_rna_contexts(settings)
    _assert_localized_rna_metadata(settings, addon_language)

    export_items = _export_mode_items(settings.unreal_export, bpy.context)
    assert export_items[0][1] == tr("export.mode.selected.label", addon_language)
    asset_items = _registered_asset_type_items(settings, bpy.context)
    registry = BlenderTool.assets.registry.get_asset_registry()
    assert tuple(item[0] for item in asset_items) == tuple(
        definition.ui.selection_identifier for definition in registry.all()
    )
    assert tuple(item[1] for item in asset_items) == tuple(
        tr(asset_label_key(definition.asset_id), addon_language)
        for definition in registry.all()
    )


def _test_live_switch_and_data_independence():
    BlenderTool.register()
    view = bpy.context.preferences.view
    original_view_language = view.language
    original_translate_interface = view.use_translate_interface
    original_translate_tooltips = view.use_translate_tooltips
    try:
        settings = bpy.context.scene.blender_tool
        assert (
            BLENDERTOOL_AddonPreferences.bl_rna.properties["language"].default
            == ENGLISH
        )
        assert not hasattr(settings, "language")

        settings.lamp_asset_type = PARK_BENCH_ASSET_TYPE
        settings.asset_variant = "backless"
        settings.style.detail_level = 0.73
        settings.park_bench.total_width = 2.10
        settings.park_bench_material_tuning.wood_brightness = 1.12
        settings.unreal_export.export_directory = str(
            Path(tempfile.gettempdir()) / "blendertool_localization_export"
        )
        settings.unreal_export.export_mode = EXPORT_MODE_SELECTED
        settings.unreal_export.merge_components = True
        settings.unreal_export.export_json_manifest = True
        settings.lod.enabled = True
        settings.lod.profile = "balanced"
        settings.lod.lod1_enabled = True
        settings.lod.lod2_enabled = False
        settings.lod.lod3_enabled = False

        assert bpy.ops.blendertool.generate_registered_asset(
            asset_id=PARK_BENCH_GENERATOR_ID
        ) == {"FINISHED"}
        assert bpy.ops.blendertool.generate_lods() == {"FINISHED"}

        registry = BlenderTool.assets.registry.get_asset_registry()
        for definition in registry.all():
            assert asset_label_key(definition.asset_id) in TRANSLATION_KEYS
            for parameter in definition.parameters:
                assert property_key(definition.asset_id, parameter.name) in TRANSLATION_KEYS
                assert property_key(
                    definition.asset_id,
                    parameter.name,
                    "description",
                ) in TRANSLATION_KEYS
            for group in definition.ui.parameter_groups:
                assert group_key(definition.asset_id, group.identifier) in TRANSLATION_KEYS
            for variant in definition.variants:
                if variant.identifier == "default":
                    continue
                assert variant_key(definition.asset_id, variant.identifier) in TRANSLATION_KEYS
                assert variant_key(
                    definition.asset_id,
                    variant.identifier,
                    "description",
                ) in TRANSLATION_KEYS

        with tempfile.TemporaryDirectory(prefix="blendertool_localization_") as name:
            before_settings = _settings_snapshot(settings)
            before_technical = _technical_snapshot(bpy.context, Path(name))

            for blender_language, addon_language in (
                ("en_US", ENGLISH),
                ("de_DE", ENGLISH),
                ("en_US", GERMAN),
                ("de_DE", GERMAN),
            ):
                _assert_language_combination(
                    settings,
                    blender_language,
                    addon_language,
                )
                assert _settings_snapshot(settings) == before_settings
            assert _technical_snapshot(bpy.context, Path(name)) == before_technical

            apply_language(GERMAN)
            assert _settings_snapshot(settings) == before_settings
            assert _technical_snapshot(bpy.context, Path(name)) == before_technical
            assert BLENDERTOOL_PT_lamp_generator.bl_label == "Asset-Generator"
            assert BLENDERTOOL_PT_unreal_export.bl_label == "Unreal-Export"
            assert (
                BLENDERTOOL_OT_export_selected_lamp_type.bl_label
                == "Ausgewähltes Asset exportieren"
            )
            assert (
                settings.bl_rna.properties["lamp_asset_type"].name
                == "Asset-Typ"
            )
            assert (
                settings.park_bench.bl_rna.properties["total_width"].name
                == "Gesamtbreite"
            )
            assert "Gesamtbreite" in (
                settings.park_bench.bl_rna.properties["total_width"].description
                + settings.park_bench.bl_rna.properties["total_width"].name
            )
            export_items = _export_mode_items(settings.unreal_export, bpy.context)
            assert export_items[0][0] == EXPORT_MODE_SELECTED
            assert export_items[0][1] == "Ausgewähltes Asset"
            asset_items = _registered_asset_type_items(settings, bpy.context)
            assert [item[0] for item in asset_items] == [
                "CLASSIC_STREET_LAMP",
                "BAD_STREET_LAMP",
                "RICH_STREET_LAMP",
                "PARK_BENCH",
                "PUBLIC_TRASH_CAN",
                "ROAD_STRAIGHT",
                "ROAD_CURVE",
                "ROAD_INTERSECTION",
            ]
            assert asset_items[3][1] == "Parkbank"
            variant_items = _registered_asset_variant_items(settings, bpy.context)
            assert variant_items[0][1] == "Bank mit Lattenlehne"
            assert "Parkbank" in variant_items[0][2]

            apply_language(ENGLISH)
            assert _settings_snapshot(settings) == before_settings
            assert _technical_snapshot(bpy.context, Path(name)) == before_technical
            assert BLENDERTOOL_PT_lamp_generator.bl_label == "Asset Generator"
            assert (
                settings.bl_rna.properties["lamp_asset_type"].name
                == "Asset Type"
            )
            assert (
                settings.park_bench.bl_rna.properties["total_width"].name
                == "Total Width"
            )
            export_items = _export_mode_items(settings.unreal_export, bpy.context)
            assert export_items[0][1] == "Selected Asset"
            asset_items = _registered_asset_type_items(settings, bpy.context)
            assert asset_items[3][1] == "Park Bench"
            variant_items = _registered_asset_variant_items(settings, bpy.context)
            assert variant_items[0][1] == "Slatted Back Bench"
    finally:
        view.language = original_view_language
        view.use_translate_interface = original_translate_interface
        view.use_translate_tooltips = original_translate_tooltips
        BlenderTool.unregister()
    assert not hasattr(bpy.types.Scene, "blender_tool")


def main():
    _test_catalogs_and_generic_export_terms()
    _test_ui_layout_translation_audit()
    _test_live_switch_and_data_independence()
    print("LOCALIZATION_DEFAULT_ENGLISH_OK")
    print("LOCALIZATION_CATALOG_COMPLETE_OK")
    print("LOCALIZATION_FALLBACK_OK")
    print("LOCALIZATION_LIVE_SWITCH_OK")
    print("LOCALIZATION_GLOBAL_LANGUAGE_INDEPENDENCE_OK")
    print("LOCALIZATION_UI_LAYOUT_TRANSLATION_GUARD_OK")
    print("LOCALIZATION_RNA_TRANSLATION_CONTEXT_OK")
    print("LOCALIZATION_TECHNICAL_DATA_INDEPENDENT_OK")
    print("GENERIC_EXPORT_TERMINOLOGY_OK")
    print("BLENDERTOOL_LOCALIZATION_TEST_OK")


if __name__ == "__main__":
    main()
