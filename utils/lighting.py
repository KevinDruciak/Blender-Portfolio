"""
Lighting rig helpers — 3-point, studio, neon tubes, area lights, HDR sky.
"""

import bpy
import math
import mathutils


def _add_light(name, light_type, location, energy, color=(1, 1, 1), size=1.0):
    """Internal helper to create a positioned light."""
    data = bpy.data.lights.new(name, type=light_type)
    data.energy = energy
    data.color = color
    if hasattr(data, "size"):
        data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = mathutils.Vector(location)
    return obj


def point_light(name, location, energy=100, color=(1, 1, 1), radius=0.1):
    obj = _add_light(name, "POINT", location, energy, color)
    obj.data.shadow_soft_size = radius
    return obj


def area_light(name, location, energy=200, color=(1, 1, 1),
               size_x=2.0, size_y=2.0, rotation=(0, 0, 0)):
    obj = _add_light(name, "AREA", location, energy, color, size=size_x)
    obj.data.shape = "RECTANGLE"
    obj.data.size = size_x
    obj.data.size_y = size_y
    obj.rotation_euler = mathutils.Euler(rotation)
    return obj


def sun_light(name="Sun", energy=3.0, color=(1, 0.98, 0.95),
              rotation=(math.radians(50), math.radians(15), math.radians(30))):
    data = bpy.data.lights.new(name, type="SUN")
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = mathutils.Euler(rotation)
    return obj


def spot_light(name, location, target, energy=500, color=(1, 1, 1),
               spot_size=math.radians(45), blend=0.15, radius=0.1):
    data = bpy.data.lights.new(name, type="SPOT")
    data.energy = energy
    data.color = color
    data.spot_size = spot_size
    data.spot_blend = blend
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = mathutils.Vector(location)

    direction = mathutils.Vector(target) - mathutils.Vector(location)
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()
    return obj


# ── Lighting rigs ────────────────────────────────────────────────────────────

def three_point(target=(0, 0, 0), key_energy=300, fill_energy=100,
                rim_energy=200, distance=6.0):
    """Classic 3-point lighting rig centred on *target*."""
    key = area_light("Key", location=(distance, -distance * 0.5, distance * 0.8),
                     energy=key_energy, size_x=2, size_y=2)
    fill = area_light("Fill", location=(-distance * 0.8, -distance * 0.3, distance * 0.5),
                      energy=fill_energy, size_x=3, size_y=3)
    rim = area_light("Rim", location=(-distance * 0.3, distance, distance * 0.6),
                     energy=rim_energy, size_x=1.5, size_y=1.5)

    from .scene import look_at
    for light in (key, fill, rim):
        look_at(light, mathutils.Vector(target))

    return key, fill, rim


def studio_setup(target=(0, 0, 0), num_lights=4, energy=200, radius=5.0):
    """Even ring of area lights for product-style studio lighting."""
    lights = []
    for i in range(num_lights):
        angle = (2 * math.pi / num_lights) * i
        loc = (math.cos(angle) * radius, math.sin(angle) * radius, radius * 0.6)
        light = area_light(f"Studio_{i}", location=loc, energy=energy,
                           size_x=3, size_y=3)
        from .scene import look_at
        look_at(light, mathutils.Vector(target))
        lights.append(light)
    return lights


def neon_tube(name, start, end, color=(1, 0.1, 0.4), energy=15.0,
              radius=0.03):
    """Emissive cylinder acting as a neon tube light."""
    from . import materials, geometry

    s = mathutils.Vector(start)
    e = mathutils.Vector(end)
    mid = (s + e) / 2
    length = (e - s).length

    obj = geometry.create_cylinder(name, radius=radius, depth=length,
                                   vertices=12, location=mid)

    direction = e - s
    rot = direction.to_track_quat("Z", "Y").to_euler()
    obj.rotation_euler = rot

    mat = materials.emissive(f"{name}_mat", color=color, strength=energy)
    materials.assign(obj, mat)

    light = point_light(f"{name}_glow", location=mid, energy=energy * 20,
                        color=color, radius=0.5)
    return obj, light


def hdri_sky(strength=0.8, sun_elevation=30, sun_rotation=45):
    """Procedural sky texture world shader."""
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
    except TypeError:
        sky.sky_type = "HOSEK_WILKIE"
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elevation)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_rotation)
    sky.location = (-300, 300)

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    bg.location = (0, 300)

    output = nt.nodes.new("ShaderNodeOutputWorld")
    output.location = (300, 300)

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], output.inputs["Surface"])
    return world
