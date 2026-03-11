"""
Material factory functions — PBR, glass, emission, SSS, metal, and more.
"""

import bpy


def _new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    output = nt.nodes.new("ShaderNodeOutputMaterial")
    output.location = (400, 0)
    return mat, nt, output


def assign(obj, mat):
    """Assign *mat* to *obj*, appending if needed."""
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return mat


def principled(name, base_color=(0.8, 0.8, 0.8), metallic=0.0,
               roughness=0.5, specular_ior_level=0.5, alpha=1.0,
               emission_color=None, emission_strength=0.0,
               normal_strength=0.0):
    """General-purpose Principled BSDF material."""
    mat, nt, output = _new_material(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha

    if hasattr(bsdf.inputs, "Specular IOR Level"):
        bsdf.inputs["Specular IOR Level"].default_value = specular_ior_level
    elif "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = specular_ior_level

    if emission_color and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def glass(name, color=(0.95, 0.97, 1.0), ior=1.45, roughness=0.0):
    """Transparent glass material via Principled BSDF transmission."""
    mat, nt, output = _new_material(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Transmission Weight"].default_value = 1.0

    try:
        mat.blend_method = "HASHED"
    except AttributeError:
        pass
    nt.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def emissive(name, color=(1.0, 1.0, 1.0), strength=10.0):
    """Pure emission shader."""
    mat, nt, output = _new_material(name)
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = strength
    emit.location = (0, 0)

    nt.links.new(emit.outputs["Emission"], output.inputs["Surface"])
    return mat


def subsurface(name, color=(0.8, 0.9, 1.0), sss_color=None,
               sss_scale=0.05, roughness=0.3):
    """Principled BSDF with subsurface scattering for ice, wax, skin."""
    mat, nt, output = _new_material(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)

    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Subsurface Weight"].default_value = 1.0
    bsdf.inputs["Subsurface Scale"].default_value = sss_scale

    if sss_color:
        if "Subsurface Color" in bsdf.inputs:
            bsdf.inputs["Subsurface Color"].default_value = (*sss_color, 1.0)
        elif "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = sss_color

    nt.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def metal(name, color=(0.9, 0.8, 0.5), roughness=0.25, anisotropic=0.0):
    """Fully metallic Principled BSDF."""
    return principled(name, base_color=color, metallic=1.0,
                      roughness=roughness)


def translucent(name, color=(0.6, 0.85, 1.0), mix_factor=0.5,
                roughness=0.15):
    """Mix of Principled + Translucent BSDF for thin organic membranes."""
    mat, nt, output = _new_material(name)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.location = (-200, 200)

    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    trans.inputs["Color"].default_value = (*color, 1.0)
    trans.location = (-200, -100)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = mix_factor
    mix.location = (150, 0)

    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], output.inputs["Surface"])
    return mat


def velvet(name, color=(0.15, 0.02, 0.02), roughness=0.8):
    """Rich velvet-like fabric material."""
    return principled(name, base_color=color, metallic=0.0,
                      roughness=roughness, specular_ior_level=0.8)


def ceramic(name, color=(0.9, 0.88, 0.84), roughness=0.15):
    """Smooth matte ceramic / porcelain."""
    return principled(name, base_color=color, metallic=0.0,
                      roughness=roughness, specular_ior_level=0.6)


def aged_metal(name, base_color=(0.45, 0.35, 0.2), patina_color=(0.2, 0.5, 0.35),
               roughness=0.55, patina_amount=0.3):
    """Metal with procedural patina/tarnish driven by noise texture."""
    mat, nt, output = _new_material(name)

    bsdf_clean = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_clean.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf_clean.inputs["Metallic"].default_value = 1.0
    bsdf_clean.inputs["Roughness"].default_value = roughness * 0.6
    bsdf_clean.location = (-200, 200)

    bsdf_patina = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_patina.inputs["Base Color"].default_value = (*patina_color, 1.0)
    bsdf_patina.inputs["Metallic"].default_value = 0.3
    bsdf_patina.inputs["Roughness"].default_value = roughness
    bsdf_patina.location = (-200, -200)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.0
    noise.inputs["Detail"].default_value = 6.0
    noise.location = (-600, 0)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.4
    ramp.color_ramp.elements[1].position = 0.6
    ramp.location = (-400, 0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (100, 0)

    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(bsdf_clean.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf_patina.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], output.inputs["Surface"])
    return mat
