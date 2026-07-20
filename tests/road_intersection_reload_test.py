"""Validate a saved intersection scene and regenerate it after a clean reload."""

import json
from pathlib import Path
import sys


sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT.parent))

import bpy  # noqa: E402

import BlenderTool  # noqa: E402
from BlenderTool.assets.metadata import (  # noqa: E402
    COMPONENT_ROLE_PROPERTY,
    INSTANCE_ID_PROPERTY,
    PARAMETER_VALUES_PROPERTY,
)
from BlenderTool.assets.registry import get_asset_registry  # noqa: E402
from BlenderTool.generators.road_intersection_generator import (  # noqa: E402
    ROAD_INTERSECTION_GENERATOR_ID,
)
from BlenderTool.lod.generation import persistent_lod_roots  # noqa: E402
from BlenderTool.materials.material_roles import MATERIAL_ROLE_PROPERTY  # noqa: E402
from BlenderTool.roads.contract import RoadProfileOptions  # noqa: E402


def _intersection_roots():
    return [
        obj
        for obj in bpy.data.objects
        if obj.type == "EMPTY"
        and obj.get("blender_tool_asset_type") == ROAD_INTERSECTION_GENERATOR_ID
        and int(obj.get("blender_tool_lod_level", 0)) == 0
    ]


def main():
    BlenderTool.register()
    try:
        roots = _intersection_roots()
        assert len(roots) == 1, [obj.name for obj in roots]
        root = roots[0]
        instance_id = root[INSTANCE_ID_PROPERTY]
        stored = json.loads(root[PARAMETER_VALUES_PROPERTY])
        expected_parameters = {
            "corner_radius_m": 2.0,
            "curbs": True,
            "marking_phase_m": 1.5,
            "road_markings": True,
            "sidewalks": True,
        }
        assert all(stored.get(name) == value for name, value in expected_parameters.items())
        assert root["blender_tool_road_profile_id"] == stored["profile_id"]
        assert stored["profile_id"] == RoadProfileOptions(True, True).identifier
        assert root["blender_tool_road_marking_inward_phase_m"] == 4.5
        roles = {
            child[COMPONENT_ROLE_PROPERTY]: child
            for child in root.children
            if child.type == "MESH"
        }
        assert set(roles) == {"ROAD_SURFACE", "SIDEWALKS", "CURBS", "ROAD_MARKINGS"}
        assert {obj[MATERIAL_ROLE_PROPERTY] for obj in roles.values()} == {
            "ASPHALT",
            "CONCRETE",
            "ROAD_MARKING",
        }
        assert all(obj.data.materials for obj in roles.values())
        lod_roots = persistent_lod_roots(ROAD_INTERSECTION_GENERATOR_ID, instance_id)
        assert [obj["blender_tool_lod_level"] for obj in lod_roots] == [1, 2, 3]
        assert [obj["blender_tool_road_intersection_corner_segments"] for obj in lod_roots] == [8, 4, 1]

        settings = bpy.context.scene.blender_tool
        settings.lamp_asset_type = "ROAD_INTERSECTION"
        values = settings.road_intersection
        values.road_markings = stored["road_markings"]
        values.marking_phase_m = stored["marking_phase_m"]
        values.sidewalks = stored["sidewalks"]
        values.curbs = stored["curbs"]
        replacement, removed = get_asset_registry().get(
            ROAD_INTERSECTION_GENERATOR_ID
        ).create_generator().regenerate(bpy.context, instance_id=instance_id)
        assert removed > 0
        assert replacement[INSTANCE_ID_PROPERTY] == instance_id
        assert replacement["blender_tool_road_marking_inward_phase_m"] == 4.5
        assert not persistent_lod_roots(ROAD_INTERSECTION_GENERATOR_ID, instance_id)
        assert set(
            child[COMPONENT_ROLE_PROPERTY]
            for child in replacement.children
            if child.type == "MESH"
        ) == {"ROAD_SURFACE", "SIDEWALKS", "CURBS", "ROAD_MARKINGS"}
        print("ROAD_INTERSECTION_BLEND_RELOAD_REGENERATE_OK")
    finally:
        BlenderTool.unregister()


if __name__ == "__main__":
    main()
