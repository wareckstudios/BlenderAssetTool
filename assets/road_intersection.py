"""Registration record for the canonical orthogonal road intersection."""

from ..generators.road_intersection_generator import (
    ROAD_INTERSECTION_GENERATOR_ID,
    RoadIntersectionGenerator,
    road_intersection_collision,
)
from ..properties.road_intersection_properties import (
    ROAD_INTERSECTION_PARAMETER_SPECS,
    BlenderToolRoadIntersectionProperties,
    RoadIntersectionParameters,
    get_road_intersection_parameters,
)
from ..roads.contract import ROAD_CONTRACT
from ..roads.intersection_contract import road_intersection_manifest_data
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


ROAD_INTERSECTION_CAPABILITIES = frozenset(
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
        "orthogonal_four_way_intersection_v1",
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
            step=(0.01 if name == "marking_phase_m" else None),
            unit=spec.unit,
            ui_group=spec.ui_group,
            ui_visible=spec.ui_visible,
        )
        for name, spec in ROAD_INTERSECTION_PARAMETER_SPECS.items()
    )


def build_road_intersection_definition():
    return AssetDefinition(
        asset_id=ROAD_INTERSECTION_GENERATOR_ID,
        display_name="Four-Way Road Intersection",
        category="Modular Roads",
        generator_factory=RoadIntersectionGenerator,
        variants=(
            VariantDefinition(
                "default",
                "Standard Orthogonal Four-Way Intersection",
                "Centered fourfold-symmetric crossing using the immutable V1 profile.",
            ),
        ),
        supported_style_presets=tuple(STYLE_PRESETS),
        parameters=_parameter_definitions(),
        ui=AssetUIMetadata(
            selection_identifier="ROAD_INTERSECTION",
            property_group_name="road_intersection",
            property_group_type=BlenderToolRoadIntersectionProperties,
            material_tuning_property_name="road_straight_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(
                UIGroupDefinition("profile", "Connection Profile"),
            ),
            icon="MESH_GRID",
        ),
        material_roles=ROAD_CONTRACT.material_slot_order,
        material_profile_id="road_straight",
        collision_strategy=CollisionStrategy(
            "road_intersection_ucx",
            road_intersection_collision,
            "Nine roadway bodies plus twelve optional symmetric side bodies.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_RoadIntersection", "RoadIntersection"),
        manifest_metadata={
            "asset_family": "modular_road",
            "design_family": "orthogonal_four_way_v1",
            "source_units": "meters",
            "road_contract_version": 1,
            "pivot_contract": "intersection_geometric_center_ground_grid",
            "phase": "road_system_phase_3a",
        },
        validation_rules=(
            "Pivot and four connectors come only from the central road contract",
            "Curbs are disabled whenever sidewalks are disabled",
            "Every connector uses the exact V1 straight-road cross-section",
            "All repeated geometry derives from exact integer quarter turns",
            "Markings stop at the centrally defined crossing conflict boundary",
            "Visible meshes are closed, role-tagged and identity-transformed",
        ),
        validator=get_road_intersection_parameters,
        batch_parameter_validator=lambda values, _variant: RoadIntersectionParameters(
            **values
        ),
        capabilities=ROAD_INTERSECTION_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
        manifest_builder=road_intersection_manifest_data,
    )
