"""BlenderTool add-on entry point."""

bl_info = {
    "name": "BlenderTool",
    "author": "BlenderTool Contributors",
    "version": (0, 12, 0),
    "blender": (4, 5, 1),
    "location": "View3D > Sidebar > BlenderTool",
    "description": "Modular foundation for procedural asset generators",
    "category": "Object",
}

from . import operators, properties, ui
from .assets import bootstrap_builtin_assets, clear_asset_registry


_MODULES = (
    properties,
    operators,
    ui,
)


def register():
    """Register BlenderTool classes and properties in dependency order."""
    bootstrap_builtin_assets()
    registered_modules = []
    try:
        for module in _MODULES:
            module.register()
            registered_modules.append(module)
    except Exception:
        for module in reversed(registered_modules):
            module.unregister()
        clear_asset_registry()
        raise


def unregister():
    """Unregister BlenderTool classes and properties in reverse order."""
    for module in reversed(_MODULES):
        module.unregister()
    clear_asset_registry()
