"""
Generates crisp, tileable 1024x1024 military F-14 aircraft PBR texture sets
(Albedo, Normal, Roughness) using numpy + Blender's image saver.
Produces authentic riveted aerospace aluminum panels, subtle panel tonal variation,
airflow streaking, and directional brushed titanium/gunmetal — zero dented/rusty artifacts.
"""

import os
import bpy
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "textures_f14")
os.makedirs(OUT_DIR, exist_ok=True)


def save_rgba(filename, arr_rgba):
    """Saves an (H, W, 4) float32 [0..1] array as PNG via bpy.data.images."""
    h, w, _ = arr_rgba.shape
    img = bpy.data.images.new(filename, width=w, height=h, alpha=True)
    # Blender expects flat bottom-to-top RGBA float array
    img.pixels.foreach_set(np.clip(arr_rgba, 0.0, 1.0).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(OUT_DIR, filename)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def height_to_normal(height, strength=2.2):
    """Converts a 2D heightmap [0..1] to an OpenGL tangent-space Normal map (H, W, 4)."""
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx = (nx / length) * 0.5 + 0.5
    ny = (ny / length) * 0.5 + 0.5
    nz = (nz / length) * 0.5 + 0.5
    return np.stack([nx, ny, nz, np.ones_like(height)], axis=-1)


def generate_aircraft_panel_maps(size=1024):
    rng = np.random.default_rng(42)

    # 1. Panel grid layout (4x4 main panels with staggered seams like aircraft skin)
    panel_tone = np.zeros((size, size), dtype=np.float32)
    seam_mask = np.zeros((size, size), dtype=np.float32)
    rivet_mask = np.zeros((size, size), dtype=np.float32)

    cols = [0, 256, 512, 768, size]
    rows = [0, 192, 448, 704, size]

    for r_idx in range(len(rows) - 1):
        y0, y1 = rows[r_idx], rows[r_idx + 1]
        x_shift = (r_idx % 2) * 96
        for c_idx in range(len(cols) - 1):
            x0 = (cols[c_idx] + x_shift) % size
            x1 = (cols[c_idx + 1] + x_shift) % size
            # Subtle per-panel shade variation (-0.04 to +0.04)
            tone = rng.uniform(-0.038, 0.038)
            if x0 < x1:
                panel_tone[y0:y1, x0:x1] = tone
            else:
                panel_tone[y0:y1, x0:size] = tone
                panel_tone[y0:y1, 0:x1] = tone

            # Vertical panel seam (2px recessed groove)
            seam_mask[y0:y1, x0 : min(x0 + 2, size)] = 1.0
            # Rivets along vertical seam (every 20px, offset 7px from seam)
            for ry in range(y0 + 10, y1 - 6, 20):
                for rx_off in (-8, 8):
                    rx = (x0 + rx_off) % size
                    rivet_mask[max(0, ry - 1) : min(size, ry + 2), max(0, rx - 1) : min(size, rx + 2)] = 1.0

        # Horizontal panel seam (2px recessed groove)
        seam_mask[y0 : min(y0 + 2, size), :] = 1.0
        # Rivets along horizontal seam (every 20px)
        for rx in range(10, size - 6, 20):
            for ry_off in (-8, 8):
                ry = (y0 + ry_off) % size
                rivet_mask[max(0, ry - 1) : min(size, ry + 2), max(0, rx - 1) : min(size, rx + 2)] = 1.0

    # 2. Subtle directional brushed aluminum grain + soft airflow streaking
    fine_noise = rng.normal(0.0, 0.012, (size, size)).astype(np.float32)
    # Blur along Y for subtle aerodynamic airflow streaks
    streak = np.zeros_like(fine_noise)
    for k in range(-6, 7):
        streak += np.roll(fine_noise, k, axis=0)
    streak /= 13.0

    # Soft ambient grime right along seams (1px halo)
    seam_halo = (
        np.roll(seam_mask, 2, axis=0)
        + np.roll(seam_mask, -2, axis=0)
        + np.roll(seam_mask, 2, axis=1)
        + np.roll(seam_mask, -2, axis=1)
    )
    seam_halo = np.clip(seam_halo * 0.25, 0.0, 1.0)

    # 3. Heightmap for crisp aircraft Normal map (flat panels, recessed seams & rivets)
    height = np.full((size, size), 0.75, dtype=np.float32)
    height += streak * 0.35
    height -= seam_mask * 0.35
    height -= rivet_mask * 0.14
    normal_rgba = height_to_normal(height, strength=1.8)
    save_rgba("f14_hull_normal.png", normal_rgba)

    # 4. Roughness map (satin military paint ~0.42, rougher dirt in seams ~0.72, slightly smoother rivets)
    rough = np.full((size, size), 0.42, dtype=np.float32)
    rough += panel_tone * 1.4
    rough += streak * 1.6
    rough += seam_mask * 0.30 + seam_halo * 0.12
    rough = np.clip(rough, 0.24, 0.82)
    rough_rgba = np.stack([rough, rough, rough, np.ones_like(rough)], axis=-1)
    save_rgba("f14_hull_roughness.png", rough_rgba)

    # 5. Albedo helper for tinted aircraft panels (Gull Grey, Tactical Red, Hazard Amber)
    def make_painted_albedo(base_rgb, out_name):
        img = np.zeros((size, size, 4), dtype=np.float32)
        for ch in range(3):
            c = np.full((size, size), base_rgb[ch], dtype=np.float32)
            c += panel_tone
            c += streak * 0.8
            c -= seam_mask * 0.24
            c -= seam_halo * 0.06
            c -= rivet_mask * 0.07
            img[:, :, ch] = np.clip(c, 0.02, 0.96)
        img[:, :, 3] = 1.0
        save_rgba(out_name, img)

    # US Navy Light Gull Grey (tactical matte aircraft white-grey)
    make_painted_albedo((0.76, 0.78, 0.80), "f14_hull_albedo.png")
    # Desaturated Squadron Crimson Red
    make_painted_albedo((0.58, 0.11, 0.12), "f14_red_albedo.png")
    # Military Hazard Amber
    make_painted_albedo((0.78, 0.56, 0.10), "f14_yellow_albedo.png")

    # 6. Brushed Gunmetal & Titanium maps (for Vulcan GU-11, joints, 12-petal exhausts)
    metal_noise = rng.normal(0.0, 0.028, (size, size)).astype(np.float32)
    brushed = np.zeros_like(metal_noise)
    for k in range(-10, 11):
        brushed += np.roll(metal_noise, k, axis=1)
    brushed /= 21.0

    m_height = 0.5 + brushed * 1.2 - seam_mask * 0.18
    save_rgba("f14_metal_normal.png", height_to_normal(m_height, strength=1.4))

    m_rough = np.clip(0.34 + brushed * 2.5 + seam_mask * 0.22, 0.18, 0.72)
    save_rgba("f14_metal_roughness.png", np.stack([m_rough, m_rough, m_rough, np.ones_like(m_rough)], axis=-1))

    # Gunmetal Albedo
    gm = np.zeros((size, size, 4), dtype=np.float32)
    for ch, val in enumerate((0.16, 0.17, 0.19)):
        gm[:, :, ch] = np.clip(val + brushed * 1.1 - seam_mask * 0.06, 0.03, 0.5)
    gm[:, :, 3] = 1.0
    save_rgba("f14_gunmetal_albedo.png", gm)

    # Brushed Titanium Albedo
    ti = np.zeros((size, size, 4), dtype=np.float32)
    for ch, val in enumerate((0.44, 0.47, 0.51)):
        ti[:, :, ch] = np.clip(val + brushed * 1.3 - seam_mask * 0.10, 0.1, 0.8)
    ti[:, :, 3] = 1.0
    save_rgba("f14_titanium_albedo.png", ti)

    # Heat-burned TF30 Exhaust Albedo
    ex = np.zeros((size, size, 4), dtype=np.float32)
    for ch, val in enumerate((0.20, 0.17, 0.15)):
        ex[:, :, ch] = np.clip(val + brushed * 1.4 - seam_mask * 0.08, 0.04, 0.5)
    ex[:, :, 3] = 1.0
    save_rgba("f14_exhaust_albedo.png", ex)

    print(f"[OK] Generated F-14 industrial PBR texture set in {OUT_DIR}")


if __name__ == "__main__":
    generate_aircraft_panel_maps(1024)
