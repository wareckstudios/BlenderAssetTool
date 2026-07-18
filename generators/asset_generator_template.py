"""Copyable reference skeleton for a new asset; intentionally not registered."""

from ..assets.model import (
    AssetDefinition,
    AssetUIMetadata,
    CollisionStrategy,
    ExportBehavior,
    MergeStrategy,
    ParameterDefinition,
    UIGroupDefinition,
    VariantDefinition,
)
from .base_generator import BaseGenerator
from ..version import ADDON_VERSION_STRING


TEMPLATE_ASSET_ID = "example_asset"


class ExampleAssetGenerator(BaseGenerator):
    """Replace this class with geometry code in the new asset module."""

    generator_id = TEMPLATE_ASSET_ID

    def build_asset(self, context):
        collection = self.get_target_collection(context)
        # Create one EMPTY root, link it to ``collection`` and tag every object
        # with ``self.tag_generated_object``. Assign a MaterialRole before the
        # shared lifecycle calls ``tag_asset_hierarchy`` and returns the root.
        raise NotImplementedError("Copy this template and implement geometry.")


def build_template_asset_definition(
    *,
    property_group_type,
    validator,
    collision_builder,
):
    """Return a complete example definition without mutating the registry."""
    return AssetDefinition(
        asset_id=TEMPLATE_ASSET_ID,
        display_name="Example Asset",
        category="Examples",
        generator_factory=ExampleAssetGenerator,
        variants=(
            VariantDefinition("default", "Standard"),
            VariantDefinition("wide", "Wide", "Wider silhouette variant."),
        ),
        supported_style_presets=(
            "GROUNDED_STYLIZED",
            "MORE_REALISTIC",
            "MORE_SIMPLIFIED",
        ),
        parameters=(
            ParameterDefinition(
                "width",
                "Breite",
                "Gesamtbreite des Beispiel-Assets in Metern",
                "FLOAT",
                1.0,
                minimum=0.1,
                maximum=10.0,
                step=0.01,
                unit="LENGTH",
                ui_group="dimensions",
            ),
        ),
        ui=AssetUIMetadata(
            selection_identifier="EXAMPLE_ASSET",
            property_group_name="example_asset",
            property_group_type=property_group_type,
            material_tuning_property_name="example_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(UIGroupDefinition("dimensions", "Maße (Meter)"),),
        ),
        material_roles=("METAL_PRIMARY", "WOOD_PRIMARY"),
        material_profile_id=TEMPLATE_ASSET_ID,
        collision_strategy=CollisionStrategy("simple_ucx", collision_builder),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_ExampleAsset", "ExampleAsset"),
        manifest_metadata={"asset_family": "example"},
        validation_rules=("Width is positive",),
        validator=validator,
        capabilities=frozenset(
            {
                "generate",
                "regenerate",
                "delete",
                "multiple_instances",
                "merge_components",
                "simple_collision",
                "unreal_fbx_export",
                "json_manifest",
            }
        ),
        generator_version=ADDON_VERSION_STRING,
    )


# Deliberately no ``ASSET_REGISTRY.register(...)`` call. The copy becomes
# active only after its definition is returned by the project's bootstrap.
