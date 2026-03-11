"""
Neon Noir Cityscape — Cyberpunk rain-slick alley with neon signage,
volumetric fog, reflective puddles, and moody Cycles lighting.

Usage:
    blender --factory-startup -b -P projects/neon_noir_cityscape.py -- --samples 256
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

random.seed(77)

# ── CLI ──────────────────────────────────────────────────────────────────────

def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Neon Noir Cityscape")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)

# ── Building facade ──────────────────────────────────────────────────────────

def build_facade(name, location, width, height, depth, window_rows, window_cols):
    """Procedural building wall with punched window openings."""
    wall = geometry.create_cube(name, size=1.0, location=location,
                                scale=(width, depth, height))
    wall.location.z += height / 2

    wall_mat = materials.principled(f"{name}_concrete",
                                    base_color=(0.06, 0.06, 0.07),
                                    roughness=0.85)
    materials.assign(wall, wall_mat)

    win_w = (width * 0.7) / window_cols
    win_h = (height * 0.65) / window_rows
    x_start = location[0] - (width * 0.35)
    z_start = height * 0.2

    for row in range(window_rows):
        for col in range(window_cols):
            if random.random() < 0.15:
                continue
            wx = x_start + col * win_w + win_w / 2
            wz = z_start + row * win_h + win_h / 2
            wy = location[1] - depth / 2 - 0.01

            win = geometry.create_plane(f"{name}_win_{row}_{col}", size=1.0)
            win.scale = (win_w * 0.8, win_h * 0.8, 1)
            win.location = (wx, wy, wz)
            win.rotation_euler.x = math.radians(90)
            bpy.ops.object.transform_apply(scale=True)

            lit = random.random() < 0.6
            if lit:
                temp = random.choice([
                    (1.0, 0.85, 0.5), (0.5, 0.8, 1.0), (0.4, 1.0, 0.6)
                ])
                win_mat = materials.emissive(
                    f"{name}_win_e_{row}_{col}", color=temp,
                    strength=random.uniform(1, 5))
            else:
                win_mat = materials.principled(
                    f"{name}_win_d_{row}_{col}",
                    base_color=(0.02, 0.02, 0.03), roughness=0.3)
            materials.assign(win, win_mat)

    return wall

# ── Ground ───────────────────────────────────────────────────────────────────

def build_ground():
    ground = geometry.create_plane("Ground", size=30)
    ground_mat = materials.principled("WetAsphalt",
                                      base_color=(0.02, 0.02, 0.025),
                                      roughness=0.08, metallic=0.0,
                                      specular_ior_level=0.9)
    materials.assign(ground, ground_mat)
    return ground

# ── Street props ─────────────────────────────────────────────────────────────

def build_dumpster(location):
    body = geometry.create_cube("Dumpster", size=1.0, location=location,
                                scale=(1.2, 0.8, 0.9))
    body.location.z += 0.45
    mat = materials.principled("DumpsterMetal",
                               base_color=(0.08, 0.15, 0.08),
                               metallic=0.7, roughness=0.6)
    materials.assign(body, mat)
    return body


def build_fire_escape(location, floors=4):
    objs = []
    for i in range(floors):
        platform = geometry.create_cube(
            f"FE_platform_{i}", size=1.0, location=(
                location[0], location[1], 2.5 + i * 3.0),
            scale=(1.8, 0.6, 0.05))
        rail_mat = materials.metal("FE_metal", color=(0.2, 0.18, 0.16),
                                   roughness=0.5)
        materials.assign(platform, rail_mat)
        objs.append(platform)

        rail = geometry.create_cube(
            f"FE_rail_{i}", size=1.0, location=(
                location[0] - 0.85, location[1], 2.5 + i * 3.0 + 0.5),
            scale=(0.03, 0.6, 0.5))
        materials.assign(rail, rail_mat)
        objs.append(rail)
    return objs


def build_cables(count=5):
    cables = []
    for i in range(count):
        x = random.uniform(-4, 4)
        pts = [
            (x, -5, random.uniform(6, 10)),
            (x + random.uniform(-1, 1), 0, random.uniform(5, 8)),
            (x + random.uniform(-1, 1), 5, random.uniform(6, 10)),
        ]
        cable = geometry.create_curve(f"Cable_{i}", pts, bevel_depth=0.015)
        cable_mat = materials.principled(f"Cable_mat_{i}",
                                         base_color=(0.02, 0.02, 0.02),
                                         roughness=0.7)
        materials.assign(cable, cable_mat)
        cables.append(cable)
    return cables


def build_manhole(location):
    cover = geometry.create_cylinder("Manhole", radius=0.4, depth=0.03,
                                     vertices=32, location=location)
    cover.location.z = 0.015
    mat = materials.metal("ManholeMetal", color=(0.15, 0.14, 0.13),
                          roughness=0.6)
    materials.assign(cover, mat)
    return cover

# ── Neon signs ───────────────────────────────────────────────────────────────

def build_neon_signs():
    signs = []

    s1_obj, s1_light = lighting.neon_tube(
        "Neon_Pink_1", start=(-3, -4.4, 5.5), end=(0, -4.4, 5.5),
        color=(1.0, 0.05, 0.3), energy=20)
    signs.extend([s1_obj, s1_light])

    s2_obj, s2_light = lighting.neon_tube(
        "Neon_Cyan_1", start=(1, -4.4, 7.0), end=(4, -4.4, 7.0),
        color=(0.0, 0.8, 1.0), energy=18)
    signs.extend([s2_obj, s2_light])

    s3_obj, s3_light = lighting.neon_tube(
        "Neon_Amber_1", start=(-2, 4.4, 4.0), end=(2, 4.4, 4.0),
        color=(1.0, 0.6, 0.05), energy=12)
    signs.extend([s3_obj, s3_light])

    vert1_obj, vert1_light = lighting.neon_tube(
        "Neon_Pink_V", start=(4.5, -4.4, 3), end=(4.5, -4.4, 6),
        color=(1.0, 0.1, 0.5), energy=15)
    signs.extend([vert1_obj, vert1_light])

    return signs

# ── Street lamps ─────────────────────────────────────────────────────────────

def build_street_lamps():
    lamps = []
    for i, x in enumerate([-5, 0, 5]):
        pole = geometry.create_cylinder(
            f"LampPole_{i}", radius=0.05, depth=4.0, vertices=8,
            location=(x, -2, 2))
        pole_mat = materials.metal(f"LampPole_mat_{i}",
                                   color=(0.1, 0.1, 0.1), roughness=0.4)
        materials.assign(pole, pole_mat)
        lamps.append(pole)

        light = lighting.point_light(
            f"StreetLight_{i}", location=(x, -2, 4.2),
            energy=80, color=(1.0, 0.85, 0.6), radius=0.2)
        lamps.append(light)
    return lamps

# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_ground()

    build_facade("Building_L", location=(-6, 0, 0),
                 width=5, height=14, depth=4,
                 window_rows=5, window_cols=4)
    build_facade("Building_R", location=(6, 0, 0),
                 width=5, height=18, depth=4,
                 window_rows=7, window_cols=4)
    build_facade("Building_Back", location=(0, 8, 0),
                 width=14, height=12, depth=3,
                 window_rows=4, window_cols=8)

    build_dumpster(location=(3, 3, 0))
    build_fire_escape(location=(-3.5, -4.2, 0), floors=4)
    build_cables(count=6)
    build_manhole(location=(1, -1, 0))
    build_neon_signs()
    build_street_lamps()

    scene.setup_world(color=(0.001, 0.001, 0.005), strength=0.5,
                      use_volume=True, volume_density=0.04,
                      volume_color=(0.4, 0.45, 0.6))

    scene.setup_camera(
        location=(0, -9, 3.5), target=(0, 2, 4), lens_mm=28,
        dof_target=(0, 0, 4), f_stop=4.0)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=0.6)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "neon_noir_cityscape.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "neon_noir_cityscape.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
