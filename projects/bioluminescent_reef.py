"""
Bioluminescent Reef — Underwater coral reef with glowing coral formations,
translucent jellyfish, fish schools, and deep-sea volumetric absorption.

Usage:
    blender --factory-startup -b -P projects/bioluminescent_reef.py -- --samples 256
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

random.seed(55)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Bioluminescent Reef")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Seabed ───────────────────────────────────────────────────────────────────

def build_seabed():
    bed = geometry.create_grid("Seabed", x_subdivisions=80,
                               y_subdivisions=80, size=20)
    geometry.add_displace(bed, strength=0.3, texture_type="CLOUDS", scale=1.5)
    geometry.shade_smooth(bed)

    mat = materials.principled("Sand",
                               base_color=(0.35, 0.30, 0.22),
                               roughness=0.95)
    materials.assign(bed, mat)
    return bed


# ── Branching coral ──────────────────────────────────────────────────────────

def build_branching_coral(name, location, color, glow_color, depth=3):
    """Recursive branching coral using cylinders."""
    branches = []

    def _branch(loc, direction, radius, remaining):
        if remaining <= 0 or radius < 0.02:
            return
        length = random.uniform(0.4, 0.8)
        end = mathutils.Vector(loc) + mathutils.Vector(direction) * length

        cyl = geometry.create_cylinder(
            f"{name}_br_{len(branches)}", radius=radius,
            depth=length, vertices=8,
            location=((loc[0] + end.x) / 2,
                      (loc[1] + end.y) / 2,
                      (loc[2] + end.z) / 2))

        dir_vec = mathutils.Vector(direction)
        rot = dir_vec.to_track_quat("Z", "Y").to_euler()
        cyl.rotation_euler = rot
        geometry.shade_smooth(cyl)
        branches.append(cyl)

        for _ in range(random.randint(2, 3)):
            new_dir = (
                direction[0] + random.uniform(-0.4, 0.4),
                direction[1] + random.uniform(-0.4, 0.4),
                direction[2] + random.uniform(0.2, 0.6)
            )
            mag = math.sqrt(sum(d * d for d in new_dir))
            new_dir = tuple(d / mag for d in new_dir)
            _branch(end, new_dir, radius * 0.65, remaining - 1)

    _branch(location, (0, 0, 1), 0.08, depth)

    mat = materials.principled(f"{name}_mat", base_color=color,
                               emission_color=glow_color,
                               emission_strength=3.0, roughness=0.6)
    for b in branches:
        materials.assign(b, mat)
    return branches


# ── Brain coral ──────────────────────────────────────────────────────────────

def build_brain_coral(name, location, radius=0.6):
    coral = geometry.create_sphere(name, radius=radius, segments=24,
                                   rings=16, location=location)
    geometry.add_displace(coral, strength=radius * 0.25,
                          texture_type="MUSGRAVE", scale=3.0)
    geometry.shade_smooth(coral)

    mat = materials.principled(f"{name}_mat",
                               base_color=(0.6, 0.2, 0.5),
                               emission_color=(0.8, 0.3, 0.7),
                               emission_strength=2.0, roughness=0.7)
    materials.assign(coral, mat)
    return coral


# ── Fan coral ────────────────────────────────────────────────────────────────

def build_fan_coral(name, location, size=1.2):
    fan = geometry.create_plane(f"{name}", size=size)
    fan.location = mathutils.Vector(location)
    fan.location.z += size / 2
    fan.rotation_euler.x = math.radians(80)
    fan.rotation_euler.z = random.uniform(0, math.pi * 2)

    geometry.add_subdivision(fan, levels=3)
    geometry.add_displace(fan, strength=0.1, texture_type="CLOUDS", scale=2)
    geometry.shade_smooth(fan)

    mat = materials.translucent(f"{name}_mat",
                                color=(0.1, 0.8, 0.5),
                                mix_factor=0.6, roughness=0.4)
    materials.assign(fan, mat)
    return fan


# ── Jellyfish ────────────────────────────────────────────────────────────────

def build_jellyfish(name, location):
    bell = geometry.create_sphere(f"{name}_bell", radius=0.5,
                                  segments=24, rings=16, location=location)
    bpy.context.view_layer.objects.active = bell
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.bisect(plane_co=(0, 0, location[2]),
                        plane_no=(0, 0, 1), clear_inner=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    geometry.shade_smooth(bell)

    bell_mat = materials.translucent(f"{name}_bell_mat",
                                     color=(0.5, 0.7, 1.0),
                                     mix_factor=0.7, roughness=0.1)
    materials.assign(bell, bell_mat)

    tentacles = []
    for i in range(8):
        angle = (2 * math.pi / 8) * i
        r = 0.3
        x = location[0] + math.cos(angle) * r
        y = location[1] + math.sin(angle) * r

        pts = [
            (x, y, location[2]),
            (x + random.uniform(-0.1, 0.1), y + random.uniform(-0.1, 0.1),
             location[2] - 0.8),
            (x + random.uniform(-0.2, 0.2), y + random.uniform(-0.2, 0.2),
             location[2] - 1.6),
        ]
        tent = geometry.create_curve(f"{name}_tent_{i}", pts,
                                     bevel_depth=0.015)
        tent_mat = materials.emissive(f"{name}_tent_mat_{i}",
                                      color=(0.3, 0.6, 1.0), strength=5)
        materials.assign(tent, tent_mat)
        tentacles.append(tent)

    glow = lighting.point_light(f"{name}_glow", location=location,
                                energy=30, color=(0.3, 0.5, 1.0), radius=0.8)
    return bell, tentacles, glow


# ── Fish school ──────────────────────────────────────────────────────────────

def build_fish_school(center, count=15, spread=3.0):
    fish_mat = materials.principled("FishScale",
                                    base_color=(0.5, 0.6, 0.8),
                                    metallic=0.3, roughness=0.25)
    fish = []
    for i in range(count):
        loc = (
            center[0] + random.uniform(-spread, spread),
            center[1] + random.uniform(-spread, spread),
            center[2] + random.uniform(-spread * 0.3, spread * 0.3)
        )
        body = geometry.create_cone(f"Fish_{i}", radius1=0.06,
                                    radius2=0.01, depth=0.2,
                                    vertices=6, location=loc)
        body.rotation_euler.y = math.radians(-90)
        body.rotation_euler.z = random.uniform(0, math.pi * 2)
        materials.assign(body, fish_mat)
        fish.append(body)
    return fish


# ── Anemones ─────────────────────────────────────────────────────────────────

def build_anemone(name, location):
    base = geometry.create_cylinder(f"{name}_base", radius=0.15,
                                    depth=0.2, vertices=12,
                                    location=location)
    base.location.z += 0.1
    base_mat = materials.principled(f"{name}_base_mat",
                                    base_color=(0.5, 0.1, 0.3),
                                    roughness=0.8)
    materials.assign(base, base_mat)

    tendrils = []
    for i in range(10):
        angle = (2 * math.pi / 10) * i
        x = location[0] + math.cos(angle) * 0.1
        y = location[1] + math.sin(angle) * 0.1
        pts = [
            (x, y, location[2] + 0.2),
            (x + math.cos(angle) * 0.08, y + math.sin(angle) * 0.08,
             location[2] + 0.45),
            (x + math.cos(angle) * 0.12, y + math.sin(angle) * 0.12,
             location[2] + 0.6),
        ]
        t = geometry.create_curve(f"{name}_t_{i}", pts, bevel_depth=0.012)
        t_mat = materials.emissive(f"{name}_t_mat_{i}",
                                   color=(1.0, 0.3, 0.5), strength=2)
        materials.assign(t, t_mat)
        tendrils.append(t)
    return base, tendrils


# ── Sea urchins & shells ─────────────────────────────────────────────────────

def build_sea_urchins(count=5):
    mat = materials.principled("Urchin", base_color=(0.1, 0.05, 0.15),
                               roughness=0.6)
    urchins = []
    for i in range(count):
        loc = (random.uniform(-6, 6), random.uniform(-6, 6), 0.15)
        u = geometry.create_ico_sphere(f"Urchin_{i}", radius=0.12,
                                       subdivisions=2, location=loc)
        geometry.add_displace(u, strength=0.06, texture_type="STUCCI",
                              scale=4)
        materials.assign(u, mat)
        urchins.append(u)
    return urchins


# ── Underwater world ─────────────────────────────────────────────────────────

def setup_underwater_world():
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0, 0.03, 0.08, 1.0)
    bg.inputs["Strength"].default_value = 0.3
    bg.location = (0, 300)

    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.0, 0.15, 0.3, 1.0)
    vol.inputs["Density"].default_value = 0.08
    vol.location = (0, 0)

    output = nt.nodes.new("ShaderNodeOutputWorld")
    output.location = (300, 150)
    nt.links.new(bg.outputs["Background"], output.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], output.inputs["Volume"])


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_seabed()

    coral_configs = [
        ("CoralA", (-2, 1, 0), (0.8, 0.2, 0.3), (1.0, 0.3, 0.4)),
        ("CoralB", (3, -2, 0), (0.2, 0.6, 0.8), (0.3, 0.8, 1.0)),
        ("CoralC", (-4, -3, 0), (0.9, 0.5, 0.1), (1.0, 0.7, 0.2)),
        ("CoralD", (1, 4, 0), (0.3, 0.8, 0.4), (0.4, 1.0, 0.5)),
    ]
    for name, loc, color, glow in coral_configs:
        build_branching_coral(name, loc, color, glow, depth=4)

    build_brain_coral("BrainA", location=(-1, -2, 0.3), radius=0.7)
    build_brain_coral("BrainB", location=(4, 2, 0.2), radius=0.5)

    build_fan_coral("FanA", location=(2, 3, 0), size=1.5)
    build_fan_coral("FanB", location=(-3, -1, 0), size=1.0)
    build_fan_coral("FanC", location=(5, -3, 0), size=1.2)

    build_jellyfish("JellyA", location=(-2, 0, 4))
    build_jellyfish("JellyB", location=(3, 2, 5.5))
    build_jellyfish("JellyC", location=(0, -3, 3.5))

    build_fish_school(center=(1, 0, 3), count=20, spread=4)

    build_anemone("AnemA", location=(0, -1, 0))
    build_anemone("AnemB", location=(-5, 2, 0))

    build_sea_urchins(count=6)

    setup_underwater_world()

    lighting.area_light("CausticTop", location=(0, 0, 8),
                        energy=150, color=(0.2, 0.6, 0.9),
                        size_x=12, size_y=12,
                        rotation=(0, 0, 0))

    lighting.point_light("DeepGlow", location=(0, 0, 1),
                         energy=50, color=(0.1, 0.3, 0.8), radius=2)

    scene.setup_camera(location=(7, -6, 3), target=(0, 0, 2),
                       lens_mm=28, dof_target=(0, 0, 2), f_stop=4.0)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=0.5,
                                vignette=True, vignette_amount=0.5)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "bioluminescent_reef.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "bioluminescent_reef.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
