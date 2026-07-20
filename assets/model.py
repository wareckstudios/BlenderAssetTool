"""Pure-Python contracts for registered BlenderTool asset types."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, is_dataclass
import json
import re
from types import MappingProxyType


_ASSET_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_PARAMETER_TYPES = frozenset({"BOOLEAN", "ENUM", "FLOAT", "INTEGER", "STRING"})


class AssetDefinitionError(ValueError):
    """Raised when an asset definition violates the public framework contract."""


@dataclass(frozen=True)
class VariantDefinition:
    """One stable geometry variant exposed by an asset type."""

    identifier: str
    label: str
    description: str = ""

    def __post_init__(self):
        if not _ASSET_ID_PATTERN.fullmatch(self.identifier):
            raise AssetDefinitionError(
                f"Invalid variant identifier: {self.identifier!r}."
            )
        if not self.label.strip():
            raise AssetDefinitionError("A variant needs a visible label.")


@dataclass(frozen=True)
class ParameterDefinition:
    """UI-independent description of one editable generator parameter."""

    name: str
    label: str
    description: str
    data_type: str
    default: object
    minimum: float | int | None = None
    maximum: float | int | None = None
    step: float | int | None = None
    unit: str = "NONE"
    ui_group: str = "dimensions"
    regenerate_relevant: bool = True
    ui_visible: bool = True
    visible_in_variants: tuple = ()
    enum_items: tuple = ()

    def __post_init__(self):
        if not _ASSET_ID_PATTERN.fullmatch(self.name):
            raise AssetDefinitionError(f"Invalid parameter name: {self.name!r}.")
        if not self.label.strip() or not self.description.strip():
            raise AssetDefinitionError(
                f"Parameter '{self.name}' needs a label and description."
            )
        normalized_type = str(self.data_type).upper()
        if normalized_type not in _PARAMETER_TYPES:
            raise AssetDefinitionError(
                f"Parameter '{self.name}' has unsupported type {self.data_type!r}."
            )
        object.__setattr__(self, "data_type", normalized_type)
        if (
            self.minimum is not None
            and self.maximum is not None
            and self.minimum > self.maximum
        ):
            raise AssetDefinitionError(
                f"Parameter '{self.name}' has an inverted numeric range."
            )
        if self.step is not None and self.step <= 0:
            raise AssetDefinitionError(
                f"Parameter '{self.name}' needs a positive step value."
            )
        if not isinstance(self.ui_visible, bool):
            raise AssetDefinitionError(
                f"Parameter '{self.name}' ui_visible flag must be boolean."
            )
        normalized_variants = tuple(str(value) for value in self.visible_in_variants)
        if len(normalized_variants) != len(set(normalized_variants)):
            raise AssetDefinitionError(
                f"Parameter '{self.name}' has duplicate variant visibility entries."
            )
        for identifier in normalized_variants:
            if not _ASSET_ID_PATTERN.fullmatch(identifier):
                raise AssetDefinitionError(
                    f"Parameter '{self.name}' references invalid variant "
                    f"identifier {identifier!r}."
                )
        object.__setattr__(self, "visible_in_variants", normalized_variants)
        normalized_enum_items = tuple(str(value) for value in self.enum_items)
        if normalized_type == "ENUM" and not normalized_enum_items:
            raise AssetDefinitionError(
                f"Enum parameter '{self.name}' needs allowed identifiers."
            )
        if len(normalized_enum_items) != len(set(normalized_enum_items)):
            raise AssetDefinitionError(
                f"Parameter '{self.name}' has duplicate Enum identifiers."
            )
        object.__setattr__(self, "enum_items", normalized_enum_items)

    def is_visible_for_variant(self, variant_identifier):
        """Return whether the generic UI should show this parameter."""
        return (
            not self.visible_in_variants
            or str(variant_identifier) in self.visible_in_variants
        )


@dataclass(frozen=True)
class UIGroupDefinition:
    """A stable group used to order parameter controls in Blender's UI."""

    identifier: str
    label: str


@dataclass(frozen=True)
class AssetUIMetadata:
    """Blender adapter metadata kept next to the owning asset definition."""

    selection_identifier: str
    property_group_name: str
    property_group_type: object
    material_tuning_property_name: str
    generate_operator: str
    regenerate_operator: str
    parameter_groups: tuple = (UIGroupDefinition("dimensions", "Maße (Meter)"),)
    icon: str = "OUTLINER_OB_LIGHT"

    def __post_init__(self):
        if not self.selection_identifier.strip():
            raise AssetDefinitionError("UI selection identifier cannot be empty.")
        if not _ASSET_ID_PATTERN.fullmatch(self.property_group_name):
            raise AssetDefinitionError(
                f"Invalid Blender property group name: {self.property_group_name!r}."
            )
        if not self.generate_operator or not self.regenerate_operator:
            raise AssetDefinitionError("Generate and regenerate operators are required.")
        identifiers = [group.identifier for group in self.parameter_groups]
        if len(identifiers) != len(set(identifiers)):
            raise AssetDefinitionError("UI group identifiers must be unique.")


