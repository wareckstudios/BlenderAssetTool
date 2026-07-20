"""Generic lifecycle contract used by every registered BlenderTool generator."""

from dataclasses import asdict, is_dataclass
import json
from collections.abc import Mapping

from ..assets.metadata import (
    ASSET_VARIANT_PROPERTY,
    COMPONENT_ROLE_PROPERTY,
    EXPORT_ROLE_HELPER,
    EXPORT_ROLE_NONE,
    EXPORT_ROLE_VISIBLE,
    TEMPORARY_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
    LOD_INDEX_PROPERTY,
    apply_object_metadata,
    migrate_legacy_hierarchy,
    new_instance_id,
    tag_asset_hierarchy,
)
from ..assets.naming import canonicalize_hierarchy_names, component_role_from_name
from ..assets.registry import UnknownAssetError, get_asset_registry
from ..styles.style_config import get_style_settings
from ..utils.collection_utils import (
    get_generated_objects,
    get_or_create_generated_collection,
    remove_objects,
)


class BaseGenerator:
    """Keep ownership and lifecycle generic while subclasses build geometry."""

    generator_id = "base"
    native_lod_indices = frozenset()

    def __init__(self, *, variant=None, instance_id=None):
        self._requested_variant = variant
        self._requested_instance_id = instance_id
        self._active_variant = None
        self._active_instance_id = None
        self._active_parameters = None

    def supported_native_lod_indices(self):
        """Return optional native hooks without requiring support from generators."""
        values = frozenset(int(index) for index in self.native_lod_indices)
        if any(index < 1 or index > 3 for index in values):
            raise RuntimeError(
                f"Generator '{self.generator_id}' declares invalid native LOD indices."
            )
        return values

    def supports_native_lod(self, index):
        return int(index) in self.supported_native_lod_indices()

    def build_native_lod(self, context, index, source_root, collection):
        """Optional generator-native hook; unsupported generators remain unchanged."""
        raise NotImplementedError(
            f"Generator '{self.generator_id}' has no native LOD{index} hook."
        )

    def asset_definition(self):
        """Return this generator's immutable registration record."""
        return get_asset_registry().get(self.generator_id)

    def validate(self, context):
        """Validate current parameters and return the asset-specific snapshot."""
        definition = self.asset_definition()
        if definition.validator is None:
            return None
        return definition.validator(context)

    def build_asset(self, context):
        """Build asset-specific geometry and return its root object."""
        raise NotImplementedError("Generators must implement build_asset().")

    def generate(self, context, *, variant=None, instance_id=None):
        """Validate, build and atomically finalize one owned asset instance."""
        definition = self.asset_definition()
        resolved_variant = variant or self._requested_variant or definition.default_variant
        definition.variant(resolved_variant)
        resolved_instance_id = (
            instance_id or self._requested_instance_id or new_instance_id()
        )
        self._active_variant = resolved_variant
        self._active_instance_id = resolved_instance_id
        self._active_parameters = self.validate(context)
        root = self.build_asset(context)
        if root is None:
            raise RuntimeError(
                f"Generator '{self.generator_id}' returned no asset root."
            )
        tag_asset_hierarchy(
            root,
            self.generator_id,
            resolved_variant,
            resolved_instance_id,
            generator_version=definition.generator_version,
        )
        serialized_parameters = self.get_manifest_parameters(
            self._active_parameters,
            root,
        )
        if serialized_parameters:
            root[PARAMETER_VALUES_PROPERTY] = json.dumps(
                serialized_parameters,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
        if not self.get_components(root=root):
            remove_objects([root])
            raise RuntimeError(
                f"Generator '{self.generator_id}' produced no components."
            )
        return root

    def regenerate(self, context, *, instance_id=None):
        """Transactionally replace one instance; never touch another asset type."""
        previous_objects = list(
            get_generated_objects(self.generator_id, instance_id)
        )
        previous_roots = [
            obj
            for obj in previous_objects
            if obj.type == "EMPTY"
            and obj.get(COMPONENT_ROLE_PROPERTY) == "ROOT"
            and int(obj.get(LOD_INDEX_PROPERTY, 0)) == 0
        ]
        if instance_id is None and len(previous_roots) > 1:
            raise RuntimeError(
                f"Asset '{self.generator_id}' has multiple instances; provide an "
                "instance_id for isolated regeneration."
            )
        if instance_id is None and len(previous_roots) == 1:
            instance_id = migrate_legacy_hierarchy(
                previous_roots[0],
                asset_id=self.generator_id,
                default_variant=self.asset_definition().default_variant,
            )
            previous_objects = list(
                get_generated_objects(self.generator_id, instance_id)
            )
        previous_root = previous_roots[0] if len(previous_roots) == 1 else None
        previous_matrix = previous_root.matrix_world.copy() if previous_root else None
        variant = (
            previous_root.get(ASSET_VARIANT_PROPERTY)
            if previous_root is not None
            else self.asset_definition().default_variant
        )
        root = self.generate(
            context,
            variant=variant,
            instance_id=instance_id,
        )
        removed_count = remove_objects(previous_objects)
        if previous_matrix is not None:
            root.matrix_world = previous_matrix
        canonicalize_hierarchy_names(root)
        return root, removed_count

    def delete(self, context=None, *, instance_id=None):
        """Delete this asset type or one instance by stable ownership metadata."""
        return remove_objects(
            get_generated_objects(self.generator_id, instance_id)
        )

    def get_components(self, *, root=None, instance_id=None):
        """Return generated non-root components belonging to one hierarchy."""
        if root is not None:
            return tuple(root.children)
        objects = get_generated_objects(self.generator_id, instance_id)
        return tuple(obj for obj in objects if obj.type != "EMPTY")

    def get_exportable_components(self, *, root=None, instance_id=None):
        """Return visible mesh components through explicit export roles."""
        return tuple(
            obj
            for obj in self.get_components(root=root, instance_id=instance_id)
            if obj.type == "MESH"
            and obj.get("blender_tool_export_role", EXPORT_ROLE_VISIBLE)
            == EXPORT_ROLE_VISIBLE
        )

    def cleanup_temporary_data(self, *, instance_id=None):
        """Remove temporary managed objects owned by this generator."""
        objects = [
            obj
            for obj in get_generated_objects(self.generator_id, instance_id)
            if bool(obj.get(TEMPORARY_PROPERTY, False))
        ]
        return remove_objects(objects)

    def get_target_collection(self, context):
        """Return the flat 0.10-compatible managed collection adapter."""
        scene = getattr(context, "scene", None)
        if scene is None:
            raise RuntimeError("No active Blender scene is available.")
        return get_or_create_generated_collection(scene)

    def get_style_settings(self, context):
        """Return an immutable style snapshot shared by all generators."""
        return get_style_settings(context)

    @staticmethod
    def _parameter_values(snapshot):
        """Return JSON-compatible scalar generator inputs for manifests."""
        if snapshot is None:
            return {}
        if is_dataclass(snapshot):
            values = asdict(snapshot)
        elif isinstance(snapshot, Mapping):
            values = dict(snapshot)
        else:
            names = getattr(snapshot, "__annotations__", {})
            values = {
                name: getattr(snapshot, name)
                for name in names
                if hasattr(snapshot, name)
            }
        output = {}
        for name, value in values.items():
            if isinstance(value, (bool, int, float, str)) or value is None:
                output[str(name)] = value
        return output

    def get_manifest_parameters(self, snapshot, root):
        """Return effective JSON-compatible parameters for the built variant."""
        return self._parameter_values(snapshot)

    def tag_generated_object(self, obj, *, component_role=None):
        """Attach complete ownership as soon as a generator creates an object."""
        if obj is None:
            raise ValueError("Cannot tag an empty object reference.")
        instance_id = self._active_instance_id or new_instance_id()
        self._active_instance_id = instance_id
        variant = self._active_variant or self._requested_variant or "default"
        is_root = obj.type == "EMPTY" and obj.parent is None
        export_role = EXPORT_ROLE_NONE if is_root else (
            EXPORT_ROLE_VISIBLE if obj.type == "MESH" else EXPORT_ROLE_HELPER
        )
        apply_object_metadata(
            obj,
            asset_id=self.generator_id,
            variant=variant,
            instance_id=instance_id,
            component_role=(
                "ROOT"
                if is_root
                else component_role or component_role_from_name(obj.name)
            ),
            export_role=export_role,
        )

    def assign_materials(self, context, objects, style):
        """Apply the registered material profile through the shared material layer."""
        from ..materials.material_assignment import assign_materials_to_objects
        from ..properties.material_tuning_properties import (
            get_material_tuning_settings,
        )

        try:
            profile_id = self.asset_definition().material_profile_id
        except UnknownAssetError:
            profile_id = self.generator_id
        tuning = get_material_tuning_settings(context, profile_id)
        return assign_materials_to_objects(
            objects,
            profile_id,
            style,
            tuning,
        )
