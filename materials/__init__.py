"""Generator-independent material infrastructure for BlenderTool assets."""

from .material_assignment import assign_materials_to_objects
from .material_factory import get_or_create_material
from .material_profiles import MATERIAL_PROFILES, get_material_profile
from .material_roles import MaterialRole
from .material_tuning import MaterialTuningConfig


__all__ = (
    "MATERIAL_PROFILES",
    "MaterialRole",
    "MaterialTuningConfig",
    "assign_materials_to_objects",
    "get_material_profile",
    "get_or_create_material",
)
