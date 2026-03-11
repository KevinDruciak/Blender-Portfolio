"""
Batch Render — CLI tool to render all or selected portfolio projects.

Run inside Blender's Python environment:

    blender --factory-startup -b -P batch_render.py -- --all --samples 128
    blender --factory-startup -b -P batch_render.py -- --project neon_noir_cityscape
    blender --factory-startup -b -P batch_render.py -- --list

Or invoke directly with system Python for subprocess-based batch execution:

    python batch_render.py --all --samples 256 --blender /path/to/blender
"""

import sys
import os
import argparse
import glob
import subprocess
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECTS_DIR = os.path.join(BASE_DIR, "projects")


def discover_projects():
    """Return sorted list of (name, path) tuples for every project script."""
    scripts = sorted(glob.glob(os.path.join(PROJECTS_DIR, "*.py")))
    projects = []
    for path in scripts:
        name = os.path.splitext(os.path.basename(path))[0]
        if name.startswith("_"):
            continue
        projects.append((name, path))
    return projects


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    elif not any(a.startswith("-") for a in argv[1:]):
        argv = argv[1:]
    else:
        argv = argv[1:]

    p = argparse.ArgumentParser(
        description="Batch render Blender portfolio scenes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  blender -b -P batch_render.py -- --all --samples 128
  blender -b -P batch_render.py -- --project frozen_waterfall --engine CYCLES
  python batch_render.py --all --blender blender --samples 256
        """)

    p.add_argument("--all", action="store_true",
                   help="Render every project")
    p.add_argument("--project", type=str, nargs="+",
                   help="Render specific project(s) by name")
    p.add_argument("--list", action="store_true",
                   help="List available projects and exit")
    p.add_argument("--samples", type=int, default=128,
                   help="Override render samples (default: 128)")
    p.add_argument("--engine", type=str, default="CYCLES",
                   choices=["CYCLES", "BLENDER_EEVEE_NEXT"],
                   help="Render engine (default: CYCLES)")
    p.add_argument("--output-dir", type=str,
                   default=os.path.join(BASE_DIR, "renders"),
                   help="Render output directory")
    p.add_argument("--blend-dir", type=str,
                   default=os.path.join(BASE_DIR, "blend_files"),
                   help="Blend file output directory")
    p.add_argument("--blender", type=str, default="blender",
                   help="Path to Blender executable (for subprocess mode)")
    p.add_argument("--jobs", "-j", type=int, default=1,
                   help="Parallel render jobs (subprocess mode only)")
    return p.parse_args(argv)


def render_subprocess(blender_bin, script_path, args):
    """Render a single project via subprocess."""
    cmd = [
        blender_bin, "--factory-startup", "-b", "-P", script_path,
        "--",
        "--engine", args.engine,
        "--samples", str(args.samples),
        "--output-dir", args.output_dir,
        "--blend-dir", args.blend_dir,
    ]
    print(f"\n{'='*60}")
    print(f"  Rendering: {os.path.basename(script_path)}")
    print(f"  Command:   {' '.join(cmd)}")
    print(f"{'='*60}\n")

    start = time.time()
    result = subprocess.run(cmd, capture_output=False)
    elapsed = time.time() - start

    status = "OK" if result.returncode == 0 else f"FAILED (exit {result.returncode})"
    print(f"\n  [{status}] {os.path.basename(script_path)} — {elapsed:.1f}s\n")
    return result.returncode == 0


def render_inline(script_path, args):
    """Render by importing and running the project's main() directly."""
    name = os.path.splitext(os.path.basename(script_path))[0]
    print(f"\n{'='*60}")
    print(f"  Rendering inline: {name}")
    print(f"{'='*60}\n")

    original_argv = sys.argv[:]
    sys.argv = [
        script_path, "--",
        "--engine", args.engine,
        "--samples", str(args.samples),
        "--output-dir", args.output_dir,
        "--blend-dir", args.blend_dir,
    ]

    try:
        exec(open(script_path).read(), {"__name__": "__main__"})
        success = True
    except Exception as e:
        print(f"  ERROR: {e}")
        success = False
    finally:
        sys.argv = original_argv

    return success


def main():
    args = parse_args()
    projects = discover_projects()

    if args.list:
        print("\nAvailable projects:")
        print("-" * 40)
        for name, path in projects:
            print(f"  {name}")
        print(f"\nTotal: {len(projects)} projects")
        return

    if not args.all and not args.project:
        print("Error: specify --all or --project <name>")
        print("Use --list to see available projects")
        sys.exit(1)

    project_map = {name: path for name, path in projects}

    if args.all:
        to_render = projects
    else:
        to_render = []
        for name in args.project:
            if name in project_map:
                to_render.append((name, project_map[name]))
            else:
                print(f"Warning: unknown project '{name}', skipping")

    if not to_render:
        print("No projects to render.")
        sys.exit(1)

    os.makedirs(args.output_dir, exist_ok=True)
    os.makedirs(args.blend_dir, exist_ok=True)

    print(f"\nBatch render: {len(to_render)} project(s)")
    print(f"Engine: {args.engine} | Samples: {args.samples}")
    print(f"Output: {args.output_dir}")

    running_in_blender = False
    try:
        import bpy
        running_in_blender = True
    except ImportError:
        pass

    results = {}
    total_start = time.time()

    if running_in_blender:
        for name, path in to_render:
            results[name] = render_inline(path, args)
    else:
        if args.jobs > 1:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                futures = {
                    pool.submit(render_subprocess, args.blender, path, args): name
                    for name, path in to_render
                }
                for f in futures:
                    name = futures[f]
                    results[name] = f.result()
        else:
            for name, path in to_render:
                results[name] = render_subprocess(args.blender, path, args)

    total_elapsed = time.time() - total_start

    print(f"\n{'='*60}")
    print("  BATCH RENDER SUMMARY")
    print(f"{'='*60}")
    ok = sum(1 for v in results.values() if v)
    fail = len(results) - ok
    for name, success in results.items():
        icon = "PASS" if success else "FAIL"
        print(f"  [{icon}] {name}")
    print(f"\n  Total: {ok} passed, {fail} failed — {total_elapsed:.1f}s")
    print(f"{'='*60}\n")

    if fail > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
