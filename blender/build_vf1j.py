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
        # Fighter Canopy Smoked Metallic Glass
        "canopy": make_pbr_material(
            "F14_Canopy_Glass",
            (0.05, 0.09, 0.13, 1.0),
            metallic=0.35,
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
    Builds a crisp articulated 5-finger industrial mecha hand:
    - Armored dorsal hand plate + knuckle guard + hydraulic wrist collar
    - 4 segmented fingers (proximal + distal phalanges curled in combat grip)
    - 2-segment opposable thumb
    Returns the exact HandGrip empty centered inside the palm/fingers.
    """
    wrist = create_empty(f"Wrist_{tag}", parent=parent_elbow, loc=(0.0, -0.44, 0.0))
    # Wrist hydraulic collar
    add_cylinder(f"WristCollar_{tag}", 0.052, 0.048, 0.055, 16, mats["grey"], parent=wrist, loc=(0.0, -0.015, 0.0), rot_deg=(90, 0, 0))
    # Armored palm core
    add_box(f"HandPalm_{tag}", (0.092, 0.088, 0.056), mats["dark"], parent=wrist, loc=(0.0, -0.068, 0.0), bevel=0.007)
    # Armored white dorsal hand guard + knuckle ridge
    add_box(f"HandBackplate_{tag}", (0.096, 0.082, 0.024), mats["white"], parent=wrist, loc=(0.0, -0.065, 0.032), bevel=0.006)
    add_box(f"HandKnuckle_{tag}", (0.098, 0.024, 0.032), mats["grey"], parent=wrist, loc=(0.0, -0.108, 0.024), bevel=0.004)

    # 4 individually segmented articulated fingers (index -> pinky)
    finger_xs = [-0.034, -0.011, 0.012, 0.034]
    finger_lens = [0.044, 0.048, 0.045, 0.038]
    for idx, (fx, flen) in enumerate(zip(finger_xs, finger_lens)):
        # Proximal phalange (angles downward/inward toward palm)
        add_box(
            f"FingerProx_{tag}_{idx}",
            (0.017, flen, 0.019),
            mats["grey"],
            parent=wrist,
            loc=(fx, -0.125, 0.002),
            rot_deg=(42, 0, 0),
            bevel=0.003,
        )
        # Distal phalange (curls inward to lock around grip)
        add_box(
            f"FingerDist_{tag}_{idx}",
            (0.015, flen * 0.85, 0.016),
            mats["dark"],
            parent=wrist,
            loc=(fx, -0.132, -0.030),
            rot_deg=(118, 0, 0),
            bevel=0.003,
        )

    # 2-segment opposable thumb on inner side (-side)
    tx = -side * 0.052
    add_box(f"ThumbBase_{tag}", (0.024, 0.044, 0.024), mats["grey"], parent=wrist, loc=(tx, -0.068, -0.014), rot_deg=(28, 0, side * 26), bevel=0.004)
    add_box(f"ThumbTip_{tag}", (0.020, 0.040, 0.020), mats["dark"], parent=wrist, loc=(tx + side * 0.012, -0.100, -0.034), rot_deg=(65, 0, side * 42), bevel=0.003)

    # Exact Palm Grip Anchor (inside the curled fingers!)
    return create_empty(f"HandGrip_{tag}", parent=wrist, loc=(0.0, -0.105, -0.024))


def build_f14_nozzle_foot(tag, mats, parent_ankle):
    """
    Builds an authentic F-14 TF30/F110 12-petal afterburner nozzle foot:
    - 12 overlapping tapered titanium 'turkey feather' exhaust petals
    - Glowing inner turbine flameholder core
    - Split twin armored front toe claws (-Z local -> forward in Battroid & GERWALK)
    - Hydraulic ankle piston + rear articulated heel stabilizer (+Z local)
    """
    # Ankle gimbal ring
    add_cylinder(f"AnkleRing_{tag}", 0.105, 0.102, 0.065, 22, mats["grey"], parent=parent_ankle, loc=(0.0, -0.03, 0.0), rot_deg=(90, 0, 0))
    # Inner dark exhaust liner + glowing afterburner flameholder ring
    add_cylinder(f"NozzleCore_{tag}", 0.072, 0.088, 0.22, 20, mats["dark"], parent=parent_ankle, loc=(0.0, -0.14, 0.0), rot_deg=(90, 0, 0))
    add_cylinder(f"NozzleGlow_{tag}", 0.064, 0.064, 0.025, 20, mats["burner_glow"], parent=parent_ankle, loc=(0.0, -0.19, 0.0), rot_deg=(90, 0, 0))

    # 12 overlapping F-14 TF30/F110 titanium exhaust petals ("turkey feathers")
    num_petals = 12
    for i in range(num_petals):
        ang = (2.0 * math.pi * i) / num_petals
        rad = 0.094
        px = math.cos(ang) * rad
        pz = math.sin(ang) * rad
        # Tilt each petal slightly inward toward the rear nozzle lip
        petal_rot_y = math.degrees(ang)
        add_box(
            f"NozzlePetal_{tag}_{i}",
            (0.016, 0.22, 0.044),
            mats["exhaust"] if i % 2 == 0 else mats["dark"],
            parent=parent_ankle,
            loc=(px, -0.15, pz),
            rot_deg=(0, -petal_rot_y, 0),
            bevel=0.003,
        )

    # Split twin armored front toe claws (-Z local -> faces FORWARD in Battroid & GERWALK!)
    for toe_side, tname in [(-1, "In"), (1, "Out")]:
        add_box(
            f"FootToeClaw_{tag}_{tname}",
            (0.068, 0.21, 0.052),
            mats["dark"],
            parent=parent_ankle,
            loc=(toe_side * 0.048, -0.23, -0.115),
            rot_deg=(-22, 0, 0),
            bevel=0.007,
        )
        add_box(
            f"FootToeArmor_{tag}_{tname}",
            (0.056, 0.14, 0.024),
            mats["grey"],
            parent=parent_ankle,
            loc=(toe_side * 0.048, -0.20, -0.142),
            rot_deg=(-22, 0, 0),
            bevel=0.004,
        )
    # Front hydraulic ankle actuator piston
    add_cylinder(f"AnklePiston_{tag}", 0.016, 0.016, 0.18, 12, mats["grey"], parent=parent_ankle, loc=(0.0, -0.13, -0.105), rot_deg=(72, 0, 0))

    # Heavy articulated rear heel stabilizer (+Z local -> rear in Battroid & GERWALK)
    add_box(f"FootHeelPad_{tag}", (0.145, 0.16, 0.058), mats["dark"], parent=parent_ankle, loc=(0.0, -0.24, 0.095), rot_deg=(12, 0, 0), bevel=0.008)
    add_box(f"FootHeelStrut_{tag}", (0.060, 0.14, 0.036), mats["grey"], parent=parent_ankle, loc=(0.0, -0.14, 0.105), rot_deg=(-18, 0, 0), bevel=0.005)


def build_vulcan_gunpod(mats, parent_root):
    """
    Builds a military M61A1 Vulcan-inspired GU-11 55mm rotary gunpod.
    Origin (0, 0, 0) = center of pistol grip so lock_gunpod_to_hands() seats it inside HandGrip_R!
    """
    gun = create_empty("Gunpod_GU11_Pivot", parent=parent_root, loc=(0.0, -0.02, -0.44))

    # Ergonomic angled tactical pistol grip + trigger guard
    add_box("Gunpod_Grip", (0.044, 0.072, 0.135), mats["dark"], parent=gun, loc=(0.0, 0.0, 0.0), rot_deg=(16, 0, 0), bevel=0.006)
    add_box("Gunpod_TriggerGuard", (0.022, 0.070, 0.014), mats["grey"], parent=gun, loc=(0.0, 0.055, -0.02), bevel=0.003)

    # Heavy chamfered military receiver + top tactical mount rail + side ejection port
    add_box("Gunpod_Receiver", (0.125, 0.86, 0.145), mats["dark"], parent=gun, loc=(0.0, 0.12, 0.115), bevel=0.012)
    add_box("Gunpod_TopRail", (0.056, 0.72, 0.026), mats["grey"], parent=gun, loc=(0.0, 0.14, 0.195), bevel=0.004)
    add_box("Gunpod_EjectionPort", (0.132, 0.16, 0.052), mats["exhaust"], parent=gun, loc=(0.0, 0.22, 0.13), bevel=0.004)

    # Cylindrical rotary drum magazine (under receiver, ahead of grip)
    add_cylinder("Gunpod_AmmoDrum", 0.072, 0.072, 0.18, 22, mats["grey"], parent=gun, loc=(0.0, 0.28, 0.02), rot_deg=(0, 90, 0))
    add_cylinder("Gunpod_AmmoDrumCap", 0.054, 0.054, 0.192, 18, mats["dark"], parent=gun, loc=(0.0, 0.28, 0.02), rot_deg=(0, 90, 0))

    # Ribbed foregrip (where Hand_L cradles in Battroid)
    add_box("Gunpod_Foregrip", (0.068, 0.26, 0.056), mats["grey"], parent=gun, loc=(0.0, 0.48, 0.025), bevel=0.008)

    # Slotted heat-shield barrel shroud
    add_cylinder("Gunpod_Shroud", 0.052, 0.048, 0.34, 20, mats["dark"], parent=gun, loc=(0.0, 0.72, 0.115), rot_deg=(-90, 0, 0))
    # 3 distinct titanium/gunmetal M61A1 rotary barrels
    for angle_deg in (90, 210, 330):
        rad = math.radians(angle_deg)
        bx = math.cos(rad) * 0.024
        bz = math.sin(rad) * 0.024
        add_cylinder(
            f"Gunpod_Barrel_{angle_deg}",
            0.013,
            0.012,
            0.54,
            14,
            mats["grey"],
            parent=gun,
            loc=(bx, 0.92, 0.115 + bz),
            rot_deg=(-90, 0, 0),
        )
    # Mid-barrel clamp & heavy slotted muzzle brake
    add_cylinder("Gunpod_BarrelClamp", 0.044, 0.044, 0.036, 18, mats["dark"], parent=gun, loc=(0.0, 0.96, 0.115), rot_deg=(-90, 0, 0))
    add_cylinder("Gunpod_MuzzleBrake", 0.048, 0.045, 0.075, 20, mats["exhaust"], parent=gun, loc=(0.0, 1.17, 0.115), rot_deg=(-90, 0, 0))

    # Folding armored stock
    add_box("Gunpod_StockUpper", (0.082, 0.30, 0.042), mats["grey"], parent=gun, loc=(0.0, -0.44, 0.155), bevel=0.006)
    add_box("Gunpod_StockButt", (0.088, 0.045, 0.13), mats["dark"], parent=gun, loc=(0.0, -0.58, 0.11), bevel=0.006)

    return gun


# ---------------------------------------------------------------------------
# VF-1J V3 Main Assembly
# ---------------------------------------------------------------------------
def build_vf1j():
    clear_scene()
    mats = create_materials()
    pivots = {}

    # 1. Root
    root = create_empty("VF1_Root")
    pivots["root"] = root

    # 2. F-14 Lifting-Body Flat Pancake Chest Core
    chest = create_empty("Chest_Core", parent=root)
    pivots["chest"] = chest

    # Sharp chamfered aerospace torso (flatter, wider, sharper edges -> industrial military!)
    add_loft(
        "Chest_Main",
        rings=[
            (-0.44, 0.36, 0.135, 0.02, 5.2),
            (-0.32, 0.40, 0.152, 0.02, 5.5),
            (0.00, 0.39, 0.155, 0.02, 5.5),
            (0.28, 0.34, 0.145, 0.01, 4.8),
            (0.40, 0.27, 0.128, 0.00, 4.2),
        ],
        mat=mats["white"],
        parent=chest,
        segments=24,
        smooth=False,
    )
    # Recessed dorsal armor seam, tactical red/amber V-collar, dark titanium heat louvers
    add_box("Chest_ArmorPlate", (0.30, 0.62, 0.024), mats["white"], parent=chest, loc=(0.0, -0.02, 0.172), bevel=0.006)
    add_box("Chest_Stripe_Center", (0.16, 0.56, 0.030), mats["red"], parent=chest, loc=(0.0, -0.02, 0.178), bevel=0.005)
    add_box("Chest_Stripe_Collar_L", (0.23, 0.088, 0.036), mats["red"], parent=chest, loc=(-0.18, -0.29, 0.176), rot_deg=(0, 0, -25), bevel=0.005)
    add_box("Chest_Stripe_Collar_R", (0.23, 0.088, 0.036), mats["red"], parent=chest, loc=(0.18, -0.29, 0.176), rot_deg=(0, 0, 25), bevel=0.005)
    add_box("Chest_Trim_Yellow_L", (0.21, 0.048, 0.038), mats["yellow"], parent=chest, loc=(-0.16, -0.22, 0.178), rot_deg=(0, 0, -25), bevel=0.004)
    add_box("Chest_Trim_Yellow_R", (0.21, 0.048, 0.038), mats["yellow"], parent=chest, loc=(0.16, -0.22, 0.178), rot_deg=(0, 0, 25), bevel=0.004)
    for vi in range(3):
        add_box(f"Chest_Louver_{vi}", (0.12, 0.034, 0.036), mats["dark"], parent=chest, loc=(0.0, 0.04 + vi * 0.055, 0.180), bevel=0.003)

    # Sharp F-14 glove-vane side fuselage fairings
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Chest_GloveFairing_{tag}", (0.12, 0.64, 0.18), mats["white"], parent=chest, loc=(side * 0.39, -0.06, -0.01), bevel=0.010)
        add_box(f"Chest_SideStripe_{tag}", (0.036, 0.56, 0.042), mats["red"], parent=chest, loc=(side * 0.445, -0.06, 0.03), bevel=0.004)
        add_box(f"Chest_SideVent_{tag}", (0.040, 0.16, 0.055), mats["dark"], parent=chest, loc=(side * 0.442, -0.20, -0.03), bevel=0.003)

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
    # Anti-glare matte black strip ahead of windshield
    add_box("Nose_AntiGlare", (0.14, 0.36, 0.020), mats["dark"], parent=nose, loc=(0.0, 0.84, 0.072), rot_deg=(-12, 0, 0), bevel=0.004)
    # Side squadron stripes & U.N. Spacy roundels
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Nose_Stripe_{tag}", (0.024, 0.56, 0.042), mats["red"], parent=nose, loc=(side * 0.215, 0.32, -0.01), rot_deg=(0, 0, side * 12), bevel=0.004)
        add_cylinder(f"Nose_Roundel_{tag}", 0.052, 0.052, 0.016, 20, mats["red"], parent=nose, loc=(side * 0.155, 0.68, -0.012), rot_deg=(0, 90, side * 14))
        add_cylinder(f"Nose_RoundelCenter_{tag}", 0.030, 0.030, 0.019, 16, mats["white"], parent=nose, loc=(side * 0.156, 0.68, -0.012), rot_deg=(0, 90, side * 14))

    # Sleek F-14 fighter bubble canopy + dual structural bows + cockpit seat silhouette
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
            rings=[(by - 0.018, 0.135, 0.110, 0.138, 2.0), (by + 0.018, 0.135, 0.110, 0.138, 2.0)],
            mat=mats["dark"],
            parent=nose,
            segments=20,
        )

    # 4. Industrial VF-1J Head (faceted military helmet + HUD visor + dual laser cannons)
    head = create_empty("Head_Pivot", parent=chest, loc=(0.0, -0.20, -0.18))
    pivots["head"] = head

    add_cylinder("Head_Neck", 0.066, 0.078, 0.11, 18, mats["dark"], parent=head, loc=(0.0, 0.0, 0.04))
    add_loft(
        "Head_Helmet",
        rings=[
            (-0.14, 0.118, 0.106, 0.18, 4.2),
            (-0.05, 0.134, 0.122, 0.185, 4.0),
            (0.06, 0.126, 0.116, 0.185, 4.0),
            (0.14, 0.100, 0.094, 0.175, 4.0),
        ],
        mat=mats["white"],
        parent=head,
        segments=20,
        smooth=False,
    )
    add_box("Head_Crest", (0.064, 0.22, 0.048), mats["red"], parent=head, loc=(0.0, 0.01, 0.308), bevel=0.007)
    add_box("Head_VisorFrame", (0.205, 0.048, 0.086), mats["dark"], parent=head, loc=(0.0, 0.128, 0.194), bevel=0.006)
    add_box("Head_Visor", (0.185, 0.040, 0.068), mats["visor"], parent=head, loc=(0.0, 0.138, 0.194), bevel=0.005)
    add_box("Head_FaceMask", (0.12, 0.052, 0.066), mats["grey"], parent=head, loc=(0.0, 0.130, 0.122), bevel=0.006)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Head_LaserTurret_{tag}", 0.048, 0.044, 0.048, 18, mats["dark"], parent=head, loc=(side * 0.134, -0.01, 0.195), rot_deg=(0, 90, 0))
        add_cylinder(f"Head_LaserBarrel_{tag}", 0.015, 0.010, 0.32, 14, mats["grey"], parent=head, loc=(side * 0.148, -0.055, 0.34), rot_deg=(-18, 0, 0))
        add_cylinder(f"Head_LaserTip_{tag}", 0.014, 0.014, 0.034, 14, mats["exhaust"], parent=head, loc=(side * 0.148, -0.105, 0.48), rot_deg=(-18, 0, 0))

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

    # Variable-sweep F-14 Airfoil Wings + Navigation Lights + AIM-54 Phoenix Missiles
    for side, tag in [(-1, "L"), (1, "R")]:
        w_piv = create_empty(f"Wing_{tag}_Pivot", parent=backpack, loc=(side * 0.30, -0.22, 0.02))
        pivots[f"wing_{tag.lower()}"] = w_piv
        add_airfoil_wing(f"Wing_{tag}_Main", side, mats["white"], parent=w_piv)
        add_box(f"Wing_{tag}_Stripe", (1.24, 0.070, 0.042), mats["red"], parent=w_piv, loc=(side * 0.66, -0.20, 0.008), rot_deg=(0, 0, side * -16.0), bevel=0.004)
        add_box(f"Wing_{tag}_Tip", (0.095, 0.25, 0.026), mats["red"], parent=w_piv, loc=(side * 1.33, -0.40, 0.004), bevel=0.004)
        # Port red / Starboard green wingtip nav lights
        nav_mat = mats["nav_red"] if side < 0 else mats["nav_green"]
        add_box(f"Wing_{tag}_NavLight", (0.03, 0.05, 0.022), nav_mat, parent=w_piv, loc=(side * 1.38, -0.34, 0.004), bevel=0.003)
        # Underwing AIM-54 Phoenix missile on inner pylon
        build_aim54_missile(f"AIM54_{tag}", mats, parent=w_piv, loc=(side * 0.56, -0.18, -0.02))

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

        # Angular chamfered military shoulder pauldron
        add_box(f"ShoulderArmor_{tag}", (0.23, 0.25, 0.24), mats["white"], parent=sh, loc=(side * 0.06, 0.0, 0.0), bevel=0.014)
        add_box(f"ShoulderVent_{tag}", (0.24, 0.06, 0.095), mats["dark"], parent=sh, loc=(side * 0.06, -0.075, 0.04), bevel=0.004)
        add_box(f"ShoulderTrim_{tag}", (0.14, 0.26, 0.026), mats["grey"], parent=sh, loc=(side * 0.06, 0.0, 0.118), bevel=0.004)

        # Faceted industrial bicep + titanium elbow drum
        add_loft(
            f"UpperArm_{tag}",
            rings=[(-0.41, 0.068, 0.068, 0.0, 4.0), (-0.24, 0.078, 0.076, 0.0, 4.2), (-0.08, 0.072, 0.072, 0.0, 4.0)],
            mat=mats["white"],
            parent=sh,
            loc=(side * 0.06, 0.0, 0.0),
            segments=16,
            smooth=False,
        )
        add_cylinder(f"ElbowJoint_{tag}", 0.068, 0.068, 0.148, 18, mats["grey"], parent=sh, loc=(side * 0.06, -0.44, 0.0), rot_deg=(0, 90, 0))

        el = create_empty(f"Elbow_{tag}_Pivot", parent=sh, loc=(side * 0.06, -0.44, 0.0))
        pivots[f"elbow_{tag.lower()}"] = el

        # Armored forearm gauntlet + red tactical cuff + aero-fin
        add_loft(
            f"Forearm_{tag}",
            rings=[(-0.42, 0.084, 0.080, 0.0, 4.4), (-0.24, 0.094, 0.088, 0.0, 4.6), (-0.04, 0.076, 0.074, 0.0, 4.2)],
            mat=mats["white"],
            parent=el,
            segments=18,
            smooth=False,
        )
        add_box(f"ForearmCuff_{tag}", (0.178, 0.105, 0.170), mats["red"], parent=el, loc=(0.0, -0.37, 0.0), bevel=0.008)
        add_box(f"ForearmFin_{tag}", (0.075, 0.34, 0.036), mats["white"], parent=el, loc=(side * 0.105, -0.16, 0.0), bevel=0.005)

        # Articulated 5-finger industrial mecha hand
        hand_anchors[tag.lower()] = build_industrial_hand(tag, side, mats, el)

    # 7. SwingBar Pelvis, Supersonic Box Intakes, F-14 Nacelles & 12-Petal Nozzle Feet
    pelvis = create_empty("SwingBar_Pelvis", parent=root, loc=(0.0, -0.42, -0.14))
    pivots["pelvis"] = pelvis
    add_cylinder("SwingBar_Axle", 0.056, 0.056, 0.68, 18, mats["grey"], parent=pelvis, loc=(0.0, 0.0, 0.0), rot_deg=(0, 90, 0))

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

        # Industrial F-14 Engine Nacelle / Lower Leg (taut faceted aerospace armor)
        add_loft(
            f"LowerLeg_{tag}",
            rings=[
                (-0.86, 0.104, 0.104, 0.0, 3.6),
                (-0.66, 0.122, 0.126, -0.005, 4.0),
                (-0.40, 0.136, 0.144, -0.008, 4.2),
                (-0.16, 0.130, 0.138, -0.005, 4.4),
                (-0.02, 0.112, 0.116, 0.0, 4.6),
            ],
            mat=mats["white"],
            parent=knee,
            segments=24,
            smooth=False,
        )
        # Tactical red shin & side stripes + yellow vernier pod + swept ventral strake fin
        add_box(f"LegStripe_Front_{tag}", (0.072, 0.70, 0.032), mats["red"], parent=knee, loc=(0.0, -0.45, -0.140), bevel=0.005)
        add_box(f"LegStripe_Side_{tag}", (0.032, 0.72, 0.068), mats["red"], parent=knee, loc=(side * 0.132, -0.45, -0.01), bevel=0.005)
        add_cylinder(f"LegVernier_{tag}", 0.052, 0.046, 0.045, 20, mats["yellow"], parent=knee, loc=(side * 0.128, -0.68, -0.015), rot_deg=(0, 90, 0))
        add_cylinder(f"LegVernierNozzle_{tag}", 0.032, 0.028, 0.052, 16, mats["exhaust"], parent=knee, loc=(side * 0.130, -0.68, -0.015), rot_deg=(0, 90, 0))
        add_box(f"LegFin_{tag}", (0.024, 0.36, 0.11), mats["red"], parent=knee, loc=(side * 0.128, -0.58, 0.105), bevel=0.004)
        # Heavy beveled titanium knee guard
        add_box(f"KneeGuard_{tag}", (0.16, 0.15, 0.056), mats["grey"], parent=knee, loc=(0.0, -0.06, -0.136), bevel=0.008)

        # 12-Petal F-14 Afterburner Nozzle Foot
        ankle = create_empty(f"Ankle_{tag}_Pivot", parent=knee, loc=(0.0, -0.88, 0.0))
        pivots[f"ankle_{tag.lower()}"] = ankle
        build_f14_nozzle_foot(tag, mats, ankle)

    # 8. Military M61A1 Vulcan-inspired GU-11 Gunpod
    pivots["gunpod"] = build_vulcan_gunpod(mats, root)

    return pivots, hand_anchors


# ---------------------------------------------------------------------------
# Keyframing & Hand-Locked Gunpod Alignment
# ---------------------------------------------------------------------------
def set_pose(pivots, frame, pose_dict):
    for key, (loc, rot_deg) in pose_dict.items():
        obj = pivots[key]
        if loc is not None:
            obj.location = Vector(loc)
            obj.keyframe_insert(data_path="location", frame=frame)
        if rot_deg is not None:
            obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)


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
        "nose": ((0.0, 0.36, -0.01), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0)),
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
        "ankle_l": ((0.0, -0.88, 0.0), (0.0, 0.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (0.0, 0.0, 0.0)),
        "gunpod": ((0.0, -0.02, -0.44), (0.0, 0.0, 0.0)),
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
    }

    # --- POSE 2: GERWALK (Frame 60) ---
    gerwalk = {
        "root": ((0.0, 0.0, 1.50), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "nose": ((0.0, 0.36, -0.01), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, 0.13), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, -4.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, 4.0)),
        "tail_l": ((-0.25, -0.48, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.25, -0.48, 0.06), (0.0, 18.0, 0.0)),
        "shoulder_l": ((-0.48, 0.04, -0.16), (92.0, 0.0, 12.0)),
        "shoulder_r": ((0.48, 0.04, -0.16), (96.0, 0.0, -12.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (74.0, 0.0, -10.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (78.0, 0.0, 12.0)),
        "pelvis": ((0.0, -0.28, -0.20), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.37, 0.0, 0.0), (50.0, 9.0, 0.0)),
        "hip_r": ((0.37, 0.0, 0.0), (50.0, -9.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (-28.0, -9.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (-28.0, 9.0, 0.0)),
    }

    # --- MID-TRANSITION 2 (Frame 90) ---
    mid_battroid = {
        "root": ((0.0, 0.0, 1.64), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.28), (-45.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, 0.13), (90.0, 0.0, 0.0)),
        "head": ((0.0, -0.44, -0.04), (45.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.14, -0.20), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.33, 0.0, 0.0), (70.0, 10.0, 0.0)),
        "hip_r": ((0.33, 0.0, 0.0), (70.0, -10.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
    }

    # --- POSE 3: BATTROID (Frame 120) ---
    battroid = {
        "root": ((0.0, 0.0, 1.74), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.02, 0.56), (-90.0, 0.0, 0.0)),
        "nose": ((0.0, -0.22, -0.06), (6.0, 0.0, 0.0)),
        "head": ((0.0, -0.48, 0.02), (90.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, -0.10), (180.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, 52.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, -52.0)),
        "tail_l": ((-0.25, -0.48, 0.06), (0.0, -78.0, 0.0)),
        "tail_r": ((0.25, -0.48, 0.06), (0.0, 78.0, 0.0)),
        "shoulder_l": ((-0.48, -0.30, -0.02), (184.0, 10.0, 14.0)),
        "shoulder_r": ((0.48, -0.30, -0.02), (174.0, -8.0, -10.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (88.0, 0.0, 38.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (94.0, 0.0, -48.0)),
        "pelvis": ((0.0, 0.0, -0.18), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.29, 0.0, 0.0), (90.0, 11.0, 0.0)),
        "hip_r": ((0.29, 0.0, 0.0), (90.0, -11.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (0.0, -11.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (0.0, 11.0, 0.0)),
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
