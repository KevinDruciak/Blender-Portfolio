"""
Render configuration and compositing node setup.
"""

import bpy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config


def setup_render(engine=None, samples=None, resolution=None,
                 film_transparent=None, denoise=None):
    """Configure render engine, sampling, resolution, and denoising."""
    scene = bpy.context.scene

    scene.render.engine = engine or config.ENGINE
    scene.render.resolution_x = (resolution or (config.RESOLUTION_X,))[0] \
        if isinstance(resolution, tuple) else (resolution or config.RESOLUTION_X)
    scene.render.resolution_y = config.RESOLUTION_Y

    if isinstance(resolution, tuple) and len(resolution) == 2:
        scene.render.resolution_x = resolution[0]
        scene.render.resolution_y = resolution[1]

    samples = samples or config.SAMPLES
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = denoise if denoise is not None else config.USE_DENOISE
        try:
            scene.cycles.denoiser = config.DENOISE_TYPE
        except TypeError:
            pass
    else:
        scene.eevee.taa_render_samples = samples

    scene.render.film_transparent = (
        film_transparent if film_transparent is not None
        else config.FILM_TRANSPARENT
    )

    scene.view_settings.view_transform = config.VIEW_TRANSFORM
    scene.view_settings.look = config.LOOK
    scene.view_settings.exposure = config.EXPOSURE
    scene.view_settings.gamma = config.GAMMA

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15


def setup_compositing(bloom=None, glare_threshold=None, glare_size=None,
                      vignette=None, vignette_amount=None):
    """Build a compositing node tree with optional glare and vignette."""
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)

    render_layers = nt.nodes.new("CompositorNodeRLayers")
    render_layers.location = (-400, 300)

    composite = nt.nodes.new("CompositorNodeComposite")
    composite.location = (600, 300)

    viewer = nt.nodes.new("CompositorNodeViewer")
    viewer.location = (600, 0)

    use_bloom = bloom if bloom is not None else config.USE_BLOOM
    use_vignette = vignette if vignette is not None else config.USE_VIGNETTE

    last_output = render_layers.outputs["Image"]

    if use_bloom:
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.glare_type = "FOG_GLOW"
        glare.threshold = glare_threshold or config.GLARE_THRESHOLD
        glare.size = glare_size or config.GLARE_SIZE
        glare.quality = "HIGH"
        glare.location = (0, 300)
        nt.links.new(last_output, glare.inputs["Image"])
        last_output = glare.outputs["Image"]

    if use_vignette:
        amount = vignette_amount or config.VIGNETTE_AMOUNT
        lens_dist = nt.nodes.new("CompositorNodeLensdist")
        lens_dist.inputs["Dispersion"].default_value = 0.0
        lens_dist.inputs["Distortion"].default_value = 0.0
        lens_dist.location = (200, 300)

        ellipse = nt.nodes.new("CompositorNodeEllipseMask")
        ellipse.width = 1.0
        ellipse.height = 1.0
        ellipse.location = (0, -100)

        blur = nt.nodes.new("CompositorNodeBlur")
        blur.size_x = 200
        blur.size_y = 200
        blur.location = (200, -100)

        mix = nt.nodes.new("CompositorNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = amount
        mix.location = (400, 300)

        nt.links.new(ellipse.outputs["Mask"], blur.inputs["Image"])
        nt.links.new(last_output, mix.inputs[1])
        nt.links.new(blur.outputs["Image"], mix.inputs[2])
        last_output = mix.outputs["Image"]

    nt.links.new(last_output, composite.inputs["Image"])
    nt.links.new(last_output, viewer.inputs["Image"])


def render_and_save(blend_path, image_path):
    """Save the .blend file and render the current scene to *image_path*."""
    config.ensure_output_dirs()

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.context.scene.render.filepath = image_path
    bpy.ops.render.render(write_still=True)
    print(f"[Portfolio] Saved: {blend_path}")
    print(f"[Portfolio] Rendered: {image_path}")
