"""
Voronoi Sculpture Garden — Abstract Voronoi-fractured monoliths set in
a zen garden with raked sand, polished stone, and soft overcast lighting.

Usage:
    blender --factory-startup -b -P projects/voronoi_sculpture_garden.py -- --samples 256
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

random.seed(99)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Voronoi Sculpture Garden")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Zen garden ground ────────────────────────────────────────────────────────

def build_garden_ground():
    ground = geometry.create_grid("ZenGround", x_subdivisions=100,
                                  y_subdivisions=100, size=20)
    geometry.add_displace(ground, strength=0.06, texture_type="WOOD",
                          scale=0.3)
    geometry.shade_smooth(ground)

    mat = materials.principled("RakedSand",
                               base_color=(0.75, 0.72, 0.65),
                               roughness=0.9, specular_ior_level=0.2)
    materials.assign(ground, mat)

    border = geometry.create_cube("GardenBorder", size=1.0,
                                  location=(0, 0, 0.15),
                                  scale=(21, 21, 0.3))

    inner = geometry.create_cube("GardenBorderInner", size=1.0,
                                 location=(0, 0, 0.15),
                                 scale=(20, 20, 0.5))
    geometry.boolean_op(border, inner, operation="DIFFERENCE")

    border_mat = materials.principled("BorderStone",
                                      base_color=(0.35, 0.33, 0.30),
                                      roughness=0.65)
    materials.assign(border, border_mat)
    return ground, border


# ── Monolith sculptures ──────────────────────────────────────────────────────

def build_monolith(name, location, height, material_fn):
    """Create a Voronoi-displaced abstract monolith."""
    base = geometry.create_cube(name, size=1.0, location=location,
                                scale=(0.8, 0.8, height))
    base.location.z = height / 2

    geometry.add_subdivision(base, levels=3)
    geometry.add_displace(base, strength=0.3, texture_type="VORONOI",
                          scale=1.5)
    geometry.add_bevel(base, width=0.02, segments=2)
    geometry.shade_smooth(base)

    mat = material_fn(name + "_mat")
    materials.assign(base, mat)
    return base


def mat_polished_stone(name):
    return materials.principled(name, base_color=(0.15, 0.14, 0.13),
                                roughness=0.08, metallic=0.0,
                                specular_ior_level=0.8)


def mat_rusted_metal(name):
    return materials.aged_metal(name,
                                base_color=(0.45, 0.25, 0.12),
                                patina_color=(0.55, 0.35, 0.15),
                                roughness=0.7, patina_amount=0.5)


def mat_matte_ceramic(name):
    return materials.ceramic(name, color=(0.92, 0.90, 0.87), roughness=0.35)


def mat_dark_bronze(name):
    return materials.aged_metal(name,
                                base_color=(0.18, 0.12, 0.06),
                                patina_color=(0.15, 0.35, 0.25),
                                roughness=0.45, patina_amount=0.4)


def build_sculptures():
    configs = [
        ("Monolith_A", (-3, 2, 0), 3.5, mat_polished_stone),
        ("Monolith_B", (2.5, -1, 0), 2.8, mat_rusted_metal),
        ("Monolith_C", (-1, -3.5, 0), 4.0, mat_matte_ceramic),
        ("Monolith_D", (4, 3.5, 0), 2.2, mat_dark_bronze),
        ("Monolith_E", (0, 1, 0), 3.0, mat_polished_stone),
    ]
    monoliths = []
    for name, loc, height, mat_fn in configs:
        m = build_monolith(name, loc, height, mat_fn)
        m.rotation_euler.z = random.uniform(0, math.pi)
        monoliths.append(m)
    return monoliths


# ── Accent stones ────────────────────────────────────────────────────────────

def build_accent_stones():
    stone_mat = materials.principled("AccentStone",
                                     base_color=(0.3, 0.28, 0.26),
                                     roughness=0.75)
    stones = []
    for i in range(12):
        x = random.uniform(-8, 8)
        y = random.uniform(-8, 8)
        r = random.uniform(0.1, 0.35)
        stone = geometry.create_sphere(f"Stone_{i}", radius=r,
                                       segments=12, rings=8,
                                       location=(x, y, r * 0.4))
        geometry.add_displace(stone, strength=r * 0.3,
                              texture_type="CLOUDS", scale=2.0)
        geometry.shade_smooth(stone)
        materials.assign(stone, stone_mat)
        stones.append(stone)
    return stones


# ── Moss patches ─────────────────────────────────────────────────────────────

def build_moss_patches():
    moss_mat = materials.principled("Moss",
                                    base_color=(0.05, 0.15, 0.03),
                                    roughness=0.95)
    patches = []
    for i in range(8):
        x = random.uniform(-7, 7)
        y = random.uniform(-7, 7)
        patch = geometry.create_plane(f"Moss_{i}", size=random.uniform(0.3, 0.8))
        patch.location = (x, y, 0.01)
        materials.assign(patch, moss_mat)
        patches.append(patch)
    return patches


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_garden_ground()
    build_sculptures()
    build_accent_stones()
    build_moss_patches()

    lighting.hdri_sky(strength=0.6, sun_elevation=45, sun_rotation=120)

    lighting.area_light("OvercastKey", location=(5, -5, 8),
                        energy=250, color=(0.95, 0.95, 1.0),
                        size_x=8, size_y=8,
                        rotation=(math.radians(-45), 0, math.radians(30)))

    lighting.area_light("FillSoft", location=(-6, 3, 6),
                        energy=80, color=(0.9, 0.92, 1.0),
                        size_x=6, size_y=6,
                        rotation=(math.radians(-30), 0, math.radians(-20)))

    scene.setup_camera(location=(9, -7, 5), target=(0, 0, 1.5),
                       lens_mm=50, dof_target=(0, 0, 1.5), f_stop=2.8)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=False, vignette=True,
                                vignette_amount=0.35)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "voronoi_sculpture_garden.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "voronoi_sculpture_garden.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
