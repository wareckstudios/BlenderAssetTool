"""Validated parameters and Blender storage for the park-bench family."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty

from ..styles.style_config import SCENE_PROPERTY_NAME
from ..utils.localization import ENGLISH, UI_TRANSLATION_CONTEXT, property_key, tr


SLATTED_BACK_VARIANT = "slatted_back"
BACKLESS_VARIANT = "backless"
SLATTED_BACK_DEPTH = 0.60
BACKLESS_DEPTH = 0.45
BACKREST_HEIGHT = 0.40


@dataclass(frozen=True)
class ParkBenchParameterSpec:
    """Describe one stable park-bench input shared by RNA and the registry."""

    label: str
    description: str
    data_type: str
    default: object
    minimum: float | int | None = None
    maximum: float | int | None = None
    unit: str = "NONE"
    ui_group: str = "dimensions"
    visible_in_variants: tuple = ()


PARK_BENCH_PARAMETER_SPECS = MappingProxyType(
    {
        "total_width": ParkBenchParameterSpec(
            "Gesamtbreite",
            "Gesamtbreite der Bank in Metern",
            "FLOAT",
            1.80,
            0.90,
            3.00,
            "LENGTH",
        ),
        "seat_height": ParkBenchParameterSpec(
            "Sitzhöhe",
            "Höhe der Sitzoberkante über dem Boden in Metern",
            "FLOAT",
            0.45,
            0.34,
            0.58,
            "LENGTH",
        ),
        "seat_depth": ParkBenchParameterSpec(
            "Sitztiefe",
            "Nutzbare Tiefe der Sitzfläche in Metern",
            "FLOAT",
            0.45,
            0.34,
            0.62,
            "LENGTH",
        ),
        "slat_thickness": ParkBenchParameterSpec(
            "Lattenstärke",
            "Materialstärke der Holzlatten in Metern",
            "FLOAT",
            0.035,
            0.020,
            0.075,
            "LENGTH",
            "slats",
        ),
        "slat_width": ParkBenchParameterSpec(
            "Lattenbreite",
            "Breite einer Sitz- oder Rückenlatte in Metern",
            "FLOAT",
            0.075,
            0.045,
            0.120,
            "LENGTH",
            "slats",
        ),
        "slat_gap": ParkBenchParameterSpec(
            "Lattenabstand",
            "Freier Abstand zwischen benachbarten Latten in Metern",
            "FLOAT",
            0.012,
            0.005,
            0.035,
            "LENGTH",
            "slats",
        ),
        "seat_slat_count": ParkBenchParameterSpec(
            "Sitzlatten",
            "Anzahl der Latten in der Sitzfläche",
            "INTEGER",
            5,
            3,
            9,
            "COUNT",
            "slats",
        ),
        "back_slat_count": ParkBenchParameterSpec(
            "Rückenlatten",
            "Anzahl der Latten in der Rückenlehne",
            "INTEGER",
            4,
            2,
            7,
            "COUNT",
            "slats",
            (SLATTED_BACK_VARIANT,),
        ),
        "support_thickness": ParkBenchParameterSpec(
            "Trägerstärke",
            "Profilstärke der Beine und Träger in Metern",
            "FLOAT",
            0.070,
            0.045,
            0.140,
            "LENGTH",
            "supports",
        ),
        "backrest_angle": ParkBenchParameterSpec(
            "Rückenlehnenwinkel (°)",
            "Neigung der Rückenlehne nach hinten in Grad",
            "FLOAT",
            12.0,
            0.0,
            20.0,
            "ANGLE_DEGREES",
            "supports",
            (SLATTED_BACK_VARIANT,),
        ),
        "armrests": ParkBenchParameterSpec(
            "Armlehnen",
            "Erzeugt Armlehnen, sofern der aufgelöste Detailgrad sie vorsieht",
            "BOOLEAN",
            True,
            ui_group="details",
            visible_in_variants=(SLATTED_BACK_VARIANT,),
        ),
        "fasteners": ParkBenchParameterSpec(
            "Befestigungselemente",
            "Erzeugt sichtbare, gemeinsam materialisierte Schraubenköpfe",
            "BOOLEAN",
            True,
            ui_group="details",
        ),
    }
)
PARK_BENCH_PARAMETER_NAMES = tuple(PARK_BENCH_PARAMETER_SPECS)


@dataclass(frozen=True)
class ParkBenchParameters:
    """Validated immutable park-bench inputs in meters and degrees."""

    total_width: float
    seat_height: float
    seat_depth: float
    slat_thickness: float
    slat_width: float
    slat_gap: float
    seat_slat_count: int
    back_slat_count: int
    support_thickness: float
    backrest_angle: float
    armrests: bool
    fasteners: bool

    def __post_init__(self):
        for name, spec in PARK_BENCH_PARAMETER_SPECS.items():
            value = getattr(self, name)
            if spec.data_type == "BOOLEAN":
                if not isinstance(value, bool):
                    raise TypeError(f"Park-bench value '{name}' must be boolean.")
                continue
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"Park-bench value '{name}' must be numeric.")
            if spec.data_type == "INTEGER" and not isinstance(value, int):
                raise TypeError(f"Park-bench value '{name}' must be an integer.")
            numeric_value = float(value)
            if not math.isfinite(numeric_value):
                raise ValueError(f"Park-bench value '{name}' must be finite.")
            if not float(spec.minimum) <= numeric_value <= float(spec.maximum):
                raise ValueError(
                    f"Park-bench value '{name}' must be between "
                    f"{spec.minimum} and {spec.maximum}."
                )

        occupied_seat_depth = (
            self.seat_slat_count * self.slat_width
            + (self.seat_slat_count - 1) * self.slat_gap
        )
        if occupied_seat_depth > self.seat_depth + 1e-9:
            raise ValueError("Seat slats and gaps exceed the selected seat depth.")
        if self.total_width < self.support_thickness * 8.0:
            raise ValueError("The bench is too narrow for the selected supports.")
        if self.seat_height <= self.slat_thickness + self.support_thickness * 1.5:
            raise ValueError("Seat height leaves insufficient room for supports.")
        if self.support_thickness >= self.seat_depth * 0.40:
            raise ValueError("Support thickness is excessive for the seat depth.")

    def validate_for_variant(self, variant):
        if variant == SLATTED_BACK_VARIANT:
            occupied_back_height = (
                self.back_slat_count * self.slat_width
                + (self.back_slat_count - 1) * self.slat_gap
            )
            if occupied_back_height > BACKREST_HEIGHT * 0.94:
                raise ValueError(
                    "Back slats and gaps exceed the available backrest height."
                )
        elif variant != BACKLESS_VARIANT:
            raise ValueError(f"Unknown park-bench variant: {variant!r}.")
        return self

    def overall_dimensions(self, variant):
        self.validate_for_variant(variant)
        return {
            "width": self.total_width,
            "depth": (
                SLATTED_BACK_DEPTH
                if variant == SLATTED_BACK_VARIANT
                else BACKLESS_DEPTH
            ),
            "height": (
                self.seat_height + BACKREST_HEIGHT
                if variant == SLATTED_BACK_VARIANT
                else self.seat_height
            ),
        }

    @classmethod
    def from_properties(cls, properties):
        if properties is None:
            raise ValueError("Park-bench properties are not available.")
        values = {}
        for name, spec in PARK_BENCH_PARAMETER_SPECS.items():
            value = getattr(properties, name)
            if spec.data_type == "BOOLEAN":
                values[name] = bool(value)
            elif spec.data_type == "INTEGER":
                values[name] = int(value)
            else:
                values[name] = float(value)
        return cls(**values)


def _spec(name):
    return PARK_BENCH_PARAMETER_SPECS[name]


def _float_property(name, language=ENGLISH):
    spec = _spec(name)
    return FloatProperty(
        name=tr(property_key("park_bench", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("park_bench", name, "description"),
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
        name=tr(property_key("park_bench", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("park_bench", name, "description"),
            language,
        ),
        min=int(spec.minimum),
        max=int(spec.maximum),
        default=int(spec.default),
    )


def _boolean_property(name, language=ENGLISH):
    spec = _spec(name)
    return BoolProperty(
        name=tr(property_key("park_bench", name), language),
        translation_context=UI_TRANSLATION_CONTEXT,
        description=tr(
            property_key("park_bench", name, "description"),
            language,
        ),
        default=bool(spec.default),
    )


class BlenderToolParkBenchProperties(bpy.types.PropertyGroup):
    """Editable parameters for both registered park-bench variants."""

    total_width: _float_property("total_width")
    seat_height: _float_property("seat_height")
    seat_depth: _float_property("seat_depth")
    slat_thickness: _float_property("slat_thickness")
    slat_width: _float_property("slat_width")
    slat_gap: _float_property("slat_gap")
    seat_slat_count: _integer_property("seat_slat_count")
    back_slat_count: _integer_property("back_slat_count")
    support_thickness: _float_property("support_thickness")
    backrest_angle: _float_property("backrest_angle")
    armrests: _boolean_property("armrests")
    fasteners: _boolean_property("fasteners")


def refresh_localized_metadata(language):
    factories = {
        "FLOAT": _float_property,
        "INTEGER": _integer_property,
        "BOOLEAN": _boolean_property,
    }
    for name, spec in PARK_BENCH_PARAMETER_SPECS.items():
        setattr(
            BlenderToolParkBenchProperties,
            name,
            factories[spec.data_type](name, language),
        )


def get_park_bench_parameters(context):
    """Return the detached park-bench parameter snapshot for generation."""
    scene = getattr(context, "scene", None)
    if scene is None:
        raise RuntimeError("No active Blender scene is available.")
    tool_properties = getattr(scene, SCENE_PROPERTY_NAME, None)
    properties = getattr(tool_properties, "park_bench", None)
    if properties is None:
        raise RuntimeError("Park-bench settings are not registered.")
    return ParkBenchParameters.from_properties(properties)
