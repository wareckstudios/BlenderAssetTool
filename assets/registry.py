"""Central, reload-safe registry for BlenderTool asset definitions."""

from collections import OrderedDict

from .model import AssetDefinition


class AssetRegistryError(RuntimeError):
    """Base class for controlled asset registry failures."""


class DuplicateAssetRegistrationError(AssetRegistryError):
    """Raised when an asset ID or UI selection identifier is registered twice."""


class UnknownAssetError(AssetRegistryError):
    """Raised when a caller requests an asset that is not registered."""


class AssetRegistry:
    """Ordered registry with validation and no implicit global side effects."""

    def __init__(self):
        self._definitions = OrderedDict()

    def register(self, definition):
        if not isinstance(definition, AssetDefinition):
            raise TypeError("Only AssetDefinition instances can be registered.")
        if definition.asset_id in self._definitions:
            raise DuplicateAssetRegistrationError(
                f"Asset ID '{definition.asset_id}' is already registered."
            )
        for existing in self._definitions.values():
            if (
                existing.ui.selection_identifier
                == definition.ui.selection_identifier
            ):
                raise DuplicateAssetRegistrationError(
                    "UI selection identifier "
                    f"'{definition.ui.selection_identifier}' is already used by "
                    f"asset '{existing.asset_id}'."
                )
        self._definitions[definition.asset_id] = definition
        return definition

    def unregister(self, asset_id):
        try:
            return self._definitions.pop(str(asset_id))
        except KeyError as exc:
            raise UnknownAssetError(
                f"Unknown BlenderTool asset ID: {asset_id!r}."
            ) from exc

    def clear(self):
        self._definitions.clear()

    def replace_all(self, definitions):
        candidate = AssetRegistry()
        for definition in definitions:
            candidate.register(definition)
        self._definitions = candidate._definitions
        return self.all()

    def get(self, asset_id):
        try:
            return self._definitions[str(asset_id)]
        except KeyError as exc:
            known = ", ".join(self._definitions) or "none"
            raise UnknownAssetError(
                f"Unknown BlenderTool asset ID {asset_id!r}; registered: {known}."
            ) from exc

    def get_by_selection_identifier(self, selection_identifier):
        for definition in self._definitions.values():
            if definition.ui.selection_identifier == selection_identifier:
                return definition
        known = ", ".join(
            definition.ui.selection_identifier
            for definition in self._definitions.values()
        ) or "none"
        raise UnknownAssetError(
            f"Unknown BlenderTool UI asset selection {selection_identifier!r}; "
            f"registered: {known}."
        )

    def all(self):
        return tuple(self._definitions.values())

    def ids(self):
        return tuple(self._definitions)

    def variants(self, asset_id):
        return self.get(asset_id).variants

    def supports(self, asset_id, capability):
        return self.get(asset_id).supports(capability)

    def __contains__(self, asset_id):
        return str(asset_id) in self._definitions

    def __len__(self):
        return len(self._definitions)


ASSET_REGISTRY = AssetRegistry()


def get_asset_registry():
    """Return the process-local registry singleton."""
    return ASSET_REGISTRY
