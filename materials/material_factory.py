"""Create and update Blender materials from immutable profile data."""

from dataclasses import dataclass
import colorsys

import bpy

from ..styles.style_config import StyleConfig
from .material_profiles import MaterialDefinition, MaterialProfile
from .material_roles import (
    MANAGED_MATERIAL_PROPERTY,
    MATERIAL_PROFILE_PROPERTY,
    MATERIAL_ROLE_PROPERTY,
    MaterialRole,
    normalize_material_role,
)
from .material_tuning import DEFAULT_MATERIAL_TUNING, MaterialTuningConfig


MATERIAL_STYLE_SIGNATURE_PROPERTY = "blender_tool_material_style_signature"
MATERIAL_STRUCTURE_STRENGTH_PROPERTY = "blender_tool_surface_structure_strength"


def _clamp(value, minimum=0.0, maximum=1.0):
    return max(minimum, min(maximum, float(value)))


def _scaled_saturation(color, saturation_scale):
    red, green, blue, alpha = color
    hue, saturation, value = colorsys.rgb_to_hsv(red, green, blue)
    scaled = colorsys.hsv_to_rgb(
        hue,
        _clamp(saturation * saturation_scale),
        value,
    )
    return (*scaled, alpha)


def _shifted_hue_and_brightness(color, hue_shift, brightness):
    red, green, blue, alpha = color
    hue, saturation, value = colorsys.rgb_to_hsv(red, green, blue)
    shifted = colorsys.hsv_to_rgb(
        (hue + hue_shift) % 1.0,
        saturation,
        _clamp(value * brightness),
    )
    return (*shifted, alpha)


def _tinted_color(color, tint):
    return (
        _clamp(color[0] * tint[0]),
        _clamp(color[1] * tint[1]),
        _clamp(color[2] * tint[2]),
        color[3],
    )


@dataclass(frozen=True)
class ResolvedMaterialDefinition:
    """Material values after generator-independent shared-style mapping."""

    base_color: tuple
    metallic: float
    roughness: float
    transmission_weight: float
    alpha: float
    ior: float
    emission_color: tuple
    emission_strength: float
    coat_weight: float
    coat_roughness: float
    roughness_variation: float
    noise_scale: float
    bump_strength: float
    surface_pattern: str
    grain_strength: float
    grain_scale: float


def resolve_material_definition(
    definition,
    style,
    role,
    tuning=DEFAULT_MATERIAL_TUNING,
):
    """Apply shared material-related style values without inspecting presets.

    ``base_saturation`` scales profile color saturation. The final roughness is
    a weighted blend of profile identity and ``surface_roughness``. Metal roles
    remain profile-specific while ``metallic_strength`` controls their final
    metallic response. ``wear_amount`` is intentionally unused because this
    step must not create wear, rust, dirt, or procedural surface noise.
    """
    if not isinstance(definition, MaterialDefinition):
        raise TypeError("definition must be an immutable MaterialDefinition.")
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(tuning, MaterialTuningConfig):
        raise TypeError("tuning must be an immutable MaterialTuningConfig snapshot.")
    role_value = normalize_material_role(role)
    is_metal = role_value in {
        MaterialRole.METAL_PRIMARY.value,
        MaterialRole.METAL_DECORATIVE.value,
        MaterialRole.PAINTED_METAL.value,
        MaterialRole.FASTENER.value,
    }
    is_glass = role_value == MaterialRole.GLASS.value
    is_wood = role_value == MaterialRole.WOOD.value

    base_color = _scaled_saturation(
        definition.base_color,
        style.base_saturation,
    )
    if is_metal:
        base_color = _shifted_hue_and_brightness(
            base_color,
            tuning.metal_hue_shift,
            tuning.metal_brightness,
        )
    elif is_wood:
        base_color = _scaled_saturation(base_color, tuning.wood_saturation)
        base_color = _shifted_hue_and_brightness(
            base_color,
            0.0,
            tuning.wood_brightness,
        )

    roughness = definition.roughness * 0.68 + style.surface_roughness * 0.32
    metallic = definition.metallic * style.metallic_strength
    transmission = definition.transmission_weight
    if is_metal:
        roughness += tuning.roughness_offset
        metallic += tuning.metallic_offset
    elif is_glass:
        roughness += tuning.glass_roughness_offset
        transmission += tuning.glass_transmission_offset
    elif is_wood:
        aging = _clamp(
            tuning.wood_aging
            + style.wear_amount * 0.55
            + (1.0 - style.proportion_realism) * 0.35
        )
        base_color = _shifted_hue_and_brightness(
            base_color,
            -0.012 * aging,
            1.0 - 0.28 * aging,
        )
        roughness += tuning.wood_roughness_offset + aging * 0.16

    emission_color = _scaled_saturation(
        definition.emission_color,
        style.base_saturation,
    )
    emission_strength = definition.emission_strength
    if emission_strength > 0.0:
        emission_color = _tinted_color(emission_color, tuning.light_color)
        emission_strength *= tuning.emission_strength_scale

    if is_metal:
        structure_factor = tuning.surface_structure_strength
    elif is_wood:
        structure_factor = tuning.wood_grain_strength
    else:
        structure_factor = 0.0

    return ResolvedMaterialDefinition(
        base_color=base_color,
        metallic=_clamp(metallic),
        roughness=_clamp(roughness),
        transmission_weight=_clamp(transmission),
        alpha=definition.alpha,
        ior=definition.ior,
        emission_color=emission_color,
        emission_strength=emission_strength,
        coat_weight=definition.coat_weight,
        coat_roughness=definition.coat_roughness,
        roughness_variation=definition.roughness_variation * structure_factor,
        noise_scale=definition.noise_scale,
        bump_strength=(
            definition.bump_strength
            * structure_factor
            * (tuning.wood_bump_strength if is_wood else 1.0)
        ),
        surface_pattern="WOOD_GRAIN" if is_wood else "NOISE",
        grain_strength=(
            definition.grain_strength * tuning.wood_grain_strength
            if is_wood
            else 0.0
        ),
        grain_scale=(
            definition.grain_scale * tuning.wood_grain_scale
            if is_wood
            else definition.grain_scale
        ),
    )


