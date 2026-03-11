"""
Global configuration for the Blender Portfolio rendering pipeline.
All project scripts import defaults from here.
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Output paths ──────────────────────────────────────────────────────────────
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_DIR = os.path.join(BASE_DIR, "blend_files")

# ── Render defaults ───────────────────────────────────────────────────────────
ENGINE = "CYCLES"                   # CYCLES | BLENDER_EEVEE_NEXT
SAMPLES = 128
RESOLUTION_X = 1920
RESOLUTION_Y = 1080
FILM_TRANSPARENT = False
USE_DENOISE = True
DENOISE_TYPE = "OPENIMAGEDENOISE"   # OPENIMAGEDENOISE | OPTIX

# ── Color management ─────────────────────────────────────────────────────────
VIEW_TRANSFORM = "Filmic"
LOOK = "High Contrast"
EXPOSURE = 0.0
GAMMA = 1.0

# ── Compositing defaults ─────────────────────────────────────────────────────
USE_BLOOM = True
GLARE_THRESHOLD = 1.0
GLARE_SIZE = 6
USE_VIGNETTE = True
VIGNETTE_AMOUNT = 0.4


def ensure_output_dirs():
    """Create output directories if they don't exist."""
    os.makedirs(RENDER_DIR, exist_ok=True)
    os.makedirs(BLEND_DIR, exist_ok=True)
