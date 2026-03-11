"""
Mechanical Orrery — Brass clockwork solar system model with interlocking
gears, orbiting planets, and a glass display dome on a velvet base.

Usage:
    blender --factory-startup -b -P projects/mechanical_orrery.py -- --samples 256
"""

import sys
import os
import math
import random
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bpy
import bmesh
import mathutils
from utils import scene, materials, geometry, lighting, rendering

random.seed(314)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser(description="Mechanical Orrery")
    p.add_argument("--output-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "renders"))
    p.add_argument("--blend-dir", default=os.path.join(
        os.path.dirname(__file__), "..", "blend_files"))
    p.add_argument("--engine", default="CYCLES")
    p.add_argument("--samples", type=int, default=128)
    return p.parse_args(argv)


# ── Gear ─────────────────────────────────────────────────────────────────────

def build_gear(name, location, outer_radius, inner_radius, teeth,
               thickness=0.1):
    """Create a toothed gear mesh via bmesh."""
    bm = bmesh.new()
    tooth_depth = (outer_radius - inner_radius) * 0.5
    angle_step = 2 * math.pi / (teeth * 2)

    verts_top = []
    verts_bot = []
    for i in range(teeth * 2):
        angle = i * angle_step
        r = outer_radius if i % 2 == 0 else (outer_radius - tooth_depth)
        x = math.cos(angle) * r
        y = math.sin(angle) * r
        verts_top.append(bm.verts.new((x, y, thickness / 2)))
        verts_bot.append(bm.verts.new((x, y, -thickness / 2)))

    n = teeth * 2
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new([verts_top[i], verts_top[ni],
                       verts_bot[ni], verts_bot[i]])

    bm.faces.new(verts_top)
    bm.faces.new(list(reversed(verts_bot)))

    hub_verts_top = []
    hub_verts_bot = []
    hub_segs = 16
    hub_r = inner_radius * 0.3
    for i in range(hub_segs):
        angle = (2 * math.pi / hub_segs) * i
        x = math.cos(angle) * hub_r
        y = math.sin(angle) * hub_r
        hub_verts_top.append(bm.verts.new((x, y, thickness * 0.7)))
        hub_verts_bot.append(bm.verts.new((x, y, -thickness * 0.7)))

    for i in range(hub_segs):
        ni = (i + 1) % hub_segs
        bm.faces.new([hub_verts_top[i], hub_verts_top[ni],
                       hub_verts_bot[ni], hub_verts_bot[i]])
    bm.faces.new(hub_verts_top)
    bm.faces.new(list(reversed(hub_verts_bot)))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = mathutils.Vector(location)
    return obj


# ── Display base ─────────────────────────────────────────────────────────────

def build_base():
    base_cyl = geometry.create_cylinder("Base", radius=3.0, depth=0.6,
                                        vertices=64, location=(0, 0, -0.3))
    geometry.shade_smooth(base_cyl)
    velvet_mat = materials.velvet("Velvet", color=(0.15, 0.02, 0.02))
    materials.assign(base_cyl, velvet_mat)

    rim = geometry.create_torus("BaseRim", major_radius=3.0,
                                minor_radius=0.08, location=(0, 0, 0))
    rim_mat = materials.metal("RimBrass", color=(0.72, 0.53, 0.15),
                              roughness=0.2)
    materials.assign(rim, rim_mat)
    geometry.shade_smooth(rim)

    plate = geometry.create_cylinder("MechPlate", radius=2.5, depth=0.08,
                                     vertices=64, location=(0, 0, 0.04))
    plate_mat = materials.aged_metal("PlateBrass",
                                     base_color=(0.65, 0.50, 0.18),
                                     patina_color=(0.3, 0.45, 0.25),
                                     roughness=0.35)
    materials.assign(plate, plate_mat)
    geometry.shade_smooth(plate)
    return base_cyl, rim, plate


# ── Gears ────────────────────────────────────────────────────────────────────

def build_gears():
    brass = materials.metal("GearBrass", color=(0.72, 0.55, 0.18),
                            roughness=0.25)
    copper = materials.metal("GearCopper", color=(0.72, 0.35, 0.15),
                             roughness=0.3)

    gears = []
    specs = [
        ("MainGear", (0, 0, 0.15), 1.0, 0.7, 24, 0.08, brass),
        ("Gear_A", (1.5, 0.5, 0.15), 0.5, 0.35, 16, 0.06, copper),
        ("Gear_B", (-1.2, -0.8, 0.15), 0.6, 0.4, 18, 0.06, brass),
        ("Gear_C", (0.3, -1.5, 0.15), 0.4, 0.25, 12, 0.05, copper),
        ("Gear_D", (-0.7, 1.3, 0.15), 0.45, 0.3, 14, 0.05, brass),
    ]
    for name, loc, o_r, i_r, teeth, thick, mat in specs:
        g = build_gear(name, loc, o_r, i_r, teeth, thick)
        materials.assign(g, mat)
        gears.append(g)
    return gears


# ── Sun ──────────────────────────────────────────────────────────────────────

def build_sun():
    sun = geometry.create_sphere("Sun", radius=0.35, segments=32,
                                 rings=24, location=(0, 0, 1.5))
    geometry.shade_smooth(sun)
    sun_mat = materials.emissive("SunMat", color=(1.0, 0.85, 0.3),
                                 strength=15)
    materials.assign(sun, sun_mat)

    sun_glow = lighting.point_light("SunGlow", location=(0, 0, 1.5),
                                    energy=100, color=(1.0, 0.9, 0.5),
                                    radius=0.5)

    axle = geometry.create_cylinder("SunAxle", radius=0.04, depth=1.3,
                                    vertices=12, location=(0, 0, 0.75))
    axle_mat = materials.metal("AxleBrass", color=(0.65, 0.50, 0.18),
                               roughness=0.25)
    materials.assign(axle, axle_mat)
    return sun, sun_glow, axle


# ── Planets ──────────────────────────────────────────────────────────────────

def build_planet(name, orbit_radius, planet_radius, color, height,
                 angle_offset=0, has_moon=False):
    arm_mat = materials.metal(f"{name}_arm_mat",
                              color=(0.6, 0.45, 0.15), roughness=0.3)

    angle = angle_offset
    px = math.cos(angle) * orbit_radius
    py = math.sin(angle) * orbit_radius

    arm_pts = [(0, 0, height), (px * 0.5, py * 0.5, height), (px, py, height)]
    arm = geometry.create_curve(f"{name}_arm", arm_pts, bevel_depth=0.025)
    materials.assign(arm, arm_mat)

    planet = geometry.create_sphere(f"{name}", radius=planet_radius,
                                    segments=24, rings=16,
                                    location=(px, py, height))
    geometry.shade_smooth(planet)
    planet_mat = materials.principled(f"{name}_mat", base_color=color,
                                      roughness=0.4, metallic=0.2)
    materials.assign(planet, planet_mat)

    objs = [arm, planet]

    if has_moon:
        mx = px + planet_radius * 2.5
        my = py + planet_radius * 1.5
        moon = geometry.create_sphere(f"{name}_moon",
                                      radius=planet_radius * 0.35,
                                      segments=16, rings=12,
                                      location=(mx, my, height))
        geometry.shade_smooth(moon)
        moon_mat = materials.principled(f"{name}_moon_mat",
                                        base_color=(0.7, 0.7, 0.72),
                                        roughness=0.5)
        materials.assign(moon, moon_mat)

        moon_arm = geometry.create_curve(
            f"{name}_moon_arm",
            [(px, py, height), (mx, my, height)],
            bevel_depth=0.012)
        materials.assign(moon_arm, arm_mat)
        objs.extend([moon, moon_arm])

    orbit_ring = geometry.create_torus(
        f"{name}_orbit", major_radius=orbit_radius,
        minor_radius=0.008, location=(0, 0, height))
    ring_mat = materials.principled(f"{name}_ring_mat",
                                    base_color=(0.5, 0.4, 0.15),
                                    metallic=0.8, roughness=0.4, alpha=0.4)
    materials.assign(orbit_ring, ring_mat)
    objs.append(orbit_ring)

    return objs


# ── Glass dome ───────────────────────────────────────────────────────────────

def build_dome():
    dome = geometry.create_sphere("GlassDome", radius=3.2, segments=48,
                                  rings=32, location=(0, 0, 1.5))
    bpy.context.view_layer.objects.active = dome
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, 0, 1),
                        clear_inner=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    geometry.shade_smooth(dome)

    dome_mat = materials.glass("DomeGlass", color=(0.95, 0.97, 1.0),
                               ior=1.52, roughness=0.02)
    materials.assign(dome, dome_mat)
    return dome


