"""Registration record for the straight modular-road reference asset."""

from ..generators.road_straight_generator import (
    ROAD_STRAIGHT_GENERATOR_ID,
    RoadStraightGenerator,
    road_straight_collision,
)
from ..properties.road_straight_properties import (
    ROAD_STRAIGHT_PARAMETER_SPECS,
    BlenderToolRoadStraightProperties,
    RoadStraightParameters,
    get_road_straight_parameters,
)
from ..roads.contract import ROAD_CONTRACT, road_manifest_data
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


ROAD_STRAIGHT_CAPABILITIES = frozenset(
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
        "modular_road_contract_v1",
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
            step=(ROAD_CONTRACT.module_grid_m if name == "length" else None),
            unit=spec.unit,
            ui_group=spec.ui_group,
            ui_visible=spec.ui_visible,
        )
        for name, spec in ROAD_STRAIGHT_PARAMETER_SPECS.items()
    )


def build_road_straight_definition():
    return AssetDefinition(
        asset_id=ROAD_STRAIGHT_GENERATOR_ID,
        display_name="Straight Road",
        category="Modular Roads",
        generator_factory=RoadStraightGenerator,
        variants=(
            VariantDefinition(
                "default",
                "Standard Two-Lane Road",
                "Straight module using the immutable V1 connector profile.",
            ),
        ),
        supported_style_presets=tuple(STYLE_PRESETS),
        parameters=_parameter_definitions(),
        ui=AssetUIMetadata(
            selection_identifier="ROAD_STRAIGHT",
            property_group_name="road_straight",
            property_group_type=BlenderToolRoadStraightProperties,
            material_tuning_property_name="road_straight_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(
                UIGroupDefinition("road", "Road Module"),
                UIGroupDefinition("profile", "Connection Profile"),
            ),
            icon="MESH_GRID",
        ),
        material_roles=ROAD_CONTRACT.material_slot_order,
        material_profile_id=ROAD_STRAIGHT_GENERATOR_ID,
        collision_strategy=CollisionStrategy(
            "road_profile_ucx",
            road_straight_collision,
            "Closed roadway slab plus optional combined side-profile slabs.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_RoadStraight", "RoadStraight"),
        manifest_metadata={
            "asset_family": "modular_road",
            "design_family": "two_lane_standard_v1",
            "source_units": "meters",
            "road_contract_version": 1,
            "pivot_contract": ROAD_CONTRACT.pivot_contract,
            "phase": "road_system_phase_1",
        },
        validation_rules=(
            "Length is quantized to the central module grid",
            "Curbs are disabled whenever sidewalks are disabled",
            "All connector dimensions come from the shared V1 road contract",
            "Both connectors use the same structured profile ID",
            "Visible meshes are closed, role-tagged and identity-transformed",
        ),
        validator=get_road_straight_parameters,
        batch_parameter_validator=lambda values, _variant: RoadStraightParameters(
            **values
        ),
        capabilities=ROAD_STRAIGHT_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
        manifest_builder=road_manifest_data,
    )
