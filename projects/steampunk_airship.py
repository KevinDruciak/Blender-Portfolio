"""
Steampunk Airship — Brass dirigible with riveted envelope, gondola cabin,
twin propeller nacelles, rigging cables, and a volumetric cloud sky.

Usage:
    blender --factory-startup -b -P projects/steampunk_airship.py -- --samples 256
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

random.seed(88)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Steampunk Airship")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Balloon envelope ─────────────────────────────────────────────────────────

def build_envelope():
    hull = geometry.create_sphere("Envelope", radius=2.0, segments=48,
                                  rings=32, location=(0, 0, 2))
    hull.scale = (1.0, 1.0, 0.55)
    bpy.ops.object.transform_apply(scale=True)

    hull.scale.x = 2.5
    bpy.ops.object.transform_apply(scale=True)
    geometry.shade_smooth(hull)

    mat = materials.principled("EnvelopeFabric",
                               base_color=(0.45, 0.25, 0.08),
                               roughness=0.7, metallic=0.1)
    materials.assign(hull, mat)

    rivet_mat = materials.metal("RivetMetal",
                                color=(0.6, 0.45, 0.15), roughness=0.3)
    rivets = []
    for i in range(6):
        x = -4.0 + i * 1.6
        band = geometry.create_torus(
            f"Band_{i}", major_radius=1.1 - abs(i - 2.5) * 0.08,
            minor_radius=0.02, location=(x, 0, 2))
        band.rotation_euler.y = math.radians(90)
        materials.assign(band, rivet_mat)
        geometry.shade_smooth(band)
        rivets.append(band)

    nose = geometry.create_cone("NoseCone", radius1=0.4, radius2=0.05,
                                depth=1.2, vertices=16,
                                location=(5.5, 0, 2))
    nose.rotation_euler.y = math.radians(-90)
    materials.assign(nose, rivet_mat)
    geometry.shade_smooth(nose)

    tail_fin_v = geometry.create_cube("TailFinV", size=1.0,
                                      location=(-5, 0, 2.5),
                                      scale=(1.0, 0.03, 0.6))
    fin_mat = materials.principled("FinFabric",
                                   base_color=(0.5, 0.28, 0.1),
                                   roughness=0.65)
    materials.assign(tail_fin_v, fin_mat)

    tail_fin_h = geometry.create_cube("TailFinH", size=1.0,
                                      location=(-5, 0, 2),
                                      scale=(1.0, 0.6, 0.03))
    materials.assign(tail_fin_h, fin_mat)

    return hull, rivets, nose, tail_fin_v, tail_fin_h


# ── Gondola cabin ────────────────────────────────────────────────────────────

def build_gondola():
    cabin = geometry.create_cube("Gondola", size=1.0,
                                 location=(0.5, 0, -0.3),
                                 scale=(3.0, 0.8, 0.7))
    geometry.add_bevel(cabin, width=0.05, segments=3)
    cabin_mat = materials.aged_metal("GondolaBrass",
                                     base_color=(0.55, 0.42, 0.15),
                                     patina_color=(0.25, 0.4, 0.2),
                                     roughness=0.4)
    materials.assign(cabin, cabin_mat)

    wood_mat = materials.principled("WoodDeck",
                                    base_color=(0.2, 0.12, 0.06),
                                    roughness=0.7)

    deck = geometry.create_cube("Deck", size=1.0,
                                location=(0.5, 0, -0.7),
                                scale=(3.2, 0.9, 0.05))
    materials.assign(deck, wood_mat)

    rail_mat = materials.metal("RailBrass", color=(0.65, 0.5, 0.18),
                               roughness=0.25)
    rails = []
    for side in [-1, 1]:
        rail = geometry.create_cube(
            f"Rail_{side}", size=1.0,
            location=(0.5, side * 0.45, -0.1),
            scale=(3.2, 0.02, 0.02))
        materials.assign(rail, rail_mat)
        rails.append(rail)

        for j in range(8):
            x = -1.0 + j * 0.4
            post = geometry.create_cylinder(
                f"Post_{side}_{j}", radius=0.012, depth=0.55,
                vertices=6, location=(x, side * 0.45, -0.4))
            materials.assign(post, rail_mat)
            rails.append(post)

    portholes = []
    port_glass = materials.glass("PortholeGlass",
                                 color=(0.8, 0.9, 1.0),
                                 ior=1.5, roughness=0.05)
    for i in range(4):
        x = -0.6 + i * 0.5
        for side in [-1, 1]:
            port = geometry.create_cylinder(
                f"Port_{i}_{side}", radius=0.08, depth=0.02,
                vertices=24, location=(x, side * 0.41, -0.3))
            port.rotation_euler.x = math.radians(90)
            materials.assign(port, port_glass)
            geometry.shade_smooth(port)
            portholes.append(port)

    return cabin, deck, rails, portholes


# ── Propeller nacelles ───────────────────────────────────────────────────────

def build_propeller(name, location, side=1):
    nacelle = geometry.create_cylinder(f"{name}_nacelle", radius=0.2,
                                       depth=0.8, vertices=16,
                                       location=location)
    nacelle.rotation_euler.y = math.radians(90)
    geometry.shade_smooth(nacelle)
    brass = materials.metal(f"{name}_brass",
                            color=(0.65, 0.5, 0.18), roughness=0.25)
    materials.assign(nacelle, brass)

    hub = geometry.create_sphere(f"{name}_hub", radius=0.08, segments=16,
                                 rings=12,
                                 location=(location[0] + 0.45 * side,
                                           location[1], location[2]))
    materials.assign(hub, brass)
    geometry.shade_smooth(hub)

    blade_mat = materials.principled(f"{name}_blade_mat",
                                     base_color=(0.25, 0.15, 0.06),
                                     roughness=0.5)
    blades = []
    for j in range(4):
        angle = (math.pi / 2) * j
        blade = geometry.create_cube(
            f"{name}_blade_{j}", size=1.0,
            location=(location[0] + 0.5 * side, location[1], location[2]),
            scale=(0.02, 0.5, 0.08))
        blade.rotation_euler.x = angle
        materials.assign(blade, blade_mat)
        blades.append(blade)

    strut_pts = [
        (0.5, side * 0.4, -0.5),
        (location[0], location[1], location[2])
    ]
    strut = geometry.create_curve(f"{name}_strut", strut_pts,
                                  bevel_depth=0.025)
    materials.assign(strut, brass)

    return nacelle, hub, blades, strut


# ── Rigging cables ──────────────────────────────────────────────────────────

def build_rigging():
    cable_mat = materials.principled("RopeRig",
                                     base_color=(0.15, 0.1, 0.05),
                                     roughness=0.8)
    cables = []
    anchor_pairs = [
        ((-3, 0.5, 1.2), (-1, 0.5, -0.5)),
        ((-3, -0.5, 1.2), (-1, -0.5, -0.5)),
        ((3, 0.5, 1.2), (1.5, 0.5, -0.5)),
        ((3, -0.5, 1.2), (1.5, -0.5, -0.5)),
        ((0, 0.8, 1.5), (0.5, 0.5, -0.3)),
        ((0, -0.8, 1.5), (0.5, -0.5, -0.3)),
    ]
    for i, (start, end) in enumerate(anchor_pairs):
        mid = (
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2,
            min(start[2], end[2]) - 0.15
        )
        cable = geometry.create_curve(
            f"Rig_{i}", [start, mid, end], bevel_depth=0.01)
        materials.assign(cable, cable_mat)
        cables.append(cable)
    return cables


# ── Smoke stack ──────────────────────────────────────────────────────────────

def build_smokestack():
    stack = geometry.create_cylinder("SmokeStack", radius=0.06, depth=0.6,
                                     vertices=12,
                                     location=(-1.5, 0, 0.0))
    stack_mat = materials.metal("StackMetal",
                                color=(0.2, 0.15, 0.1), roughness=0.5)
    materials.assign(stack, stack_mat)

    cap = geometry.create_cone("StackCap", radius1=0.1, radius2=0.04,
                               depth=0.12, vertices=12,
                               location=(-1.5, 0, 0.35))
    materials.assign(cap, stack_mat)
    return stack, cap


# ── Flag ─────────────────────────────────────────────────────────────────────

def build_flag():
    pole = geometry.create_cylinder("FlagPole", radius=0.015, depth=0.8,
                                    vertices=6,
                                    location=(-4.8, 0, 2.7))
    pole_mat = materials.metal("FlagPoleMat",
                               color=(0.6, 0.45, 0.15), roughness=0.3)
    materials.assign(pole, pole_mat)

    flag = geometry.create_plane("Flag", size=0.4)
    flag.location = (-4.8, 0.25, 3.0)
    flag.rotation_euler.x = math.radians(80)
    geometry.add_subdivision(flag, levels=3)
    geometry.add_displace(flag, strength=0.03, texture_type="CLOUDS", scale=3)

    flag_mat = materials.principled("FlagFabric",
                                    base_color=(0.6, 0.1, 0.1),
                                    roughness=0.75)
    materials.assign(flag, flag_mat)
    return pole, flag


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_envelope()
    build_gondola()
    build_propeller("PropL", location=(-1.5, 1.8, 0), side=1)
    build_propeller("PropR", location=(-1.5, -1.8, 0), side=-1)
    build_rigging()
    build_smokestack()
    build_flag()

    lighting.hdri_sky(strength=1.0, sun_elevation=35, sun_rotation=60)

    lighting.sun_light("WarmSun", energy=5.0, color=(1.0, 0.92, 0.8),
                       rotation=(math.radians(55), math.radians(20),
                                 math.radians(40)))

    lighting.area_light("FillSky", location=(3, -4, 5),
                        energy=80, color=(0.7, 0.8, 1.0),
                        size_x=4, size_y=4,
                        rotation=(math.radians(-30), 0, 0))

    scene.setup_camera(location=(8, -6, 2.5), target=(0, 0, 1),
                       lens_mm=50, dof_target=(0, 0, 1.5), f_stop=4.0)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=1.2,
                                vignette=True, vignette_amount=0.2)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "steampunk_airship.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "steampunk_airship.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
