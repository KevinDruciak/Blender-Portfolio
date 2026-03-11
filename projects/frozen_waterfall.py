"""
Frozen Waterfall — Icy cliff face with translucent icicle cascade, a cracked
frozen pool, snow-covered rocks, pine trees, and cold volumetric mist.

Usage:
    blender --factory-startup -b -P projects/frozen_waterfall.py -- --samples 256
"""

import sys
import os
import math
import random
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bpy
import mathutils
from utils import scene, materials, geometry, lighting, rendering

random.seed(101)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Frozen Waterfall")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Cliff face ───────────────────────────────────────────────────────────────

def build_cliff():
    rock_mat = materials.principled("CliffRock",
                                    base_color=(0.25, 0.23, 0.22),
                                    roughness=0.85)
    layers = []
    for i in range(8):
        z = i * 1.2
        width = 8 - i * 0.3 + random.uniform(-0.2, 0.2)
        layer = geometry.create_cube(
            f"Cliff_{i}", size=1.0,
            location=(0, 3 + random.uniform(-0.2, 0.2), z + 0.6),
            scale=(width, 2, 1.2))
        geometry.add_displace(layer, strength=0.25, texture_type="CLOUDS",
                              scale=1.5)
        geometry.shade_smooth(layer)
        materials.assign(layer, rock_mat)
        layers.append(layer)
    return layers


# ── Icicles ──────────────────────────────────────────────────────────────────

def build_icicles():
    ice_mat = materials.subsurface("IceMat",
                                   color=(0.75, 0.88, 0.95),
                                   sss_color=(0.6, 0.8, 1.0),
                                   sss_scale=0.15, roughness=0.05)
    icicles = []
    for i in range(25):
        x = random.uniform(-3.5, 3.5)
        z_top = random.uniform(5, 9.5)
        length = random.uniform(1.0, 3.5)
        radius = random.uniform(0.04, 0.15)

        icicle = geometry.create_cone(
            f"Icicle_{i}", radius1=radius, radius2=0.0,
            depth=length, vertices=8,
            location=(x, 2.5, z_top - length / 2))
        geometry.shade_smooth(icicle)
        materials.assign(icicle, ice_mat)
        icicles.append(icicle)
    return icicles


# ── Ice cascade columns ──────────────────────────────────────────────────────

def build_ice_cascade():
    ice_mat = materials.subsurface("CascadeIce",
                                   color=(0.7, 0.85, 0.95),
                                   sss_color=(0.5, 0.75, 1.0),
                                   sss_scale=0.2, roughness=0.08)
    cascades = []
    for i in range(6):
        x = -2.5 + i * 1.0 + random.uniform(-0.3, 0.3)
        height = random.uniform(4, 8)
        radius = random.uniform(0.15, 0.35)

        col = geometry.create_cylinder(
            f"Cascade_{i}", radius=radius, depth=height,
            vertices=12, location=(x, 2.2, height / 2))
        geometry.add_displace(col, strength=radius * 0.4,
                              texture_type="CLOUDS", scale=2)
        geometry.shade_smooth(col)
        materials.assign(col, ice_mat)
        cascades.append(col)
    return cascades


# ── Frozen pool ──────────────────────────────────────────────────────────────

def build_frozen_pool():
    pool = geometry.create_plane("FrozenPool", size=8)
    pool.location = (0, 0, 0.01)
    pool_mat = materials.subsurface("PoolIce",
                                    color=(0.8, 0.9, 0.97),
                                    sss_color=(0.6, 0.8, 1.0),
                                    sss_scale=0.08, roughness=0.03)
    materials.assign(pool, pool_mat)

    cracks = []
    crack_mat = materials.principled("Crack",
                                     base_color=(0.4, 0.55, 0.65),
                                     roughness=0.2, metallic=0.0)
    for i in range(8):
        x1 = random.uniform(-3, 3)
        y1 = random.uniform(-3, 1)
        x2 = x1 + random.uniform(-2, 2)
        y2 = y1 + random.uniform(-2, 2)
        pts = [(x1, y1, 0.02),
               ((x1 + x2) / 2 + random.uniform(-0.3, 0.3),
                (y1 + y2) / 2, 0.02),
               (x2, y2, 0.02)]
        crack = geometry.create_curve(f"Crack_{i}", pts, bevel_depth=0.005)
        materials.assign(crack, crack_mat)
        cracks.append(crack)
    return pool, cracks


# ── Snow-covered rocks ───────────────────────────────────────────────────────

