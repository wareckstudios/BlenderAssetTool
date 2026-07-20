"""Bootstrap registrations for BlenderTool's shipped asset definitions."""

from ..export.collision_generation import (
    classic_street_lamp_collision,
    bad_street_lamp_collision,
    rich_street_lamp_collision,
)
from ..generators.bad_street_lamp_generator import BadStreetLampGenerator
from ..generators.classic_street_lamp_generator import ClassicStreetLampGenerator
from ..generators.rich_street_lamp_generator import RichStreetLampGenerator
from ..materials.material_roles import MaterialRole
from ..properties.bad_street_lamp_properties import (
    BAD_STREET_LAMP_DIMENSION_SPECS,
    BadStreetLampDimensions,
    BlenderToolBadStreetLampProperties,
    get_bad_street_lamp_dimensions,
)
from ..properties.classic_street_lamp_properties import (
    CLASSIC_STREET_LAMP_DIMENSION_SPECS,
    ClassicStreetLampDimensions,
    BlenderToolClassicStreetLampProperties,
    get_classic_street_lamp_dimensions,
)
from ..properties.rich_street_lamp_properties import (
    RICH_STREET_LAMP_DIMENSION_SPECS,
    RichStreetLampDimensions,
    BlenderToolRichStreetLampProperties,
    get_rich_street_lamp_dimensions,
)
from ..styles.style_config import STYLE_PRESETS
from ..version import ADDON_VERSION_STRING
from .catalog import (
    BAD_STREET_LAMP_ID,
    CLASSIC_STREET_LAMP_ID,
    RICH_STREET_LAMP_ID,
)
from .model import (
    AssetDefinition,
    AssetUIMetadata,
    CollisionStrategy,
    ExportBehavior,
    MergeStrategy,
    ParameterDefinition,
    UIGroupDefinition,
    VariantDefinition,
)
from .park_bench import build_park_bench_definition
from .public_trash_can import build_public_trash_can_definition
from .road_straight import build_road_straight_definition
from .road_curve import build_road_curve_definition
from .road_intersection import build_road_intersection_definition


_COMMON_CAPABILITIES = frozenset(
    {
        "generate",
        "regenerate",
        "delete",
        "multiple_instances",
        "style_presets",
        "material_tuning",
        "component_export",
        "merge_components",
        "simple_collision",
        "unreal_fbx_export",
        "json_manifest",
        "batch_generation",
        "lod",
    }
)
_DEFAULT_VARIANT = (VariantDefinition("default", "Standard"),)
_STYLE_PRESET_IDS = tuple(STYLE_PRESETS)
_DIMENSION_GROUP = (UIGroupDefinition("dimensions", "Maße (Meter)"),)


def _parameters(legacy_specs):
    """Adapt the proven static Blender properties into generic UI metadata."""
    return tuple(
        ParameterDefinition(
            name=name,
            label=spec.label,
            description=spec.description,
            data_type="INTEGER" if spec.is_integer else "FLOAT",
            default=int(spec.default) if spec.is_integer else float(spec.default),
            minimum=int(spec.minimum) if spec.is_integer else float(spec.minimum),
            maximum=int(spec.maximum) if spec.is_integer else float(spec.maximum),
            step=1 if spec.is_integer else 0.01,
            unit="COUNT" if spec.is_integer else "LENGTH",
            ui_group="dimensions",
            regenerate_relevant=True,
        )
        for name, spec in legacy_specs.items()
    )


def _ui(
    selection_identifier,
    property_group_name,
    property_group_type,
    tuning_name,
    generate_operator,
    regenerate_operator,
):
    return AssetUIMetadata(
        selection_identifier=selection_identifier,
        property_group_name=property_group_name,
        property_group_type=property_group_type,
        material_tuning_property_name=tuning_name,
        generate_operator=generate_operator,
        regenerate_operator=regenerate_operator,
        parameter_groups=_DIMENSION_GROUP,
    )


