"""
Render configuration and compositing node setup.
Compatible with Blender 5.0+ (compositor node group API).
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def setup_render(engine=None, samples=None, resolution=None,
                 film_transparent=None, denoise=None):
    """Configure render engine, sampling, resolution, and denoising."""
    scn = bpy.context.scene

    scn.render.engine = engine or config.ENGINE

    if isinstance(resolution, tuple) and len(resolution) == 2:
        scn.render.resolution_x = resolution[0]
        scn.render.resolution_y = resolution[1]
    elif resolution:
        scn.render.resolution_x = resolution
        scn.render.resolution_y = config.RESOLUTION_Y
    else:
        scn.render.resolution_x = config.RESOLUTION_X
        scn.render.resolution_y = config.RESOLUTION_Y

    samples = samples or config.SAMPLES
    if scn.render.engine == "CYCLES":
        scn.cycles.samples = samples
        scn.cycles.use_denoising = denoise if denoise is not None else config.USE_DENOISE
        try:
            scn.cycles.denoiser = config.DENOISE_TYPE
        except (TypeError, AttributeError):
            pass
    else:
        try:
            scn.eevee.taa_render_samples = samples
        except AttributeError:
            pass

    scn.render.film_transparent = (
        film_transparent if film_transparent is not None
        else config.FILM_TRANSPARENT
    )

    try:
        scn.view_settings.view_transform = config.VIEW_TRANSFORM
        scn.view_settings.look = config.LOOK
    except (TypeError, AttributeError):
        pass
    scn.view_settings.exposure = config.EXPOSURE
    scn.view_settings.gamma = config.GAMMA

    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGBA"
    scn.render.image_settings.compression = 15


def setup_compositing(bloom=None, glare_threshold=None, glare_size=None,
                      vignette=None, vignette_amount=None):
    """Build a compositing node tree with optional glare (bloom).
    Uses Blender 5.0 node-group compositor API with legacy fallback."""
    scn = bpy.context.scene
    use_bloom = bloom if bloom is not None else config.USE_BLOOM

    if not use_bloom:
        return

    try:
        nt = _get_or_create_compositor(scn)
    except Exception:
        return

    for n in list(nt.nodes):
        nt.nodes.remove(n)

    rl = nt.nodes.new("CompositorNodeRLayers")
    rl.location = (-400, 300)

    out = nt.nodes.new("NodeGroupOutput")
    out.location = (400, 300)

    last = rl.outputs["Image"]

    if use_bloom:
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.location = (0, 300)
        nt.links.new(last, glare.inputs["Image"])
        _set_glare_params(glare, glare_threshold, glare_size)
        last = glare.outputs["Image"]

    nt.links.new(last, out.inputs[0])


def _set_glare_params(glare, threshold, size):
    """Configure glare node across Blender versions."""
    thr = threshold or config.GLARE_THRESHOLD
    sz = size or config.GLARE_SIZE
    if hasattr(glare, "glare_type"):
        glare.glare_type = "FOG_GLOW"
        glare.threshold = thr
        glare.size = sz
        try:
            glare.quality = "HIGH"
        except (TypeError, AttributeError):
            pass
    else:
        for inp in glare.inputs:
            if inp.name == "Threshold":
                inp.default_value = thr
            elif inp.name == "Size":
                inp.default_value = float(sz)
            elif inp.name == "Strength":
                inp.default_value = 1.0


def _get_or_create_compositor(scn):
    """Return the compositor node tree, handling Blender 5.0+ API."""
    if hasattr(scn, "compositing_node_group"):
        ng = scn.compositing_node_group
        if ng is None:
            ng = bpy.data.node_groups.new("Compositing", "CompositorNodeTree")
            scn.compositing_node_group = ng
        return ng

    scn.use_nodes = True
    return scn.node_tree


def render_and_save(blend_path, image_path):
    """Save the .blend file and render the current scene to *image_path*."""
    config.ensure_output_dirs()

    os.makedirs(os.path.dirname(blend_path), exist_ok=True)
    os.makedirs(os.path.dirname(image_path), exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.context.scene.render.filepath = image_path
    bpy.ops.render.render(write_still=True)
    print(f"[Portfolio] Saved: {blend_path}")
    print(f"[Portfolio] Rendered: {image_path}")
