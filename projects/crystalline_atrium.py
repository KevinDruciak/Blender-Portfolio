"""
Crystalline Atrium — Modernist glass pavilion with steel columns,
a floating sculpture, god rays, and a reflecting pool.

Usage:
    blender --factory-startup -b -P projects/crystalline_atrium.py -- --samples 256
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

random.seed(42)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Crystalline Atrium")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Floor ────────────────────────────────────────────────────────────────────

def build_floor():
    floor = geometry.create_plane("MarbleFloor", size=24)
    mat = materials.principled("Marble", base_color=(0.85, 0.83, 0.80),
                               roughness=0.12, metallic=0.0,
                               specular_ior_level=0.7)
    materials.assign(floor, mat)
    geometry.shade_smooth(floor)
    return floor


# ── Columns ──────────────────────────────────────────────────────────────────

def build_columns():
    col_mat = materials.metal("SteelColumn", color=(0.55, 0.56, 0.58),
                              roughness=0.2)
    columns = []
    positions = [
        (-5, -5), (-5, 5), (5, -5), (5, 5),
        (-5, 0), (5, 0), (0, -5), (0, 5)
    ]
    for i, (x, y) in enumerate(positions):
        col = geometry.create_cylinder(
            f"Column_{i}", radius=0.15, depth=8,
            vertices=24, location=(x, y, 4))
        materials.assign(col, col_mat)
        geometry.shade_smooth(col)
        columns.append(col)

        base = geometry.create_cylinder(
            f"ColBase_{i}", radius=0.3, depth=0.2,
            vertices=24, location=(x, y, 0.1))
        materials.assign(base, col_mat)
        columns.append(base)

        cap = geometry.create_cylinder(
            f"ColCap_{i}", radius=0.25, depth=0.15,
            vertices=24, location=(x, y, 7.95))
        materials.assign(cap, col_mat)
        columns.append(cap)
    return columns


# ── Glass walls ──────────────────────────────────────────────────────────────

def build_glass_walls():
    glass_mat = materials.glass("CurtainGlass", color=(0.92, 0.95, 1.0),
                                ior=1.52, roughness=0.01)
    walls = []
    specs = [
        ("GlassN", (0, 6, 4), (12, 0.05, 8)),
        ("GlassS", (0, -6, 4), (12, 0.05, 8)),
        ("GlassE", (6, 0, 4), (0.05, 12, 8)),
        ("GlassW", (-6, 0, 4), (0.05, 12, 8)),
    ]
    for name, loc, scl in specs:
        wall = geometry.create_cube(name, size=1.0, location=loc, scale=scl)
        materials.assign(wall, glass_mat)
        walls.append(wall)
    return walls


# ── Roof beams ───────────────────────────────────────────────────────────────

def build_roof():
    beam_mat = materials.metal("RoofSteel", color=(0.4, 0.42, 0.44),
                               roughness=0.25)
    beams = []
    roof = geometry.create_cube("RoofSlab", size=1.0,
                                location=(0, 0, 8.1),
                                scale=(13, 13, 0.15))
    materials.assign(roof, beam_mat)
    beams.append(roof)

    for i in range(5):
        x = -4 + i * 2
        beam = geometry.create_cube(
            f"RoofBeam_X_{i}", size=1.0,
            location=(x, 0, 7.8), scale=(0.12, 12, 0.25))
        materials.assign(beam, beam_mat)
        beams.append(beam)

    for i in range(5):
        y = -4 + i * 2
        beam = geometry.create_cube(
            f"RoofBeam_Y_{i}", size=1.0,
            location=(0, y, 7.8), scale=(12, 0.12, 0.25))
        materials.assign(beam, beam_mat)
        beams.append(beam)
    return beams


# ── Central sculpture ────────────────────────────────────────────────────────

def build_sculpture():
    sculpt = geometry.create_ico_sphere("Sculpture", radius=1.2,
                                        subdivisions=4,
                                        location=(0, 0, 3.5))
    geometry.add_displace(sculpt, strength=0.4, texture_type="VORONOI",
                          scale=2.0)
    geometry.add_subdivision(sculpt, levels=2)
    geometry.shade_smooth(sculpt)

    mat = materials.principled("SculptMat",
                               base_color=(0.02, 0.02, 0.03),
                               metallic=1.0, roughness=0.05)
    materials.assign(sculpt, mat)

    pedestal = geometry.create_cylinder("Pedestal", radius=0.5, depth=0.3,
                                        vertices=64,
                                        location=(0, 0, 0.15))
    ped_mat = materials.principled("PedestalMat",
                                   base_color=(0.15, 0.15, 0.16),
                                   roughness=0.1, metallic=0.9)
    materials.assign(pedestal, ped_mat)
    geometry.shade_smooth(pedestal)
    return sculpt, pedestal


# ── Reflecting pool ──────────────────────────────────────────────────────────

def build_pool():
    rim = geometry.create_cube("PoolRim", size=1.0,
                               location=(0, -3, 0.15),
                               scale=(4, 2, 0.3))
    rim_mat = materials.principled("PoolRimMat",
                                   base_color=(0.6, 0.58, 0.55),
                                   roughness=0.3)
    materials.assign(rim, rim_mat)

    water = geometry.create_plane("PoolWater", size=1.0)
    water.scale = (3.8, 1.8, 1)
    water.location = (0, -3, 0.28)
    bpy.ops.object.transform_apply(scale=True)
    water_mat = materials.principled("Water",
                                     base_color=(0.01, 0.05, 0.08),
                                     roughness=0.02, metallic=0.0,
                                     specular_ior_level=0.9)
    materials.assign(water, water_mat)
    return rim, water


# ── Bench ────────────────────────────────────────────────────────────────────

def build_bench(location):
    seat = geometry.create_cube("BenchSeat", size=1.0, location=location,
                                scale=(2.0, 0.5, 0.08))
    seat.location.z += 0.45
    mat = materials.principled("BenchWood",
                               base_color=(0.25, 0.15, 0.08),
                               roughness=0.55)
    materials.assign(seat, mat)

    legs = []
    for dx in [-0.8, 0.8]:
        leg = geometry.create_cube(
            f"BenchLeg_{dx}", size=1.0,
            location=(location[0] + dx, location[1], 0.22),
            scale=(0.06, 0.4, 0.42))
        leg_mat = materials.metal("BenchLegMat", color=(0.3, 0.3, 0.32),
                                  roughness=0.3)
        materials.assign(leg, leg_mat)
        legs.append(leg)
    return seat, legs


# ── Potted trees ─────────────────────────────────────────────────────────────

def build_potted_tree(location, name_prefix):
    pot = geometry.create_cylinder(f"{name_prefix}_Pot", radius=0.3,
                                   depth=0.5, vertices=16,
                                   location=(location[0], location[1], 0.25))
    pot_mat = materials.ceramic(f"{name_prefix}_PotMat",
                                color=(0.7, 0.68, 0.65))
    materials.assign(pot, pot_mat)
    geometry.shade_smooth(pot)

    trunk = geometry.create_cylinder(f"{name_prefix}_Trunk", radius=0.04,
                                     depth=1.5, vertices=8,
                                     location=(location[0], location[1], 1.25))
    trunk_mat = materials.principled(f"{name_prefix}_Bark",
                                     base_color=(0.12, 0.08, 0.04),
                                     roughness=0.8)
    materials.assign(trunk, trunk_mat)

    canopy = geometry.create_sphere(f"{name_prefix}_Canopy", radius=0.6,
                                    segments=16, rings=12,
                                    location=(location[0], location[1], 2.2))
    canopy_mat = materials.principled(f"{name_prefix}_Leaf",
                                      base_color=(0.05, 0.2, 0.05),
                                      roughness=0.7)
    materials.assign(canopy, canopy_mat)
    return pot, trunk, canopy


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_floor()
    build_columns()
    build_glass_walls()
    build_roof()
    build_sculpture()
    build_pool()
    build_bench(location=(4, 2, 0))
    build_potted_tree(location=(-3.5, 3.5, 0), name_prefix="TreeA")
    build_potted_tree(location=(3.5, 3.5, 0), name_prefix="TreeB")

    scene.setup_world(color=(0.6, 0.7, 0.9), strength=2.0,
                      use_volume=True, volume_density=0.005)

    lighting.area_light("SkyLight", location=(0, 0, 9),
                        energy=500, color=(0.95, 0.97, 1.0),
                        size_x=10, size_y=10,
                        rotation=(0, 0, 0))

    lighting.area_light("SideFill", location=(7, -3, 5),
                        energy=120, color=(1.0, 0.95, 0.85),
                        size_x=4, size_y=4,
                        rotation=(math.radians(-30), math.radians(20), 0))

    scene.setup_camera(location=(8, -8, 4), target=(0, 0, 3),
                       lens_mm=35, dof_target=(0, 0, 3.5), f_stop=5.6)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=1.2,
                                vignette=True, vignette_amount=0.3)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "crystalline_atrium.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "crystalline_atrium.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
