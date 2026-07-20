"""Validated inputs and Blender storage for the straight road reference asset."""

from dataclasses import dataclass
from types import MappingProxyType

import bpy
from bpy.props import BoolProperty, FloatProperty

from ..roads.contract import (
    ROAD_CONTRACT,
    RoadProfileOptions,
    normalize_marking_phase,
    quantize_length,
)
from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


@dataclass(frozen=True)
class RoadStraightParameterSpec:
    label: str
    description: str
    data_type: str
    default: object
    minimum: float | None = None
    maximum: float | None = None
    unit: str = "NONE"
    ui_group: str = "road"
    ui_visible: bool = True


ROAD_STRAIGHT_PARAMETER_SPECS = MappingProxyType(
    {
        "length": RoadStraightParameterSpec(
            "Road Length",
            "Length in meters, quantized to the shared road module grid",
            "FLOAT",
            12.0,
            ROAD_CONTRACT.minimum_length_m,
            ROAD_CONTRACT.maximum_length_m,
            "LENGTH",
        ),
        "road_markings": RoadStraightParameterSpec(
            "Road Markings",
            "Generate the deterministic dashed center line",
            "BOOLEAN",
            True,
            ui_group="profile",
        ),
        "marking_phase_m": RoadStraightParameterSpec(
            "Marking Phase",
            "Internal cumulative centerline-distance phase modulo the dash period",
            "FLOAT",
            0.0,
            0.0,
            ROAD_CONTRACT.marking_period_m,
            ui_group="profile",
            ui_visible=False,
        ),
        "sidewalks": RoadStraightParameterSpec(
            "Sidewalks",
            "Generate both sidewalks using the shared connection profile",
            "BOOLEAN",
            True,
            ui_group="profile",
        ),
        "curbs": RoadStraightParameterSpec(
            "Curbs",
            "Generate raised curbs; automatically disabled without sidewalks",
            "BOOLEAN",
            True,
            ui_group="profile",
        ),
    }
)
ROAD_STRAIGHT_PARAMETER_NAMES = tuple(ROAD_STRAIGHT_PARAMETER_SPECS)


@dataclass(frozen=True)
class RoadStraightParameters:
    """Canonical road inputs after grid and profile normalization."""

    length: float
    road_markings: bool
    marking_phase_m: float
    sidewalks: bool
    curbs: bool

    def __post_init__(self):
        for name in ("road_markings", "sidewalks", "curbs"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"Road value '{name}' must be boolean.")
        object.__setattr__(self, "length", quantize_length(self.length))
        object.__setattr__(
            self,
            "marking_phase_m",
            normalize_marking_phase(self.marking_phase_m),
        )
        options = RoadProfileOptions(self.sidewalks, self.curbs)
        object.__setattr__(self, "sidewalks", options.sidewalks)
        object.__setattr__(self, "curbs", options.curbs)

    @property
    def profile_options(self):
        return RoadProfileOptions(self.sidewalks, self.curbs)

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Straight-road properties are not available.")
        return cls(
            length=float(properties.length),
            road_markings=bool(properties.road_markings),
            marking_phase_m=float(properties.marking_phase_m),
            sidewalks=bool(properties.sidewalks),
            curbs=bool(properties.curbs),
        )


def _normalize_length(properties, _context):
    snapped = quantize_length(properties.length)
    if abs(float(properties.length) - snapped) > ROAD_CONTRACT.position_tolerance_m:
        properties.length = snapped


def _normalize_profile(properties, _context):
    if not properties.sidewalks and properties.curbs:
        properties.curbs = False


def _normalize_phase(properties, _context):
    phase = normalize_marking_phase(properties.marking_phase_m)
    if abs(float(properties.marking_phase_m) - phase) > ROAD_CONTRACT.position_tolerance_m:
        properties.marking_phase_m = phase


def _float_property(name, language=ENGLISH):
    spec = ROAD_STRAIGHT_PARAMETER_SPECS[name]
    if name == "marking_phase_m":
        return FloatProperty(
            name=tr(property_key("road_straight", name), language),
            translation_context=UI_TRANSLATION_CONTEXT,
            description=tr(
                property_key("road_straight", name, "description"),
                language,
            ),
            min=float(spec.minimum),
            max=float(spec.maximum),
            default=float(spec.default),
            step=1,
            precision=6,
            options={"HIDDEN"},
            update=_normalize_phase,
        )
    return FloatProperty(
        name=tr(property_key("road_straight", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(property_key("road_straight", name, "description"), language),
        min=float(spec.minimum),
        max=float(spec.maximum),
        default=float(spec.default),
        step=int(ROAD_CONTRACT.module_grid_m * 100),
        subtype="DISTANCE",
        unit="LENGTH",
        precision=3,
        update=_normalize_length,
    )


def _boolean_property(name, language=ENGLISH):
    spec = ROAD_STRAIGHT_PARAMETER_SPECS[name]
    return BoolProperty(
        name=tr(property_key("road_straight", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(property_key("road_straight", name, "description"), language),
        default=bool(spec.default),
        update=_normalize_profile if name in {"sidewalks", "curbs"} else None,
    )


class BlenderToolRoadStraightProperties(bpy.types.PropertyGroup):
    length: _float_property("length")
    road_markings: _boolean_property("road_markings")
    marking_phase_m: _float_property("marking_phase_m")
    sidewalks: _boolean_property("sidewalks")
    curbs: _boolean_property("curbs")


def refresh_localized_metadata(language):
    BlenderToolRoadStraightProperties.length = _float_property("length", language)
    BlenderToolRoadStraightProperties.marking_phase_m = _float_property(
        "marking_phase_m",
        language,
    )
    for name in ("road_markings", "sidewalks", "curbs"):
        setattr(
            BlenderToolRoadStraightProperties,
            name,
            _boolean_property(name, language),
        )


def get_road_straight_parameters(context):
    """Return canonical parameters and mirror controlled normalization into UI."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    properties = getattr(tool_properties, "road_straight", None)
    if properties is None:
        raise RuntimeError("Straight-road settings are not registered.")
    parameters = RoadStraightParameters.from_properties(properties)
    if abs(float(properties.length) - parameters.length) > ROAD_CONTRACT.position_tolerance_m:
        properties.length = parameters.length
    if bool(properties.curbs) != parameters.curbs:
        properties.curbs = parameters.curbs
    if (
        abs(float(properties.marking_phase_m) - parameters.marking_phase_m)
        > ROAD_CONTRACT.position_tolerance_m
    ):
        properties.marking_phase_m = parameters.marking_phase_m
    return parameters
