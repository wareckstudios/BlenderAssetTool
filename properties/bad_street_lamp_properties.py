"""Dimensions and Blender properties for the bad street-lamp generator."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

import bpy
from bpy.props import FloatProperty, IntProperty

from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


@dataclass(frozen=True)
class BadStreetLampDimensionSpec:
    """Describe one editable bad street-lamp dimension."""

    label: str
    description: str
    minimum: float
    maximum: float
    default: float
    is_integer: bool = False


BAD_STREET_LAMP_DIMENSION_SPECS = MappingProxyType(
    {
        "total_height": BadStreetLampDimensionSpec(
            "Gesamthöhe", "Gesamthöhe der Bad Street Lamp in Metern", 3.0, 10.0, 5.20
        ),
        "pole_bottom_diameter": BadStreetLampDimensionSpec(
            "Pfahldicke unten", "Pfahldurchmesser am Standfuß in Metern", 0.07, 0.30, 0.145
        ),
        "pole_top_diameter": BadStreetLampDimensionSpec(
            "Pfahldicke oben", "Pfahldurchmesser am Leuchtenkopf in Metern", 0.05, 0.24, 0.105
        ),
        "base_width": BadStreetLampDimensionSpec(
            "Standfußbreite", "Maximale Standfußbreite in Metern", 0.16, 0.65, 0.26
        ),
        "base_height": BadStreetLampDimensionSpec(
            "Standfußhöhe", "Gesamthöhe des einfachen Standfußes in Metern", 0.08, 0.45, 0.14
        ),
        "straight_height": BadStreetLampDimensionSpec(
            "Gerade Pfahlhöhe", "Höhe des geraden Pfahlbereichs vor der Kurve in Metern", 2.20, 8.50, 4.30
        ),
        "curve_radius": BadStreetLampDimensionSpec(
            "Kurvenradius", "Nomineller Radius des weich gebogenen oberen Pfahls in Metern", 0.20, 1.50, 0.52
        ),
        "horizontal_overhang": BadStreetLampDimensionSpec(
            "Horizontale Auskragung", "Horizontaler Abstand vom Pfahlzentrum zum Kopfanschluss in Metern", 0.25, 1.80, 0.58
        ),
        "head_length": BadStreetLampDimensionSpec(
            "Kopflänge", "Länge des älteren ovalen Metallgehäuses in Metern", 0.35, 1.20, 0.62
        ),
        "head_width": BadStreetLampDimensionSpec(
            "Kopfbreite", "Maximale Breite des älteren Metallgehäuses in Metern", 0.20, 0.60, 0.34
        ),
        "head_height": BadStreetLampDimensionSpec(
            "Kopfhöhe", "Bauhöhe des oberen Metallgehäuses in Metern", 0.12, 0.40, 0.20
        ),
        "glass_dome_length": BadStreetLampDimensionSpec(
            "Glaskuppel-Länge", "Länge der ovalen Glaskuppel an der Unterseite in Metern", 0.18, 0.95, 0.44
        ),
        "glass_dome_height": BadStreetLampDimensionSpec(
            "Glaskuppel-Höhe", "Sichtbare Tiefe der gewölbten Glaskuppel in Metern", 0.05, 0.28, 0.11
        ),
        "pole_sides": BadStreetLampDimensionSpec(
            "Pfahlseiten", "Grundlegende Seitenzahl des Pfahlquerschnitts", 8, 32, 12, True
        ),
    }
)
BAD_STREET_LAMP_DIMENSION_NAMES = tuple(BAD_STREET_LAMP_DIMENSION_SPECS)


@dataclass(frozen=True)
class BadStreetLampDimensions:
    """Validated, immutable dimensions for a bad street lamp in meters."""

    total_height: float
    pole_bottom_diameter: float
    pole_top_diameter: float
    base_width: float
    base_height: float
    straight_height: float
    curve_radius: float
    horizontal_overhang: float
    head_length: float
    head_width: float
    head_height: float
    glass_dome_length: float
    glass_dome_height: float
    pole_sides: int

    def __post_init__(self):
        for name, spec in BAD_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Bad street-lamp value '{name}' must be numeric.")
            if spec.is_integer and not isinstance(value, int):
                raise TypeError(f"Bad street-lamp value '{name}' must be an integer.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Bad street-lamp value '{name}' must be finite.")
            if not spec.minimum <= numeric_value <= spec.maximum:
                raise ValueError(
                    f"Bad street-lamp value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        if self.pole_top_diameter > self.pole_bottom_diameter:
            raise ValueError("The upper pole diameter cannot exceed the lower one.")
        if self.base_width < self.pole_bottom_diameter * 1.45:
            raise ValueError("The base must be at least 1.45 times the pole diameter.")
        if self.base_height >= self.total_height * 0.16:
            raise ValueError("The base is too tall for the selected total height.")
        if not self.base_height + 1.0 < self.straight_height:
            raise ValueError("The straight pole section is too short.")
        minimum_curve_height = self.curve_radius * 0.55 + self.head_height
        if self.straight_height + minimum_curve_height >= self.total_height:
            raise ValueError("The straight pole and curve leave insufficient head clearance.")
        if self.glass_dome_length > self.head_length * 0.82:
            raise ValueError("Glass dome length cannot exceed 82% of head length.")
        if self.glass_dome_height > self.head_height * 0.85:
            raise ValueError("Glass dome height cannot exceed 85% of head height.")
        if self.head_height >= self.total_height * 0.10:
            raise ValueError("The luminaire head is too tall for the selected height.")

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Bad street-lamp properties are not available.")
        values = {}
        for name, spec in BAD_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(properties, name)
            values[name] = int(value) if spec.is_integer else float(value)
        return cls(**values)


def _spec(name):
    return BAD_STREET_LAMP_DIMENSION_SPECS[name]


def _length_property(name, language=ENGLISH):
    spec = _spec(name)
    return FloatProperty(
        name=tr(property_key("bad_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("bad_street_lamp", name, "description"),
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
        name=tr(property_key("bad_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("bad_street_lamp", name, "description"),
            language,
        ),
        min=int(spec.minimum),
        max=int(spec.maximum),
        default=int(spec.default),
    )


class BlenderToolBadStreetLampProperties(bpy.types.PropertyGroup):
    """Editable dimensions of the inexpensive curved street lamp."""

    total_height: _length_property("total_height")
    pole_bottom_diameter: _length_property("pole_bottom_diameter")
    pole_top_diameter: _length_property("pole_top_diameter")
    base_width: _length_property("base_width")
    base_height: _length_property("base_height")
    straight_height: _length_property("straight_height")
    curve_radius: _length_property("curve_radius")
    horizontal_overhang: _length_property("horizontal_overhang")
    head_length: _length_property("head_length")
    head_width: _length_property("head_width")
    head_height: _length_property("head_height")
    glass_dome_length: _length_property("glass_dome_length")
    glass_dome_height: _length_property("glass_dome_height")
    pole_sides: _integer_property("pole_sides")


def refresh_localized_metadata(language):
    for name, spec in BAD_STREET_LAMP_DIMENSION_SPECS.items():
        property_definition = (
            _integer_property(name, language)
            if spec.is_integer
            else _length_property(name, language)
        )
        setattr(BlenderToolBadStreetLampProperties, name, property_definition)


def get_bad_street_lamp_dimensions(context):
    """Return a detached bad street-lamp dimension snapshot."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    lamp_properties = getattr(tool_properties, "bad_street_lamp", None)
    if lamp_properties is None:
        raise RuntimeError("Bad street-lamp settings are not registered.")
    return BadStreetLampDimensions.from_properties(lamp_properties)
