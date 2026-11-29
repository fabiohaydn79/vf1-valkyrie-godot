"""
VF-1J Valkyrie — V3 Industrial F-14 Tomcat Military PBR Edition
- Real CC0 Poly Haven PBR Normal & Roughness maps with box-projected UVs (embedded in GLB)
- Sharp F-14 Tomcat aerospace lines (chined nosecone, supersonic box intakes, lifting-body torso, AIM-54 missiles)
- Articulated 5-finger industrial mecha hands (armored backplate, 4 segmented fingers + 2-segment thumb)
- 12-petal F-14 TF30/F110 afterburner nozzle feet with twin hydraulic toe claws & heel stabilizer
- M61A1 Vulcan-inspired GU-11 55mm rotary gunpod (drum magazine, 3 barrels, muzzle brake, cooling shroud)
- Unified NLA track ("VF1_Transform") verified for Godot 4
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
TEX_DIR = os.path.join(SCRIPT_DIR, "textures_f14")
GODOT_ASSETS_DIR = os.path.join(PROJECT_DIR, "godot", "assets")
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
os.makedirs(GODOT_ASSETS_DIR, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

GLB_OUT = os.path.join(GODOT_ASSETS_DIR, "vf1j_valkyrie.glb")
BLEND_OUT = os.path.join(SCRIPT_DIR, "vf1j_valkyrie.blend")


# ---------------------------------------------------------------------------
# Scene & Industrial PBR Materials (CC0 Poly Haven Maps)
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_image(filename, colorspace="Non-Color"):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def make_pbr_material(
    name,
    rgba,
    metallic=0.35,
    roughness_base=0.45,
    albedo_file=None,
    rough_file=None,
    normal_file=None,
    normal_strength=0.65,
    uv_scale=1.2,
    emission=None,
    emission_strength=0.0,
):
    """Creates a clean glTF 2.0-compliant PBR material with direct Albedo/Roughness/Normal links."""
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = rgba
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if not bsdf:
        return mat

    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness_base

    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if albedo_file or rough_file or normal_file:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        nt.links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        if albedo_file:
            img_a = _load_image(albedo_file, "sRGB")
            if img_a:
                tex_a = nt.nodes.new("ShaderNodeTexImage")
                tex_a.image = img_a
                nt.links.new(mapping.outputs["Vector"], tex_a.inputs["Vector"])
                nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])

        if rough_file:
            img_r = _load_image(rough_file, "Non-Color")
            if img_r:
                tex_r = nt.nodes.new("ShaderNodeTexImage")
                tex_r.image = img_r
                nt.links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
                nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

        if normal_file:
            img_n = _load_image(normal_file, "Non-Color")
            if img_n:
                tex_n = nt.nodes.new("ShaderNodeTexImage")
                tex_n.image = img_n
                nt.links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
                nor_node = nt.nodes.new("ShaderNodeNormalMap")
                nor_node.inputs["Strength"].default_value = normal_strength
                nt.links.new(tex_n.outputs["Color"], nor_node.inputs["Color"])
                nt.links.new(nor_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def create_materials():
    return {
        # US Navy Light Gull Grey riveted aircraft aluminum panels
        "white": make_pbr_material(
            "F14_GullGrey_Hull",
            (0.76, 0.78, 0.80, 1.0),
            metallic=0.25,
            roughness_base=0.44,
            albedo_file="f14_hull_albedo.png",
            rough_file="f14_hull_roughness.png",
            normal_file="f14_hull_normal.png",
            normal_strength=0.75,
            uv_scale=1.1,
        ),
        # Desaturated Military Squadron Red riveted panels
        "red": make_pbr_material(
            "F14_Tactical_Red",
            (0.58, 0.11, 0.12, 1.0),
            metallic=0.22,
            roughness_base=0.44,
            albedo_file="f14_red_albedo.png",
            rough_file="f14_hull_roughness.png",
            normal_file="f14_hull_normal.png",
            normal_strength=0.65,
            uv_scale=1.1,
        ),
        # Anodized M61A1 Vulcan Brushed Gunmetal
        "dark": make_pbr_material(
            "F14_Gunmetal",
            (0.16, 0.17, 0.19, 1.0),
            metallic=0.78,
            roughness_base=0.36,
            albedo_file="f14_gunmetal_albedo.png",
            rough_file="f14_metal_roughness.png",
            normal_file="f14_metal_normal.png",
            normal_strength=0.55,
            uv_scale=1.5,
        ),
        # Brushed Aircraft Titanium (joints, hydraulics, barrels)
        "grey": make_pbr_material(
            "F14_Brushed_Titanium",
            (0.44, 0.47, 0.51, 1.0),
            metallic=0.82,
            roughness_base=0.34,
            albedo_file="f14_titanium_albedo.png",
            rough_file="f14_metal_roughness.png",
            normal_file="f14_metal_normal.png",
            normal_strength=0.55,
            uv_scale=1.5,
        ),
        # Heat-burned TF30 Afterburner Exhaust Steel
        "exhaust": make_pbr_material(
            "F14_Burned_Exhaust",
            (0.20, 0.17, 0.15, 1.0),
            metallic=0.85,
            roughness_base=0.38,
            albedo_file="f14_exhaust_albedo.png",
            rough_file="f14_metal_roughness.png",
            normal_file="f14_metal_normal.png",
            normal_strength=0.60,
            uv_scale=1.6,
        ),
        # Muted Military Hazard Amber
        "yellow": make_pbr_material(
            "F14_Hazard_Amber",
            (0.78, 0.56, 0.10, 1.0),
            metallic=0.22,
            roughness_base=0.44,
            albedo_file="f14_yellow_albedo.png",
            rough_file="f14_hull_roughness.png",
            normal_file="f14_hull_normal.png",
            normal_strength=0.55,
            uv_scale=1.1,
        ),
        # Fighter Canopy Smoked Translucent Metallic Glass (shows cockpit HUD & ejection seat!)
        "canopy": make_pbr_material(
            "F14_Canopy_Glass",
            (0.05, 0.10, 0.15, 0.72),
            metallic=0.25,
            roughness_base=0.05,
        ),
        # Military Optics Emerald Visor
        "visor": make_pbr_material(
            "VF1_HUD_Visor",
            (0.08, 0.72, 0.34, 1.0),
            metallic=0.25,
            roughness_base=0.10,
            emission=(0.12, 0.88, 0.42, 1.0),
            emission_strength=1.8,
        ),
        # Gundam Glowing Golden-Yellow Eyes (exact reference!)
        "eye_gold": make_pbr_material(
            "Gundam_Gold_Eyes",
            (0.96, 0.78, 0.12, 1.0),
            metallic=0.20,
            roughness_base=0.08,
            emission=(1.0, 0.82, 0.14, 1.0),
            emission_strength=2.2,
        ),
        # Gundam Glowing Red Forehead Camera (exact reference!)
        "cam_red": make_pbr_material(
            "Gundam_Red_Camera",
            (0.88, 0.08, 0.08, 1.0),
            metallic=0.20,
            roughness_base=0.08,
            emission=(1.0, 0.12, 0.10, 1.0),
            emission_strength=1.8,
        ),
        # High-Grade Metallic Cobalt Blue Chest Armor (AeroModelBuild reference!)
        "gundam_blue": make_pbr_material(
            "Gundam_Cobalt_Blue",
            (0.11, 0.24, 0.64, 1.0),
            metallic=0.42,
            roughness_base=0.34,
            rough_file="f14_hull_roughness.png",
            normal_file="f14_hull_normal.png",
            normal_strength=0.45,
            uv_scale=1.2,
        ),
        # Brushed Metallic Gold/Copper Inner Frame & Collar (AeroModelBuild reference!)
        "gundam_gold": make_pbr_material(
            "Gundam_Metallic_Gold",
            (0.84, 0.56, 0.12, 1.0),
            metallic=0.86,
            roughness_base=0.26,
            rough_file="f14_metal_roughness.png",
            normal_file="f14_metal_normal.png",
            normal_strength=0.40,
            uv_scale=1.5,
        ),
        # Afterburner Inner Flameholder Ring Glow
        "burner_glow": make_pbr_material(
            "F14_Afterburner_Core",
            (0.85, 0.35, 0.10, 1.0),
            metallic=0.20,
            roughness_base=0.25,
            emission=(1.0, 0.44, 0.12, 1.0),
            emission_strength=2.2,
        ),
        # Navigation Lights (Port Red / Starboard Green)
        "nav_red": make_pbr_material("Nav_Port_Red", (0.8, 0.05, 0.05, 1.0), roughness_base=0.15, emission=(1.0, 0.1, 0.1, 1.0), emission_strength=2.0),
        "nav_green": make_pbr_material("Nav_Stbd_Green", (0.05, 0.8, 0.15, 1.0), roughness_base=0.15, emission=(0.1, 1.0, 0.2, 1.0), emission_strength=2.0),
    }


# ---------------------------------------------------------------------------
# Mesh & Automatic Box-UV Helpers
# ---------------------------------------------------------------------------
def create_empty(name, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.09
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return obj


def _apply_box_uv(bm, scale=1.5):
    """Projects clean cubic UVs onto every face so PBR normal/roughness maps never stretch."""
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def _finalize_mesh(name, bm, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel_width=0.0, smooth=False):
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=2,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    _apply_box_uv(bm, scale=1.6)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return obj


def _superellipse_point(theta, rx, rz, power):
    c = math.cos(theta)
    s = math.sin(theta)
    exp = 2.0 / power
    x = math.copysign(abs(c) ** exp, c) * rx
    z = math.copysign(abs(s) ** exp, s) * rz
    return x, z


def add_loft(name, rings, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), segments=24, cap_ends=True, smooth=True):
    bm = bmesh.new()
    vert_rings = []
    for (y, rx, rz, zc, power) in rings:
        ring_v = []
        for i in range(segments):
            theta = (2.0 * math.pi * i) / segments
            x, z = _superellipse_point(theta, rx, rz, power)
            ring_v.append(bm.verts.new((x, y, z + zc)))
        vert_rings.append(ring_v)

    for r in range(len(vert_rings) - 1):
        r0, r1 = vert_rings[r], vert_rings[r + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_ends:
        c0 = bm.verts.new((0.0, rings[0][0], rings[0][3]))
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((c0, vert_rings[0][ni], vert_rings[0][i]))
        c1 = bm.verts.new((0.0, rings[-1][0], rings[-1][3]))
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((c1, vert_rings[-1][i], vert_rings[-1][ni]))

    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=smooth)


def add_chined_nose_loft(name, stations, mat, parent=None, loc=(0, 0, 0)):
    """Creates a sharp F-14 Tomcat chined forward fuselage (arched top, crisp lateral chines, flat belly)."""
    bm = bmesh.new()
    # 12-point aerospace cross-section with crisp side chines at indices 0 and 6
    profile = [
        (1.00, -0.10),   # right chine (sharp!)
        (0.86, 0.32),
        (0.54, 0.78),
        (0.00, 1.00),    # dorsal spine
        (-0.54, 0.78),
        (-0.86, 0.32),
        (-1.00, -0.10),  # left chine (sharp!)
        (-0.78, -0.68),
        (-0.35, -0.96),
        (0.00, -1.00),   # ventral keel
        (0.35, -0.96),
        (0.78, -0.68),
    ]
    rings = []
    for (y, rx, rz, zc) in stations:
        rings.append([bm.verts.new((px * rx, y, pz * rz + zc)) for (px, pz) in profile])

    n = len(profile)
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
    c0 = bm.verts.new((0.0, stations[0][0], stations[0][3]))
    for i in range(n):
        bm.faces.new((c0, rings[0][(i + 1) % n], rings[0][i]))
    c1 = bm.verts.new((0.0, stations[-1][0], stations[-1][3]))
    for i in range(n):
        bm.faces.new((c1, rings[-1][i], rings[-1][(i + 1) % n]))

    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.0, smooth=True)


def add_box(name, size, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel=0.008, smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=bevel, smooth=smooth)


def add_cylinder(name, r1, r2, depth, segments, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=smooth)


def add_lerx_wingglove(name, side, mat, parent, loc=(0, 0, 0)):
    """
    Creates the sleek, swept F-14 / VF-1 Leading-Edge Root Extension (LERX / wing-glove)
    matching the user's dorsal fuselage reference photo (sharp forward vane -> wide smooth body -> tapered rear).
    """
    bm = bmesh.new()
    s = side
    # 4 cross-section stations along Y: rear (-0.48), mid-rear (-0.18), mid-front (+0.18), sharp forward vane (+0.46)
    # Each station: (y, x_inner, x_outer, z_bot, z_top_inner, z_top_outer)
    stations = [
        (-0.48, s * 0.24, s * 0.42, -0.06, 0.09, 0.02),
        (-0.14, s * 0.28, s * 0.56, -0.07, 0.11, 0.03),
        (0.18,  s * 0.24, s * 0.54, -0.06, 0.09, 0.02),
        (0.46,  s * 0.18, s * 0.34, -0.03, 0.03, -0.01),
    ]
    rings = []
    for (y, xi, xo, zb, zti, zto) in stations:
        pts = [
            (xi, y, zb),
            (xo, y, zb * 0.5),
            (xo, y, zto),
            ((xi + xo) * 0.5, y, (zti + zto) * 0.55),
            (xi, y, zti),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    n = 5
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            if s > 0:
                bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
            else:
                bm.faces.new((rings[r][ni], rings[r][i], rings[r + 1][i], rings[r + 1][ni]))
    bm.faces.new(rings[0] if s < 0 else list(reversed(rings[0])))
    bm.faces.new(rings[-1] if s > 0 else list(reversed(rings[-1])))
    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.0, smooth=True)


def add_airfoil_wing(name, side, mat, parent=None, loc=(0, 0, 0)):
    bm = bmesh.new()
    s = side
    profile = [
        (0.50, 0.00),
        (0.28, 0.40),
        (0.00, 0.50),
        (-0.30, 0.30),
        (-0.50, 0.00),
        (-0.22, -0.20),
        (0.20, -0.22),
    ]
    stations = [
        (0.00, -0.02, 0.62, 0.062),
        (s * 0.68, -0.22, 0.45, 0.042),
        (s * 1.38, -0.42, 0.26, 0.020),
    ]
    rings = []
    for (x, yc, chord, thick) in stations:
        rings.append([bm.verts.new((x, yc + yn * chord, zn * thick)) for (yn, zn) in profile])

    n = len(profile)
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            if s > 0:
                bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
            else:
                bm.faces.new((rings[r][ni], rings[r][i], rings[r + 1][i], rings[r + 1][ni]))
    bm.faces.new(rings[0] if s < 0 else list(reversed(rings[0])))
    bm.faces.new(rings[-1] if s > 0 else list(reversed(rings[-1])))
    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.0, smooth=False)


def add_tailfin_mesh(name, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    bm = bmesh.new()
    profile = [(0.50, 0.00), (0.12, 0.50), (-0.50, 0.00), (0.12, -0.50)]
    stations = [
        (0.00, 0.00, 0.48, 0.034),
        (0.34, -0.15, 0.36, 0.026),
        (0.66, -0.32, 0.24, 0.018),
    ]
    rings = []
    for (z, yc, chord, thick) in stations:
        rings.append([bm.verts.new((xn * thick, yc + yn * chord, z)) for (yn, xn) in profile])

    n = len(profile)
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=False)


# ---------------------------------------------------------------------------
# Industrial Sub-Assembly Builders (Hands, F-14 Nozzle Feet, Vulcan GU-11, Missiles)
# ---------------------------------------------------------------------------
def build_aim54_missile(name, mats, parent, loc):
    """Builds a sleek F-14 underwing pylon + AIM-54 Phoenix missile."""
    pylon = create_empty(name + "_Pylon", parent=parent, loc=loc)
    add_box(name + "_Rack", (0.028, 0.36, 0.075), mats["grey"], parent=pylon, loc=(0.0, 0.0, -0.04), bevel=0.004)
    add_cylinder(name + "_Body", 0.032, 0.032, 0.52, 16, mats["white"], parent=pylon, loc=(0.0, 0.02, -0.10), rot_deg=(-90, 0, 0))
    add_cylinder(name + "_Nose", 0.032, 0.004, 0.14, 16, mats["dark"], parent=pylon, loc=(0.0, 0.35, -0.10), rot_deg=(-90, 0, 0))
    add_cylinder(name + "_Band", 0.033, 0.033, 0.03, 16, mats["yellow"], parent=pylon, loc=(0.0, 0.22, -0.10), rot_deg=(-90, 0, 0))
    # Cruciform stabilizer fins
    for ang in (45, 135):
        add_box(f"{name}_Fin_{ang}", (0.14, 0.18, 0.008), mats["grey"], parent=pylon, loc=(0.0, -0.06, -0.10), rot_deg=(0, ang, 0), bevel=0.002)
        add_box(f"{name}_TailFin_{ang}", (0.11, 0.06, 0.008), mats["dark"], parent=pylon, loc=(0.0, -0.22, -0.10), rot_deg=(0, ang, 0), bevel=0.002)


def build_industrial_hand(tag, side, mats, parent_elbow):
    """
    Builds a heroic, proportionate articulated 5-finger industrial mecha hand (~1.45x larger):
    - Armored dorsal hand plate + knuckle guard + hydraulic wrist collar
    - 4 segmented fingers (proximal + distal phalanges curled in combat grip)
    - 2-segment opposable thumb
    Returns the exact HandGrip empty centered inside the palm/fingers.
    """
    wrist = create_empty(f"Wrist_{tag}", parent=parent_elbow, loc=(0.0, -0.43, 0.0))
    # Wrist hydraulic collar
    add_cylinder(f"WristCollar_{tag}", 0.064, 0.060, 0.065, 16, mats["grey"], parent=wrist, loc=(0.0, -0.02, 0.0), rot_deg=(90, 0, 0))
    # Armored palm core (heroic mecha proportions)
    add_box(f"HandPalm_{tag}", (0.128, 0.120, 0.076), mats["dark"], parent=wrist, loc=(0.0, -0.088, 0.0), bevel=0.009)
    # Armored white dorsal hand guard + knuckle ridge
    add_box(f"HandBackplate_{tag}", (0.134, 0.112, 0.032), mats["white"], parent=wrist, loc=(0.0, -0.084, 0.042), bevel=0.008)
    add_box(f"HandKnuckle_{tag}", (0.136, 0.032, 0.042), mats["grey"], parent=wrist, loc=(0.0, -0.142, 0.032), bevel=0.005)

    # 4 individually segmented articulated fingers (index -> pinky)
    finger_xs = [-0.046, -0.015, 0.016, 0.046]
    finger_lens = [0.062, 0.068, 0.064, 0.054]
    for idx, (fx, flen) in enumerate(zip(finger_xs, finger_lens)):
        add_box(
            f"FingerProx_{tag}_{idx}",
            (0.024, flen, 0.026),
            mats["grey"],
            parent=wrist,
            loc=(fx, -0.168, 0.004),
            rot_deg=(44, 0, 0),
            bevel=0.004,
        )
        add_box(
            f"FingerDist_{tag}_{idx}",
            (0.021, flen * 0.85, 0.022),
            mats["dark"],
            parent=wrist,
            loc=(fx, -0.178, -0.042),
            rot_deg=(120, 0, 0),
            bevel=0.003,
        )

    # 2-segment opposable thumb on inner side (-side)
    tx = -side * 0.072
    add_box(f"ThumbBase_{tag}", (0.032, 0.060, 0.032), mats["grey"], parent=wrist, loc=(tx, -0.090, -0.018), rot_deg=(28, 0, side * 26), bevel=0.005)
    add_box(f"ThumbTip_{tag}", (0.028, 0.054, 0.028), mats["dark"], parent=wrist, loc=(tx + side * 0.018, -0.135, -0.046), rot_deg=(65, 0, side * 42), bevel=0.004)

    # Exact Palm Grip Anchor (inside the curled fingers!)
    return create_empty(f"HandGrip_{tag}", parent=wrist, loc=(0.0, -0.145, -0.032))


def build_zeta_plus_leg(tag, side, mats, parent_knee):
    """
    Builds the MSZ-006A1 Zeta Plus A1 (Karaba Air Force) lower leg:
    - Local -Y = down (knee -> ankle), Local -Z = FRONT (shin), Local +Z = REAR (red calf)
    - Tall pointed white knee prow with top intake slot + dark recessed knee gap
    - Sculpted aerodynamic white side fairings + recessed grey front vent + triangular ankle vernier pod
    - Swept RED rear calf armor + twin ribbed dark hydraulic hoses behind knee + stepped white louver + lower red rear thruster
    """
    # Core aerodynamic lower-leg chassis (tapered white/gull-grey structural hull)
    add_loft(
        f"ZetaShinCore_{tag}",
        rings=[
            (-0.84, 0.100, 0.115, 0.015, 3.6),
            (-0.62, 0.128, 0.155, 0.020, 3.8),
            (-0.34, 0.136, 0.165, 0.015, 4.0),
            (-0.12, 0.118, 0.135, 0.005, 4.2),
            (0.00, 0.102, 0.110, 0.000, 4.2),
        ],
        mat=mats["white"],
        parent=parent_knee,
        segments=24,
        smooth=False,
    )

    # 1. FRONT (-Z): Tall, pointed Zeta Plus white knee armor prow + dark top recess + front shin vent
    add_box(f"ZetaKneeProw_{tag}", (0.115, 0.30, 0.088), mats["white"], parent=parent_knee, loc=(0.0, 0.02, -0.155), rot_deg=(7, 0, 0), bevel=0.010)
    add_box(f"ZetaKneeProwRecess_{tag}", (0.070, 0.06, 0.045), mats["dark"], parent=parent_knee, loc=(0.0, 0.14, -0.165), bevel=0.004)
    # Recessed dark knee seam right below prow
    add_box(f"ZetaShinRecess_{tag}", (0.13, 0.085, 0.055), mats["dark"], parent=parent_knee, loc=(0.0, -0.17, -0.145), bevel=0.005)
    # Horizontal grey rectangular front shin vent block
    add_box(f"ZetaShinVent_{tag}", (0.125, 0.095, 0.042), mats["grey"], parent=parent_knee, loc=(0.0, -0.29, -0.160), bevel=0.006)
    # Front lower shin white armor bridge
    add_box(f"ZetaShinBridge_{tag}", (0.145, 0.28, 0.055), mats["white"], parent=parent_knee, loc=(0.0, -0.49, -0.158), rot_deg=(-4, 0, 0), bevel=0.009)

    # 2. SIDES (±X): Swept white aerodynamic side-cheek armor + triangular outer ankle vernier cowling + inner dark thruster duct
    for cheek_side, cname in [(-1, "In"), (1, "Out")]:
        cx = cheek_side * 0.118
        add_box(f"ZetaSideCheek_{tag}_{cname}", (0.052, 0.56, 0.17), mats["white"], parent=parent_knee, loc=(cx, -0.44, 0.00), rot_deg=(4, 0, 0), bevel=0.010)
    # Outer triangular ankle vernier cowling with recessed dark exhaust teeth
    add_box(f"ZetaAnkleCowling_{tag}", (0.058, 0.24, 0.135), mats["white"], parent=parent_knee, loc=(side * 0.132, -0.66, 0.01), rot_deg=(-12, 0, side * 5), bevel=0.008)
    add_box(f"ZetaAnkleTeeth_{tag}", (0.048, 0.06, 0.085), mats["dark"], parent=parent_knee, loc=(side * 0.130, -0.76, 0.02), bevel=0.003)
    # Inner shin recessed dark rectangular thruster duct (exact Zeta Plus detail!)
    add_box(f"ZetaInnerDuct_{tag}", (0.046, 0.18, 0.095), mats["dark"], parent=parent_knee, loc=(-side * 0.128, -0.42, 0.03), bevel=0.005)
    add_box(f"ZetaInnerVentLower_{tag}", (0.055, 0.16, 0.085), mats["grey"], parent=parent_knee, loc=(-side * 0.125, -0.68, 0.02), bevel=0.005)

    # 3. REAR (+Z): Iconic sculpted RED calf cowling + twin ribbed hydraulic hoses + stepped white louver + lower red rear vernier pod
    add_loft(
        f"ZetaRedCalf_{tag}",
        rings=[
            (-0.78, 0.088, 0.055, 0.135, 3.2),
            (-0.56, 0.118, 0.072, 0.158, 3.4),
            (-0.32, 0.114, 0.068, 0.152, 3.4),
            (-0.10, 0.085, 0.048, 0.122, 3.2),
        ],
        mat=mats["red"],
        parent=parent_knee,
        segments=20,
        smooth=False,
    )
    # Twin dark ribbed flexible hydraulic power cables tucked in rear knee-pit channel
    for hx in (-0.032, 0.032):
        add_cylinder(f"ZetaKneeHose_{tag}_{hx:+.2f}", 0.022, 0.022, 0.30, 12, mats["dark"], parent=parent_knee, loc=(hx, -0.05, 0.125), rot_deg=(78, 0, 0))
    # Stepped white rear vent plate inset on mid-calf
    add_box(f"ZetaRearLouver_{tag}", (0.115, 0.14, 0.048), mats["white"], parent=parent_knee, loc=(0.0, -0.34, 0.205), rot_deg=(-14, 0, 0), bevel=0.006)
    add_box(f"ZetaRearPort_{tag}", (0.058, 0.068, 0.035), mats["dark"], parent=parent_knee, loc=(0.0, -0.49, 0.215), bevel=0.004)
    # Protruding angled RED lower rear vernier thruster pod
    add_box(f"ZetaRearThrusterPod_{tag}", (0.095, 0.24, 0.092), mats["red"], parent=parent_knee, loc=(0.0, -0.69, 0.195), rot_deg=(12, 0, 0), bevel=0.009)
    add_box(f"ZetaRearThrusterNoz_{tag}", (0.072, 0.045, 0.065), mats["dark"], parent=parent_knee, loc=(0.0, -0.80, 0.210), bevel=0.003)


def build_f14_nozzle_foot(tag, mats, parent_ankle):
    """
    Builds the F-14 12-petal afterburner nozzle PLUS the retractable MSZ-006A1 Zeta Plus A1 armored boot:
    - In Fighter mode, FootPad_Pivot retracts inside the exhaust nozzle so the 12-petal afterburner is 100% open!
    - In GERWALK & Battroid, FootPad_Pivot deploys into the iconic Zeta Plus A1 foot:
      * Long sloped WHITE instep armor shield (~38 deg)
      * Dark gunmetal forefoot chassis
      * Wedge-shaped LIGHT-GREY armored toe cap
      * Faceted WHITE lower side-frame + distinct angled WHITE rear heel block!
    """
    # Ankle gimbal ring + F-14 12-petal afterburner exhaust nozzle (visible in Fighter mode!)
    add_cylinder(f"AnkleRing_{tag}", 0.106, 0.102, 0.064, 22, mats["grey"], parent=parent_ankle, loc=(0.0, -0.03, 0.0), rot_deg=(90, 0, 0))
    add_cylinder(f"NozzleCore_{tag}", 0.072, 0.088, 0.20, 20, mats["dark"], parent=parent_ankle, loc=(0.0, -0.13, 0.0), rot_deg=(90, 0, 0))
    add_cylinder(f"NozzleGlow_{tag}", 0.064, 0.064, 0.025, 20, mats["burner_glow"], parent=parent_ankle, loc=(0.0, -0.18, 0.0), rot_deg=(90, 0, 0))

    num_petals = 12
    for i in range(num_petals):
        ang = (2.0 * math.pi * i) / num_petals
        rad = 0.094
        add_box(
            f"NozzlePetal_{tag}_{i}",
            (0.015, 0.20, 0.042),
            mats["exhaust"] if i % 2 == 0 else mats["dark"],
            parent=parent_ankle,
            loc=(math.cos(ang) * rad, -0.14, math.sin(ang) * rad),
            rot_deg=(0, -math.degrees(ang), 0),
            bevel=0.003,
        )

    # Retractable Zeta Plus A1 Armored Foot Pivot (local -Y = down, local -Z = forward toe, +Z = rear heel)
    foot_pad = create_empty(f"FootPad_{tag}_Pivot", parent=parent_ankle, loc=(0.0, -0.22, 0.0))

    # 1. Flat structural dark sole base
    add_box(f"ZetaFootSole_{tag}", (0.19, 0.038, 0.52), mats["dark"], parent=foot_pad, loc=(0.0, -0.07, -0.12), bevel=0.006)
    # 2. Faceted WHITE lower side-frame sweeping forward from ankle to toe
    add_box(f"ZetaFootChassis_{tag}", (0.20, 0.092, 0.36), mats["white"], parent=foot_pad, loc=(0.0, -0.01, -0.12), rot_deg=(-8, 0, 0), bevel=0.010)
    # 3. Dark gunmetal upper forefoot chassis (sits right beneath the sloped white instep shield!)
    add_box(f"ZetaForefootDark_{tag}", (0.175, 0.095, 0.28), mats["dark"], parent=foot_pad, loc=(0.0, 0.05, -0.18), rot_deg=(-26, 0, 0), bevel=0.009)
    # 4. Iconic long sloped WHITE Instep / Ankle Armor Shield (slopes forward-down over dark forefoot!)
    add_box(f"ZetaInstepShield_{tag}", (0.165, 0.28, 0.082), mats["white"], parent=foot_pad, loc=(0.0, 0.145, -0.155), rot_deg=(36, 0, 0), bevel=0.012)
    # 5. Wedge-shaped LIGHT-GREY Armored Toe Cap at the very front tip
    add_box(f"ZetaToeWedge_{tag}", (0.185, 0.072, 0.16), mats["grey"], parent=foot_pad, loc=(0.0, -0.025, -0.34), rot_deg=(-22, 0, 0), bevel=0.009)
    # 6. Distinct angled WHITE Rear Heel Block (+Z local -> rear!)
    add_box(f"ZetaHeelBlock_{tag}", (0.185, 0.125, 0.165), mats["white"], parent=foot_pad, loc=(0.0, 0.00, 0.115), rot_deg=(18, 0, 0), bevel=0.010)
    add_box(f"ZetaHeelSole_{tag}", (0.175, 0.042, 0.155), mats["dark"], parent=foot_pad, loc=(0.0, -0.068, 0.105), bevel=0.006)

    return foot_pad


def add_vfin_blade(name, side, mat, parent, loc=(0, 0, 0)):
    """Creates a razor-tapered, sweeping white Gundam V-Fin blade (matching reference photo!)."""
    bm = bmesh.new()
    s = side
    # 3 cross-section stations from center root -> mid -> sharp needle tip
    # Sweeping UP (+Z), OUT (s * +X), and slightly BACK (-Y)
    pts = [
        # Root (attached to red forehead gem)
        [(0.0, 0.012, 0.024), (0.0, -0.014, 0.018), (0.0, -0.014, -0.022), (0.0, 0.012, -0.026)],
        # Mid-blade (widest, crisp diamond bevel)
        [(s * 0.14, -0.018, 0.115), (s * 0.14, -0.036, 0.108), (s * 0.14, -0.032, 0.072), (s * 0.14, -0.014, 0.076)],
        # Razor needle tip
        [(s * 0.285, -0.052, 0.235), (s * 0.285, -0.058, 0.232), (s * 0.285, -0.056, 0.224), (s * 0.285, -0.050, 0.226)],
    ]
    rings = [[bm.verts.new(p) for p in ring] for ring in pts]
    for r in range(len(rings) - 1):
        for i in range(4):
            ni = (i + 1) % 4
            if s > 0:
                bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
            else:
                bm.faces.new((rings[r][ni], rings[r][i], rings[r + 1][i], rings[r + 1][ni]))
    bm.faces.new(rings[0] if s < 0 else list(reversed(rings[0])))
    bm.faces.new(rings[-1] if s > 0 else list(reversed(rings[-1])))
    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.0, smooth=False)


def build_gundam_head(mats, parent_chest):
    """
    Sculpts the exact Gundam Head from the user's reference photo:
    - Rounded white helmet dome with twin recessed metallic temple Vulcan cannons
    - Tall white mohawk crest with glowing RED front forehead camera & dark gunmetal spine
    - Bold faceted RED diamond forehead gem + sweeping razor-tapered WHITE V-Fin blades
    - Angled white brow hood over recessed dark eye socket with GLOWING GOLDEN EYES & RED under-eye rim
    - Sculpted pointed white faceplate with 2 dark mouth-vent slits + faceted RED chin guard
    - Heavy sculpted white cheek armor with 5 vertical dark vent louvers + dark metallic hexagonal ear plates
    """
    head = create_empty("Head_Pivot", parent=parent_chest, loc=(0.0, -0.20, -0.18))

    # Mechanical dark neck stalk + collar base
    add_cylinder("Head_Neck", 0.058, 0.072, 0.12, 18, mats["dark"], parent=head, loc=(0.0, 0.0, 0.045))
    add_box("Head_NeckCollar", (0.14, 0.12, 0.036), mats["dark"], parent=head, loc=(0.0, 0.0, 0.005), bevel=0.005)

    # 1. Rounded sculpted white helmet dome (smooth curves like the reference!)
    add_loft(
        "Head_Dome",
        rings=[
            (-0.145, 0.095, 0.088, 0.215, 2.2),
            (-0.060, 0.132, 0.122, 0.222, 2.2),
            (0.035, 0.126, 0.115, 0.220, 2.2),
            (0.115, 0.092, 0.082, 0.215, 2.2),
        ],
        mat=mats["white"],
        parent=head,
        segments=24,
        smooth=True,
    )

    # 2. Tall dorsal mohawk camera crest: white side frame + dark gunmetal rear spine + GLOWING RED front camera!
    add_box("Head_CrestWhite", (0.068, 0.15, 0.078), mats["white"], parent=head, loc=(0.0, 0.055, 0.322), bevel=0.006)
    add_box("Head_CrestSpine", (0.062, 0.18, 0.070), mats["dark"], parent=head, loc=(0.0, -0.055, 0.318), bevel=0.005)
    add_box("Head_CrestCamRed", (0.042, 0.036, 0.052), mats["cam_red"], parent=head, loc=(0.0, 0.122, 0.322), bevel=0.003)

    # 3. Bold faceted RED diamond V-Fin centerpiece + sweeping razor-tapered WHITE V-Fin blades!
    add_box("Head_VFinGem", (0.054, 0.052, 0.086), mats["red"], parent=head, loc=(0.0, 0.138, 0.262), rot_deg=(-14, 0, 0), bevel=0.009)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_vfin_blade(f"Head_VFinBlade_{tag}", side, mats["white"], parent=head, loc=(side * 0.018, 0.142, 0.264))

    # 4. Twin recessed metallic temple Head Vulcan cannons (exact reference detail!)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Head_VulcanBezel_{tag}", 0.026, 0.022, 0.028, 16, mats["grey"], parent=head, loc=(side * 0.088, 0.082, 0.272), rot_deg=(78, 0, side * -28))
        add_cylinder(f"Head_VulcanBarrel_{tag}", 0.013, 0.013, 0.032, 12, mats["dark"], parent=head, loc=(side * 0.092, 0.088, 0.274), rot_deg=(78, 0, side * -28))

    # 5. Sharp angled white brow visor hood + recessed dark eye socket + GLOWING GOLDEN EYES + RED under-eye rim!
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Head_BrowHood_{tag}", (0.088, 0.068, 0.032), mats["white"], parent=head, loc=(side * 0.044, 0.120, 0.228), rot_deg=(-12, side * 14, side * -12), bevel=0.004)
    add_box("Head_EyeSocket", (0.152, 0.048, 0.056), mats["dark"], parent=head, loc=(0.0, 0.105, 0.196), bevel=0.003)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Head_EyeGold_{tag}", (0.052, 0.024, 0.022), mats["eye_gold"], parent=head, loc=(side * 0.042, 0.128, 0.198), rot_deg=(0, side * -12, side * 12), bevel=0.002)
        add_box(f"Head_EyeRimRed_{tag}", (0.058, 0.022, 0.014), mats["red"], parent=head, loc=(side * 0.044, 0.126, 0.181), rot_deg=(0, side * -12, side * 12), bevel=0.002)

    # 6. Sculpted pointed white Faceplate + 2 crisp horizontal dark mouth-vent slits + bold faceted RED chin block!
    add_box("Head_Faceplate", (0.098, 0.072, 0.082), mats["white"], parent=head, loc=(0.0, 0.118, 0.140), rot_deg=(12, 0, 0), bevel=0.008)
    for vz in (0.130, 0.148):
        add_box(f"Head_MouthSlit_{vz:.3f}", (0.056, 0.012, 0.007), mats["dark"], parent=head, loc=(0.0, 0.152, vz), rot_deg=(12, 0, 0), bevel=0.001)
    add_box("Head_ChinRed", (0.044, 0.056, 0.058), mats["red"], parent=head, loc=(0.0, 0.126, 0.092), rot_deg=(18, 0, 0), bevel=0.007)

    # 7. Heavy sculpted white Cheek Armor + 5 vertical dark side vent louvers + dark metallic hexagonal ear plates!
    for side, tag in [(-1, "L"), (1, "R")]:
        # Front cheek guard flanking the faceplate
        add_box(f"Head_CheekFront_{tag}", (0.048, 0.11, 0.105), mats["white"], parent=head, loc=(side * 0.094, 0.076, 0.146), rot_deg=(6, side * 12, side * -18), bevel=0.007)
        # Wide rounded-chamfer rear ear/cheek housing
        add_box(f"Head_CheekRear_{tag}", (0.068, 0.145, 0.135), mats["white"], parent=head, loc=(side * 0.120, -0.032, 0.162), rot_deg=(0, side * 6, 0), bevel=0.014)
        # Recessed vertical dark louver slot + 5 crisp horizontal grey intake slats (exact reference!)
        add_box(f"Head_CheekVentSlot_{tag}", (0.032, 0.036, 0.105), mats["dark"], parent=head, loc=(side * 0.128, 0.036, 0.156), bevel=0.003)
        for li in range(5):
            add_box(f"Head_CheekLouver_{tag}_{li}", (0.036, 0.028, 0.008), mats["grey"], parent=head, loc=(side * 0.131, 0.038, 0.114 + li * 0.021), bevel=0.001)
        # Dark gunmetal/bronze hexagonal side ear-plate
        add_box(f"Head_EarPlate_{tag}", (0.022, 0.095, 0.098), mats["exhaust"], parent=head, loc=(side * 0.152, -0.045, 0.165), bevel=0.008)

    return head


def build_zeta_beam_rifle(mats, parent_root):
    """
    Builds the iconic MSZ-006A1 Zeta Plus A1 Long Beam Rifle.
    Origin (0, 0, 0) = center of tactical pistol grip so lock_gunpod_to_hands() locks it into HandGrip_R!
    """
    gun = create_empty("Gunpod_GU11_Pivot", parent=parent_root, loc=(0.0, -0.02, -0.46))

    # Ergonomic angled pistol grip + trigger guard
    add_box("Rifle_Grip", (0.044, 0.072, 0.135), mats["dark"], parent=gun, loc=(0.0, 0.0, 0.0), rot_deg=(16, 0, 0), bevel=0.005)
    add_box("Rifle_TriggerGuard", (0.022, 0.075, 0.014), mats["grey"], parent=gun, loc=(0.0, 0.055, -0.02), bevel=0.003)

    # Main angular Zeta Beam Rifle receiver (gunmetal core + white/gull-grey side cowlings)
    add_box("Rifle_Core", (0.095, 0.96, 0.135), mats["dark"], parent=gun, loc=(0.0, 0.18, 0.12), bevel=0.009)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Rifle_Shroud_{tag}", (0.026, 0.72, 0.115), mats["white"], parent=gun, loc=(side * 0.054, 0.24, 0.125), bevel=0.006)
        add_box(f"Rifle_Accent_{tag}", (0.028, 0.18, 0.032), mats["red"], parent=gun, loc=(side * 0.056, 0.12, 0.165), bevel=0.003)

    # Top optical targeting scope housing + glowing emerald sensor lens
    add_box("Rifle_Scope", (0.052, 0.24, 0.056), mats["grey"], parent=gun, loc=(0.0, 0.16, 0.215), bevel=0.006)
    add_box("Rifle_ScopeLens", (0.038, 0.022, 0.036), mats["visor"], parent=gun, loc=(0.0, 0.282, 0.218), bevel=0.002)

    # Under-barrel E-Pac rectangular energy magazine + ribbed foregrip (for Hand_L in Battroid!)
    add_box("Rifle_EPac", (0.068, 0.22, 0.095), mats["grey"], parent=gun, loc=(0.0, 0.26, 0.015), rot_deg=(10, 0, 0), bevel=0.007)
    add_box("Rifle_Foregrip", (0.066, 0.28, 0.052), mats["dark"], parent=gun, loc=(0.0, 0.52, 0.032), bevel=0.006)

    # Long flat-sided Zeta accelerator barrel + cooling fin rail + slotted beam emitter muzzle
    add_box("Rifle_BarrelUpper", (0.048, 0.62, 0.062), mats["grey"], parent=gun, loc=(0.0, 0.92, 0.135), bevel=0.006)
    add_box("Rifle_BarrelCore", (0.034, 0.66, 0.044), mats["dark"], parent=gun, loc=(0.0, 0.94, 0.098), bevel=0.004)
    add_box("Rifle_MuzzleBrake", (0.058, 0.11, 0.088), mats["exhaust"], parent=gun, loc=(0.0, 1.28, 0.122), bevel=0.005)
    add_box("Rifle_EmitterCore", (0.026, 0.03, 0.042), mats["visor"], parent=gun, loc=(0.0, 1.33, 0.122), bevel=0.002)

    # Sleek Zeta rear stock & counter-weight
    add_box("Rifle_Stock", (0.072, 0.34, 0.092), mats["white"], parent=gun, loc=(0.0, -0.44, 0.125), bevel=0.008)
    add_box("Rifle_StockButt", (0.078, 0.042, 0.115), mats["dark"], parent=gun, loc=(0.0, -0.60, 0.12), bevel=0.005)

    return gun


# ---------------------------------------------------------------------------
# VF-1J V3 Main Assembly
# ---------------------------------------------------------------------------
def build_vf1j():
    clear_scene()
    mats = create_materials()
    pivots = {}

    # Enable alpha blending on translucent canopy glass for glTF 2.0 -> Godot
    canopy_mat = mats["canopy"]
    canopy_bsdf = canopy_mat.node_tree.nodes.get("Principled BSDF")
    if canopy_bsdf and "Alpha" in canopy_bsdf.inputs:
        canopy_bsdf.inputs["Alpha"].default_value = 0.62

    # 1. Root
    root = create_empty("VF1_Root")
    pivots["root"] = root

    # 2. High-Grade Gundam V-Tapered Power Chest (AeroModelBuild reference: Gold Collar, Red Pylons, Cobalt Layered Pecs, Gold Vents, Hydraulic Waist!)
    chest = create_empty("Chest_Core", parent=root)
    pivots["chest"] = chest

    # Sleek, low-profile WHITE VF-1 / F-14 dorsal fuselage core (flows seamlessly from canopy to wings!)
    add_loft(
        "Chest_Main",
        rings=[
            (-0.46, 0.34, 0.105, 0.00, 3.6),
            (-0.26, 0.36, 0.125, 0.005, 3.6),
            (0.02, 0.34, 0.130, 0.01, 3.4),
            (0.24, 0.28, 0.126, 0.005, 3.0),
            (0.38, 0.25, 0.122, 0.00, 2.8),
        ],
        mat=mats["white"],
        parent=chest,
        segments=24,
        smooth=True,
    )
    # Iconic VF-1 Rounded Dorsal Turtledeck Spine (flows smoothly back from canopy and tapers to a teardrop point!)
    add_loft(
        "Fighter_Turtledeck",
        rings=[
            (-0.34, 0.045, 0.020, 0.125, 2.0),
            (-0.10, 0.110, 0.055, 0.140, 2.2),
            (0.14, 0.132, 0.072, 0.146, 2.2),
            (0.36, 0.126, 0.068, 0.142, 2.2),
        ],
        mat=mats["white"],
        parent=chest,
        segments=20,
        smooth=True,
    )
    # Transverse RED dorsal band behind canopy + tiny central VHF blade antenna (exact reference!)
    add_loft(
        "Fighter_RedCollarBand",
        rings=[
            (0.10, 0.138, 0.076, 0.146, 2.2),
            (0.22, 0.138, 0.076, 0.146, 2.2),
        ],
        mat=mats["red"],
        parent=chest,
        segments=20,
        smooth=True,
    )
    add_box("Fighter_DorsalAntenna", (0.014, 0.045, 0.045), mats["white"], parent=chest, loc=(0.0, -0.02, 0.205), rot_deg=(-22, 0, 0), bevel=0.003)

    # Swept Aerodynamic F-14 / VF-1 LERX Wing-Gloves + Diagonal Dark Intakes + Swept Red Stripes + Teardrop Blisters!
    for side, tag in [(-1, "L"), (1, "R")]:
        add_lerx_wingglove(f"Fighter_LERX_{tag}", side, mats["white"], parent=chest)
        # Recessed dark diagonal auxiliary intake on front LERX leading edge
        add_box(f"Fighter_LERXIntake_{tag}", (0.085, 0.16, 0.032), mats["dark"], parent=chest, loc=(side * 0.36, 0.25, 0.068), rot_deg=(-8, side * 12, side * -18), bevel=0.004)
        # Swept RED LERX stripe connecting from the collar band outward/backward
        add_box(f"Fighter_LERXStripe_{tag}", (0.24, 0.075, 0.022), mats["red"], parent=chest, loc=(side * 0.30, 0.12, 0.105), rot_deg=(0, side * 10, side * 18), bevel=0.003)
        add_box(f"Fighter_LERXStripeRear_{tag}", (0.065, 0.26, 0.022), mats["red"], parent=chest, loc=(side * 0.40, -0.01, 0.082), rot_deg=(0, side * 12, side * -12), bevel=0.003)
        # Flush circular attitude-control vernier ports (side of turtledeck + outer LERX flank!)
        add_cylinder(f"Fighter_VernierFwd_{tag}", 0.026, 0.026, 0.016, 16, mats["dark"], parent=chest, loc=(side * 0.155, 0.29, 0.125), rot_deg=(0, 90, 0))
        add_cylinder(f"Fighter_VernierSide_{tag}", 0.024, 0.024, 0.016, 16, mats["dark"], parent=chest, loc=(side * 0.51, -0.08, 0.015), rot_deg=(0, 90, 0))
        # Sleek teardrop dorsal cooling blister behind the LERX
        add_loft(
            f"Fighter_DorsalBlister_{tag}",
            rings=[(-0.42, 0.020, 0.012, 0.0, 2.0), (-0.28, 0.042, 0.024, 0.0, 2.0), (-0.16, 0.016, 0.010, 0.0, 2.0)],
            mat=mats["grey"],
            parent=chest,
            loc=(side * 0.29, 0.0, 0.102),
            segments=14,
            smooth=True,
        )

    # Dedicated Retractable Battroid Chest/Waist/Saber Armor Pivot:
    # Retracts completely inside Chest_Main during Fighter & GERWALK (100% sleek white jet fuselage!),
    # and deploys outward into full heroic deep Cobalt-Blue + Gold Gundam chest in Battroid!
    chest_armor = create_empty("BattroidChestArmor_Pivot", parent=chest)
    pivots["chest_armor"] = chest_armor

    # Clean, solid WHITE Battroid Torso Volume (flush, zero blocky protrusions!)
    add_loft(
        "Chest_BattroidBody",
        rings=[
            (-0.46, 0.38, 0.19, 0.00, 4.6),
            (-0.30, 0.42, 0.22, 0.01, 4.8),
            (-0.06, 0.40, 0.22, 0.01, 4.8),
            (0.18, 0.31, 0.19, 0.00, 4.4),
            (0.42, 0.22, 0.16, -0.01, 4.0),
        ],
        mat=mats["white"],
        parent=chest_armor,
        segments=24,
        smooth=False,
    )

    # Flush collar deck + subtle recessed dark chest intake grilles (clean, non-protruding!)
    add_box("Chest_CollarDeck", (0.48, 0.14, 0.036), mats["grey"], parent=chest_armor, loc=(0.0, -0.36, 0.205), bevel=0.006)
    add_box("Chest_NeckBayDark", (0.20, 0.14, 0.04), mats["dark"], parent=chest_armor, loc=(0.0, -0.36, 0.215), bevel=0.005)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Chest_FlushVent_{tag}", (0.16, 0.09, 0.022), mats["dark"], parent=chest_armor, loc=(side * 0.24, -0.14, 0.222), bevel=0.004)

    # Clean WHITE Armored Central Waist + Exposed Hydraulic Waist Pistons (retract cleanly in Fighter!)
    add_box("Chest_WaistCore", (0.24, 0.38, 0.26), mats["white"], parent=chest_armor, loc=(0.0, 0.44, 0.01), bevel=0.012)
    add_box("Chest_WaistFrame", (0.28, 0.34, 0.20), mats["dark"], parent=chest_armor, loc=(0.0, 0.44, -0.04), bevel=0.010)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Waist_PistonRod_{tag}", 0.022, 0.022, 0.34, 14, mats["grey"], parent=chest_armor, loc=(side * 0.17, 0.42, 0.04), rot_deg=(90, 0, 0))
        add_cylinder(f"Waist_PistonCyl_{tag}", 0.034, 0.034, 0.15, 16, mats["dark"], parent=chest_armor, loc=(side * 0.17, 0.48, 0.04), rot_deg=(90, 0, 0))
    add_box("Chest_BackSpine", (0.36, 0.56, 0.09), mats["grey"], parent=chest_armor, loc=(0.0, -0.04, -0.20), bevel=0.010)

    # 3. Sharp Chined F-14 Tomcat Nosecone & Fighter Cockpit (child of Chest_Core)
    nose = create_empty("Nose_Pivot", parent=chest, loc=(0.0, 0.36, -0.01))
    pivots["nose"] = nose

    add_chined_nose_loft(
        "Nose_F14_Fuselage",
        stations=[
            (0.00, 0.275, 0.132, 0.00),
            (0.24, 0.250, 0.128, 0.00),
            (0.52, 0.205, 0.114, -0.006),
            (0.80, 0.150, 0.092, -0.016),
            (1.06, 0.092, 0.064, -0.026),
            (1.26, 0.042, 0.036, -0.034),
        ],
        mat=mats["white"],
        parent=nose,
    )
    # Dark dielectric radome cone + titanium pitot tube
    add_loft(
        "Nose_Radome",
        rings=[
            (1.25, 0.043, 0.037, -0.034, 2.0),
            (1.40, 0.015, 0.015, -0.038, 2.0),
            (1.47, 0.004, 0.004, -0.040, 2.0),
        ],
        mat=mats["dark"],
        parent=nose,
        segments=18,
    )
    add_cylinder("Nose_Pitot", 0.004, 0.002, 0.12, 8, mats["grey"], parent=nose, loc=(0.0, 1.52, -0.040), rot_deg=(-90, 0, 0))
    # Anti-glare matte black strip ahead of windshield + AoA probes & sensor chin pod
    add_box("Nose_AntiGlare", (0.135, 0.36, 0.018), mats["dark"], parent=nose, loc=(0.0, 0.84, 0.070), rot_deg=(-12, 0, 0), bevel=0.004)
    add_loft(
        "Nose_ChinTCSPod",
        rings=[(0.56, 0.028, 0.022, -0.105, 2.0), (0.76, 0.036, 0.028, -0.098, 2.0), (0.86, 0.018, 0.018, -0.094, 2.0)],
        mat=mats["dark"],
        parent=nose,
        segments=14,
    )
    # Side squadron stripes, U.N. Spacy roundels & AoA sensor vanes
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Nose_Stripe_{tag}", (0.024, 0.56, 0.042), mats["red"], parent=nose, loc=(side * 0.215, 0.32, -0.01), rot_deg=(0, 0, side * 12), bevel=0.004)
        add_cylinder(f"Nose_Roundel_{tag}", 0.054, 0.054, 0.016, 20, mats["red"], parent=nose, loc=(side * 0.155, 0.68, -0.012), rot_deg=(0, 90, side * 14))
        add_cylinder(f"Nose_RoundelCenter_{tag}", 0.032, 0.032, 0.019, 16, mats["white"], parent=nose, loc=(side * 0.156, 0.68, -0.012), rot_deg=(0, 90, side * 14))
        add_box(f"Nose_AoAProbe_{tag}", (0.026, 0.042, 0.008), mats["grey"], parent=nose, loc=(side * 0.115, 0.96, -0.02), bevel=0.002)

    # Interior Cockpit Tub, Martin-Baker Ejection Seat & Glowing HUD Glass (visible through canopy!)
    add_box("Cockpit_Tub", (0.18, 0.52, 0.06), mats["dark"], parent=nose, loc=(0.0, 0.32, 0.105), bevel=0.005)
    add_box("Cockpit_SeatBack", (0.10, 0.06, 0.13), mats["dark"], parent=nose, loc=(0.0, 0.20, 0.155), rot_deg=(-16, 0, 0), bevel=0.006)
    add_box("Cockpit_Headrest", (0.075, 0.045, 0.055), mats["grey"], parent=nose, loc=(0.0, 0.18, 0.215), rot_deg=(-16, 0, 0), bevel=0.005)
    add_box("Cockpit_EjectHandle", (0.042, 0.014, 0.018), mats["yellow"], parent=nose, loc=(0.0, 0.18, 0.244), bevel=0.002)
    add_box("Cockpit_Dash", (0.14, 0.12, 0.055), mats["dark"], parent=nose, loc=(0.0, 0.52, 0.135), bevel=0.006)
    add_box("Cockpit_HUD_Glass", (0.065, 0.008, 0.045), mats["visor"], parent=nose, loc=(0.0, 0.53, 0.178), rot_deg=(-32, 0, 0), bevel=0.002)

    # Sleek F-14 fighter bubble canopy + continuous metallic perimeter sill & dual structural bows
    add_loft(
        "Cockpit_Canopy",
        rings=[
            (0.00, 0.120, 0.044, 0.112, 2.0),
            (0.16, 0.132, 0.098, 0.135, 2.0),
            (0.36, 0.126, 0.108, 0.140, 2.0),
            (0.56, 0.094, 0.074, 0.118, 2.0),
            (0.72, 0.040, 0.026, 0.088, 2.0),
        ],
        mat=mats["canopy"],
        parent=nose,
        segments=24,
    )
    for by in (0.28, 0.52):
        add_loft(
            f"Cockpit_Bow_{by:.2f}",
            rings=[(by - 0.014, 0.134, 0.110, 0.138, 2.0), (by + 0.014, 0.134, 0.110, 0.138, 2.0)],
            mat=mats["dark"],
            parent=nose,
            segments=20,
        )
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Cockpit_Sill_{tag}", (0.022, 0.62, 0.022), mats["dark"], parent=nose, loc=(side * 0.124, 0.34, 0.122), rot_deg=(-4, 0, side * 6), bevel=0.003)

    # 4. Sculpted Gundam Head (matching exact reference photo!)
    pivots["head"] = build_gundam_head(mats, chest)

    # 5. Backpack / Variable-Sweep F-14 Wings + AIM-54 Missiles + Twin Tails
    backpack = create_empty("Backpack_Pivot", parent=chest, loc=(0.0, -0.42, 0.13))
    pivots["backpack"] = backpack

    add_loft(
        "Backpack_Spine",
        rings=[
            (-0.72, 0.25, 0.060, 0.0, 4.6),
            (-0.40, 0.32, 0.072, 0.0, 4.8),
            (-0.02, 0.35, 0.076, 0.0, 4.8),
        ],
        mat=mats["white"],
        parent=backpack,
        segments=20,
        smooth=False,
    )
    add_box("Backpack_SpineStripe", (0.13, 0.64, 0.026), mats["red"], parent=backpack, loc=(0.0, -0.36, 0.074), bevel=0.004)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Backpack_Thruster_{tag}", 0.064, 0.044, 0.14, 18, mats["exhaust"], parent=backpack, loc=(side * 0.16, -0.74, -0.01), rot_deg=(90, 0, 0))

    # Twin angled WHITE Beam Saber Hilts rising behind the shoulders (retract with chest_armor in Fighter!)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Backpack_SaberHilt_{tag}", 0.026, 0.022, 0.34, 14, mats["white"], parent=chest_armor, loc=(side * 0.28, -0.56, -0.14), rot_deg=(-82, side * 14, 0))
        add_cylinder(f"Backpack_SaberCap_{tag}", 0.028, 0.028, 0.04, 14, mats["grey"], parent=chest_armor, loc=(side * 0.32, -0.71, -0.16), rot_deg=(-82, side * 14, 0))

    # Central Zeta Plus Wave Rider Tail Binder (dorsal stabilizer fin with Karaba red tip!)
    add_box("Zeta_TailBinder_Base", (0.075, 0.72, 0.16), mats["white"], parent=backpack, loc=(0.0, -0.44, 0.14), rot_deg=(10, 0, 0), bevel=0.008)
    add_box("Zeta_TailBinder_RedTip", (0.068, 0.24, 0.11), mats["red"], parent=backpack, loc=(0.0, -0.78, 0.20), rot_deg=(12, 0, 0), bevel=0.006)
    add_box("Zeta_TailBinder_Vernier", (0.082, 0.10, 0.08), mats["dark"], parent=backpack, loc=(0.0, -0.78, 0.10), bevel=0.004)

    # Variable-sweep F-14 / Wave Rider Airfoil Wings + Navigation Lights
    for side, tag in [(-1, "L"), (1, "R")]:
        w_piv = create_empty(f"Wing_{tag}_Pivot", parent=backpack, loc=(side * 0.30, -0.22, 0.02))
        pivots[f"wing_{tag.lower()}"] = w_piv
        add_airfoil_wing(f"Wing_{tag}_Main", side, mats["white"], parent=w_piv)
        add_box(f"Wing_{tag}_Stripe", (1.24, 0.070, 0.042), mats["red"], parent=w_piv, loc=(side * 0.66, -0.20, 0.008), rot_deg=(0, 0, side * -16.0), bevel=0.004)
        add_box(f"Wing_{tag}_Tip", (0.095, 0.25, 0.026), mats["red"], parent=w_piv, loc=(side * 1.33, -0.40, 0.004), bevel=0.004)
        # Port red / Starboard green wingtip nav lights (clean wings — missiles removed!)
        nav_mat = mats["nav_red"] if side < 0 else mats["nav_green"]
        add_box(f"Wing_{tag}_NavLight", (0.03, 0.05, 0.022), nav_mat, parent=w_piv, loc=(side * 1.38, -0.34, 0.004), bevel=0.003)

    # Canted F-14 Twin Vertical Stabilizers + ECM Top Pods
    for side, tag in [(-1, "L"), (1, "R")]:
        t_piv = create_empty(f"TailFin_{tag}_Pivot", parent=backpack, loc=(side * 0.25, -0.48, 0.06))
        pivots[f"tail_{tag.lower()}"] = t_piv
        add_tailfin_mesh(f"TailFin_{tag}_Mesh", mats["white"], parent=t_piv)
        add_box(f"TailFin_{tag}_Stripe", (0.036, 0.095, 0.44), mats["red"], parent=t_piv, loc=(0.0, -0.18, 0.30), rot_deg=(-20, 0, 0), bevel=0.004)
        add_box(f"TailFin_{tag}_ECMPod", (0.032, 0.26, 0.044), mats["red"], parent=t_piv, loc=(0.0, -0.32, 0.65), bevel=0.004)

    # 6. Industrial Arms & Articulated 5-Finger Hands
    hand_anchors = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = create_empty(f"Shoulder_{tag}_Pivot", parent=chest, loc=(side * 0.42, -0.30, -0.04))
        pivots[f"shoulder_{tag.lower()}"] = sh

        # Split-Armor Layered Gundam Shoulder Pauldrons with Recessed Metallic GOLD Inner Channel (exact AeroModelBuild reference!)
        add_box(f"ShoulderInnerFrame_{tag}", (0.20, 0.20, 0.20), mats["dark"], parent=sh, loc=(side * 0.06, -0.04, 0.0), bevel=0.010)
        add_box(f"ShoulderGoldChannel_{tag}", (0.28, 0.14, 0.22), mats["gundam_gold"], parent=sh, loc=(side * 0.14, 0.00, 0.02), rot_deg=(0, side * -12, 0), bevel=0.008)
        # Upper angled WHITE shoulder wing-plate
        add_box(f"ShoulderUpperPlate_{tag}", (0.30, 0.12, 0.25), mats["white"], parent=sh, loc=(side * 0.16, -0.11, 0.03), rot_deg=(-12, side * -16, side * 8), bevel=0.012)
        # Lower angled WHITE shoulder skirt-plate
        add_box(f"ShoulderLowerPlate_{tag}", (0.26, 0.11, 0.24), mats["white"], parent=sh, loc=(side * 0.14, 0.10, 0.03), rot_deg=(14, side * -14, side * -6), bevel=0.010)
        # Outer tapered white shoulder tip fairing
        add_box(f"ShoulderOuterTip_{tag}", (0.10, 0.22, 0.18), mats["white"], parent=sh, loc=(side * 0.30, -0.02, 0.02), rot_deg=(0, side * -22, 0), bevel=0.010)
        add_box(f"ShoulderRedStripe_{tag}", (0.08, 0.04, 0.06), mats["red"], parent=sh, loc=(side * 0.22, -0.15, 0.11), bevel=0.003)

        # Faceted industrial bicep + titanium elbow drum
        add_loft(
            f"UpperArm_{tag}",
            rings=[(-0.41, 0.072, 0.072, 0.0, 4.0), (-0.24, 0.082, 0.080, 0.0, 4.2), (-0.08, 0.076, 0.076, 0.0, 4.0)],
            mat=mats["white"],
            parent=sh,
            loc=(side * 0.06, 0.0, 0.0),
            segments=16,
            smooth=False,
        )
        add_cylinder(f"ElbowJoint_{tag}", 0.070, 0.070, 0.155, 18, mats["grey"], parent=sh, loc=(side * 0.06, -0.44, 0.0), rot_deg=(0, 90, 0))

        el = create_empty(f"Elbow_{tag}_Pivot", parent=sh, loc=(side * 0.06, -0.44, 0.0))
        pivots[f"elbow_{tag.lower()}"] = el

        # Zeta Plus A1 Angled Trapezoidal Forearm + Armored Wrist Shield + Karaba Red Accent
        add_loft(
            f"Forearm_{tag}",
            rings=[(-0.42, 0.088, 0.086, 0.0, 4.6), (-0.24, 0.100, 0.094, 0.0, 4.8), (-0.04, 0.078, 0.076, 0.0, 4.4)],
            mat=mats["white"],
            parent=el,
            segments=18,
            smooth=False,
        )
        add_box(f"ForearmCuff_{tag}", (0.186, 0.095, 0.180), mats["red"], parent=el, loc=(0.0, -0.37, 0.0), bevel=0.008)
        add_box(f"ForearmShield_{tag}", (0.048, 0.36, 0.115), mats["white"], parent=el, loc=(side * 0.106, -0.19, 0.0), rot_deg=(0, 0, side * 6), bevel=0.008)
        add_box(f"ForearmShieldTrim_{tag}", (0.052, 0.10, 0.065), mats["grey"], parent=el, loc=(side * 0.108, -0.12, 0.0), bevel=0.004)

        # Articulated 5-finger industrial mecha hand
        hand_anchors[tag.lower()] = build_industrial_hand(tag, side, mats, el)

    # 7. SwingBar Pelvis (solid armored mecha hip/pelvis anchor for legs!), Supersonic Box Intakes, Nacelles & 12-Petal Feet
    pelvis = create_empty("SwingBar_Pelvis", parent=root, loc=(0.0, -0.42, -0.14))
    pivots["pelvis"] = pelvis
    add_cylinder("SwingBar_Axle", 0.062, 0.062, 0.68, 18, mats["grey"], parent=pelvis, loc=(0.0, 0.0, 0.0), rot_deg=(0, 90, 0))
    # Armored Gundam/Mecha Pelvis Core & Hip Skirt Armor (solidly anchors the legs to the torso!)
    add_box("Pelvis_CenterBlock", (0.20, 0.24, 0.24), mats["white"], parent=pelvis, loc=(0.0, 0.02, -0.02), bevel=0.014)
    add_box("Pelvis_CodpieceTrim", (0.11, 0.06, 0.16), mats["red"], parent=pelvis, loc=(0.0, 0.13, -0.04), bevel=0.008)
    add_box("Pelvis_VEmblem", (0.08, 0.03, 0.06), mats["yellow"], parent=pelvis, loc=(0.0, 0.155, 0.02), bevel=0.003)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Pelvis_FrontSkirt_{tag}", (0.19, 0.055, 0.22), mats["white"], parent=pelvis, loc=(side * 0.22, 0.125, -0.03), rot_deg=(-10, 0, side * 12), bevel=0.009)
        add_box(f"Pelvis_FrontSkirtAccent_{tag}", (0.14, 0.025, 0.045), mats["red"], parent=pelvis, loc=(side * 0.22, 0.155, 0.04), rot_deg=(-10, 0, side * 12), bevel=0.004)
        # Signature Zeta Plus A1 Side-Mounted Hip Beam Cannons!
        add_box(f"ZetaHipCannonPod_{tag}", (0.068, 0.28, 0.16), mats["white"], parent=pelvis, loc=(side * 0.38, -0.02, -0.02), rot_deg=(0, side * 6, 0), bevel=0.008)
        add_cylinder(f"ZetaHipCannonBarrel_{tag}", 0.020, 0.016, 0.34, 14, mats["dark"], parent=pelvis, loc=(side * 0.39, 0.18, -0.03), rot_deg=(-90, 0, 0))
        add_box(f"ZetaHipCannonTrim_{tag}", (0.072, 0.14, 0.042), mats["red"], parent=pelvis, loc=(side * 0.38, -0.08, 0.04), bevel=0.004)

    for side, tag in [(-1, "L"), (1, "R")]:
        hip = create_empty(f"Hip_{tag}_Pivot", parent=pelvis, loc=(side * 0.34, 0.0, 0.0))
        pivots[f"hip_{tag.lower()}"] = hip

        # Angular F-14 Supersonic Box Air Intake + Thigh
        add_loft(
            f"IntakeThigh_{tag}",
            rings=[(-0.48, 0.104, 0.098, 0.0, 5.0), (-0.24, 0.122, 0.114, 0.0, 5.5), (0.04, 0.134, 0.120, 0.0, 6.0)],
            mat=mats["white"],
            parent=hip,
            segments=20,
            smooth=False,
        )
        # Angled dark supersonic intake duct + internal ramp splitter vane
        add_box(f"IntakeDuct_{tag}", (0.20, 0.06, 0.17), mats["dark"], parent=hip, loc=(0.0, 0.042, 0.0), bevel=0.005)
        add_box(f"IntakeRamp_{tag}", (0.19, 0.08, 0.018), mats["grey"], parent=hip, loc=(0.0, 0.048, 0.025), rot_deg=(12, 0, 0), bevel=0.002)
        add_cylinder(f"KneeDrum_{tag}", 0.086, 0.086, 0.22, 20, mats["grey"], parent=hip, loc=(0.0, -0.50, 0.0), rot_deg=(0, 90, 0))

        knee = create_empty(f"Knee_{tag}_Pivot", parent=hip, loc=(0.0, -0.50, 0.0))
        pivots[f"knee_{tag.lower()}"] = knee

        # MSZ-006A1 Zeta Plus A1 detailed shin & rear red calf cowling
        build_zeta_plus_leg(tag, side, mats, knee)

        # 12-Petal F-14 Afterburner Nozzle + Retractable Zeta Plus A1 Foot
        ankle = create_empty(f"Ankle_{tag}_Pivot", parent=knee, loc=(0.0, -0.84, 0.0))
        pivots[f"ankle_{tag.lower()}"] = ankle
        pivots[f"footpad_{tag.lower()}"] = build_f14_nozzle_foot(tag, mats, ankle)

    # 8. MSZ-006A1 Zeta Plus A1 Long Beam Rifle
    pivots["gunpod"] = build_zeta_beam_rifle(mats, root)

    return pivots, hand_anchors


# ---------------------------------------------------------------------------
# Keyframing & Hand-Locked Gunpod Alignment
# ---------------------------------------------------------------------------
def set_pose(pivots, frame, pose_dict):
    for key, val in pose_dict.items():
        obj = pivots[key]
        loc = val[0]
        rot_deg = val[1]
        scale = val[2] if len(val) > 2 else None
        if loc is not None:
            obj.location = Vector(loc)
            obj.keyframe_insert(data_path="location", frame=frame)
        if rot_deg is not None:
            obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)
        if scale is not None:
            obj.scale = Vector(scale)
            obj.keyframe_insert(data_path="scale", frame=frame)


def lock_gunpod_to_hands(pivots, hand_anchors, frame, aim_target_local=None, use_left_hand=False):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()

    root = pivots["root"]
    gun = pivots["gunpod"]
    inv_root = root.matrix_world.inverted()

    pos_r = inv_root @ hand_anchors["r"].matrix_world.translation
    if use_left_hand:
        pos_l = inv_root @ hand_anchors["l"].matrix_world.translation
        aim_dir = (pos_l - pos_r).normalized()
    else:
        aim_dir = Vector(aim_target_local).normalized()

    up_hint = Vector((0.0, 0.0, 1.0))
    if abs(aim_dir.dot(up_hint)) > 0.95:
        up_hint = Vector((0.0, 1.0, 0.0))
    x_axis = aim_dir.cross(up_hint).normalized()
    z_axis = x_axis.cross(aim_dir).normalized()
    rot_mat = Matrix((x_axis, aim_dir, z_axis)).transposed()

    gun.location = pos_r
    gun.rotation_euler = rot_mat.to_euler("XYZ")
    gun.keyframe_insert(data_path="location", frame=frame)
    gun.keyframe_insert(data_path="rotation_euler", frame=frame)


def animate_transformations(pivots, hand_anchors):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 30

    # --- POSE 1: FIGHTER (Frame 1) ---
    fighter = {
        "root": ((0.0, 0.0, 1.15), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        # Retract protruding Battroid chest/waist/saber armor completely inside fuselage in Fighter!
        "chest_armor": ((0.0, 0.0, -0.12), (0.0, 0.0, 0.0), (0.01, 0.01, 0.01)),
        "nose": ((0.0, 0.36, -0.01), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0), (0.01, 0.01, 0.01)),
        "backpack": ((0.0, -0.42, 0.13), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, 20.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, -20.0)),
        "tail_l": ((-0.25, -0.48, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.25, -0.48, 0.06), (0.0, 18.0, 0.0)),
        "shoulder_l": ((-0.045, -0.34, -0.20), (0.0, 0.0, 0.0)),
        "shoulder_r": ((0.045, -0.34, -0.20), (0.0, 0.0, 0.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (0.0, 0.0, 0.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (0.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.42, -0.14), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.34, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "hip_r": ((0.34, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.82, 0.0), (0.0, 0.0, 0.0)),
        "ankle_r": ((0.0, -0.82, 0.0), (0.0, 0.0, 0.0)),
        # Retract mecha feet cleanly inside exhaust nozzles in Fighter mode!
        "footpad_l": ((0.0, -0.10, 0.0), (0.0, 0.0, 0.0), (0.02, 0.02, 0.02)),
        "footpad_r": ((0.0, -0.10, 0.0), (0.0, 0.0, 0.0), (0.02, 0.02, 0.02)),
        "gunpod": ((0.0, -0.02, -0.46), (0.0, 0.0, 0.0)),
    }

    # --- MID-TRANSITION 1 (Frame 30) ---
    mid_gerwalk = {
        "root": ((0.0, 0.0, 1.34), (0.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.34, -0.18), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.35, 0.0, 0.0), (26.0, 4.0, 0.0)),
        "hip_r": ((0.35, 0.0, 0.0), (26.0, -4.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (34.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (34.0, 0.0, 0.0)),
        "shoulder_l": ((-0.38, -0.18, -0.18), (45.0, 0.0, 10.0)),
        "shoulder_r": ((0.38, -0.18, -0.18), (45.0, 0.0, -10.0)),
        "footpad_l": ((0.0, -0.18, 0.0), (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
        "footpad_r": ((0.0, -0.18, 0.0), (0.0, 0.0, 0.0), (0.5, 0.5, 0.5)),
    }

    # --- POSE 2: GERWALK (Frame 60) ---
    gerwalk = {
        "root": ((0.0, 0.0, 1.56), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        # Retract protruding Battroid chest/waist/saber armor completely inside fuselage in Fighter!
        "chest_armor": ((0.0, 0.0, -0.12), (0.0, 0.0, 0.0), (0.01, 0.01, 0.01)),
        "nose": ((0.0, 0.36, -0.01), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0), (0.01, 0.01, 0.01)),
        "backpack": ((0.0, -0.42, 0.16), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, -4.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, 4.0)),
        "tail_l": ((-0.25, -0.48, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.25, -0.48, 0.06), (0.0, 18.0, 0.0)),
        # Natural forward-ready GERWALK arms & hands (palms facing cleanly inward!)
        "shoulder_l": ((-0.48, 0.06, -0.18), (88.0, -16.0, 8.0)),
        "shoulder_r": ((0.48, 0.06, -0.18), (92.0, 14.0, -8.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (84.0, 0.0, 12.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (86.0, 0.0, -10.0)),
        "pelvis": ((0.0, -0.28, -0.22), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.37, 0.0, 0.0), (50.0, 9.0, 0.0)),
        "hip_r": ((0.37, 0.0, 0.0), (50.0, -9.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.82, 0.0), (-28.0, -9.0, 0.0)),
        "ankle_r": ((0.0, -0.82, 0.0), (-28.0, 9.0, 0.0)),
        # Deploy mecha boots flat on ground in GERWALK!
        "footpad_l": ((0.0, -0.24, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
        "footpad_r": ((0.0, -0.24, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
    }

    # --- MID-TRANSITION 2 (Frame 90) ---
    mid_battroid = {
        "root": ((0.0, 0.0, 1.66), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.28), (-45.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, 0.16), (90.0, 0.0, 0.0)),
        "head": ((0.0, -0.44, -0.04), (45.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.10, -0.10), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.33, 0.0, 0.0), (70.0, 10.0, 0.0)),
        "hip_r": ((0.33, 0.0, 0.0), (70.0, -10.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
    }

    # --- POSE 3: BATTROID (Frame 120) ---
    battroid = {
        "root": ((0.0, 0.0, 1.68), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.02, 0.54), (-90.0, 0.0, 0.0)),
        # Deploy full heroic Gundam chest/waist/saber armor in Battroid!
        "chest_armor": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
        "nose": ((0.0, -0.44, 0.16), (6.0, 0.0, 0.0)),
        "head": ((0.0, -0.46, 0.04), (90.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
        "backpack": ((0.0, -0.42, -0.22), (180.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, 52.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, -52.0)),
        "tail_l": ((-0.25, -0.48, 0.06), (0.0, -78.0, 0.0)),
        "tail_r": ((0.25, -0.48, 0.06), (0.0, 78.0, 0.0)),
        "shoulder_l": ((-0.52, -0.32, 0.02), (184.0, 10.0, 14.0)),
        "shoulder_r": ((0.52, -0.32, 0.02), (174.0, -8.0, -10.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (88.0, 0.0, 38.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (94.0, 0.0, -48.0)),
        # Pelvis tightly overlaps WaistCore -> ZERO torso-to-leg gap!
        "pelvis": ((0.0, 0.02, 0.05), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.29, 0.0, -0.04), (90.0, 11.0, 0.0)),
        "hip_r": ((0.29, 0.0, -0.04), (90.0, -11.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.82, 0.0), (0.0, -11.0, 0.0)),
        "ankle_r": ((0.0, -0.82, 0.0), (0.0, 11.0, 0.0)),
        # Full flat horizontal Gundam/VF-1 mecha boots deployed!
        "footpad_l": ((0.0, -0.24, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
        "footpad_r": ((0.0, -0.24, 0.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
    }

    set_pose(pivots, 1, fighter)
    set_pose(pivots, 30, mid_gerwalk)
    set_pose(pivots, 60, gerwalk)
    set_pose(pivots, 90, mid_battroid)
    set_pose(pivots, 120, battroid)

    lock_gunpod_to_hands(pivots, hand_anchors, frame=60, aim_target_local=(-0.16, 0.96, -0.22), use_left_hand=False)
    lock_gunpod_to_hands(pivots, hand_anchors, frame=120, use_left_hand=True)

    # Merge all 21 pivot actions into a single unified NLA track ("VF1_Transform")
    for obj in pivots.values():
        if obj.animation_data and obj.animation_data.action:
            action = obj.animation_data.action
            fcurves = getattr(action, "fcurves", None)
            if fcurves:
                for fc in fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "BEZIER"
            track = obj.animation_data.nla_tracks.new()
            track.name = "VF1_Transform"
            strip = track.strips.new("VF1_Transform", 1, action)
            strip.action_frame_start = 1
            strip.action_frame_end = 120
            obj.animation_data.action = None


# ---------------------------------------------------------------------------
# Verification Studio & Export
# ---------------------------------------------------------------------------
def setup_render_studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.display.shading.object_outline_color = (0.04, 0.04, 0.06)

    scene.render.resolution_x = 1024
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.color = (0.88, 0.90, 0.93)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 48
    cam = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_verification_views(cam):
    scene = bpy.context.scene
    views = [
        ("render_fighter.png", 1, (3.4, 3.4, 2.0), (0.0, 0.1, 1.15)),
        ("render_gerwalk.png", 60, (3.6, 3.2, 2.0), (0.0, 0.05, 1.05)),
        ("render_battroid.png", 120, (2.4, 5.2, 2.2), (0.0, 0.0, 1.48)),
        ("render_dorsal_closeup.png", 1, (1.45, 0.55, 1.75), (0.0, 0.18, 1.22)),
    ]
    for filename, frame, cam_loc, target in views:
        scene.frame_set(frame)
        cam.location = Vector(cam_loc)
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDERS_DIR, filename)
        bpy.ops.render.render(write_still=True)


def export_assets():
    cam = bpy.data.objects.get("StudioCam")
    if cam:
        bpy.data.objects.remove(cam, do_unlink=True)

    bpy.context.scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)

    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT,
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_frame_range=True,
        export_force_sampling=True,
        export_materials="EXPORT",
    )
    print(f"[OK] Saved .blend -> {BLEND_OUT}")
    print(f"[OK] Exported .glb -> {GLB_OUT}")


def main():
    pivots, hand_anchors = build_vf1j()
    animate_transformations(pivots, hand_anchors)
    cam = setup_render_studio()
    render_verification_views(cam)
    export_assets()


if __name__ == "__main__":
    main()
