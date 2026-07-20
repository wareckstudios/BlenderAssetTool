"""Blender 4.5 headless coverage for the generic asset framework."""

from pathlib import Path
import importlib
import sys
import tempfile
import uuid


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets import bootstrap_builtin_assets  # noqa: E402
from BlenderTool.assets.catalog import BUILTIN_ASSET_IDS  # noqa: E402
from BlenderTool.assets.metadata import (  # noqa: E402
    ASSET_ID_PROPERTY,
    ASSET_VARIANT_PROPERTY,
    CANONICAL_NAME_PROPERTY,
    COLLISION_ROLE_PROPERTY,
    COLLISION_ROLE_UCX,
    COMPONENT_ROLE_PROPERTY,
    EXPORT_ROLE_NONE,
    EXPORT_ROLE_PROPERTY,
    EXPORT_ROLE_VISIBLE,
    GENERATOR_VERSION_PROPERTY,
    INSTANCE_ID_PROPERTY,
    TEMPORARY_PROPERTY,
    apply_object_metadata,
)
from BlenderTool.assets.registry import (  # noqa: E402
    AssetRegistry,
    DuplicateAssetRegistrationError,
    UnknownAssetError,
    get_asset_registry,
)
from BlenderTool.export.export_config import UnrealExportConfig  # noqa: E402
from BlenderTool.export.export_preparation import (  # noqa: E402
    prepared_asset,
    temporary_collection_names,
)
from BlenderTool.generators.asset_generator_template import (  # noqa: E402
    TEMPLATE_ASSET_ID,
)
from BlenderTool.utils.collection_utils import (  # noqa: E402
    get_generated_instances,
    get_generated_objects,
    remove_generated_objects,
)


def _assert_registry_contract():
    registry = get_asset_registry()
    assert registry.ids() == BUILTIN_ASSET_IDS
    assert len(set(registry.ids())) == len(BUILTIN_ASSET_IDS)
    assert TEMPLATE_ASSET_ID not in registry

    for definition in registry.all():
        assert definition.display_name
        assert definition.category
        assert definition.parameters
        assert definition.variants
        assert definition.variant(definition.default_variant)
        assert definition.validation_rules
        assert definition.manifest_metadata
        assert definition.material_roles
        assert definition.material_profile_id
        assert definition.collision_strategy is not None
        assert definition.merge_strategy.supports_merged_export
        assert definition.export_behavior.asset_name.startswith("SM_")
        assert registry.variants(definition.asset_id) == definition.variants
        assert registry.supports(definition.asset_id, "generate")
        assert registry.supports(definition.asset_id, "unreal_fbx_export")
        assert registry.supports(definition.asset_id, "batch_generation")
        assert registry.supports(definition.asset_id, "lod")
        assert definition.batch_parameter_validator is not None
        batch_parameters = definition.validate_batch_parameters(
            {}, definition.default_variant
        )
        assert set(batch_parameters) == {
            parameter.name for parameter in definition.parameters
        }

    isolated = AssetRegistry()
    isolated.register(registry.all()[0])
    try:
        isolated.register(registry.all()[0])
    except DuplicateAssetRegistrationError as exc:
        assert "already registered" in str(exc)
    else:
        raise AssertionError("Duplicate asset registration was accepted.")

    try:
        registry.get("missing_asset")
    except UnknownAssetError as exc:
        assert "missing_asset" in str(exc)
    else:
        raise AssertionError("Unknown asset lookup was not controlled.")

    import BlenderTool.assets.builtin_assets as builtin_assets

    importlib.reload(builtin_assets)
    assert tuple(definition.asset_id for definition in bootstrap_builtin_assets()) == (
        BUILTIN_ASSET_IDS
    )
    assert get_asset_registry().ids() == BUILTIN_ASSET_IDS


def _assert_hierarchy_metadata(definition, root):
    instance_id = root[INSTANCE_ID_PROPERTY]
    uuid.UUID(instance_id)
    assert root[ASSET_ID_PROPERTY] == definition.asset_id
    assert root[ASSET_VARIANT_PROPERTY] == definition.default_variant
    assert root[COMPONENT_ROLE_PROPERTY] == "ROOT"
    assert root[EXPORT_ROLE_PROPERTY] == EXPORT_ROLE_NONE
    assert root[GENERATOR_VERSION_PROPERTY] == "0.15.0"
    assert not root[TEMPORARY_PROPERTY]
    assert root.children
    component_roles = set()
    for child in root.children:
        assert child[ASSET_ID_PROPERTY] == definition.asset_id
        assert child[ASSET_VARIANT_PROPERTY] == definition.default_variant
        assert child[INSTANCE_ID_PROPERTY] == instance_id
        assert child[GENERATOR_VERSION_PROPERTY] == "0.15.0"
        assert child[COMPONENT_ROLE_PROPERTY]
        component_roles.add(child[COMPONENT_ROLE_PROPERTY])
        if child.type == "MESH":
            assert child[EXPORT_ROLE_PROPERTY] == EXPORT_ROLE_VISIBLE
        assert child[COLLISION_ROLE_PROPERTY] == "NONE"
        assert not child[TEMPORARY_PROPERTY]
    assert len(component_roles) == len(root.children)


def _assert_export_metadata(context, definition):
    with tempfile.TemporaryDirectory(prefix="blendertool_framework_export_") as name:
        config = UnrealExportConfig(
            name,
            merge_components=True,
            apply_modifiers=True,
            generate_simple_collision=True,
            export_json_manifest=False,
            overwrite_existing_files=False,
        )
        with prepared_asset(context, definition.asset_id, config) as prepared:
            assert prepared.components
            assert prepared.collision_objects
            for component in prepared.components:
                assert component.component_role
                assert component.export_role == EXPORT_ROLE_VISIBLE
            for collision in prepared.collision_objects:
                assert collision[ASSET_ID_PROPERTY] == definition.asset_id
                assert collision[COLLISION_ROLE_PROPERTY] == COLLISION_ROLE_UCX
                assert collision[EXPORT_ROLE_PROPERTY] == EXPORT_ROLE_NONE
                assert collision[TEMPORARY_PROPERTY]
        assert not temporary_collection_names()


