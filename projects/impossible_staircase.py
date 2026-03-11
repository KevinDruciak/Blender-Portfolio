"""
Impossible Staircase — Penrose staircase illusion with four staircases
forming a continuous loop, architectural columns, arched doorways,
miniature figures, and a water channel.

Usage:
    blender --factory-startup -b -P projects/impossible_staircase.py -- --samples 256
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

STEP_W = 0.8
STEP_D = 0.3
STEP_H = 0.2
STEPS_PER_SIDE = 8
PLATFORM_SIZE = 2.5


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Impossible Staircase")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Materials ────────────────────────────────────────────────────────────────

def _stone_mat():
    return materials.principled("MedStone",
                                base_color=(0.72, 0.65, 0.55),
                                roughness=0.7)


def _tile_mat():
    return materials.principled("FloorTile",
                                base_color=(0.6, 0.55, 0.48),
                                roughness=0.5)


def _column_mat():
    return materials.principled("ColumnStone",
                                base_color=(0.78, 0.72, 0.62),
                                roughness=0.55)


def _water_mat():
    return materials.principled("WaterChannel",
                                base_color=(0.1, 0.3, 0.5),
                                roughness=0.02, metallic=0.0,
                                specular_ior_level=0.9)


# ── Staircase side ──────────────────────────────────────────────────────────

def build_staircase_side(name, start_pos, direction, base_height):
    """Build one side of the Penrose staircase (ascending steps)."""
    stone = _stone_mat()
    steps = []
    dx, dy = direction

    for i in range(STEPS_PER_SIDE):
        x = start_pos[0] + dx * i * STEP_D
        y = start_pos[1] + dy * i * STEP_D
        z = base_height + i * STEP_H

        step = geometry.create_cube(
            f"{name}_step_{i}", size=1.0,
            location=(x, y, z),
            scale=(STEP_W, STEP_D, STEP_H))
        materials.assign(step, stone)
        steps.append(step)

    return steps


# ── Corner platforms ─────────────────────────────────────────────────────────

def build_platforms():
    stone = _stone_mat()
    tile = _tile_mat()

    total_rise = STEPS_PER_SIDE * STEP_H
    half = PLATFORM_SIZE / 2
    run = STEPS_PER_SIDE * STEP_D

    corners = [
        ((-half, -half - run / 2), 0),
        ((half + run / 2, -half), total_rise),
        ((half, half + run / 2), total_rise * 2),
        ((-half - run / 2, half), total_rise * 3),
    ]

    platforms = []
    for i, ((cx, cy), z) in enumerate(corners):
        plat = geometry.create_cube(
            f"Platform_{i}", size=1.0,
            location=(cx, cy, z - STEP_H / 2),
            scale=(PLATFORM_SIZE, PLATFORM_SIZE, STEP_H))
        materials.assign(plat, tile)
        platforms.append(plat)

        support = geometry.create_cube(
            f"Support_{i}", size=1.0,
            location=(cx, cy, z / 2 - STEP_H),
            scale=(PLATFORM_SIZE * 0.9, PLATFORM_SIZE * 0.9, max(z, 0.3)))
        materials.assign(support, stone)
        platforms.append(support)

    return platforms, corners


# ── All four staircases ──────────────────────────────────────────────────────

def build_all_stairs(corners):
    total_rise = STEPS_PER_SIDE * STEP_H
    half = PLATFORM_SIZE / 2
    run = STEPS_PER_SIDE * STEP_D

    directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    all_steps = []

    for i, ((cx, cy), z) in enumerate(corners):
        dx, dy = directions[i]
        start = (cx + dx * half, cy + dy * half, z)
        steps = build_staircase_side(f"Stair_{i}", start,
                                     (dx, dy), z)
        all_steps.extend(steps)
    return all_steps


# ── Columns with arches ─────────────────────────────────────────────────────

def build_columns():
    col_mat = _column_mat()
    columns = []

    for i, ((cx, cy), z) in enumerate([
        ((-3, -3), 0), ((3, -3), 0), ((3, 3), 0), ((-3, 3), 0),
        ((-5, 0), 0), ((5, 0), 0), ((0, -5), 0), ((0, 5), 0),
    ]):
        col = geometry.create_cylinder(
            f"Col_{i}", radius=0.12, depth=5,
            vertices=16, location=(cx, cy, 2.5))
        materials.assign(col, col_mat)
        geometry.shade_smooth(col)
        columns.append(col)

        base = geometry.create_cube(
            f"ColBase_{i}", size=1.0,
            location=(cx, cy, 0.1), scale=(0.35, 0.35, 0.2))
        materials.assign(base, col_mat)
        columns.append(base)

        cap = geometry.create_cube(
            f"ColCap_{i}", size=1.0,
            location=(cx, cy, 4.9), scale=(0.3, 0.3, 0.15))
        materials.assign(cap, col_mat)
        columns.append(cap)

    return columns


# ── Arched doorways ──────────────────────────────────────────────────────────

def build_arches():
    stone = _stone_mat()
    arches = []

    arch_positions = [
        ((0, -5.5, 2.5), (0, 0, 0)),
        ((0, 5.5, 2.5), (0, 0, math.radians(180))),
        ((-5.5, 0, 2.5), (0, 0, math.radians(90))),
        ((5.5, 0, 2.5), (0, 0, math.radians(-90))),
    ]

    for i, (loc, rot) in enumerate(arch_positions):
        frame_l = geometry.create_cube(
            f"ArchL_{i}", size=1.0,
            location=(loc[0] - 0.6, loc[1], loc[2]),
            scale=(0.15, 0.3, 2.5))
        materials.assign(frame_l, stone)

        frame_r = geometry.create_cube(
            f"ArchR_{i}", size=1.0,
            location=(loc[0] + 0.6, loc[1], loc[2]),
            scale=(0.15, 0.3, 2.5))
        materials.assign(frame_r, stone)

        keystone = geometry.create_cube(
            f"Key_{i}", size=1.0,
            location=(loc[0], loc[1], loc[2] + 1.3),
            scale=(1.4, 0.3, 0.2))
        materials.assign(keystone, stone)

        arch_curve_pts = [
            (loc[0] - 0.6, loc[1], loc[2] + 1.0),
            (loc[0], loc[1], loc[2] + 1.5),
            (loc[0] + 0.6, loc[1], loc[2] + 1.0),
        ]
        arch = geometry.create_curve(f"ArchCurve_{i}", arch_curve_pts,
                                     bevel_depth=0.06)
        materials.assign(arch, stone)

        arches.extend([frame_l, frame_r, keystone, arch])
    return arches


# ── Miniature figures ────────────────────────────────────────────────────────

def build_figure(name, location, rotation_z=0):
    """Simple humanoid silhouette: torso + head + limbs."""
    fig_mat = materials.principled(f"{name}_mat",
                                   base_color=(0.2, 0.15, 0.1),
                                   roughness=0.7)

    torso = geometry.create_cube(f"{name}_torso", size=1.0,
                                 location=location,
                                 scale=(0.08, 0.05, 0.15))
    torso.location.z += 0.2
    materials.assign(torso, fig_mat)

    head = geometry.create_sphere(f"{name}_head", radius=0.04,
                                  segments=8, rings=6,
                                  location=(location[0], location[1],
                                            location[2] + 0.32))
    materials.assign(head, fig_mat)

    parts = [torso, head]

    for side in [-1, 1]:
        leg = geometry.create_cube(
            f"{name}_leg_{side}", size=1.0,
            location=(location[0] + side * 0.03, location[1],
                      location[2] + 0.05),
            scale=(0.025, 0.03, 0.12))
        materials.assign(leg, fig_mat)
        parts.append(leg)

    for obj in parts:
        obj.rotation_euler.z = rotation_z

    return parts


def build_figures(corners):
    figures = []
    for i, ((cx, cy), z) in enumerate(corners):
        angle = (math.pi / 2) * i
        fig = build_figure(f"Fig_{i}",
                           location=(cx, cy, z + STEP_H / 2),
                           rotation_z=angle)
        figures.extend(fig)
    return figures


# ── Water channel ────────────────────────────────────────────────────────────

def build_water_channel(corners):
    water = _water_mat()
    channels = []

    for i in range(len(corners)):
        (cx1, cy1), z1 = corners[i]
        (cx2, cy2), z2 = corners[(i + 1) % len(corners)]

        mid_x = (cx1 + cx2) / 2
        mid_y = (cy1 + cy2) / 2
        mid_z = (z1 + z2) / 2

        dx = cx2 - cx1
        dy = cy2 - cy1
        length = math.sqrt(dx * dx + dy * dy)
        angle = math.atan2(dy, dx)

        channel = geometry.create_cube(
            f"Channel_{i}", size=1.0,
            location=(mid_x, mid_y, mid_z + STEP_H * 0.3),
            scale=(length, 0.12, 0.04))
        channel.rotation_euler.z = angle
        materials.assign(channel, water)
        channels.append(channel)
    return channels


# ── Tiled floor ──────────────────────────────────────────────────────────────

def build_floor():
    floor = geometry.create_plane("MainFloor", size=16)
    floor.location.z = -0.5
    floor_mat = _tile_mat()
    materials.assign(floor, floor_mat)
    return floor


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_floor()
    platforms, corners = build_platforms()
    build_all_stairs(corners)
    build_columns()
    build_arches()
    build_figures(corners)
    build_water_channel(corners)

    scene.setup_world(color=(0.5, 0.55, 0.65), strength=1.2)

    lighting.sun_light("DappledSun", energy=4.0,
                       color=(1.0, 0.95, 0.85),
                       rotation=(math.radians(55), math.radians(25),
                                 math.radians(35)))

    lighting.area_light("FillWarm", location=(-6, -4, 5),
                        energy=120, color=(1.0, 0.9, 0.8),
                        size_x=5, size_y=5,
                        rotation=(math.radians(-40), 0, math.radians(-20)))

    lighting.area_light("AmbientCool", location=(4, 6, 8),
                        energy=60, color=(0.8, 0.85, 1.0),
                        size_x=8, size_y=8,
                        rotation=(math.radians(-50), 0, math.radians(20)))

    scene.setup_ortho_camera(
        location=(8, -8, 10), target=(0, 0, 1.5), ortho_scale=12)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=False, vignette=True,
                                vignette_amount=0.3)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "impossible_staircase.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "impossible_staircase.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
