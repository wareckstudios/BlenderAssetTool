"""BlenderTool add-on entry point."""

bl_info = {
    "name": "BlenderTool",
    "author": "BlenderTool Contributors",
    "version": (0, 10, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > BlenderTool",
    "description": "Modular foundation for procedural asset generators",
    "category": "Object",
}

from . import operators, properties, ui


_MODULES = (
    properties,
    operators,
    ui,
)


def register():
    """Register BlenderTool classes and properties in dependency order."""
    for module in _MODULES:
        module.register()


def unregister():
    """Unregister BlenderTool classes and properties in reverse order."""
    for module in reversed(_MODULES):
        module.unregister()
