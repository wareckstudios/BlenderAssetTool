"""Headless coverage for BlenderTool's independent ENGLISH/GERMAN UI."""

from pathlib import Path
import re
import sys
import tempfile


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
from BlenderTool.operators.export_unreal_asset import (  # noqa: E402
    BLENDERTOOL_OT_export_selected_lamp_type,
)
from BlenderTool.properties.export_properties import _export_mode_items  # noqa: E402
from BlenderTool.properties.tool_properties import (  # noqa: E402
    PARK_BENCH_ASSET_TYPE,
    _registered_asset_type_items,
    _registered_asset_variant_items,
)
from BlenderTool.ui.main_panel import (  # noqa: E402
    BLENDERTOOL_PT_lamp_generator,
    BLENDERTOOL_PT_unreal_export,
)
from BlenderTool.ui.preferences import (  # noqa: E402
    BLENDERTOOL_AddonPreferences,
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
    translate_from_catalogs,
    tr,
    group_key,
    property_key,
    variant_key,
)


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


def _test_live_switch_and_data_independence():
    BlenderTool.register()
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
            variant_items = _registered_asset_variant_items(settings, bpy.context)
            assert variant_items[0][1] == "Slatted Back Bench"
    finally:
        BlenderTool.unregister()
    assert not hasattr(bpy.types.Scene, "blender_tool")


def main():
    _test_catalogs_and_generic_export_terms()
    _test_live_switch_and_data_independence()
    print("LOCALIZATION_DEFAULT_ENGLISH_OK")
    print("LOCALIZATION_CATALOG_COMPLETE_OK")
    print("LOCALIZATION_FALLBACK_OK")
    print("LOCALIZATION_LIVE_SWITCH_OK")
    print("LOCALIZATION_TECHNICAL_DATA_INDEPENDENT_OK")
    print("GENERIC_EXPORT_TERMINOLOGY_OK")
    print("BLENDERTOOL_LOCALIZATION_TEST_OK")


if __name__ == "__main__":
    main()
