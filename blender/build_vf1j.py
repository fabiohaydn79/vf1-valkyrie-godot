"""
VF-1J Valkyrie (Hikaru Ichijo) — V2 Detailed Rounded 3D Model & Transformation Rig
- Multi-ring superellipse aerodynamic lofts & smooth shading for rounded anime-aerospace silhouette
- Authentic reverse-joint GERWALK knees matching Macross VF-1 kinematics
- Mathematically hand-locked GU-11 3-barrel rotary gunpod (exact palm/grip alignment in GERWALK & Battroid)
- Unified NLA track ("VF1_Transform") for seamless Godot 4 AnimationPlayer scrubbing & blending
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
GODOT_ASSETS_DIR = os.path.join(PROJECT_DIR, "godot", "assets")
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
os.makedirs(GODOT_ASSETS_DIR, exist_ok=True)
os.makedirs(RENDERS_DIR, exist_ok=True)

GLB_OUT = os.path.join(GODOT_ASSETS_DIR, "vf1j_valkyrie.glb")
BLEND_OUT = os.path.join(SCRIPT_DIR, "vf1j_valkyrie.blend")


# ---------------------------------------------------------------------------
# Scene & Materials
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, rgba, roughness=0.36, metallic=0.08, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = rgba
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def create_materials():
    return {
        "white": make_material("VF1_White", (0.91, 0.92, 0.94, 1.0), roughness=0.32, metallic=0.06),
        "red": make_material("VF1_Red", (0.74, 0.08, 0.11, 1.0), roughness=0.30, metallic=0.10),
        "dark": make_material("VF1_DarkGrey", (0.11, 0.12, 0.15, 1.0), roughness=0.40, metallic=0.50),
        "grey": make_material("VF1_MidGrey", (0.44, 0.47, 0.52, 1.0), roughness=0.38, metallic=0.28),
        "yellow": make_material("VF1_Yellow", (0.94, 0.74, 0.08, 1.0), roughness=0.28, metallic=0.14),
        "visor": make_material(
            "VF1_VisorGreen",
            (0.10, 0.80, 0.38, 1.0),
            roughness=0.10,
            metallic=0.20,
            emission=(0.14, 0.92, 0.44, 1.0),
            emission_strength=1.5,
        ),
        "canopy": make_material("VF1_CanopyGlass", (0.08, 0.15, 0.23, 1.0), roughness=0.06, metallic=0.18),
    }


# ---------------------------------------------------------------------------
# Parametric Rounded Hard-Surface Primitives
# ---------------------------------------------------------------------------
def create_empty(name, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.10
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return obj


def _finalize_mesh(name, bm, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel_width=0.0, smooth=True):
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=3,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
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
    """
    Creates a smooth multi-ring loft along the Y axis.
    Each ring is (y, rx, rz, z_center, superellipse_power).
    power=2.0 -> pure ellipse/circle; power=3.5 -> rounded aerospace armor.
    """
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
        r0 = vert_rings[r]
        r1 = vert_rings[r + 1]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if cap_ends:
        # Cap start
        c0 = bm.verts.new((0.0, rings[0][0], rings[0][3]))
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((c0, vert_rings[0][ni], vert_rings[0][i]))
        # Cap end
        c1 = bm.verts.new((0.0, rings[-1][0], rings[-1][3]))
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((c1, vert_rings[-1][i], vert_rings[-1][ni]))

    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=smooth)


def add_box(name, size, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel=0.016, smooth=True):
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
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=depth,
    )
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=smooth)


def add_sphere(name, radius_xyz, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), u_segs=20, v_segs=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_segs, v_segments=v_segs, radius=1.0)
    rx, ry, rz = radius_xyz
    for v in bm.verts:
        v.co.x *= rx
        v.co.y *= ry
        v.co.z *= rz
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=True)


def add_airfoil_wing(name, side, mat, parent=None, loc=(0, 0, 0)):
    """Creates a swept airfoil-profile VF-1 wing extending along side * +X."""
    bm = bmesh.new()
    s = side
    # Airfoil profile in (y_norm, z_norm) around chord: leading edge -> upper -> trailing -> lower
    profile = [
        (0.50, 0.00),   # leading edge
        (0.28, 0.42),
        (0.00, 0.50),   # max camber
        (-0.28, 0.32),
        (-0.50, 0.00),  # trailing edge
        (-0.20, -0.22),
        (0.20, -0.25),
    ]
    # 3 spanwise stations: root, mid, tip
    stations = [
        (0.00, -0.02, 0.58, 0.068),
        (s * 0.65, -0.20, 0.44, 0.046),
        (s * 1.32, -0.38, 0.28, 0.024),
    ]
    rings = []
    for (x, yc, chord, thick) in stations:
        rv = []
        for (yn, zn) in profile:
            rv.append(bm.verts.new((x, yc + yn * chord, zn * thick)))
        rings.append(rv)

    n = len(profile)
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            if s > 0:
                bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
            else:
                bm.faces.new((rings[r][ni], rings[r][i], rings[r + 1][i], rings[r + 1][ni]))

    # Cap root and tip
    bm.faces.new(rings[0] if s < 0 else list(reversed(rings[0])))
    bm.faces.new(rings[-1] if s > 0 else list(reversed(rings[-1])))

    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.0, smooth=True)


def add_tailfin_mesh(name, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    """Creates a contoured airfoil-section vertical stabilizer fin."""
    bm = bmesh.new()
    profile = [
        (0.50, 0.00),
        (0.10, 0.50),
        (-0.50, 0.00),
        (0.10, -0.50),
    ]
    stations = [
        (0.00, 0.00, 0.46, 0.036),
        (0.32, -0.14, 0.36, 0.028),
        (0.64, -0.30, 0.25, 0.020),
    ]
    rings = []
    for (z, yc, chord, thick) in stations:
        rv = []
        for (yn, xn) in profile:
            rv.append(bm.verts.new((xn * thick, yc + yn * chord, z)))
        rings.append(rv)

    n = len(profile)
    for r in range(len(rings) - 1):
        for i in range(n):
            ni = (i + 1) % n
            bm.faces.new((rings[r][i], rings[r][ni], rings[r + 1][ni], rings[r + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0, smooth=True)


# ---------------------------------------------------------------------------
# VF-1J V2 Detailed Assembly
# ---------------------------------------------------------------------------
def build_vf1j():
    clear_scene()
    mats = create_materials()
    pivots = {}

    # 1. Root
    root = create_empty("VF1_Root")
    pivots["root"] = root

    # 2. Chest / Central Fuselage Core (rounded aerospace torso)
    chest = create_empty("Chest_Core", parent=root)
    pivots["chest"] = chest

    add_loft(
        "Chest_Main",
        rings=[
            (-0.44, 0.34, 0.14, 0.02, 3.4),
            (-0.34, 0.38, 0.16, 0.02, 3.6),
            (0.00, 0.37, 0.165, 0.02, 3.6),
            (0.28, 0.33, 0.155, 0.01, 3.4),
            (0.40, 0.27, 0.135, 0.00, 3.0),
        ],
        mat=mats["white"],
        parent=chest,
        segments=24,
    )
    # Iconic VF-1J chest red/yellow V-collar trim & central dorsal louver
    add_box("Chest_Stripe_Center", (0.18, 0.56, 0.035), mats["red"], parent=chest, loc=(0.0, -0.02, 0.175), bevel=0.008)
    add_box("Chest_Stripe_Collar_L", (0.22, 0.095, 0.045), mats["red"], parent=chest, loc=(-0.17, -0.29, 0.172), rot_deg=(0, 0, -26), bevel=0.008)
    add_box("Chest_Stripe_Collar_R", (0.22, 0.095, 0.045), mats["red"], parent=chest, loc=(0.17, -0.29, 0.172), rot_deg=(0, 0, 26), bevel=0.008)
    add_box("Chest_Trim_Yellow_L", (0.20, 0.055, 0.048), mats["yellow"], parent=chest, loc=(-0.15, -0.22, 0.176), rot_deg=(0, 0, -26), bevel=0.006)
    add_box("Chest_Trim_Yellow_R", (0.20, 0.055, 0.048), mats["yellow"], parent=chest, loc=(0.15, -0.22, 0.176), rot_deg=(0, 0, 26), bevel=0.006)
    add_box("Chest_Vent", (0.13, 0.15, 0.042), mats["dark"], parent=chest, loc=(0.0, 0.08, 0.176), bevel=0.006)

    # Sloped aerodynamic side fuselage chines
    for side, tag in [(-1, "L"), (1, "R")]:
        add_loft(
            f"Chest_SideFairing_{tag}",
            rings=[
                (-0.36, 0.05, 0.09, 0.0, 2.8),
                (-0.10, 0.075, 0.115, 0.0, 3.0),
                (0.22, 0.065, 0.10, 0.0, 2.8),
                (0.32, 0.035, 0.07, 0.0, 2.4),
            ],
            mat=mats["white"],
            parent=chest,
            loc=(side * 0.36, -0.05, -0.01),
            segments=16,
        )
        add_box(f"Chest_SideStripe_{tag}", (0.04, 0.50, 0.045), mats["red"], parent=chest, loc=(side * 0.415, -0.06, 0.03), bevel=0.006)

    # 3. Sleek Ogive Nosecone & Bubble Cockpit Canopy (child of Chest_Core)
    nose = create_empty("Nose_Pivot", parent=chest, loc=(0.0, 0.36, -0.01))
    pivots["nose"] = nose

    # Smooth 7-station ogive nosecone loft
    add_loft(
        "Nose_Fuselage",
        rings=[
            (0.00, 0.255, 0.135, 0.00, 2.8),
            (0.22, 0.230, 0.130, 0.00, 2.6),
            (0.48, 0.190, 0.118, -0.005, 2.3),
            (0.74, 0.145, 0.098, -0.015, 2.1),
            (0.98, 0.098, 0.072, -0.025, 2.0),
            (1.18, 0.052, 0.044, -0.032, 2.0),
            (1.28, 0.034, 0.032, -0.035, 2.0),
        ],
        mat=mats["white"],
        parent=nose,
        segments=24,
    )
    # Dark radome cone + pitot probe
    add_loft(
        "Nose_Radome",
        rings=[
            (1.27, 0.035, 0.033, -0.035, 2.0),
            (1.38, 0.016, 0.016, -0.038, 2.0),
            (1.45, 0.004, 0.004, -0.040, 2.0),
        ],
        mat=mats["dark"],
        parent=nose,
        segments=18,
    )
    # Contoured red nose stripes & U.N. Spacy roundels
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Nose_Stripe_{tag}", (0.026, 0.56, 0.044), mats["red"], parent=nose, loc=(side * 0.205, 0.34, -0.01), rot_deg=(0, 0, side * 11), bevel=0.005)
        add_cylinder(f"Nose_Roundel_{tag}", 0.054, 0.054, 0.018, 20, mats["red"], parent=nose, loc=(side * 0.148, 0.68, -0.015), rot_deg=(0, 90, side * 12))
        add_cylinder(f"Nose_RoundelCenter_{tag}", 0.032, 0.032, 0.021, 16, mats["white"], parent=nose, loc=(side * 0.149, 0.68, -0.015), rot_deg=(0, 90, side * 12))

    # Rounded teardrop cockpit bubble canopy
    add_loft(
        "Cockpit_Canopy",
        rings=[
            (0.02, 0.115, 0.045, 0.115, 2.0),
            (0.16, 0.128, 0.095, 0.135, 2.0),
            (0.34, 0.122, 0.105, 0.140, 2.0),
            (0.54, 0.095, 0.075, 0.120, 2.0),
            (0.70, 0.042, 0.028, 0.092, 2.0),
        ],
        mat=mats["canopy"],
        parent=nose,
        segments=22,
    )
    # Canopy structural arch bow
    add_loft(
        "Cockpit_Bow",
        rings=[
            (0.28, 0.132, 0.108, 0.138, 2.0),
            (0.32, 0.132, 0.108, 0.138, 2.0),
        ],
        mat=mats["dark"],
        parent=nose,
        segments=20,
    )

    # 4. Sculpted VF-1J Head (child of Chest_Core)
    head = create_empty("Head_Pivot", parent=chest, loc=(0.0, -0.20, -0.18))
    pivots["head"] = head

    add_cylinder("Head_Neck", 0.068, 0.078, 0.11, 18, mats["dark"], parent=head, loc=(0.0, 0.0, 0.04))
    # Rounded mecha helmet dome
    add_loft(
        "Head_Helmet",
        rings=[
            (-0.14, 0.115, 0.105, 0.18, 2.6),
            (-0.06, 0.132, 0.122, 0.185, 2.5),
            (0.06, 0.126, 0.118, 0.185, 2.5),
            (0.14, 0.102, 0.098, 0.175, 2.6),
        ],
        mat=mats["white"],
        parent=head,
        segments=20,
    )
    # Red forehead crest & crown sensor
    add_box("Head_Crest", (0.068, 0.21, 0.048), mats["red"], parent=head, loc=(0.0, 0.01, 0.305), bevel=0.012)
    # Curved wrap-around glowing emerald visor
    add_loft(
        "Head_Visor",
        rings=[
            (0.09, 0.118, 0.044, 0.195, 2.4),
            (0.145, 0.096, 0.040, 0.192, 2.2),
        ],
        mat=mats["visor"],
        parent=head,
        segments=18,
    )
    # Sculpted faceplate / chin guard
    add_box("Head_Face", (0.12, 0.05, 0.068), mats["grey"], parent=head, loc=(0.0, 0.128, 0.122), bevel=0.012)
    # Twin VF-1J side head laser cannons with turret drums
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Head_LaserTurret_{tag}", 0.048, 0.044, 0.046, 18, mats["dark"], parent=head, loc=(side * 0.132, -0.01, 0.195), rot_deg=(0, 90, 0))
        add_cylinder(f"Head_LaserBarrel_{tag}", 0.015, 0.010, 0.30, 14, mats["dark"], parent=head, loc=(side * 0.146, -0.055, 0.335), rot_deg=(-18, 0, 0))
        add_cylinder(f"Head_LaserTip_{tag}", 0.014, 0.014, 0.03, 14, mats["grey"], parent=head, loc=(side * 0.146, -0.098, 0.465), rot_deg=(-18, 0, 0))

    # 5. Backpack / Wing Glove / Airfoil Wings / Canted Twin Tail Fins
    backpack = create_empty("Backpack_Pivot", parent=chest, loc=(0.0, -0.42, 0.13))
    pivots["backpack"] = backpack

    add_loft(
        "Backpack_Spine",
        rings=[
            (-0.70, 0.24, 0.062, 0.0, 3.0),
            (-0.40, 0.31, 0.075, 0.0, 3.2),
            (-0.02, 0.34, 0.078, 0.0, 3.2),
        ],
        mat=mats["white"],
        parent=backpack,
        segments=20,
    )
    add_box("Backpack_SpineStripe", (0.13, 0.62, 0.028), mats["red"], parent=backpack, loc=(0.0, -0.35, 0.074), bevel=0.006)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(f"Backpack_Thruster_{tag}", 0.062, 0.044, 0.13, 18, mats["dark"], parent=backpack, loc=(side * 0.16, -0.73, -0.01), rot_deg=(90, 0, 0))

    # Variable-sweep Airfoil Wings
    for side, tag in [(-1, "L"), (1, "R")]:
        w_piv = create_empty(f"Wing_{tag}_Pivot", parent=backpack, loc=(side * 0.29, -0.22, 0.02))
        pivots[f"wing_{tag.lower()}"] = w_piv
        add_airfoil_wing(f"Wing_{tag}_Main", side, mats["white"], parent=w_piv)
        add_box(
            f"Wing_{tag}_Stripe",
            (1.20, 0.072, 0.046),
            mats["red"],
            parent=w_piv,
            loc=(side * 0.64, -0.19, 0.008),
            rot_deg=(0, 0, side * -15.5),
            bevel=0.006,
        )
        add_box(
            f"Wing_{tag}_Tip",
            (0.095, 0.26, 0.028),
            mats["red"],
            parent=w_piv,
            loc=(side * 1.28, -0.37, 0.004),
            bevel=0.005,
        )

    # Canted Twin Vertical Stabilizers (Airfoil section)
    for side, tag in [(-1, "L"), (1, "R")]:
        t_piv = create_empty(f"TailFin_{tag}_Pivot", parent=backpack, loc=(side * 0.24, -0.48, 0.06))
        pivots[f"tail_{tag.lower()}"] = t_piv
        add_tailfin_mesh(f"TailFin_{tag}_Mesh", mats["white"], parent=t_piv)
        add_box(f"TailFin_{tag}_Stripe", (0.036, 0.10, 0.42), mats["red"], parent=t_piv, loc=(0.0, -0.17, 0.29), rot_deg=(-20, 0, 0), bevel=0.005)
        add_box(f"TailFin_{tag}_Cap", (0.028, 0.24, 0.045), mats["red"], parent=t_piv, loc=(0.0, -0.30, 0.62), bevel=0.005)

    # 6. Rounded Arms & Sculpted Hands (with explicit HandGrip anchors!)
    hand_anchors = {}
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = create_empty(f"Shoulder_{tag}_Pivot", parent=chest, loc=(side * 0.42, -0.30, -0.04))
        pivots[f"shoulder_{tag.lower()}"] = sh

        # Rounded shoulder pauldron
        add_loft(
            f"ShoulderArmor_{tag}",
            rings=[
                (-0.13, 0.115, 0.115, 0.0, 3.6),
                (0.00, 0.125, 0.125, 0.0, 3.8),
                (0.13, 0.112, 0.112, 0.0, 3.6),
            ],
            mat=mats["white"],
            parent=sh,
            loc=(side * 0.06, 0.0, 0.0),
            segments=20,
        )
        add_box(f"ShoulderTrim_{tag}", (0.24, 0.055, 0.09), mats["dark"], parent=sh, loc=(side * 0.06, -0.07, 0.04), bevel=0.008)

        # Rounded cylindrical-oval bicep
        add_loft(
            f"UpperArm_{tag}",
            rings=[
                (-0.41, 0.068, 0.068, 0.0, 2.2),
                (-0.24, 0.078, 0.076, 0.0, 2.3),
                (-0.08, 0.072, 0.072, 0.0, 2.2),
            ],
            mat=mats["white"],
            parent=sh,
            loc=(side * 0.06, 0.0, 0.0),
            segments=18,
        )
        add_cylinder(f"ElbowJoint_{tag}", 0.066, 0.066, 0.145, 18, mats["dark"], parent=sh, loc=(side * 0.06, -0.44, 0.0), rot_deg=(0, 90, 0))

        # Elbow Pivot
        el = create_empty(f"Elbow_{tag}_Pivot", parent=sh, loc=(side * 0.06, -0.44, 0.0))
        pivots[f"elbow_{tag.lower()}"] = el

        # Sleek contoured forearm gauntlet
        add_loft(
            f"Forearm_{tag}",
            rings=[
                (-0.42, 0.082, 0.078, 0.0, 2.6),
                (-0.24, 0.092, 0.088, 0.0, 2.7),
                (-0.04, 0.076, 0.074, 0.0, 2.5),
            ],
            mat=mats["white"],
            parent=el,
            segments=20,
        )
        # Rounded red wrist cuff
        add_loft(
            f"ForearmCuff_{tag}",
            rings=[
                (-0.425, 0.088, 0.084, 0.0, 2.6),
                (-0.325, 0.094, 0.089, 0.0, 2.6),
            ],
            mat=mats["red"],
            parent=el,
            segments=20,
        )
        # Swept forearm aero-fin winglet
        add_loft(
            f"ForearmFin_{tag}",
            rings=[
                (-0.32, 0.042, 0.026, 0.0, 2.4),
                (-0.14, 0.048, 0.028, 0.0, 2.4),
                (0.05, 0.018, 0.016, 0.0, 2.0),
            ],
            mat=mats["white"],
            parent=el,
            loc=(side * 0.105, 0.0, 0.0),
            segments=14,
        )
        # Sculpted Hand (palm + curled fingers + thumb)
        add_box(f"HandPalm_{tag}", (0.095, 0.11, 0.088), mats["dark"], parent=el, loc=(0.0, -0.48, 0.0), bevel=0.016)
        add_cylinder(f"HandFingers_{tag}", 0.036, 0.034, 0.092, 14, mats["grey"], parent=el, loc=(0.0, -0.53, -0.022), rot_deg=(0, 90, 0))
        add_cylinder(f"HandThumb_{tag}", 0.022, 0.018, 0.065, 12, mats["grey"], parent=el, loc=(-side * 0.045, -0.50, 0.032), rot_deg=(55, 0, 0))

        # Exact Palm Grip Anchor (where gunpod grip/barrel locks in!)
        grip_anchor = create_empty(f"HandGrip_{tag}", parent=el, loc=(0.0, -0.51, -0.01))
        hand_anchors[tag.lower()] = grip_anchor

    # 7. SwingBar Pelvis & Sculpted Rounded Legs / F-14 Engine Nacelles
    pelvis = create_empty("SwingBar_Pelvis", parent=root, loc=(0.0, -0.42, -0.14))
    pivots["pelvis"] = pelvis

    add_cylinder("SwingBar_Axle", 0.055, 0.055, 0.60, 18, mats["dark"], parent=pelvis, loc=(0.0, 0.0, 0.0), rot_deg=(0, 90, 0))

    for side, tag in [(-1, "L"), (1, "R")]:
        hip = create_empty(f"Hip_{tag}_Pivot", parent=pelvis, loc=(side * 0.29, 0.0, 0.0))
        pivots[f"hip_{tag.lower()}"] = hip

        # Contoured F-14 Air Intake + Thigh
        add_loft(
            f"IntakeThigh_{tag}",
            rings=[
                (-0.48, 0.102, 0.098, 0.0, 3.0),
                (-0.26, 0.118, 0.112, 0.0, 3.4),
                (0.02, 0.128, 0.118, 0.0, 3.8),
            ],
            mat=mats["white"],
            parent=hip,
            segments=22,
        )
        # Recessed dark intake mouth + internal splitter vane
        add_box(f"IntakeMouth_{tag}", (0.19, 0.05, 0.16), mats["dark"], parent=hip, loc=(0.0, 0.025, 0.0), bevel=0.008)
        add_box(f"IntakeVane_{tag}", (0.18, 0.06, 0.018), mats["grey"], parent=hip, loc=(0.0, 0.03, 0.02), bevel=0.003)
        # Mechanical knee drum joint
        add_cylinder(f"KneeDrum_{tag}", 0.084, 0.084, 0.215, 20, mats["dark"], parent=hip, loc=(0.0, -0.50, 0.0), rot_deg=(0, 90, 0))

        # Double-jointed Knee Pivot
        knee = create_empty(f"Knee_{tag}_Pivot", parent=hip, loc=(0.0, -0.50, 0.0))
        pivots[f"knee_{tag.lower()}"] = knee

        # Sleek, rounded aerodynamic lower leg / engine nacelle (matching curved anime shins!)
        add_loft(
            f"LowerLeg_{tag}",
            rings=[
                (-0.86, 0.102, 0.104, 0.0, 2.2),
                (-0.68, 0.122, 0.128, -0.005, 2.4),
                (-0.42, 0.136, 0.146, -0.008, 2.5),
                (-0.18, 0.132, 0.142, -0.005, 2.6),
                (-0.02, 0.112, 0.118, 0.0, 2.8),
            ],
            mat=mats["white"],
            parent=knee,
            segments=24,
        )
        # Contoured red racing stripes on front (-Z -> faces forward in Battroid & GERWALK!) and outer side
        add_loft(
            f"LegStripe_Front_{tag}",
            rings=[
                (-0.80, 0.036, 0.018, -0.112, 2.2),
                (-0.44, 0.044, 0.020, -0.148, 2.2),
                (-0.12, 0.040, 0.018, -0.136, 2.2),
            ],
            mat=mats["red"],
            parent=knee,
            segments=14,
        )
        add_loft(
            f"LegStripe_Side_{tag}",
            rings=[
                (-0.80, 0.018, 0.036, -0.01, 2.2),
                (-0.44, 0.020, 0.042, -0.01, 2.2),
                (-0.10, 0.018, 0.038, -0.01, 2.2),
            ],
            mat=mats["red"],
            parent=knee,
            loc=(side * 0.128, 0.0, 0.0),
            segments=14,
        )
        # Yellow circular ankle vernier pod with dark nozzle ring
        add_cylinder(f"LegVernier_{tag}", 0.052, 0.046, 0.045, 20, mats["yellow"], parent=knee, loc=(side * 0.126, -0.68, -0.015), rot_deg=(0, 90, 0))
        add_cylinder(f"LegVernierRim_{tag}", 0.034, 0.030, 0.050, 16, mats["dark"], parent=knee, loc=(side * 0.128, -0.68, -0.015), rot_deg=(0, 90, 0))
        # Swept outer rear stabilizer fin (red)
        add_loft(
            f"LegFin_{tag}",
            rings=[
                (-0.76, 0.018, 0.072, 0.11, 2.4),
                (-0.56, 0.020, 0.068, 0.105, 2.4),
                (-0.38, 0.014, 0.036, 0.095, 2.0),
            ],
            mat=mats["red"],
            parent=knee,
            loc=(side * 0.125, 0.0, 0.0),
            segments=12,
        )
        # Contoured grey knee armor pad (front = -Z)
        add_sphere(f"KneeGuard_{tag}", (0.088, 0.085, 0.045), mats["grey"], parent=knee, loc=(0.0, -0.05, -0.128))

        # Ankle / Split Vectoring Thruster Foot Pivot
        ankle = create_empty(f"Ankle_{tag}_Pivot", parent=knee, loc=(0.0, -0.88, 0.0))
        pivots[f"ankle_{tag.lower()}"] = ankle

        # Rounded thruster bell / main foot chassis
        add_loft(
            f"Foot_Nozzle_{tag}",
            rings=[
                (-0.28, 0.082, 0.078, 0.0, 2.6),
                (-0.14, 0.098, 0.092, 0.0, 2.8),
                (0.00, 0.102, 0.096, 0.0, 2.8),
            ],
            mat=mats["dark"],
            parent=ankle,
            segments=20,
        )
        # Forward armored toe pad (-Z local -> forward in Battroid & GERWALK)
        add_loft(
            f"Foot_Toe_{tag}",
            rings=[
                (-0.12, 0.088, 0.055, 0.0, 3.0),
                (0.00, 0.082, 0.048, 0.0, 3.0),
                (0.11, 0.068, 0.032, 0.0, 2.6),
            ],
            mat=mats["dark"],
            parent=ankle,
            loc=(0.0, -0.22, -0.10),
            rot_deg=(-24, 0, 0),
            segments=18,
        )
        # Rear heel spur (+Z local -> rear)
        add_box(f"Foot_Heel_{tag}", (0.135, 0.14, 0.068), mats["dark"], parent=ankle, loc=(0.0, -0.22, 0.078), bevel=0.014)

    # 8. Detailed GU-11 55mm Three-Barreled Rotary Gunpod
    # Local origin of Gunpod_GU11_Pivot IS THE PISTOL GRIP CENTER!
    # That makes locking it into HandGrip_R mathematically exact: gun.loc = hand_r_in_root!
    gun = create_empty("Gunpod_GU11_Pivot", parent=root, loc=(0.0, 0.06, -0.34))
    pivots["gunpod"] = gun

    # Pistol grip centered at local (0, 0, 0)
    add_box("Gunpod_Grip", (0.052, 0.085, 0.14), mats["grey"], parent=gun, loc=(0.0, 0.0, 0.0), rot_deg=(14, 0, 0), bevel=0.010)
    # Rounded receiver body sitting above the grip
    add_loft(
        "Gunpod_Receiver",
        rings=[
            (-0.34, 0.068, 0.076, 0.11, 2.8),
            (0.00, 0.074, 0.082, 0.11, 2.8),
            (0.42, 0.070, 0.078, 0.11, 2.6),
            (0.56, 0.058, 0.064, 0.11, 2.2),
        ],
        mat=mats["dark"],
        parent=gun,
        segments=20,
    )
    # Cylindrical barrel shroud
    add_cylinder("Gunpod_Shroud", 0.048, 0.044, 0.36, 20, mats["dark"], parent=gun, loc=(0.0, 0.72, 0.11), rot_deg=(-90, 0, 0))
    # 3 distinct rotary gun barrels
    for angle_deg in (90, 210, 330):
        rad = math.radians(angle_deg)
        bx = math.cos(rad) * 0.022
        bz = math.sin(rad) * 0.022
        add_cylinder(
            f"Gunpod_Barrel_{angle_deg}",
            0.013,
            0.012,
            0.46,
            12,
            mats["grey"],
            parent=gun,
            loc=(bx, 0.88, 0.11 + bz),
            rot_deg=(-90, 0, 0),
        )
    # Muzzle clamp ring
    add_cylinder("Gunpod_MuzzleRing", 0.044, 0.044, 0.065, 20, mats["dark"], parent=gun, loc=(0.0, 1.07, 0.11), rot_deg=(-90, 0, 0))
    # Foregrip / magazine rail (where left hand supports in Battroid)
    add_box("Gunpod_Foregrip", (0.062, 0.24, 0.052), mats["grey"], parent=gun, loc=(0.0, 0.44, 0.03), bevel=0.010)
    # Rear stock
    add_loft(
        "Gunpod_Stock",
        rings=[
            (-0.56, 0.050, 0.055, 0.11, 2.6),
            (-0.34, 0.062, 0.068, 0.11, 2.8),
        ],
        mat=mats["grey"],
        parent=gun,
        segments=18,
    )

    return pivots, hand_anchors


# ---------------------------------------------------------------------------
# Keyframing & Exact Hand-Locked Gunpod Alignment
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
    """
    Evaluates the current frame's world matrices and places Gunpod_GU11_Pivot
    so its pistol grip (local 0,0,0) sits EXACTLY inside HandGrip_R, and its barrel (+Y)
    aims either directly through HandGrip_L (Battroid two-hand grip) or along aim_target_local (GERWALK).
    """
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()

    root = pivots["root"]
    gun = pivots["gunpod"]
    inv_root = root.matrix_world.inverted()

    pos_r = inv_root @ hand_anchors["r"].matrix_world.translation
    if use_left_hand:
        pos_l = inv_root @ hand_anchors["l"].matrix_world.translation
        # Offset slightly so left hand cradles the foregrip (which is +0.03 above grip)
        aim_dir = (pos_l - pos_r).normalized()
    else:
        aim_dir = Vector(aim_target_local).normalized()

    # Build rotation matrix where local +Y = aim_dir, local +Z = world up projected orthogonal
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
        "wing_l": ((-0.29, -0.22, 0.02), (0.0, 0.0, 18.0)),
        "wing_r": ((0.29, -0.22, 0.02), (0.0, 0.0, -18.0)),
        "tail_l": ((-0.24, -0.48, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.24, -0.48, 0.06), (0.0, 18.0, 0.0)),
        # Arms tucked cleanly in ventral bay BETWEEN the twin legs (zero leg clipping!)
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
        # Gunpod slung cleanly under ventral centerline
        "gunpod": ((0.0, -0.02, -0.42), (0.0, 0.0, 0.0)),
    }

    # --- MID-TRANSITION 1: FIGHTER -> GERWALK (Frame 30) ---
    mid_gerwalk = {
        "root": ((0.0, 0.0, 1.34), (0.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.34, -0.18), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.33, 0.0, 0.0), (26.0, 4.0, 0.0)),
        "hip_r": ((0.33, 0.0, 0.0), (26.0, -4.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (34.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (34.0, 0.0, 0.0)),
        "shoulder_l": ((-0.36, -0.20, -0.18), (45.0, 0.0, 10.0)),
        "shoulder_r": ((0.36, -0.20, -0.18), (45.0, 0.0, -10.0)),
    }

    # --- POSE 2: GERWALK (Frame 60) ---
    # Authentic VF-1 reverse-joint GERWALK knees:
    # Thigh angles DOWN & BACK (hip_x = +52 deg), Knee hyperextends FORWARD (knee_x = +66 deg -> shin +28 deg forward),
    # Ankle levels flat (ankle_x = -28 deg). Arms deployed forward holding GU-11 directly in Hand_R!
    gerwalk = {
        "root": ((0.0, 0.0, 1.48), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "nose": ((0.0, 0.36, -0.01), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, 0.13), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.29, -0.22, 0.02), (0.0, 0.0, -4.0)),
        "wing_r": ((0.29, -0.22, 0.02), (0.0, 0.0, 4.0)),
        "tail_l": ((-0.24, -0.48, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.24, -0.48, 0.06), (0.0, 18.0, 0.0)),
        # Arms deployed outward and forward
        "shoulder_l": ((-0.46, 0.02, -0.16), (92.0, 0.0, 12.0)),
        "shoulder_r": ((0.46, 0.02, -0.16), (96.0, 0.0, -12.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (74.0, 0.0, -10.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (78.0, 0.0, 12.0)),
        # Reverse-joint GERWALK legs (exact Macross silhouette!)
        "pelvis": ((0.0, -0.28, -0.20), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.36, 0.0, 0.0), (50.0, 9.0, 0.0)),
        "hip_r": ((0.36, 0.0, 0.0), (50.0, -9.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (68.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (-28.0, -9.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (-28.0, 9.0, 0.0)),
    }

    # --- MID-TRANSITION 2: GERWALK -> BATTROID (Frame 90) ---
    mid_battroid = {
        "root": ((0.0, 0.0, 1.62), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.28), (-45.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, 0.13), (90.0, 0.0, 0.0)),
        "head": ((0.0, -0.44, -0.04), (45.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.14, -0.20), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.32, 0.0, 0.0), (70.0, 10.0, 0.0)),
        "hip_r": ((0.32, 0.0, 0.0), (70.0, -10.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (30.0, 0.0, 0.0)),
    }

    # --- POSE 3: BATTROID (Frame 120) ---
    battroid = {
        "root": ((0.0, 0.0, 1.72), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.02, 0.56), (-90.0, 0.0, 0.0)),
        "nose": ((0.0, -0.22, -0.06), (6.0, 0.0, 0.0)),
        "head": ((0.0, -0.48, 0.02), (90.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.42, -0.10), (180.0, 0.0, 0.0)),
        "wing_l": ((-0.29, -0.22, 0.02), (0.0, 0.0, 50.0)),
        "wing_r": ((0.29, -0.22, 0.02), (0.0, 0.0, -50.0)),
        "tail_l": ((-0.24, -0.48, 0.06), (0.0, -78.0, 0.0)),
        "tail_r": ((0.24, -0.48, 0.06), (0.0, 78.0, 0.0)),
        # Heroic two-hand rifle hold across chest (matching reference image!)
        "shoulder_l": ((-0.46, -0.30, -0.02), (184.0, 10.0, 14.0)),
        "shoulder_r": ((0.46, -0.30, -0.02), (174.0, -8.0, -10.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (88.0, 0.0, 38.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (94.0, 0.0, -48.0)),
        # Heroic A-stance legs
        "pelvis": ((0.0, 0.0, -0.18), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.28, 0.0, 0.0), (90.0, 11.0, 0.0)),
        "hip_r": ((0.28, 0.0, 0.0), (90.0, -11.0, 0.0)),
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

    # Lock GU-11 gunpod mathematically into the hand(s) at GERWALK & Battroid!
    lock_gunpod_to_hands(pivots, hand_anchors, frame=60, aim_target_local=(-0.18, 0.96, -0.22), use_left_hand=False)
    lock_gunpod_to_hands(pivots, hand_anchors, frame=120, use_left_hand=True)

    # Push all 21 pivot actions into a single unified NLA track ("VF1_Transform") for glTF export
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
# Verification Camera, Lighting & Render
# ---------------------------------------------------------------------------
def setup_render_studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.display.shading.object_outline_color = (0.05, 0.05, 0.07)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.color = (0.94, 0.95, 0.97)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 45
    cam = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_verification_views(cam):
    scene = bpy.context.scene
    views = [
        ("render_fighter.png", 1, (3.4, 3.4, 2.1), (0.0, 0.1, 1.15)),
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
