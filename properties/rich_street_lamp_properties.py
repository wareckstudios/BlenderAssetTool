"""Dimensions and Blender properties for the rich street-lamp generator."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

import bpy
from bpy.props import FloatProperty, IntProperty

from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


@dataclass(frozen=True)
class RichStreetLampDimensionSpec:
    """Describe one editable rich street-lamp dimension."""

    label: str
    description: str
    minimum: float
    maximum: float
    default: float
    is_integer: bool = False


RICH_STREET_LAMP_DIMENSION_SPECS = MappingProxyType(
    {
        "total_height": RichStreetLampDimensionSpec(
            "Gesamthöhe", "Gesamthöhe der Rich Street Lamp in Metern", 4.0, 10.0, 6.20
        ),
        "main_shaft_diameter": RichStreetLampDimensionSpec(
            "Hauptmast-Durchmesser", "Durchmesser des schlanken mittleren Masts in Metern", 0.08, 0.30, 0.15
        ),
        "lower_pole_diameter": RichStreetLampDimensionSpec(
            "Unterer Mast-Durchmesser", "Durchmesser der verstärkten unteren Mastzone in Metern", 0.14, 0.50, 0.25
        ),
        "upper_pole_diameter": RichStreetLampDimensionSpec(
            "Oberer Mast-Durchmesser", "Durchmesser der verstärkten oberen Mastzone in Metern", 0.10, 0.38, 0.19
        ),
        "base_width": RichStreetLampDimensionSpec(
            "Sockelbreite", "Maximale Breite des dekorativen Sockels in Metern", 0.32, 1.10, 0.58
        ),
        "base_height": RichStreetLampDimensionSpec(
            "Sockelhöhe", "Gesamthöhe des abgestuften Sockels in Metern", 0.25, 1.40, 0.62
        ),
        "base_steps": RichStreetLampDimensionSpec(
            "Sockelstufen", "Grundlegende Anzahl dekorativer Sockelstufen", 2, 6, 4, True
        ),
        "detail_ring_count": RichStreetLampDimensionSpec(
            "Zierring-Anzahl", "Grundlegende Anzahl dekorativer Ringe am Mast", 1, 8, 4, True
        ),
        "arm_length": RichStreetLampDimensionSpec(
            "Armlänge", "Horizontale Reichweite des geschwungenen Lampenarms in Metern", 0.70, 2.50, 1.35
        ),
        "arm_thickness": RichStreetLampDimensionSpec(
            "Armstärke", "Durchmesser des geschwungenen Lampenarms in Metern", 0.06, 0.25, 0.11
        ),
        "arm_curvature": RichStreetLampDimensionSpec(
            "Armkrümmung", "Vertikale Ausprägung der Armkurve in Metern", 0.15, 1.00, 0.42
        ),
        "support_thickness": RichStreetLampDimensionSpec(
            "Stützenstärke", "Durchmesser der sichtbaren Armstütze in Metern", 0.035, 0.16, 0.065
        ),
        "lantern_width": RichStreetLampDimensionSpec(
            "Laternenbreite", "Breite des hängenden Laternengehäuses in Metern", 0.28, 0.90, 0.52
        ),
        "lantern_height": RichStreetLampDimensionSpec(
            "Laternenhöhe", "Höhe des Laternenkörpers ohne unteren Abschluss in Metern", 0.45, 1.40, 0.78
        ),
        "lantern_depth": RichStreetLampDimensionSpec(
            "Laternentiefe", "Tiefe des hängenden Laternengehäuses in Metern", 0.24, 0.80, 0.44
        ),
        "roof_overhang": RichStreetLampDimensionSpec(
            "Dachüberstand", "Seitlicher Überstand des Laternendachs in Metern", 0.03, 0.22, 0.09
        ),
        "glass_frame_thickness": RichStreetLampDimensionSpec(
            "Rahmenstärke", "Stärke der Rahmen um die späteren Glasflächen in Metern", 0.02, 0.10, 0.045
        ),
        "pole_sides": RichStreetLampDimensionSpec(
            "Mastseiten", "Grundlegende Seitenzahl runder Mast- und Armquerschnitte", 8, 36, 18, True
        ),
    }
)
RICH_STREET_LAMP_DIMENSION_NAMES = tuple(RICH_STREET_LAMP_DIMENSION_SPECS)


@dataclass(frozen=True)
class RichStreetLampDimensions:
    """Validated, immutable dimensions for a rich street lamp in meters."""

    total_height: float
    main_shaft_diameter: float
    lower_pole_diameter: float
    upper_pole_diameter: float
    base_width: float
    base_height: float
    base_steps: int
    detail_ring_count: int
    arm_length: float
    arm_thickness: float
    arm_curvature: float
    support_thickness: float
    lantern_width: float
    lantern_height: float
    lantern_depth: float
    roof_overhang: float
    glass_frame_thickness: float
    pole_sides: int

    def __post_init__(self):
        for name, spec in RICH_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Rich street-lamp value '{name}' must be numeric.")
            if spec.is_integer and not isinstance(value, int):
                raise TypeError(f"Rich street-lamp value '{name}' must be an integer.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Rich street-lamp value '{name}' must be finite.")
            if not spec.minimum <= numeric_value <= spec.maximum:
                raise ValueError(
                    f"Rich street-lamp value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        if self.lower_pole_diameter < self.main_shaft_diameter:
            raise ValueError("The lower pole diameter cannot be smaller than the main shaft.")
        if self.upper_pole_diameter < self.main_shaft_diameter:
            raise ValueError("The upper pole diameter cannot be smaller than the main shaft.")
        if self.base_width < self.lower_pole_diameter * 1.60:
            raise ValueError("The base must be at least 1.6 times the lower pole diameter.")
        if self.base_height >= self.total_height * 0.25:
            raise ValueError("The base is too tall for the selected total height.")
        if self.arm_thickness >= self.upper_pole_diameter:
            raise ValueError("The arm must remain thinner than the upper pole zone.")
        if self.support_thickness > self.arm_thickness * 1.10:
            raise ValueError("The support is too thick relative to the arm.")
        if self.arm_length < self.lantern_width * 1.20:
            raise ValueError("The arm is too short for the selected lantern width.")
        if self.lantern_height >= self.total_height * 0.25:
            raise ValueError("The lantern is too tall for the selected total height.")
        if self.glass_frame_thickness >= min(self.lantern_width, self.lantern_depth) * 0.25:
            raise ValueError("The glass frame is too thick for the selected lantern size.")
        if self.base_height + self.lantern_height + 1.5 >= self.total_height:
            raise ValueError("The selected height leaves insufficient room for the pole.")

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Rich street-lamp properties are not available.")
        values = {}
        for name, spec in RICH_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(properties, name)
            values[name] = int(value) if spec.is_integer else float(value)
        return cls(**values)


def _spec(name):
    return RICH_STREET_LAMP_DIMENSION_SPECS[name]


def _length_property(name, language=ENGLISH):
    spec = _spec(name)
    return FloatProperty(
        name=tr(property_key("rich_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("rich_street_lamp", name, "description"),
            language,
        ),
        min=spec.minimum,
        max=spec.maximum,
        default=spec.default,
        subtype="DISTANCE",
        unit="LENGTH",
        precision=3,
    )


def _integer_property(name, language=ENGLISH):
    spec = _spec(name)
    return IntProperty(
        name=tr(property_key("rich_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("rich_street_lamp", name, "description"),
            language,
        ),
        min=int(spec.minimum),
        max=int(spec.maximum),
        default=int(spec.default),
    )


class BlenderToolRichStreetLampProperties(bpy.types.PropertyGroup):
    """Editable dimensions of the premium decorative street lamp."""

    total_height: _length_property("total_height")
    main_shaft_diameter: _length_property("main_shaft_diameter")
    lower_pole_diameter: _length_property("lower_pole_diameter")
    upper_pole_diameter: _length_property("upper_pole_diameter")
    base_width: _length_property("base_width")
    base_height: _length_property("base_height")
    base_steps: _integer_property("base_steps")
    detail_ring_count: _integer_property("detail_ring_count")
    arm_length: _length_property("arm_length")
    arm_thickness: _length_property("arm_thickness")
    arm_curvature: _length_property("arm_curvature")
    support_thickness: _length_property("support_thickness")
    lantern_width: _length_property("lantern_width")
    lantern_height: _length_property("lantern_height")
    lantern_depth: _length_property("lantern_depth")
    roof_overhang: _length_property("roof_overhang")
    glass_frame_thickness: _length_property("glass_frame_thickness")
    pole_sides: _integer_property("pole_sides")


def refresh_localized_metadata(language):
    for name, spec in RICH_STREET_LAMP_DIMENSION_SPECS.items():
        property_definition = (
            _integer_property(name, language)
            if spec.is_integer
            else _length_property(name, language)
        )
        setattr(BlenderToolRichStreetLampProperties, name, property_definition)


def get_rich_street_lamp_dimensions(context):
    """Return a detached rich street-lamp dimension snapshot."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    lamp_properties = getattr(tool_properties, "rich_street_lamp", None)
    if lamp_properties is None:
        raise RuntimeError("Rich street-lamp settings are not registered.")
    return RichStreetLampDimensions.from_properties(lamp_properties)
