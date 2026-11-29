# VF-1J Valkyrie 3D — Blender (`bpy`) + Godot 4

Procedural 3D model and mechanically articulated 3-mode transformation rig of the **VF-1J Valkyrie** (Hikaru Ichijo), built via headless Blender Python (`bpy`) and exported as a unified glTF 2.0 (`.glb`) animation for **Godot 4**.

## Modes
| Fighter | GERWALK | Battroid |
| :---: | :---: | :---: |
| ![Fighter](renders/render_fighter.png) | ![GERWALK](renders/render_gerwalk.png) | ![Battroid](renders/render_battroid.png) |

## Structure
- `blender/build_vf1j.py` — Parametric Blender Python script (multi-ring superellipse lofts, reverse-joint GERWALK kinematics, hand-locked GU-11 rotary gunpod, unified NLA track `VF1_Transform`).
- `blender/vf1j_valkyrie.blend` — Editable Blender source scene.
- `godot/` — Godot 4.7 project (`scenes/main.tscn`, `scripts/valkyrie_controller.gd`, `assets/vf1j_valkyrie.glb`).

## Controls (Godot)
- `1` / `2` / `3` (or UI buttons): smoothly transform between **Fighter**, **GERWALK**, and **Battroid**.
- **Slider**: scrub any intermediate transformation frame (`0%`–`100%`).
- **Left-drag / Scroll / `R`**: orbit camera, zoom, and reset view.

## Regenerate Model (Headless Blender)
```powershell
blender --background --python blender/build_vf1j.py
```