# ── Springs and decorative elements ──────────────────────────────────────────

def build_springs():
    spring_mat = materials.metal("SpringCopper",
                                 color=(0.7, 0.35, 0.12), roughness=0.3)
    springs = []
    for i in range(3):
        angle = (2 * math.pi / 3) * i
        x = math.cos(angle) * 1.8
        y = math.sin(angle) * 1.8

        pts = []
        for j in range(20):
            t = j / 19
            sx = x + math.cos(t * math.pi * 6) * 0.08
            sy = y + math.sin(t * math.pi * 6) * 0.08
            sz = 0.1 + t * 0.5
            pts.append((sx, sy, sz))

        spring = geometry.create_nurbs_path(f"Spring_{i}", pts,
                                            bevel_depth=0.015)
        materials.assign(spring, spring_mat)
        springs.append(spring)
    return springs


# ── Pendulum ─────────────────────────────────────────────────────────────────

def build_pendulum():
    rod = geometry.create_cylinder("PendRod", radius=0.02, depth=1.5,
                                   vertices=8, location=(2.0, 0, 0.75))
    rod_mat = materials.metal("PendRodMat", color=(0.65, 0.5, 0.18),
                              roughness=0.25)
    materials.assign(rod, rod_mat)

    bob = geometry.create_sphere("PendBob", radius=0.15, segments=24,
                                 rings=16, location=(2.0, 0, 0.1))
    geometry.shade_smooth(bob)
    bob_mat = materials.metal("PendBobMat", color=(0.72, 0.55, 0.2),
                              roughness=0.15)
    materials.assign(bob, bob_mat)
    return rod, bob


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()
    scene.clear_scene()

    build_base()
    build_gears()
    build_sun()
    build_springs()
    build_pendulum()

    planets = [
        ("Mercury", 0.8, 0.08, (0.6, 0.55, 0.5), 1.8, 0.5, False),
        ("Venus", 1.2, 0.12, (0.85, 0.65, 0.3), 2.0, 2.0, False),
        ("Earth", 1.7, 0.13, (0.2, 0.4, 0.7), 2.2, 3.8, True),
        ("Mars", 2.2, 0.10, (0.7, 0.25, 0.1), 2.4, 5.2, True),
    ]
    for name, orbit, radius, color, h, angle, moon in planets:
        build_planet(name, orbit, radius, color, h, angle, moon)

    build_dome()

    scene.setup_world(color=(0.02, 0.02, 0.04), strength=0.5)

    lighting.three_point(target=(0, 0, 1.5), key_energy=250,
                         fill_energy=80, rim_energy=150, distance=6)

    lighting.area_light("TopSpot", location=(0, 0, 6), energy=100,
                        color=(1.0, 0.95, 0.85), size_x=2, size_y=2,
                        rotation=(0, 0, 0))

    scene.setup_camera(location=(5.5, -4, 3.5), target=(0, 0, 1.5),
                       lens_mm=50, dof_target=(0, 0, 1.5), f_stop=3.5)

    rendering.setup_render(engine=args.engine, samples=args.samples)
    rendering.setup_compositing(bloom=True, glare_threshold=0.8,
                                vignette=True, vignette_amount=0.3)

    blend_path = os.path.join(os.path.abspath(args.blend_dir),
                              "mechanical_orrery.blend")
    img_path = os.path.join(os.path.abspath(args.output_dir),
                            "mechanical_orrery.png")
    rendering.render_and_save(blend_path, img_path)


if __name__ == "__main__":
    main()
