"""Validated Blender and batch inputs for the canonical V1 road curve."""

from dataclasses import dataclass
from types import MappingProxyType

import bpy
from bpy.props import BoolProperty, FloatProperty

from ..roads.contract import ROAD_CONTRACT, RoadProfileOptions, normalize_marking_phase
from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


@dataclass(frozen=True)
class RoadCurveParameterSpec:
    label: str
    description: str
    data_type: str
    default: object
    minimum: float | None = None
    maximum: float | None = None
    unit: str = "NONE"
    ui_group: str = "profile"
    ui_visible: bool = True


ROAD_CURVE_PARAMETER_SPECS = MappingProxyType(
    {
        "road_markings": RoadCurveParameterSpec(
            "Road Markings",
            "Generate distance-phased curved center-line dashes",
            "BOOLEAN",
            True,
        ),
        "marking_phase_m": RoadCurveParameterSpec(
            "Marking Phase",
            "Internal cumulative centerline-distance phase modulo the dash period",
            "FLOAT",
            0.0,
            0.0,
            ROAD_CONTRACT.marking_period_m,
            ui_visible=False,
        ),
        "sidewalks": RoadCurveParameterSpec(
            "Sidewalks",
            "Generate inner and outer sidewalks from the shared connection profile",
            "BOOLEAN",
            True,
        ),
        "curbs": RoadCurveParameterSpec(
            "Curbs",
            "Generate raised curbs; automatically disabled without sidewalks",
            "BOOLEAN",
            True,
        ),
    }
)
ROAD_CURVE_PARAMETER_NAMES = tuple(ROAD_CURVE_PARAMETER_SPECS)


@dataclass(frozen=True)
class RoadCurveParameters:
    """Canonical editable curve inputs; angle and radius remain contract-owned."""

    road_markings: bool
    marking_phase_m: float
    sidewalks: bool
    curbs: bool

    def __post_init__(self):
        for name in ("road_markings", "sidewalks", "curbs"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"Road curve value '{name}' must be boolean.")
        options = RoadProfileOptions(self.sidewalks, self.curbs)
        object.__setattr__(self, "sidewalks", options.sidewalks)
        object.__setattr__(self, "curbs", options.curbs)
        object.__setattr__(
            self,
            "marking_phase_m",
            normalize_marking_phase(self.marking_phase_m),
        )

    @property
    def profile_options(self):
        return RoadProfileOptions(self.sidewalks, self.curbs)

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Road-curve properties are not available.")
        return cls(
            road_markings=bool(properties.road_markings),
            marking_phase_m=float(properties.marking_phase_m),
            sidewalks=bool(properties.sidewalks),
            curbs=bool(properties.curbs),
        )


def _normalize_profile(properties, _context):
    if not properties.sidewalks and properties.curbs:
        properties.curbs = False


def _normalize_phase(properties, _context):
    phase = normalize_marking_phase(properties.marking_phase_m)
    if abs(float(properties.marking_phase_m) - phase) > ROAD_CONTRACT.position_tolerance_m:
        properties.marking_phase_m = phase


def _boolean_property(name, language=ENGLISH):
    spec = ROAD_CURVE_PARAMETER_SPECS[name]
    return BoolProperty(
        name=tr(property_key("road_curve", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(property_key("road_curve", name, "description"), language),
        default=bool(spec.default),
        update=_normalize_profile if name in {"sidewalks", "curbs"} else None,
    )


def _phase_property(language=ENGLISH):
    spec = ROAD_CURVE_PARAMETER_SPECS["marking_phase_m"]
    return FloatProperty(
        name=tr(property_key("road_curve", "marking_phase_m"), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("road_curve", "marking_phase_m", "description"),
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


class BlenderToolRoadCurveProperties(bpy.types.PropertyGroup):
    road_markings: _boolean_property("road_markings")
    marking_phase_m: _phase_property()
    sidewalks: _boolean_property("sidewalks")
    curbs: _boolean_property("curbs")


def refresh_localized_metadata(language):
    BlenderToolRoadCurveProperties.marking_phase_m = _phase_property(language)
    for name in ("road_markings", "sidewalks", "curbs"):
        setattr(
            BlenderToolRoadCurveProperties,
            name,
            _boolean_property(name, language),
        )


def get_road_curve_parameters(context):
    """Return canonical curve inputs and mirror normalization into the UI."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    properties = getattr(tool_properties, "road_curve", None)
    if properties is None:
        raise RuntimeError("Road-curve settings are not registered.")
    parameters = RoadCurveParameters.from_properties(properties)
    if bool(properties.curbs) != parameters.curbs:
        properties.curbs = parameters.curbs
    if (
        abs(float(properties.marking_phase_m) - parameters.marking_phase_m)
        > ROAD_CONTRACT.position_tolerance_m
    ):
        properties.marking_phase_m = parameters.marking_phase_m
    return parameters
