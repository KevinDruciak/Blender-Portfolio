"""
Geometry creation helpers — meshes, curves, modifiers, arrays.
"""

import bpy
import bmesh
import math
import mathutils


# ── Mesh primitives ──────────────────────────────────────────────────────────

def create_cube(name, size=1.0, location=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cube_add(size=size, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return obj


def create_sphere(name, radius=1.0, segments=32, rings=16,
                  location=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, segments=segments, ring_count=rings, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_ico_sphere(name, radius=1.0, subdivisions=3, location=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(
        radius=radius, subdivisions=subdivisions, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_cylinder(name, radius=1.0, depth=2.0, vertices=32,
                    location=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth, vertices=vertices, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_cone(name, radius1=1.0, radius2=0.0, depth=2.0, vertices=32,
                location=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(
        radius1=radius1, radius2=radius2, depth=depth,
        vertices=vertices, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_torus(name, major_radius=1.0, minor_radius=0.25,
                 major_segments=48, minor_segments=12, location=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius, minor_radius=minor_radius,
        major_segments=major_segments, minor_segments=minor_segments,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_plane(name, size=2.0, location=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=location)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def create_grid(name, x_subdivisions=10, y_subdivisions=10, size=2.0,
                location=(0, 0, 0)):
    bpy.ops.mesh.primitive_grid_add(
        x_subdivisions=x_subdivisions, y_subdivisions=y_subdivisions,
        size=size, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    return obj


# ── Curves ───────────────────────────────────────────────────────────────────

def create_curve(name, points, bevel_depth=0.02, resolution=12):
    """Create a 3D Bezier curve from a list of (x, y, z) tuples."""
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = 4
    curve_data.resolution_u = resolution

    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)

    for i, (x, y, z) in enumerate(points):
        bp = spline.bezier_points[i]
        bp.co = (x, y, z)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    return obj


def create_nurbs_path(name, points, bevel_depth=0.01):
    """Create a NURBS path curve."""
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_depth

    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, (x, y, z) in enumerate(points):
        spline.points[i].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    return obj


# ── Modifiers ────────────────────────────────────────────────────────────────

def add_subdivision(obj, levels=2, render_levels=None):
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels or levels
    return mod


def add_bevel(obj, width=0.02, segments=3):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    return mod


def add_solidify(obj, thickness=0.05, offset=-1):
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    return mod


def add_displace(obj, strength=0.1, texture_type="CLOUDS", scale=1.0):
    """Add a displacement modifier with a new procedural texture."""
    tex = bpy.data.textures.new(f"{obj.name}_disp_tex", type=texture_type)
    tex.noise_scale = scale
    mod = obj.modifiers.new("Displace", "DISPLACE")
    mod.texture = tex
    mod.strength = strength
    return mod


def add_array(obj, count=5, offset=(1.0, 0, 0)):
    mod = obj.modifiers.new("Array", "ARRAY")
    mod.count = count
    mod.use_relative_offset = True
    mod.relative_offset_displace = offset
    return mod


def add_mirror(obj, axis=(True, False, False)):
    mod = obj.modifiers.new("Mirror", "MIRROR")
    mod.use_axis = axis
    return mod


def boolean_op(target, cutter, operation="DIFFERENCE", apply=True):
    """Apply a boolean operation. *operation*: DIFFERENCE, UNION, INTERSECT."""
    mod = target.modifiers.new("Boolean", "BOOLEAN")
    mod.operation = operation
    mod.object = cutter
    if apply:
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return mod


def shade_smooth(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)


def apply_scale(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(scale=True)
    obj.select_set(False)


# ── Circular array ───────────────────────────────────────────────────────────

def array_around(obj, count, radius, axis="Z"):
    """Duplicate *obj* in a circle. Returns list of duplicates."""
    objects = [obj]
    angle_step = 2 * math.pi / count
    for i in range(1, count):
        angle = i * angle_step
        dup = obj.copy()
        dup.data = obj.data.copy()
        bpy.context.collection.objects.link(dup)
        if axis == "Z":
            dup.location = (
                math.cos(angle) * radius,
                math.sin(angle) * radius,
                obj.location.z
            )
            dup.rotation_euler.z = angle
        objects.append(dup)
    return objects