def _style_signature(style, tuning):
    return (
        f"sat={style.base_saturation:.6f};"
        f"rough={style.surface_roughness:.6f};"
        f"metal={style.metallic_strength:.6f};"
        f"hue={tuning.metal_hue_shift:.6f};"
        f"brightness={tuning.metal_brightness:.6f};"
        f"rough_offset={tuning.roughness_offset:.6f};"
        f"metal_offset={tuning.metallic_offset:.6f};"
        f"structure={tuning.surface_structure_strength:.6f};"
        f"glass_rough={tuning.glass_roughness_offset:.6f};"
        f"glass_transmission={tuning.glass_transmission_offset:.6f};"
        f"light={','.join(f'{value:.6f}' for value in tuning.light_color)};"
        f"emission={tuning.emission_strength_scale:.6f}"
        f";wood_brightness={tuning.wood_brightness:.6f}"
        f";wood_saturation={tuning.wood_saturation:.6f}"
        f";wood_rough={tuning.wood_roughness_offset:.6f}"
        f";wood_grain={tuning.wood_grain_strength:.6f}"
        f";wood_scale={tuning.wood_grain_scale:.6f}"
        f";wood_bump={tuning.wood_bump_strength:.6f}"
        f";wood_aging={tuning.wood_aging:.6f}"
    )


def _set_input(node, names, value, required=True):
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            socket.default_value = value
            return socket
    if required:
        raise RuntimeError(
            f"Principled BSDF input is unavailable: {', '.join(names)}"
        )
    return None