def _assert_lifecycle_contract(context):
    registry = get_asset_registry()
    roots = {}
    for definition in registry.all():
        property_group = getattr(
            context.scene.blender_tool,
            definition.ui.property_group_name,
        )
        for parameter in definition.parameters:
            actual = getattr(property_group, parameter.name)
            assert abs(float(actual) - float(parameter.default)) < 1e-5
        generator = definition.create_generator()
        assert generator.validate(context) is not None
        root = generator.generate(context)
        roots[definition.asset_id] = root
        _assert_hierarchy_metadata(definition, root)
        assert generator.get_components(root=root)
        assert generator.get_exportable_components(root=root)
        _assert_export_metadata(context, definition)

    instance_ids = {root[INSTANCE_ID_PROPERTY] for root in roots.values()}
    assert len(instance_ids) == len(roots)

    for definition in registry.all():
        generator = definition.create_generator()
        old_root = roots[definition.asset_id]
        instance_id = old_root[INSTANCE_ID_PROPERTY]
        other_pointers = {
            asset_id: {obj.as_pointer() for obj in get_generated_objects(asset_id)}
            for asset_id in BUILTIN_ASSET_IDS
            if asset_id != definition.asset_id
        }
        root, removed = generator.regenerate(context, instance_id=instance_id)
        assert removed > 0
        assert root[INSTANCE_ID_PROPERTY] == instance_id
        root, removed_again = generator.regenerate(context, instance_id=instance_id)
        assert removed_again > 0
        assert root[INSTANCE_ID_PROPERTY] == instance_id
        roots[definition.asset_id] = root
        for asset_id, pointers in other_pointers.items():
            assert {obj.as_pointer() for obj in get_generated_objects(asset_id)} == pointers

    classic = registry.get("classic_street_lamp")
    classic_generator = classic.create_generator()
    second_root = classic_generator.generate(context)
    first_root = roots[classic.asset_id]
    first_id = first_root[INSTANCE_ID_PROPERTY]
    second_id = second_root[INSTANCE_ID_PROPERTY]
    assert first_id != second_id
    assert len(get_generated_instances(classic.asset_id)) == 2
    second_pointers = {
        obj.as_pointer()
        for obj in get_generated_objects(classic.asset_id, second_id)
    }
    replacement, removed = classic_generator.regenerate(context, instance_id=first_id)
    assert removed > 0
    assert replacement[INSTANCE_ID_PROPERTY] == first_id
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(classic.asset_id, second_id)
    } == second_pointers
    context.view_layer.objects.active = replacement
    replacement.select_set(True)
    assert bpy.ops.blendertool.regenerate_classic_street_lamp() == {"FINISHED"}
    assert {
        obj.as_pointer()
        for obj in get_generated_objects(classic.asset_id, second_id)
    } == second_pointers
    assert classic_generator.delete(context, instance_id=first_id) > 0
    assert get_generated_objects(classic.asset_id, second_id)

    legacy_objects = list(get_generated_objects(classic.asset_id, second_id))
    for obj in legacy_objects:
        for key in (
            ASSET_ID_PROPERTY,
            ASSET_VARIANT_PROPERTY,
            INSTANCE_ID_PROPERTY,
            COMPONENT_ROLE_PROPERTY,
            GENERATOR_VERSION_PROPERTY,
            EXPORT_ROLE_PROPERTY,
            COLLISION_ROLE_PROPERTY,
            TEMPORARY_PROPERTY,
            CANONICAL_NAME_PROPERTY,
        ):
            if key in obj:
                del obj[key]
    migrated_root, migrated_count = classic_generator.regenerate(context)
    assert migrated_count == len(legacy_objects)
    second_id = migrated_root[INSTANCE_ID_PROPERTY]
    uuid.UUID(second_id)
    _assert_hierarchy_metadata(classic, migrated_root)

    temporary = bpy.data.objects.new("__BT_FrameworkTemporary", None)
    classic_generator.get_target_collection(context).objects.link(temporary)
    apply_object_metadata(
        temporary,
        asset_id=classic.asset_id,
        variant="default",
        instance_id=second_id,
        component_role="HELPER",
        export_role=EXPORT_ROLE_NONE,
        temporary=True,
    )
    assert classic_generator.cleanup_temporary_data(instance_id=second_id) == 1
    assert bpy.data.objects.get("__BT_FrameworkTemporary") is None

    rich_before = {
        obj.as_pointer() for obj in get_generated_objects("rich_street_lamp")
    }
    assert registry.get("bad_street_lamp").create_generator().delete(context) > 0
    assert {
        obj.as_pointer() for obj in get_generated_objects("rich_street_lamp")
    } == rich_before
    assert not get_generated_objects("bad_street_lamp")


def main():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    BlenderTool.register()
    try:
        _assert_registry_contract()
        _assert_lifecycle_contract(bpy.context)
        print("ASSET_REGISTRY_OK")
        print("ASSET_METADATA_OK")
        print("ASSET_LIFECYCLE_OK")
        print("BLENDERTOOL_ASSET_FRAMEWORK_TEST_OK")
    finally:
        remove_generated_objects()
        BlenderTool.unregister()
    assert len(get_asset_registry()) == 0


if __name__ == "__main__":
    main()
