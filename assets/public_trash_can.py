"""Local registration record for the Public Trash Can asset family."""

from ..generators.public_trash_can_generator import (
    PUBLIC_TRASH_CAN_GENERATOR_ID,
    PublicTrashCanGenerator,
    public_trash_can_collision,
)
from ..materials.material_roles import MaterialRole
from ..properties.public_trash_can_properties import (
    DEFAULT_BODY_DIAMETER,
    DEFAULT_OPENING_DIAMETER,
    DEFAULT_TOTAL_HEIGHT,
    DEFAULT_UPPER_OUTER_DIAMETER,
    FLARED_OPEN_TOP_VARIANT,
    PUBLIC_TRASH_CAN_PARAMETER_SPECS,
    PublicTrashCanParameters,
    BlenderToolPublicTrashCanProperties,
    get_public_trash_can_parameters,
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


PUBLIC_TRASH_CAN_CAPABILITIES = frozenset(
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
        for name, spec in PUBLIC_TRASH_CAN_PARAMETER_SPECS.items()
    )


def build_public_trash_can_definition():
    """Build a fresh immutable trash-can definition for registry bootstrap."""
    return AssetDefinition(
        asset_id=PUBLIC_TRASH_CAN_GENERATOR_ID,
        display_name="Public Trash Can",
        category="Street Furniture",
        generator_factory=PublicTrashCanGenerator,
        variants=(
            VariantDefinition(
                FLARED_OPEN_TOP_VARIANT,
                "Flared Open Top",
                "Radial slat body with a flared open insertion crown.",
            ),
        ),
        supported_style_presets=tuple(STYLE_PRESETS),
        parameters=_parameter_definitions(),
        ui=AssetUIMetadata(
            selection_identifier="PUBLIC_TRASH_CAN",
            property_group_name="public_trash_can",
            property_group_type=BlenderToolPublicTrashCanProperties,
            material_tuning_property_name="public_trash_can_material_tuning",
            generate_operator="blendertool.generate_registered_asset",
            regenerate_operator="blendertool.regenerate_registered_asset",
            parameter_groups=(
                UIGroupDefinition("dimensions", "Maße (Meter)"),
                UIGroupDefinition("slats", "Radiale Lamellen"),
                UIGroupDefinition("rings", "Sockel und Ringe"),
                UIGroupDefinition("upper", "Aufgeweiteter Oberbereich"),
                UIGroupDefinition("liner", "Innenbehälter"),
            ),
            icon="MESH_CYLINDER",
        ),
        material_roles=(
            MaterialRole.PAINTED_METAL.value,
            MaterialRole.METAL_DECORATIVE.value,
            MaterialRole.METAL_PRIMARY.value,
        ),
        material_profile_id=PUBLIC_TRASH_CAN_GENERATOR_ID,
        collision_strategy=CollisionStrategy(
            "simple_ucx",
            public_trash_can_collision,
            "One closed convex faceted cylinder at maximum outer diameter.",
        ),
        merge_strategy=MergeStrategy(),
        export_behavior=ExportBehavior("SM_PublicTrashCan", "PublicTrashCan"),
        manifest_metadata={
            "asset_family": "public_trash_can",
            "design_family": "radial_open_street_furniture",
            "source_units": "meters",
            "open_top": True,
            "default_dimensions_m": {
                FLARED_OPEN_TOP_VARIANT: {
                    "width": DEFAULT_UPPER_OUTER_DIAMETER,
                    "depth": DEFAULT_UPPER_OUTER_DIAMETER,
                    "height": DEFAULT_TOTAL_HEIGHT,
                    "body_diameter": DEFAULT_BODY_DIAMETER,
                    "opening_diameter": DEFAULT_OPENING_DIAMETER,
                }
            },
            "pivot_contract": "bottom_center_ground_level",
            "reference_image_packaged": False,
        },
        validation_rules=(
            "Opening and liner fit inside the outer radial shell",
            "Slat count and width retain visible radial gaps",
            "Flared slats remain beneath the maximum upper ring radius",
            "Straight body height and liner depth remain physically valid",
            "Every visible component is closed manifold despite the open assembly",
        ),
        validator=get_public_trash_can_parameters,
        batch_parameter_validator=lambda values, variant: PublicTrashCanParameters(
            **values
        ).validate_for_variant(variant),
        capabilities=PUBLIC_TRASH_CAN_CAPABILITIES,
        generator_version=ADDON_VERSION_STRING,
    )