@dataclass(frozen=True)
class CollisionStrategy:
    """Named collision hook invoked by the generic export preparation."""

    identifier: str
    builder: object
    description: str = ""

    def __post_init__(self):
        if not _ASSET_ID_PATTERN.fullmatch(self.identifier):
            raise AssetDefinitionError(
                f"Invalid collision strategy identifier: {self.identifier!r}."
            )
        if not callable(self.builder):
            raise AssetDefinitionError("A collision strategy needs a callable builder.")


@dataclass(frozen=True)
class MergeStrategy:
    """Supported component merge policy for an asset type."""

    identifier: str = "component_or_merged"
    supports_component_export: bool = True
    supports_merged_export: bool = True
    default_merged: bool = True

    def __post_init__(self):
        if not self.supports_component_export and not self.supports_merged_export:
            raise AssetDefinitionError("A merge strategy must support at least one mode.")
        if self.default_merged and not self.supports_merged_export:
            raise AssetDefinitionError("The default merge mode is not supported.")


@dataclass(frozen=True)
class ExportBehavior:
    """Stable output names and defaults for non-destructive Unreal export."""

    asset_name: str
    folder_name: str
    file_stem: str | None = None
    supports_fbx: bool = True
    supports_manifest: bool = True

    def __post_init__(self):
        if not self.asset_name.startswith("SM_"):
            raise AssetDefinitionError(
                f"Unreal asset name must start with 'SM_': {self.asset_name!r}."
            )
        if not self.folder_name.strip():
            raise AssetDefinitionError("An export folder name is required.")
        if self.file_stem is None:
            object.__setattr__(self, "file_stem", self.asset_name)


