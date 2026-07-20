"""Dimensions and Blender properties for the classic street-lamp generator."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

import bpy
from bpy.props import FloatProperty, IntProperty

from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


@dataclass(frozen=True)
class ClassicStreetLampDimensionSpec:
    """Describe one editable classic street-lamp dimension."""

    label: str
    description: str
    minimum: float
    maximum: float
    default: float
    is_integer: bool = False


CLASSIC_STREET_LAMP_DIMENSION_SPECS = MappingProxyType(
    {
        "total_height": ClassicStreetLampDimensionSpec(
            "Gesamthöhe",
            "Gesamthöhe der Classic Street Lamp in Metern",
            3.0,
            12.0,
            5.8,
        ),
        "pole_bottom_diameter": ClassicStreetLampDimensionSpec(
            "Pfahldicke unten",
            "Durchmesser des Pfahls am Standfuß in Metern",
            0.10,
            0.45,
            0.20,
        ),
        "pole_top_diameter": ClassicStreetLampDimensionSpec(
            "Pfahldicke oben",
            "Durchmesser des Pfahls am Leuchtenkopf in Metern",
            0.07,
            0.30,
            0.14,
        ),
        "base_width": ClassicStreetLampDimensionSpec(
            "Standfußbreite",
            "Maximale Breite des stabilen Standfußes in Metern",
            0.26,
            0.90,
            0.46,
        ),
        "base_height": ClassicStreetLampDimensionSpec(
            "Standfußhöhe",
            "Gesamthöhe des Standfußes in Metern",
            0.14,
            0.60,
            0.32,
        ),
        "head_length": ClassicStreetLampDimensionSpec(
            "Kopflänge",
            "Gesamtlänge des horizontalen Leuchtenkopfes in Metern",
            0.55,
            2.20,
            1.15,
        ),
        "head_width": ClassicStreetLampDimensionSpec(
            "Kopfbreite",
            "Maximale Breite des Leuchtenkopfes in Metern",
            0.18,
            0.70,
            0.36,
        ),
        "head_height": ClassicStreetLampDimensionSpec(
            "Kopfhöhe",
            "Maximale Bauhöhe des Leuchtenkopfes in Metern",
            0.08,
            0.36,
            0.21,
        ),
        "head_overhang": ClassicStreetLampDimensionSpec(
            "Kopfauskragung",
            "Abstand vom Pfahlzentrum bis zur vorderen Kopfkante in Metern",
            0.35,
            2.00,
            0.98,
        ),
        "light_panel_length": ClassicStreetLampDimensionSpec(
            "LED-Panel-Länge",
            "Länge des eingelassenen LED-Lichtfeldes in Metern",
            0.25,
            1.70,
            0.80,
        ),
        "light_panel_width": ClassicStreetLampDimensionSpec(
            "LED-Panel-Breite",
            "Breite des eingelassenen LED-Lichtfeldes in Metern",
            0.08,
            0.52,
            0.22,
        ),
        "pole_sides": ClassicStreetLampDimensionSpec(
            "Pfahlseiten",
            "Grundlegende Seitenzahl des Pfahlquerschnitts",
            8,
            32,
            18,
            True,
        ),
    }
)
CLASSIC_STREET_LAMP_DIMENSION_NAMES = tuple(
    CLASSIC_STREET_LAMP_DIMENSION_SPECS
)


@dataclass(frozen=True)
class ClassicStreetLampDimensions:
    """Validated, immutable dimensions for a classic street lamp in meters."""

    total_height: float
    pole_bottom_diameter: float
    pole_top_diameter: float
    base_width: float
    base_height: float
    head_length: float
    head_width: float
    head_height: float
    head_overhang: float
    light_panel_length: float
    light_panel_width: float
    pole_sides: int

    def __post_init__(self):
        for name, spec in CLASSIC_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Classic street-lamp value '{name}' must be numeric.")
            if spec.is_integer and not isinstance(value, int):
                raise TypeError(
                    f"Classic street-lamp value '{name}' must be an integer."
                )
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(
                    f"Classic street-lamp value '{name}' must be finite."
                )
            if not spec.minimum <= numeric_value <= spec.maximum:
                raise ValueError(
                    f"Classic street-lamp value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        if self.pole_top_diameter > self.pole_bottom_diameter:
            raise ValueError("The upper pole diameter cannot exceed the lower one.")
        if self.base_width < self.pole_bottom_diameter * 1.50:
            raise ValueError("The base must be at least 1.5 times the pole diameter.")
        if self.base_height >= self.total_height * 0.20:
            raise ValueError("The base is too tall for the selected total height.")
        if not self.head_length * 0.55 <= self.head_overhang <= self.head_length * 0.95:
            raise ValueError(
                "Head overhang must be between 55% and 95% of head length."
            )
        if self.light_panel_length > self.head_length * 0.80:
            raise ValueError("LED panel length cannot exceed 80% of head length.")
        if self.light_panel_width > self.head_width * 0.82:
            raise ValueError("LED panel width cannot exceed 82% of head width.")
        if self.head_height >= self.total_height * 0.12:
            raise ValueError("The luminaire head is too tall for the selected height.")

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Classic street-lamp properties are not available.")
        values = {}
        for name, spec in CLASSIC_STREET_LAMP_DIMENSION_SPECS.items():
            value = getattr(properties, name)
            values[name] = int(value) if spec.is_integer else float(value)
        return cls(**values)


def _spec(name):
    return CLASSIC_STREET_LAMP_DIMENSION_SPECS[name]


def _length_property(name, language=ENGLISH):
    spec = _spec(name)
    return FloatProperty(
        name=tr(property_key("classic_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("classic_street_lamp", name, "description"),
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
        name=tr(property_key("classic_street_lamp", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("classic_street_lamp", name, "description"),
            language,
        ),
        min=int(spec.minimum),
        max=int(spec.maximum),
        default=int(spec.default),
    )


class BlenderToolClassicStreetLampProperties(bpy.types.PropertyGroup):
    """Editable dimensions of the classic municipal street lamp."""

    total_height: _length_property("total_height")
    pole_bottom_diameter: _length_property("pole_bottom_diameter")
    pole_top_diameter: _length_property("pole_top_diameter")
    base_width: _length_property("base_width")
    base_height: _length_property("base_height")
    head_length: _length_property("head_length")
    head_width: _length_property("head_width")
    head_height: _length_property("head_height")
    head_overhang: _length_property("head_overhang")
    light_panel_length: _length_property("light_panel_length")
    light_panel_width: _length_property("light_panel_width")
    pole_sides: _integer_property("pole_sides")


def refresh_localized_metadata(language):
    for name, spec in CLASSIC_STREET_LAMP_DIMENSION_SPECS.items():
        property_definition = (
            _integer_property(name, language)
            if spec.is_integer
            else _length_property(name, language)
        )
        setattr(BlenderToolClassicStreetLampProperties, name, property_definition)


def get_classic_street_lamp_dimensions(context):
    """Return a detached classic street-lamp dimension snapshot."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    lamp_properties = getattr(tool_properties, "classic_street_lamp", None)
    if lamp_properties is None:
        raise RuntimeError("Classic street-lamp settings are not registered.")
    return ClassicStreetLampDimensions.from_properties(lamp_properties)