def _configure_nodes(material, resolved):
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    output.name = "BlenderTool_MaterialOutput"
    output.label = "BlenderTool Material Output"
    output.location = (300.0, 0.0)
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.name = "BlenderTool_PrincipledBSDF"
    shader.label = "BlenderTool Principled BSDF"
    shader.location = (0.0, 0.0)

    _set_input(shader, ("Base Color",), resolved.base_color)
    _set_input(shader, ("Metallic",), resolved.metallic)
    _set_input(shader, ("Roughness",), resolved.roughness)
    _set_input(shader, ("IOR",), resolved.ior)
    _set_input(
        shader,
        ("Transmission Weight", "Transmission"),
        resolved.transmission_weight,
    )
    _set_input(shader, ("Alpha",), resolved.alpha)
    _set_input(
        shader,
        ("Emission Color", "Emission"),
        resolved.emission_color,
    )
    _set_input(shader, ("Emission Strength",), resolved.emission_strength)
    _set_input(
        shader,
        ("Coat Weight", "Clearcoat"),
        resolved.coat_weight,
        required=False,
    )
    _set_input(
        shader,
        ("Coat Roughness", "Clearcoat Roughness"),
        resolved.coat_roughness,
        required=False,
    )

    if resolved.surface_pattern == "WOOD_GRAIN":
        texture_coordinates = nodes.new("ShaderNodeTexCoord")
        texture_coordinates.name = "BlenderTool_TextureCoordinates"
        texture_coordinates.label = "Generated Coordinates"
        texture_coordinates.location = (-1050.0, -180.0)

        mapping = nodes.new("ShaderNodeMapping")
        mapping.name = "BlenderTool_WoodMapping"
        mapping.label = "Longitudinal Wood Grain"
        mapping.location = (-850.0, -180.0)
        _set_input(
            mapping,
            ("Scale",),
            (
                max(0.1, resolved.grain_scale * 0.18),
                resolved.grain_scale * 2.4,
                resolved.grain_scale * 2.4,
            ),
        )

        noise = nodes.new("ShaderNodeTexNoise")
        noise.name = "BlenderTool_WoodGrain"
        noise.label = "Procedural Wood Grain"
        noise.location = (-620.0, -180.0)
        noise.noise_dimensions = "3D"
        _set_input(noise, ("Scale",), resolved.noise_scale)
        _set_input(noise, ("Detail",), 5.0)
        _set_input(noise, ("Roughness",), 0.62)
        _set_input(noise, ("Distortion",), 0.18)

        color_ramp = nodes.new("ShaderNodeValToRGB")
        color_ramp.name = "BlenderTool_WoodColorVariation"
        color_ramp.label = "Wood Grain Color"
        color_ramp.location = (-340.0, 40.0)
        contrast = _clamp(resolved.grain_strength, 0.0, 1.0)
        dark_factor = 1.0 - 0.42 * contrast
        light_factor = 1.0 + 0.18 * contrast
        color_ramp.color_ramp.elements[0].color = (
            _clamp(resolved.base_color[0] * dark_factor),
            _clamp(resolved.base_color[1] * dark_factor),
            _clamp(resolved.base_color[2] * dark_factor),
            resolved.base_color[3],
        )
        color_ramp.color_ramp.elements[1].color = (
            _clamp(resolved.base_color[0] * light_factor),
            _clamp(resolved.base_color[1] * light_factor),
            _clamp(resolved.base_color[2] * light_factor),
            resolved.base_color[3],
        )
        material.node_tree.links.new(
            texture_coordinates.outputs["Generated"],
            mapping.inputs["Vector"],
        )
        material.node_tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        material.node_tree.links.new(noise.outputs["Fac"], color_ramp.inputs["Fac"])
        material.node_tree.links.new(color_ramp.outputs["Color"], shader.inputs["Base Color"])

        if resolved.roughness_variation > 0.0:
            roughness_range = nodes.new("ShaderNodeMapRange")
            roughness_range.name = "BlenderTool_RoughnessVariation"
            roughness_range.label = "Wood Roughness Variation"
            roughness_range.location = (-300.0, -180.0)
            roughness_range.clamp = True
            _set_input(roughness_range, ("From Min",), 0.0)
            _set_input(roughness_range, ("From Max",), 1.0)
            _set_input(
                roughness_range,
                ("To Min",),
                _clamp(resolved.roughness - resolved.roughness_variation),
            )
            _set_input(
                roughness_range,
                ("To Max",),
                _clamp(resolved.roughness + resolved.roughness_variation),
            )
            material.node_tree.links.new(
                noise.outputs["Fac"], roughness_range.inputs["Value"]
            )
            material.node_tree.links.new(
                roughness_range.outputs["Result"], shader.inputs["Roughness"]
            )

        if resolved.bump_strength > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.name = "BlenderTool_WoodBump"
            bump.label = "Subtle Wood Grain Bump"
            bump.location = (-60.0, -390.0)
            _set_input(bump, ("Strength",), resolved.bump_strength)
            _set_input(bump, ("Distance",), 0.035)
            material.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            material.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    elif resolved.roughness_variation > 0.0:
        texture_coordinates = nodes.new("ShaderNodeTexCoord")
        texture_coordinates.name = "BlenderTool_TextureCoordinates"
        texture_coordinates.label = "Generated Coordinates"
        texture_coordinates.location = (-900.0, -220.0)

        noise = nodes.new("ShaderNodeTexNoise")
        noise.name = "BlenderTool_SurfaceNoise"
        noise.label = "Subtle Surface Structure"
        noise.location = (-680.0, -220.0)
        noise.noise_dimensions = "3D"
        _set_input(noise, ("Scale",), resolved.noise_scale)
        _set_input(noise, ("Detail",), 2.0)
        _set_input(noise, ("Roughness",), 0.45)
        _set_input(noise, ("Distortion",), 0.0)

        roughness_range = nodes.new("ShaderNodeMapRange")
        roughness_range.name = "BlenderTool_RoughnessVariation"
        roughness_range.label = "Controlled Roughness Variation"
        roughness_range.location = (-350.0, -170.0)
        roughness_range.clamp = True
        _set_input(roughness_range, ("From Min",), 0.0)
        _set_input(roughness_range, ("From Max",), 1.0)
        _set_input(
            roughness_range,
            ("To Min",),
            _clamp(resolved.roughness - resolved.roughness_variation),
        )
        _set_input(
            roughness_range,
            ("To Max",),
            _clamp(resolved.roughness + resolved.roughness_variation),
        )

        material.node_tree.links.new(
            texture_coordinates.outputs["Generated"],
            noise.inputs["Vector"],
        )
        material.node_tree.links.new(
            noise.outputs["Fac"],
            roughness_range.inputs["Value"],
        )
        material.node_tree.links.new(
            roughness_range.outputs["Result"],
            shader.inputs["Roughness"],
        )

        if resolved.bump_strength > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.name = "BlenderTool_SubtleBump"
            bump.label = "Extremely Subtle Bump"
            bump.location = (-330.0, -420.0)
            _set_input(bump, ("Strength",), resolved.bump_strength)
            _set_input(bump, ("Distance",), 0.06)
            material.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            material.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    material.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])