@dataclass(frozen=True)
class AssetDefinition:
    """Complete registration record shared by UI, lifecycle and export systems."""

    asset_id: str
    display_name: str
    category: str
    generator_factory: object
    variants: tuple
    supported_style_presets: tuple
    parameters: tuple
    ui: AssetUIMetadata
    material_roles: tuple
    material_profile_id: str
    collision_strategy: CollisionStrategy | None
    merge_strategy: MergeStrategy
    export_behavior: ExportBehavior
    manifest_metadata: object = field(default_factory=dict)
    validation_rules: tuple = ()
    validator: object | None = None
    batch_parameter_validator: object | None = None
    capabilities: frozenset = field(default_factory=frozenset)
    generator_version: str = ""
    manifest_builder: object | None = None

    def __post_init__(self):
        if not _ASSET_ID_PATTERN.fullmatch(self.asset_id):
            raise AssetDefinitionError(f"Invalid asset ID: {self.asset_id!r}.")
        if not self.display_name.strip() or not self.category.strip():
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' needs display name and category."
            )
        if not callable(self.generator_factory):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' needs a callable generator factory."
            )
        if not self.variants:
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' needs at least one variant."
            )
        variant_ids = [variant.identifier for variant in self.variants]
        if len(variant_ids) != len(set(variant_ids)):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' has duplicate variants."
            )
        if not self.supported_style_presets:
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' needs supported style presets."
            )
        parameter_names = [parameter.name for parameter in self.parameters]
        if len(parameter_names) != len(set(parameter_names)):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' has duplicate parameters."
            )
        group_ids = {group.identifier for group in self.ui.parameter_groups}
        invalid_groups = sorted(
            {parameter.ui_group for parameter in self.parameters} - group_ids
        )
        if invalid_groups:
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' references unknown UI groups: "
                f"{invalid_groups}."
            )
        known_variants = set(variant_ids)
        invalid_parameter_variants = {
            parameter.name: sorted(
                set(parameter.visible_in_variants) - known_variants
            )
            for parameter in self.parameters
            if set(parameter.visible_in_variants) - known_variants
        }
        if invalid_parameter_variants:
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' has parameter visibility for unknown "
                f"variants: {invalid_parameter_variants}."
            )
        if len(self.material_roles) != len(set(self.material_roles)):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' has duplicate material roles."
            )
        if not self.material_profile_id.strip():
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' needs a material profile ID."
            )
        if self.validator is not None and not callable(self.validator):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' validator must be callable."
            )
        if self.batch_parameter_validator is not None and not callable(
            self.batch_parameter_validator
        ):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' batch parameter validator must be callable."
            )
        if self.manifest_builder is not None and not callable(self.manifest_builder):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' manifest builder must be callable."
            )
        object.__setattr__(self, "variants", tuple(self.variants))
        object.__setattr__(
            self, "supported_style_presets", tuple(self.supported_style_presets)
        )
        object.__setattr__(self, "parameters", tuple(self.parameters))
        object.__setattr__(self, "material_roles", tuple(self.material_roles))
        object.__setattr__(self, "validation_rules", tuple(self.validation_rules))
        object.__setattr__(self, "capabilities", frozenset(self.capabilities))
        object.__setattr__(
            self,
            "manifest_metadata",
            MappingProxyType(dict(self.manifest_metadata)),
        )

    @property
    def default_variant(self):
        return self.variants[0].identifier

    def variant(self, identifier):
        for variant in self.variants:
            if variant.identifier == identifier:
                return variant
        raise AssetDefinitionError(
            f"Asset '{self.asset_id}' has no variant '{identifier}'."
        )

    def supports(self, capability):
        return str(capability) in self.capabilities

    def validate_batch_parameters(self, overrides, variant=None):
        """Validate whitelisted overrides and return the complete canonical input."""
        if not isinstance(overrides, dict):
            raise TypeError("Batch parameters must be a JSON object.")
        resolved_variant = variant or self.default_variant
        self.variant(resolved_variant)
        definitions = {parameter.name: parameter for parameter in self.parameters}
        unknown = sorted(set(overrides) - set(definitions))
        if unknown:
            raise AssetDefinitionError(
                f"Unknown batch parameters for '{self.asset_id}': {unknown}."
            )

        values = {name: parameter.default for name, parameter in definitions.items()}
        for name, value in overrides.items():
            parameter = definitions[name]
            if not parameter.is_visible_for_variant(resolved_variant):
                raise AssetDefinitionError(
                    f"Parameter '{name}' is not available for variant "
                    f"'{resolved_variant}'."
                )
            if parameter.data_type == "BOOLEAN":
                valid_type = isinstance(value, bool)
            elif parameter.data_type == "INTEGER":
                valid_type = isinstance(value, int) and not isinstance(value, bool)
            elif parameter.data_type == "FLOAT":
                valid_type = (
                    isinstance(value, (int, float)) and not isinstance(value, bool)
                )
                if valid_type:
                    value = float(value)
            elif parameter.data_type in {"ENUM", "STRING"}:
                valid_type = isinstance(value, str)
            else:
                valid_type = False
            if not valid_type:
                raise TypeError(
                    f"Batch parameter '{name}' must be {parameter.data_type}."
                )
            if parameter.data_type in {"INTEGER", "FLOAT"}:
                import math

                if not math.isfinite(float(value)):
                    raise ValueError(f"Batch parameter '{name}' must be finite.")
                if parameter.minimum is not None and value < parameter.minimum:
                    raise ValueError(
                        f"Batch parameter '{name}' must be at least "
                        f"{parameter.minimum}."
                    )
                if parameter.maximum is not None and value > parameter.maximum:
                    raise ValueError(
                        f"Batch parameter '{name}' must be at most "
                        f"{parameter.maximum}."
                    )
            if parameter.data_type == "ENUM" and value not in parameter.enum_items:
                raise ValueError(
                    f"Batch parameter '{name}' must be one of "
                    f"{parameter.enum_items}."
                )
            values[name] = value

        if self.batch_parameter_validator is not None:
            snapshot = self.batch_parameter_validator(dict(values), resolved_variant)
            if is_dataclass(snapshot):
                values = asdict(snapshot)
            elif isinstance(snapshot, dict):
                values = dict(snapshot)
            elif snapshot is not None:
                raise AssetDefinitionError(
                    f"Asset '{self.asset_id}' returned an invalid batch snapshot."
                )
        return values

    def create_generator(self, **kwargs):
        generator = self.generator_factory(**kwargs)
        if getattr(generator, "generator_id", None) != self.asset_id:
            raise AssetDefinitionError(
                f"Generator factory for '{self.asset_id}' returned incompatible "
                f"generator ID {getattr(generator, 'generator_id', None)!r}."
            )
        return generator

    def build_manifest_data(self, parameters):
        """Return optional additive JSON data without coupling the core schema."""
        if self.manifest_builder is None:
            return {}
        value = self.manifest_builder(dict(parameters or {}))
        if not isinstance(value, Mapping):
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' manifest builder must return a mapping."
            )
        output = dict(value)
        try:
            json.dumps(output, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise AssetDefinitionError(
                f"Asset '{self.asset_id}' manifest data is not JSON-compatible."
            ) from exc
        return output
