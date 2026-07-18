"""Validated, generator-independent fine tuning for material profiles."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType


@dataclass(frozen=True)
class MaterialTuningSpec:
    """Describe one deliberately constrained scalar tuning control."""

    label: str
    description: str
    minimum: float
    maximum: float
    default: float


MATERIAL_TUNING_SPECS = MappingProxyType(
    {
        "metal_hue_shift": MaterialTuningSpec(
            "Metall-Farbton",
            "Begrenzt den Farbton des Metallprofils auf eine kleine Abweichung",
            -0.08,
            0.08,
            0.0,
        ),
        "metal_brightness": MaterialTuningSpec(
            "Metall-Helligkeit",
            "Skaliert die Helligkeit des Metallprofils in engem Rahmen",
            0.75,
            1.25,
            1.0,
        ),
        "roughness_offset": MaterialTuningSpec(
            "Roughness Offset",
            "Kleine gemeinsame Abweichung der Metall-Roughness",
            -0.20,
            0.20,
            0.0,
        ),
        "metallic_offset": MaterialTuningSpec(
            "Metallic Offset",
            "Kleine gemeinsame Abweichung der Metallwirkung",
            -0.20,
            0.20,
            0.0,
        ),
        "surface_structure_strength": MaterialTuningSpec(
            "Oberflächenstruktur-Stärke",
            "Skaliert die profiltypische subtile Roughness-Variation",
            0.0,
            1.0,
            1.0,
        ),
        "glass_roughness_offset": MaterialTuningSpec(
            "Glas-Roughness",
            "Kleine Abweichung der profiltypischen Glas-Roughness",
            -0.20,
            0.20,
            0.0,
        ),
        "glass_transmission_offset": MaterialTuningSpec(
            "Glas-Transmission",
            "Kleine Abweichung der profiltypischen Glas-Transmission",
            -0.20,
            0.20,
            0.0,
        ),
        "emission_strength_scale": MaterialTuningSpec(
            "Emissionsstärke",
            "Skaliert die profiltypische Emissionsstärke ohne Flackern",
            0.50,
            1.50,
            1.0,
        ),
        "wood_brightness": MaterialTuningSpec(
            "Holz-Helligkeit",
            "Skaliert die Helligkeit des Holzprofils in kontrolliertem Rahmen",
            0.65,
            1.35,
            1.0,
        ),
        "wood_saturation": MaterialTuningSpec(
            "Holz-Sättigung",
            "Skaliert die Sättigung des Holzprofils",
            0.50,
            1.50,
            1.0,
        ),
        "wood_roughness_offset": MaterialTuningSpec(
            "Holz-Rauheit",
            "Kleine Abweichung der profiltypischen Holz-Rauheit",
            -0.20,
            0.20,
            0.0,
        ),
        "wood_grain_strength": MaterialTuningSpec(
            "Maserungsstärke",
            "Skaliert den Kontrast der prozeduralen Holzmaserung",
            0.0,
            2.0,
            1.0,
        ),
        "wood_grain_scale": MaterialTuningSpec(
            "Maserungsskalierung",
            "Skaliert die prozedurale Holzmaserung",
            0.50,
            2.0,
            1.0,
        ),
        "wood_bump_strength": MaterialTuningSpec(
            "Holz-Bump-Stärke",
            "Skaliert das subtile Relief der Holzmaserung",
            0.0,
            2.0,
            1.0,
        ),
        "wood_aging": MaterialTuningSpec(
            "Holz-Alterung",
            "Fügt kontrollierte Abdunklung und Rauheit hinzu",
            0.0,
            1.0,
            0.0,
        ),
    }
)

LIGHT_COLOR_LABEL = "Lichtfarbe"
LIGHT_COLOR_DESCRIPTION = (
    "Begrenzt getönter Multiplikator für die profiltypische Lichtfarbe"
)
LIGHT_COLOR_MINIMUM = 0.75
LIGHT_COLOR_MAXIMUM = 1.0
LIGHT_COLOR_DEFAULT = (1.0, 1.0, 1.0, 1.0)


@dataclass(frozen=True)
class MaterialTuningConfig:
    """Detached tuning snapshot consumed by the material factory."""

    metal_hue_shift: float = 0.0
    metal_brightness: float = 1.0
    roughness_offset: float = 0.0
    metallic_offset: float = 0.0
    surface_structure_strength: float = 1.0
    glass_roughness_offset: float = 0.0
    glass_transmission_offset: float = 0.0
    light_color: tuple = LIGHT_COLOR_DEFAULT
    emission_strength_scale: float = 1.0
    wood_brightness: float = 1.0
    wood_saturation: float = 1.0
    wood_roughness_offset: float = 0.0
    wood_grain_strength: float = 1.0
    wood_grain_scale: float = 1.0
    wood_bump_strength: float = 1.0
    wood_aging: float = 0.0

    def __post_init__(self):
        for name, spec in MATERIAL_TUNING_SPECS.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Material tuning value '{name}' must be numeric.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Material tuning value '{name}' must be finite.")
            if not spec.minimum <= numeric_value <= spec.maximum:
                raise ValueError(
                    f"Material tuning value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        if not isinstance(self.light_color, tuple) or len(self.light_color) != 4:
            raise TypeError("light_color must be an RGBA tuple.")
        for channel in self.light_color:
            if isinstance(channel, bool) or not isinstance(channel, Real):
                raise TypeError("light_color channels must be numeric.")
            numeric_channel = float(channel)
            if (
                not math.isfinite(numeric_channel)
                or not LIGHT_COLOR_MINIMUM <= numeric_channel <= LIGHT_COLOR_MAXIMUM
            ):
                raise ValueError(
                    "light_color channels must stay inside the constrained range."
                )

    @classmethod
    def from_properties(cls, properties):
        """Create an immutable snapshot from Blender property storage."""
        if properties is None:
            raise ValueError("Material tuning properties are not available.")
        values = {
            name: float(getattr(properties, name))
            for name in MATERIAL_TUNING_SPECS
        }
        values["light_color"] = tuple(float(value) for value in properties.light_color)
        return cls(**values)

    def as_dict(self):
        values = {name: getattr(self, name) for name in MATERIAL_TUNING_SPECS}
        values["light_color"] = self.light_color
        return values


DEFAULT_MATERIAL_TUNING = MaterialTuningConfig()