def _definition(
    *,
    asset_id,
    display_name,
    generator_factory,
    parameters,
    ui,
    material_roles,
    collision_builder,
    asset_name,
    folder_name,
    validator,
    design_family,
    batch_snapshot_type,
):
    return AssetDefinition(
        asset_id=asset_id,
        display_name=display_name,
        category="Street Lighting",
        generator_factory=generator_factory,
        variants=_DEFAULT_VARIANT,
        supported_style_presets=_STYLE_PRESET_IDS,
        parameters=parameters,
        ui=ui,
        material_roles=tuple(role.value for role in material_roles),
        material_profile_id=asset_id,
        collision_strategy=CollisionStrategy(
            "simple_ucx",
            collision_builder,
            "Few closed convex UCX primitives for Unreal Engine.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior(asset_name, folder_name),
        manifest_metadata={
            "asset_family": "street_lamp",
            "design_family": design_family,
            "source_units": "meters",
        },
        validation_rules=(
            "Static numeric ranges from the asset parameter definitions",
            "Asset-specific cross-parameter dimension constraints",
            "At least one visible role-tagged mesh component",
            "Identity component transforms below a single asset root",
        ),
        validator=validator,
        batch_parameter_validator=lambda values, _variant: batch_snapshot_type(
            **values
        ),
        capabilities=_COMMON_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
    )


def build_builtin_asset_definitions():
    """Build fresh immutable definitions for atomic registry bootstrap."""
    return (
        _definition(
            asset_id=CLASSIC_STREET_LAMP_ID,
            display_name="Classic Street Lamp",
            generator_factory=ClassicStreetLampGenerator,
            parameters=_parameters(CLASSIC_STREET_LAMP_DIMENSION_SPECS),
            ui=_ui(
                "CLASSIC_STREET_LAMP",
                "classic_street_lamp",
                BlenderToolClassicStreetLampProperties,
                "classic_material_tuning",
                "blendertool.generate_classic_street_lamp",
                "blendertool.regenerate_classic_street_lamp",
            ),
            material_roles=(
                MaterialRole.METAL_PRIMARY,
                MaterialRole.METAL_DECORATIVE,
                MaterialRole.LIGHT_SOURCE,
            ),
            collision_builder=classic_street_lamp_collision,
            asset_name="SM_ClassicStreetLamp",
            folder_name="ClassicStreetLamp",
            validator=get_classic_street_lamp_dimensions,
            design_family="classic",
            batch_snapshot_type=ClassicStreetLampDimensions,
        ),
        _definition(
            asset_id=BAD_STREET_LAMP_ID,
            display_name="Bad Street Lamp",
            generator_factory=BadStreetLampGenerator,
            parameters=_parameters(BAD_STREET_LAMP_DIMENSION_SPECS),
            ui=_ui(
                "BAD_STREET_LAMP",
                "bad_street_lamp",
                BlenderToolBadStreetLampProperties,
                "bad_material_tuning",
                "blendertool.generate_bad_street_lamp",
                "blendertool.regenerate_bad_street_lamp",
            ),
            material_roles=(
                MaterialRole.METAL_PRIMARY,
                MaterialRole.METAL_DECORATIVE,
                MaterialRole.GLASS,
            ),
            collision_builder=bad_street_lamp_collision,
            asset_name="SM_BadStreetLamp",
            folder_name="BadStreetLamp",
            validator=get_bad_street_lamp_dimensions,
            design_family="utilitarian_curved",
            batch_snapshot_type=BadStreetLampDimensions,
        ),
        _definition(
            asset_id=RICH_STREET_LAMP_ID,
            display_name="Rich Street Lamp",
            generator_factory=RichStreetLampGenerator,
            parameters=_parameters(RICH_STREET_LAMP_DIMENSION_SPECS),
            ui=_ui(
                "RICH_STREET_LAMP",
                "rich_street_lamp",
                BlenderToolRichStreetLampProperties,
                "rich_material_tuning",
                "blendertool.generate_rich_street_lamp",
                "blendertool.regenerate_rich_street_lamp",
            ),
            material_roles=(
                MaterialRole.METAL_PRIMARY,
                MaterialRole.METAL_DECORATIVE,
                MaterialRole.GLASS,
                MaterialRole.LIGHT_SOURCE,
            ),
            collision_builder=rich_street_lamp_collision,
            asset_name="SM_RichStreetLamp",
            folder_name="RichStreetLamp",
            validator=get_rich_street_lamp_dimensions,
            design_family="decorative_hanging",
            batch_snapshot_type=RichStreetLampDimensions,
        ),
        build_park_bench_definition(),
        build_public_trash_can_definition(),
        build_road_straight_definition(),
        build_road_curve_definition(),
        build_road_intersection_definition(),
    )