def _configure_viewport_settings(material, resolved):
    material.diffuse_color = (
        resolved.base_color[0],
        resolved.base_color[1],
        resolved.base_color[2],
        resolved.alpha,
    )
    if hasattr(material, "surface_render_method"):
        material.surface_render_method = "DITHERED"
    elif hasattr(material, "blend_method"):
        material.blend_method = "BLEND" if resolved.alpha < 1.0 else "OPAQUE"
    if hasattr(material, "use_transparency_overlap"):
        material.use_transparency_overlap = resolved.alpha >= 1.0


def get_or_create_material(
    profile,
    role,
    style,
    tuning=DEFAULT_MATERIAL_TUNING,
):
    """Return a stable managed Blender material and update its node values."""
    if not isinstance(profile, MaterialProfile):
        raise TypeError("profile must be an immutable MaterialProfile.")
    if not isinstance(style, StyleConfig):
        raise TypeError("style must be an immutable StyleConfig snapshot.")
    if not isinstance(tuning, MaterialTuningConfig):
        raise TypeError("tuning must be an immutable MaterialTuningConfig snapshot.")
    role_value = normalize_material_role(role)
    definition = profile.definition_for(role_value)
    material_name = profile.material_name_for(role_value)
    material = bpy.data.materials.get(material_name)
    if material is None:
        material = bpy.data.materials.new(material_name)
    elif not material.get(MANAGED_MATERIAL_PROPERTY, False):
        raise RuntimeError(
            f"Material name '{material_name}' is already used by unmanaged data."
        )

    resolved = resolve_material_definition(definition, style, role_value, tuning)
    _configure_nodes(material, resolved)
    _configure_viewport_settings(material, resolved)
    material[MANAGED_MATERIAL_PROPERTY] = True
    material[MATERIAL_PROFILE_PROPERTY] = profile.identifier
    material[MATERIAL_ROLE_PROPERTY] = role_value
    material[MATERIAL_STYLE_SIGNATURE_PROPERTY] = _style_signature(style, tuning)
    material[MATERIAL_STRUCTURE_STRENGTH_PROPERTY] = resolved.roughness_variation
    return material
