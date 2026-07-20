"""Immutable material profiles for the current BlenderTool asset types."""

from dataclasses import dataclass
import math
from numbers import Real
from types import MappingProxyType

from .material_roles import MATERIAL_ROLES, MaterialRole, normalize_material_role


Color = tuple[float, float, float, float]


def _validate_color(name, color):
    if not isinstance(color, tuple) or len(color) != 4:
        raise TypeError(f"{name} must be an RGBA tuple.")
    for channel in color:
        if isinstance(channel, bool) or not isinstance(channel, Real):
            raise TypeError(f"{name} channels must be numeric.")
        if not math.isfinite(float(channel)) or not 0.0 <= float(channel) <= 1.0:
            raise ValueError(f"{name} channels must be finite values from 0 to 1.")


@dataclass(frozen=True)
class MaterialDefinition:
    """Pure data required to construct one Principled material."""

    label: str
    base_color: Color
    metallic: float
    roughness: float
    transmission_weight: float = 0.0
    alpha: float = 1.0
    ior: float = 1.45
    emission_color: Color = (0.0, 0.0, 0.0, 1.0)
    emission_strength: float = 0.0
    coat_weight: float = 0.0
    coat_roughness: float = 0.03
    roughness_variation: float = 0.0
    noise_scale: float = 32.0
    bump_strength: float = 0.0
    grain_strength: float = 0.0
    grain_scale: float = 6.0

    def __post_init__(self):
        if not self.label:
            raise ValueError("Material definitions need a label.")
        _validate_color("base_color", self.base_color)
        _validate_color("emission_color", self.emission_color)
        for name in (
            "metallic",
            "roughness",
            "transmission_weight",
            "alpha",
            "coat_weight",
            "coat_roughness",
            "roughness_variation",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, Real):
                raise TypeError(f"{name} must be numeric.")
            if not math.isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
                raise ValueError(f"{name} must be a finite value from 0 to 1.")
        if not 1.0 <= float(self.ior) <= 2.5:
            raise ValueError("ior must be between 1.0 and 2.5.")
        if not 0.0 <= float(self.emission_strength) <= 100.0:
            raise ValueError("emission_strength must be between 0 and 100.")
        if not 0.1 <= float(self.noise_scale) <= 500.0:
            raise ValueError("noise_scale must be between 0.1 and 500.")
        if not 0.0 <= float(self.bump_strength) <= 0.1:
            raise ValueError("bump_strength must be between 0 and 0.1.")
        if not 0.0 <= float(self.grain_strength) <= 1.0:
            raise ValueError("grain_strength must be between 0 and 1.")
        if not 0.1 <= float(self.grain_scale) <= 100.0:
            raise ValueError("grain_scale must be between 0.1 and 100.")


@dataclass(frozen=True)
class MaterialProfile:
    """Map every semantic role to one immutable lamp-specific definition."""

    identifier: str
    label: str
    material_prefix: str
    definitions: object

    def __post_init__(self):
        if not self.identifier or not self.label or not self.material_prefix:
            raise ValueError("Material profiles need stable identifiers and names.")
        normalized = {
            normalize_material_role(role): definition
            for role, definition in dict(self.definitions).items()
        }
        if not normalized or not set(normalized).issubset(MATERIAL_ROLES):
            extra = set(normalized) - MATERIAL_ROLES
            raise ValueError(
                f"Profile '{self.identifier}' has invalid roles; "
                f"extra={sorted(extra)}."
            )
        if not all(isinstance(value, MaterialDefinition) for value in normalized.values()):
            raise TypeError("Profile definitions must be MaterialDefinition values.")
        object.__setattr__(self, "definitions", MappingProxyType(normalized))

    def definition_for(self, role):
        return self.definitions[normalize_material_role(role)]

    def material_name_for(self, role):
        normalized = normalize_material_role(role)
        readable_role = "".join(part.title() for part in normalized.split("_"))
        return f"BT_MAT_{self.material_prefix}_{readable_role}"


def _profile(identifier, label, prefix, definitions):
    return MaterialProfile(identifier, label, prefix, definitions)


