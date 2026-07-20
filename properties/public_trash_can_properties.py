"""Validated parameters and Blender storage for the public trash can."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty

from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


FLARED_OPEN_TOP_VARIANT = "flared_open_top"
DEFAULT_TOTAL_HEIGHT = 1.00
DEFAULT_BODY_DIAMETER = 0.60
DEFAULT_UPPER_OUTER_DIAMETER = 0.68
DEFAULT_OPENING_DIAMETER = 0.48


@dataclass(frozen=True)
class PublicTrashCanParameterSpec:
    """Describe one stable trash-can input shared by RNA and the registry."""

    label: str
    description: str
    data_type: str
    default: object
    minimum: float | int | None = None
    maximum: float | int | None = None
    unit: str = "NONE"
    ui_group: str = "dimensions"
    visible_in_variants: tuple = ()


PUBLIC_TRASH_CAN_PARAMETER_SPECS = MappingProxyType(
    {
        "total_height": PublicTrashCanParameterSpec(
            "Gesamthöhe",
            "Gesamthöhe der Mülltonne in Metern",
            "FLOAT",
            DEFAULT_TOTAL_HEIGHT,
            0.75,
            1.40,
            "LENGTH",
        ),
        "body_diameter": PublicTrashCanParameterSpec(
            "Körperdurchmesser",
            "Außendurchmesser des geraden Lamellenkörpers",
            "FLOAT",
            DEFAULT_BODY_DIAMETER,
            0.42,
            0.85,
            "LENGTH",
        ),
        "upper_outer_diameter": PublicTrashCanParameterSpec(
            "Oberer Außendurchmesser",
            "Maximaler Außendurchmesser des oberen Abschlussrings",
            "FLOAT",
            DEFAULT_UPPER_OUTER_DIAMETER,
            0.50,
            1.00,
            "LENGTH",
        ),
        "opening_diameter": PublicTrashCanParameterSpec(
            "Öffnungsdurchmesser",
            "Freier Durchmesser der offenen Einwurföffnung",
            "FLOAT",
            DEFAULT_OPENING_DIAMETER,
            0.28,
            0.72,
            "LENGTH",
        ),
        "slat_count": PublicTrashCanParameterSpec(
            "Lamellenanzahl",
            "Ausgangsanzahl der radial verteilten Körperlamellen",
            "INTEGER",
            32,
            16,
            48,
            "COUNT",
            "slats",
        ),
        "slat_width": PublicTrashCanParameterSpec(
            "Lamellenbreite",
            "Tangentiale Breite einer Metalllamelle",
            "FLOAT",
            0.024,
            0.012,
            0.045,
            "LENGTH",
            "slats",
        ),
        "slat_depth": PublicTrashCanParameterSpec(
            "Lamellentiefe",
            "Radiale Tiefe einer Metalllamelle",
            "FLOAT",
            0.018,
            0.010,
            0.040,
            "LENGTH",
            "slats",
        ),
        "base_height": PublicTrashCanParameterSpec(
            "Sockelhöhe",
            "Gesamthöhe der unteren Stand- und Ringzone",
            "FLOAT",
            0.080,
            0.040,
            0.160,
            "LENGTH",
            "rings",
        ),
        "base_ring_thickness": PublicTrashCanParameterSpec(
            "Sockelringstärke",
            "Radiale Materialstärke des unteren Sockelrings",
            "FLOAT",
            0.035,
            0.020,
            0.070,
            "LENGTH",
            "rings",
        ),
        "top_ring_thickness": PublicTrashCanParameterSpec(
            "Oberringstärke",
            "Vertikale Stärke des breiten oberen Abschlussrings",
            "FLOAT",
            0.055,
            0.030,
            0.100,
            "LENGTH",
            "rings",
        ),
        "flared_height": PublicTrashCanParameterSpec(
            "Höhe der Aufweitung",
            "Höhe des nach außen geneigten oberen Lamellenbereichs",
            "FLOAT",
            0.200,
            0.120,
            0.300,
            "LENGTH",
            "upper",
        ),
        "flare_angle": PublicTrashCanParameterSpec(
            "Aufweitungswinkel (°)",
            "Neigung der oberen Streben gegenüber der Vertikalen",
            "FLOAT",
            8.5,
            3.0,
            18.0,
            "ANGLE_DEGREES",
            "upper",
        ),
        "inner_liner": PublicTrashCanParameterSpec(
            "Innenbehälter",
            "Erzeugt den dunklen, oben offenen Innenbehälter",
            "BOOLEAN",
            True,
            ui_group="liner",
        ),
        "liner_wall_thickness": PublicTrashCanParameterSpec(
            "Innenbehälter-Wandstärke",
            "Wand- und Bodenstärke des Innenbehälters",
            "FLOAT",
            0.012,
            0.006,
            0.025,
            "LENGTH",
            "liner",
        ),
        "liner_depth": PublicTrashCanParameterSpec(
            "Innenbehältertiefe",
            "Vertikale Tiefe des Innenbehälters unter seinem oberen Rand",
            "FLOAT",
            0.760,
            0.450,
            1.050,
            "LENGTH",
            "liner",
        ),
    }
)
PUBLIC_TRASH_CAN_PARAMETER_NAMES = tuple(PUBLIC_TRASH_CAN_PARAMETER_SPECS)


@dataclass(frozen=True)
class PublicTrashCanParameters:
    """Validated immutable trash-can inputs in meters and degrees."""

    total_height: float
    body_diameter: float
    upper_outer_diameter: float
    opening_diameter: float
    slat_count: int
    slat_width: float
    slat_depth: float
    base_height: float
    base_ring_thickness: float
    top_ring_thickness: float
    flared_height: float
    flare_angle: float
    inner_liner: bool
    liner_wall_thickness: float
    liner_depth: float

    def __post_init__(self):
        for name, spec in PUBLIC_TRASH_CAN_PARAMETER_SPECS.items():
            value = getattr(self, name)
            if spec.data_type == "BOOLEAN":
                if not isinstance(value, bool):
                    raise TypeError(f"Trash-can value '{name}' must be boolean.")
                continue
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Trash-can value '{name}' must be numeric.")
            if spec.data_type == "INTEGER" and not isinstance(value, int):
                raise TypeError(f"Trash-can value '{name}' must be an integer.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Trash-can value '{name}' must be finite.")
            if not float(spec.minimum) <= numeric_value <= float(spec.maximum):
                raise ValueError(
                    f"Trash-can value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        upper_radius = self.upper_outer_diameter * 0.5
        body_radius = self.body_diameter * 0.5
        opening_radius = self.opening_diameter * 0.5
        liner_outer_radius = opening_radius + self.liner_wall_thickness
        body_slat_inner_radius = body_radius - self.slat_depth
        body_zone = (
            self.total_height
            - self.base_height
            - self.flared_height
            - self.top_ring_thickness
        )
        if body_zone < 0.28:
            raise ValueError("Total height leaves insufficient straight body height.")
        if self.opening_diameter >= self.upper_outer_diameter - 0.06:
            raise ValueError("Opening diameter leaves insufficient top-ring material.")
        if self.body_diameter + 0.04 > self.upper_outer_diameter:
            raise ValueError("Upper outer diameter is too small for body and base.")
        if liner_outer_radius + 0.012 >= body_slat_inner_radius:
            raise ValueError("Inner liner would intersect the radial body slats.")
        if self.liner_wall_thickness >= opening_radius * 0.22:
            raise ValueError("Inner-liner wall thickness would invert the opening.")
        if self.liner_depth >= self.total_height - self.base_height * 0.35:
            raise ValueError("Inner liner would extend through the bottom assembly.")
        if self.base_ring_thickness >= body_radius * 0.32:
            raise ValueError("Base-ring thickness is excessive for the body radius.")

        slat_radius = body_radius - self.slat_depth * 0.5
        occupied = self.slat_count * self.slat_width
        if occupied > math.tau * slat_radius * 0.72:
            raise ValueError("Slat count and width leave insufficient visible gaps.")

        upper_slat_center = (
            slat_radius
            + math.tan(math.radians(self.flare_angle)) * self.flared_height
        )
        upper_slat_outer = (
            upper_slat_center
            + self.slat_depth * 0.5 * math.cos(math.radians(self.flare_angle))
        )
        if upper_slat_outer > upper_radius - 0.004:
            raise ValueError("Flared slats do not fit beneath the upper ring.")

    def validate_for_variant(self, variant):
        if variant != FLARED_OPEN_TOP_VARIANT:
            raise ValueError(f"Unknown public trash-can variant: {variant!r}.")
        return self

    def overall_dimensions(self, variant=FLARED_OPEN_TOP_VARIANT):
        self.validate_for_variant(variant)
        return {
            "width": self.upper_outer_diameter,
            "depth": self.upper_outer_diameter,
            "height": self.total_height,
        }

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Public trash-can properties are not available.")
        values = {}
        for name, spec in PUBLIC_TRASH_CAN_PARAMETER_SPECS.items():
            value = getattr(properties, name)
            if spec.data_type == "BOOLEAN":
                values[name] = bool(value)
            elif spec.data_type == "INTEGER":
                values[name] = int(value)
            else:
                values[name] = float(value)
        return cls(**values)


def _spec(name):
    return PUBLIC_TRASH_CAN_PARAMETER_SPECS[name]


def _float_property(name, language=ENGLISH):
    spec = _spec(name)
    return FloatProperty(
        name=tr(property_key("public_trash_can", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("public_trash_can", name, "description"),
            language,
        ),
        min=float(spec.minimum),
        max=float(spec.maximum),
        default=float(spec.default),
        subtype="DISTANCE" if spec.unit == "LENGTH" else "NONE",
        unit="LENGTH" if spec.unit == "LENGTH" else "NONE",
        precision=3,
    )


def _integer_property(name, language=ENGLISH):
    spec = _spec(name)
    return IntProperty(
        name=tr(property_key("public_trash_can", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("public_trash_can", name, "description"),
            language,
        ),
        min=int(spec.minimum),
        max=int(spec.maximum),
        default=int(spec.default),
    )


def _boolean_property(name, language=ENGLISH):
    spec = _spec(name)
    return BoolProperty(
        name=tr(property_key("public_trash_can", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("public_trash_can", name, "description"),
            language,
        ),
        default=bool(spec.default),
    )


class BlenderToolPublicTrashCanProperties(bpy.types.PropertyGroup):
    """Editable parameters for the registered public trash can."""

    total_height: _float_property("total_height")
    body_diameter: _float_property("body_diameter")
    upper_outer_diameter: _float_property("upper_outer_diameter")
    opening_diameter: _float_property("opening_diameter")
    slat_count: _integer_property("slat_count")
    slat_width: _float_property("slat_width")
    slat_depth: _float_property("slat_depth")
    base_height: _float_property("base_height")
    base_ring_thickness: _float_property("base_ring_thickness")
    top_ring_thickness: _float_property("top_ring_thickness")
    flared_height: _float_property("flared_height")
    flare_angle: _float_property("flare_angle")
    inner_liner: _boolean_property("inner_liner")
    liner_wall_thickness: _float_property("liner_wall_thickness")
    liner_depth: _float_property("liner_depth")


def refresh_localized_metadata(language):
    factories = {
        "FLOAT": _float_property,
        "INTEGER": _integer_property,
        "BOOLEAN": _boolean_property,
    }
    for name, spec in PUBLIC_TRASH_CAN_PARAMETER_SPECS.items():
        setattr(
            BlenderToolPublicTrashCanProperties,
            name,
            factories[spec.data_type](name, language),
        )


def get_public_trash_can_parameters(context):
    """Return the detached public-trash-can parameter snapshot."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    properties = getattr(tool_properties, "public_trash_can", None)
    if properties is None:
        raise RuntimeError("Public trash-can settings are not registered.")
    return PublicTrashCanParameters.from_properties(properties)
