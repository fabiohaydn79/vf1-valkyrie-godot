"""
VF-1J Valkyrie (Hikaru Ichijo) — Procedural 3D Model & Mechanical Transformation Rig
Builds Fighter, GERWALK, and Battroid modes with authentic rigid-body kinematics,
exports a game-ready GLB for Godot 4, saves the .blend file, and renders verification views.
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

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
# Scene Reset & Materials
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, rgba, roughness=0.38, metallic=0.08, emission=None, emission_strength=0.0):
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
        "white": make_material("VF1_White", (0.90, 0.91, 0.93, 1.0), roughness=0.35, metallic=0.05),
        "red": make_material("VF1_Red", (0.72, 0.08, 0.10, 1.0), roughness=0.32, metallic=0.10),
        "dark": make_material("VF1_DarkGrey", (0.11, 0.12, 0.14, 1.0), roughness=0.42, metallic=0.45),
        "grey": make_material("VF1_MidGrey", (0.42, 0.45, 0.50, 1.0), roughness=0.40, metallic=0.25),
        "yellow": make_material("VF1_Yellow", (0.92, 0.72, 0.08, 1.0), roughness=0.30, metallic=0.12),
        "visor": make_material(
            "VF1_VisorGreen",
            (0.10, 0.78, 0.36, 1.0),
            roughness=0.12,
            metallic=0.20,
            emission=(0.15, 0.90, 0.42, 1.0),
            emission_strength=1.4,
        ),
        "canopy": make_material("VF1_CanopyGlass", (0.09, 0.15, 0.22, 1.0), roughness=0.08, metallic=0.15),
    }


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
def create_empty(name, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.12
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return obj


def _finalize_mesh(name, bm, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel_width=0.0):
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
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    return obj


def add_box(name, size, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0), bevel=0.012):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=bevel)


def add_tapered_box(
    name,
    front_size,
    back_size,
    length,
    mat,
    parent=None,
    loc=(0, 0, 0),
    rot_deg=(0, 0, 0),
    z_offset_front=0.0,
    bevel=0.012,
):
    """Creates a tapered prism along the Y axis (-length/2 to +length/2)."""
    bm = bmesh.new()
    fx, fz = front_size[0] * 0.5, front_size[1] * 0.5
    bx, bz = back_size[0] * 0.5, back_size[1] * 0.5
    hy = length * 0.5

    # Back face (y = -hy)
    v0 = bm.verts.new((-bx, -hy, -bz))
    v1 = bm.verts.new((bx, -hy, -bz))
    v2 = bm.verts.new((bx, -hy, bz))
    v3 = bm.verts.new((-bx, -hy, bz))
    # Front face (y = +hy)
    v4 = bm.verts.new((-fx, hy, -fz + z_offset_front))
    v5 = bm.verts.new((fx, hy, -fz + z_offset_front))
    v6 = bm.verts.new((fx, hy, fz + z_offset_front))
    v7 = bm.verts.new((-fx, hy, fz + z_offset_front))

    bm.faces.new((v0, v3, v2, v1))
    bm.faces.new((v4, v5, v6, v7))
    bm.faces.new((v0, v1, v5, v4))
    bm.faces.new((v2, v3, v7, v6))
    bm.faces.new((v1, v2, v6, v5))
    bm.faces.new((v3, v0, v4, v7))

    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=bevel)


def add_cylinder(name, r1, r2, depth, segments, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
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
    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.0)


def add_wing_mesh(name, side, mat, parent=None, loc=(0, 0, 0)):
    """Creates an asymmetric swept VF-1 wing extending along side * +X."""
    bm = bmesh.new()
    s = side  # +1 for right, -1 for left
    # Root chord (x=0): y from -0.30 to +0.26, thickness 0.055
    # Tip chord (x=s*1.28): y from -0.52 to -0.22, thickness 0.024
    pts_top = [
        (0.0, 0.26, 0.028),
        (0.0, -0.30, 0.024),
        (s * 1.28, -0.52, 0.012),
        (s * 1.28, -0.22, 0.014),
    ]
    pts_bot = [
        (0.0, 0.26, -0.028),
        (0.0, -0.30, -0.024),
        (s * 1.28, -0.52, -0.012),
        (s * 1.28, -0.22, -0.014),
    ]
    vt = [bm.verts.new(p) for p in pts_top]
    vb = [bm.verts.new(p) for p in pts_bot]

    bm.faces.new(vt)
    bm.faces.new(list(reversed(vb)))
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((vt[i], vb[i], vb[ni], vt[ni]))

    return _finalize_mesh(name, bm, mat, parent, loc, (0, 0, 0), bevel_width=0.006)


def add_tailfin_mesh(name, mat, parent=None, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    """Creates a swept vertical stabilizer fin (local +Z up, +Y forward)."""
    bm = bmesh.new()
    pts_r = [
        (0.016, 0.22, 0.0),
        (0.016, -0.24, 0.0),
        (0.010, -0.44, 0.62),
        (0.010, -0.18, 0.62),
    ]
    pts_l = [(-x, y, z) for (x, y, z) in pts_r]
    vr = [bm.verts.new(p) for p in pts_r]
    vl = [bm.verts.new(p) for p in pts_l]

    bm.faces.new(vr)
    bm.faces.new(list(reversed(vl)))
    for i in range(4):
        ni = (i + 1) % 4
        bm.faces.new((vr[i], vl[i], vl[ni], vr[ni]))

    return _finalize_mesh(name, bm, mat, parent, loc, rot_deg, bevel_width=0.005)


# ---------------------------------------------------------------------------
# VF-1J Assembly Builders
# ---------------------------------------------------------------------------
def build_vf1j():
    clear_scene()
    mats = create_materials()

    pivots = {}

    # 1. Root
    root = create_empty("VF1_Root")
    pivots["root"] = root

    # 2. Chest / Central Fuselage Core
    chest = create_empty("Chest_Core", parent=root)
    pivots["chest"] = chest

    # Main upper torso / dorsal chest block (white)
    add_tapered_box(
        "Chest_Main",
        front_size=(0.62, 0.28),
        back_size=(0.74, 0.30),
        length=0.82,
        mat=mats["white"],
        parent=chest,
        loc=(0.0, -0.04, 0.02),
        bevel=0.018,
    )
    # Iconic VF-1J red V-stripe / chest accent on dorsal face (+Z -> Front in Battroid)
    add_box("Chest_Stripe_Center", (0.20, 0.64, 0.04), mats["red"], parent=chest, loc=(0.0, -0.02, 0.165), bevel=0.006)
    add_box("Chest_Stripe_Collar_L", (0.22, 0.10, 0.05), mats["red"], parent=chest, loc=(-0.18, -0.32, 0.165), rot_deg=(0, 0, -28), bevel=0.005)
    add_box("Chest_Stripe_Collar_R", (0.22, 0.10, 0.05), mats["red"], parent=chest, loc=(0.18, -0.32, 0.165), rot_deg=(0, 0, 28), bevel=0.005)
    add_box("Chest_Trim_Yellow_L", (0.20, 0.06, 0.055), mats["yellow"], parent=chest, loc=(-0.16, -0.24, 0.168), rot_deg=(0, 0, -28), bevel=0.004)
    add_box("Chest_Trim_Yellow_R", (0.20, 0.06, 0.055), mats["yellow"], parent=chest, loc=(0.16, -0.24, 0.168), rot_deg=(0, 0, 28), bevel=0.004)
    # Dark chest vent slats
    add_box("Chest_Vent", (0.14, 0.16, 0.045), mats["dark"], parent=chest, loc=(0.0, 0.08, 0.168), bevel=0.004)
    # Side fuselage intake fairings
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Chest_SideFairing_{tag}", (0.12, 0.62, 0.22), mats["white"], parent=chest, loc=(side * 0.36, -0.08, -0.02), bevel=0.012)
        add_box(f"Chest_SideStripe_{tag}", (0.13, 0.56, 0.05), mats["red"], parent=chest, loc=(side * 0.36, -0.08, 0.04), bevel=0.004)

    # 3. Nose / Cockpit / Pelvis Module (child of Chest_Core)
    nose = create_empty("Nose_Pivot", parent=chest, loc=(0.0, 0.38, -0.02))
    pivots["nose"] = nose

    # Forward fuselage section
    add_tapered_box(
        "Nose_Mid",
        front_size=(0.30, 0.20),
        back_size=(0.48, 0.26),
        length=0.68,
        mat=mats["white"],
        parent=nose,
        loc=(0.0, 0.34, 0.0),
        z_offset_front=-0.02,
        bevel=0.018,
    )
    # Tapered nosecone
    add_tapered_box(
        "Nose_Cone",
        front_size=(0.06, 0.06),
        back_size=(0.30, 0.20),
        length=0.62,
        mat=mats["white"],
        parent=nose,
        loc=(0.0, 0.98, -0.02),
        z_offset_front=-0.02,
        bevel=0.012,
    )
    # Black radome tip
    add_cylinder(
        "Nose_Tip",
        r1=0.042,
        r2=0.006,
        depth=0.14,
        segments=12,
        mat=mats["dark"],
        parent=nose,
        loc=(0.0, 1.35, -0.04),
        rot_deg=(-90, 0, 0),
    )
    # Red fuselage racing stripes on nose sides + U.N. Spacy roundel accent
    for side, tag in [(-1, "L"), (1, "R")]:
        add_box(f"Nose_Stripe_{tag}", (0.025, 0.62, 0.045), mats["red"], parent=nose, loc=(side * 0.19, 0.42, 0.0), rot_deg=(0, 0, side * 9), bevel=0.003)
        add_cylinder(f"Nose_Roundel_{tag}", 0.055, 0.055, 0.018, 16, mats["red"], parent=nose, loc=(side * 0.145, 0.72, -0.01), rot_deg=(0, 90, side * 12))
    # Cockpit Canopy (tinted dark glass bubble)
    add_tapered_box(
        "Cockpit_Canopy_Front",
        front_size=(0.14, 0.09),
        back_size=(0.24, 0.14),
        length=0.38,
        mat=mats["canopy"],
        parent=nose,
        loc=(0.0, 0.48, 0.13),
        z_offset_front=-0.04,
        bevel=0.022,
    )
    add_tapered_box(
        "Cockpit_Canopy_Rear",
        front_size=(0.24, 0.14),
        back_size=(0.22, 0.08),
        length=0.32,
        mat=mats["canopy"],
        parent=nose,
        loc=(0.0, 0.14, 0.14),
        z_offset_front=0.03,
        bevel=0.022,
    )
    # Canopy frame rim
    add_box("Cockpit_Frame", (0.25, 0.04, 0.14), mats["dark"], parent=nose, loc=(0.0, 0.30, 0.14), bevel=0.004)

    # 4. VF-1J Head (child of Chest_Core, retracts under belly in Fighter/GERWALK, rises at neck in Battroid)
    head = create_empty("Head_Pivot", parent=chest, loc=(0.0, -0.20, -0.18))
    pivots["head"] = head

    # Neck collar
    add_cylinder("Head_Neck", 0.07, 0.08, 0.10, 12, mats["dark"], parent=head, loc=(0.0, 0.0, 0.04))
    # Main white VF-1J helmet
    add_tapered_box(
        "Head_Helmet",
        front_size=(0.22, 0.21),
        back_size=(0.25, 0.23),
        length=0.28,
        mat=mats["white"],
        parent=head,
        loc=(0.0, 0.0, 0.18),
        bevel=0.025,
    )
    # Red forehead crest & chin stripe
    add_box("Head_Crest", (0.07, 0.22, 0.05), mats["red"], parent=head, loc=(0.0, 0.02, 0.30), bevel=0.008)
    # Emerald green visor
    add_box("Head_Visor", (0.19, 0.05, 0.08), mats["visor"], parent=head, loc=(0.0, 0.135, 0.19), bevel=0.008)
    # Faceplate / vent
    add_box("Head_Face", (0.14, 0.04, 0.07), mats["grey"], parent=head, loc=(0.0, 0.132, 0.12), bevel=0.005)
    # Twin VF-1J Head Lasers (signature dual antennae/lasers on sides of helmet)
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(
            f"Head_LaserMount_{tag}",
            0.045,
            0.045,
            0.04,
            12,
            mats["dark"],
            parent=head,
            loc=(side * 0.135, -0.01, 0.19),
            rot_deg=(0, 90, 0),
        )
        add_cylinder(
            f"Head_LaserBarrel_{tag}",
            0.016,
            0.011,
            0.28,
            10,
            mats["dark"],
            parent=head,
            loc=(side * 0.145, -0.05, 0.33),
            rot_deg=(-18, 0, 0),
        )

    # 5. Backpack / Wing Glove / Wings / Twin Tail Fins (child of Chest_Core)
    backpack = create_empty("Backpack_Pivot", parent=chest, loc=(0.0, -0.44, 0.13))
    pivots["backpack"] = backpack

    # Central dorsal spine / wing glove
    add_tapered_box(
        "Backpack_Spine",
        front_size=(0.66, 0.14),
        back_size=(0.56, 0.12),
        length=0.72,
        mat=mats["white"],
        parent=backpack,
        loc=(0.0, -0.34, 0.0),
        bevel=0.014,
    )
    add_box("Backpack_SpineStripe", (0.14, 0.64, 0.03), mats["red"], parent=backpack, loc=(0.0, -0.34, 0.072), bevel=0.004)
    # Rear backpack vernier thrusters
    for side, tag in [(-1, "L"), (1, "R")]:
        add_cylinder(
            f"Backpack_Thruster_{tag}",
            0.06,
            0.045,
            0.12,
            12,
            mats["dark"],
            parent=backpack,
            loc=(side * 0.16, -0.72, -0.01),
            rot_deg=(90, 0, 0),
        )

    # Variable-sweep Wings (Left & Right)
    for side, tag in [(-1, "L"), (1, "R")]:
        w_piv = create_empty(f"Wing_{tag}_Pivot", parent=backpack, loc=(side * 0.30, -0.22, 0.02))
        pivots[f"wing_{tag.lower()}"] = w_piv
        add_wing_mesh(f"Wing_{tag}_Main", side, mats["white"], parent=w_piv)
        # Red racing stripe along wing span
        add_box(
            f"Wing_{tag}_Stripe",
            (1.18, 0.075, 0.052),
            mats["red"],
            parent=w_piv,
            loc=(side * 0.62, -0.18, 0.005),
            rot_deg=(0, 0, side * -14.5),
            bevel=0.003,
        )
        # Wingtip red accent
        add_box(
            f"Wing_{tag}_Tip",
            (0.10, 0.24, 0.032),
            mats["red"],
            parent=w_piv,
            loc=(side * 1.24, -0.37, 0.0),
            bevel=0.003,
        )

    # Twin Canted Vertical Stabilizers (Tail Fins)
    for side, tag in [(-1, "L"), (1, "R")]:
        t_piv = create_empty(f"TailFin_{tag}_Pivot", parent=backpack, loc=(side * 0.24, -0.50, 0.06))
        pivots[f"tail_{tag.lower()}"] = t_piv
        add_tailfin_mesh(f"TailFin_{tag}_Mesh", mats["white"], parent=t_piv)
        # Red diagonal stripe on tail fin (flush inside fin profile)
        add_box(
            f"TailFin_{tag}_Stripe",
            (0.036, 0.11, 0.42),
            mats["red"],
            parent=t_piv,
            loc=(0.0, -0.18, 0.28),
            rot_deg=(-19, 0, 0),
            bevel=0.003,
        )
        # Red fin cap
        add_box(
            f"TailFin_{tag}_Cap",
            (0.032, 0.24, 0.05),
            mats["red"],
            parent=t_piv,
            loc=(0.0, -0.31, 0.60),
            bevel=0.003,
        )

    # 6. Arms (Left & Right, children of Chest_Core)
    for side, tag in [(-1, "L"), (1, "R")]:
        sh = create_empty(f"Shoulder_{tag}_Pivot", parent=chest, loc=(side * 0.42, -0.30, -0.04))
        pivots[f"shoulder_{tag.lower()}"] = sh

        # Boxy shoulder armor block
        add_box(f"ShoulderArmor_{tag}", (0.22, 0.24, 0.24), mats["white"], parent=sh, loc=(side * 0.06, 0.0, 0.0), bevel=0.016)
        add_box(f"ShoulderTrim_{tag}", (0.23, 0.06, 0.10), mats["dark"], parent=sh, loc=(side * 0.06, -0.08, 0.04), bevel=0.004)
        # Upper arm (extends along local -Z when arm hangs straight in Battroid, wait:
        # Let's build arm geometry extending along local -Y so at rot=(0,0,0) in Fighter it tucks straight back!)
        add_box(f"UpperArm_{tag}", (0.14, 0.36, 0.14), mats["white"], parent=sh, loc=(side * 0.06, -0.24, 0.0), bevel=0.012)
        add_cylinder(f"ElbowJoint_{tag}", 0.065, 0.065, 0.15, 12, mats["dark"], parent=sh, loc=(side * 0.06, -0.44, 0.0), rot_deg=(0, 90, 0))

        # Elbow Pivot
        el = create_empty(f"Elbow_{tag}_Pivot", parent=sh, loc=(side * 0.06, -0.44, 0.0))
        pivots[f"elbow_{tag.lower()}"] = el

        # Forearm gauntlet (extends along local -Y)
        add_tapered_box(
            f"Forearm_{tag}",
            front_size=(0.15, 0.15),
            back_size=(0.17, 0.16),
            length=0.42,
            mat=mats["white"],
            parent=el,
            loc=(0.0, -0.23, 0.0),
            bevel=0.014,
        )
        # Red cuff stripe on wrist
        add_box(f"ForearmCuff_{tag}", (0.18, 0.11, 0.17), mats["red"], parent=el, loc=(0.0, -0.37, 0.0), bevel=0.008)
        # Outer forearm aero-fin (distinctive VF-1 arm winglet)
        add_tapered_box(
            f"ForearmFin_{tag}",
            front_size=(0.04, 0.04),
            back_size=(0.09, 0.06),
            length=0.38,
            mat=mats["white"],
            parent=el,
            loc=(side * 0.10, -0.14, 0.0),
            bevel=0.006,
        )
        # Hand / Fist
        add_box(f"Hand_{tag}", (0.11, 0.14, 0.11), mats["dark"], parent=el, loc=(0.0, -0.50, 0.0), bevel=0.012)

    # 7. SwingBar Pelvis & Twin Legs / Engine Nacelles (child of VF1_Root)
    pelvis = create_empty("SwingBar_Pelvis", parent=root, loc=(0.0, -0.45, -0.16))
    pivots["pelvis"] = pelvis

    # Central hip swing-bar truss (dark mechanical bar)
    add_box("SwingBar_Axle", (0.58, 0.10, 0.10), mats["dark"], parent=pelvis, loc=(0.0, 0.0, 0.0), bevel=0.008)

    for side, tag in [(-1, "L"), (1, "R")]:
        hip = create_empty(f"Hip_{tag}_Pivot", parent=pelvis, loc=(side * 0.28, 0.0, 0.0))
        pivots[f"hip_{tag.lower()}"] = hip

        # Air Intake + Thigh block (extends along local -Y in Fighter mode)
        add_tapered_box(
            f"Intake_{tag}",
            front_size=(0.24, 0.22),
            back_size=(0.20, 0.19),
            length=0.52,
            mat=mats["white"],
            parent=hip,
            loc=(0.0, -0.22, 0.0),
            bevel=0.016,
        )
        # Dark intake mouth opening at front of thigh
        add_box(f"IntakeMouth_{tag}", (0.19, 0.06, 0.16), mats["dark"], parent=hip, loc=(0.0, 0.03, 0.0), bevel=0.004)
        # Inner mechanical knee joint
        add_cylinder(f"KneeDrum_{tag}", 0.08, 0.08, 0.21, 14, mats["dark"], parent=hip, loc=(0.0, -0.50, 0.0), rot_deg=(0, 90, 0))

        # Knee Pivot (double-jointed for GERWALK reverse bend & Battroid upright)
        knee = create_empty(f"Knee_{tag}_Pivot", parent=hip, loc=(0.0, -0.50, 0.0))
        pivots[f"knee_{tag.lower()}"] = knee

        # Lower Leg / Engine Nacelle (extends along local -Y)
        add_tapered_box(
            f"LowerLeg_{tag}",
            front_size=(0.24, 0.25),
            back_size=(0.21, 0.21),
            length=0.84,
            mat=mats["white"],
            parent=knee,
            loc=(0.0, -0.44, 0.0),
            bevel=0.022,
        )
        # Iconic VF-1J red racing stripes on front (-Z -> faces forward in Battroid/GERWALK) & outer side
        add_box(f"LegStripe_Front_{tag}", (0.08, 0.72, 0.04), mats["red"], parent=knee, loc=(0.0, -0.44, -0.125), bevel=0.004)
        add_box(f"LegStripe_Side_{tag}", (0.04, 0.74, 0.075), mats["red"], parent=knee, loc=(side * 0.118, -0.44, -0.01), bevel=0.004)
        # Yellow circular ankle vernier pod on outer shin
        add_cylinder(
            f"LegVernier_{tag}",
            0.05,
            0.045,
            0.04,
            14,
            mats["yellow"],
            parent=knee,
            loc=(side * 0.125, -0.68, -0.02),
            rot_deg=(0, 90, 0),
        )
        # Outer leg dorsal/rear stabilizer fin (red/white trim)
        add_tapered_box(
            f"LegFin_{tag}",
            front_size=(0.04, 0.10),
            back_size=(0.04, 0.14),
            length=0.34,
            mat=mats["red"],
            parent=knee,
            loc=(side * 0.125, -0.58, 0.10),
            bevel=0.005,
        )
        # Dark knee armor guard (faces forward in Battroid)
        add_box(f"KneeGuard_{tag}", (0.16, 0.14, 0.06), mats["grey"], parent=knee, loc=(0.0, -0.06, -0.125), bevel=0.008)

        # Ankle / Vectoring Thruster Foot Pivot
        ankle = create_empty(f"Ankle_{tag}_Pivot", parent=knee, loc=(0.0, -0.88, 0.0))
        pivots[f"ankle_{tag.lower()}"] = ankle

        # Main dark thruster nozzle / foot body
        add_tapered_box(
            f"Foot_Nozzle_{tag}",
            front_size=(0.20, 0.18),
            back_size=(0.15, 0.14),
            length=0.28,
            mat=mats["dark"],
            parent=ankle,
            loc=(0.0, -0.14, 0.0),
            bevel=0.012,
        )
        # Toe pad (extends forward in Battroid/GERWALK = -Z local)
        add_tapered_box(
            f"Foot_Toe_{tag}",
            front_size=(0.17, 0.12),
            back_size=(0.14, 0.06),
            length=0.22,
            mat=mats["dark"],
            parent=ankle,
            loc=(0.0, -0.22, -0.09),
            rot_deg=(-26, 0, 0),
            bevel=0.010,
        )
        # Heel spur (+Z local -> rear in Battroid)
        add_box(f"Foot_Heel_{tag}", (0.14, 0.14, 0.07), mats["dark"], parent=ankle, loc=(0.0, -0.22, 0.07), bevel=0.008)

    # 8. GU-11 55mm Three-Barreled Gunpod (child of VF1_Root for clean Fighter/GERWALK/Battroid mounting)
    gun = create_empty("Gunpod_GU11_Pivot", parent=root, loc=(0.0, 0.05, -0.34))
    pivots["gunpod"] = gun

    add_tapered_box(
        "Gunpod_Receiver",
        front_size=(0.13, 0.15),
        back_size=(0.14, 0.16),
        length=0.92,
        mat=mats["dark"],
        parent=gun,
        loc=(0.0, 0.0, 0.0),
        bevel=0.012,
    )
    add_cylinder("Gunpod_Barrel", 0.042, 0.036, 0.42, 12, mats["grey"], parent=gun, loc=(0.0, 0.64, 0.01), rot_deg=(-90, 0, 0))
    add_box("Gunpod_Muzzle", (0.095, 0.10, 0.095), mats["dark"], parent=gun, loc=(0.0, 0.84, 0.01), bevel=0.006)
    add_box("Gunpod_Grip", (0.055, 0.09, 0.14), mats["grey"], parent=gun, loc=(0.0, -0.16, -0.11), rot_deg=(16, 0, 0), bevel=0.005)
    add_box("Gunpod_Stock", (0.10, 0.24, 0.11), mats["grey"], parent=gun, loc=(0.0, -0.56, 0.0), bevel=0.008)

    return pivots


# ---------------------------------------------------------------------------
# Transformation Keyframes (Fighter -> GERWALK -> Battroid)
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


def animate_transformations(pivots):
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 30

    # --- POSE 1: FIGHTER (Frame 1) ---
    fighter = {
        "root": ((0.0, 0.0, 1.15), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "nose": ((0.0, 0.38, -0.02), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.44, 0.13), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, 18.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, -18.0)),
        "tail_l": ((-0.24, -0.50, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.24, -0.50, 0.06), (0.0, 18.0, 0.0)),
        # Arms tucked neatly in ventral channel between legs
        "shoulder_l": ((-0.16, -0.34, -0.19), (0.0, 0.0, 0.0)),
        "shoulder_r": ((0.16, -0.34, -0.19), (0.0, 0.0, 0.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (0.0, 0.0, 0.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (0.0, 0.0, 0.0)),
        # Legs straight back as twin F-14 engine nacelles
        "pelvis": ((0.0, -0.42, -0.14), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.30, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "hip_r": ((0.30, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (0.0, 0.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (0.0, 0.0, 0.0)),
        # Gunpod slung under belly centerline
        "gunpod": ((0.0, 0.06, -0.34), (0.0, 0.0, 0.0)),
    }

    # --- MID-TRANSITION 1: FIGHTER -> GERWALK (Frame 30) ---
    mid_gerwalk = {
        "root": ((0.0, 0.0, 1.38), (0.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.25, -0.22), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.35, 0.0, 0.0), (32.0, 0.0, 0.0)),
        "hip_r": ((0.35, 0.0, 0.0), (32.0, 0.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (-45.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (-45.0, 0.0, 0.0)),
        "shoulder_l": ((-0.36, -0.30, -0.20), (35.0, 0.0, 12.0)),
        "shoulder_r": ((0.36, -0.30, -0.20), (35.0, 0.0, -12.0)),
    }

    # --- POSE 2: GERWALK (Frame 60) ---
    # Reverse-jointed bird legs planted on ground, arms deployed forward holding GU-11, jet fuselage horizontal
    gerwalk = {
        "root": ((0.0, 0.0, 1.48), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        "nose": ((0.0, 0.38, -0.02), (0.0, 0.0, 0.0)),
        "head": ((0.0, -0.22, -0.24), (0.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.44, 0.13), (0.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, -4.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, 4.0)),
        "tail_l": ((-0.24, -0.50, 0.06), (0.0, -18.0, 0.0)),
        "tail_r": ((0.24, -0.50, 0.06), (0.0, 18.0, 0.0)),
        # Arms deployed outward and bent FORWARD to hold gunpod cleanly
        "shoulder_l": ((-0.48, -0.04, -0.16), (92.0, 0.0, 14.0)),
        "shoulder_r": ((0.48, -0.04, -0.16), (96.0, 0.0, -14.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (72.0, 0.0, -18.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (76.0, 0.0, 18.0)),
        # Legs in iconic reverse-joint GERWALK stance (slight outward splay)
        "pelvis": ((0.0, -0.06, -0.22), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.36, 0.0, 0.0), (140.0, 8.0, 0.0)),
        "hip_r": ((0.36, 0.0, 0.0), (140.0, -8.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (-82.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (-82.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (32.0, 0.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (32.0, 0.0, 0.0)),
        # Gunpod held forward by right hand clear of legs
        "gunpod": ((0.38, 0.40, -0.60), (-12.0, 0.0, 10.0)),
    }

    # --- MID-TRANSITION 2: GERWALK -> BATTROID (Frame 90) ---
    mid_battroid = {
        "root": ((0.0, 0.0, 1.62), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.0, 0.25), (-45.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.44, 0.13), (90.0, 0.0, 0.0)),
        "head": ((0.0, -0.44, -0.04), (45.0, 0.0, 0.0)),
        "pelvis": ((0.0, -0.04, -0.20), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.32, 0.0, 0.0), (112.0, 9.0, 0.0)),
        "hip_r": ((0.32, 0.0, 0.0), (112.0, -9.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (-35.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (-35.0, 0.0, 0.0)),
    }

    # --- POSE 3: BATTROID (Frame 120) ---
    # Chest pitches -90 around X so dorsal top (+Z) faces forward (+Y),
    # Nose folds down (-Z) forming abdomen/pelvis, Backpack folds +180 behind back,
    # Head rises upright at neck, Legs straight in heroic A-stance, Arms hold GU-11 across chest.
    battroid = {
        "root": ((0.0, 0.0, 1.72), (0.0, 0.0, 0.0)),
        "chest": ((0.0, 0.02, 0.56), (-90.0, 0.0, 0.0)),
        "nose": ((0.0, -0.18, -0.06), (6.0, 0.0, 0.0)),
        "head": ((0.0, -0.48, 0.02), (90.0, 0.0, 0.0)),
        "backpack": ((0.0, -0.44, -0.10), (180.0, 0.0, 0.0)),
        "wing_l": ((-0.30, -0.22, 0.02), (0.0, 0.0, 50.0)),
        "wing_r": ((0.30, -0.22, 0.02), (0.0, 0.0, -50.0)),
        "tail_l": ((-0.24, -0.50, 0.06), (0.0, -78.0, 0.0)),
        "tail_r": ((0.24, -0.50, 0.06), (0.0, 78.0, 0.0)),
        # Arms at upper shoulders, holding GU-11 horizontally across chest (matching reference!)
        "shoulder_l": ((-0.46, -0.30, -0.02), (182.0, 8.0, 12.0)),
        "shoulder_r": ((0.46, -0.30, -0.02), (176.0, -8.0, -12.0)),
        "elbow_l": ((-0.06, -0.44, 0.0), (88.0, 0.0, 42.0)),
        "elbow_r": ((0.06, -0.44, 0.0), (92.0, 0.0, -42.0)),
        # Straight bipedal Battroid legs in wide heroic A-stance (rot_y +11 / -11 splays outward!)
        "pelvis": ((0.0, 0.0, -0.18), (0.0, 0.0, 0.0)),
        "hip_l": ((-0.28, 0.0, 0.0), (90.0, 11.0, 0.0)),
        "hip_r": ((0.28, 0.0, 0.0), (90.0, -11.0, 0.0)),
        "knee_l": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "knee_r": ((0.0, -0.50, 0.0), (0.0, 0.0, 0.0)),
        "ankle_l": ((0.0, -0.88, 0.0), (0.0, -11.0, 0.0)),
        "ankle_r": ((0.0, -0.88, 0.0), (0.0, 11.0, 0.0)),
        # Gunpod held across torso pointing left-forward
        "gunpod": ((0.02, 0.44, 0.34), (0.0, 0.0, 78.0)),
    }

    set_pose(pivots, 1, fighter)
    set_pose(pivots, 30, mid_gerwalk)
    set_pose(pivots, 60, gerwalk)
    set_pose(pivots, 90, mid_battroid)
    set_pose(pivots, 120, battroid)

    # Push every pivot's action into a single identically-named NLA track ("VF1_Transform")
    # so the glTF 2.0 exporter merges all 21 rigid-body pivots into ONE unified animation!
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
    # Use Workbench for super fast, crisp headless renders (no GPU driver surprises)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.display.shading.object_outline_color = (0.05, 0.05, 0.07)

    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    # Light background
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.color = (0.93, 0.94, 0.96)

    # Camera looking at origin from front-right 3/4 view
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 45
    cam = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector((3.4, 3.6, 2.3))
    direction = Vector((0.0, 0.0, 1.15)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def render_verification_views(cam):
    scene = bpy.context.scene
    views = [
        ("render_fighter.png", 1, (3.4, 3.4, 2.1), (0.0, 0.1, 1.15)),
        ("render_gerwalk.png", 60, (3.6, 3.4, 2.1), (0.0, 0.1, 1.10)),
        ("render_battroid.png", 120, (2.4, 5.2, 2.2), (0.0, 0.0, 1.48)),
    ]
    for filename, frame, cam_loc, target in views:
        scene.frame_set(frame)
        cam.location = Vector(cam_loc)
        direction = Vector(target) - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDERS_DIR, filename)
        bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Export GLB & Save .blend
# ---------------------------------------------------------------------------
def export_assets():
    # Remove studio camera before GLB export so Godot only receives the mecha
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
    pivots = build_vf1j()
    animate_transformations(pivots)
    cam = setup_render_studio()
    render_verification_views(cam)
    export_assets()


if __name__ == "__main__":
    main()