_PROFILE_SEQUENCE = (
    _profile(
        "classic_street_lamp",
        "Classic Street Lamp",
        "ClassicStreetLamp",
        {
            MaterialRole.METAL_PRIMARY: MaterialDefinition(
                "Gepflegtes warmes Aluminium",
                (0.48, 0.50, 0.52, 1.0),
                metallic=0.75,
                roughness=0.38,
                coat_weight=0.08,
                coat_roughness=0.18,
                roughness_variation=0.025,
                noise_scale=36.0,
                bump_strength=0.003,
            ),
            MaterialRole.METAL_DECORATIVE: MaterialDefinition(
                "Feine Aluminiumdetails",
                (0.43, 0.45, 0.47, 1.0),
                metallic=0.78,
                roughness=0.35,
                coat_weight=0.07,
                coat_roughness=0.17,
                roughness_variation=0.020,
                noise_scale=40.0,
                bump_strength=0.002,
            ),
            MaterialRole.GLASS: MaterialDefinition(
                "Neutraler moderner Diffusor",
                (0.82, 0.88, 0.90, 1.0),
                metallic=0.0,
                roughness=0.30,
                transmission_weight=0.35,
                alpha=0.78,
                ior=1.46,
            ),
            MaterialRole.LIGHT_SOURCE: MaterialDefinition(
                "Milchiger moderner LED-Diffusor",
                (0.88, 0.88, 0.84, 1.0),
                metallic=0.0,
                roughness=0.32,
                transmission_weight=0.12,
                emission_color=(1.0, 0.84, 0.70, 1.0),
                emission_strength=4.0,
            ),
        },
    ),
    _profile(
        "bad_street_lamp",
        "Bad Street Lamp",
        "BadStreetLamp",
        {
            MaterialRole.METAL_PRIMARY: MaterialDefinition(
                "Älteres stumpfes Silber",
                (0.32, 0.34, 0.35, 1.0),
                metallic=0.55,
                roughness=0.62,
                roughness_variation=0.018,
                noise_scale=24.0,
                bump_strength=0.0015,
            ),
            MaterialRole.METAL_DECORATIVE: MaterialDefinition(
                "Dunklere einfache Silberdetails",
                (0.27, 0.29, 0.30, 1.0),
                metallic=0.58,
                roughness=0.58,
                roughness_variation=0.015,
                noise_scale=26.0,
                bump_strength=0.001,
            ),
            MaterialRole.GLASS: MaterialDefinition(
                "Trübe warme Glaskuppel",
                (0.62, 0.49, 0.27, 1.0),
                metallic=0.0,
                roughness=0.52,
                transmission_weight=0.38,
                alpha=0.68,
                ior=1.47,
                emission_color=(1.0, 0.36, 0.07, 1.0),
                emission_strength=0.85,
            ),
            MaterialRole.LIGHT_SOURCE: MaterialDefinition(
                "Warmes älteres Leuchtmittel",
                (0.92, 0.38, 0.08, 1.0),
                metallic=0.0,
                roughness=0.38,
                emission_color=(1.0, 0.28, 0.035, 1.0),
                emission_strength=3.2,
            ),
        },
    ),
    _profile(
        "rich_street_lamp",
        "Rich Street Lamp",
        "RichStreetLamp",
        {
            MaterialRole.METAL_PRIMARY: MaterialDefinition(
                "Mattes hochwertiges Schwarzmetall",
                (0.018, 0.020, 0.024, 1.0),
                metallic=0.78,
                roughness=0.48,
                coat_weight=0.04,
                coat_roughness=0.24,
                roughness_variation=0.055,
                noise_scale=52.0,
                bump_strength=0.008,
            ),
            MaterialRole.METAL_DECORATIVE: MaterialDefinition(
                "Leicht abgesetztes schwarzes Ziermetall",
                (0.030, 0.032, 0.037, 1.0),
                metallic=0.82,
                roughness=0.42,
                coat_weight=0.05,
                coat_roughness=0.20,
                roughness_variation=0.045,
                noise_scale=58.0,
                bump_strength=0.006,
            ),
            MaterialRole.GLASS: MaterialDefinition(
                "Klares warmes Glas",
                (0.68, 0.45, 0.18, 1.0),
                metallic=0.0,
                roughness=0.12,
                transmission_weight=0.88,
                alpha=0.30,
                ior=1.46,
                emission_color=(1.0, 0.30, 0.055, 1.0),
                emission_strength=0.16,
            ),
            MaterialRole.LIGHT_SOURCE: MaterialDefinition(
                "Warmes Villenviertel-Licht",
                (0.95, 0.34, 0.06, 1.0),
                metallic=0.0,
                roughness=0.24,
                emission_color=(1.0, 0.24, 0.028, 1.0),
                emission_strength=5.0,
            ),
        },
    ),
    _profile(
        "park_bench",
        "Park Bench",
        "ParkBench",
        {
            MaterialRole.WOOD: MaterialDefinition(
                "Geöltes Parkbankholz",
                (0.34, 0.12, 0.035, 1.0),
                metallic=0.0,
                roughness=0.56,
                coat_weight=0.10,
                coat_roughness=0.28,
                roughness_variation=0.08,
                noise_scale=7.0,
                bump_strength=0.018,
                grain_strength=0.42,
                grain_scale=7.5,
            ),
            MaterialRole.PAINTED_METAL: MaterialDefinition(
                "Anthrazit lackierter Stahl",
                (0.045, 0.055, 0.060, 1.0),
                metallic=0.62,
                roughness=0.40,
                coat_weight=0.18,
                coat_roughness=0.20,
                roughness_variation=0.035,
                noise_scale=44.0,
                bump_strength=0.003,
            ),
            MaterialRole.FASTENER: MaterialDefinition(
                "Verzinkte Befestigungen",
                (0.36, 0.39, 0.41, 1.0),
                metallic=0.88,
                roughness=0.30,
                coat_weight=0.04,
                coat_roughness=0.16,
                roughness_variation=0.018,
                noise_scale=58.0,
                bump_strength=0.0015,
            ),
        },
    ),
    _profile(
        "public_trash_can",
        "Public Trash Can",
        "PublicTrashCan",
        {
            MaterialRole.PAINTED_METAL: MaterialDefinition(
                "Dunkel lackierte Körperlamellen",
                (0.025, 0.030, 0.035, 1.0),
                metallic=0.66,
                roughness=0.48,
                coat_weight=0.12,
                coat_roughness=0.24,
                roughness_variation=0.032,
                noise_scale=46.0,
                bump_strength=0.0025,
            ),
            MaterialRole.METAL_DECORATIVE: MaterialDefinition(
                "Robustes silbernes Ringmetall",
                (0.42, 0.46, 0.49, 1.0),
                metallic=0.86,
                roughness=0.32,
                coat_weight=0.06,
                coat_roughness=0.18,
                roughness_variation=0.020,
                noise_scale=58.0,
                bump_strength=0.0015,
            ),
            MaterialRole.METAL_PRIMARY: MaterialDefinition(
                "Matter dunkler Innenbehälter",
                (0.012, 0.015, 0.018, 1.0),
                metallic=0.24,
                roughness=0.70,
                roughness_variation=0.012,
                noise_scale=34.0,
                bump_strength=0.001,
            ),
        },
    ),
    _profile(
        "road_straight",
        "Straight Road",
        "RoadV1",
        {
            MaterialRole.ASPHALT: MaterialDefinition(
                "Dense neutral road asphalt",
                (0.035, 0.040, 0.043, 1.0),
                metallic=0.0,
                roughness=0.82,
                roughness_variation=0.025,
                noise_scale=52.0,
                bump_strength=0.002,
            ),
            MaterialRole.CONCRETE: MaterialDefinition(
                "Neutral precast sidewalk concrete",
                (0.36, 0.38, 0.39, 1.0),
                metallic=0.0,
                roughness=0.72,
                roughness_variation=0.018,
                noise_scale=38.0,
                bump_strength=0.0015,
            ),
            MaterialRole.ROAD_MARKING: MaterialDefinition(
                "Matte white road marking",
                (0.88, 0.88, 0.82, 1.0),
                metallic=0.0,
                roughness=0.58,
            ),
        },
    ),
)


MATERIAL_PROFILES = MappingProxyType(
    {profile.identifier: profile for profile in _PROFILE_SEQUENCE}
)


def get_material_profile(profile_identifier):
    """Return a validated immutable profile by generator/profile identifier."""
    try:
        return MATERIAL_PROFILES[profile_identifier]
    except KeyError as exc:
        raise ValueError(f"Unknown material profile: {profile_identifier}") from exc
