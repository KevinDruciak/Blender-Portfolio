"""
Scene management utilities — clearing, camera setup, world shaders.
"""

import bpy
import mathutils
import math


def clear_scene():
    """Remove every object, mesh, material, and orphan datablock."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=True)

    for block_attr in ("meshes", "materials", "textures", "images",
                       "curves", "lights", "cameras", "armatures",
                       "particles", "node_groups"):
        block = getattr(bpy.data, block_attr, None)
        if block is None:
            continue
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def look_at(obj, target):
    """Point *obj* so its local -Z axis faces *target* (mathutils.Vector)."""
    direction = target - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def setup_camera(location, target, lens_mm=50, dof_target=None, f_stop=2.8,
                 name="Camera"):
    """Create and activate a camera with optional depth-of-field."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1000.0

    if dof_target is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (
            mathutils.Vector(location) - mathutils.Vector(dof_target)
        ).length
        cam_data.dof.aperture_fstop = f_stop

    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = mathutils.Vector(location)
    look_at(cam_obj, mathutils.Vector(target))
    bpy.context.scene.camera = cam_obj
    return cam_obj


def setup_ortho_camera(location, target, ortho_scale=10.0, name="Camera"):
    """Create an orthographic camera (useful for impossible geometry)."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1000.0

    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = mathutils.Vector(location)
    look_at(cam_obj, mathutils.Vector(target))
    bpy.context.scene.camera = cam_obj
    return cam_obj


def setup_world(color=(0.01, 0.01, 0.02), strength=1.0,
                use_volume=False, volume_density=0.02, volume_color=None):
    """Configure the world background and optional volumetric scattering."""
    world = bpy.data.worlds.get("World")
    if world is None:
        world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    bg.location = (0, 300)

    output = nt.nodes.new("ShaderNodeOutputWorld")
    output.location = (300, 300)
    nt.links.new(bg.outputs["Background"], output.inputs["Surface"])

    if use_volume:
        scatter = nt.nodes.new("ShaderNodeVolumePrincipled")
        scatter.inputs["Density"].default_value = volume_density
        if volume_color:
            scatter.inputs["Color"].default_value = (*volume_color, 1.0)
        scatter.location = (0, 0)
        nt.links.new(scatter.outputs["Volume"], output.inputs["Volume"])

    return world


def set_active(obj):
    """Deselect all, then select and activate *obj*."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def parent_to(child, parent, keep_transform=True):
    """Parent *child* to *parent*."""
    child.parent = parent
    if keep_transform:
        child.matrix_parent_inverse = parent.matrix_world.inverted()