def build_snow_rocks():
    rock_mat = materials.principled("SnowRock",
                                    base_color=(0.3, 0.28, 0.27),
                                    roughness=0.8)
    snow_mat = materials.subsurface("SnowCap",
                                    color=(0.95, 0.97, 1.0),
                                    sss_color=(0.8, 0.85, 1.0),
                                    sss_scale=0.05, roughness=0.7)
    rocks = []
    for i in range(10):
        x = random.uniform(-5, 5)
        y = random.uniform(-4, 1.5)
        r = random.uniform(0.3, 0.8)

        rock = geometry.create_sphere(f"Rock_{i}", radius=r,
                                      segments=12, rings=8,
                                      location=(x, y, r * 0.3))
        geometry.add_displace(rock, strength=r * 0.3,
                              texture_type="CLOUDS", scale=2)
        geometry.shade_smooth(rock)
        materials.assign(rock, rock_mat)
        rocks.append(rock)

        snow_cap = geometry.create_sphere(f"Snow_{i}", radius=r * 0.85,
                                          segments=12, rings=8,
                                          location=(x, y, r * 0.65))
        bpy.context.view_layer.objects.active = snow_cap
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.bisect(plane_co=(0, 0, r * 0.55 + y * 0),
                            plane_no=(0, 0, 1), clear_inner=True)
        bpy.ops.object.mode_set(mode="OBJECT")
        materials.assign(snow_cap, snow_mat)
        rocks.append(snow_cap)
    return rocks


# ── Pine trees ───────────────────────────────────────────────────────────────

def build_pine_tree(name, location, height=3.0):
    trunk = geometry.create_cylinder(f"{name}_trunk", radius=0.08,
                                     depth=height * 0.4, vertices=8,
                                     location=(location[0], location[1],
                                               height * 0.2))
    trunk_mat = materials.principled(f"{name}_bark",
                                     base_color=(0.12, 0.08, 0.04),
                                     roughness=0.85)
    materials.assign(trunk, trunk_mat)

    layers = []
    for j in range(4):
        z = height * 0.3 + j * (height * 0.18)
        r = (height * 0.35) * (1 - j * 0.2)
        cone = geometry.create_cone(
            f"{name}_foliage_{j}", radius1=r, radius2=0.0,
            depth=height * 0.25, vertices=8,
            location=(location[0], location[1], z))
        foliage_mat = materials.principled(
            f"{name}_leaf_{j}",
            base_color=(0.04, 0.12 + j * 0.02, 0.03),
            roughness=0.8)
        materials.assign(cone, foliage_mat)
        layers.append(cone)

    snow_mat = materials.subsurface(f"{name}_tree_snow",
                                    color=(0.95, 0.97, 1.0),
                                    sss_color=(0.8, 0.85, 1.0),
                                    sss_scale=0.03, roughness=0.7)
    for j, cone in enumerate(layers):
        z = height * 0.3 + j * (height * 0.18)
        r = (height * 0.35) * (1 - j * 0.2)
        cap = geometry.create_cone(
            f"{name}_snow_{j}", radius1=r * 0.9, radius2=0.0,
            depth=height * 0.08, vertices=8,
            location=(location[0], location[1], z + height * 0.1))
        materials.assign(cap, snow_mat)

    return trunk, layers


def build_forest():
    trees = []
    positions = [
        (-5, -3), (-6, 1), (-4.5, -1), (5, -2), (6, 0.5),
        (4, -3.5), (-3, -5), (3, -5), (0, -5.5),
    ]
    for i, (x, y) in enumerate(positions):
        h = random.uniform(2.5, 4.5)
        build_pine_tree(f"Pine_{i}", (x, y, 0), height=h)


# ── Ground snow ──────────────────────────────────────────────────────────────

def build_snow_ground():
    ground = geometry.create_grid("SnowGround", x_subdivisions=60,
                                  y_subdivisions=60, size=16)
    ground.location.z = -0.05
    geometry.add_displace(ground, strength=0.08, texture_type="CLOUDS",
                          scale=2)
    geometry.shade_smooth(ground)

    snow_mat = materials.subsurface("GroundSnow",
                                    color=(0.92, 0.94, 0.98),
                                    sss_color=(0.75, 0.82, 1.0),
                                    sss_scale=0.04, roughness=0.65)
    materials.assign(ground, snow_mat)
    return ground


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_snow_ground()
    build_cliff()
    build_icicles()
    build_ice_cascade()
    build_frozen_pool()
    build_snow_rocks()
    build_forest()

    scene.setup_world(color=(0.55, 0.65, 0.8), strength=1.5,
                      use_volume=True, volume_density=0.015,
                      volume_color=(0.7, 0.8, 0.95))

    lighting.sun_light("WinterSun", energy=4.0, color=(0.85, 0.9, 1.0),
                       rotation=(math.radians(60), math.radians(10),
                                 math.radians(-30)))

    lighting.area_light("FillBlue", location=(-5, -5, 4),
                        energy=100, color=(0.6, 0.75, 1.0),
                        size_x=5, size_y=5,
                        rotation=(math.radians(-30), 0, math.radians(-30)))

    scene.setup_camera(location=(6, -8, 4), target=(0, 1, 3),
                       lens_mm=35, dof_target=(0, 2, 3), f_stop=5.6)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=1.5,
                                vignette=True, vignette_amount=0.25)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "frozen_waterfall.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "frozen_waterfall.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
