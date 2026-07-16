"""Pure-Python style values consumed by BlenderTool generators."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType


SCENE_PROPERTY_NAME = "blender_tool"
DEFAULT_STYLE_PRESET = "GROUNDED_STYLIZED"


@dataclass(frozen=True)
class StyleParameterSpec:
    """Describe one shared style parameter and its valid range."""

    label: str
    description: str
    minimum: float
    maximum: float
    is_integer: bool = False


STYLE_PARAMETER_SPECS = MappingProxyType(
    {
        "detail_level": StyleParameterSpec(
            "Detailgrad",
            "Allgemeiner Umfang kleiner und mittlerer Geometriedetails",
            0.0,
            1.0,
        ),
        "proportion_realism": StyleParameterSpec(
            "Proportionsrealismus",
            "Nähe der Hauptproportionen zu realen Vorbildern",
            0.0,
            1.0,
        ),
        "shape_exaggeration": StyleParameterSpec(
            "Formüberzeichnung",
            "Stärke bewusst betonter oder vereinfachter Silhouetten",
            0.0,
            1.0,
        ),
        "bevel_width": StyleParameterSpec(
            "Bevel-Breite",
            "Gemeinsame Basisbreite in Blender-Einheiten; Generatoren dürfen sie maßstabsbezogen anpassen",
            0.0,
            0.25,
        ),
        "bevel_segments": StyleParameterSpec(
            "Bevel-Segmente",
            "Segmentzahl für gemeinsame Kantenrundungen",
            1,
            8,
            True,
        ),
        "geometry_smoothness": StyleParameterSpec(
            "Geometrieglätte",
            "Zielwert für Rundungen und gleichmäßige Formübergänge",
            0.0,
            1.0,
        ),
        "polygon_density": StyleParameterSpec(
            "Polygondichte",
            "Allgemeines Geometriebudget für Kurven und Detailflächen",
            0.0,
            1.0,
        ),
        "edge_sharpness": StyleParameterSpec(
            "Kantenschärfe",
            "Balance zwischen klaren Kanten und weicheren Übergängen",
            0.0,
            1.0,
        ),
        "base_saturation": StyleParameterSpec(
            "Grundsättigung",
            "Generatorübergreifender Multiplikator für die Farbsättigung",
            0.0,
            1.5,
        ),
        "surface_roughness": StyleParameterSpec(
            "Oberflächenrauheit",
            "Gemeinsamer Ausgangswert für die Materialrauheit",
            0.0,
            1.0,
        ),
        "metallic_strength": StyleParameterSpec(
            "Metallstärke",
            "Maximale metallische Wirkung für dafür geeignete Materialien",
            0.0,
            1.0,
        ),
        "wear_amount": StyleParameterSpec(
            "Verschleiß",
            "Menge bewusst hinzugefügter Abnutzung und Alterung",
            0.0,
            1.0,
        ),
    }
)
STYLE_PARAMETER_NAMES = tuple(STYLE_PARAMETER_SPECS)


@dataclass(frozen=True)
class StyleConfig:
    """Validated, immutable style snapshot for generator logic."""

    detail_level: float
    proportion_realism: float
    shape_exaggeration: float
    bevel_width: float
    bevel_segments: int
    geometry_smoothness: float
    polygon_density: float
    edge_sharpness: float
    base_saturation: float
    surface_roughness: float
    metallic_strength: float
    wear_amount: float

    def __post_init__(self):
        for name, spec in STYLE_PARAMETER_SPECS.items():
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Style value '{name}' must be numeric.")
            if spec.is_integer and not isinstance(value, int):
                raise TypeError(f"Style value '{name}' must be an integer.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Style value '{name}' must be finite.")
            if not spec.minimum <= numeric_value <= spec.maximum:
                raise ValueError(
                    f"Style value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

    @classmethod
    def from_properties(cls, style_properties):
        """Create a detached style snapshot from Blender properties."""
        if style_properties is None:
            raise ValueError("Style properties are not available.")

        values = {}
        for name, spec in STYLE_PARAMETER_SPECS.items():
            value = getattr(style_properties, name)
            values[name] = int(value) if spec.is_integer else float(value)
        return cls(**values)

    def as_dict(self):
        """Return the style values keyed by their stable parameter names."""
        return {name: getattr(self, name) for name in STYLE_PARAMETER_NAMES}


@dataclass(frozen=True)
class StylePreset:
    """Name and immutable values of a selectable style preset."""

    identifier: str
    name: str
    description: str
    config: StyleConfig


_STYLE_PRESET_SEQUENCE = (
    StylePreset(
        "GROUNDED_STYLIZED",
        "Grounded Stylized",
        "Realistische Proportionen mit kontrollierter stilisierter Vereinfachung",
        StyleConfig(
            detail_level=0.65,
            proportion_realism=0.85,
            shape_exaggeration=0.15,
            bevel_width=0.04,
            bevel_segments=3,
            geometry_smoothness=0.70,
            polygon_density=0.65,
            edge_sharpness=0.55,
            base_saturation=0.90,
            surface_roughness=0.62,
            metallic_strength=0.75,
            wear_amount=0.05,
        ),
    ),
    StylePreset(
        "MORE_REALISTIC",
        "More Realistic",
        "Höhere geometrische Genauigkeit und zurückhaltende Stilisierung",
        StyleConfig(
            detail_level=0.90,
            proportion_realism=0.98,
            shape_exaggeration=0.04,
            bevel_width=0.02,
            bevel_segments=4,
            geometry_smoothness=0.88,
            polygon_density=0.90,
            edge_sharpness=0.72,
            base_saturation=0.80,
            surface_roughness=0.52,
            metallic_strength=0.95,
            wear_amount=0.08,
        ),
    ),
    StylePreset(
        "MORE_SIMPLIFIED",
        "More Simplified",
        "Reduzierte Geometrie mit klareren und stärker betonten Formen",
        StyleConfig(
            detail_level=0.35,
            proportion_realism=0.70,
            shape_exaggeration=0.28,
            bevel_width=0.07,
            bevel_segments=2,
            geometry_smoothness=0.45,
            polygon_density=0.35,
            edge_sharpness=0.38,
            base_saturation=1.00,
            surface_roughness=0.70,
            metallic_strength=0.55,
            wear_amount=0.02,
        ),
    ),
)

STYLE_PRESETS = MappingProxyType(
    {preset.identifier: preset for preset in _STYLE_PRESET_SEQUENCE}
)


def get_preset_config(preset_identifier):
    """Return one preset configuration or raise a useful error."""
    try:
        return STYLE_PRESETS[preset_identifier].config
    except KeyError as exc:
        raise ValueError(f"Unknown style preset: {preset_identifier}") from exc


def get_style_settings(context):
    """Return an immutable style snapshot for the current Blender scene."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")

    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    style_properties = getattr(tool_properties, "style", None)
    if style_properties is None:
        raise RuntimeError("BlenderTool style settings are not registered.")
    return StyleConfig.from_properties(style_properties)
