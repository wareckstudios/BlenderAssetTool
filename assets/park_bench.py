"""Local registration record for the Park Bench asset family."""

from ..generators.park_bench_generator import (
    PARK_BENCH_GENERATOR_ID,
    ParkBenchGenerator,
    park_bench_collision,
)
from ..materials.material_roles import MaterialRole
from ..properties.park_bench_properties import (
    BACKLESS_DEPTH,
    BACKLESS_VARIANT,
    BACKREST_HEIGHT,
    PARK_BENCH_PARAMETER_SPECS,
    ParkBenchParameters,
    SLATTED_BACK_DEPTH,
    SLATTED_BACK_VARIANT,
    BlenderToolParkBenchProperties,
    get_park_bench_parameters,
)
from ..styles.style_config import STYLE_PRESETS
from ..version import ADDON_VERSION_STRING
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


PARK_BENCH_CAPABILITIES = frozenset(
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


def _parameter_definitions():
    return tuple(
        ParameterDefinition(
            name=name,
            label=spec.label,
            description=spec.description,
            data_type=spec.data_type,
            default=spec.default,
            minimum=spec.minimum,
            maximum=spec.maximum,
            step=(
                1
                if spec.data_type == "INTEGER"
                else 0.01 if spec.data_type == "FLOAT" else None
            ),
            unit=spec.unit,
            ui_group=spec.ui_group,
            regenerate_relevant=True,
            visible_in_variants=spec.visible_in_variants,
        )
        for name, spec in PARK_BENCH_PARAMETER_SPECS.items()
    )


def build_park_bench_definition():
    """Build a fresh immutable park-bench definition for registry bootstrap."""
    return AssetDefinition(
        asset_id=PARK_BENCH_GENERATOR_ID,
        display_name="Park Bench",
        category="Street Furniture",
        generator_factory=ParkBenchGenerator,
        variants=(
            VariantDefinition(
                SLATTED_BACK_VARIANT,
                "Slatted Back Bench",
                "Classic slatted seat and angled slatted backrest.",
            ),
            VariantDefinition(
                BACKLESS_VARIANT,
                "Backless Bench",
                "Reduced slatted seat without backrest or armrests.",
            ),
        ),
        supported_style_presets=tuple(STYLE_PRESETS),
        parameters=_parameter_definitions(),
        ui=AssetUIMetadata(
            selection_identifier="PARK_BENCH",
            property_group_name="park_bench",
            property_group_type=BlenderToolParkBenchProperties,
            material_tuning_property_name="park_bench_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(
                UIGroupDefinition("dimensions", "Maße (Meter)"),
                UIGroupDefinition("slats", "Latten"),
                UIGroupDefinition("supports", "Träger und Rücken"),
                UIGroupDefinition("details", "Optionale Details"),
            ),
            icon="OUTLINER_OB_MESH",
        ),
        material_roles=(
            MaterialRole.WOOD.value,
            MaterialRole.PAINTED_METAL.value,
            MaterialRole.FASTENER.value,
        ),
        material_profile_id=PARK_BENCH_GENERATOR_ID,
        collision_strategy=CollisionStrategy(
            "simple_ucx",
            park_bench_collision,
            "Role-driven seat, support and optional backrest boxes.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_ParkBench", "ParkBench"),
        manifest_metadata={
            "asset_family": "park_bench",
            "design_family": "slatted_street_furniture",
            "source_units": "meters",
            "default_dimensions_m": {
                SLATTED_BACK_VARIANT: {
                    "width": 1.80,
                    "depth": SLATTED_BACK_DEPTH,
                    "height": 0.45 + BACKREST_HEIGHT,
                },
                BACKLESS_VARIANT: {
                    "width": 1.80,
                    "depth": BACKLESS_DEPTH,
                    "height": 0.45,
                },
            },
            "pivot_contract": "bottom_center_ground_level",
        },
        validation_rules=(
            "Seat slats and gaps fit inside the selected seat depth",
            "Back slats fit inside the fixed 0.40 m backrest zone",
            "Supports remain plausible for width, depth and seat height",
            "Backless ignores and hides all backrest-only parameters",
            "All visible meshes carry explicit component and material roles",
        ),
        validator=get_park_bench_parameters,
        batch_parameter_validator=lambda values, variant: ParkBenchParameters(
            **values
        ).validate_for_variant(variant),
        capabilities=PARK_BENCH_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
    )
