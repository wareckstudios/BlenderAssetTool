"""Registration record for the canonical 90-degree modular-road curve."""

from ..generators.road_curve_generator import (
    ROAD_CURVE_GENERATOR_ID,
    RoadCurveGenerator,
    road_curve_collision,
)
from ..properties.road_curve_properties import (
    ROAD_CURVE_PARAMETER_SPECS,
    BlenderToolRoadCurveProperties,
    RoadCurveParameters,
    get_road_curve_parameters,
)
from ..roads.contract import ROAD_CONTRACT
from ..roads.curve_contract import road_curve_manifest_data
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


ROAD_CURVE_CAPABILITIES = frozenset(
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
        "analytic_road_arc_v1",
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
        for name, spec in ROAD_CURVE_PARAMETER_SPECS.items()
    )


def build_road_curve_definition():
    return AssetDefinition(
        asset_id=ROAD_CURVE_GENERATOR_ID,
        display_name="Road Curve",
        category="Modular Roads",
        generator_factory=RoadCurveGenerator,
        variants=(
            VariantDefinition(
                "default",
                "Standard 90-Degree Right Curve",
                "Canonical analytic curve using the immutable V1 road profile.",
            ),
        ),
        supported_style_presets=tuple(STYLE_PRESETS),
        parameters=_parameter_definitions(),
        ui=AssetUIMetadata(
            selection_identifier="ROAD_CURVE",
            property_group_name="road_curve",
            property_group_type=BlenderToolRoadCurveProperties,
            material_tuning_property_name="road_straight_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(
                UIGroupDefinition("profile", "Connection Profile"),
            ),
            icon="CURVE_DATA",
        ),
        material_roles=ROAD_CONTRACT.material_slot_order,
        material_profile_id="road_straight",
        collision_strategy=CollisionStrategy(
            "road_curve_ucx",
            road_curve_collision,
            "Six convex arc segments per active Collision profile band.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_RoadCurve", "RoadCurve"),
        manifest_metadata={
            "asset_family": "modular_road",
            "design_family": "two_lane_right_curve_v1",
            "source_units": "meters",
            "road_contract_version": 1,
            "pivot_contract": ROAD_CONTRACT.pivot_contract,
            "phase": "road_system_phase_2",
        },
        validation_rules=(
            "Angle and centerline radius come only from the central road contract",
            "Curbs are disabled whenever sidewalks are disabled",
            "Both analytic connector cross-sections match the V1 road profile",
            "Marking positions derive from centerline distance and shared phase",
            "Visible meshes are closed, role-tagged and identity-transformed",
        ),
        validator=get_road_curve_parameters,
        batch_parameter_validator=lambda values, _variant: RoadCurveParameters(
            **values
        ),
        capabilities=ROAD_CURVE_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
        manifest_builder=road_curve_manifest_data,
    )
